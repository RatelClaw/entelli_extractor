"""
Request state management for tracking extraction requests.

This module provides in-memory state management for extraction requests.
In production, this should be backed by Redis for persistence and scalability.

Requirements: 10.3, 11.1
"""

from typing import Dict, Any, Optional
import asyncio
import time
import logging

logger = logging.getLogger(__name__)


class RequestState:
    """Represents the state of an extraction request."""
    
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    PARTIAL = "partial"


class RequestStateManager:
    """
    Manages the lifecycle and state of extraction requests.
    
    Provides in-memory storage for request states. For production deployment,
    this should be replaced with Redis-backed storage for persistence and
    distributed access.
    """
    
    def __init__(self):
        """Initialize the state manager with in-memory storage."""
        self._states: Dict[str, Dict[str, Any]] = {}
        self._lock = asyncio.Lock()
    
    async def create_request(self, request_id: str, request_data: Dict[str, Any]) -> None:
        """
        Create a new request state entry.
        
        Args:
            request_id: Unique identifier for the request
            request_data: Request payload data
        
        Raises:
            ValueError: If request_id already exists
        """
        async with self._lock:
            if request_id in self._states:
                raise ValueError(f"Request {request_id} already exists")
            
            self._states[request_id] = {
                "request_id": request_id,
                "status": RequestState.PENDING,
                "request_data": request_data,
                "output_data": {},
                "metadata": {
                    "created_at": time.time(),
                    "updated_at": time.time(),
                },
                "errors": [],
                "progress": 0.0,
            }
            
            logger.info(f"Created state for request: {request_id}")
    
    async def get_request_state(self, request_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve the current state of a request.
        
        Args:
            request_id: Unique identifier for the request
        
        Returns:
            Optional[Dict[str, Any]]: Request state or None if not found
        """
        async with self._lock:
            return self._states.get(request_id)
    
    async def update_request_state(
        self,
        request_id: str,
        status: Optional[str] = None,
        output_data: Optional[Dict[str, Any]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        errors: Optional[list] = None,
        progress: Optional[float] = None,
    ) -> None:
        """
        Update the state of an existing request.
        
        Args:
            request_id: Unique identifier for the request
            status: New status value
            output_data: Extracted output data
            metadata: Additional metadata
            errors: List of errors
            progress: Progress percentage (0.0 to 1.0)
        
        Raises:
            ValueError: If request_id does not exist
        """
        async with self._lock:
            if request_id not in self._states:
                raise ValueError(f"Request {request_id} not found")
            
            state = self._states[request_id]
            
            if status is not None:
                state["status"] = status
            
            if output_data is not None:
                state["output_data"] = output_data
            
            if metadata is not None:
                state["metadata"].update(metadata)
            
            if errors is not None:
                state["errors"] = errors
            
            if progress is not None:
                state["progress"] = progress
            
            state["metadata"]["updated_at"] = time.time()
            
            logger.info(f"Updated state for request: {request_id}, status: {state['status']}")
    
    async def delete_request_state(self, request_id: str) -> None:
        """
        Delete a request state entry.
        
        Args:
            request_id: Unique identifier for the request
        """
        async with self._lock:
            if request_id in self._states:
                del self._states[request_id]
                logger.info(f"Deleted state for request: {request_id}")
    
    async def list_requests(
        self,
        status: Optional[str] = None,
        limit: int = 100,
    ) -> list:
        """
        List requests, optionally filtered by status.
        
        Args:
            status: Filter by status (optional)
            limit: Maximum number of requests to return
        
        Returns:
            list: List of request states
        """
        async with self._lock:
            requests = list(self._states.values())
            
            if status:
                requests = [r for r in requests if r["status"] == status]
            
            # Sort by creation time (newest first)
            requests.sort(key=lambda r: r["metadata"]["created_at"], reverse=True)
            
            return requests[:limit]
    
    async def cleanup_old_requests(self, max_age_seconds: int = 86400) -> int:
        """
        Clean up old completed/failed requests.
        
        Args:
            max_age_seconds: Maximum age in seconds (default: 24 hours)
        
        Returns:
            int: Number of requests cleaned up
        """
        current_time = time.time()
        cutoff_time = current_time - max_age_seconds
        
        async with self._lock:
            to_delete = []
            
            for request_id, state in self._states.items():
                # Only cleanup completed or failed requests
                if state["status"] in [RequestState.COMPLETED, RequestState.FAILED]:
                    created_at = state["metadata"]["created_at"]
                    if created_at < cutoff_time:
                        to_delete.append(request_id)
            
            for request_id in to_delete:
                del self._states[request_id]
            
            if to_delete:
                logger.info(f"Cleaned up {len(to_delete)} old requests")
            
            return len(to_delete)
