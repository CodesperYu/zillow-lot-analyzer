from fastapi import FastAPI, BackgroundTasks, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Optional
import sqlite3
import uuid
import os
from datetime import datetime, timedelta
from scraper import ZillowScraper
from excel_generator import generate_excel

app = FastAPI(title="Florida Lot Analyzer")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DATABASE = "lots.db"
EXPORTS_DIR = "exports"

os.makedirs(EXPORTS_DIR, exist_ok=True)

FLORIDA_COUNTIES = [
    "Alachua", "Baker", "Bay", "Bradford", "Brevard", "Broward", "Calhoun",
    "Charlotte", "Citrus", "Clay", "Collier", "Columbia", "DeSoto", "Dixie",
    "Duval", "Escambia", "Flagler", "Franklin", "Gadsden", "Gilchrist", "Glades",
    "Gulf", "Hamilton", "Hardee", "Hendry", "Hernando", "Highlands", "Hillsborough",
    "Holmes", "Indian River", "Jackson", "Jefferson", "Lafayette", "Lake", "Lee",
    "Leon", "Levy", "Liberty", "Madison", "Manatee", "Marion", "Martin", "Miami-Dade",
    "Monroe", "Nassau", "Okaloosa", "Okeechobee", "Orange", "Osceola", "Palm Beach",
    "Pasco", "Pinellas", "Polk", "Putnam", "Santa Rosa", "Sarasota", "Seminole",
    "St. Johns", "St. Lucie", "Sumter", "Suwannee", "Taylor", "Union", "Volusia",
    "Wakulla", "Walton", "Washington"
]

def init_db():
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    
    c.execute('''
        CREATE TABLE IF NOT EXISTS searches (
            id TEXT PRIMARY KEY,
            county TEXT NOT NULL,
            status TEXT DEFAULT 'queued',
            progress INTEGER DEFAULT 0,
            progress_message TEXT DEFAULT '',
            lots_found INTEGER DEFAULT 0,
            comps_found INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            completed_at TIMESTAMP,
            error_message TEXT
        )
    ''')
    
    c.execute('''
        CREATE TABLE IF NOT EXISTS lots (
            id TEXT PRIMARY KEY,
            search_id TEXT NOT NULL,
            address TEXT,
            city TEXT,
            price REAL,
            lot_sqft REAL,
            lot_acres REAL,
            hoa_status TEXT,
            zillow_url TEXT,
            days_on_market INTEGER,
            FOREIGN KEY (search_id) REFERENCES searches(id)
        )
    ''')
    
    c.execute('''
        CREATE TABLE IF NOT EXISTS comps (
            id TEXT PRIMARY KEY,
            lot_id TEXT NOT NULL,
            address TEXT,
            city TEXT,
            sale_price REAL,
            sale_date TEXT,
            home_sqft REAL,
            lot_sqft REAL,
            bedrooms INTEGER,
            bathrooms REAL,
            distance_miles REAL,
            zillow_url TEXT,
            price_per_sqft REAL,
            FOREIGN KEY (lot_id) REFERENCES lots(id)
        )
    ''')
    
    conn.commit()
    conn.close()

init_db()

class SearchRequest(BaseModel):
    county: str

class SearchResponse(BaseModel):
    search_id: str
    status: str
    message: str

def run_search(search_id: str, county: str):
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    
    try:
        c.execute("UPDATE searches SET status = 'running', progress = 5, progress_message = 'Starting search...' WHERE id = ?", (search_id,))
        conn.commit()
        
        scraper = ZillowScraper()
        
        c.execute("UPDATE searches SET progress = 10, progress_message = 'Searching for vacant lots...' WHERE id = ?", (search_id,))
        conn.commit()
        
        # Use the new efficient method that searches comps by city
        lots = scraper.scrape_lots_with_comps(county, "FL")
        
        c.execute("UPDATE searches SET progress = 80, progress_message = ? WHERE id = ?", 
                 (f'Found {len(lots)} lots. Saving to database...', search_id))
        conn.commit()
        
        total_comps = 0
        for lot in lots:
            lot_id = str(uuid.uuid4())
            
            c.execute('''
                INSERT INTO lots (id, search_id, address, city, price, lot_sqft, lot_acres, hoa_status, zillow_url, days_on_market)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                lot_id, search_id, lot.get('address'), lot.get('city'), lot.get('price'),
                lot.get('lot_sqft'), lot.get('lot_acres'), lot.get('hoa_status'),
                lot.get('zillow_url'), lot.get('days_on_market')
            ))
            
            # Save comps for this lot
            for comp in lot.get('comps', []):
                comp_id = str(uuid.uuid4())
                c.execute('''
                    INSERT INTO comps (id, lot_id, address, city, sale_price, sale_date, home_sqft, lot_sqft, bedrooms, bathrooms, distance_miles, zillow_url, price_per_sqft)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    comp_id, lot_id, comp.get('address'), comp.get('city'), comp.get('sale_price'),
                    comp.get('sale_date'), comp.get('home_sqft'), comp.get('lot_sqft'),
                    comp.get('bedrooms'), comp.get('bathrooms'), comp.get('distance_miles'),
                    comp.get('zillow_url'), comp.get('price_per_sqft')
                ))
                total_comps += 1
            
            conn.commit()
        
        c.execute('''
            UPDATE searches 
            SET status = 'complete', progress = 100, progress_message = 'Search complete!',
                lots_found = ?, comps_found = ?, completed_at = CURRENT_TIMESTAMP
            WHERE id = ?
        ''', (len(lots), total_comps, search_id))
        conn.commit()
        
    except Exception as e:
        c.execute("UPDATE searches SET status = 'failed', error_message = ? WHERE id = ?", (str(e), search_id))
        conn.commit()
    finally:
        conn.close()

@app.get("/api/counties")
def get_counties():
    return {"counties": FLORIDA_COUNTIES}

@app.post("/api/search", response_model=SearchResponse)
def create_search(request: SearchRequest, background_tasks: BackgroundTasks):
    if request.county not in FLORIDA_COUNTIES:
        raise HTTPException(status_code=400, detail="Invalid county")
    
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    
    c.execute('''
        SELECT id, status FROM searches 
        WHERE county = ? AND created_at > datetime('now', '-48 hours')
        ORDER BY created_at DESC LIMIT 1
    ''', (request.county,))
    
    existing = c.fetchone()
    
    if existing and existing[1] == 'complete':
        conn.close()
        return SearchResponse(
            search_id=existing[0],
            status="complete",
            message="Using cached results from recent search"
        )
    
    search_id = str(uuid.uuid4())
    c.execute("INSERT INTO searches (id, county) VALUES (?, ?)", (search_id, request.county))
    conn.commit()
    conn.close()
    
    background_tasks.add_task(run_search, search_id, request.county)
    
    return SearchResponse(
        search_id=search_id,
        status="queued",
        message="Search started"
    )

@app.get("/api/search/{search_id}/status")
def get_search_status(search_id: str):
    conn = sqlite3.connect(DATABASE)
    c = conn.cursor()
    
    c.execute("SELECT status, progress, progress_message, lots_found, comps_found, error_message FROM searches WHERE id = ?", (search_id,))
    result = c.fetchone()
    conn.close()
    
    if not result:
        raise HTTPException(status_code=404, detail="Search not found")
    
    return {
        "status": result[0],
        "progress": result[1],
        "progress_message": result[2],
        "lots_found": result[3],
        "comps_found": result[4],
        "error_message": result[5]
    }

@app.get("/api/search/{search_id}/results")
def get_search_results(search_id: str):
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    
    c.execute("SELECT * FROM searches WHERE id = ?", (search_id,))
    search = c.fetchone()
    
    if not search:
        conn.close()
        raise HTTPException(status_code=404, detail="Search not found")
    
    c.execute("SELECT * FROM lots WHERE search_id = ?", (search_id,))
    lots_rows = c.fetchall()
    
    lots = []
    for lot_row in lots_rows:
        lot = dict(lot_row)
        c.execute("SELECT * FROM comps WHERE lot_id = ? ORDER BY distance_miles", (lot['id'],))
        lot['comps'] = [dict(comp) for comp in c.fetchall()]
        lots.append(lot)
    
    conn.close()
    
    return {
        "search": dict(search),
        "lots": lots
    }

@app.get("/api/search/{search_id}/export")
def export_to_excel(search_id: str, lot_id: Optional[str] = None):
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    
    c.execute("SELECT * FROM searches WHERE id = ?", (search_id,))
    search = c.fetchone()
    
    if not search:
        conn.close()
        raise HTTPException(status_code=404, detail="Search not found")
    
    if lot_id:
        c.execute("SELECT * FROM lots WHERE id = ? AND search_id = ?", (lot_id, search_id))
        lots_rows = [c.fetchone()]
        if not lots_rows[0]:
            conn.close()
            raise HTTPException(status_code=404, detail="Lot not found")
    else:
        c.execute("SELECT * FROM lots WHERE search_id = ?", (search_id,))
        lots_rows = c.fetchall()
    
    lots = []
    for lot_row in lots_rows:
        lot = dict(lot_row)
        c.execute("SELECT * FROM comps WHERE lot_id = ? ORDER BY distance_miles LIMIT 6", (lot['id'],))
        lot['comps'] = [dict(comp) for comp in c.fetchall()]
        lots.append(lot)
    
    conn.close()
    
    filename = generate_excel(lots, search['county'], EXPORTS_DIR)
    
    return FileResponse(
        path=filename,
        filename=os.path.basename(filename),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

@app.get("/api/history")
def get_history():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    
    c.execute('''
        SELECT id, county, status, lots_found, comps_found, created_at, completed_at 
        FROM searches 
        ORDER BY created_at DESC 
        LIMIT 50
    ''')
    
    searches = [dict(row) for row in c.fetchall()]
    conn.close()
    
    return {"searches": searches}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)