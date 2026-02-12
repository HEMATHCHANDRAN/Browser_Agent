from agent.core import BrowserAgent
import time

def test_agent():
    print("🚀 Testing agent directly without Gradio...")
    
    # Start agent
    agent = BrowserAgent(headless=False)
    agent.start()
    time.sleep(2)
    
    # Test navigation
    result = agent.process_command("Go to google.com")
    print(f"Result: {result}")
    
    time.sleep(3)
    
    # Test search
    result = agent.process_command("Search for Python programming")
    print(f"Result: {result}")
    
    time.sleep(3)
    
    # Stop agent
    agent.stop()
    print("✅ Test complete")

if __name__ == "__main__":
    test_agent()