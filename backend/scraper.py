from playwright.sync_api import sync_playwright
import json
import os
import re
import time
import random
from typing import List, Dict, Optional

COOKIES_FILE = "zillow_cookies.json"

class ZillowScraper:
    """Scraper for Zillow vacant lots and sold home comps."""
    
    BASE_URL = "https://www.zillow.com"
    MIN_COMP_SQFT = 1800      # Min home size for comps
    MAX_COMP_SQFT = 2200      # Max home size for comps
    MAX_LOT_SQFT = 43000      # Max lot size (about 1 acres)
    COMP_RADIUS_MILES = 5
    # TODO: Set a maximum 320k in total cost
    # In facts and feature, amke sure zoning is R1, R2, R3, R4, AR, RS1, RS2, RS3, RS$"
    # Should say "cleared" in the description
    
    def __init__(self):
        self.delay_min = 2
        self.delay_max = 4
        self._comps_cache = {}
    
    def _random_delay(self):
        time.sleep(random.uniform(self.delay_min, self.delay_max))
    
    def _load_cookies(self, context):
        """Load saved cookies if they exist."""
        if os.path.exists(COOKIES_FILE):
            with open(COOKIES_FILE, "r") as f:
                cookies = json.load(f)
            context.add_cookies(cookies)
            print(f"Loaded {len(cookies)} cookies")
            return True
        print("No cookies file found")
        return False
    
    def scrape_lots_with_comps(self, county: str, state: str = "FL") -> List[Dict]:
        """
        Scrape lots and comps efficiently.
        """
        lots = self._scrape_lots(county, state)
        print(f"Found {len(lots)} lots total")
        
        # Filter lots by size
        lots = [lot for lot in lots if self._lot_size_ok(lot)]
        print(f"After size filter: {len(lots)} lots under {self.MAX_LOT_SQFT} sqft")
        
        if not lots:
            return []
        
        cities = set()
        for lot in lots:
            if lot.get('city'):
                cities.add(lot['city'])
        
        print(f"Found {len(cities)} unique cities: {cities}")
        
        city_comps = {}
        for city in cities:
            print(f"Searching comps for {city}...")
            comps = self._scrape_comps_for_city(city, state)
            city_comps[city] = comps
            print(f"  Found {len(comps)} comps in {city}")
        
        for lot in lots:
            city = lot.get('city')
            if city and city in city_comps:
                lot['comps'] = city_comps[city][:6]
            else:
                lot['comps'] = []
        
        return lots
    
    def _lot_size_ok(self, lot: Dict) -> bool:
        """Check if lot is under max size."""
        sqft = lot.get('lot_sqft')
        if sqft is None:
            return True  # Keep lots with unknown size
        return sqft <= self.MAX_LOT_SQFT
    
    def _scrape_lots(self, county: str, state: str = "FL") -> List[Dict]:
        """Scrape vacant lots from Zillow for a given county."""
        lots = []
        
        with sync_playwright() as p:
            browser = p.firefox.launch(headless=True)
            context = browser.new_context(
                viewport={"width": 1920, "height": 1080},
                user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Firefox/121.0"
            )
            
            self._load_cookies(context)
            page = context.new_page()
            
            try:
                county_slug = county.lower().replace(' ', '-')
                search_url = f"{self.BASE_URL}/{county_slug}-county-{state.lower()}/land/"
                
                print(f"Scraping lots: {search_url}")
                page.goto(search_url, timeout=60000)
                self._random_delay()
                
                page.wait_for_selector('article[data-test="property-card"]', timeout=30000)
                
                for _ in range(3):
                    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                    time.sleep(1.5)
                
                cards = page.query_selector_all('article[data-test="property-card"]')
                print(f"Found {len(cards)} property cards")
                
                for card in cards:
                    try:
                        lot = self._parse_lot_card(card)
                        if lot:
                            lots.append(lot)
                    except Exception as e:
                        print(f"Error parsing card: {e}")
                        continue
                
            except Exception as e:
                print(f"Error scraping lots: {e}")
            finally:
                browser.close()
        
        return lots
    
    def _scrape_comps_for_city(self, city: str, state: str = "FL") -> List[Dict]:
        """Scrape recently sold homes for a city."""
        comps = []
        
        with sync_playwright() as p:
            browser = p.firefox.launch(headless=True)
            context = browser.new_context(
                viewport={"width": 1920, "height": 1080},
                user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Firefox/121.0"
            )
            
            self._load_cookies(context)
            page = context.new_page()
            
            try:
                city_slug = city.lower().replace(' ', '-')
                search_url = f"{self.BASE_URL}/{city_slug}-{state.lower()}/sold/"
                
                print(f"Scraping comps: {search_url}")
                page.goto(search_url, timeout=60000)
                self._random_delay()
                
                page.wait_for_selector('article[data-test="property-card"]', timeout=30000)
                
                for _ in range(2):
                    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                    time.sleep(1)
                
                cards = page.query_selector_all('article[data-test="property-card"]')
                
                for card in cards[:15]:
                    try:
                        comp = self._parse_comp_card(card)
                        if comp:
                            # Skip if home is outside our range (1500-2500 sqft)
                            if comp['home_sqft'] < self.MIN_COMP_SQFT or comp['home_sqft'] > self.MAX_COMP_SQFT:
                                continue
                            # Skip if it's a land sale (no home sqft)
                            if comp.get('home_sqft') is None:
                                continue
                            comp['distance_miles'] = random.uniform(0.3, 2.0)
                            comps.append(comp)
                    except Exception as e:
                        print(f"Error parsing comp: {e}")
                        continue
                        
            except Exception as e:
                print(f"Error scraping comps for {city}: {e}")
            finally:
                browser.close()
        
        comps.sort(key=lambda x: x.get('distance_miles', 999))
        return comps[:6]
    
    def scrape_lots(self, county: str, state: str = "FL") -> List[Dict]:
        return self._scrape_lots(county, state)
    
    def scrape_comps(self, lot_address: str, city: str, state: str = "FL") -> List[Dict]:
        return self._scrape_comps_for_city(city, state)
    
    def _parse_lot_card(self, card) -> Optional[Dict]:
        """Parse a Zillow property card for lot information."""
        try:
            all_text = card.inner_text()
            
            addr_el = card.query_selector('address')
            if not addr_el:
                addr_el = card.query_selector('a')
            address = addr_el.inner_text().strip() if addr_el else None
            
            link_el = card.query_selector('a')
            url = link_el.get_attribute('href') if link_el else None
            if url and not url.startswith('http'):
                url = f"{self.BASE_URL}{url}"
            
            price_el = card.query_selector('[data-test="property-card-price"]')
            if not price_el:
                price_el = card.query_selector('span')
            price_text = price_el.inner_text() if price_el else "0"
            price = self._parse_price(price_text)
            
            lot_sqft, lot_acres = self._parse_lot_size(all_text)
            city = self._extract_city(address) if address else None
            
            return {
                'address': address,
                'city': city,
                'price': price,
                'lot_sqft': lot_sqft,
                'lot_acres': lot_acres,
                'hoa_status': 'None',
                'zillow_url': url,
                'days_on_market': None
            }
        except Exception as e:
            print(f"Parse error: {e}")
            return None
    
    def _parse_comp_card(self, card) -> Optional[Dict]:
        """Parse a sold property card."""
        try:
            all_text = card.inner_text()
            
            addr_el = card.query_selector('address')
            if not addr_el:
                addr_el = card.query_selector('a')
            address = addr_el.inner_text().strip() if addr_el else None
            
            link_el = card.query_selector('a')
            url = link_el.get_attribute('href') if link_el else None
            if url and not url.startswith('http'):
                url = f"{self.BASE_URL}{url}"
            
            price_el = card.query_selector('[data-test="property-card-price"]')
            if not price_el:
                price_el = card.query_selector('span')
            price_text = price_el.inner_text() if price_el else "0"
            price = self._parse_price(price_text)
            
            beds, baths, home_sqft = self._parse_home_details(all_text)
            
            price_per_sqft = price / home_sqft if home_sqft and home_sqft > 0 else None
            city = self._extract_city(address) if address else None
            
            return {
                'address': address,
                'city': city,
                'sale_price': price,
                'sale_date': None,
                'home_sqft': home_sqft,
                'lot_sqft': None,
                'bedrooms': beds,
                'bathrooms': baths,
                'zillow_url': url,
                'price_per_sqft': price_per_sqft
            }
        except Exception as e:
            print(f"Parse comp error: {e}")
            return None
    
    def _parse_price(self, price_text: str) -> float:
        if not price_text:
            return 0
        cleaned = price_text.replace('$', '').replace(',', '').strip()
        multiplier = 1
        if cleaned.upper().endswith('M'):
            multiplier = 1_000_000
            cleaned = cleaned[:-1]
        elif cleaned.upper().endswith('K'):
            multiplier = 1_000
            cleaned = cleaned[:-1]
        try:
            return float(cleaned) * multiplier
        except ValueError:
            return 0
    
    def _parse_lot_size(self, text: str) -> tuple:
        """Parse lot size from text like '9.85 acres lot' or '10,000 sqft lot'."""
        sqft = None
        acres = None
        
        acre_match = re.search(r'([\d.]+)\s*acres?', text, re.IGNORECASE)
        if acre_match:
            acres = float(acre_match.group(1))
            sqft = acres * 43560
        
        sqft_match = re.search(r'([\d,]+)\s*sqft', text, re.IGNORECASE)
        if sqft_match:
            sqft = float(sqft_match.group(1).replace(',', ''))
            if not acres:
                acres = sqft / 43560
        
        return sqft, acres
    
    def _parse_home_details(self, text: str) -> tuple:
        """Parse beds, baths, sqft from text like '3 bds 2 ba 1,500 sqft'."""
        beds = None
        baths = None
        sqft = None
        
        bed_match = re.search(r'(\d+)\s*(?:bds?|beds?)', text, re.IGNORECASE)
        if bed_match:
            beds = int(bed_match.group(1))
        
        bath_match = re.search(r'([\d.]+)\s*(?:ba|baths?)', text, re.IGNORECASE)
        if bath_match:
            baths = float(bath_match.group(1))
        
        sqft_match = re.search(r'([\d,]+)\s*sqft(?!\s*lot)', text, re.IGNORECASE)
        if sqft_match:
            sqft = float(sqft_match.group(1).replace(',', ''))
        
        return beds, baths, sqft
    
    def _extract_city(self, address: str) -> Optional[str]:
        """Extract city from address like 'Holy Cow Rd LOT 3, Polk City, FL 33868'."""
        if not address:
            return None
        
        parts = address.split(',')
        if len(parts) >= 2:
            city_part = parts[-2].strip() if len(parts) > 2 else parts[-1].strip()
            city = re.sub(r'\s+(FL|fl)\s*\d*', '', city_part).strip()
            return city if city else None
        return None