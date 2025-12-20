#!/usr/bin/env python3
"""
Simple test script for the Persona Extraction Service API.

Tests both the health check and extraction endpoints.
"""

import requests
import json
import time


def test_health_endpoint():
    """Test the health check endpoint."""
    print("Testing health endpoint...")
    
    try:
        response = requests.get("http://localhost:8001/api/health")
        
        if response.status_code == 200:
            data = response.json()
            print(f"✓ Health check passed")
            print(f"  Status: {data['status']}")
            print(f"  Service: {data['service']}")
            print(f"  Version: {data['version']}")
            print(f"  Uptime: {data['uptime']:.2f} seconds")
            return True
        else:
            print(f"✗ Health check failed with status {response.status_code}")
            return False
            
    except requests.exceptions.ConnectionError:
        print("✗ Could not connect to API server. Make sure it's running on localhost:8001")
        return False
    except Exception as e:
        print(f"✗ Health check error: {e}")
        return False


def test_extraction_endpoint():
    """Test the extraction endpoint."""
    print("\nTesting extraction endpoint...")
    
    try:
        # Test data
        test_data = {
            "user_id": "test_user_123",
            "event_id": "test_event_456", 
            "client_id": "demo_client",
            "resource_id": "demo_resource",
            "raw_data": json.dumps({
                "name": "John Doe",
                "age": 35,
                "income": 75000,
                "occupation": "Software Engineer",
                "location": "San Francisco"
            }),
            "parameters": json.dumps({
                "persona": ["demographics", "preferences", "behaviors"],
                "context": ["goals", "pain_points", "motivations"],
                "detail_level": "comprehensive",
                "include_metadata": True
            })
        }
        
        response = requests.post("http://localhost:8001/api/extract", data=test_data)
        
        if response.status_code == 200:
            data = response.json()
            print(f"✓ Extraction request successful")
            print(f"  Success: {data['success']}")
            print(f"  User ID: {data['user_id']}")
            print(f"  Event ID: {data['event_id']}")
            
            if data.get('persona'):
                print(f"  Persona fields: {list(data['persona'].keys())}")
                
            if data.get('context'):
                print(f"  Context fields: {list(data['context'].keys())}")
                
            if data.get('metadata'):
                print(f"  Processing time: {data['metadata']['processing_time']} seconds")
                print(f"  Data type: {data['metadata']['data_type']}")
                print(f"  User directory: {data['metadata']['user_directory']}")
                
            return True
        else:
            print(f"✗ Extraction failed with status {response.status_code}")
            print(f"  Response: {response.text}")
            return False
            
    except requests.exceptions.ConnectionError:
        print("✗ Could not connect to API server. Make sure it's running on localhost:8001")
        return False
    except Exception as e:
        print(f"✗ Extraction error: {e}")
        return False


def main():
    """Run all tests."""
    print("Persona Extraction Service API Tests")
    print("=" * 40)
    
    # Test health endpoint
    health_ok = test_health_endpoint()
    
    # Test extraction endpoint
    extraction_ok = test_extraction_endpoint()
    
    # Summary
    print("\n" + "=" * 40)
    if health_ok and extraction_ok:
        print("✓ All tests passed!")
        return 0
    else:
        print("✗ Some tests failed!")
        return 1


if __name__ == "__main__":
    exit(main())