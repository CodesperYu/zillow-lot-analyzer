from playwright.sync_api import sync_playwright
import json
import os

with sync_playwright() as p:
    browser = p.firefox.launch(headless=False)
    context = browser.new_context()
    
    # Load cookies
    if os.path.exists("zillow_cookies.json"):
        with open("zillow_cookies.json", "r") as f:
            cookies = json.load(f)
        context.add_cookies(cookies)
        print(f"Loaded {len(cookies)} cookies")
    
    page = context.new_page()
    page.goto("https://www.zillow.com/polk-county-fl/land/", timeout=60000)
    
    print("\n⏳ Solve CAPTCHA if needed, then press ENTER when you see listings...\n")
    input()
    
    cards = page.query_selector_all('article[data-test="property-card"]')
    print(f"Found {len(cards)} cards\n")
    
    # Examine first 2 cards in detail
    for i, card in enumerate(cards[:2]):
        print(f"{'='*60}")
        print(f"CARD {i+1}")
        print(f"{'='*60}")
        
        # Get all the HTML of this card
        html = card.inner_html()
        
        # Save HTML for inspection
        with open(f"card_{i+1}.html", "w") as f:
            f.write(html)
        print(f"Saved HTML to card_{i+1}.html")
        
        # Get all text content
        text = card.inner_text()
        print(f"\nAll text in card:\n{text}\n")
        
        # Try various selectors
        selectors = {
            'price': '[data-test="property-card-price"]',
            'address': '[data-test="property-card-addr"]',
            'details': '[data-test="property-card-details"]',
            'link': 'a[data-test="property-card-link"]',
            'any_link': 'a',
            'address_alt': 'address',
            'span': 'span',
        }
        
        print("Selector results:")
        for name, selector in selectors.items():
            el = card.query_selector(selector)
            if el:
                text_content = el.inner_text()[:100] if el else "NOT FOUND"
                print(f"  {name}: {text_content}")
            else:
                print(f"  {name}: NOT FOUND")
        
        print()
    
    browser.close()
    print("Done! Check card_1.html and card_2.html for full HTML")