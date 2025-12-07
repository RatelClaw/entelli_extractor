"""
Authentication and security middleware for the API.

This module implements API key authentication and input sanitization
to protect against security vulnerabilities.

Requirements: 10.5
"""

from fastapi import Request, HTTPException, status, Depends
from fastapi.security import APIKeyHeader
from typing import Optional
import os
import logging
from pathlib import Path

from ..config.settings import get_config

logger = logging.getLogger(__name__)

# API Key security scheme
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


class AuthenticationError(Exception):
    """Raised when authentication fails."""
    pass


class SecurityValidator:
    """
    Validates and sanitizes security-sensitive inputs.
    
    Provides methods to prevent common security vulnerabilities like
    directory traversal attacks.
    """
    
    @staticmethod
    def sanitize_file_path(file_path: str, allowed_base_paths: Optional[list] = None) -> str:
        """
        Sanitize and validate file paths to prevent directory traversal attacks.
        
        Args:
            file_path: The file path to sanitize
            allowed_base_paths: List of allowed base directories (optional)
        
        Returns:
            str: Sanitized file path
        
        Raises:
            ValueError: If the path is invalid or attempts directory traversal
        """
        if not file_path:
            raise ValueError("File path cannot be empty")
        
        # Remove any null bytes
        if '\x00' in file_path:
            raise ValueError("File path contains null bytes")
        
        # Resolve the path to its absolute form
        try:
            resolved_path = Path(file_path).resolve()
        except (ValueError, OSError) as e:
            raise ValueError(f"Invalid file path: {e}")
        
        # Check for directory traversal attempts
        path_str = str(resolved_path)
        if '..' in Path(file_path).parts:
            raise ValueError("Directory traversal detected in file path")
        
        # If allowed base paths are specified, verify the path is within them
        if allowed_base_paths:
            is_allowed = False
            for base_path in allowed_base_paths:
                try:
                    base_resolved = Path(base_path).resolve()
                    # Check if the resolved path is within the allowed base
                    if resolved_path.is_relative_to(base_resolved):
                        is_allowed = True
                        break
                except (ValueError, OSError):
                    continue
            
            if not is_allowed:
                raise ValueError(
                    f"File path is outside allowed directories: {file_path}"
                )
        
        return str(resolved_path)
    
    @staticmethod
    def sanitize_file_paths(file_paths: list, allowed_base_paths: Optional[list] = None) -> list:
        """
        Sanitize a list of file paths.
        
        Args:
            file_paths: List of file paths to sanitize
            allowed_base_paths: List of allowed base directories (optional)
        
        Returns:
            list: List of sanitized file paths
        
        Raises:
            ValueError: If any path is invalid
        """
        sanitized = []
        for file_path in file_paths:
            sanitized.append(
                SecurityValidator.sanitize_file_path(file_path, allowed_base_paths)
            )
        return sanitized
    
    @staticmethod
    def validate_request_id(request_id: str) -> None:
        """
        Validate request ID format to prevent injection attacks.
        
        Args:
            request_id: The request ID to validate
        
        Raises:
            ValueError: If the request ID is invalid
        """
        if not request_id:
            raise ValueError("Request ID cannot be empty")
        
        # Check length
        if len(request_id) > 256:
            raise ValueError("Request ID is too long (max 256 characters)")
        
        # Check for null bytes or control characters
        if any(ord(c) < 32 for c in request_id):
            raise ValueError("Request ID contains invalid characters")
        
        # Check for path traversal patterns
        if '..' in request_id or '/' in request_id or '\\' in request_id:
            raise ValueError("Request ID contains invalid path characters")


class APIKeyValidator:
    """
    Validates API keys for authentication.
    
    In production, this should validate against a database or key management service.
    For now, it validates against environment variables.
    """
    
    def __init__(self):
        """Initialize the API key validator."""
        self.config = get_config()
        # Load valid API keys from environment
        # Format: API_KEYS=key1,key2,key3
        api_keys_str = os.getenv("API_KEYS", "")
        self.valid_api_keys = set(
            key.strip() for key in api_keys_str.split(",") if key.strip()
        )
        
        # If no API keys are configured, log a warning
        if not self.valid_api_keys:
            logger.warning(
                "No API keys configured. Set API_KEYS environment variable "
                "to enable authentication."
            )
    
    def is_authentication_enabled(self) -> bool:
        """
        Check if API key authentication is enabled.
        
        Returns:
            bool: True if authentication is enabled
        """
        return bool(self.valid_api_keys)
    
    def validate_api_key(self, api_key: Optional[str]) -> bool:
        """
        Validate an API key.
        
        Args:
            api_key: The API key to validate
        
        Returns:
            bool: True if the API key is valid
        """
        if not self.is_authentication_enabled():
            # If no API keys are configured, allow all requests
            return True
        
        if not api_key:
            return False
        
        return api_key in self.valid_api_keys
    
    def get_api_key_info(self, api_key: str) -> dict:
        """
        Get information about an API key.
        
        Args:
            api_key: The API key
        
        Returns:
            dict: API key information (for rate limiting, etc.)
        """
        # In production, this would fetch from a database
        # For now, return basic info
        return {
            "api_key": api_key[:8] + "..." if len(api_key) > 8 else api_key,
            "is_valid": self.validate_api_key(api_key),
        }


# Global validator instance
_api_key_validator: Optional[APIKeyValidator] = None


def get_api_key_validator() -> APIKeyValidator:
    """Get or create the global API key validator instance."""
    global _api_key_validator
    if _api_key_validator is None:
        _api_key_validator = APIKeyValidator()
    return _api_key_validator


async def verify_api_key(api_key: Optional[str] = Depends(api_key_header)) -> str:
    """
    Dependency to verify API key authentication.
    
    Args:
        api_key: API key from request header
    
    Returns:
        str: Validated API key
    
    Raises:
        HTTPException: If authentication fails
    """
    validator = get_api_key_validator()
    
    # If authentication is not enabled, allow the request
    if not validator.is_authentication_enabled():
        return "unauthenticated"
    
    # Validate the API key
    if not validator.validate_api_key(api_key):
        logger.warning(f"Invalid API key attempt: {api_key[:8] if api_key else 'None'}...")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key",
            headers={"WWW-Authenticate": "ApiKey"},
        )
    
    return api_key


def validate_request_security(request_data: dict) -> dict:
    """
    Validate and sanitize request data for security.
    
    Args:
        request_data: Request data dictionary
    
    Returns:
        dict: Sanitized request data
    
    Raises:
        ValueError: If validation fails
    """
    # Validate request ID
    if "request_id" in request_data:
        SecurityValidator.validate_request_id(request_data["request_id"])
    
    # Sanitize file paths
    # Note: In production, you should configure allowed_base_paths
    allowed_base_paths = None  # Allow all paths for now
    
    if "structured_input_file_paths_json" in request_data:
        paths = request_data["structured_input_file_paths_json"]
        if paths:
            request_data["structured_input_file_paths_json"] = \
                SecurityValidator.sanitize_file_paths(paths, allowed_base_paths)
    
    if "structured_input_file_paths_csv" in request_data:
        paths = request_data["structured_input_file_paths_csv"]
        if paths:
            request_data["structured_input_file_paths_csv"] = \
                SecurityValidator.sanitize_file_paths(paths, allowed_base_paths)
    
    if "unstructured_input_file_paths" in request_data:
        paths = request_data["unstructured_input_file_paths"]
        if paths:
            request_data["unstructured_input_file_paths"] = \
                SecurityValidator.sanitize_file_paths(paths, allowed_base_paths)
    
    return request_data
