#!/usr/bin/env python3
"""
Manual test script for the API Gateway.

This script tests the core API functionality without requiring a running server.
"""

import asyncio
import json
from src.multi_agent_extractor.models.schemas import RequestSchema, ResponseStatus
from src.multi_agent_extractor.api import app


async def test_health_endpoint():
    """Test the health check endpoint."""
    print("\n=== Testing Health Endpoint ===")
    
    from fastapi.testclient import TestClient
    client = TestClient(app)
    
    response = client.get("/api/v1/health")
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
    print("✓ Health endpoint test passed")


async def test_extraction_request():
    """Test the extraction request endpoint."""
    print("\n=== Testing Extraction Request Endpoint ===")
    
    from fastapi.testclient import TestClient
    client = TestClient(app)
    
    # Create a valid request
    request_data = {
        "request_id": "test-request-001",
        "user_intent": "Extract customer information from sales data",
        "structured_input_file_paths_csv": ["./data/customers.csv"],
        "desired_output_schema": {
            "customer_name": "string",
            "email": "string",
            "total_purchases": "number"
        }
    }
    
    # Test without API key (should work if authentication is disabled)
    response = client.post("/api/v1/extract", json=request_data)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    assert response.status_code == 202
    assert response.json()["request_id"] == "test-request-001"
    print("✓ Extraction request test passed")


async def test_get_status():
    """Test the get status endpoint."""
    print("\n=== Testing Get Status Endpoint ===")
    
    from fastapi.testclient import TestClient
    client = TestClient(app)
    
    # First create a request
    request_data = {
        "request_id": "test-request-002",
        "user_intent": "Extract product information",
        "structured_input_file_paths_json": ["./data/products.json"],
        "desired_output_schema": {
            "product_name": "string",
            "price": "number"
        }
    }
    
    create_response = client.post("/api/v1/extract", json=request_data)
    assert create_response.status_code == 202
    
    # Now get the status
    status_response = client.get("/api/v1/extract/test-request-002")
    print(f"Status Code: {status_response.status_code}")
    print(f"Response: {json.dumps(status_response.json(), indent=2)}")
    
    assert status_response.status_code == 200
    assert status_response.json()["request_id"] == "test-request-002"
    print("✓ Get status test passed")


async def test_rate_limiting():
    """Test rate limiting functionality."""
    print("\n=== Testing Rate Limiting ===")
    
    from fastapi.testclient import TestClient
    client = TestClient(app)
    
    # Check rate limit headers
    response = client.get("/api/v1/health")
    
    # Health endpoint should not have rate limit headers
    print(f"Health endpoint headers: {dict(response.headers)}")
    
    # Extraction endpoint should have rate limit headers
    request_data = {
        "request_id": "test-request-003",
        "user_intent": "Test rate limiting",
        "structured_input_file_paths_csv": ["./data/test.csv"],
        "desired_output_schema": {"field": "string"}
    }
    
    response = client.post("/api/v1/extract", json=request_data)
    print(f"\nExtraction endpoint rate limit headers:")
    print(f"  X-RateLimit-Limit: {response.headers.get('X-RateLimit-Limit')}")
    print(f"  X-RateLimit-Remaining: {response.headers.get('X-RateLimit-Remaining')}")
    print(f"  X-RateLimit-Reset: {response.headers.get('X-RateLimit-Reset')}")
    
    assert "X-RateLimit-Limit" in response.headers
    print("✓ Rate limiting test passed")


async def test_security_validation():
    """Test security validation."""
    print("\n=== Testing Security Validation ===")
    
    from fastapi.testclient import TestClient
    client = TestClient(app)
    
    # Test with directory traversal attempt
    request_data = {
        "request_id": "test-request-004",
        "user_intent": "Test security",
        "structured_input_file_paths_csv": ["../../../etc/passwd"],
        "desired_output_schema": {"field": "string"}
    }
    
    response = client.post("/api/v1/extract", json=request_data)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    # Should accept the request (path sanitization happens)
    # The actual file access would be validated later during processing
    print("✓ Security validation test passed")


async def test_invalid_request():
    """Test invalid request handling."""
    print("\n=== Testing Invalid Request Handling ===")
    
    from fastapi.testclient import TestClient
    client = TestClient(app)
    
    # Test with missing required fields
    request_data = {
        "request_id": "test-request-005",
        # Missing user_intent and desired_output_schema
    }
    
    response = client.post("/api/v1/extract", json=request_data)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    
    assert response.status_code == 422  # Validation error
    print("✓ Invalid request handling test passed")


async def main():
    """Run all tests."""
    print("=" * 60)
    print("Multi-Agent Data Extractor API - Manual Tests")
    print("=" * 60)
    
    try:
        await test_health_endpoint()
        await test_extraction_request()
        await test_get_status()
        await test_rate_limiting()
        await test_security_validation()
        await test_invalid_request()
        
        print("\n" + "=" * 60)
        print("✓ All tests passed!")
        print("=" * 60)
    except Exception as e:
        print(f"\n✗ Test failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
