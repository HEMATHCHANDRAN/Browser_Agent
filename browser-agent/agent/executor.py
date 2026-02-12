from playwright.sync_api import Page, TimeoutError

class ActionExecutor:
    def __init__(self, page: Page):
        self.page = page
    
    def click(self, selector):
        """Click element with fallback strategies"""
        try:
            if selector.startswith('text='):
                self.page.get_by_text(selector[5:]).first.click(timeout=5000)
            elif selector.startswith('xpath='):
                self.page.locator(selector[6:]).first.click(timeout=5000)
            else:
                self.page.click(selector, timeout=5000)
            return True
        except Exception as e:
            print(f"Click failed: {e}")
            return False
    
    def type_text(self, selector, text):
        """Type text into input"""
        try:
            if selector.startswith('text='):
                self.page.get_by_text(selector[5:]).first.fill(text, timeout=5000)
            else:
                self.page.fill(selector, text, timeout=5000)
            return True
        except Exception as e:
            print(f"Type failed: {e}")
            return False
    
    def press_key(self, key):
        """Press keyboard key"""
        try:
            self.page.keyboard.press(key)
            return True
        except:
            return False
    
    def wait(self, timeout=2000):
        """Wait for page to load"""
        self.page.wait_for_timeout(timeout)
    
    def screenshot(self, path='screenshot.png'):
        """Take screenshot"""
        try:
            self.page.screenshot(path=path)
            return path
        except:
            return None
    
    def get_text(self, selector):
        """Get text from element"""
        try:
            return self.page.text_content(selector)
        except:
            return None