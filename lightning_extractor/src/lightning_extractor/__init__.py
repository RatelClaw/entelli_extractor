"""
Lightning Data Extractor System

A lightning-fast, production-grade generic data extraction system built with SOLID principles.
Processes structured and unstructured data sources to generate outputs conforming to user-defined schemas.
"""

__version__ = "0.1.0"
__author__ = "Lightning Data Extractor Team"


def main():
    """Main entry point for the application."""
    from .main import main as app_main
    app_main()


__all__ = [
    "__version__",
    "__author__",
    "main",
]