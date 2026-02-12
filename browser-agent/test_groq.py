from utils.llm_client import LLMClient

def test_groq_speed():
    print("🚀 Testing Groq with Llama 3.3...")
    llm = LLMClient(model="llama-3.3-70b-versatile")
    
    commands = [
        "Go to amazon.com",
        "Search for Samsung Galaxy S23",
        "Click add to cart",
        "Type python books in search box"
    ]
    
    import time
    for cmd in commands:
        start = time.time()
        result = llm.extract_json(f"Extract action from: '{cmd}'")
        elapsed = (time.time() - start) * 1000
        print(f"✅ '{cmd[:20]}...' → {result} ({elapsed:.0f}ms)")
        
if __name__ == "__main__":
    test_groq_speed()