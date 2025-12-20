#!/usr/bin/env python3
"""
Test FastAPI server startup and endpoint availability.
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

def test_server_creation():
    """Test that the FastAPI server can be created successfully."""
    
    print("🚀 TESTING FASTAPI SERVER CREATION")
    print("=" * 50)
    
    try:
        # Import and create the app
        from lightning_extractor.api.app import create_app
        
        print("\n1. Creating FastAPI app...")
        app = create_app()
        print("✅ FastAPI app created successfully")
        
        # Check app configuration
        print(f"\n2. App configuration:")
        print(f"   - Title: {app.title}")
        print(f"   - Description: {app.description}")
        print(f"   - Version: {app.version}")
        print(f"   - Docs URL: {app.docs_url}")
        print(f"   - Redoc URL: {app.redoc_url}")
        
        # Check routes
        print(f"\n3. Available routes:")
        route_count = 0
        persona_routes = 0
        
        for route in app.routes:
            route_count += 1
            if hasattr(route, 'path'):
                print(f"   - {route.path}")
                if '/persona' in route.path:
                    persona_routes += 1
        
        print(f"\n4. Route summary:")
        print(f"   - Total routes: {route_count}")
        print(f"   - Persona routes: {persona_routes}")
        
        # Check middleware
        print(f"\n5. Middleware:")
        middleware_count = len(app.user_middleware)
        print(f"   - Middleware count: {middleware_count}")
        
        print(f"\n✅ Server creation test completed successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Server creation failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_persona_endpoints():
    """Test that persona endpoints are properly registered."""
    
    print("\n" + "=" * 50)
    print("TESTING PERSONA ENDPOINTS REGISTRATION")
    print("=" * 50)
    
    try:
        from lightning_extractor.api.app import create_app
        
        app = create_app()
        
        # Expected persona endpoints
        expected_endpoints = [
            "/api/v1/persona/upload",
            "/api/v1/persona/extract", 
            "/api/v1/persona/stream/{request_id}",
            "/api/v1/persona/data/info",
            "/api/v1/persona/health"
        ]
        
        # Get all routes
        registered_routes = []
        for route in app.routes:
            if hasattr(route, 'path'):
                registered_routes.append(route.path)
        
        print(f"\n1. Checking expected persona endpoints...")
        
        found_endpoints = []
        missing_endpoints = []
        
        for endpoint in expected_endpoints:
            # Check if endpoint exists (handle path parameters)
            endpoint_found = False
            for route in registered_routes:
                if endpoint.replace('{request_id}', '') in route or endpoint == route:
                    endpoint_found = True
                    found_endpoints.append(endpoint)
                    break
            
            if not endpoint_found:
                missing_endpoints.append(endpoint)
        
        print(f"\n2. Endpoint registration results:")
        print(f"   ✅ Found endpoints: {len(found_endpoints)}")
        for endpoint in found_endpoints:
            print(f"      - {endpoint}")
        
        if missing_endpoints:
            print(f"   ❌ Missing endpoints: {len(missing_endpoints)}")
            for endpoint in missing_endpoints:
                print(f"      - {endpoint}")
        else:
            print(f"   ✅ All expected persona endpoints are registered!")
        
        # Check other important endpoints
        print(f"\n3. Other important endpoints:")
        important_endpoints = ["/health", "/docs", "/redoc"]
        for endpoint in important_endpoints:
            if endpoint in registered_routes:
                print(f"   ✅ {endpoint}")
            else:
                print(f"   ❌ {endpoint} (missing)")
        
        return len(missing_endpoints) == 0
        
    except Exception as e:
        print(f"❌ Endpoint registration test failed: {e}")
        return False


def test_app_dependencies():
    """Test that all app dependencies are available."""
    
    print("\n" + "=" * 50)
    print("TESTING APP DEPENDENCIES")
    print("=" * 50)
    
    dependencies = [
        ("FastAPI", "fastapi"),
        ("Uvicorn", "uvicorn"),
        ("Pydantic", "pydantic"),
        ("Pydantic Settings", "pydantic_settings"),
        ("Core Models", "lightning_extractor.core.models"),
        ("API Models", "lightning_extractor.api.models"),
        ("Persona Endpoints", "lightning_extractor.api.persona_endpoints"),
        ("Simple Request Handler", "lightning_extractor.core.simple_request_handler"),
        ("Flexible Data Loader", "lightning_extractor.core.flexible_data_loader")
    ]
    
    print(f"\n1. Checking dependencies...")
    
    all_available = True
    
    for name, module in dependencies:
        try:
            __import__(module)
            print(f"   ✅ {name}")
        except ImportError as e:
            print(f"   ❌ {name}: {e}")
            all_available = False
    
    if all_available:
        print(f"\n✅ All dependencies are available!")
    else:
        print(f"\n❌ Some dependencies are missing!")
    
    return all_available


def main():
    """Run all server tests."""
    
    print("🧪 FASTAPI SERVER TESTING SUITE")
    print("=" * 80)
    
    tests_passed = 0
    total_tests = 3
    
    # Test 1: Server creation
    if test_server_creation():
        tests_passed += 1
    
    # Test 2: Persona endpoints
    if test_persona_endpoints():
        tests_passed += 1
    
    # Test 3: Dependencies
    if test_app_dependencies():
        tests_passed += 1
    
    # Summary
    print("\n" + "=" * 80)
    print(f"📊 TEST RESULTS: {tests_passed}/{total_tests} TESTS PASSED")
    print("=" * 80)
    
    if tests_passed == total_tests:
        print("🎉 ALL TESTS PASSED! FastAPI server is ready to run.")
        print("\n🚀 TO START THE SERVER:")
        print("   cd lightning_extractor")
        print("   python -m uvicorn src.lightning_extractor.api.app:app --reload --port 8000")
        print("\n🌐 THEN VISIT:")
        print("   http://localhost:8000/docs - Swagger UI")
        print("   http://localhost:8000/api/v1/persona/health - Health check")
        print("   http://localhost:8000/api/v1/persona/data/info - Data info")
    else:
        print("❌ Some tests failed. Please check the errors above.")
    
    return tests_passed == total_tests


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)