import requests
import socket

def test_connection():
    print("🌐 Testing internet connection...")
    
    # Test DNS resolution
    try:
        ip = socket.gethostbyname('amazon.com')
        print(f"✅ DNS resolved: amazon.com → {ip}")
    except Exception as e:
        print(f"❌ DNS failed: {e}")
    
    # Test HTTP connection
    try:
        response = requests.get('https://amazon.com', timeout=5)
        print(f"✅ HTTP connected: Status {response.status_code}")
    except Exception as e:
        print(f"❌ HTTP failed: {e}")
    
    # Test Google
    try:
        response = requests.get('https://google.com', timeout=5)
        print(f"✅ Google connected: Status {response.status_code}")
    except Exception as e:
        print(f"❌ Google failed: {e}")

if __name__ == "__main__":
    test_connection()