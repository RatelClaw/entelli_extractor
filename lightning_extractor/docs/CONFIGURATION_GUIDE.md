# Configuration Guide

This guide covers all configuration options for the Lightning Data Extractor system, including environment variables, configuration files, and deployment-specific settings.

## Table of Contents

- [Environment Variables](#environment-variables)
- [Configuration Files](#configuration-files)
- [OpenRouter Setup](#openrouter-setup)
- [Vector Store Configuration](#vector-store-configuration)
- [Caching Configuration](#caching-configuration)
- [Performance Tuning](#performance-tuning)
- [Security Configuration](#security-configuration)
- [Monitoring Configuration](#monitoring-configuration)
- [Deployment Configurations](#deployment-configurations)

## Environment Variables

### Required Variables

#### OpenRouter API Configuration

```bash
# Required: Your OpenRouter API key
OPENROUTER_API_KEY=your_openrouter_api_key_here

# Optional: Default models (if not specified, system will auto-select)
OPENROUTER_DEFAULT_MODEL=anthropic/claude-3-haiku
OPENROUTER_EMBEDDING_MODEL=text-embedding-ada-002
OPENROUTER_FAST_MODEL=anthropic/claude-3-haiku
OPENROUTER_SMART_MODEL=anthropic/claude-3-sonnet
```

### Optional Variables

#### Performance Settings

```bash
# Maximum processing time per request (seconds)
MAX_PROCESSING_TIME=30

# Enable/disable parallel processing
PARALLEL_PROCESSING=true

# Number of parallel workers
PARALLEL_WORKERS=4

# Batch size for processing
BATCH_SIZE=100

# Enable/disable caching
ENABLE_CACHING=true

# Cache TTL in seconds
CACHE_TTL=3600
```

#### Vector Store Settings

```bash
# ChromaDB configuration
CHROMA_PERSIST_DIRECTORY=./chroma_db
CHROMA_COLLECTION_NAME=lightning_extractor
CHROMA_HOST=localhost
CHROMA_PORT=8000

# Vector store provider (chromadb|pinecone|weaviate)
VECTOR_STORE_PROVIDER=chromadb
```

#### Redis Cache Settings

```bash
# Redis connection URL
REDIS_URL=redis://localhost:6379

# Redis password (if required)
REDIS_PASSWORD=your_redis_password

# Redis database number
REDIS_DB=0

# Connection pool settings
REDIS_MAX_CONNECTIONS=20
REDIS_RETRY_ON_TIMEOUT=true
```

#### Logging and Monitoring

```bash
# Log level (DEBUG|INFO|WARNING|ERROR|CRITICAL)
LOG_LEVEL=INFO

# Enable structured logging
STRUCTURED_LOGGING=true

# Enable distributed tracing
ENABLE_TRACING=true

# Enable Prometheus metrics
ENABLE_METRICS=true

# Metrics port
METRICS_PORT=9090
```

#### API Settings

```bash
# API host and port
API_HOST=0.0.0.0
API_PORT=8000

# Enable CORS
ENABLE_CORS=true

# Allowed origins (comma-separated)
CORS_ORIGINS=http://localhost:3000,https://yourdomain.com

# Enable API key authentication
ENABLE_API_KEY_AUTH=false

# API key header name
API_KEY_HEADER=X-API-Key
```

#### Security Settings

```bash
# Enable HTTPS
ENABLE_HTTPS=false

# SSL certificate paths (if HTTPS enabled)
SSL_CERT_PATH=/path/to/cert.pem
SSL_KEY_PATH=/path/to/key.pem

# Rate limiting
RATE_LIMIT_ENABLED=true
RATE_LIMIT_REQUESTS_PER_MINUTE=100
RATE_LIMIT_BURST=10

# Request timeout (seconds)
REQUEST_TIMEOUT=300
```

## Configuration Files

### Main Configuration File

Create `config.yaml` in the project root:

```yaml
# Lightning Data Extractor Configuration

# API Settings
api:
  host: "0.0.0.0"
  port: 8000
  workers: 1
  reload: false
  cors:
    enabled: true
    origins:
      - "http://localhost:3000"
      - "https://yourdomain.com"
  
# LLM Provider Configuration
llm:
  provider: "openrouter"
  api_key: "${OPENROUTER_API_KEY}"
  models:
    default: "anthropic/claude-3-haiku"
    embedding: "text-embedding-ada-002"
    fast: "anthropic/claude-3-haiku"
    smart: "anthropic/claude-3-sonnet"
    creative: "anthropic/claude-3-opus"
  settings:
    max_tokens: 4096
    temperature: 0.1
    timeout: 30
    retry_attempts: 3

# Performance Configuration
performance:
  max_processing_time: 30
  parallel_processing: true
  parallel_workers: 4
  batch_size: 100
  memory_limit_mb: 2048
  
# Caching Configuration
cache:
  enabled: true
  provider: "redis"
  ttl: 3600
  redis:
    url: "${REDIS_URL}"
    password: "${REDIS_PASSWORD}"
    db: 0
    max_connections: 20
    retry_on_timeout: true

# Vector Store Configuration
vector_store:
  provider: "chromadb"
  chromadb:
    persist_directory: "./chroma_db"
    collection_name: "lightning_extractor"
    host: "localhost"
    port: 8000
  
# Monitoring Configuration
monitoring:
  logging:
    level: "INFO"
    structured: true
    format: "json"
  tracing:
    enabled: true
    service_name: "lightning-extractor"
    jaeger_endpoint: "http://localhost:14268/api/traces"
  metrics:
    enabled: true
    port: 9090
    path: "/metrics"

# Security Configuration
security:
  api_key_auth:
    enabled: false
    header_name: "X-API-Key"
    keys:
      - "your-api-key-1"
      - "your-api-key-2"
  rate_limiting:
    enabled: true
    requests_per_minute: 100
    burst: 10
  https:
    enabled: false
    cert_path: "/path/to/cert.pem"
    key_path: "/path/to/key.pem"

# Data Source Configuration
data_sources:
  max_file_size_mb: 100
  supported_formats:
    structured: ["csv", "json", "parquet", "xlsx"]
    unstructured: ["pdf", "docx", "txt", "md", "html"]
  processing:
    rag_threshold_mb: 10
    chunk_size: 1000
    chunk_overlap: 200
```

### Environment-Specific Configurations

#### Development Configuration (`config.dev.yaml`)

```yaml
# Development-specific overrides
api:
  reload: true
  workers: 1

logging:
  level: "DEBUG"

performance:
  parallel_workers: 2

cache:
  ttl: 300  # Shorter TTL for development

security:
  rate_limiting:
    enabled: false
```

#### Production Configuration (`config.prod.yaml`)

```yaml
# Production-specific overrides
api:
  workers: 4
  reload: false

logging:
  level: "INFO"

performance:
  parallel_workers: 8
  memory_limit_mb: 4096

cache:
  ttl: 7200  # Longer TTL for production

security:
  api_key_auth:
    enabled: true
  rate_limiting:
    enabled: true
    requests_per_minute: 1000
  https:
    enabled: true
```

## OpenRouter Setup

### Getting Your API Key

1. **Sign Up**: Visit [OpenRouter.ai](https://openrouter.ai/) and create an account
2. **Generate Key**: Navigate to the API Keys section and generate a new key
3. **Set Credits**: Add credits to your account for API usage
4. **Configure**: Add the key to your environment variables

### Model Selection Strategy

The system automatically selects models based on task requirements:

```yaml
llm:
  models:
    # Fast model for simple extractions
    fast: "anthropic/claude-3-haiku"
    
    # Smart model for complex analysis
    smart: "anthropic/claude-3-sonnet"
    
    # Creative model for advanced reasoning
    creative: "anthropic/claude-3-opus"
    
    # Embedding model for vector operations
    embedding: "text-embedding-ada-002"
    
    # Cost-effective model for bulk operations
    bulk: "meta-llama/llama-2-70b-chat"
```

### Model Configuration Examples

#### Cost-Optimized Configuration

```yaml
llm:
  models:
    default: "meta-llama/llama-2-70b-chat"
    embedding: "text-embedding-ada-002"
    fast: "anthropic/claude-3-haiku"
    smart: "meta-llama/llama-2-70b-chat"
```

#### Performance-Optimized Configuration

```yaml
llm:
  models:
    default: "anthropic/claude-3-sonnet"
    embedding: "text-embedding-ada-002"
    fast: "anthropic/claude-3-haiku"
    smart: "anthropic/claude-3-opus"
```

#### Balanced Configuration

```yaml
llm:
  models:
    default: "anthropic/claude-3-haiku"
    embedding: "text-embedding-ada-002"
    fast: "anthropic/claude-3-haiku"
    smart: "anthropic/claude-3-sonnet"
```

## Vector Store Configuration

### ChromaDB (Default)

```yaml
vector_store:
  provider: "chromadb"
  chromadb:
    persist_directory: "./chroma_db"
    collection_name: "lightning_extractor"
    
    # For remote ChromaDB
    host: "localhost"
    port: 8000
    
    # Collection settings
    distance_function: "cosine"
    embedding_dimension: 1536
```

### Pinecone Configuration

```yaml
vector_store:
  provider: "pinecone"
  pinecone:
    api_key: "${PINECONE_API_KEY}"
    environment: "us-west1-gcp"
    index_name: "lightning-extractor"
    dimension: 1536
    metric: "cosine"
```

### Weaviate Configuration

```yaml
vector_store:
  provider: "weaviate"
  weaviate:
    url: "http://localhost:8080"
    api_key: "${WEAVIATE_API_KEY}"
    class_name: "LightningExtractor"
```

## Caching Configuration

### Redis Configuration

```yaml
cache:
  provider: "redis"
  redis:
    url: "redis://localhost:6379"
    password: "${REDIS_PASSWORD}"
    db: 0
    
    # Connection pool settings
    max_connections: 20
    retry_on_timeout: true
    socket_timeout: 5
    socket_connect_timeout: 5
    
    # Cluster configuration (if using Redis Cluster)
    cluster:
      enabled: false
      nodes:
        - "redis-node-1:6379"
        - "redis-node-2:6379"
        - "redis-node-3:6379"
```

### In-Memory Cache Configuration

```yaml
cache:
  provider: "memory"
  memory:
    max_size: 1000
    ttl: 3600
```

### Cache Strategies

```yaml
cache:
  strategies:
    schema_analysis:
      ttl: 7200
      key_pattern: "schema:{source_hash}"
    
    query_results:
      ttl: 3600
      key_pattern: "query:{query_hash}"
    
    embeddings:
      ttl: 86400
      key_pattern: "embedding:{content_hash}"
    
    llm_responses:
      ttl: 1800
      key_pattern: "llm:{prompt_hash}"
```

## Performance Tuning

### CPU and Memory Settings

```yaml
performance:
  # CPU settings
  parallel_workers: 8  # Number of CPU cores
  thread_pool_size: 16
  
  # Memory settings
  memory_limit_mb: 4096
  max_file_size_mb: 500
  
  # Processing settings
  batch_size: 100
  chunk_size: 1000
  max_concurrent_requests: 50
```

### Database Connection Pooling

```yaml
database:
  connection_pool:
    min_connections: 5
    max_connections: 20
    connection_timeout: 30
    idle_timeout: 300
    max_lifetime: 3600
```

### LLM API Optimization

```yaml
llm:
  optimization:
    request_batching: true
    batch_size: 10
    batch_timeout: 1.0
    
    connection_pooling:
      max_connections: 10
      timeout: 30
      
    retry_strategy:
      max_attempts: 3
      backoff_factor: 2
      max_delay: 60
```

## Security Configuration

### API Key Authentication

```yaml
security:
  api_key_auth:
    enabled: true
    header_name: "X-API-Key"
    keys:
      - name: "production-key"
        key: "prod-key-12345"
        permissions: ["read", "write"]
      - name: "readonly-key"
        key: "readonly-67890"
        permissions: ["read"]
```

### Rate Limiting

```yaml
security:
  rate_limiting:
    enabled: true
    
    # Global limits
    global:
      requests_per_minute: 1000
      burst: 50
    
    # Per-key limits
    per_key:
      requests_per_minute: 100
      burst: 10
    
    # Per-IP limits
    per_ip:
      requests_per_minute: 50
      burst: 5
```

### HTTPS Configuration

```yaml
security:
  https:
    enabled: true
    cert_path: "/etc/ssl/certs/lightning-extractor.crt"
    key_path: "/etc/ssl/private/lightning-extractor.key"
    
    # TLS settings
    min_version: "TLSv1.2"
    ciphers: "ECDHE+AESGCM:ECDHE+CHACHA20:DHE+AESGCM:DHE+CHACHA20:!aNULL:!MD5:!DSS"
```

### Data Encryption

```yaml
security:
  encryption:
    # Encrypt sensitive data at rest
    at_rest:
      enabled: true
      algorithm: "AES-256-GCM"
      key_source: "environment"  # or "file" or "vault"
    
    # Encrypt data in transit
    in_transit:
      enabled: true
      require_tls: true
```

## Monitoring Configuration

### Logging Configuration

```yaml
monitoring:
  logging:
    level: "INFO"
    format: "json"
    structured: true
    
    # Log destinations
    handlers:
      console:
        enabled: true
        level: "INFO"
      file:
        enabled: true
        level: "DEBUG"
        path: "/var/log/lightning-extractor.log"
        max_size_mb: 100
        backup_count: 5
      syslog:
        enabled: false
        address: "localhost:514"
    
    # Request logging
    request_logging:
      enabled: true
      include_body: false
      include_headers: false
```

### Metrics Configuration

```yaml
monitoring:
  metrics:
    enabled: true
    port: 9090
    path: "/metrics"
    
    # Custom metrics
    custom_metrics:
      - name: "extraction_requests_total"
        type: "counter"
        description: "Total extraction requests"
      - name: "extraction_duration_seconds"
        type: "histogram"
        description: "Extraction duration"
        buckets: [0.1, 0.5, 1.0, 2.5, 5.0, 10.0]
```

### Tracing Configuration

```yaml
monitoring:
  tracing:
    enabled: true
    service_name: "lightning-extractor"
    
    # Jaeger configuration
    jaeger:
      agent_host: "localhost"
      agent_port: 6831
      collector_endpoint: "http://localhost:14268/api/traces"
    
    # Sampling configuration
    sampling:
      type: "probabilistic"
      param: 0.1  # Sample 10% of traces
```

## Deployment Configurations

### Docker Configuration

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
      - CHROMA_HOST=chromadb
    depends_on:
      - redis
      - chromadb
    volumes:
      - ./data:/app/data
      - ./chroma_db:/app/chroma_db
    deploy:
      resources:
        limits:
          memory: 2G
          cpus: '1.0'
        reservations:
          memory: 1G
          cpus: '0.5'

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_data:/data
    command: redis-server --appendonly yes

  chromadb:
    image: chromadb/chroma:latest
    ports:
      - "8001:8000"
    volumes:
      - chroma_data:/chroma/chroma
    environment:
      - CHROMA_SERVER_HOST=0.0.0.0

volumes:
  redis_data:
  chroma_data:
```

### Kubernetes Configuration

```yaml
# k8s-configmap.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: lightning-extractor-config
data:
  config.yaml: |
    api:
      host: "0.0.0.0"
      port: 8000
    performance:
      parallel_workers: 4
      memory_limit_mb: 2048
    cache:
      enabled: true
      provider: "redis"
      redis:
        url: "redis://redis-service:6379"
    vector_store:
      provider: "chromadb"
      chromadb:
        host: "chromadb-service"
        port: 8000

---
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
        volumeMounts:
        - name: config-volume
          mountPath: /app/config.yaml
          subPath: config.yaml
        resources:
          requests:
            memory: "1Gi"
            cpu: "500m"
          limits:
            memory: "2Gi"
            cpu: "1000m"
      volumes:
      - name: config-volume
        configMap:
          name: lightning-extractor-config
```

### AWS ECS Configuration

```json
{
  "family": "lightning-extractor",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "1024",
  "memory": "2048",
  "executionRoleArn": "arn:aws:iam::account:role/ecsTaskExecutionRole",
  "taskRoleArn": "arn:aws:iam::account:role/ecsTaskRole",
  "containerDefinitions": [
    {
      "name": "lightning-extractor",
      "image": "your-account.dkr.ecr.region.amazonaws.com/lightning-extractor:latest",
      "portMappings": [
        {
          "containerPort": 8000,
          "protocol": "tcp"
        }
      ],
      "environment": [
        {
          "name": "REDIS_URL",
          "value": "redis://elasticache-endpoint:6379"
        }
      ],
      "secrets": [
        {
          "name": "OPENROUTER_API_KEY",
          "valueFrom": "arn:aws:secretsmanager:region:account:secret:openrouter-api-key"
        }
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/lightning-extractor",
          "awslogs-region": "us-west-2",
          "awslogs-stream-prefix": "ecs"
        }
      }
    }
  ]
}
```

## Configuration Validation

The system validates configuration on startup:

```bash
# Validate configuration
python -m lightning_extractor.config.validate

# Check specific configuration section
python -m lightning_extractor.config.validate --section llm

# Validate environment variables
python -m lightning_extractor.config.validate --env-only
```

## Troubleshooting Configuration Issues

### Common Issues

1. **OpenRouter API Key Issues**
   ```bash
   # Test API key
   curl -H "Authorization: Bearer $OPENROUTER_API_KEY" \
        https://openrouter.ai/api/v1/models
   ```

2. **Redis Connection Issues**
   ```bash
   # Test Redis connection
   redis-cli -u $REDIS_URL ping
   ```

3. **ChromaDB Connection Issues**
   ```bash
   # Test ChromaDB connection
   curl http://localhost:8000/api/v1/heartbeat
   ```

### Configuration Debugging

Enable debug logging to troubleshoot configuration issues:

```bash
export LOG_LEVEL=DEBUG
python -m lightning_extractor.main
```

This will output detailed information about configuration loading and validation.