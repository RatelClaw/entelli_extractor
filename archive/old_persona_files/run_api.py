#!/usr/bin/env python3
"""
Script to run the Multi-Agent Data Extractor API server.

Usage:
    python run_api.py
"""

import uvicorn
from src.multi_agent_extractor.config.settings import get_config


def main():
    """Run the API server."""
    config = get_config()
    
    print(f"Starting Multi-Agent Data Extractor API")
    print(f"LLM Provider: {config.llm_provider}")
    print(f"Host: {config.api_host}")
    print(f"Port: {config.api_port}")
    print(f"Workers: {config.api_workers}")
    print(f"Rate Limit: {config.rate_limit_per_minute} requests/minute")
    print()
    
    uvicorn.run(
        "src.multi_agent_extractor.api:app",
        host=config.api_host,
        port=config.api_port,
        reload=True,  # Enable auto-reload for development
        log_level=config.log_level.lower(),
    )


if __name__ == "__main__":
    main()
