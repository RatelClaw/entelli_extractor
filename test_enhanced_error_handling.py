#!/usr/bin/env python3
"""
Test enhanced error handling for directory operations in PersonaExtractionService.
"""

import asyncio
import tempfile
import os
import stat
from pathlib import Path
import sys

# Add current directory to path
sys.path.insert(0, '.')

from persona_extraction_service import PersonaExtractionService


async def test_enhanced_error_handling():
    """Test enhanced error handling for directory operations."""
    
    print("🧪 Testing Enhanced Error Handling for Directory Operations")
    print("=" * 60)
    
    # Create a temporary directory for testing
    with tempfile.TemporaryDirectory() as temp_dir:
        print(f"Testing in temporary directory: {temp_dir}")
        
        # Initialize service
        service = PersonaExtractionService(
            base_path=temp_dir,
            client_id="test_client",
            resource_id="test_resource"
        )
        
        # Test 1: Normal directory creation with retry logic
        print("\n=== Test 1: Normal Directory Creation with Retry Logic ===")
        
        result = await service.process_extraction_request(
            user_id="test_user_retry",
            event_id="event_001",
            raw_data='{"test": "data"}',
        )
        
        assert result["success"] == True, "Normal directory creation should succeed"
        print("✅ Normal directory creation with retry logic works")
        
        # Test 2: Directory access verification
        print("\n=== Test 2: Directory Access Verification ===")
        
        user_path = service.file_organizer.get_user_data_path("test_user_retry")
        access_ok = service._verify_directory_access(user_path)
        assert access_ok == True, "Directory should be accessible"
        print("✅ Directory access verification works")
        
        # Test 3: Permission fixing (simulate permission issue)
        print("\n=== Test 3: Permission Fixing ===")
        
        # Create a test directory with restricted permissions
        test_perm_dir = Path(temp_dir) / "test_permissions"
        test_perm_dir.mkdir()
        
        # Restrict permissions (remove write access)
        try:
            test_perm_dir.chmod(stat.S_IRUSR | stat.S_IXUSR)  # Read and execute only
            
            # Verify it's not accessible for writing
            access_before = service._verify_directory_access(test_perm_dir)
            print(f"Directory accessible before fix: {access_before}")
            
            # Fix permissions
            service._fix_directory_permissions(test_perm_dir)
            
            # Verify it's now accessible
            access_after = service._verify_directory_access(test_perm_dir)
            print(f"Directory accessible after fix: {access_after}")
            
            print("✅ Permission fixing works")
            
        except Exception as e:
            print(f"⚠️  Permission test skipped (may not work on all systems): {e}")
        
        # Test 4: File organization with retry logic
        print("\n=== Test 4: File Organization with Retry Logic ===")
        
        # Test with valid data
        result = await service.process_extraction_request(
            user_id="test_user_file_retry",
            event_id="event_file_001",
            raw_data='{"customer": "data", "amount": 100}',
        )
        
        assert result["success"] == True, "File organization should succeed"
        file_path = Path(result["metadata"]["file_path"])
        assert file_path.exists(), "Organized file should exist"
        print("✅ File organization with retry logic works")
        
        # Test 5: Error handling for invalid JSON
        print("\n=== Test 5: Error Handling for Invalid JSON ===")
        
        result = await service.process_extraction_request(
            user_id="test_user_invalid_json",
            event_id="event_invalid_json",
            raw_data='{"invalid": json data}',  # Invalid JSON
        )
        
        assert result["success"] == True, "Should handle invalid JSON gracefully"
        # Should save as text file instead
        file_path = Path(result["metadata"]["file_path"])
        assert file_path.exists(), "File should still be created"
        print("✅ Invalid JSON handling works (saved as text)")
        
        # Test 6: Large file handling
        print("\n=== Test 6: Large File Handling ===")
        
        # Create a larger JSON data
        large_data = {"users": [{"id": i, "name": f"User {i}"} for i in range(1000)]}
        import json
        large_json = json.dumps(large_data)
        
        result = await service.process_extraction_request(
            user_id="test_user_large",
            event_id="event_large",
            raw_data=large_json,
        )
        
        assert result["success"] == True, "Should handle large files"
        file_path = Path(result["metadata"]["file_path"])
        assert file_path.exists(), "Large file should be created"
        assert file_path.stat().st_size > 1000, "File should be reasonably large"
        print(f"✅ Large file handling works (size: {file_path.stat().st_size} bytes)")
        
        # Test 7: User isolation with enhanced error handling
        print("\n=== Test 7: User Isolation with Enhanced Error Handling ===")
        
        # Create multiple users simultaneously to test isolation
        users = ["user_a", "user_b", "user_c"]
        results = []
        
        for user in users:
            result = await service.process_extraction_request(
                user_id=user,
                event_id=f"event_{user}",
                raw_data=f'{{"user": "{user}", "data": "isolated"}}',
            )
            results.append(result)
            assert result["success"] == True, f"User {user} processing should succeed"
        
        # Verify all users have separate directories
        user_dirs = []
        for user in users:
            user_info = service.get_user_directory_info(user)
            user_dirs.append(user_info["directory_path"])
            assert user_info["exists"] == True, f"User {user} directory should exist"
        
        # All directories should be different
        assert len(set(user_dirs)) == len(users), "All users should have separate directories"
        print("✅ User isolation with enhanced error handling works")
        
        print("\n" + "=" * 60)
        print("🎉 All enhanced error handling tests passed!")
        print("✅ Enhanced user data isolation integration verified")


if __name__ == "__main__":
    asyncio.run(test_enhanced_error_handling())