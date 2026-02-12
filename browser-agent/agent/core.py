from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError
from utils.llm_client import LLMClient
from agent.selector import SmartSelector
from agent.executor import ActionExecutor
import time
import urllib.parse

class BrowserAgent:
    def __init__(self, headless=False):
        self.playwright = None
        self.browser = None
        self.page = None
        # Use Groq with Llama 3.3 - FAST & FREE
        self.llm = LLMClient(model="llama-3.3-70b-versatile")
        self.headless = headless
        self.selector = None
        self.executor = None
        self.current_url = None
        self.task_history = []
    
    def start(self):
        """Launch browser with a friendly start page"""
        try:
            self.playwright = sync_playwright().start()
            self.browser = self.playwright.chromium.launch(
                headless=self.headless,
                args=['--start-maximized', '--disable-blink-features=AutomationControlled']
            )
            self.page = self.browser.new_page()
            self.page.set_viewport_size({"width": 1280, "height": 800})
            
            # Set a realistic user agent
            self.page.set_extra_http_headers({
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept-Language': 'en-US,en;q=0.9',
                'Accept-Encoding': 'gzip, deflate, br',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1'
            })
            
            # Stealth mode - hide automation
            self.page.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
            """)
            
            self.selector = SmartSelector(self.page)
            self.executor = ActionExecutor(self.page)
            
            # Open a welcome page instead of blank
            self.page.goto("about:blank")
            self.page.set_content("""
            <!DOCTYPE html>
            <html>
            <head>
                <title>AI Browser Agent Ready</title>
                <style>
                    body { font-family: Arial, sans-serif; display: flex; justify-content: center; align-items: center; height: 100vh; margin: 0; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; text-align: center; }
                    .container { max-width: 800px; padding: 40px; border-radius: 20px; background: rgba(255,255,255,0.1); backdrop-filter: blur(10px); box-shadow: 0 8px 32px rgba(0,0,0,0.1); }
                    h1 { font-size: 2.8em; margin-bottom: 20px; animation: fadeIn 1s; }
                    p { font-size: 1.3em; line-height: 1.6; opacity: 0.95; }
                    .badge { display: inline-block; padding: 8px 20px; background: rgba(255,255,255,0.2); border-radius: 50px; margin-top: 20px; font-size: 1em; }
                    @keyframes fadeIn { from { opacity: 0; transform: translateY(-20px); } to { opacity: 1; transform: translateY(0); } }
                </style>
            </head>
            <body>
                <div class="container">
                    <h1>🤖 AI Browser Agent</h1>
                    <p>✅ Ready to automate!<br>Enter your command in the Gradio UI</p>
                    <p>⚡ Powered by Groq Llama 3.3 - 500 tokens/sec FREE!</p>
                    <span class="badge">🎯 Try: "Go to amazon.com"</span>
                </div>
            </body>
            </html>
            """)
            
            print("✅ Browser started with welcome page")
            return self
        except Exception as e:
            print(f"❌ Failed to start browser: {e}")
            raise
    
    def stop(self):
        """Close browser"""
        try:
            if self.page and not self.page.is_closed():
                self.page.close()
            if self.browser:
                self.browser.close()
            if self.playwright:
                self.playwright.stop()
            print("🛑 Browser stopped")
        except Exception as e:
            print(f"Error stopping browser: {e}")
    
    def is_browser_alive(self):
        """Check if browser and page are still alive"""
        try:
            if self.page and not self.page.is_closed():
                # Quick health check
                self.page.evaluate('1 + 1')
                return True
        except:
            pass
        return False
    
    def _extract_intent(self, command):
        """Extract structured intent from natural language command using Groq"""
        
        system_prompt = """You are a precise web automation parser. 
Your task is to extract structured actions from user commands.
Always respond with valid JSON only. No explanations, no markdown, no code blocks."""

        prompt = f"""Parse this web automation command into JSON format.

Command: "{command}"

Valid actions: navigate, search, click, type

RULES:
1. "navigate" - for going to websites (extract URL)
2. "search" - for searching products/info (extract query)
3. "click" - for clicking buttons/links (extract target)
4. "type" - for typing into fields (extract text AND target)

Return EXACTLY this format with NO other text:
{{"action": "...", "url": null or "string", "query": null or "string", "target": null or "string", "text": null or "string"}}

EXAMPLES:
Input: "Go to amazon.com"
Output: {{"action": "navigate", "url": "amazon.com", "query": null, "target": null, "text": null}}

Input: "Search for iPhone 15"
Output: {{"action": "search", "url": null, "query": "iPhone 15", "target": null, "text": null}}

Input: "Click add to cart"
Output: {{"action": "click", "url": null, "query": null, "target": "add to cart", "text": null}}

Input: "Type python books in search box"
Output: {{"action": "type", "url": null, "query": null, "target": "search box", "text": "python books"}}

Now parse this command: "{command}"
Output JSON:"""
        
        try:
            result = self.llm.extract_json(prompt)
            
            if isinstance(result, dict) and 'action' in result:
                result.setdefault('url', None)
                result.setdefault('query', None)
                result.setdefault('target', None)
                result.setdefault('text', None)
                
                print(f"🎯 Groq parsed: {result['action']} → {result}")
                return result
            else:
                print(f"⚠️ Groq returned invalid format, using fallback")
                return self._extract_intent_fallback(command)
                
        except Exception as e:
            print(f"⚠️ Groq extraction failed: {e}, using fallback")
            return self._extract_intent_fallback(command)
    
    def _extract_intent_fallback(self, command):
        """Rule-based fallback when Groq API is unavailable"""
        cmd = command.lower().strip()
        
        # Remove common prefixes
        cmd = cmd.replace('please', '').replace('can you', '').replace('i want to', '').strip()
        
        # Navigation
        if 'go to ' in cmd or 'navigate to ' in cmd or 'open ' in cmd:
            if 'go to ' in cmd:
                url = cmd.split('go to ')[-1]
            elif 'navigate to ' in cmd:
                url = cmd.split('navigate to ')[-1]
            else:
                url = cmd.split('open ')[-1]
            
            url = url.split()[0]
            url = url.replace('https://', '').replace('http://', '').replace('www.', '')
            if '.' not in url:
                url = url + '.com'
                
            return {"action": "navigate", "url": url, "query": None, "target": None, "text": None}
        
        # Search
        if 'search for ' in cmd or 'find ' in cmd:
            if 'search for ' in cmd:
                query = cmd.split('search for ')[-1]
            else:
                query = cmd.split('find ')[-1]
            
            for site in [' on amazon', ' on flipkart', ' on google']:
                if site in query:
                    query = query.split(site)[0]
                    
            return {"action": "search", "url": None, "query": query.strip(), "target": None, "text": None}
        
        # Click
        if 'click ' in cmd:
            target = cmd.split('click ')[-1]
            return {"action": "click", "url": None, "query": None, "target": target.strip(), "text": None}
        
        # Type
        if 'type ' in cmd:
            if ' in ' in cmd:
                parts = cmd.split('type ')[-1].split(' in ')
                if len(parts) == 2:
                    text, target = parts
                    return {"action": "type", "url": None, "query": None, "target": target.strip(), "text": text.strip()}
            else:
                text = cmd.split('type ')[-1]
                return {"action": "type", "url": None, "query": None, "target": "search box", "text": text.strip()}
        
        # Default
        return {"action": "search", "url": None, "query": command, "target": None, "text": None}
    
    def _handle_navigation(self, intent):
        """Navigate to URL with robust error handling"""
        url = intent.get('url', '')
        if not url:
            return "❌ No URL provided"
        
        # Check if browser is alive
        if not self.is_browser_alive():
            return "❌ Browser is closed. Please restart agent."
        
        # Clean the URL
        url = url.strip().lower()
        url = url.replace('https://', '').replace('http://', '').replace('www.', '')
        
        # List of URLs to try
        urls_to_try = [
            f"https://www.{url}",
            f"https://{url}",
            f"http://www.{url}",
            f"http://{url}",
        ]
        
        # Special case for Amazon
        if 'amazon' in url:
            urls_to_try = [
                "https://www.amazon.com",
                "https://amazon.com",
                "https://www.amazon.co.uk",
                "https://www.amazon.ca",
                "https://www.amazon.de"
            ]
        elif 'google' in url:
            urls_to_try = [
                "https://www.google.com",
                "https://google.com"
            ]
        elif 'flipkart' in url:
            urls_to_try = [
                "https://www.flipkart.com",
                "https://flipkart.com"
            ]
        elif 'youtube' in url:
            urls_to_try = [
                "https://www.youtube.com",
                "https://youtube.com"
            ]
        
        for test_url in urls_to_try:
            try:
                print(f"🔄 Trying: {test_url}")
                
                # Navigate with timeout
                self.page.goto(test_url, timeout=30000, wait_until='domcontentloaded')
                
                # Wait for page to stabilize
                self.page.wait_for_timeout(2000)
                
                # Verify page loaded
                title = self.page.title()
                content_length = len(self.page.content())
                
                if content_length > 1000:
                    self.current_url = test_url
                    return f"✅ Navigated to {test_url} - {title[:50]}"
                else:
                    print(f"⚠️ Page loaded but content might be empty")
                    
            except Exception as e:
                print(f"❌ Failed: {test_url} - {str(e)[:50]}")
                continue
        
        return f"❌ Could not connect to any variation of '{url}'. Check your internet connection."
    
    def _handle_search(self, intent):
        """Perform search on current page - Optimized for Google and Amazon"""
        query = intent.get('query', '')
        if not query:
            return "❌ No search query provided"
        
        if not self.is_browser_alive():
            return "❌ Browser is closed. Please restart agent."
        
        current_url = self.page.url.lower()
        print(f"🔍 Current page: {current_url}")
        print(f"🔎 Searching for: '{query}'")
        
        # ===== GOOGLE SPECIAL HANDLING =====
        if 'google.com' in current_url:
            print("🔍 Detected Google.com - using optimized search")
            try:
                # Wait for page to fully load
                self.page.wait_for_load_state('networkidle', timeout=5000)
                self.page.wait_for_timeout(1000)
                
                # STRATEGY 1: Try the new Google AI Mode search box (textarea)
                selectors = [
                    'textarea[name="q"]',           # Google's new main search
                    'input[name="q"]',              # Old Google search
                    'textarea[aria-label*="search" i]',
                    'input[aria-label*="search" i]',
                    'textarea[aria-label*="Search" i]',
                    'input[aria-label*="Search" i]',
                    '//textarea[@name="q"]',
                    '//input[@name="q"]',
                    '[aria-label="Search"]',
                    '[aria-label*="search" i]'
                ]
                
                for selector in selectors:
                    try:
                        print(f"  Trying selector: {selector}")
                        if selector.startswith('//'):
                            search_box = self.page.locator(selector).first
                        else:
                            search_box = self.page.locator(selector).first
                        
                        if search_box.count() > 0:
                            # Click to focus
                            search_box.click(timeout=2000)
                            self.page.wait_for_timeout(500)
                            
                            # Clear and fill
                            search_box.fill("", timeout=2000)
                            self.page.wait_for_timeout(200)
                            search_box.fill(query, timeout=2000)
                            self.page.wait_for_timeout(500)
                            
                            # Submit
                            search_box.press('Enter')
                            self.page.wait_for_load_state('networkidle', timeout=5000)
                            return f"✅ Searched Google for '{query}'"
                    except Exception as e:
                        print(f"  Selector failed: {e}")
                        continue
                
                # STRATEGY 2: Try keyboard shortcut (press '/' to focus search)
                try:
                    print("  Trying keyboard shortcut '/'")
                    self.page.keyboard.press('/')
                    self.page.wait_for_timeout(800)
                    self.page.keyboard.type(query, delay=50)
                    self.page.wait_for_timeout(500)
                    self.page.keyboard.press('Enter')
                    self.page.wait_for_load_state('networkidle', timeout=5000)
                    return f"✅ Searched Google for '{query}' using keyboard"
                except Exception as e:
                    print(f"  Keyboard shortcut failed: {e}")
                
                # STRATEGY 3: Navigate directly to search results page
                try:
                    print("  Trying direct navigation")
                    encoded_query = urllib.parse.quote(query)
                    search_url = f"https://www.google.com/search?q={encoded_query}"
                    self.page.goto(search_url, timeout=15000, wait_until='networkidle')
                    return f"✅ Direct Google search for '{query}'"
                except Exception as e:
                    print(f"  Direct search failed: {e}")
                
            except Exception as e:
                print(f"❌ Google search error: {e}")
        
        # ===== AMAZON SPECIAL HANDLING =====
        elif 'amazon' in current_url:
            print("🛒 Detected Amazon - using optimized search")
            try:
                # Amazon search box selectors
                selectors = [
                    'input#twotabsearchtextbox',
                    'input[name="field-keywords"]',
                    'input[aria-label*="search" i]',
                    'input[placeholder*="search" i]',
                    '#twotabsearchtextbox',
                    '//input[@id="twotabsearchtextbox"]',
                    'input[type="text"][name="field-keywords"]'
                ]
                
                for selector in selectors:
                    try:
                        print(f"  Trying Amazon selector: {selector}")
                        if selector.startswith('//'):
                            search_box = self.page.locator(selector).first
                        else:
                            search_box = self.page.locator(selector).first
                        
                        if search_box.count() > 0:
                            search_box.click(timeout=2000)
                            self.page.wait_for_timeout(500)
                            search_box.fill(query, timeout=2000)
                            self.page.wait_for_timeout(500)
                            search_box.press('Enter')
                            self.page.wait_for_load_state('networkidle', timeout=5000)
                            return f"✅ Searched Amazon for '{query}'"
                    except Exception as e:
                        print(f"  Selector failed: {e}")
                        continue
            except Exception as e:
                print(f"❌ Amazon search error: {e}")
        
        # ===== YOUTUBE SPECIAL HANDLING =====
        elif 'youtube' in current_url:
            print("🎬 Detected YouTube - using optimized search")
            try:
                selectors = [
                    'input[name="search_query"]',
                    'input[id="search"]',
                    'input[aria-label*="search" i]',
                    '#search',
                    '//input[@id="search"]'
                ]
                
                for selector in selectors:
                    try:
                        print(f"  Trying YouTube selector: {selector}")
                        if selector.startswith('//'):
                            search_box = self.page.locator(selector).first
                        else:
                            search_box = self.page.locator(selector).first
                        
                        if search_box.count() > 0:
                            search_box.click(timeout=2000)
                            self.page.wait_for_timeout(500)
                            search_box.fill(query, timeout=2000)
                            self.page.wait_for_timeout(500)
                            search_box.press('Enter')
                            self.page.wait_for_load_state('networkidle', timeout=5000)
                            return f"✅ Searched YouTube for '{query}'"
                    except:
                        continue
            except:
                pass
        
        # ===== GENERAL SEARCH (ALL OTHER SITES) =====
        print("🔎 Using general search strategy")
        
        # Comprehensive list of search box selectors
        selectors = [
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
            'input[type="text"]:first-of-type',
            '//input[@type="search"]',
            '//input[@name="q"]',
            '//textarea[@name="q"]',
            '//input[@id="search"]'
        ]
        
        for selector in selectors:
            try:
                print(f"  Trying general selector: {selector}")
                if selector.startswith('//'):
                    element = self.page.locator(selector).first
                else:
                    element = self.page.locator(selector).first
                
                if element.count() > 0:
                    # Click to focus
                    element.click(timeout=2000)
                    self.page.wait_for_timeout(300)
                    
                    # Clear and fill
                    element.fill("", timeout=2000)
                    self.page.wait_for_timeout(200)
                    element.fill(query, timeout=2000)
                    self.page.wait_for_timeout(300)
                    
                    # Submit
                    element.press('Enter')
                    self.page.wait_for_load_state('networkidle', timeout=5000)
                    return f"✅ Searched for '{query}'"
            except Exception as e:
                print(f"  Selector failed: {e}")
                continue
        
        # Try LLM-based element finding as last resort
        print("  Trying LLM-based element finding")
        selector = self.selector.find_element("search for products", "search box, search input")
        if selector:
            if self.executor.type_text(selector, query):
                self.executor.press_key('Enter')
                return f"✅ Searched for '{query}' using smart selector"
        
        # Ultimate fallback - if on Google, do direct search
        if 'google' in current_url:
            try:
                print("  Ultimate fallback: direct Google search")
                encoded_query = urllib.parse.quote(query)
                self.page.goto(f"https://www.google.com/search?q={encoded_query}", timeout=10000)
                return f"✅ Direct Google search for '{query}'"
            except Exception as e:
                print(f"  Fallback failed: {e}")
        
        return "❌ Could not find search box on this page"
    
    def _handle_click(self, intent):
        """Click on element"""
        target = intent.get('target', '')
        if not target:
            return "❌ No target provided for click"
        
        if not self.is_browser_alive():
            return "❌ Browser is closed. Please restart agent."
        
        print(f"🖱️ Trying to click: '{target}'")
        
        # Try direct text matching
        try:
            self.page.get_by_text(target, exact=False).first.click(timeout=3000)
            return f"✅ Clicked '{target}'"
        except:
            pass
        
        # Try common button patterns
        selectors = [
            f'button:has-text("{target}")',
            f'a:has-text("{target}")',
            f'input[value="{target}"]',
            f'[aria-label*="{target}" i]',
            f'[title*="{target}" i]',
            f'//*[contains(text(), "{target}")]',
            f'button:has-text("{target.lower()}")',
            f'a:has-text("{target.lower()}")'
        ]
        
        for selector in selectors:
            try:
                print(f"  Trying selector: {selector}")
                if selector.startswith('//'):
                    self.page.locator(selector).first.click(timeout=2000)
                else:
                    self.page.click(selector, timeout=2000)
                return f"✅ Clicked '{target}'"
            except:
                continue
        
        # Try LLM-based element finding
        selector = self.selector.find_element(f"click {target}", target)
        if selector and self.executor.click(selector):
            return f"✅ Clicked '{target}' using smart selector"
        
        return f"❌ Could not find '{target}' to click"
    
    def _handle_type(self, intent):
        """Type text into input field"""
        target = intent.get('target', '')
        text = intent.get('text', '')
        
        if not text:
            return "❌ No text provided to type"
        
        if not self.is_browser_alive():
            return "❌ Browser is closed. Please restart agent."
        
        # If no target specified, assume search box
        if not target:
            target = "search box"
        
        print(f"⌨️ Typing '{text}' into '{target}'")
        
        # Try common input selectors
        selectors = [
            f'input[placeholder*="{target}" i]',
            f'input[name*="{target}" i]',
            f'textarea[placeholder*="{target}" i]',
            'input[type="text"]',
            'input[type="search"]',
            'textarea',
            f'//input[@placeholder="{target}"]',
            f'//input[@name="{target}"]'
        ]
        
        for selector in selectors:
            try:
                print(f"  Trying selector: {selector}")
                if selector.startswith('//'):
                    self.page.locator(selector).first.fill(text, timeout=2000)
                else:
                    self.page.fill(selector, text, timeout=2000)
                return f"✅ Typed '{text}' into {target}"
            except:
                continue
        
        # Try LLM-based element finding
        selector = self.selector.find_element(f"type into {target}", target)
        if selector and self.executor.type_text(selector, text):
            return f"✅ Typed '{text}' into {target} using smart selector"
        
        return f"❌ Could not find {target} to type into"
    
    def process_command(self, command):
        """Main entry point - process natural language command"""
        if not self.page:
            return "❌ Browser not started. Click 'Start Agent' first."
        
        if not self.is_browser_alive():
            return "❌ Browser window was closed. Please click 'Start Agent' again."
        
        print(f"\n📝 Processing: '{command}'")
        
        # Extract intent using Groq
        intent = self._extract_intent(command)
        
        # Execute based on action type
        action = intent.get('action', '')
        
        try:
            if action == 'navigate':
                result = self._handle_navigation(intent)
            elif action == 'search':
                result = self._handle_search(intent)
            elif action == 'click':
                result = self._handle_click(intent)
            elif action == 'type':
                result = self._handle_type(intent)
            else:
                intent['action'] = 'search'
                intent['query'] = command
                result = self._handle_search(intent)
        except Exception as e:
            if "closed" in str(e).lower():
                return "❌ Browser was closed. Please restart the agent."
            else:
                return f"❌ Error: {str(e)}"
        
        # Record to history
        self.task_history.append({
            'command': command,
            'intent': intent,
            'result': result,
            'url': self.page.url if self.page and not self.page.is_closed() else None,
            'timestamp': time.time()
        })
        
        return result
    
    def get_page_summary(self):
        """Get current page information"""
        if not self.page or self.page.is_closed():
            return "No active page"
        
        try:
            return {
                'url': self.page.url,
                'title': self.page.title(),
                'content_length': len(self.page.content())
            }
        except:
            return "Unable to get page info"

# Test the agent
if __name__ == "__main__":
    agent = BrowserAgent(headless=False)
    agent.start()
    time.sleep(2)
    
    # Test commands
    test_commands = [
        "Go to google.com",
        "Search for Python programming"
    ]
    
    for cmd in test_commands:
        result = agent.process_command(cmd)
        print(f"Result: {result}")
        time.sleep(3)
    
    agent.stop()