# Florida Lot Analyzer

A web application for finding vacant lots in Florida and comparing them to recently sold homes for real estate underwriting.

## Features

- Search vacant lots by Florida county (no HOA filter applied)
- Find comparable sold homes within 2 miles (last 6 months, <2500 sqft)
- Export to Excel matching your underwriting template
- View search history (cached for 48 hours)
- Progress tracking during searches

## Project Structure

```
florida-lot-analyzer/
├── backend/
│   ├── main.py              # FastAPI application
│   ├── scraper.py           # Zillow scraper (Playwright)
│   ├── excel_generator.py   # Excel export matching your template
│   └── requirements.txt     # Python dependencies
├── frontend/
│   ├── src/
│   │   ├── App.js           # Main React component
│   │   ├── App.css          # Styles
│   │   └── index.js         # Entry point
│   ├── public/
│   │   └── index.html
│   └── package.json
└── README.md
```

## Setup Instructions

### Prerequisites

- Python 3.9+
- Node.js 18+
- npm or yarn

### Backend Setup

1. Navigate to the backend directory:
   ```bash
   cd backend
   ```

2. Create a virtual environment (recommended):
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Install Playwright browsers:
   ```bash
   playwright install chromium
   ```

5. Run the backend:
   ```bash
   python main.py
   ```
   
   The API will be available at `http://localhost:8000`

### Frontend Setup

1. Navigate to the frontend directory:
   ```bash
   cd frontend
   ```

2. Install dependencies:
   ```bash
   npm install
   ```

3. Start the development server:
   ```bash
   npm start
   ```
   
   The app will open at `http://localhost:3000`

## Usage

1. Open the web app in your browser
2. Select a Florida county from the dropdown
3. Click "Search"
4. Wait for results (may take 2-5 minutes depending on listings)
5. Review lots and their comparable sales
6. Click "Export to Excel" to download the underwriting template

## Excel Output

The exported Excel file matches your underwriting template with:

- **Pre-filled:**
  - Listing Link (Zillow URL)
  - Lot Purchase Price
  - Comp prices and links
  - Some checklist items (lot size, HOA status, comp count)

- **Left blank for you:**
  - Closing Costs
  - Unit Cost, Installation, Permit, AC, Electric, Septic, Well
  - Concrete/Excavation costs
  - Insurance
  - Manual checklist items

- **Formulas included:**
  - Total Install Cost
  - Total Build Cost
  - Financing calculations
  - Profit analysis
  - Multiple calculations

## Configuration

### Adjusting Search Parameters

In `backend/scraper.py`, you can modify:

```python
MAX_COMP_SQFT = 2500      # Maximum sqft for comps
COMP_RADIUS_MILES = 2     # Radius to search for comps
COMP_MONTHS_BACK = 6      # How far back to look for sold homes
```

### API Environment Variable

Set the backend URL for the frontend:

```bash
REACT_APP_API_URL=http://your-server:8000 npm start
```

## Troubleshooting

### "Search failed" or No Results

1. **Zillow blocking:** Add delays in `scraper.py`:
   ```python
   self.delay_min = 3  # Increase minimum delay
   self.delay_max = 6  # Increase maximum delay
   ```

2. **No lots found:** Some counties have few vacant lots. Try a different county.

3. **Playwright issues:** Reinstall browsers:
   ```bash
   playwright install --force chromium
   ```

### Slow Searches

Searches can take 2-5 minutes because:
- We add random delays to avoid detection
- Each lot requires a separate comp search
- Playwright renders full pages

### Excel Formulas Not Calculating

The formulas are included but won't calculate until you:
1. Open in Excel (not Google Sheets)
2. Enter values in the blue input cells
3. Press Enter or click elsewhere

## Deployment

### Option 1: Railway (Recommended)

1. Push code to GitHub
2. Connect Railway to your repo
3. Add build commands in Railway dashboard

### Option 2: VPS (DigitalOcean, Vultr, etc.)

1. SSH into your server
2. Clone the repo
3. Install dependencies
4. Use PM2 or systemd to keep backend running
5. Use nginx to serve frontend and proxy API

### Environment Variables for Production

```bash
# Backend
PORT=8000

# Frontend  
REACT_APP_API_URL=https://your-domain.com
```

## Known Limitations

1. **Zillow scraping is fragile:** If Zillow changes their HTML structure, the scraper may need updates.

2. **Distance calculation is approximate:** For accurate distances, integrate a geocoding API (Google Maps, Mapbox).

3. **Rate limiting:** Too many searches too fast may get your IP blocked. The built-in delays help prevent this.

4. **No HOA verification:** We filter for "no HOA" but Zillow's data isn't always accurate. Always verify manually.

## Support

If you encounter issues:

1. Check the browser console for frontend errors
2. Check the terminal running the backend for Python errors
3. Try a different county to see if the issue is county-specific
4. Increase delays if getting blocked

## License

Private use only. Not for redistribution.
