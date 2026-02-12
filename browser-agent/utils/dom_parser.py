from playwright.sync_api import Page

class DOMParser:
    def __init__(self, page: Page):
        self.page = page
    
    def get_interactive_elements(self):
        """Get all clickable and input elements from current page"""
        elements = []
        
        # Get all buttons
        buttons = self.page.query_selector_all('button, input[type="button"], input[type="submit"], a[href]')
        for btn in buttons:
            try:
                elements.append({
                    'type': 'button',
                    'text': btn.text_content() or btn.get_attribute('value') or '',
                    'html': btn.evaluate('el => el.outerHTML'),
                    'selector': self._generate_selector(btn)
                })
            except:
                continue
        
        # Get all input fields
        inputs = self.page.query_selector_all('input:not([type="button"]):not([type="submit"]), textarea, select')
        for inp in inputs:
            try:
                elements.append({
                    'type': 'input',
                    'placeholder': inp.get_attribute('placeholder') or '',
                    'name': inp.get_attribute('name') or '',
                    'selector': self._generate_selector(inp)
                })
            except:
                continue
        
        return elements
    
    def _generate_selector(self, element):
        """Generate a reliable selector for an element"""
        try:
            # Try data-testid first
            test_id = element.get_attribute('data-testid')
            if test_id:
                return f'[data-testid="{test_id}"]'
            
            # Try id
            element_id = element.get_attribute('id')
            if element_id:
                return f'#{element_id}'
            
            # Try aria-label
            aria = element.get_attribute('aria-label')
            if aria:
                return f'[aria-label="{aria}"]'
            
            # Fallback: text content for buttons
            text = element.text_content()
            if text and len(text.strip()) < 50:
                return f'text={text.strip()}'
            
            # Last resort: xpath by tag and position
            tag = element.evaluate('el => el.tagName.toLowerCase()')
            return f'xpath=//{tag}[contains(text(), "{text[:20]}")]' if text else None
        except:
            return None
    
    def get_page_summary(self):
        """Get simplified page structure for LLM"""
        try:
            title = self.page.title()
            url = self.page.url
            elements = self.get_interactive_elements()
            
            summary = f"Page: {title}\nURL: {url}\n"
            summary += f"Interactive elements: {len(elements)}\n"
            
            # List key elements
            for i, el in enumerate(elements[:10]):  # Limit to 10
                if el['type'] == 'button':
                    summary += f"{i+1}. Button: '{el['text']}'\n"
                else:
                    summary += f"{i+1}. Input: '{el.get('placeholder', 'no label')}'\n"
            
            return summary
        except:
            return "Unable to parse page"

# Test it
if __name__ == "__main__":
    from playwright.sync_api import sync_playwright
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto('https://www.google.com')
        
        parser = DOMParser(page)
        summary = parser.get_page_summary()
        print("✅ DOM Parser working:\n", summary)
        
        browser.close()