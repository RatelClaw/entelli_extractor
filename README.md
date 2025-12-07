# Multi-Agent Data Extractor System

A production-grade multi-agent system for extracting and processing data from structured and unstructured sources.

## Features

- **Multi-Agent Architecture**: Specialized agents for intent analysis, schema proposal, data extraction, and quality assurance
- **Flexible Input Support**: Process CSV, JSON, PDF, and DOCX files
- **LLM Provider Abstraction**: Support for Google Gemini (default), with extensibility for OpenAI and Anthropic
- **Semantic Search**: Vector-based retrieval using ChromaDB
- **Scalable Design**: Horizontal scaling with Redis-based agent communication
- **Comprehensive Observability**: OpenTelemetry tracing, Prometheus metrics, and structured logging

## Installation

### Prerequisites

- Python 3.10 or higher
- Redis server
- Google Gemini API key (or other supported LLM provider)

### Setup

1. Clone the repository:
```bash
git clone <repository-url>
cd multi-agent-data-extractor
```

2. Install dependencies:
```bash
pip install -e .
```

3. For development:
```bash
pip install -e ".[dev]"
```

4. Download spaCy language model:
```bash
python -m spacy download en_core_web_lg
```

5. Configure environment variables:
```bash
cp .env.example .env
# Edit .env and add your API keys
```

## Configuration

The system is configured via environment variables. See `.env.example` for all available options.

### Required Configuration

- `GEMINI_API_KEY`: Your Google Gemini API key (if using Gemini provider)
- `REDIS_URL`: Redis connection URL (default: redis://localhost:6379)

### Optional Configuration

- `LLM_PROVIDER`: LLM provider to use (default: gemini)
- `LOG_LEVEL`: Logging level (default: INFO)
- `MAX_CONCURRENT_AGENTS`: Maximum concurrent agents (default: 10)
- See `.env.example` for complete list

## Project Structure

```
multi-agent-data-extractor/
├── src/
│   └── multi_agent_extractor/
│       ├── agents/          # Agent implementations
│       ├── api/             # FastAPI endpoints
│       ├── config/          # Configuration management
│       ├── llm/             # LLM provider abstraction
│       ├── models/          # Data models and schemas
│       ├── tools/           # Agent tools
│       └── utils/           # Shared utilities
├── tests/                   # Test suite
├── .env.example            # Example environment configuration
├── pyproject.toml          # Project dependencies
└── README.md               # This file
```

## Usage

(API usage documentation will be added as the system is implemented)

## Development

### Running Tests

```bash
pytest
```

### Code Formatting

```bash
black src/ tests/
```

### Linting

```bash
ruff check src/ tests/
```

### Type Checking

```bash
mypy src/
```

## License

(Add your license here)
