import os
import json
import re
from groq import Groq
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class LLMClient:
    def __init__(self, model="llama-3.3-70b-versatile", temperature=0):
        """Initialize FREE Groq LLM - Using current supported model"""
        self.model = model
        self.temperature = temperature
        
        # Get API key from environment
        self.api_key = os.getenv("GROQ_API_KEY")
        
        if not self.api_key:
            print("⚠️ WARNING: GROQ_API_KEY not found in .env file!")
            print("📝 Create .env file with: GROQ_API_KEY=gsk_your_key_here")
            self.api_key = "missing_key"
        
        try:
            self.client = Groq(api_key=self.api_key)
            # Test connection with a simple call
            test = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": "test"}],
                max_tokens=5
            )
            print(f"✅ Groq initialized with model: {self.model}")
        except Exception as e:
            print(f"⚠️ Groq init warning: {e}")
            self.client = None
    
    def ask(self, prompt, system_prompt="You are a helpful web automation assistant that returns concise, accurate responses."):
        """Send prompt to Groq and get response - FREE & FAST"""
        
        if not self.client:
            return "❌ Groq client not initialized. Check your API key and model."
        
        try:
            completion = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt}
                ],
                temperature=self.temperature,
                max_tokens=500
            )
            
            return completion.choices[0].message.content
            
        except Exception as e:
            error_msg = str(e)
            if "model_decommissioned" in error_msg:
                return "❌ Model deprecated. Please update to 'llama-3.3-70b-versatile' in LLMClient"
            elif "401" in error_msg:
                return "❌ Invalid Groq API Key"
            elif "429" in error_msg:
                return "❌ Rate limit exceeded"
            else:
                return f"❌ Groq Error: {error_msg[:100]}"
    
    def extract_json(self, prompt):
        """Get structured JSON response from Groq"""
        response = self.ask(prompt + "\nRespond ONLY with valid JSON. No explanations, no markdown, just raw JSON.")
        
        if response.startswith("❌"):
            return {"error": response, "action": "search", "query": prompt[:50]}
        
        try:
            # Clean the response
            cleaned = response.strip()
            if cleaned.startswith('```json'):
                cleaned = cleaned[7:]
            if cleaned.startswith('```'):
                cleaned = cleaned[3:]
            if cleaned.endswith('```'):
                cleaned = cleaned[:-3]
            
            # Find JSON pattern
            json_match = re.search(r'\{.*\}', cleaned, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
            return {"error": "No JSON found", "action": "search", "query": prompt[:50]}
        except Exception as e:
            return {"error": f"Failed to parse JSON: {e}", "action": "search", "query": prompt[:50]}

# Test it
if __name__ == "__main__":
    print("🚀 Testing Groq with current models...")
    
    # Test with recommended model
    llm = LLMClient(model="llama-3.3-70b-versatile")
    
    if llm.client:
        response = llm.ask("Say 'Groq is working with Llama 3.3!'")
        print(f"✅ {response}")
        
        # Test JSON extraction
        json_response = llm.extract_json("Extract action: 'Go to amazon.com'")
        print(f"✅ JSON: {json_response}")
    else:
        print("❌ Please check your configuration")