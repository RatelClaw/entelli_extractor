# ⚡ Lightning Data Extractor

A production-grade, lightning-fast generic data extraction system that processes structured and unstructured data sources to generate outputs conforming to user-defined schemas. Built with SOLID principles, intelligent parallel processing, and streaming outputs for maximum performance.

## 🚀 Key Features

### ⚡ Lightning Speed
- **Sub-10-second processing** for most datasets through parallel pipelines
- **Real-time streaming** of intermediate results as they become available
- **Intelligent caching** with Redis to avoid redundant processing
- **Connection pooling** for optimal database and API performance

### 🧠 Intelligent Processing
- **Dynamic schema analysis** with automatic column relevance scoring
- **Adaptive extraction strategies** based on intent and sector context
- **RAG (Retrieval-Augmented Generation)** for large document processing
- **Multi-scenario extraction** (persona, knowledge graph, financial analysis)

### 🏗️ SOLID Architecture
- **Dependency injection** with modular, testable components
- **Interface segregation** with focused, minimal interfaces
- **Open/closed principle** allowing extension without modification
- **Single responsibility** with clear component boundaries

### 🔌 Extensible & Scalable
- **Plugin architecture** for custom extraction scenarios
- **Horizontal scaling** with stateless components
- **Multiple LLM providers** with intelligent model selection
- **Open-source vector store** integration (ChromaDB)

## 📋 Table of Contents

- [Quick Start](#-quick-start)
- [Installation](#-installation)
- [Configuration](#-configuration)
- [Usage Examples](#-usage-examples)
- [API Documentation](#-api-documentation)
- [Architecture](#-architecture)
- [Deployment](#-deployment)
- [Contributing](#-contributing)
- [License](#-license)

## 🚀 Quick Start

### Prerequisites

- Python 3.8+
- OpenRouter API key ([Get one here](https://openrouter.ai/))
- Redis (optional, for caching)
- ChromaDB (included as dependency)

### 1. Installation

```bash
# Clone the repository
git clone <repository-url>
cd lightning_extractor

# Install dependencies
pip install -e .

# Or using poetry
poetry install
```

### 2. Configuration

Create a `.env` file:

```env
# Required: OpenRouter API Configuration
OPENROUTER_API_KEY=your_openrouter_api_key_here

# Optional: Performance Settings
MAX_PROCESSING_TIME=30
ENABLE_CACHING=true
PARALLEL_PROCESSING=true

# Optional: Vector Store
CHROMA_PERSIST_DIRECTORY=./chroma_db

# Optional: Redis Cache
REDIS_URL=redis://localhost:6379
```

### 3. Start the API Server

```bash
python -m uvicorn src.lightning_extractor.api.app:app --reload --host 0.0.0.0 --port 8000
```

### 4. Run Your First Extraction

```bash
# Navigate to examples
cd examples/persona_extraction

# Run the banking persona demo
python persona_extraction_demo.py banking
```

Visit `http://localhost:8000/docs` for interactive API documentation.

## 📦 Installation

### Using pip

```bash
pip install lightning-extractor
```

### From Source

```bash
git clone <repository-url>
cd lightning_extractor
pip install -e .
```

### Using Docker

```bash
# Build the image
docker build -t lightning-extractor .

# Run with environment variables
docker run -p 8000:8000 \
  -e OPENROUTER_API_KEY=your_key_here \
  lightning-extractor
```

### Development Installation

```bash
# Clone and install in development mode
git clone <repository-url>
cd lightning_extractor

# Install with development dependencies
pip install -e ".[dev]"

# Or using poetry
poetry install --with dev
```

## ⚙️ Configuration

### Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `OPENROUTER_API_KEY` | Yes | - | OpenRouter API key for LLM access |
| `OPENROUTER_DEFAULT_MODEL` | No | `anthropic/claude-3-haiku` | Default generation model |
| `OPENROUTER_EMBEDDING_MODEL` | No | `text-embedding-ada-002` | Default embedding model |
| `MAX_PROCESSING_TIME` | No | `30` | Maximum processing time in seconds |
| `ENABLE_CACHING` | No | `true` | Enable Redis caching |
| `PARALLEL_PROCESSING` | No | `true` | Enable parallel processing |
| `CHROMA_PERSIST_DIRECTORY` | No | `./chroma_db` | ChromaDB storage directory |
| `REDIS_URL` | No | `redis://localhost:6379` | Redis connection URL |
| `LOG_LEVEL` | No | `INFO` | Logging level |

### Configuration File

Create `config.yaml` for advanced configuration:

```yaml
# LLM Provider Settings
llm:
  provider: "openrouter"
  default_model: "anthropic/claude-3-haiku"
  embedding_model: "text-embedding-ada-002"
  max_tokens: 4096
  temperature: 0.1

# Performance Settings
performance:
  max_processing_time: 30
  parallel_workers: 4
  batch_size: 100
  cache_ttl: 3600

# Vector Store Settings
vector_store:
  provider: "chromadb"
  persist_directory: "./chroma_db"
  collection_name: "lightning_extractor"

# Monitoring Settings
monitoring:
  enable_tracing: true
  enable_metrics: true
  log_level: "INFO"
```

## 💡 Usage Examples

### Basic Persona Extraction

```python
import requests

# Prepare extraction request
request_data = {
    "extraction_intent": "persona",
    "target_sector": "finance",
    "extraction_instructions": "Extract customer personas focusing on demographics and financial behavior",
    "desired_output_schema": {
        "customer_id": "string",
        "demographic_profile": {
            "age_group": "string",
            "income_bracket": "string",
            "occupation_category": "string"
        },
        "financial_behavior": {
            "spending_personality": "string",
            "investment_risk_tolerance": "string"
        }
    },
    "data_sources": {
        "structured_sources": [
            {
                "source_id": "customers",
                "source_type": "csv",
                "file_path": "./data/customers.csv"
            }
        ]
    }
}

# Submit request
response = requests.post(
    "http://localhost:8000/api/v1/extract",
    json=request_data,
    stream=True
)

# Process streaming results
for line in response.iter_lines():
    if line:
        result = json.loads(line.decode('utf-8'))
        print(f"Received: {result}")
```

### Healthcare Persona Extraction

```python
# Healthcare-specific extraction
healthcare_request = {
    "extraction_intent": "persona",
    "target_sector": "healthcare",
    "extraction_instructions": "Extract patient personas for personalized care delivery",
    "desired_output_schema": {
        "patient_id": "string",
        "health_profile": {
            "chronic_conditions": "array",
            "care_utilization_level": "string"
        },
        "digital_health_adoption": {
            "technology_comfort": "string",
            "telehealth_acceptance": "boolean"
        }
    },
    "data_sources": {
        "structured_sources": [
            {
                "source_id": "patients",
                "source_type": "csv", 
                "file_path": "./data/patients.csv"
            }
        ],
        "unstructured_sources": [
            {
                "source_id": "patient_notes",
                "source_type": "pdf",
                "file_path": "./data/patient_notes.pdf"
            }
        ]
    }
}
```

### Knowledge Graph Extraction (Coming Soon)

```python
# Future knowledge graph extraction
kg_request = {
    "extraction_intent": "knowledge_graph",
    "target_sector": "academic",
    "extraction_instructions": "Extract entities and relationships from research papers",
    "desired_output_schema": {
        "nodes": [
            {
                "id": "string",
                "type": "string",
                "properties": "object"
            }
        ],
        "edges": [
            {
                "source": "string",
                "target": "string",
                "relationship": "string"
            }
        ]
    }
}
```

## 📚 API Documentation

### Core Endpoints

#### POST `/api/v1/extract`

Submit an extraction request with streaming response.

**Request Body:**
```json
{
  "extraction_intent": "persona|knowledge_graph|financial_analysis",
  "target_sector": "finance|healthcare|education|retail|general",
  "extraction_instructions": "Detailed extraction instructions",
  "desired_output_schema": {},
  "data_sources": {
    "structured_sources": [],
    "unstructured_sources": [],
    "chat_sources": []
  }
}
```

**Response:** Server-Sent Events (SSE) stream with JSON objects:
```json
{
  "request_id": "req_123456789",
  "data": {},
  "confidence": {},
  "is_complete": false,
  "timestamp": "2024-01-15T10:30:00Z"
}
```

#### GET `/api/v1/extract/{request_id}/status`

Get the status of a specific extraction request.

#### GET `/health`

Health check endpoint.

#### GET `/docs`

Interactive API documentation (Swagger UI).

### Data Source Types

#### Structured Sources
- **CSV Files**: `{"source_type": "csv", "file_path": "path/to/file.csv"}`
- **JSON Files**: `{"source_type": "json", "file_path": "path/to/file.json"}`
- **Database Tables**: `{"source_type": "database_table", "connection_string": "...", "table_name": "..."}`

#### Unstructured Sources
- **PDF Documents**: `{"source_type": "pdf", "file_path": "path/to/file.pdf"}`
- **Text Files**: `{"source_type": "txt", "file_path": "path/to/file.txt"}`
- **Word Documents**: `{"source_type": "docx", "file_path": "path/to/file.docx"}`

#### Chat Sources
- **JSON Chat Data**: `{"source_type": "json_chat", "data": {...}}`
- **Conversation Logs**: `{"source_type": "conversation_log", "data": [...]}`

## 🏗️ Architecture

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    API Gateway (FastAPI)                        │
│              Request Validation & Authentication                 │
└────────────────────────┬────────────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│                 Request Orchestrator                            │
│           - Unique ID generation                                │
│           - Intent & sector analysis                            │
│           - Pipeline routing                                    │
└──────────┬──────────────────────────────────┬───────────────────┘
           │                                  │
           ▼                                  ▼
┌──────────────────────────┐    ┌────────────────────────────────┐
│  Structured Pipeline     │    │ Unstructured Pipeline         │
│  - Schema Analysis       │    │ - Document Processing         │
│  - Query Generation      │    │ - RAG Engine                  │
│  - Parallel Extraction   │    │ - Entity Extraction           │
└──────────┬───────────────┘    └────────────┬───────────────────┘
           │                                  │
           └──────────────┬───────────────────┘
                          ▼
           ┌──────────────────────────────────┐
           │  Output Synthesis Engine         │
           │  - Real-time merging             │
           │  - Streaming results             │
           │  - Quality validation            │
           └──────────────────────────────────┘
```

### Core Components

1. **Request Orchestrator**: Routes requests and coordinates processing
2. **Schema Analyzer**: Analyzes dynamic table schemas and scores column relevance
3. **Query Generator**: Creates optimized SQL queries for structured data
4. **Data Extractor**: Executes queries in parallel with connection pooling
5. **Document Processor**: Handles unstructured documents with RAG for large files
6. **Synthesis Engine**: Merges results in real-time with quality validation
7. **LLM Provider**: Manages OpenRouter integration with intelligent model selection

### SOLID Principles Implementation

- **Single Responsibility**: Each component has one focused responsibility
- **Open/Closed**: Extensible through interfaces without modifying existing code
- **Liskov Substitution**: All implementations are interchangeable
- **Interface Segregation**: Minimal, focused interfaces
- **Dependency Inversion**: High-level modules depend on abstractions

## 🚀 Deployment

### Docker Deployment

```dockerfile
# Dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY . .
RUN pip install -e .

EXPOSE 8000
CMD ["uvicorn", "src.lightning_extractor.api.app:app", "--host", "0.0.0.0", "--port", "8000"]
```

```bash
# Build and run
docker build -t lightning-extractor .
docker run -p 8000:8000 -e OPENROUTER_API_KEY=your_key lightning-extractor
```

### Docker Compose

```yaml
# docker-compose.yml
version: '3.8'

services:
  lightning-extractor:
    build: .
    ports:
      - "8000:8000"
    environment:
      - OPENROUTER_API_KEY=${OPENROUTER_API_KEY}
      - REDIS_URL=redis://redis:6379
    depends_on:
      - redis
    volumes:
      - ./data:/app/data
      - ./chroma_db:/app/chroma_db

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data

volumes:
  redis_data:
```

### Kubernetes Deployment

```yaml
# k8s-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: lightning-extractor
spec:
  replicas: 3
  selector:
    matchLabels:
      app: lightning-extractor
  template:
    metadata:
      labels:
        app: lightning-extractor
    spec:
      containers:
      - name: lightning-extractor
        image: lightning-extractor:latest
        ports:
        - containerPort: 8000
        env:
        - name: OPENROUTER_API_KEY
          valueFrom:
            secretKeyRef:
              name: lightning-extractor-secrets
              key: openrouter-api-key
        resources:
          requests:
            memory: "512Mi"
            cpu: "250m"
          limits:
            memory: "2Gi"
            cpu: "1000m"
---
apiVersion: v1
kind: Service
metadata:
  name: lightning-extractor-service
spec:
  selector:
    app: lightning-extractor
  ports:
  - port: 80
    targetPort: 8000
  type: LoadBalancer
```

### Production Considerations

1. **Scaling**: Use horizontal pod autoscaling based on CPU/memory usage
2. **Monitoring**: Implement Prometheus metrics and Grafana dashboards
3. **Logging**: Use structured logging with centralized log aggregation
4. **Security**: Implement proper authentication, rate limiting, and input validation
5. **Caching**: Deploy Redis cluster for high-availability caching
6. **Storage**: Use persistent volumes for ChromaDB data

## 🔧 Development

### Setting Up Development Environment

```bash
# Clone repository
git clone <repository-url>
cd lightning_extractor

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install development dependencies
pip install -e ".[dev]"

# Install pre-commit hooks
pre-commit install
```

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific test categories
pytest tests/test_api.py
pytest tests/test_extractors.py
pytest -m "not integration"  # Skip integration tests
```

### Code Quality

```bash
# Format code
black src tests
isort src tests

# Lint code
flake8 src tests
mypy src

# Run all quality checks
pre-commit run --all-files
```

### Adding New Extractors

1. Create a new extractor class inheriting from `BaseExtractor`
2. Implement the required methods
3. Register the extractor in the factory
4. Add tests and documentation

```python
# Example: Custom extractor
from src.lightning_extractor.extractors.base import BaseExtractor

class CustomExtractor(BaseExtractor):
    async def extract(self, context: ExtractionContext) -> ExtractionResult:
        # Implementation here
        pass
```

## 📊 Monitoring and Observability

### Metrics

The system exposes Prometheus metrics:

- `extraction_requests_total`: Total number of extraction requests
- `extraction_duration_seconds`: Request processing duration
- `extraction_errors_total`: Total number of errors
- `llm_api_calls_total`: LLM API usage statistics
- `cache_hit_ratio`: Cache performance metrics

### Logging

Structured logging with request correlation:

```json
{
  "timestamp": "2024-01-15T10:30:00Z",
  "level": "INFO",
  "request_id": "req_123456789",
  "component": "schema_analyzer",
  "message": "Schema analysis completed",
  "duration_ms": 150,
  "confidence": 0.85
}
```

### Tracing

Distributed tracing with OpenTelemetry:

- Request flow across components
- Performance bottleneck identification
- Error propagation tracking

## 🤝 Contributing

We welcome contributions! Please see our [Contributing Guide](CONTRIBUTING.md) for details.

### Quick Contribution Steps

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/amazing-feature`
3. Make your changes and add tests
4. Ensure all tests pass: `pytest`
5. Commit your changes: `git commit -m 'Add amazing feature'`
6. Push to the branch: `git push origin feature/amazing-feature`
7. Open a Pull Request

### Development Guidelines

- Follow PEP 8 style guidelines
- Write comprehensive tests for new features
- Update documentation for API changes
- Use type hints throughout the codebase
- Follow SOLID principles in design

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- OpenRouter for providing access to diverse LLM models
- ChromaDB for the excellent vector database
- FastAPI for the high-performance web framework
- The open-source community for inspiration and tools

## 📞 Support

- **Documentation**: [Full documentation](https://lightning-extractor.readthedocs.io/)
- **Issues**: [GitHub Issues](https://github.com/your-org/lightning-extractor/issues)
- **Discussions**: [GitHub Discussions](https://github.com/your-org/lightning-extractor/discussions)
- **Email**: support@lightning-extractor.com

---

**Lightning Data Extractor** - Transforming data extraction with intelligence and speed ⚡