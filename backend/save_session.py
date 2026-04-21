from playwright.sync_api import sync_playwright
import os

SESSION_DIR = "zillow_session"

with sync_playwright() as p:
    # Create persistent browser context (saves cookies, localStorage, etc.)
    browser = p.firefox.launch(headless=False)
    context = browser.new_context()
    page = context.new_page()
    
    print("Opening Zillow...")
    page.goto("https://www.zillow.com/polk-county-fl/land/", timeout=60000)
    
    print("\n" + "="*50)
    print("INSTRUCTIONS:")
    print("1. Solve the CAPTCHA if you see one")
    print("2. Make sure you can see property listings")
    print("3. Press ENTER here to save the session")
    print("="*50 + "\n")
    input()
    
    # Save cookies
    cookies = context.cookies()
    
    import json
    with open("zillow_cookies.json", "w") as f:
        json.dump(cookies, f)
    
    print(f"✅ Saved {len(cookies)} cookies to zillow_cookies.json")
    
    browser.close()
    print("Done! You can now run searches without CAPTCHA.")