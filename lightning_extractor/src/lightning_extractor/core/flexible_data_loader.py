"""
Flexible Data Loader for user-isolated and general data processing.

This module implements the FlexibleDataLoader class that supports both user-isolated
and general data loading with automatic file discovery and hierarchical organization.
"""

import logging
import os
from pathlib import Path
from typing import List, Dict, Any, Optional
import pandas as pd
import json

from .models import (
    ProcessingContext,
    ProcessingMode,
    FieldSpec,
    DerivedFieldSpec
)
from .exceptions import ProcessingError, ValidationError

logger = logging.getLogger(__name__)


class DataFile:
    """Represents a data file with metadata."""
    
    def __init__(self, path: str, name: str, file_type: str, size: int, sector_hint: Optional[str] = None):
        self.path = path
        self.name = name
        self.type = file_type
        self.size = size
        self.sector_hint = sector_hint


class LoadedDataSources:
    """Container for loaded data sources."""
    
    def __init__(
        self,
        structured_data: List[Dict[str, Any]],
        unstructured_data: List[str],
        processing_mode: ProcessingMode,
        user_id: Optional[str] = None,
        data_sources: List[DataFile] = None
    ):
        self.structured_data = structured_data
        self.unstructured_data = unstructured_data
        self.processing_mode = processing_mode
        self.user_id = user_id
        self.data_sources = data_sources or []


class FileOrganizer:
    """Handles hierarchical file organization and discovery."""
    
    def __init__(self, base_path: str = "raw_input", client_id: str = "default", resource_id: str = "default"):
        self.base_path = Path(base_path)
        self.client_id = client_id
        self.resource_id = resource_id
        
        # Validate inputs
        if not client_id or not client_id.strip():
            raise ValueError("client_id cannot be empty")
        if not resource_id or not resource_id.strip():
            raise ValueError("resource_id cannot be empty")
        
        # Sanitize client_id and resource_id to prevent path traversal
        self.client_id = self._sanitize_path_component(client_id)
        self.resource_id = self._sanitize_path_component(resource_id)
        
        logger.info(f"FileOrganizer initialized with base_path: {self.base_path}, client_id: {self.client_id}, resource_id: {self.resource_id}")
    
    def _sanitize_path_component(self, component: str) -> str:
        """Sanitize path component to prevent directory traversal attacks."""
        import re
        # Remove any path traversal attempts and invalid characters
        sanitized = re.sub(r'[^\w\-_.]', '_', component.strip())
        # Prevent empty components after sanitization
        if not sanitized:
            raise ValueError(f"Invalid path component: {component}")
        return sanitized
    
    def get_user_data_path(self, user_id: str) -> Path:
        """Get user-specific data path: raw_input/{client_id}/{resource_id}/{user_id}/"""
        if not user_id or not user_id.strip():
            raise ValueError("user_id cannot be empty")
        
        sanitized_user_id = self._sanitize_path_component(user_id)
        return self.base_path / self.client_id / self.resource_id / sanitized_user_id
    
    def get_general_data_path(self) -> Path:
        """Get general data path: raw_input/{client_id}/{resource_id}/"""
        return self.base_path / self.client_id / self.resource_id
    
    async def discover_files(self, path: Path, include_type_subdirs: bool = True) -> List[DataFile]:
        """Discover all data files in the specified path."""
        discovered_files = []
        
        if not path.exists():
            logger.warning(f"Data path does not exist: {path}")
            return discovered_files
        
        try:
            # Discover files in the main directory
            for file_path in path.iterdir():
                if file_path.is_file() and self._is_data_file(file_path):
                    file_type = self._determine_file_type(file_path.name)
                    sector_hint = self._detect_sector_hint(file_path.name)
                    
                    data_file = DataFile(
                        path=str(file_path),
                        name=file_path.name,
                        file_type=file_type,
                        size=file_path.stat().st_size,
                        sector_hint=sector_hint
                    )
                    discovered_files.append(data_file)
            
            # Also discover files in type subdirectories if requested
            if include_type_subdirs:
                supported_types = ['csv', 'json', 'pdf', 'txt', 'docx', 'markdown']
                for file_type in supported_types:
                    type_subdir = self.get_type_subdirectory_path(path, file_type)
                    if type_subdir.exists() and type_subdir.is_dir():
                        for file_path in type_subdir.iterdir():
                            if file_path.is_file() and self._is_data_file(file_path):
                                detected_type = self._determine_file_type(file_path.name)
                                sector_hint = self._detect_sector_hint(file_path.name)
                                
                                data_file = DataFile(
                                    path=str(file_path),
                                    name=file_path.name,
                                    file_type=detected_type,
                                    size=file_path.stat().st_size,
                                    sector_hint=sector_hint
                                )
                                discovered_files.append(data_file)
                    
            logger.info(f"Discovered {len(discovered_files)} data files in {path}")
            return discovered_files
            
        except Exception as e:
            logger.error(f"Error discovering files in {path}: {e}")
            raise ProcessingError(f"Failed to discover files: {e}")
    
    async def discover_all_files(self, base_path: Path) -> List[DataFile]:
        """Discover all files recursively for general processing."""
        all_files = []
        
        if not base_path.exists():
            logger.warning(f"Base path does not exist: {base_path}")
            return all_files
        
        try:
            # Walk through all subdirectories
            for root, dirs, files in os.walk(base_path):
                root_path = Path(root)
                for file_name in files:
                    file_path = root_path / file_name
                    
                    if self._is_data_file(file_path):
                        file_type = self._determine_file_type(file_name)
                        sector_hint = self._detect_sector_hint(file_name)
                        
                        data_file = DataFile(
                            path=str(file_path),
                            name=file_name,
                            file_type=file_type,
                            size=file_path.stat().st_size,
                            sector_hint=sector_hint
                        )
                        all_files.append(data_file)
            
            logger.info(f"Discovered {len(all_files)} total files in {base_path}")
            return all_files
            
        except Exception as e:
            logger.error(f"Error discovering all files in {base_path}: {e}")
            raise ProcessingError(f"Failed to discover all files: {e}")
    
    def _is_data_file(self, file_path: Path) -> bool:
        """Check if a file is a supported data file."""
        supported_extensions = {'.csv', '.json', '.pdf', '.txt', '.docx', '.md'}
        return file_path.suffix.lower() in supported_extensions
    
    def _determine_file_type(self, file_name: str) -> str:
        """Determine file type from extension."""
        extension = Path(file_name).suffix.lower()
        type_mapping = {
            '.csv': 'csv',
            '.json': 'json',
            '.pdf': 'pdf',
            '.txt': 'txt',
            '.docx': 'docx',
            '.md': 'markdown'
        }
        return type_mapping.get(extension, 'unknown')
    
    def _detect_sector_hint(self, file_name: str) -> Optional[str]:
        """Detect sector hint from file name."""
        file_name_lower = file_name.lower()
        
        sector_keywords = {
            'banking': ['bank', 'account', 'transaction', 'customer', 'credit', 'debit'],
            'healthcare': ['patient', 'medical', 'health', 'diagnosis', 'treatment'],
            'finance': ['investment', 'portfolio', 'financial', 'asset', 'return']
        }
        
        for sector, keywords in sector_keywords.items():
            if any(keyword in file_name_lower for keyword in keywords):
                return sector
        
        return None
    
    def get_type_subdirectory_path(self, base_path: Path, file_type: str) -> Path:
        """Get subdirectory path for organizing files by type."""
        return base_path / file_type
    
    async def create_directory_structure(self, user_id: Optional[str] = None, create_type_subdirs: bool = True) -> Path:
        """Create directory structure for data organization."""
        if user_id:
            target_path = self.get_user_data_path(user_id)
        else:
            target_path = self.get_general_data_path()
        
        try:
            target_path.mkdir(parents=True, exist_ok=True)
            
            # Create subdirectories for each file type if requested
            if create_type_subdirs:
                supported_types = ['csv', 'json', 'pdf', 'txt', 'docx', 'markdown']
                for file_type in supported_types:
                    type_dir = self.get_type_subdirectory_path(target_path, file_type)
                    type_dir.mkdir(exist_ok=True)
                    logger.debug(f"Created type subdirectory: {type_dir}")
            
            # Set proper permissions for user isolation
            self._set_directory_permissions(target_path)
            
            logger.info(f"Created directory structure: {target_path}")
            return target_path
        except Exception as e:
            logger.error(f"Error creating directory structure {target_path}: {e}")
            raise ProcessingError(f"Failed to create directory structure: {e}")
    
    async def organize_file_by_type(self, file_path: Path, target_base_path: Path, copy_file: bool = True) -> Path:
        """
        Organize a file into the appropriate type subdirectory.
        
        Args:
            file_path: Source file path
            target_base_path: Base directory where file should be organized
            copy_file: If True, copy the file; if False, move the file
            
        Returns:
            Path to the organized file
        """
        if not file_path.exists():
            raise ProcessingError(f"Source file does not exist: {file_path}")
        
        file_type = self._determine_file_type(file_path.name)
        type_subdir = self.get_type_subdirectory_path(target_base_path, file_type)
        
        # Ensure type subdirectory exists
        type_subdir.mkdir(parents=True, exist_ok=True)
        
        # Determine target file path
        target_file_path = type_subdir / file_path.name
        
        # Handle file name conflicts by adding a suffix
        counter = 1
        original_target = target_file_path
        while target_file_path.exists():
            stem = original_target.stem
            suffix = original_target.suffix
            target_file_path = original_target.parent / f"{stem}_{counter}{suffix}"
            counter += 1
        
        try:
            if copy_file:
                import shutil
                shutil.copy2(file_path, target_file_path)
                logger.info(f"Copied file {file_path} to {target_file_path}")
            else:
                file_path.rename(target_file_path)
                logger.info(f"Moved file {file_path} to {target_file_path}")
            
            return target_file_path
            
        except Exception as e:
            logger.error(f"Error organizing file {file_path}: {e}")
            raise ProcessingError(f"Failed to organize file: {e}")
    
    async def organize_files_by_type(self, source_files: List[Path], target_base_path: Path, copy_files: bool = True) -> List[Path]:
        """
        Organize multiple files into type subdirectories.
        
        Args:
            source_files: List of source file paths
            target_base_path: Base directory where files should be organized
            copy_files: If True, copy files; if False, move files
            
        Returns:
            List of organized file paths
        """
        organized_files = []
        
        for file_path in source_files:
            if self._is_data_file(file_path):
                try:
                    organized_path = await self.organize_file_by_type(file_path, target_base_path, copy_files)
                    organized_files.append(organized_path)
                except Exception as e:
                    logger.error(f"Failed to organize file {file_path}: {e}")
                    # Continue with other files
                    continue
        
        logger.info(f"Organized {len(organized_files)} files by type in {target_base_path}")
        return organized_files
    
    def _set_directory_permissions(self, directory_path: Path) -> None:
        """Set appropriate permissions for user isolation."""
        try:
            # Set directory permissions to 755 (owner: rwx, group: rx, others: rx)
            # This ensures proper isolation while allowing necessary access
            import stat
            directory_path.chmod(stat.S_IRWXU | stat.S_IRGRP | stat.S_IXGRP | stat.S_IROTH | stat.S_IXOTH)
            logger.debug(f"Set permissions for directory: {directory_path}")
        except Exception as e:
            logger.warning(f"Could not set permissions for {directory_path}: {e}")
            # Don't raise an exception as this might not be critical on all systems


class DataParser:
    """Handles multi-format file parsing."""
    
    def __init__(self):
        self.parsers = {
            'csv': self._parse_csv,
            'json': self._parse_json,
            'pdf': self._parse_pdf,
            'txt': self._parse_text,
            'docx': self._parse_docx,
            'markdown': self._parse_markdown
        }
    
    async def parse_files(self, files: List[DataFile]) -> 'ParsedData':
        """Parse multiple files and return structured and unstructured data."""
        structured_data = []
        unstructured_data = []
        
        for file in files:
            try:
                logger.debug(f"Parsing file: {file.name} (type: {file.type})")
                
                parser = self.parsers.get(file.type)
                if not parser:
                    logger.warning(f"No parser available for file type: {file.type}")
                    continue
                
                parsed_content = await parser(file.path)
                
                if file.type in ['csv', 'json']:
                    # Structured data
                    if isinstance(parsed_content, list):
                        structured_data.extend(parsed_content)
                    elif isinstance(parsed_content, dict):
                        structured_data.append(parsed_content)
                    else:
                        structured_data.append({"content": parsed_content, "source": file.name})
                else:
                    # Unstructured data
                    unstructured_data.append(f"File: {file.name}\n{parsed_content}")
                    
            except Exception as e:
                logger.error(f"Error parsing file {file.name}: {e}")
                # Continue with other files instead of failing completely
                unstructured_data.append(f"File: {file.name}\nError: Failed to parse - {str(e)}")
        
        logger.info(f"Parsed {len(structured_data)} structured records and {len(unstructured_data)} unstructured documents")
        return ParsedData(structured_data, unstructured_data)
    
    async def _parse_csv(self, file_path: str) -> List[Dict[str, Any]]:
        """Parse CSV file using pandas."""
        try:
            df = pd.read_csv(file_path)
            # Convert to list of dictionaries
            return df.to_dict('records')
        except Exception as e:
            logger.error(f"Error parsing CSV file {file_path}: {e}")
            raise ProcessingError(f"Failed to parse CSV file: {e}")
    
    async def _parse_json(self, file_path: str) -> Any:
        """Parse JSON file."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Error parsing JSON file {file_path}: {e}")
            raise ProcessingError(f"Failed to parse JSON file: {e}")
    
    async def _parse_pdf(self, file_path: str) -> str:
        """Parse PDF file (placeholder - would use PyPDF2 or similar)."""
        try:
            # Placeholder implementation - in real scenario would use PyPDF2, pdfplumber, etc.
            logger.warning(f"PDF parsing not fully implemented for {file_path}")
            return f"PDF content from {Path(file_path).name} (parsing not implemented)"
        except Exception as e:
            logger.error(f"Error parsing PDF file {file_path}: {e}")
            raise ProcessingError(f"Failed to parse PDF file: {e}")
    
    async def _parse_text(self, file_path: str) -> str:
        """Parse text file."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as e:
            logger.error(f"Error parsing text file {file_path}: {e}")
            raise ProcessingError(f"Failed to parse text file: {e}")
    
    async def _parse_docx(self, file_path: str) -> str:
        """Parse DOCX file (placeholder - would use python-docx)."""
        try:
            # Placeholder implementation - in real scenario would use python-docx
            logger.warning(f"DOCX parsing not fully implemented for {file_path}")
            return f"DOCX content from {Path(file_path).name} (parsing not implemented)"
        except Exception as e:
            logger.error(f"Error parsing DOCX file {file_path}: {e}")
            raise ProcessingError(f"Failed to parse DOCX file: {e}")
    
    async def _parse_markdown(self, file_path: str) -> str:
        """Parse Markdown file."""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        except Exception as e:
            logger.error(f"Error parsing Markdown file {file_path}: {e}")
            raise ProcessingError(f"Failed to parse Markdown file: {e}")


class ParsedData:
    """Container for parsed data."""
    
    def __init__(self, structured: List[Dict[str, Any]], unstructured: List[str]):
        self.structured = structured
        self.unstructured = unstructured


class FlexibleDataLoader:
    """
    Flexible data loader supporting both user-isolated and general data processing.
    
    Responsibilities:
    - Support both user-isolated and general data loading
    - Automatic file discovery and organization
    - Sector validation and filtering (basic implementation)
    - Hierarchical data organization
    - Multi-format file parsing
    """
    
    def __init__(
        self,
        base_data_path: str = "raw_input",
        client_id: str = "default",
        resource_id: str = "default"
    ):
        self.file_organizer = FileOrganizer(base_data_path, client_id, resource_id)
        self.data_parser = DataParser()
        
        logger.info(f"FlexibleDataLoader initialized with base_path: {base_data_path}")
    
    async def load_data(self, context: ProcessingContext) -> LoadedDataSources:
        """
        Load data based on processing mode and context.
        
        Args:
            context: Processing context containing mode, user_id, etc.
            
        Returns:
            LoadedDataSources: Loaded and parsed data
        """
        try:
            if context.processing_mode == ProcessingMode.USER_ISOLATED:
                return await self._load_user_specific_data(context)
            else:
                return await self._load_general_data(context)
                
        except Exception as e:
            logger.error(f"Error loading data for context {context.request_id}: {e}")
            raise ProcessingError(f"Failed to load data: {e}")
    
    async def _load_user_specific_data(self, context: ProcessingContext) -> LoadedDataSources:
        """Load data specific to user_id."""
        if not context.user_id:
            raise ValidationError("user_id is required for user-isolated processing")
        
        logger.info(f"Loading user-specific data for user_id: {context.user_id}")
        
        # Get user-specific data path
        user_data_path = self.file_organizer.get_user_data_path(context.user_id)
        
        # Discover files in user directory
        discovered_files = await self.file_organizer.discover_files(user_data_path)
        
        # Apply sector filtering if specified
        if context.sector:
            discovered_files = self._filter_files_by_sector(discovered_files, context.sector)
        
        # Parse files
        parsed_data = await self.data_parser.parse_files(discovered_files)
        
        return LoadedDataSources(
            structured_data=parsed_data.structured,
            unstructured_data=parsed_data.unstructured,
            processing_mode=ProcessingMode.USER_ISOLATED,
            user_id=context.user_id,
            data_sources=discovered_files
        )
    
    async def _load_general_data(self, context: ProcessingContext) -> LoadedDataSources:
        """Load all available data for comprehensive processing."""
        logger.info("Loading general data for comprehensive processing")
        
        # Get general data path
        general_data_path = self.file_organizer.get_general_data_path()
        
        # Discover all available files
        all_files = await self.file_organizer.discover_all_files(general_data_path)
        
        # Apply sector filtering if specified
        if context.sector:
            all_files = self._filter_files_by_sector(all_files, context.sector)
        
        # Parse files
        parsed_data = await self.data_parser.parse_files(all_files)
        
        return LoadedDataSources(
            structured_data=parsed_data.structured,
            unstructured_data=parsed_data.unstructured,
            processing_mode=context.processing_mode,
            user_id=None,
            data_sources=all_files
        )
    
    def _filter_files_by_sector(self, files: List[DataFile], sector: str) -> List[DataFile]:
        """Basic sector filtering based on file names and hints."""
        if not sector:
            return files
        
        filtered_files = []
        
        for file in files:
            # Check sector hint from file name
            if file.sector_hint == sector:
                filtered_files.append(file)
            # Also check if sector is mentioned in file name
            elif sector.lower() in file.name.lower():
                filtered_files.append(file)
            # For general sector, include all files
            elif sector.lower() == 'general':
                filtered_files.append(file)
        
        logger.info(f"Filtered {len(files)} files to {len(filtered_files)} files for sector: {sector}")
        return filtered_files
    
    async def create_data_structure(self, user_id: Optional[str] = None) -> Path:
        """Create appropriate directory structure for data organization."""
        return await self.file_organizer.create_directory_structure(user_id)
    
    def get_data_path_info(self, user_id: Optional[str] = None) -> Dict[str, Any]:
        """Get information about data paths."""
        if user_id:
            user_path = self.file_organizer.get_user_data_path(user_id)
            return {
                "mode": "user_isolated",
                "user_id": user_id,
                "path": str(user_path),
                "exists": user_path.exists()
            }
        else:
            general_path = self.file_organizer.get_general_data_path()
            return {
                "mode": "general",
                "user_id": None,
                "path": str(general_path),
                "exists": general_path.exists()
            }
    
    async def validate_data_availability(self, context: ProcessingContext) -> Dict[str, Any]:
        """Validate that data is available for the given context."""
        validation_result = {
            "data_available": False,
            "file_count": 0,
            "data_path": "",
            "issues": []
        }
        
        try:
            if context.processing_mode == ProcessingMode.USER_ISOLATED:
                if not context.user_id:
                    validation_result["issues"].append("user_id required for user-isolated mode")
                    return validation_result
                
                data_path = self.file_organizer.get_user_data_path(context.user_id)
                validation_result["data_path"] = str(data_path)
                
                if not data_path.exists():
                    validation_result["issues"].append(f"User data directory does not exist: {data_path}")
                    return validation_result
                
                files = await self.file_organizer.discover_files(data_path)
            else:
                data_path = self.file_organizer.get_general_data_path()
                validation_result["data_path"] = str(data_path)
                
                if not data_path.exists():
                    validation_result["issues"].append(f"General data directory does not exist: {data_path}")
                    return validation_result
                
                files = await self.file_organizer.discover_all_files(data_path)
            
            # Apply sector filtering if specified
            if context.sector:
                files = self._filter_files_by_sector(files, context.sector)
            
            validation_result["file_count"] = len(files)
            validation_result["data_available"] = len(files) > 0
            
            if len(files) == 0:
                validation_result["issues"].append("No data files found")
            
            return validation_result
            
        except Exception as e:
            validation_result["issues"].append(f"Error validating data availability: {e}")
            return validation_result