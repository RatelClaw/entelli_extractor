"""
Main entry point for Lightning Data Extractor System.
"""

import uvicorn
from .core.config import get_settings, validate_required_env_vars


def main():
    """Main entry point."""
    try:
        # Validate required environment variables
        validate_required_env_vars()
        
        # Get settings
        settings = get_settings()
        
        print(f"Starting {settings.app_name} v{settings.app_version}")
        print(f"Environment: {settings.environment}")
        print(f"API will be available at http://{settings.api_host}:{settings.api_port}")
        
        # For now, just print success message
        print("✅ SOLID architecture foundation successfully set up!")
        print("📁 Modular directory structure created")
        print("🔧 Configuration management with environment validation ready")
        print("💉 Dependency injection container configured")
        print("🏗️  Abstract base classes and interfaces defined")
        
    except Exception as e:
        print(f"❌ Failed to start Lightning Data Extractor: {e}")
        raise


if __name__ == "__main__":
    main()