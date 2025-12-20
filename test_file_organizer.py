#!/usr/bin/env python3
"""
Test script to verify FileOrganizer functionality.
"""

import asyncio
import tempfile
import shutil
from pathlib import Path
import sys
import os

# Add the lightning_extractor source to the path
sys.path.insert(0, 'lightning_extractor/src')

from lightning_extractor.core.flexible_data_loader import FileOrganizer, DataFile


async def test_file_organizer():
    """Test FileOrganizer functionality."""
    
    # Create a temporary directory for testing
    with tempfile.TemporaryDirectory() as temp_dir:
        print(f"Testing in temporary directory: {temp_dir}")
        
        # Initialize FileOrganizer
        organizer = FileOrganizer(
            base_path=temp_dir,
            client_id="test_client",
            resource_id="test_resource"
        )
        
        # Test 1: User-isolated directory structure
        print("\n=== Test 1: User-isolated directory structure ===")
        user_id = "user_123"
        user_path = organizer.get_user_data_path(user_id)
        expected_user_path = Path(temp_dir) / "test_client" / "test_resource" / user_id
        
        print(f"Expected user path: {expected_user_path}")
        print(f"Actual user path: {user_path}")
        assert user_path == expected_user_path, f"User path mismatch: {user_path} != {expected_user_path}"
        print("✅ User path structure correct")
        
        # Test 2: General directory structure
        print("\n=== Test 2: General directory structure ===")
        general_path = organizer.get_general_data_path()
        expected_general_path = Path(temp_dir) / "test_client" / "test_resource"
        
        print(f"Expected general path: {expected_general_path}")
        print(f"Actual general path: {general_path}")
        assert general_path == expected_general_path, f"General path mismatch: {general_path} != {expected_general_path}"
        print("✅ General path structure correct")
        
        # Test 3: Automatic directory creation - user-isolated with type subdirectories
        print("\n=== Test 3: Automatic directory creation (user-isolated with type subdirs) ===")
        created_user_path = await organizer.create_directory_structure(user_id, create_type_subdirs=True)
        assert created_user_path.exists(), f"User directory was not created: {created_user_path}"
        assert created_user_path == user_path, f"Created path mismatch: {created_user_path} != {user_path}"
        
        # Check that type subdirectories were created
        expected_subdirs = ['csv', 'json', 'pdf', 'txt', 'docx', 'markdown']
        for subdir_name in expected_subdirs:
            subdir_path = created_user_path / subdir_name
            assert subdir_path.exists(), f"Type subdirectory not created: {subdir_path}"
            print(f"✅ Type subdirectory created: {subdir_name}/")
        
        print(f"✅ User directory created successfully: {created_user_path}")
        
        # Test 4: Automatic directory creation - general
        print("\n=== Test 4: Automatic directory creation (general) ===")
        created_general_path = await organizer.create_directory_structure()
        assert created_general_path.exists(), f"General directory was not created: {created_general_path}"
        assert created_general_path == general_path, f"Created path mismatch: {created_general_path} != {general_path}"
        print(f"✅ General directory created successfully: {created_general_path}")
        
        # Test 5: File type detection
        print("\n=== Test 5: File type detection ===")
        test_files = [
            "data.csv",
            "config.json", 
            "document.pdf",
            "notes.txt",
            "report.docx",
            "readme.md"
        ]
        
        expected_types = {
            "data.csv": "csv",
            "config.json": "json",
            "document.pdf": "pdf", 
            "notes.txt": "txt",
            "report.docx": "docx",
            "readme.md": "markdown"
        }
        
        for filename in test_files:
            detected_type = organizer._determine_file_type(filename)
            expected_type = expected_types[filename]
            assert detected_type == expected_type, f"File type mismatch for {filename}: {detected_type} != {expected_type}"
            print(f"✅ {filename} -> {detected_type}")
        
        # Test 6: Sector hint detection
        print("\n=== Test 6: Sector hint detection ===")
        sector_test_files = [
            ("banking_customers.csv", "banking"),
            ("patient_records.pdf", "healthcare"),
            ("investment_portfolio.json", "finance"),
            ("general_data.txt", None)
        ]
        
        for filename, expected_sector in sector_test_files:
            detected_sector = organizer._detect_sector_hint(filename)
            assert detected_sector == expected_sector, f"Sector hint mismatch for {filename}: {detected_sector} != {expected_sector}"
            print(f"✅ {filename} -> {detected_sector}")
        
        # Test 7: Type subdirectory path generation
        print("\n=== Test 7: Type subdirectory path generation ===")
        base_path = Path(temp_dir) / "test_base"
        csv_subdir = organizer.get_type_subdirectory_path(base_path, "csv")
        expected_csv_path = base_path / "csv"
        assert csv_subdir == expected_csv_path, f"CSV subdirectory path mismatch: {csv_subdir} != {expected_csv_path}"
        print(f"✅ CSV subdirectory path: {csv_subdir}")
        
        # Test 8: File organization by type
        print("\n=== Test 8: File organization by type ===")
        
        # Create some test files in a temporary source directory
        source_dir = Path(temp_dir) / "source_files"
        source_dir.mkdir()
        
        test_files_to_organize = [
            ("banking_data.csv", "csv"),
            ("config.json", "json"),
            ("report.pdf", "pdf"),
            ("notes.txt", "txt")
        ]
        
        source_file_paths = []
        for filename, _ in test_files_to_organize:
            source_file_path = source_dir / filename
            source_file_path.write_text(f"Test content for {filename}")
            source_file_paths.append(source_file_path)
        
        # Organize files by type
        organized_files = await organizer.organize_files_by_type(
            source_file_paths, 
            created_user_path, 
            copy_files=True
        )
        
        assert len(organized_files) == len(test_files_to_organize), f"Expected {len(test_files_to_organize)} organized files, got {len(organized_files)}"
        
        # Verify files are in correct type subdirectories
        for organized_path in organized_files:
            file_type = organizer._determine_file_type(organized_path.name)
            expected_parent = created_user_path / file_type
            assert organized_path.parent == expected_parent, f"File not in correct type subdirectory: {organized_path}"
            assert organized_path.exists(), f"Organized file does not exist: {organized_path}"
            print(f"✅ {organized_path.name} organized to {file_type}/ subdirectory")
        
        # Test 9: File discovery with type subdirectories
        print("\n=== Test 9: File discovery with type subdirectories ===")
        
        # Discover files including type subdirectories
        discovered_files = await organizer.discover_files(created_user_path, include_type_subdirs=True)
        
        # Should find the organized files
        assert len(discovered_files) >= len(test_files_to_organize), f"Expected at least {len(test_files_to_organize)} files, found {len(discovered_files)}"
        
        discovered_names = {f.name for f in discovered_files}
        expected_names = {filename for filename, _ in test_files_to_organize}
        
        for expected_name in expected_names:
            assert expected_name in discovered_names, f"Expected file not discovered: {expected_name}"
        
        print(f"✅ Discovered {len(discovered_files)} files including type subdirectories")
        for file in discovered_files:
            print(f"  - {file.name} ({file.type}, {file.size} bytes, sector: {file.sector_hint})")
        
        # Test 10: File discovery without type subdirectories
        print("\n=== Test 10: File discovery without type subdirectories ===")
        
        # Create a file in the main directory
        main_file = created_user_path / "main_file.csv"
        main_file.write_text("Main file content")
        
        # Discover files excluding type subdirectories
        main_files_only = await organizer.discover_files(created_user_path, include_type_subdirs=False)
        
        # Should only find the main file
        main_file_names = {f.name for f in main_files_only}
        assert "main_file.csv" in main_file_names, "Main file not discovered"
        
        # Should not find files in type subdirectories
        for filename, _ in test_files_to_organize:
            assert filename not in main_file_names, f"Type subdirectory file incorrectly discovered: {filename}"
        
        print(f"✅ Discovered {len(main_files_only)} files excluding type subdirectories")
        
        # Test 11: Recursive file discovery for general processing
        print("\n=== Test 11: Recursive file discovery ===")
        
        # Create files in general directory and subdirectories
        general_test_dir = created_general_path
        
        # Create a subdirectory structure
        subdir = general_test_dir / "subdirectory"
        subdir.mkdir(exist_ok=True)
        
        # Create files in both main and subdirectory
        (general_test_dir / "main_file.csv").write_text("Main file content")
        (subdir / "sub_file.json").write_text("Sub file content")
        
        # Discover all files recursively
        all_files = await organizer.discover_all_files(general_test_dir)
        
        assert len(all_files) >= 2, f"Expected at least 2 files, found {len(all_files)}"
        
        file_names = {f.name for f in all_files}
        assert "main_file.csv" in file_names, "main_file.csv not found"
        assert "sub_file.json" in file_names, "sub_file.json not found"
        
        print(f"✅ Recursive discovery found {len(all_files)} files")
        for file in all_files:
            print(f"  - {file.name} ({file.type})")
        
        # Test 12: File name conflict handling
        print("\n=== Test 12: File name conflict handling ===")
        
        # Create a file with the same name as an existing organized file
        duplicate_source = source_dir / "banking_data.csv"
        duplicate_source.write_text("Duplicate content")
        
        # Organize the duplicate file
        organized_duplicate = await organizer.organize_file_by_type(
            duplicate_source,
            created_user_path,
            copy_file=True
        )
        
        # Should have a different name to avoid conflict
        assert organized_duplicate.name != "banking_data.csv", "File name conflict not handled"
        assert "banking_data_" in organized_duplicate.name, "Conflict resolution naming incorrect"
        assert organized_duplicate.exists(), "Duplicate file not created"
        
        print(f"✅ File name conflict handled: {organized_duplicate.name}")
        
        print("\n🎉 All FileOrganizer tests passed!")


if __name__ == "__main__":
    asyncio.run(test_file_organizer())