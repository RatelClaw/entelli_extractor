"""
Streaming response handlers for real-time data extraction updates.

Implements Server-Sent Events (SSE), WebSocket handlers, and streaming coordination
for real-time progress tracking and result delivery.
"""

import asyncio
import json
import time
from datetime import datetime
from typing import AsyncIterator, Dict, Any, List, Optional, Set
from fastapi import WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse
import logging

from ..core.models import ExtractionResult, SynthesisResult, FieldResult
from .models import StreamingEventAPI, WebSocketMessage


logger = logging.getLogger(__name__)


class SSEStreamHandler:
    """
    Server-Sent Events (SSE) stream handler for real-time updates.
    
    Manages SSE connections and formats extraction results for streaming.
    """
    
    def __init__(self):
        """Initialize SSE stream handler."""
        self.active_streams: Dict[str, Set[str]] = {}  # request_id -> set of stream_ids
        self._stream_counter = 0
    
    def create_stream_id(self) -> str:
        """Generate unique stream ID."""
        self._stream_counter += 1
        return f"stream_{int(time.time())}_{self._stream_counter}"
    
    async def stream_extraction_results(
        self,
        request_id: str,
        results_iterator: AsyncIterator[ExtractionResult]
    ) -> AsyncIterator[str]:
        """
        Stream extraction results as Server-Sent Events.
        
        Args:
            request_id: Extraction request ID
            results_iterator: Async iterator of extraction results
            
        Yields:
            SSE-formatted strings for streaming
        """
        stream_id = self.create_stream_id()
        
        # Track active stream
        if request_id not in self.active_streams:
            self.active_streams[request_id] = set()
        self.active_streams[request_id].add(stream_id)
        
        try:
            # Send initial connection event
            yield self._create_sse_event(
                event_type="connected",
                data={
                    "request_id": request_id,
                    "stream_id": stream_id,
                    "message": "Stream connected successfully",
                    "timestamp": datetime.utcnow().isoformat()
                },
                event_id=f"{request_id}_{int(time.time())}"
            )
            
            # Stream extraction results
            async for result in results_iterator:
                try:
                    # Format result for streaming
                    event_data = {
                        "request_id": result.request_id,
                        "status": result.status,
                        "data": result.data,
                        "confidence": result.confidence,
                        "validation": result.validation.model_dump(),
                        "execution_time": result.execution_time,
                        "sources_used": result.sources_used,
                        "errors": result.errors,
                        "metadata": result.metadata,
                        "timestamp": datetime.utcnow().isoformat()
                    }
                    
                    # Determine event type based on status
                    event_type = "progress" if result.status == "streaming" else "complete"
                    
                    yield self._create_sse_event(
                        event_type=event_type,
                        data=event_data,
                        event_id=f"{request_id}_{int(time.time())}"
                    )
                    
                    # Add small delay to prevent overwhelming clients
                    await asyncio.sleep(0.1)
                    
                    # Break if complete
                    if result.status == "complete":
                        break
                        
                except Exception as e:
                    logger.error(f"Error streaming result for {request_id}: {e}")
                    yield self._create_sse_event(
                        event_type="error",
                        data={
                            "request_id": request_id,
                            "message": f"Streaming error: {str(e)}",
                            "timestamp": datetime.utcnow().isoformat()
                        }
                    )
            
            # Send completion event
            yield self._create_sse_event(
                event_type="stream_complete",
                data={
                    "request_id": request_id,
                    "stream_id": stream_id,
                    "message": "Stream completed successfully",
                    "timestamp": datetime.utcnow().isoformat()
                }
            )
            
        except asyncio.CancelledError:
            logger.info(f"SSE stream cancelled for request {request_id}")
            yield self._create_sse_event(
                event_type="cancelled",
                data={
                    "request_id": request_id,
                    "message": "Stream cancelled by client",
                    "timestamp": datetime.utcnow().isoformat()
                }
            )
        except Exception as e:
            logger.error(f"SSE stream error for request {request_id}: {e}")
            yield self._create_sse_event(
                event_type="error",
                data={
                    "request_id": request_id,
                    "message": f"Stream error: {str(e)}",
                    "timestamp": datetime.utcnow().isoformat()
                }
            )
        finally:
            # Clean up stream tracking
            if request_id in self.active_streams:
                self.active_streams[request_id].discard(stream_id)
                if not self.active_streams[request_id]:
                    del self.active_streams[request_id]
    
    def _create_sse_event(
        self,
        event_type: str,
        data: Dict[str, Any],
        event_id: Optional[str] = None,
        retry: Optional[int] = None
    ) -> str:
        """
        Create Server-Sent Event formatted string.
        
        Args:
            event_type: Type of event
            data: Event data
            event_id: Optional event ID
            retry: Optional retry interval in milliseconds
            
        Returns:
            SSE-formatted string
        """
        event = StreamingEventAPI(
            event=event_type,
            data=data,
            id=event_id,
            retry=retry
        )
        return event.to_sse_format()
    
    def get_active_streams(self) -> Dict[str, int]:
        """Get count of active streams per request."""
        return {req_id: len(streams) for req_id, streams in self.active_streams.items()}


class WebSocketManager:
    """
    WebSocket connection manager for real-time bidirectional communication.
    
    Manages WebSocket connections, message routing, and connection lifecycle.
    """
    
    def __init__(self):
        """Initialize WebSocket manager."""
        self.active_connections: Dict[str, WebSocket] = {}
        self.connection_metadata: Dict[str, Dict[str, Any]] = {}
    
    async def connect(self, websocket: WebSocket, request_id: str) -> bool:
        """
        Accept WebSocket connection and register it.
        
        Args:
            websocket: WebSocket connection
            request_id: Associated extraction request ID
            
        Returns:
            True if connection successful
        """
        try:
            await websocket.accept()
            
            # Store connection
            self.active_connections[request_id] = websocket
            self.connection_metadata[request_id] = {
                "connected_at": datetime.utcnow(),
                "last_activity": datetime.utcnow(),
                "messages_sent": 0,
                "messages_received": 0
            }
            
            logger.info(f"WebSocket connected for request {request_id}")
            
            # Send connection confirmation
            await self.send_message(request_id, WebSocketMessage(
                type="connection",
                request_id=request_id,
                data={
                    "status": "connected",
                    "message": "WebSocket connection established",
                    "server_time": datetime.utcnow().isoformat()
                }
            ))
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to connect WebSocket for request {request_id}: {e}")
            return False
    
    async def disconnect(self, request_id: str):
        """
        Disconnect and clean up WebSocket connection.
        
        Args:
            request_id: Request ID to disconnect
        """
        if request_id in self.active_connections:
            try:
                websocket = self.active_connections[request_id]
                await websocket.close()
            except Exception as e:
                logger.warning(f"Error closing WebSocket for {request_id}: {e}")
            
            # Clean up
            del self.active_connections[request_id]
            if request_id in self.connection_metadata:
                del self.connection_metadata[request_id]
            
            logger.info(f"WebSocket disconnected for request {request_id}")
    
    async def send_message(self, request_id: str, message: WebSocketMessage) -> bool:
        """
        Send message to WebSocket connection.
        
        Args:
            request_id: Target request ID
            message: Message to send
            
        Returns:
            True if message sent successfully
        """
        if request_id not in self.active_connections:
            logger.warning(f"No WebSocket connection for request {request_id}")
            return False
        
        try:
            websocket = self.active_connections[request_id]
            await websocket.send_json(message.model_dump())
            
            # Update metadata
            if request_id in self.connection_metadata:
                self.connection_metadata[request_id]["last_activity"] = datetime.utcnow()
                self.connection_metadata[request_id]["messages_sent"] += 1
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to send WebSocket message to {request_id}: {e}")
            # Clean up broken connection
            await self.disconnect(request_id)
            return False
    
    async def broadcast_to_request(self, request_id: str, message_data: Dict[str, Any]):
        """
        Broadcast message to all connections for a request.
        
        Args:
            request_id: Target request ID
            message_data: Message data to broadcast
        """
        message = WebSocketMessage(
            type="broadcast",
            request_id=request_id,
            data=message_data
        )
        
        await self.send_message(request_id, message)
    
    async def handle_extraction_stream(
        self,
        request_id: str,
        results_iterator: AsyncIterator[ExtractionResult]
    ):
        """
        Handle streaming extraction results over WebSocket.
        
        Args:
            request_id: Extraction request ID
            results_iterator: Async iterator of extraction results
        """
        if request_id not in self.active_connections:
            logger.warning(f"No WebSocket connection for streaming request {request_id}")
            return
        
        try:
            async for result in results_iterator:
                # Format result for WebSocket
                message_data = {
                    "status": result.status,
                    "data": result.data,
                    "confidence": result.confidence,
                    "validation": result.validation.model_dump(),
                    "execution_time": result.execution_time,
                    "progress": self._calculate_progress(result),
                    "timestamp": datetime.utcnow().isoformat()
                }
                
                # Determine message type
                message_type = "progress" if result.status == "streaming" else "complete"
                
                message = WebSocketMessage(
                    type=message_type,
                    request_id=request_id,
                    data=message_data
                )
                
                success = await self.send_message(request_id, message)
                if not success:
                    logger.warning(f"Failed to send progress update for {request_id}")
                    break
                
                # Small delay to prevent overwhelming
                await asyncio.sleep(0.1)
                
                # Break if complete
                if result.status == "complete":
                    break
                    
        except Exception as e:
            logger.error(f"Error handling WebSocket stream for {request_id}: {e}")
            
            # Send error message
            error_message = WebSocketMessage(
                type="error",
                request_id=request_id,
                data={
                    "message": f"Streaming error: {str(e)}",
                    "error_code": "STREAM_ERROR",
                    "timestamp": datetime.utcnow().isoformat()
                }
            )
            
            await self.send_message(request_id, error_message)
    
    def _calculate_progress(self, result: ExtractionResult) -> float:
        """
        Calculate progress percentage from extraction result.
        
        Args:
            result: Extraction result
            
        Returns:
            Progress as float between 0.0 and 1.0
        """
        if result.status == "complete":
            return 1.0
        
        # Simple progress calculation based on validation completeness
        if result.validation.is_complete:
            return 1.0
        
        # Estimate based on populated fields vs total expected
        total_fields = len(result.data) + len(result.validation.missing_required_fields)
        if total_fields == 0:
            return 0.0
        
        return len(result.data) / total_fields
    
    async def receive_message(self, request_id: str) -> Optional[Dict[str, Any]]:
        """
        Receive message from WebSocket connection.
        
        Args:
            request_id: Request ID to receive from
            
        Returns:
            Received message data or None
        """
        if request_id not in self.active_connections:
            return None
        
        try:
            websocket = self.active_connections[request_id]
            data = await websocket.receive_json()
            
            # Update metadata
            if request_id in self.connection_metadata:
                self.connection_metadata[request_id]["last_activity"] = datetime.utcnow()
                self.connection_metadata[request_id]["messages_received"] += 1
            
            return data
            
        except WebSocketDisconnect:
            logger.info(f"WebSocket disconnected for request {request_id}")
            await self.disconnect(request_id)
            return None
        except Exception as e:
            logger.error(f"Error receiving WebSocket message from {request_id}: {e}")
            await self.disconnect(request_id)
            return None
    
    def get_connection_info(self) -> Dict[str, Dict[str, Any]]:
        """Get information about all active connections."""
        return {
            request_id: {
                "connected": request_id in self.active_connections,
                **metadata
            }
            for request_id, metadata in self.connection_metadata.items()
        }


class StreamingCoordinator:
    """
    Coordinates streaming across multiple channels (SSE, WebSocket, etc.).
    
    Manages multiple streaming connections and ensures consistent delivery.
    """
    
    def __init__(self):
        """Initialize streaming coordinator."""
        self.sse_handler = SSEStreamHandler()
        self.websocket_manager = WebSocketManager()
        self.active_extractions: Dict[str, Dict[str, Any]] = {}
    
    async def start_extraction_streaming(
        self,
        request_id: str,
        results_iterator: AsyncIterator[ExtractionResult]
    ):
        """
        Start streaming extraction results across all active channels.
        
        Args:
            request_id: Extraction request ID
            results_iterator: Async iterator of extraction results
        """
        self.active_extractions[request_id] = {
            "started_at": datetime.utcnow(),
            "status": "streaming"
        }
        
        try:
            # Create tasks for different streaming channels
            tasks = []
            
            # WebSocket streaming if connection exists
            if request_id in self.websocket_manager.active_connections:
                tasks.append(
                    asyncio.create_task(
                        self.websocket_manager.handle_extraction_stream(
                            request_id, results_iterator
                        )
                    )
                )
            
            # Wait for all streaming tasks to complete
            if tasks:
                await asyncio.gather(*tasks, return_exceptions=True)
            
            # Update status
            self.active_extractions[request_id]["status"] = "complete"
            self.active_extractions[request_id]["completed_at"] = datetime.utcnow()
            
        except Exception as e:
            logger.error(f"Error in streaming coordination for {request_id}: {e}")
            self.active_extractions[request_id]["status"] = "error"
            self.active_extractions[request_id]["error"] = str(e)
    
    def get_streaming_status(self) -> Dict[str, Any]:
        """Get status of all streaming operations."""
        return {
            "active_extractions": self.active_extractions,
            "sse_streams": self.sse_handler.get_active_streams(),
            "websocket_connections": self.websocket_manager.get_connection_info()
        }


# Global instances
streaming_coordinator = StreamingCoordinator()


def get_streaming_coordinator() -> StreamingCoordinator:
    """Get global streaming coordinator instance."""
    return streaming_coordinator