"""
Processing Mode Selector for flexible data isolation and processing strategies.

This module implements the logic for selecting appropriate processing modes based on
user_id presence, data availability, and extraction intent requirements.
"""

import os
import logging
from typing import Optional, Dict, Any
from pathlib import Path

from .models import (
    ProcessingMode,
    SimpleExtractionRequest,
    ProcessingContext,
    QualityRequirements
)
from .exceptions import UserDataNotFoundError, ProcessingModeError

logger = logging.getLogger(__name__)


class ProcessingModeSelector:
    """
    Selects appropriate processing mode based on request characteristics and data availability.
    
    Supports:
    - User-isolated processing when user_id is provided and user data exists
    - General processing for comprehensive analysis
    - Fallback strategies when user data doesn't exist
    - Knowledge graph comprehensive processing mode
    """
    
    def __init__(self, base_data_path: str = "raw_input", client_id: str = "default", resource_id: str = "default"):
        """
        Initialize the ProcessingModeSelector.
        
        Args:
            base_data_path: Base path for data storage
            client_id: Client identifier for multi-tenant support
            resource_id: Resource identifier for data organization
        """
        self.base_data_path = Path(base_data_path)
        self.client_id = client_id
        self.resource_id = resource_id
        
        # Mode selection strategies
        self.mode_strategies = {
            ProcessingMode.USER_ISOLATED: self._user_isolated_strategy,
            ProcessingMode.GENERAL: self._general_strategy,
            ProcessingMode.GENERAL_WITH_WARNING: self._general_with_warning_strategy,
            ProcessingMode.HYBRID: self._hybrid_strategy
        }
        
        logger.info(f"ProcessingModeSelector initialized with base_path: {self.base_data_path}")
    
    def select_mode(self, request: SimpleExtractionRequest) -> ProcessingMode:
        """
        Select appropriate processing mode based on request characteristics.
        
        Args:
            request: The extraction request containing user_id, extraction_intent, etc.
            
        Returns:
            ProcessingMode: The selected processing mode
            
        Raises:
            ProcessingModeError: If mode selection fails
        """
        try:
            logger.info(f"Selecting processing mode for request with intent: {request.extraction_intent}, user_id: {request.user_id}")
            
            # For knowledge graphs and comprehensive analysis, always use general processing
            if request.extraction_intent == "knowledge_graph":
                logger.info("Knowledge graph intent detected, selecting GENERAL mode for comprehensive processing")
                return ProcessingMode.GENERAL
            
            # Check if user_id is provided
            if request.user_id:
                # Check if user-specific data exists
                if self._user_data_exists(request.user_id, request.extraction_intent):
                    logger.info(f"User data found for user_id: {request.user_id}, selecting USER_ISOLATED mode")
                    return ProcessingMode.USER_ISOLATED
                else:
                    # Fallback to general processing with warning
                    logger.warning(f"User data not found for user_id: {request.user_id}, falling back to GENERAL_WITH_WARNING mode")
                    return ProcessingMode.GENERAL_WITH_WARNING
            
            # Default to general processing for requests without user_id
            logger.info("No user_id provided, selecting GENERAL mode")
            return ProcessingMode.GENERAL
            
        except Exception as e:
            logger.error(f"Error selecting processing mode: {e}")
            raise ProcessingModeError(f"Failed to select processing mode: {e}")
    
    def _user_data_exists(self, user_id: str, extraction_intent: str) -> bool:
        """
        Check if user-specific data exists for the given intent.
        
        Args:
            user_id: User identifier
            extraction_intent: Type of extraction being performed
            
        Returns:
            bool: True if user data exists, False otherwise
        """
        try:
            # Construct user-specific data path
            user_data_path = self._get_user_data_path(user_id)
            
            logger.debug(f"Checking for user data at path: {user_data_path}")
            
            # Check if directory exists
            if not user_data_path.exists():
                logger.debug(f"User data directory does not exist: {user_data_path}")
                return False
            
            # Check if directory contains any files
            files = list(user_data_path.iterdir())
            data_files = [f for f in files if f.is_file() and self._is_data_file(f)]
            
            if not data_files:
                logger.debug(f"No data files found in user directory: {user_data_path}")
                return False
            
            logger.debug(f"Found {len(data_files)} data files for user {user_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error checking user data existence for user_id {user_id}: {e}")
            return False
    
    def _get_user_data_path(self, user_id: str) -> Path:
        """
        Get the path to user-specific data directory.
        
        Args:
            user_id: User identifier
            
        Returns:
            Path: Path to user data directory
        """
        return self.base_data_path / self.client_id / self.resource_id / user_id
    
    def _get_general_data_path(self) -> Path:
        """
        Get the path to general data directory.
        
        Returns:
            Path: Path to general data directory
        """
        return self.base_data_path / self.client_id / self.resource_id
    
    def _is_data_file(self, file_path: Path) -> bool:
        """
        Check if a file is a supported data file.
        
        Args:
            file_path: Path to the file
            
        Returns:
            bool: True if file is a supported data file
        """
        supported_extensions = {'.csv', '.json', '.pdf', '.txt', '.docx', '.md'}
        return file_path.suffix.lower() in supported_extensions
    
    def get_data_path_for_mode(self, mode: ProcessingMode, user_id: Optional[str] = None) -> Path:
        """
        Get the appropriate data path for the given processing mode.
        
        Args:
            mode: Processing mode
            user_id: User identifier (required for user-isolated mode)
            
        Returns:
            Path: Path to data directory for the mode
            
        Raises:
            ValueError: If user_id is required but not provided
        """
        if mode == ProcessingMode.USER_ISOLATED:
            if not user_id:
                raise ValueError("user_id is required for USER_ISOLATED mode")
            return self._get_user_data_path(user_id)
        else:
            return self._get_general_data_path()
    
    def validate_mode_requirements(self, mode: ProcessingMode, request: SimpleExtractionRequest) -> bool:
        """
        Validate that the selected mode meets the requirements for the request.
        
        Args:
            mode: Selected processing mode
            request: Extraction request
            
        Returns:
            bool: True if mode is valid for the request
        """
        try:
            if mode == ProcessingMode.USER_ISOLATED:
                # User-isolated mode requires user_id and existing user data
                if not request.user_id:
                    logger.error("USER_ISOLATED mode requires user_id")
                    return False
                
                if not self._user_data_exists(request.user_id, request.extraction_intent):
                    logger.error(f"USER_ISOLATED mode requires existing user data for user_id: {request.user_id}")
                    return False
            
            elif mode == ProcessingMode.GENERAL_WITH_WARNING:
                # This mode is used when user_id is provided but no user data exists
                if not request.user_id:
                    logger.error("GENERAL_WITH_WARNING mode should only be used when user_id is provided but no user data exists")
                    return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error validating mode requirements: {e}")
            return False
    
    def get_mode_description(self, mode: ProcessingMode) -> str:
        """
        Get a human-readable description of the processing mode.
        
        Args:
            mode: Processing mode
            
        Returns:
            str: Description of the mode
        """
        descriptions = {
            ProcessingMode.USER_ISOLATED: "Processing only user-specific data with complete isolation",
            ProcessingMode.GENERAL: "Processing all available data for comprehensive analysis",
            ProcessingMode.GENERAL_WITH_WARNING: "Processing all available data (user-specific data not found)",
            ProcessingMode.HYBRID: "Processing combination of user-specific and general data"
        }
        return descriptions.get(mode, f"Unknown mode: {mode}")
    
    def create_processing_context(self, request: SimpleExtractionRequest, mode: ProcessingMode) -> ProcessingContext:
        """
        Create a ProcessingContext based on the request and selected mode.
        
        Args:
            request: The extraction request
            mode: Selected processing mode
            
        Returns:
            ProcessingContext: Context for processing
        """
        # Extract quality requirements from desired output
        quality_requirements = QualityRequirements(
            required_fields=list(request.desired_output.required_fields.keys()),
            optional_fields=list(request.desired_output.optional_fields.keys()),
            minimum_score=0.8,  # Default quality threshold
            max_retry_attempts=3
        )
        
        # Generate unique request ID if not provided
        import uuid
        request_id = str(uuid.uuid4())
        
        return ProcessingContext(
            request_id=request_id,
            extraction_intent=request.extraction_intent,
            desired_output=request.desired_output,
            user_id=request.user_id,
            sector=request.sector,
            processing_mode=mode,
            quality_requirements=quality_requirements,
            session_id=request.session_id,
            source_type=request.source_type,
            event_id=request.event_id,
            datetime_utc=request.datetime_utc,
            org_id=request.org_id
        )
    
    # Strategy methods for different processing modes
    def _user_isolated_strategy(self, request: SimpleExtractionRequest) -> Dict[str, Any]:
        """Strategy for user-isolated processing."""
        return {
            "data_path": self._get_user_data_path(request.user_id),
            "isolation_enabled": True,
            "user_filtering": True,
            "cache_key_prefix": f"user_{request.user_id}",
            "description": "User-specific data processing with complete isolation"
        }
    
    def _general_strategy(self, request: SimpleExtractionRequest) -> Dict[str, Any]:
        """Strategy for general processing."""
        return {
            "data_path": self._get_general_data_path(),
            "isolation_enabled": False,
            "user_filtering": False,
            "cache_key_prefix": "general",
            "description": "Comprehensive processing of all available data"
        }
    
    def _general_with_warning_strategy(self, request: SimpleExtractionRequest) -> Dict[str, Any]:
        """Strategy for general processing with warning (fallback)."""
        return {
            "data_path": self._get_general_data_path(),
            "isolation_enabled": False,
            "user_filtering": False,
            "cache_key_prefix": "general",
            "warning": f"User data not found for user_id: {request.user_id}, using general data",
            "description": "Fallback to general processing due to missing user data"
        }
    
    def _hybrid_strategy(self, request: SimpleExtractionRequest) -> Dict[str, Any]:
        """Strategy for hybrid processing (combination of user and general data)."""
        return {
            "data_path": self._get_general_data_path(),
            "user_data_path": self._get_user_data_path(request.user_id) if request.user_id else None,
            "isolation_enabled": False,
            "user_filtering": True,
            "cache_key_prefix": f"hybrid_{request.user_id}" if request.user_id else "hybrid_general",
            "description": "Hybrid processing combining user-specific and general data"
        }
    
    def get_processing_strategy(self, mode: ProcessingMode, request: SimpleExtractionRequest) -> Dict[str, Any]:
        """
        Get the processing strategy configuration for the given mode.
        
        Args:
            mode: Processing mode
            request: Extraction request
            
        Returns:
            Dict[str, Any]: Strategy configuration
        """
        strategy_func = self.mode_strategies.get(mode)
        if not strategy_func:
            raise ProcessingModeError(f"No strategy defined for mode: {mode}")
        
        return strategy_func(request)


