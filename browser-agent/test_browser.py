from playwright.sync_api import sync_playwright

def test_playwright():
    print("🧪 Testing Playwright directly...")
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        page = browser.new_page()
        
        # Test 1: Google
        try:
            page.goto('https://google.com', timeout=10000)
            print("✅ Google works!")
        except Exception as e:
            print(f"❌ Google failed: {e}")
        
        # Test 2: Amazon
        try:
            page.goto('https://amazon.com', timeout=10000)
            print("✅ Amazon works!")
        except Exception as e:
            print(f"❌ Amazon failed: {e}")
        
        input("Press Enter to close browser...")
        browser.close()

if __name__ == "__main__":
    test_playwright()