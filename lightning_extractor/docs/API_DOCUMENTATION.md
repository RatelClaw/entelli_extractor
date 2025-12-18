# Lightning Data Extractor API Documentation

## Overview

The Lightning Data Extractor provides a RESTful API for high-performance data extraction from multiple sources. The API supports streaming responses, real-time processing, and intelligent extraction strategies based on user intent and sector context.

**Base URL**: `http://localhost:8000` (development)  
**API Version**: v1  
**Content-Type**: `application/json`

## Authentication

Currently, the API supports API key authentication (configurable):

```http
Authorization: Bearer your-api-key-here
```

## Core Endpoints

### 1. Extract Data

Submit an extraction request with streaming response support.

**Endpoint**: `POST /api/v1/extract`

**Request Headers**:
```http
Content-Type: application/json
Accept: text/event-stream
```

**Request Body**:
```json
{
  "request_id": "optional-custom-id",
  "extraction_intent": "persona|knowledge_graph|financial_analysis|document_rag|custom",
  "target_sector": "finance|healthcare|education|retail|general",
  "extraction_instructions": "Detailed natural language instructions for extraction",
  "desired_output_schema": {
    "field_name": "data_type",
    "nested_object": {
      "sub_field": "data_type"
    },
    "array_field": "array"
  },
  "optional_output_schema": {
    "optional_field": "data_type"
  },
  "data_sources": {
    "structured_sources": [...],
    "unstructured_sources": [...],
    "chat_sources": [...]
  },
  "streaming_enabled": true,
  "performance_requirements": {
    "max_processing_time": 30,
    "cache_enabled": true,
    "parallel_processing": true
  }
}
```

**Response**: Server-Sent Events (SSE) stream

Each event contains a JSON object:
```json
{
  "request_id": "req_1234567890abcdef",
  "data": {
    "extracted_entity_id": {
      "field_name": "extracted_value",
      "nested_object": {
        "sub_field": "extracted_sub_value"
      },
      "confidence_score": 0.85
    }
  },
  "confidence": {
    "extracted_entity_id": 0.85,
    "overall": 0.82
  },
  "validation": {
    "is_complete": false,
    "quality_score": 0.78,
    "missing_required_fields": ["field_x"],
    "populated_optional_fields": ["optional_field_y"],
    "quality_issues": []
  },
  "is_complete": false,
  "timestamp": "2024-01-15T10:30:00.123Z",
  "sources": {
    "field_name": ["source_1", "source_2"]
  },
  "execution_metrics": {
    "processing_time_ms": 1500,
    "sources_processed": 2,
    "total_sources": 3
  }
}
```

**Final Response** (when `is_complete: true`):
```json
{
  "request_id": "req_1234567890abcdef",
  "data": { /* Complete extracted data */ },
  "confidence": { /* Final confidence scores */ },
  "validation": {
    "is_complete": true,
    "quality_score": 0.92,
    "missing_required_fields": [],
    "populated_optional_fields": ["optional_field"],
    "quality_issues": []
  },
  "is_complete": true,
  "timestamp": "2024-01-15T10:30:05.789Z",
  "sources": { /* Data lineage information */ },
  "execution_metrics": {
    "total_processing_time_ms": 5666,
    "sources_processed": 3,
    "total_sources": 3,
    "cache_hits": 1,
    "llm_api_calls": 15
  }
}
```

### 2. Get Extraction Status

Retrieve the current status of an extraction request.

**Endpoint**: `GET /api/v1/extract/{request_id}/status`

**Response**:
```json
{
  "request_id": "req_1234567890abcdef",
  "status": "processing|completed|failed|not_found",
  "progress": {
    "sources_processed": 2,
    "total_sources": 3,
    "percentage": 66.7
  },
  "started_at": "2024-01-15T10:30:00.123Z",
  "completed_at": null,
  "estimated_completion": "2024-01-15T10:30:08.000Z",
  "current_stage": "unstructured_processing",
  "error": null
}
```

### 3. Health Check

Check the health status of the API and its dependencies.

**Endpoint**: `GET /health`

**Response**:
```json
{
  "status": "healthy|degraded|unhealthy",
  "timestamp": "2024-01-15T10:30:00.123Z",
  "version": "1.0.0",
  "dependencies": {
    "openrouter": {
      "status": "healthy",
      "response_time_ms": 150
    },
    "redis": {
      "status": "healthy",
      "response_time_ms": 5
    },
    "chromadb": {
      "status": "healthy",
      "response_time_ms": 25
    }
  },
  "system_info": {
    "cpu_usage": 45.2,
    "memory_usage": 68.5,
    "active_requests": 3
  }
}
```

### 4. List Supported Intents

Get available extraction intents and their configurations.

**Endpoint**: `GET /api/v1/intents`

**Response**:
```json
{
  "intents": [
    {
      "name": "persona",
      "description": "Extract comprehensive customer or user personas",
      "supported_sectors": ["finance", "healthcare", "retail", "general"],
      "typical_output_fields": [
        "demographic_profile",
        "behavioral_patterns",
        "preferences",
        "segment_classification"
      ]
    },
    {
      "name": "knowledge_graph",
      "description": "Extract entities and relationships for graph construction",
      "supported_sectors": ["academic", "corporate", "general"],
      "typical_output_fields": [
        "nodes",
        "edges", 
        "metadata"
      ]
    },
    {
      "name": "financial_analysis",
      "description": "Extract financial metrics and risk indicators",
      "supported_sectors": ["finance", "banking"],
      "typical_output_fields": [
        "financial_metrics",
        "risk_indicators",
        "transaction_patterns"
      ]
    }
  ]
}
```

## Data Source Specifications

### Structured Sources

#### CSV Files
```json
{
  "source_id": "unique_identifier",
  "source_type": "csv",
  "file_path": "path/to/file.csv",
  "schema_hint": {
    "primary_key": "column_name",
    "description": "Brief description of data content"
  },
  "encoding": "utf-8",
  "delimiter": ",",
  "has_header": true
}
```

#### JSON Files
```json
{
  "source_id": "unique_identifier", 
  "source_type": "json",
  "file_path": "path/to/file.json",
  "schema_hint": {
    "structure": "flat|nested|array",
    "description": "Brief description of data content"
  }
}
```

#### Database Tables
```json
{
  "source_id": "unique_identifier",
  "source_type": "database_table",
  "connection_string": "postgresql://user:pass@host:port/db",
  "table_name": "table_name",
  "schema_hint": {
    "primary_key": "column_name",
    "relevant_columns": ["col1", "col2"],
    "description": "Brief description of table content"
  },
  "query_filter": "WHERE condition = 'value'"
}
```

### Unstructured Sources

#### PDF Documents
```json
{
  "source_id": "unique_identifier",
  "source_type": "pdf",
  "file_path": "path/to/document.pdf",
  "processing_hint": "Extract customer preferences and behavioral patterns",
  "page_range": {
    "start": 1,
    "end": 10
  }
}
```

#### Text Files
```json
{
  "source_id": "unique_identifier",
  "source_type": "txt",
  "file_path": "path/to/document.txt",
  "processing_hint": "Survey responses and feedback",
  "encoding": "utf-8"
}
```

#### Word Documents
```json
{
  "source_id": "unique_identifier",
  "source_type": "docx", 
  "file_path": "path/to/document.docx",
  "processing_hint": "Policy documents and procedures"
}
```

### Chat Sources

#### JSON Chat Data
```json
{
  "source_id": "unique_identifier",
  "source_type": "json_chat",
  "data": {
    "conversations": [...],
    "metadata": {...}
  },
  "format_hint": "Customer service chat logs with sentiment"
}
```

#### Conversation Logs
```json
{
  "source_id": "unique_identifier",
  "source_type": "conversation_log",
  "data": [
    {
      "timestamp": "2024-01-15T10:30:00Z",
      "speaker": "customer",
      "message": "I'm interested in investment options",
      "metadata": {...}
    }
  ],
  "format_hint": "Sales conversation transcripts"
}
```

## Output Schema Specifications

### Data Types

- `"string"`: Text values
- `"integer"`: Whole numbers
- `"float"`: Decimal numbers
- `"boolean"`: True/false values
- `"array"`: List of values
- `"object"`: Nested structure
- `"date"`: ISO 8601 date strings
- `"datetime"`: ISO 8601 datetime strings

### Example Schemas

#### Persona Extraction Schema
```json
{
  "desired_output_schema": {
    "customer_id": "string",
    "demographic_profile": {
      "age_group": "string",
      "income_bracket": "string", 
      "occupation_category": "string",
      "education_level": "string",
      "geographic_region": "string"
    },
    "behavioral_patterns": {
      "spending_personality": "string",
      "digital_adoption_level": "string",
      "communication_preferences": "array",
      "product_interests": "array"
    },
    "risk_profile": {
      "investment_risk_tolerance": "string",
      "financial_stability": "string"
    },
    "persona_segment": "string",
    "confidence_score": "float",
    "data_sources": "array"
  }
}
```

#### Knowledge Graph Schema
```json
{
  "desired_output_schema": {
    "nodes": [
      {
        "id": "string",
        "type": "string",
        "label": "string",
        "properties": "object"
      }
    ],
    "edges": [
      {
        "id": "string",
        "source": "string",
        "target": "string", 
        "relationship": "string",
        "properties": "object"
      }
    ],
    "metadata": {
      "total_nodes": "integer",
      "total_edges": "integer",
      "extraction_confidence": "float"
    }
  }
}
```

## Error Handling

### Error Response Format

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable error message",
    "details": {
      "field": "Additional error context",
      "suggestion": "Recommended action"
    },
    "request_id": "req_1234567890abcdef",
    "timestamp": "2024-01-15T10:30:00.123Z"
  }
}
```

### Common Error Codes

| Code | HTTP Status | Description |
|------|-------------|-------------|
| `INVALID_REQUEST` | 400 | Malformed request body or missing required fields |
| `INVALID_SCHEMA` | 400 | Invalid output schema specification |
| `UNSUPPORTED_INTENT` | 400 | Extraction intent not supported for target sector |
| `FILE_NOT_FOUND` | 404 | Specified data source file does not exist |
| `PROCESSING_TIMEOUT` | 408 | Extraction exceeded maximum processing time |
| `LLM_API_ERROR` | 502 | Error communicating with LLM provider |
| `INTERNAL_ERROR` | 500 | Unexpected server error |

### Error Examples

#### Invalid Request
```json
{
  "error": {
    "code": "INVALID_REQUEST",
    "message": "Missing required field: extraction_intent",
    "details": {
      "field": "extraction_intent",
      "suggestion": "Specify one of: persona, knowledge_graph, financial_analysis"
    },
    "request_id": null,
    "timestamp": "2024-01-15T10:30:00.123Z"
  }
}
```

#### File Not Found
```json
{
  "error": {
    "code": "FILE_NOT_FOUND", 
    "message": "Data source file not accessible",
    "details": {
      "file_path": "/path/to/missing/file.csv",
      "source_id": "customer_data",
      "suggestion": "Verify file path and permissions"
    },
    "request_id": "req_1234567890abcdef",
    "timestamp": "2024-01-15T10:30:00.123Z"
  }
}
```

## Rate Limiting

The API implements rate limiting to ensure fair usage:

- **Default Limit**: 100 requests per minute per API key
- **Burst Limit**: 10 requests per second
- **Headers**: Rate limit information in response headers

```http
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1642248600
```

## WebSocket Support (Future)

Real-time extraction updates via WebSocket:

**Endpoint**: `ws://localhost:8000/ws/extract/{request_id}`

**Message Format**:
```json
{
  "type": "progress|result|error|complete",
  "data": { /* Event-specific data */ },
  "timestamp": "2024-01-15T10:30:00.123Z"
}
```

## SDK Examples

### Python SDK

```python
import requests
import json

class LightningExtractorClient:
    def __init__(self, base_url="http://localhost:8000", api_key=None):
        self.base_url = base_url
        self.headers = {"Content-Type": "application/json"}
        if api_key:
            self.headers["Authorization"] = f"Bearer {api_key}"
    
    def extract(self, request_data, stream=True):
        response = requests.post(
            f"{self.base_url}/api/v1/extract",
            json=request_data,
            headers=self.headers,
            stream=stream
        )
        
        if stream:
            for line in response.iter_lines():
                if line:
                    yield json.loads(line.decode('utf-8'))
        else:
            return response.json()
    
    def get_status(self, request_id):
        response = requests.get(
            f"{self.base_url}/api/v1/extract/{request_id}/status",
            headers=self.headers
        )
        return response.json()

# Usage
client = LightningExtractorClient()
request_data = {
    "extraction_intent": "persona",
    "target_sector": "finance",
    # ... rest of request
}

for result in client.extract(request_data):
    print(f"Received: {result}")
```

### JavaScript SDK

```javascript
class LightningExtractorClient {
    constructor(baseUrl = 'http://localhost:8000', apiKey = null) {
        this.baseUrl = baseUrl;
        this.headers = {
            'Content-Type': 'application/json'
        };
        if (apiKey) {
            this.headers['Authorization'] = `Bearer ${apiKey}`;
        }
    }
    
    async extract(requestData) {
        const response = await fetch(`${this.baseUrl}/api/v1/extract`, {
            method: 'POST',
            headers: this.headers,
            body: JSON.stringify(requestData)
        });
        
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        
        while (true) {
            const { done, value } = await reader.read();
            if (done) break;
            
            const chunk = decoder.decode(value);
            const lines = chunk.split('\n');
            
            for (const line of lines) {
                if (line.trim()) {
                    const result = JSON.parse(line);
                    console.log('Received:', result);
                }
            }
        }
    }
    
    async getStatus(requestId) {
        const response = await fetch(
            `${this.baseUrl}/api/v1/extract/${requestId}/status`,
            { headers: this.headers }
        );
        return response.json();
    }
}

// Usage
const client = new LightningExtractorClient();
const requestData = {
    extraction_intent: 'persona',
    target_sector: 'finance',
    // ... rest of request
};

client.extract(requestData);
```

## Performance Considerations

### Optimization Tips

1. **Use Streaming**: Enable streaming for real-time results
2. **Cache Results**: Enable caching for repeated extractions
3. **Parallel Processing**: Use multiple data sources for concurrent processing
4. **File Size**: Large files (>10MB) automatically use RAG processing
5. **Schema Design**: Design focused output schemas for better performance

### Performance Metrics

The API provides performance metrics in responses:

```json
{
  "execution_metrics": {
    "total_processing_time_ms": 5666,
    "schema_analysis_time_ms": 450,
    "query_generation_time_ms": 200,
    "data_extraction_time_ms": 3200,
    "synthesis_time_ms": 1816,
    "sources_processed": 3,
    "cache_hits": 1,
    "llm_api_calls": 15,
    "tokens_used": 12450
  }
}
```

## OpenAPI Specification

The complete OpenAPI 3.0 specification is available at:
- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`
- **JSON**: `http://localhost:8000/openapi.json`

This provides interactive documentation and the ability to test API endpoints directly from the browser.