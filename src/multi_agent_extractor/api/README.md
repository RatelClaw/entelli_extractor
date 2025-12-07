# Multi-Agent Data Extractor API Gateway

## Overview

The API Gateway provides a production-ready FastAPI application for the Multi-Agent Data Extractor system. It handles request validation, authentication, rate limiting, and routing to the orchestrator.

## Features Implemented

### Task 6.1: FastAPI Application and Request Validation ✅

- **FastAPI Application**: Fully configured with lifecycle management
- **CORS Support**: Configurable CORS middleware for cross-origin requests
- **Request Validation**: Pydantic-based schema validation for all endpoints
- **Error Handling**: Comprehensive exception handlers with structured responses

#### Endpoints

1. **POST /api/v1/extract**
   - Submit data extraction requests
   - Validates RequestSchema with all required fields
   - Returns 202 Accepted with request tracking information
   - Requirements: 1.1, 1.2, 1.3, 1.4, 1.5

2. **GET /api/v1/extract/{request_id}**
   - Check status of extraction requests
   - Returns current state and results
   - Requirements: 1.1, 11.1

3. **GET /api/v1/health**
   - Health check endpoint
   - Returns service status and configuration
   - Requirements: 1.1

### Task 6.2: Authentication and Security Middleware ✅

- **API Key Authentication**: Header-based authentication with configurable keys
- **Input Sanitization**: Prevents directory traversal and injection attacks
- **Rate Limiting**: Per-API-key rate limiting (60 requests/minute default)
- **Security Validation**: Request ID and file path validation
- Requirements: 10.5

## Architecture

```
┌─────────────────────────────────────────┐
│         FastAPI Application             │
│  ┌───────────────────────────────────┐  │
│  │   CORS Middleware                 │  │
│  └───────────────────────────────────┘  │
│  ┌───────────────────────────────────┐  │
│  │   Rate Limiting Middleware        │  │
│  │   - Per API key tracking          │  │
│  │   - 60 req/min default            │  │
│  └───────────────────────────────────┘  │
│  ┌───────────────────────────────────┐  │
│  │   Authentication Dependency       │  │
│  │   - API key validation            │  │
│  │   - Security checks               │  │
│  └───────────────────────────────────┘  │
│  ┌───────────────────────────────────┐  │
│  │   Request Handlers                │  │
│  │   - /api/v1/extract (POST)        │  │
│  │   - /api/v1/extract/{id} (GET)    │  │
│  │   - /api/v1/health (GET)          │  │
│  └───────────────────────────────────┘  │
└─────────────────────────────────────────┘
```

## Components

### app.py
Main FastAPI application with:
- Application factory pattern
- Lifecycle management
- Exception handlers
- Endpoint implementations

### auth.py
Authentication and security:
- `APIKeyValidator`: Validates API keys from environment
- `SecurityValidator`: Sanitizes file paths and request IDs
- `verify_api_key`: FastAPI dependency for authentication
- `validate_request_security`: Request data sanitization

### middleware.py
Middleware components:
- `RateLimitMiddleware`: In-memory rate limiting
  - Per-API-key tracking
  - Configurable limits
  - Rate limit headers in responses

### state_manager.py
Request state management:
- `RequestStateManager`: In-memory state storage
- Request lifecycle tracking
- State transitions (pending → processing → completed/failed)

## Configuration

Set these environment variables:

```bash
# API Configuration
API_HOST=0.0.0.0
API_PORT=8000
ENABLE_CORS=true

# Security
API_KEYS=key1,key2,key3  # Comma-separated API keys
RATE_LIMIT_PER_MINUTE=60

# LLM Provider
LLM_PROVIDER=gemini
GEMINI_API_KEY=your-api-key
```

## Usage

### Starting the Server

```bash
# Development
uvicorn src.multi_agent_extractor.api.app:app --reload

# Production
uvicorn src.multi_agent_extractor.api.app:app --host 0.0.0.0 --port 8000 --workers 4
```

### Making Requests

```python
import requests

# Submit extraction request
response = requests.post(
    "http://localhost:8000/api/v1/extract",
    headers={"X-API-Key": "your-api-key"},
    json={
        "request_id": "req-001",
        "user_intent": "Extract customer information",
        "structured_input_file_paths_csv": ["./data/customers.csv"],
        "desired_output_schema": {
            "customer_name": "string",
            "email": "string"
        }
    }
)

# Check status
status = requests.get(
    "http://localhost:8000/api/v1/extract/req-001",
    headers={"X-API-Key": "your-api-key"}
)
```

## Security Features

### Directory Traversal Prevention
```python
# These will be blocked:
"../../../etc/passwd"
"..\\windows\\system32"
"/etc/passwd"  # If outside allowed paths
```

### Request ID Validation
```python
# Valid:
"request-123"
"req_abc_456"

# Invalid (blocked):
"../request"
"request/with/slashes"
"request\x00null"
```

### Rate Limiting
- 60 requests per minute per API key (configurable)
- Returns 429 Too Many Requests when exceeded
- Includes retry-after header

## Testing

Run the manual test suite:

```bash
python test_api_manual.py
```

Tests cover:
- ✅ Health endpoint
- ✅ Extraction request submission
- ✅ Status checking
- ✅ Rate limiting
- ✅ Security validation
- ✅ Invalid request handling

## Production Considerations

### Current Implementation (Development)
- In-memory rate limiting
- In-memory state management
- Environment-based API keys

### Production Recommendations
1. **Redis Integration**: Replace in-memory storage with Redis
2. **Database**: Store API keys in a database with hashing
3. **Distributed Rate Limiting**: Use Redis for rate limiting across instances
4. **Monitoring**: Add Prometheus metrics and OpenTelemetry tracing
5. **Load Balancing**: Deploy behind a load balancer
6. **HTTPS**: Use TLS/SSL certificates
7. **API Gateway**: Consider using Kong, Traefik, or AWS API Gateway

## Next Steps

The API Gateway is complete and ready for integration with:
- Task 7: Intent Analysis Agent (Orchestrator)
- Task 11: Redis-based agent communication
- Task 14: Request lifecycle management

Once the orchestrator is implemented, the `/api/v1/extract` endpoint will trigger the full multi-agent workflow.
