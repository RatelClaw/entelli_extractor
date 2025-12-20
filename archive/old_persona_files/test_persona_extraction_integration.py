#!/usr/bin/env python3
"""
Integration test for PersonaExtractionService with FileOrganizer.

This test verifies that the FileOrganizer is properly integrated and working
according to the requirements.
"""

import asyncio
import tempfile
import shutil
from pathlib import Path
import json
import sys
import os

# Add current directory to path
sys.path.insert(0, '.')

from persona_extraction_service import PersonaExtractionService


async def test_file_organizer_integration():
    """Test FileOrganizer integration with PersonaExtractionService."""
    
    print("🧪 Testing FileOrganizer Integration with PersonaExtractionService")
    print("=" * 70)
    
    # Create a temporary directory for testing
    with tempfile.TemporaryDirectory() as temp_dir:
        print(f"Testing in temporary directory: {temp_dir}")
        
        # Initialize service
        service = PersonaExtractionService(
            base_path=temp_dir,
            client_id="test_client",
            resource_id="test_resource"
        )
        
        # Test 1: Verify hierarchical directory structure creation (Requirements 3.1, 3.2)
        print("\n=== Test 1: Hierarchical Directory Structure ===")
        
        user_id = "user_12345"
        result = await service.process_extraction_request(
            user_id=user_id,
            event_id="event_001",
            raw_data='{"name": "John Doe", "age": 35, "preferences": ["mobile", "digital"]}',
            parameters={"persona": ["demographics"], "context": ["goals"]}
        )
        
        # Verify directory structure was created
        expected_path = Path(temp_dir) / "test_client" / "test_resource" / user_id
        assert expected_path.exists(), f"User directory not created: {expected_path}"
        
        # Verify type subdirectories were created
        type_subdirs = ['csv', 'json', 'pdf', 'txt', 'docx', 'markdown']
        for subdir in type_subdirs:
            subdir_path = expected_path / subdir
            assert subdir_path.exists(), f"Type subdirectory not created: {subdir_path}"
        
        print(f"✅ Hierarchical directory structure created: {expected_path}")
        print(f"✅ Type subdirectories created: {', '.join(type_subdirs)}")
        
        # Test 2: File type detection and organization (Requirements 1.4, 3.3)
        print("\n=== Test 2: File Type Detection and Organization ===")
        
        # Test JSON file organization
        json_result = await service.process_extraction_request(
            user_id=user_id,
            event_id="event_json",
            raw_data='{"customer_id": "C001", "transaction_amount": 150.00}',
        )
        
        # Verify JSON file was organized correctly
        json_file_path = Path(json_result["metadata"]["file_path"])
        assert json_file_path.exists(), f"JSON file not created: {json_file_path}"
        assert json_file_path.parent.name == "json", f"JSON file not in json/ subdirectory: {json_file_path}"
        
        print(f"✅ JSON file organized correctly: {json_file_path}")
        
        # Test CSV file organization
        csv_content = b"name,age,income\nJane Smith,28,65000\nBob Johnson,42,85000"
        csv_result = await service.process_extraction_request(
            user_id=user_id,
            event_id="event_csv",
            file_content=csv_content,
            file_name="customer_data.csv"
        )
        
        csv_file_path = Path(csv_result["metadata"]["file_path"])
        assert csv_file_path.exists(), f"CSV file not created: {csv_file_path}"
        assert csv_file_path.parent.name == "csv", f"CSV file not in csv/ subdirectory: {csv_file_path}"
        
        print(f"✅ CSV file organized correctly: {csv_file_path}")
        
        # Test 3: New user directory creation (Requirement 1.2)
        print("\n=== Test 3: New User Directory Creation ===")
        
        new_user_id = "user_67890"
        new_user_result = await service.process_extraction_request(
            user_id=new_user_id,
            event_id="event_new_user",
            raw_data='{"profile": "new user data"}'
        )
        
        new_user_path = Path(temp_dir) / "test_client" / "test_resource" / new_user_id
        assert new_user_path.exists(), f"New user directory not created: {new_user_path}"
        
        print(f"✅ New user directory created: {new_user_path}")
        
        # Test 4: Existing user data updates (Requirement 1.3)
        print("\n=== Test 4: Existing User Data Updates ===")
        
        # Add more data for existing user
        update_result = await service.process_extraction_request(
            user_id=user_id,  # Same user as before
            event_id="event_update",
            raw_data='{"updated_profile": "additional data"}'
        )
        
        # Verify files exist in the same user directory
        user_files = await service.discover_user_files(user_id)
        assert len(user_files) >= 3, f"Expected at least 3 files, found {len(user_files)}"
        
        print(f"✅ Existing user data updated, total files: {len(user_files)}")
        for file in user_files:
            print(f"   - {file['name']} ({file['type']}, {file['size']} bytes)")
        
        # Test 5: User isolation verification (Requirement 3.5)
        print("\n=== Test 5: User Isolation Verification ===")
        
        # Get files for each user
        user1_files = await service.discover_user_files(user_id)
        user2_files = await service.discover_user_files(new_user_id)
        
        # Verify users have separate files
        user1_file_names = {f['name'] for f in user1_files}
        user2_file_names = {f['name'] for f in user2_files}
        
        # Should have no overlap in file names (different event IDs)
        overlap = user1_file_names.intersection(user2_file_names)
        print(f"User 1 files: {user1_file_names}")
        print(f"User 2 files: {user2_file_names}")
        print(f"File name overlap: {overlap}")
        
        # Verify directory isolation
        user1_info = service.get_user_directory_info(user_id)
        user2_info = service.get_user_directory_info(new_user_id)
        
        assert user1_info['directory_path'] != user2_info['directory_path'], "Users share same directory"
        
        print(f"✅ User isolation verified:")
        print(f"   User 1 directory: {user1_info['directory_path']}")
        print(f"   User 2 directory: {user2_info['directory_path']}")
        
        # Test 6: File content verification
        print("\n=== Test 6: File Content Verification ===")
        
        # Verify JSON file content
        with open(json_file_path, 'r') as f:
            json_content = json.load(f)
            assert "customer_id" in json_content, "JSON content not preserved correctly"
            assert json_content["customer_id"] == "C001", "JSON data corrupted"
        
        # Verify CSV file content
        with open(csv_file_path, 'rb') as f:
            csv_content_read = f.read()
            assert b"Jane Smith" in csv_content_read, "CSV content not preserved correctly"
        
        print(f"✅ File contents verified and preserved correctly")
        
        # Test 7: Error handling
        print("\n=== Test 7: Error Handling ===")
        
        # Test empty user_id
        try:
            await service.process_extraction_request(
                user_id="",
                event_id="event_error",
                raw_data='{"test": "data"}',
                raise_on_validation_error=True
            )
            assert False, "Should have raised ValueError for empty user_id"
        except ValueError as e:
            print(f"✅ Empty user_id error handled correctly: {e}")
        
        # Test missing data
        try:
            await service.process_extraction_request(
                user_id="test_user",
                event_id="event_error",
                raise_on_validation_error=True
            )
            assert False, "Should have raised ValueError for missing data"
        except ValueError as e:
            print(f"✅ Missing data error handled correctly: {e}")
        
        print("\n" + "=" * 70)
        print("🎉 All FileOrganizer integration tests passed!")
        print("✅ Requirements 1.2, 1.3, 1.4, 3.1, 3.2, 3.3, 3.5 verified")


async def test_api_integration():
    """Test API integration with FileOrganizer."""
    
    print("\n🌐 Testing API Integration")
    print("=" * 40)
    
    from fastapi.testclient import TestClient
    from persona_extraction_api import app
    
    client = TestClient(app)
    
    # Test API with file upload
    print("Testing API with file upload...")
    
    csv_data = "name,age,income\nAlice,30,70000\nBob,25,55000"
    
    response = client.post(
        "/api/extract",
        data={
            "user_id": "api_test_user",
            "event_id": "api_test_event",
            "client_id": "api_client",
            "resource_id": "api_resource",
            "parameters": '{"persona": ["demographics"], "context": ["goals"]}'
        },
        files={"file": ("test_data.csv", csv_data, "text/csv")}
    )
    
    assert response.status_code == 200, f"API request failed: {response.text}"
    
    result = response.json()
    assert result["success"] == True, f"API processing failed: {result}"
    assert "raw_input/api_client/api_resource/api_test_user" in result["metadata"]["user_directory"]
    
    print(f"✅ API integration successful")
    print(f"   User directory: {result['metadata']['user_directory']}")
    print(f"   File path: {result['metadata']['file_path']}")
    
    # Verify the actual file was created
    file_path = Path(result['metadata']['file_path'])
    if file_path.exists():
        print(f"✅ File actually created on disk: {file_path}")
    else:
        print(f"⚠️  File not found on disk: {file_path}")


if __name__ == "__main__":
    asyncio.run(test_file_organizer_integration())
    asyncio.run(test_api_integration())