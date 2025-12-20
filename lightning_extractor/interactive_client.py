#!/usr/bin/env python3
"""
Interactive Python client for Persona Extraction API with SSE streaming.
"""

import requests
import json
import time
import threading
from typing import Optional, Dict, Any

class PersonaExtractionClient:
    """Interactive client for the Persona Extraction API."""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.session = requests.Session()
        
    def health_check(self) -> Dict[str, Any]:
        """Check API health."""
        try:
            response = self.session.get(f"{self.base_url}/api/v1/persona/health")
            return {
                "success": response.status_code == 200,
                "status_code": response.status_code,
                "data": response.json() if response.headers.get('content-type', '').startswith('application/json') else response.text
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def get_data_info(self, user_id: Optional[str] = None) -> Dict[str, Any]:
        """Get information about available data."""
        try:
            url = f"{self.base_url}/api/v1/persona/data/info"
            if user_id:
                url += f"?user_id={user_id}"
            
            response = self.session.get(url)
            return {
                "success": response.status_code == 200,
                "status_code": response.status_code,
                "data": response.json() if response.headers.get('content-type', '').startswith('application/json') else response.text
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def create_extraction(
        self,
        user_id: Optional[str] = None,
        sector: str = "banking",
        required_fields: list = None,
        optional_fields: list = None,
        custom_fields: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """Create a persona extraction request."""
        
        if required_fields is None:
            required_fields = ["name", "age", "user_persona", "user_context"]
        
        if optional_fields is None:
            optional_fields = ["email", "occupation", "location", "key_interests"]
        
        request_data = {
            "extraction_intent": "persona",
            "user_id": user_id,
            "sector": sector,
            "required_fields": required_fields,
            "optional_fields": optional_fields
        }
        
        if custom_fields:
            request_data.update(custom_fields)
        
        try:
            response = self.session.post(
                f"{self.base_url}/api/v1/persona/extract",
                json=request_data
            )
            return {
                "success": response.status_code == 200,
                "status_code": response.status_code,
                "data": response.json() if response.headers.get('content-type', '').startswith('application/json') else response.text
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def stream_results(self, request_id: str, callback=None):
        """Stream extraction results using SSE."""
        try:
            url = f"{self.base_url}/api/v1/persona/stream/{request_id}"
            
            with requests.get(url, stream=True) as response:
                if response.status_code != 200:
                    print(f"❌ Stream failed with status {response.status_code}")
                    return
                
                print(f"🔗 Connected to stream for request: {request_id}")
                print("=" * 60)
                
                for line in response.iter_lines():
                    if line:
                        decoded_line = line.decode('utf-8')
                        
                        if decoded_line.startswith('data: '):
                            data_str = decoded_line[6:]  # Remove 'data: ' prefix
                            try:
                                data = json.loads(data_str)
                                timestamp = time.strftime("%H:%M:%S")
                                
                                print(f"[{timestamp}] Status: {data.get('status', 'unknown')}")
                                if 'quality_score' in data:
                                    print(f"[{timestamp}] Quality: {data['quality_score']:.2f}")
                                if 'processing_mode' in data:
                                    print(f"[{timestamp}] Mode: {data['processing_mode']}")
                                if data.get('is_final'):
                                    print(f"[{timestamp}] 🎉 FINAL RESULT!")
                                
                                # Call callback if provided
                                if callback:
                                    callback(data)
                                
                                print("-" * 40)
                                
                            except json.JSONDecodeError:
                                print(f"Raw data: {data_str}")
                        
                        elif decoded_line.startswith('event: '):
                            event_type = decoded_line[7:]  # Remove 'event: ' prefix
                            print(f"📡 Event: {event_type}")
                            
                            if event_type == 'complete':
                                print("✅ Stream completed!")
                                break
                
        except Exception as e:
            print(f"❌ Streaming error: {e}")


def interactive_menu():
    """Interactive menu for the client."""
    client = PersonaExtractionClient()
    
    print("🚀 Persona Extraction API - Interactive Client")
    print("=" * 60)
    
    while True:
        print("\n📋 Available Options:")
        print("1. Health Check")
        print("2. Check Data Info")
        print("3. Quick Persona Extract (Banking)")
        print("4. Quick Persona Extract (Healthcare)")
        print("5. Custom Persona Extract")
        print("6. Stream Results")
        print("7. Full Demo (Extract + Stream)")
        print("0. Exit")
        
        choice = input("\n👉 Enter your choice (0-7): ").strip()
        
        if choice == "0":
            print("👋 Goodbye!")
            break
        
        elif choice == "1":
            print("\n🔍 Checking API health...")
            result = client.health_check()
            if result["success"]:
                print("✅ API is healthy!")
                print(json.dumps(result["data"], indent=2))
            else:
                print("❌ API health check failed!")
                print(f"Error: {result.get('error', 'Unknown error')}")
        
        elif choice == "2":
            user_id = input("Enter User ID (press Enter for general info): ").strip()
            user_id = user_id if user_id else None
            
            print(f"\n📊 Getting data info for {'user: ' + user_id if user_id else 'general'}...")
            result = client.get_data_info(user_id)
            if result["success"]:
                print("✅ Data info retrieved!")
                print(json.dumps(result["data"], indent=2))
            else:
                print("❌ Failed to get data info!")
                print(f"Error: {result.get('error', 'Unknown error')}")
        
        elif choice == "3":
            user_id = input("Enter User ID (e.g., user_12345): ").strip()
            
            print(f"\n🏦 Creating banking persona extraction for {user_id}...")
            result = client.create_extraction(
                user_id=user_id if user_id else None,
                sector="banking"
            )
            if result["success"]:
                print("✅ Extraction request created!")
                print(json.dumps(result["data"], indent=2))
                
                request_id = result["data"].get("request_id")
                if request_id:
                    stream_choice = input(f"\n🔄 Start streaming results? (y/n): ").strip().lower()
                    if stream_choice == 'y':
                        client.stream_results(request_id)
            else:
                print("❌ Failed to create extraction!")
                print(f"Error: {result.get('error', 'Unknown error')}")
        
        elif choice == "4":
            user_id = input("Enter User ID (e.g., user_12345): ").strip()
            
            print(f"\n🏥 Creating healthcare persona extraction for {user_id}...")
            result = client.create_extraction(
                user_id=user_id if user_id else None,
                sector="healthcare"
            )
            if result["success"]:
                print("✅ Extraction request created!")
                print(json.dumps(result["data"], indent=2))
                
                request_id = result["data"].get("request_id")
                if request_id:
                    stream_choice = input(f"\n🔄 Start streaming results? (y/n): ").strip().lower()
                    if stream_choice == 'y':
                        client.stream_results(request_id)
            else:
                print("❌ Failed to create extraction!")
                print(f"Error: {result.get('error', 'Unknown error')}")
        
        elif choice == "5":
            print("\n🎯 Custom Persona Extraction")
            user_id = input("User ID (optional): ").strip()
            sector = input("Sector (banking/healthcare/finance/general) [banking]: ").strip() or "banking"
            
            required_fields_input = input("Required fields (comma-separated) [name,age,user_persona,user_context]: ").strip()
            required_fields = [f.strip() for f in required_fields_input.split(",")] if required_fields_input else None
            
            optional_fields_input = input("Optional fields (comma-separated) [email,occupation,location]: ").strip()
            optional_fields = [f.strip() for f in optional_fields_input.split(",")] if optional_fields_input else None
            
            print(f"\n🔧 Creating custom extraction...")
            result = client.create_extraction(
                user_id=user_id if user_id else None,
                sector=sector,
                required_fields=required_fields,
                optional_fields=optional_fields
            )
            if result["success"]:
                print("✅ Custom extraction request created!")
                print(json.dumps(result["data"], indent=2))
                
                request_id = result["data"].get("request_id")
                if request_id:
                    stream_choice = input(f"\n🔄 Start streaming results? (y/n): ").strip().lower()
                    if stream_choice == 'y':
                        client.stream_results(request_id)
            else:
                print("❌ Failed to create custom extraction!")
                print(f"Error: {result.get('error', 'Unknown error')}")
        
        elif choice == "6":
            request_id = input("Enter Request ID: ").strip()
            if request_id:
                print(f"\n📡 Starting stream for request: {request_id}")
                client.stream_results(request_id)
            else:
                print("❌ Request ID is required!")
        
        elif choice == "7":
            print("\n🎬 Full Demo: Extract + Stream")
            user_id = input("Enter User ID (e.g., user_12345): ").strip()
            sector = input("Sector (banking/healthcare) [banking]: ").strip() or "banking"
            
            print(f"\n1️⃣ Creating {sector} persona extraction...")
            result = client.create_extraction(
                user_id=user_id if user_id else None,
                sector=sector
            )
            
            if result["success"]:
                print("✅ Extraction created!")
                request_id = result["data"].get("request_id")
                
                if request_id:
                    print(f"\n2️⃣ Starting real-time streaming...")
                    time.sleep(1)  # Brief pause
                    client.stream_results(request_id)
                else:
                    print("❌ No request ID returned!")
            else:
                print("❌ Failed to create extraction!")
                print(f"Error: {result.get('error', 'Unknown error')}")
        
        else:
            print("❌ Invalid choice! Please enter 0-7.")


if __name__ == "__main__":
    try:
        interactive_menu()
    except KeyboardInterrupt:
        print("\n\n👋 Interrupted by user. Goodbye!")
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")