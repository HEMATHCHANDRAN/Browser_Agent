from utils.dom_parser import DOMParser
from utils.llm_client import LLMClient

class SmartSelector:
    def __init__(self, page):
        self.page = page
        self.parser = DOMParser(page)
        self.llm = LLMClient()
    
    def find_element(self, goal, element_description):
        """Find element using multiple strategies + LLM fallback"""
        print(f"🔍 Finding element for: '{goal}'")
        
        # Strategy 1: Try by visible text
        selector = self._try_by_text(element_description)
        if selector:
            print(f"✅ Found by text: {selector}")
            return selector
        
        # Strategy 2: Try common patterns
        selector = self._try_common_patterns(goal)
        if selector:
            print(f"✅ Found by pattern: {selector}")
            return selector
        
        # Strategy 3: Try by placeholder
        selector = self._try_by_placeholder(element_description)
        if selector:
            print(f"✅ Found by placeholder: {selector}")
            return selector
        
        # Strategy 4: Try by aria-label
        selector = self._try_by_aria_label(element_description)
        if selector:
            print(f"✅ Found by aria-label: {selector}")
            return selector
        
        # Strategy 5: Try by name attribute
        selector = self._try_by_name(element_description)
        if selector:
            print(f"✅ Found by name: {selector}")
            return selector
        
        # Strategy 6: Use LLM to guess from page structure
        selector = self._try_llm_guess(goal)
        if selector:
            print(f"✅ Found by LLM: {selector}")
            return selector
        
        print("❌ Could not find element")
        return None
    
    def _try_by_text(self, text):
        """Find element containing specific text"""
        if not text:
            return None
        
        try:
            # Try exact text match
            element = self.page.get_by_text(text, exact=True).first
            if element.count() > 0:
                return f'text={text}'
            
            # Try partial match
            element = self.page.get_by_text(text).first
            if element.count() > 0:
                return f'text={text}'
            
            # Try case-insensitive match
            element = self.page.get_by_text(text, exact=False).first
            if element.count() > 0:
                return f'text={text}'
        except:
            pass
        
        return None
    
    def _try_by_placeholder(self, description):
        """Find input by placeholder text"""
        try:
            # Try direct placeholder match
            selector = f'input[placeholder*="{description}" i]'
            if self.page.locator(selector).count() > 0:
                return selector
            
            # Try textarea placeholder
            selector = f'textarea[placeholder*="{description}" i]'
            if self.page.locator(selector).count() > 0:
                return selector
        except:
            pass
        return None
    
    def _try_by_aria_label(self, description):
        """Find element by aria-label"""
        try:
            selector = f'[aria-label*="{description}" i]'
            if self.page.locator(selector).count() > 0:
                return selector
        except:
            pass
        return None
    
    def _try_by_name(self, description):
        """Find element by name attribute"""
        try:
            # Common search-related names
            search_terms = ['q', 'query', 'search', 's', 'field-keywords']
            for term in search_terms:
                selector = f'[name="{term}"]'
                if self.page.locator(selector).count() > 0:
                    return selector
        except:
            pass
        return None
    
    def _try_common_patterns(self, goal):
        """Try common selector patterns based on goal"""
        patterns = {
            'search': [
                'input[type="search"]',
                'input[name="q"]',
                'textarea[name="q"]',
                'input[name="query"]',
                'input[name="search"]',
                'input[name="s"]',
                'input[placeholder*="search" i]',
                'input[aria-label*="search" i]',
                'textarea[aria-label*="search" i]',
                'input[id*="search" i]',
                'input[class*="search" i]',
                '#search',
                '.search-box',
                '.search-input',
                '.SearchBox',
                '#twotabsearchtextbox',  # Amazon
                'input[name="field-keywords"]',  # Amazon
                'input[name="search_query"]',  # YouTube
                '//input[@type="search"]',
                '//input[@name="q"]',
                '//textarea[@name="q"]'
            ],
            'add to cart': [
                'button:has-text("add to cart")',
                'input[value*="add to cart" i]',
                '[aria-label*="add to cart" i]',
                '#add-to-cart-button',
                'input[name*="add-to-cart"]',
                'button:has-text("Add to Cart")',
                'span:has-text("Add to Cart")',
                '//button[contains(text(), "Add to Cart")]',
                '//input[@value="Add to Cart"]'
            ],
            'checkout': [
                'button:has-text("checkout")',
                'a:has-text("checkout")',
                '[aria-label*="checkout" i]',
                '#checkout',
                'input[value*="checkout" i]',
                'button:has-text("Proceed to Checkout")',
                'a:has-text("Proceed to Checkout")'
            ],
            'next': [
                'button:has-text("next")',
                'a:has-text("next")',
                '[aria-label*="next" i]',
                'a:has-text("→")',
                'button:has-text(">")',
                '.next',
                '#next',
                '//a[contains(text(), "Next")]'
            ],
            'submit': [
                'button[type="submit"]',
                'input[type="submit"]',
                'button:has-text("submit")',
                'button:has-text("search")',
                'button:has-text("go")',
                'input[value="Search"]',
                '//button[@type="submit"]'
            ],
            'sign in': [
                'a:has-text("sign in")',
                'button:has-text("sign in")',
                'a:has-text("login")',
                '[aria-label*="sign in" i]',
                '#signin',
                '.signin',
                '//a[contains(text(), "Sign In")]'
            ],
            'buy now': [
                'button:has-text("buy now")',
                'input[value*="buy now" i]',
                '[aria-label*="buy now" i]',
                '#buy-now',
                '//button[contains(text(), "Buy Now")]'
            ],
            'continue': [
                'button:has-text("continue")',
                'a:has-text("continue")',
                '[aria-label*="continue" i]',
                '#continue',
                '//button[contains(text(), "Continue")]'
            ]
        }
        
        goal_lower = goal.lower()
        for key, selector_list in patterns.items():
            if key in goal_lower:
                print(f"  Trying {key} patterns")
                for selector in selector_list:
                    try:
                        if selector.startswith('//'):
                            if self.page.locator(selector).count() > 0:
                                return selector
                        else:
                            if self.page.locator(selector).count() > 0:
                                return selector
                    except:
                        continue
        
        # Also try to match individual words in the goal
        words = goal_lower.split()
        for word in words:
            if word in patterns:
                for selector in patterns[word]:
                    try:
                        if selector.startswith('//'):
                            if self.page.locator(selector).count() > 0:
                                return selector
                        else:
                            if self.page.locator(selector).count() > 0:
                                return selector
                    except:
                        continue
        
        return None
    
    def _try_llm_guess(self, goal):
        """Ask LLM to identify correct element from page structure"""
        try:
            elements = self.parser.get_interactive_elements()
            
            if not elements:
                return None
            
            # Simplify for LLM - limit to first 20 elements
            element_summary = []
            for i, el in enumerate(elements[:20]):
                if el['type'] == 'button':
                    text = el.get('text', '')[:40]
                    element_summary.append(f"[{i}] Button: '{text}'")
                else:
                    placeholder = el.get('placeholder', '')[:30]
                    name = el.get('name', '')[:20]
                    desc = placeholder if placeholder else name
                    element_summary.append(f"[{i}] Input: '{desc}'")
            
            prompt = f"""
Task: {goal}

On this webpage, which element should I interact with?
Available elements:
{chr(10).join(element_summary)}

Return ONLY the index number of the correct element.
If none match, return -1.
"""
            
            response = self.llm.ask(prompt)
            try:
                # Try to extract number from response
                import re
                numbers = re.findall(r'\d+', response)
                if numbers:
                    index = int(numbers[0])
                    if 0 <= index < len(elements):
                        return elements[index]['selector']
            except:
                pass
        except Exception as e:
            print(f"LLM guess failed: {e}")
        
        return None
    
    def heal_selector(self, failed_selector, goal):
        """When a selector fails, find alternative"""
        print(f"⚠️ Selector failed: {failed_selector}")
        print("🩺 Attempting to heal...")
        
        # Try to find the same element using different method
        return self.find_element(goal, failed_selector)
    
    def get_all_selectors_for_element(self, element_description):
        """Generate multiple possible selectors for an element"""
        selectors = []
        
        # Try by text
        text_selector = self._try_by_text(element_description)
        if text_selector:
            selectors.append(text_selector)
        
        # Try by placeholder
        placeholder_selector = self._try_by_placeholder(element_description)
        if placeholder_selector:
            selectors.append(placeholder_selector)
        
        # Try by aria-label
        aria_selector = self._try_by_aria_label(element_description)
        if aria_selector:
            selectors.append(aria_selector)
        
        # Try common patterns
        pattern_selector = self._try_common_patterns(element_description)
        if pattern_selector:
            selectors.append(pattern_selector)
        
        return selectors

# Test the selector
if __name__ == "__main__":
    from playwright.sync_api import sync_playwright
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto('https://www.google.com')
        
        selector = SmartSelector(page)
        result = selector.find_element("search for something", "search box")
        print(f"Selector result: {result}")
        
        browser.close()