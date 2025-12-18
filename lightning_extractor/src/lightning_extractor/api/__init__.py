"""
FastAPI gateway module for Lightning Data Extractor System.

Provides REST API endpoints with streaming support, authentication,
and real-time progress tracking.
"""

# Lazy imports to avoid dependency issues during testing
def create_app():
    """Create FastAPI application."""
    from .app import create_app as _create_app
    return _create_app()

__all__ = [
    "create_app",
]