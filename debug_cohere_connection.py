import os
import cohere
import socket
from dotenv import load_dotenv

# Load env vars
load_dotenv("persona_example/.env")

api_key = os.getenv("COHERE_API_KEY")
print(f"API Key present: {bool(api_key)}")
if api_key:
    print(f"API Key start: {api_key[:5]}...")

def check_dns(hostname):
    try:
        ip = socket.gethostbyname(hostname)
        print(f"DNS Resolution for {hostname}: {ip}")
        return True
    except Exception as e:
        print(f"DNS Resolution failed for {hostname}: {e}")
        return False

# Check Cohere API DNS
print("\nChecking DNS...")
check_dns("api.cohere.com")
check_dns("api.cohere.ai")

print("\nTesting Cohere ClientV2 Connection...")
try:
    client = cohere.ClientV2(api_key)
    # Try a simple chat to verify connection
    resp = client.chat(
        model="command-r-plus",
        messages=[{"role": "user", "content": "Hello"}]
    )
    print("Chat successful!")
    print(resp.message.content)
    
    print("\nTesting Embed...")
    resp = client.embed(
        texts=["hello"],
        model="embed-english-v3.0",
        input_type="search_document",
        embedding_types=["float"]
    )
    print("Embed successful!")
    
except Exception as e:
    print(f"\nConnection failed: {e}")
    import traceback
    traceback.print_exc()
