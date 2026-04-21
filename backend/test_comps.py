from playwright.sync_api import sync_playwright
import json
import os
import re

with sync_playwright() as p:
    browser = p.firefox.launch(headless=False)
    context = browser.new_context()
    
    if os.path.exists("zillow_cookies.json"):
        with open("zillow_cookies.json", "r") as f:
            cookies = json.load(f)
        context.add_cookies(cookies)
    
    page = context.new_page()
    
    # Try a city from Polk County
    city = "Lakeland"
    url = f"https://www.zillow.com/{city.lower()}-fl/sold/"
    
    print(f"Going to: {url}")
    page.goto(url, timeout=60000)
    
    print("\n⏳ Solve CAPTCHA if needed, press ENTER when you see listings...\n")
    input()
    
    cards = page.query_selector_all('article[data-test="property-card"]')
    print(f"Found {len(cards)} sold homes\n")
    
    for i, card in enumerate(cards[:5]):
        all_text = card.inner_text()
        
        # Parse sqft
        sqft_match = re.search(r'([\d,]+)\s*sqft', all_text, re.IGNORECASE)
        sqft = float(sqft_match.group(1).replace(',', '')) if sqft_match else None
        
        # Parse beds/baths
        bed_match = re.search(r'(\d+)\s*(?:bds?|beds?)', all_text, re.IGNORECASE)
        beds = int(bed_match.group(1)) if bed_match else None
        
        print(f"Card {i+1}:")
        print(f"  Sqft: {sqft}")
        print(f"  Beds: {beds}")
        print(f"  Would pass filter (sqft >= 2000): {sqft and sqft >= 2000}")
        print(f"  Text: {all_text[:150]}...")
        print()
    
    browser.close()