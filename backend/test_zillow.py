from playwright.sync_api import sync_playwright
import time

with sync_playwright() as p:
    browser = p.firefox.launch(headless=False)
    page = browser.new_page()
    
    url = "https://www.zillow.com/polk-county-fl/land/"
    print(f"Going to: {url}")
    
    page.goto(url, wait_until="networkidle", timeout=60000)
    
    print("\n⏳ If you see a CAPTCHA, solve it manually.")
    print("   Press ENTER when you see listings...\n")
    input()
    
    time.sleep(2)
    
    # Get all property cards
    cards = page.query_selector_all('article[data-test="property-card"]')
    print(f"Found {len(cards)} property cards\n")
    
    for i, card in enumerate(cards[:3]):  # Just first 3 for testing
        print(f"--- Card {i+1} ---")
        
        # Try different selectors for each piece of data
        # Price
        price_el = card.query_selector('[data-test="property-card-price"]')
        price = price_el.inner_text() if price_el else "NOT FOUND"
        print(f"Price: {price}")
        
        # Address
        addr_el = card.query_selector('[data-test="property-card-addr"]')
        address = addr_el.inner_text() if addr_el else "NOT FOUND"
        print(f"Address: {address}")
        
        # Link
        link_el = card.query_selector('a[data-test="property-card-link"]')
        if not link_el:
            link_el = card.query_selector('a')
        link = link_el.get_attribute('href') if link_el else "NOT FOUND"
        print(f"Link: {link}")
        
        # Details (lot size, etc)
        details_el = card.query_selector('[data-test="property-card-details"]')
        details = details_el.inner_text() if details_el else "NOT FOUND"
        print(f"Details: {details}")
        
        # Print all text content to see what's available
        all_text = card.inner_text()
        print(f"All text: {all_text[:200]}...")
        print()
    
    browser.close()
    print("Done!")