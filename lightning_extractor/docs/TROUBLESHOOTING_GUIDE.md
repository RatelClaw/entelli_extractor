# Troubleshooting Guide

This guide helps you diagnose and resolve common issues with the Lightning Data Extractor system.

## Table of Contents

- [Quick Diagnostics](#quick-diagnostics)
- [Common Issues](#common-issues)
- [API Issues](#api-issues)
- [Performance Issues](#performance-issues)
- [Data Processing Issues](#data-processing-issues)
- [Configuration Issues](#configuration-issues)
- [Deployment Issues](#deployment-issues)
- [Monitoring and Debugging](#monitoring-and-debugging)
- [Error Codes Reference](#error-codes-reference)
- [Getting Help](#getting-help)

## Quick Diagnostics

### Health Check

First, verify the system is running:

```bash
# Check API health
curl http://localhost:8000/health

# Expected response
{
  "status": "healthy",
  "timestamp": "2024-01-15T10:30:00.123Z",
  "version": "1.0.0",
  "dependencies": {
    "openrouter": {"status": "healthy", "response_time_ms": 150},
    "redis": {"status": "healthy", "response_time_ms": 5},
    "chromadb": {"status": "healthy", "response_time_ms": 25}
  }
}
```

### System Status

```bash
# Check system resources
python -c "
import psutil
print(f'CPU: {psutil.cpu_percent()}%')
print(f'Memory: {psutil.virtual_memory().percent}%')
print(f'Disk: {psutil.disk_usage(\"/\").percent}%')
"

# Check Python environment
python -c "
import sys
print(f'Python: {sys.version}')
import lightning_extractor
print(f'Lightning Extractor: {lightning_extractor.__version__}')
"
```

### Log Analysis

```bash
# Check recent logs
tail -f /var/log/lightning-extractor.log

# Search for errors
grep -i error /var/log/lightning-extractor.log | tail -20

# Check specific request
grep "req_1234567890" /var/log/lightning-extractor.log
```

## Common Issues

### 1. Connection Refused

**Symptoms:**
- `Connection refused` when accessing the API
- `curl: (7) Failed to connect to localhost port 8000`

**Causes & Solutions:**

```bash
# Check if service is running
ps aux | grep uvicorn

# Check port binding
netstat -tlnp | grep 8000
# or
lsof -i :8000

# Start the service if not running
cd lightning_extractor
python -m uvicorn src.lightning_extractor.api.app:app --host 0.0.0.0 --port 8000

# Check firewall settings
sudo ufw status
sudo iptables -L
```

### 2. OpenRouter API Errors

**Symptoms:**
- `401 Unauthorized` responses
- `LLM_API_ERROR` in logs
- `Invalid API key` messages

**Diagnosis:**
```bash
# Test API key directly
curl -H "Authorization: Bearer $OPENROUTER_API_KEY" \
     https://openrouter.ai/api/v1/models

# Check environment variable
echo $OPENROUTER_API_KEY

# Verify key in configuration
python -c "
import os
from src.lightning_extractor.core.config import get_settings
settings = get_settings()
print(f'API Key configured: {bool(settings.openrouter_api_key)}')
print(f'Key length: {len(settings.openrouter_api_key) if settings.openrouter_api_key else 0}')
"
```

**Solutions:**
```bash
# Set correct API key
export OPENROUTER_API_KEY=your_actual_key_here

# Update .env file
echo "OPENROUTER_API_KEY=your_actual_key_here" >> .env

# Restart the service
pkill -f uvicorn
python -m uvicorn src.lightning_extractor.api.app:app --reload
```

### 3. Redis Connection Issues

**Symptoms:**
- `ConnectionError: Error connecting to Redis`
- Caching not working
- Slow response times

**Diagnosis:**
```bash
# Test Redis connection
redis-cli ping
# Expected: PONG

# Check Redis status
redis-cli info server

# Test connection with URL
redis-cli -u $REDIS_URL ping
```

**Solutions:**
```bash
# Start Redis if not running
sudo systemctl start redis
# or
redis-server

# Check Redis configuration
redis-cli config get "*"

# Test with different URL
export REDIS_URL=redis://localhost:6379
```

### 4. ChromaDB Issues

**Symptoms:**
- `Vector store connection failed`
- Embedding operations failing
- RAG processing errors

**Diagnosis:**
```bash
# Check ChromaDB health
curl http://localhost:8001/api/v1/heartbeat

# Check ChromaDB logs
docker logs chromadb-container

# Test Python connection
python -c "
import chromadb
client = chromadb.Client()
print('ChromaDB connection successful')
"
```

**Solutions:**
```bash
# Start ChromaDB
docker run -p 8001:8000 chromadb/chroma:latest

# Reset ChromaDB data
rm -rf ./chroma_db
mkdir ./chroma_db

# Update configuration
export CHROMA_HOST=localhost
export CHROMA_PORT=8001
```

### 5. File Not Found Errors

**Symptoms:**
- `FILE_NOT_FOUND` error responses
- `No such file or directory` in logs

**Diagnosis:**
```bash
# Check file permissions
ls -la /path/to/your/file.csv

# Check current working directory
pwd

# Verify file path in request
python -c "
import os
file_path = './data/customers.csv'
print(f'File exists: {os.path.exists(file_path)}')
print(f'Absolute path: {os.path.abspath(file_path)}')
print(f'Current dir: {os.getcwd()}')
"
```

**Solutions:**
```bash
# Use absolute paths
/home/user/data/customers.csv

# Fix permissions
chmod 644 /path/to/file.csv

# Move files to correct location
mkdir -p ./data
cp /source/path/file.csv ./data/
```

## API Issues

### Request Validation Errors

**Common validation errors and fixes:**

```json
// Error: Missing required field
{
  "error": {
    "code": "INVALID_REQUEST",
    "message": "Missing required field: extraction_intent"
  }
}

// Solution: Add required fields
{
  "extraction_intent": "persona",
  "target_sector": "finance",
  "desired_output_schema": {...},
  "data_sources": {...}
}
```

```json
// Error: Invalid schema
{
  "error": {
    "code": "INVALID_SCHEMA",
    "message": "Invalid output schema specification"
  }
}

// Solution: Fix schema format
{
  "desired_output_schema": {
    "field_name": "string",  // Not "str" or "text"
    "nested_object": {
      "sub_field": "integer"  // Not "int" or "number"
    }
  }
}
```

### Streaming Issues

**Symptoms:**
- Incomplete streaming responses
- Connection timeouts
- Malformed JSON in stream

**Diagnosis:**
```bash
# Test streaming with curl
curl -N -H "Accept: text/event-stream" \
     -H "Content-Type: application/json" \
     -d '{"extraction_intent":"persona",...}' \
     http://localhost:8000/api/v1/extract

# Check for proxy buffering
curl -H "X-Accel-Buffering: no" ...
```

**Solutions:**
```python
# Python client with proper streaming
import requests
import json

response = requests.post(
    "http://localhost:8000/api/v1/extract",
    json=request_data,
    stream=True,
    timeout=300  # Increase timeout
)

for line in response.iter_lines(decode_unicode=True):
    if line:
        try:
            result = json.loads(line)
            print(result)
        except json.JSONDecodeError:
            print(f"Invalid JSON: {line}")
```

### Rate Limiting

**Symptoms:**
- `429 Too Many Requests` responses
- `Rate limit exceeded` messages

**Solutions:**
```bash
# Check rate limit headers
curl -I http://localhost:8000/api/v1/extract

# Adjust rate limits in configuration
export RATE_LIMIT_REQUESTS_PER_MINUTE=1000

# Implement client-side rate limiting
python -c "
import time
import requests

def make_request_with_backoff(url, data, max_retries=3):
    for attempt in range(max_retries):
        response = requests.post(url, json=data)
        if response.status_code != 429:
            return response
        
        wait_time = 2 ** attempt
        print(f'Rate limited, waiting {wait_time}s')
        time.sleep(wait_time)
    
    return response
"
```

## Performance Issues

### Slow Response Times

**Diagnosis:**
```bash
# Check system resources
top
htop
iostat -x 1

# Profile API endpoint
time curl -X POST http://localhost:8000/api/v1/extract \
  -H "Content-Type: application/json" \
  -d '{"extraction_intent":"persona",...}'

# Check database performance
redis-cli --latency-history -i 1

# Monitor ChromaDB performance
curl http://localhost:8001/api/v1/collections
```

**Solutions:**

1. **Enable Caching:**
```bash
export ENABLE_CACHING=true
export CACHE_TTL=3600
```

2. **Increase Parallel Workers:**
```bash
export PARALLEL_WORKERS=8
export PARALLEL_PROCESSING=true
```

3. **Optimize File Processing:**
```python
# Use smaller files or enable RAG for large files
{
  "data_sources": {
    "unstructured_sources": [
      {
        "source_type": "pdf",
        "file_path": "./large_document.pdf",
        "processing_hint": "Use RAG for large document processing"
      }
    ]
  }
}
```

### Memory Issues

**Symptoms:**
- `Out of memory` errors
- Process killed by OOM killer
- Slow garbage collection

**Diagnosis:**
```bash
# Check memory usage
free -h
ps aux --sort=-%mem | head -10

# Monitor Python memory usage
python -c "
import psutil
import os
process = psutil.Process(os.getpid())
print(f'Memory usage: {process.memory_info().rss / 1024 / 1024:.2f} MB')
"
```

**Solutions:**
```bash
# Increase memory limits
export MEMORY_LIMIT_MB=4096

# Reduce batch size
export BATCH_SIZE=50

# Enable garbage collection tuning
export PYTHONOPTIMIZE=1
export PYTHONDONTWRITEBYTECODE=1
```

### CPU Issues

**Symptoms:**
- High CPU usage
- Slow processing
- Request timeouts

**Solutions:**
```bash
# Adjust worker processes
export PARALLEL_WORKERS=4  # Match CPU cores

# Enable CPU profiling
python -m cProfile -o profile.stats your_script.py

# Analyze profile
python -c "
import pstats
p = pstats.Stats('profile.stats')
p.sort_stats('cumulative').print_stats(10)
"
```

## Data Processing Issues

### Schema Analysis Failures

**Symptoms:**
- `Schema analysis failed` errors
- Incorrect column selection
- Empty extraction results

**Diagnosis:**
```python
# Test schema analysis manually
from src.lightning_extractor.schema.analyzer import IntelligentSchemaAnalyzer

analyzer = IntelligentSchemaAnalyzer()
result = analyzer.analyze_file("./data/test.csv")
print(result)
```

**Solutions:**
```python
# Provide schema hints
{
  "structured_sources": [
    {
      "source_type": "csv",
      "file_path": "./data/customers.csv",
      "schema_hint": {
        "primary_key": "customer_id",
        "relevant_columns": ["age", "income", "occupation"],
        "description": "Customer demographic data"
      }
    }
  ]
}
```

### Extraction Quality Issues

**Symptoms:**
- Low confidence scores
- Missing extracted fields
- Incorrect data types

**Solutions:**

1. **Improve Instructions:**
```json
{
  "extraction_instructions": "
    Extract customer personas with focus on:
    1. Demographics: age group (18-25, 26-35, etc.), income bracket
    2. Behavior: spending patterns, digital adoption level
    3. Preferences: communication channels, product interests
    
    Use conservative confidence scoring and flag uncertain extractions.
  "
}
```

2. **Refine Output Schema:**
```json
{
  "desired_output_schema": {
    "customer_id": "string",
    "age_group": "string",  // Be specific about expected values
    "income_bracket": "string",  // e.g., "50k-75k", "75k-100k"
    "confidence_score": "float"  // Always include confidence
  }
}
```

### Large File Processing

**Symptoms:**
- Timeouts with large files
- Memory errors
- Incomplete processing

**Solutions:**
```python
# Enable RAG for large files (>10MB)
{
  "unstructured_sources": [
    {
      "source_type": "pdf",
      "file_path": "./large_report.pdf",
      "processing_hint": "Enable RAG processing for large document"
    }
  ]
}

# Split large CSV files
import pandas as pd

df = pd.read_csv('large_file.csv')
chunk_size = 10000

for i, chunk in enumerate(df.groupby(df.index // chunk_size)):
    chunk[1].to_csv(f'chunk_{i}.csv', index=False)
```

## Configuration Issues

### Environment Variables

**Common configuration problems:**

```bash
# Check all environment variables
env | grep -E "(OPENROUTER|REDIS|CHROMA|LOG_LEVEL)"

# Validate configuration
python -c "
from src.lightning_extractor.core.config import get_settings
settings = get_settings()
print('Configuration loaded successfully')
print(f'OpenRouter configured: {bool(settings.openrouter_api_key)}')
print(f'Redis URL: {settings.redis_url}')
print(f'Log level: {settings.log_level}')
"
```

### Model Selection Issues

**Symptoms:**
- Unexpected model usage
- High API costs
- Poor extraction quality

**Solutions:**
```bash
# Configure model selection
export OPENROUTER_DEFAULT_MODEL=anthropic/claude-3-haiku
export OPENROUTER_SMART_MODEL=anthropic/claude-3-sonnet
export OPENROUTER_EMBEDDING_MODEL=text-embedding-ada-002

# Test model selection
python -c "
from src.lightning_extractor.llm.model_selector import ModelSelector
selector = ModelSelector()
model = selector.select_model('simple_extraction')
print(f'Selected model: {model}')
"
```

## Deployment Issues

### Docker Issues

**Container won't start:**
```bash
# Check Docker logs
docker logs lightning-extractor

# Check container status
docker ps -a

# Debug container
docker run -it --entrypoint /bin/bash lightning-extractor:latest

# Check image layers
docker history lightning-extractor:latest
```

**Port binding issues:**
```bash
# Check port usage
netstat -tlnp | grep 8000
lsof -i :8000

# Use different port
docker run -p 8080:8000 lightning-extractor:latest
```

### Kubernetes Issues

**Pod startup failures:**
```bash
# Check pod status
kubectl get pods -n lightning-extractor

# Check pod events
kubectl describe pod <pod-name> -n lightning-extractor

# Check logs
kubectl logs -f <pod-name> -n lightning-extractor

# Check resource limits
kubectl top pods -n lightning-extractor
```

**Service discovery issues:**
```bash
# Test service connectivity
kubectl run test-pod --image=busybox -it --rm -- /bin/sh
nslookup lightning-extractor-service.lightning-extractor.svc.cluster.local

# Check service endpoints
kubectl get endpoints -n lightning-extractor
```

### Load Balancer Issues

**Health check failures:**
```bash
# Test health endpoint directly
curl http://pod-ip:8000/health

# Check load balancer configuration
kubectl describe ingress lightning-extractor-ingress

# Check service configuration
kubectl describe service lightning-extractor-service
```

## Monitoring and Debugging

### Enable Debug Logging

```bash
# Set debug level
export LOG_LEVEL=DEBUG

# Enable structured logging
export STRUCTURED_LOGGING=true

# Start with debug logging
python -m uvicorn src.lightning_extractor.api.app:app --log-level debug
```

### Request Tracing

```python
# Add request ID to all logs
import logging
import uuid

request_id = str(uuid.uuid4())
logger = logging.getLogger(__name__)
logger.info("Processing request", extra={"request_id": request_id})
```

### Performance Profiling

```python
# Profile specific functions
import cProfile
import pstats

def profile_extraction():
    profiler = cProfile.Profile()
    profiler.enable()
    
    # Your extraction code here
    result = extract_data(request)
    
    profiler.disable()
    stats = pstats.Stats(profiler)
    stats.sort_stats('cumulative')
    stats.print_stats(20)
    
    return result
```

### Memory Profiling

```python
# Monitor memory usage
import tracemalloc
import psutil
import os

def monitor_memory():
    tracemalloc.start()
    
    # Your code here
    
    current, peak = tracemalloc.get_traced_memory()
    process = psutil.Process(os.getpid())
    
    print(f"Current memory usage: {current / 1024 / 1024:.2f} MB")
    print(f"Peak memory usage: {peak / 1024 / 1024:.2f} MB")
    print(f"Process RSS: {process.memory_info().rss / 1024 / 1024:.2f} MB")
    
    tracemalloc.stop()
```

## Error Codes Reference

### API Error Codes

| Code | HTTP Status | Description | Solution |
|------|-------------|-------------|----------|
| `INVALID_REQUEST` | 400 | Malformed request body | Check request format and required fields |
| `INVALID_SCHEMA` | 400 | Invalid output schema | Validate schema format and data types |
| `UNSUPPORTED_INTENT` | 400 | Intent not supported for sector | Use supported intent-sector combinations |
| `FILE_NOT_FOUND` | 404 | Data source file missing | Check file path and permissions |
| `PROCESSING_TIMEOUT` | 408 | Request exceeded time limit | Reduce data size or increase timeout |
| `RATE_LIMIT_EXCEEDED` | 429 | Too many requests | Implement rate limiting in client |
| `LLM_API_ERROR` | 502 | OpenRouter API failure | Check API key and service status |
| `CACHE_ERROR` | 503 | Redis connection failure | Check Redis connectivity |
| `VECTOR_STORE_ERROR` | 503 | ChromaDB connection failure | Check ChromaDB status |
| `INTERNAL_ERROR` | 500 | Unexpected server error | Check logs for details |

### System Error Codes

| Component | Error | Cause | Solution |
|-----------|-------|-------|----------|
| Schema Analyzer | `SCHEMA_ANALYSIS_FAILED` | Invalid CSV format | Check file encoding and delimiters |
| Query Generator | `QUERY_GENERATION_FAILED` | Complex schema | Simplify output schema |
| Data Extractor | `EXTRACTION_FAILED` | Database connection | Check connection string |
| Document Processor | `PARSING_FAILED` | Corrupted file | Verify file integrity |
| Synthesis Engine | `SYNTHESIS_FAILED` | Conflicting data | Review data sources |

## Getting Help

### Diagnostic Information

When reporting issues, include:

```bash
# System information
python --version
pip list | grep lightning
uname -a

# Configuration
env | grep -E "(OPENROUTER|REDIS|CHROMA)" | sed 's/=.*/=***/'

# Recent logs
tail -100 /var/log/lightning-extractor.log

# Health check
curl -s http://localhost:8000/health | jq .

# Resource usage
free -h
df -h
```

### Log Collection Script

```bash
#!/bin/bash
# collect_logs.sh

echo "=== Lightning Data Extractor Diagnostics ==="
echo "Timestamp: $(date)"
echo

echo "=== System Information ==="
python --version
pip show lightning-extractor
uname -a
echo

echo "=== Configuration ==="
env | grep -E "(OPENROUTER|REDIS|CHROMA|LOG_LEVEL)" | sed 's/=.*/=***/'
echo

echo "=== Health Check ==="
curl -s http://localhost:8000/health || echo "Health check failed"
echo

echo "=== Resource Usage ==="
free -h
df -h
echo

echo "=== Recent Logs ==="
tail -50 /var/log/lightning-extractor.log
echo

echo "=== Process Information ==="
ps aux | grep -E "(uvicorn|python.*lightning)" | grep -v grep
echo

echo "=== Network Connections ==="
netstat -tlnp | grep -E "(8000|6379|8001)"
```

### Support Channels

1. **GitHub Issues**: For bugs and feature requests
2. **Documentation**: Check the full documentation
3. **Community Forum**: For general questions
4. **Email Support**: For enterprise customers

### Before Contacting Support

1. Check this troubleshooting guide
2. Search existing GitHub issues
3. Try the diagnostic steps above
4. Collect relevant logs and system information
5. Prepare a minimal reproduction case

This troubleshooting guide should help you resolve most common issues with the Lightning Data Extractor. If you continue to experience problems, please follow the support process outlined above.