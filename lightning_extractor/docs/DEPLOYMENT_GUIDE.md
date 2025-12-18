# Deployment Guide

This guide covers deploying the Lightning Data Extractor in various environments, from local development to production-scale deployments on cloud platforms.

## Table of Contents

- [Deployment Overview](#deployment-overview)
- [Local Development](#local-development)
- [Docker Deployment](#docker-deployment)
- [Kubernetes Deployment](#kubernetes-deployment)
- [Cloud Platform Deployments](#cloud-platform-deployments)
- [Production Considerations](#production-considerations)
- [Monitoring and Observability](#monitoring-and-observability)
- [Scaling Strategies](#scaling-strategies)
- [Security Best Practices](#security-best-practices)
- [Troubleshooting](#troubleshooting)

## Deployment Overview

The Lightning Data Extractor can be deployed in several configurations:

- **Single Instance**: Simple deployment for development or small workloads
- **Multi-Instance**: Load-balanced deployment for higher availability
- **Microservices**: Distributed deployment with separate services for different components
- **Serverless**: Function-based deployment for event-driven workloads

### Architecture Components

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Load Balancer │    │     API Gateway │    │   Web Interface │
│   (nginx/ALB)   │    │    (FastAPI)    │    │   (Optional)    │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         └───────────────────────┼───────────────────────┘
                                 │
         ┌───────────────────────┼───────────────────────┐
         │                       │                       │
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│ Lightning Data  │    │     Redis       │    │    ChromaDB     │
│   Extractor     │    │    (Cache)      │    │ (Vector Store)  │
│   (Workers)     │    │                 │    │                 │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         └───────────────────────┼───────────────────────┘
                                 │
         ┌───────────────────────┼───────────────────────┐
         │                       │                       │
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Monitoring    │    │    Logging      │    │   External APIs │
│ (Prometheus)    │    │ (ELK/Loki)      │    │  (OpenRouter)   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## Local Development

### Prerequisites

- Python 3.8+
- Git
- Docker (optional)
- Redis (optional, for caching)

### Quick Setup

```bash
# Clone repository
git clone <repository-url>
cd lightning_extractor

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -e ".[dev]"

# Set up environment variables
cp .env.example .env
# Edit .env with your OpenRouter API key

# Start the development server
python -m uvicorn src.lightning_extractor.api.app:app --reload --host 0.0.0.0 --port 8000
```

### Development with Docker

```bash
# Build development image
docker build -f Dockerfile.dev -t lightning-extractor:dev .

# Run with development settings
docker run -p 8000:8000 \
  -v $(pwd):/app \
  -e OPENROUTER_API_KEY=your_key_here \
  lightning-extractor:dev
```

### Development Services

```yaml
# docker-compose.dev.yml
version: '3.8'

services:
  lightning-extractor:
    build:
      context: .
      dockerfile: Dockerfile.dev
    ports:
      - "8000:8000"
    volumes:
      - .:/app
      - /app/venv  # Exclude venv from volume mount
    environment:
      - OPENROUTER_API_KEY=${OPENROUTER_API_KEY}
      - REDIS_URL=redis://redis:6379
      - LOG_LEVEL=DEBUG
    depends_on:
      - redis
      - chromadb

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"

  chromadb:
    image: chromadb/chroma:latest
    ports:
      - "8001:8000"
    volumes:
      - chroma_dev_data:/chroma/chroma

volumes:
  chroma_dev_data:
```

## Docker Deployment

### Production Dockerfile

```dockerfile
# Dockerfile
FROM python:3.11-slim as builder

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements first for better caching
COPY pyproject.toml .
COPY README.md .

# Install Python dependencies
RUN pip install --no-cache-dir -e .

# Production stage
FROM python:3.11-slim as production

# Install runtime dependencies
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user
RUN groupadd -r appuser && useradd -r -g appuser appuser

# Set working directory
WORKDIR /app

# Copy installed packages from builder
COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# Copy application code
COPY src/ src/
COPY pyproject.toml .
COPY README.md .

# Create necessary directories
RUN mkdir -p /app/data /app/chroma_db /app/logs && \
    chown -R appuser:appuser /app

# Switch to non-root user
USER appuser

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8000/health || exit 1

# Expose port
EXPOSE 8000

# Start application
CMD ["uvicorn", "src.lightning_extractor.api.app:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Multi-Stage Build with Optimization

```dockerfile
# Dockerfile.optimized
FROM python:3.11-slim as base

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Builder stage
FROM base as builder

WORKDIR /app
COPY pyproject.toml README.md ./
RUN pip install --user --no-cache-dir -e .

# Production stage
FROM base as production

# Copy user packages
COPY --from=builder /root/.local /root/.local

# Make sure scripts in .local are usable
ENV PATH=/root/.local/bin:$PATH

# Copy application
WORKDIR /app
COPY src/ src/
COPY pyproject.toml README.md ./

# Create non-root user and directories
RUN groupadd -r appuser && useradd -r -g appuser appuser && \
    mkdir -p /app/data /app/chroma_db /app/logs && \
    chown -R appuser:appuser /app

USER appuser

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8000/health || exit 1

CMD ["uvicorn", "src.lightning_extractor.api.app:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
```

### Docker Compose Production

```yaml
# docker-compose.prod.yml
version: '3.8'

services:
  lightning-extractor:
    build:
      context: .
      dockerfile: Dockerfile
    ports:
      - "8000:8000"
    environment:
      - OPENROUTER_API_KEY=${OPENROUTER_API_KEY}
      - REDIS_URL=redis://redis:6379
      - CHROMA_HOST=chromadb
      - LOG_LEVEL=INFO
      - ENABLE_METRICS=true
    depends_on:
      - redis
      - chromadb
    volumes:
      - app_data:/app/data
      - app_logs:/app/logs
    restart: unless-stopped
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
    command: redis-server --appendonly yes --maxmemory 256mb --maxmemory-policy allkeys-lru
    volumes:
      - redis_data:/data
    restart: unless-stopped
    deploy:
      resources:
        limits:
          memory: 512M
          cpus: '0.5'

  chromadb:
    image: chromadb/chroma:latest
    environment:
      - CHROMA_SERVER_HOST=0.0.0.0
    volumes:
      - chroma_data:/chroma/chroma
    restart: unless-stopped
    deploy:
      resources:
        limits:
          memory: 1G
          cpus: '0.5'

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
      - ./ssl:/etc/nginx/ssl:ro
    depends_on:
      - lightning-extractor
    restart: unless-stopped

  prometheus:
    image: prom/prometheus:latest
    ports:
      - "9090:9090"
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml:ro
      - prometheus_data:/prometheus
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'
      - '--storage.tsdb.path=/prometheus'
      - '--web.console.libraries=/etc/prometheus/console_libraries'
      - '--web.console.templates=/etc/prometheus/consoles'
    restart: unless-stopped

volumes:
  app_data:
  app_logs:
  redis_data:
  chroma_data:
  prometheus_data:
```

### Nginx Configuration

```nginx
# nginx.conf
events {
    worker_connections 1024;
}

http {
    upstream lightning_extractor {
        server lightning-extractor:8000;
    }

    server {
        listen 80;
        server_name your-domain.com;
        
        # Redirect HTTP to HTTPS
        return 301 https://$server_name$request_uri;
    }

    server {
        listen 443 ssl http2;
        server_name your-domain.com;

        ssl_certificate /etc/nginx/ssl/cert.pem;
        ssl_certificate_key /etc/nginx/ssl/key.pem;
        ssl_protocols TLSv1.2 TLSv1.3;
        ssl_ciphers ECDHE+AESGCM:ECDHE+CHACHA20:DHE+AESGCM:DHE+CHACHA20:!aNULL:!MD5:!DSS;

        # Security headers
        add_header X-Frame-Options DENY;
        add_header X-Content-Type-Options nosniff;
        add_header X-XSS-Protection "1; mode=block";
        add_header Strict-Transport-Security "max-age=31536000; includeSubDomains";

        # Rate limiting
        limit_req_zone $binary_remote_addr zone=api:10m rate=10r/s;
        limit_req zone=api burst=20 nodelay;

        location / {
            proxy_pass http://lightning_extractor;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
            
            # Streaming support
            proxy_buffering off;
            proxy_cache off;
            
            # Timeouts
            proxy_connect_timeout 60s;
            proxy_send_timeout 60s;
            proxy_read_timeout 300s;
        }

        location /health {
            proxy_pass http://lightning_extractor/health;
            access_log off;
        }

        location /metrics {
            proxy_pass http://lightning_extractor:9090/metrics;
            allow 10.0.0.0/8;
            allow 172.16.0.0/12;
            allow 192.168.0.0/16;
            deny all;
        }
    }
}
```

## Kubernetes Deployment

### Namespace and ConfigMap

```yaml
# k8s/namespace.yaml
apiVersion: v1
kind: Namespace
metadata:
  name: lightning-extractor

---
# k8s/configmap.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: lightning-extractor-config
  namespace: lightning-extractor
data:
  config.yaml: |
    api:
      host: "0.0.0.0"
      port: 8000
      workers: 4
    performance:
      parallel_workers: 8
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
    monitoring:
      metrics:
        enabled: true
        port: 9090
```

### Secrets

```yaml
# k8s/secrets.yaml
apiVersion: v1
kind: Secret
metadata:
  name: lightning-extractor-secrets
  namespace: lightning-extractor
type: Opaque
data:
  openrouter-api-key: <base64-encoded-api-key>
  redis-password: <base64-encoded-password>
```

### Deployment

```yaml
# k8s/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: lightning-extractor
  namespace: lightning-extractor
  labels:
    app: lightning-extractor
spec:
  replicas: 3
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0
  selector:
    matchLabels:
      app: lightning-extractor
  template:
    metadata:
      labels:
        app: lightning-extractor
      annotations:
        prometheus.io/scrape: "true"
        prometheus.io/port: "9090"
        prometheus.io/path: "/metrics"
    spec:
      containers:
      - name: lightning-extractor
        image: lightning-extractor:latest
        ports:
        - containerPort: 8000
          name: http
        - containerPort: 9090
          name: metrics
        env:
        - name: OPENROUTER_API_KEY
          valueFrom:
            secretKeyRef:
              name: lightning-extractor-secrets
              key: openrouter-api-key
        - name: REDIS_PASSWORD
          valueFrom:
            secretKeyRef:
              name: lightning-extractor-secrets
              key: redis-password
        - name: REDIS_URL
          value: "redis://:$(REDIS_PASSWORD)@redis-service:6379"
        - name: CHROMA_HOST
          value: "chromadb-service"
        - name: LOG_LEVEL
          value: "INFO"
        - name: ENABLE_METRICS
          value: "true"
        volumeMounts:
        - name: config-volume
          mountPath: /app/config.yaml
          subPath: config.yaml
        - name: data-volume
          mountPath: /app/data
        resources:
          requests:
            memory: "1Gi"
            cpu: "500m"
          limits:
            memory: "2Gi"
            cpu: "1000m"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
          timeoutSeconds: 5
          failureThreshold: 3
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
          timeoutSeconds: 3
          failureThreshold: 3
      volumes:
      - name: config-volume
        configMap:
          name: lightning-extractor-config
      - name: data-volume
        persistentVolumeClaim:
          claimName: lightning-extractor-data
      imagePullSecrets:
      - name: registry-secret
```

### Services

```yaml
# k8s/service.yaml
apiVersion: v1
kind: Service
metadata:
  name: lightning-extractor-service
  namespace: lightning-extractor
  labels:
    app: lightning-extractor
spec:
  selector:
    app: lightning-extractor
  ports:
  - name: http
    port: 80
    targetPort: 8000
    protocol: TCP
  - name: metrics
    port: 9090
    targetPort: 9090
    protocol: TCP
  type: ClusterIP

---
# k8s/redis-service.yaml
apiVersion: v1
kind: Service
metadata:
  name: redis-service
  namespace: lightning-extractor
spec:
  selector:
    app: redis
  ports:
  - port: 6379
    targetPort: 6379
  type: ClusterIP

---
# k8s/chromadb-service.yaml
apiVersion: v1
kind: Service
metadata:
  name: chromadb-service
  namespace: lightning-extractor
spec:
  selector:
    app: chromadb
  ports:
  - port: 8000
    targetPort: 8000
  type: ClusterIP
```

### Ingress

```yaml
# k8s/ingress.yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: lightning-extractor-ingress
  namespace: lightning-extractor
  annotations:
    kubernetes.io/ingress.class: nginx
    cert-manager.io/cluster-issuer: letsencrypt-prod
    nginx.ingress.kubernetes.io/rate-limit: "100"
    nginx.ingress.kubernetes.io/rate-limit-window: "1m"
    nginx.ingress.kubernetes.io/proxy-body-size: "100m"
    nginx.ingress.kubernetes.io/proxy-read-timeout: "300"
spec:
  tls:
  - hosts:
    - api.your-domain.com
    secretName: lightning-extractor-tls
  rules:
  - host: api.your-domain.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: lightning-extractor-service
            port:
              number: 80
```

### Horizontal Pod Autoscaler

```yaml
# k8s/hpa.yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: lightning-extractor-hpa
  namespace: lightning-extractor
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: lightning-extractor
  minReplicas: 3
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
  behavior:
    scaleDown:
      stabilizationWindowSeconds: 300
      policies:
      - type: Percent
        value: 10
        periodSeconds: 60
    scaleUp:
      stabilizationWindowSeconds: 60
      policies:
      - type: Percent
        value: 50
        periodSeconds: 60
```

### Persistent Volumes

```yaml
# k8s/pvc.yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: lightning-extractor-data
  namespace: lightning-extractor
spec:
  accessModes:
    - ReadWriteMany
  resources:
    requests:
      storage: 10Gi
  storageClassName: fast-ssd

---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: redis-data
  namespace: lightning-extractor
spec:
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: 5Gi
  storageClassName: fast-ssd

---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: chromadb-data
  namespace: lightning-extractor
spec:
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: 20Gi
  storageClassName: fast-ssd
```

## Cloud Platform Deployments

### AWS ECS Deployment

```json
{
  "family": "lightning-extractor",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "2048",
  "memory": "4096",
  "executionRoleArn": "arn:aws:iam::ACCOUNT:role/ecsTaskExecutionRole",
  "taskRoleArn": "arn:aws:iam::ACCOUNT:role/lightningExtractorTaskRole",
  "containerDefinitions": [
    {
      "name": "lightning-extractor",
      "image": "ACCOUNT.dkr.ecr.REGION.amazonaws.com/lightning-extractor:latest",
      "portMappings": [
        {
          "containerPort": 8000,
          "protocol": "tcp"
        }
      ],
      "environment": [
        {
          "name": "REDIS_URL",
          "value": "redis://elasticache-cluster.cache.amazonaws.com:6379"
        },
        {
          "name": "LOG_LEVEL",
          "value": "INFO"
        }
      ],
      "secrets": [
        {
          "name": "OPENROUTER_API_KEY",
          "valueFrom": "arn:aws:secretsmanager:REGION:ACCOUNT:secret:openrouter-api-key"
        }
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/lightning-extractor",
          "awslogs-region": "us-west-2",
          "awslogs-stream-prefix": "ecs"
        }
      },
      "healthCheck": {
        "command": ["CMD-SHELL", "curl -f http://localhost:8000/health || exit 1"],
        "interval": 30,
        "timeout": 5,
        "retries": 3,
        "startPeriod": 60
      }
    }
  ]
}
```

### AWS ECS Service

```json
{
  "serviceName": "lightning-extractor",
  "cluster": "production-cluster",
  "taskDefinition": "lightning-extractor:1",
  "desiredCount": 3,
  "launchType": "FARGATE",
  "networkConfiguration": {
    "awsvpcConfiguration": {
      "subnets": [
        "subnet-12345678",
        "subnet-87654321"
      ],
      "securityGroups": [
        "sg-12345678"
      ],
      "assignPublicIp": "DISABLED"
    }
  },
  "loadBalancers": [
    {
      "targetGroupArn": "arn:aws:elasticloadbalancing:REGION:ACCOUNT:targetgroup/lightning-extractor/1234567890123456",
      "containerName": "lightning-extractor",
      "containerPort": 8000
    }
  ],
  "serviceRegistries": [
    {
      "registryArn": "arn:aws:servicediscovery:REGION:ACCOUNT:service/srv-12345678"
    }
  ]
}
```

### Google Cloud Run Deployment

```yaml
# cloudrun.yaml
apiVersion: serving.knative.dev/v1
kind: Service
metadata:
  name: lightning-extractor
  annotations:
    run.googleapis.com/ingress: all
    run.googleapis.com/execution-environment: gen2
spec:
  template:
    metadata:
      annotations:
        autoscaling.knative.dev/maxScale: "10"
        autoscaling.knative.dev/minScale: "1"
        run.googleapis.com/cpu-throttling: "false"
        run.googleapis.com/memory: "2Gi"
        run.googleapis.com/cpu: "2"
    spec:
      containerConcurrency: 10
      timeoutSeconds: 300
      containers:
      - image: gcr.io/PROJECT-ID/lightning-extractor:latest
        ports:
        - containerPort: 8000
        env:
        - name: OPENROUTER_API_KEY
          valueFrom:
            secretKeyRef:
              name: openrouter-api-key
              key: key
        - name: REDIS_URL
          value: "redis://redis-instance:6379"
        resources:
          limits:
            memory: "2Gi"
            cpu: "2"
```

### Azure Container Instances

```yaml
# azure-container-group.yaml
apiVersion: 2021-03-01
location: eastus
name: lightning-extractor-group
properties:
  containers:
  - name: lightning-extractor
    properties:
      image: your-registry.azurecr.io/lightning-extractor:latest
      resources:
        requests:
          cpu: 2
          memoryInGb: 4
      ports:
      - port: 8000
        protocol: TCP
      environmentVariables:
      - name: REDIS_URL
        value: redis://redis-cache.redis.cache.windows.net:6380
      - name: LOG_LEVEL
        value: INFO
      - name: OPENROUTER_API_KEY
        secureValue: your-api-key-here
  osType: Linux
  restartPolicy: Always
  ipAddress:
    type: Public
    ports:
    - protocol: TCP
      port: 8000
    dnsNameLabel: lightning-extractor
tags:
  environment: production
  application: lightning-extractor
```

## Production Considerations

### High Availability Setup

```yaml
# Multi-region deployment example
regions:
  primary:
    region: us-west-2
    replicas: 5
    resources:
      cpu: "1000m"
      memory: "2Gi"
  
  secondary:
    region: us-east-1
    replicas: 3
    resources:
      cpu: "1000m"
      memory: "2Gi"

load_balancer:
  type: global
  health_check:
    path: /health
    interval: 30s
    timeout: 5s
  
  failover:
    enabled: true
    threshold: 50%  # Failover when 50% of primary region is down
```

### Database and Cache Clustering

```yaml
# Redis Cluster Configuration
redis_cluster:
  nodes: 6
  replicas: 1
  memory_per_node: "1Gi"
  persistence: true
  backup_schedule: "0 2 * * *"

# ChromaDB Scaling
chromadb:
  replicas: 3
  storage_per_replica: "50Gi"
  backup_enabled: true
  backup_retention: "30d"
```

### Security Hardening

```yaml
# Security configuration
security:
  network_policies:
    enabled: true
    ingress_rules:
      - from_namespaces: ["ingress-nginx"]
        to_ports: [8000]
      - from_namespaces: ["monitoring"]
        to_ports: [9090]
  
  pod_security:
    run_as_non_root: true
    read_only_root_filesystem: true
    drop_capabilities: ["ALL"]
    add_capabilities: ["NET_BIND_SERVICE"]
  
  secrets_management:
    provider: "vault"  # or "aws-secrets-manager", "azure-key-vault"
    rotation_enabled: true
    rotation_interval: "30d"
```

## Monitoring and Observability

### Prometheus Configuration

```yaml
# prometheus.yml
global:
  scrape_interval: 15s
  evaluation_interval: 15s

rule_files:
  - "lightning_extractor_rules.yml"

scrape_configs:
  - job_name: 'lightning-extractor'
    static_configs:
      - targets: ['lightning-extractor:9090']
    metrics_path: /metrics
    scrape_interval: 15s

  - job_name: 'redis'
    static_configs:
      - targets: ['redis:6379']

  - job_name: 'chromadb'
    static_configs:
      - targets: ['chromadb:8000']

alerting:
  alertmanagers:
    - static_configs:
        - targets:
          - alertmanager:9093
```

### Grafana Dashboard

```json
{
  "dashboard": {
    "title": "Lightning Data Extractor",
    "panels": [
      {
        "title": "Request Rate",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(extraction_requests_total[5m])",
            "legendFormat": "Requests/sec"
          }
        ]
      },
      {
        "title": "Response Time",
        "type": "graph",
        "targets": [
          {
            "expr": "histogram_quantile(0.95, rate(extraction_duration_seconds_bucket[5m]))",
            "legendFormat": "95th percentile"
          }
        ]
      },
      {
        "title": "Error Rate",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(extraction_errors_total[5m])",
            "legendFormat": "Errors/sec"
          }
        ]
      }
    ]
  }
}
```

### Alerting Rules

```yaml
# lightning_extractor_rules.yml
groups:
  - name: lightning_extractor
    rules:
      - alert: HighErrorRate
        expr: rate(extraction_errors_total[5m]) > 0.1
        for: 2m
        labels:
          severity: warning
        annotations:
          summary: "High error rate detected"
          description: "Error rate is {{ $value }} errors per second"

      - alert: HighResponseTime
        expr: histogram_quantile(0.95, rate(extraction_duration_seconds_bucket[5m])) > 30
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High response time detected"
          description: "95th percentile response time is {{ $value }} seconds"

      - alert: ServiceDown
        expr: up{job="lightning-extractor"} == 0
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "Lightning Data Extractor is down"
          description: "Service has been down for more than 1 minute"
```

## Scaling Strategies

### Horizontal Scaling

```yaml
# Auto-scaling configuration
autoscaling:
  horizontal:
    min_replicas: 3
    max_replicas: 20
    metrics:
      - type: cpu
        target: 70%
      - type: memory
        target: 80%
      - type: custom
        metric: requests_per_second
        target: 100

  vertical:
    enabled: true
    min_cpu: "500m"
    max_cpu: "2000m"
    min_memory: "1Gi"
    max_memory: "4Gi"
```

### Load Testing

```bash
# Load testing with k6
k6 run --vus 100 --duration 5m load-test.js

# Artillery load test
artillery run artillery-config.yml

# Locust load test
locust -f locustfile.py --host=https://api.your-domain.com
```

### Performance Optimization

```yaml
# Performance tuning
performance:
  jvm_options: "-Xmx2g -Xms1g -XX:+UseG1GC"
  worker_processes: 4
  worker_connections: 1024
  keepalive_timeout: 65
  
  caching:
    levels: ["l1", "l2", "cdn"]
    ttl:
      l1: 300    # 5 minutes
      l2: 3600   # 1 hour
      cdn: 86400 # 24 hours
```

## Security Best Practices

### Network Security

```yaml
# Network policies
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: lightning-extractor-netpol
spec:
  podSelector:
    matchLabels:
      app: lightning-extractor
  policyTypes:
  - Ingress
  - Egress
  ingress:
  - from:
    - namespaceSelector:
        matchLabels:
          name: ingress-nginx
    ports:
    - protocol: TCP
      port: 8000
  egress:
  - to:
    - namespaceSelector:
        matchLabels:
          name: kube-system
    ports:
    - protocol: TCP
      port: 53
    - protocol: UDP
      port: 53
```

### Secret Management

```bash
# Using Kubernetes secrets
kubectl create secret generic lightning-extractor-secrets \
  --from-literal=openrouter-api-key=your-key-here \
  --from-literal=redis-password=your-password-here

# Using Helm with external secrets
helm install lightning-extractor ./helm-chart \
  --set secrets.external=true \
  --set secrets.provider=vault
```

### Image Security

```dockerfile
# Security-hardened Dockerfile
FROM python:3.11-slim

# Install security updates
RUN apt-get update && apt-get upgrade -y && \
    apt-get install -y --no-install-recommends \
    curl && \
    rm -rf /var/lib/apt/lists/*

# Create non-root user
RUN groupadd -r appuser && useradd -r -g appuser appuser

# Set up application
WORKDIR /app
COPY --chown=appuser:appuser . .
RUN pip install --no-cache-dir -e .

# Security settings
USER appuser
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8000/health || exit 1

CMD ["uvicorn", "src.lightning_extractor.api.app:app", "--host", "0.0.0.0", "--port", "8000"]
```

## Troubleshooting

### Common Issues

1. **Pod Startup Issues**
   ```bash
   # Check pod status
   kubectl get pods -n lightning-extractor
   
   # Check pod logs
   kubectl logs -f deployment/lightning-extractor -n lightning-extractor
   
   # Describe pod for events
   kubectl describe pod <pod-name> -n lightning-extractor
   ```

2. **Service Discovery Issues**
   ```bash
   # Test service connectivity
   kubectl run test-pod --image=busybox -it --rm -- /bin/sh
   nslookup lightning-extractor-service.lightning-extractor.svc.cluster.local
   ```

3. **Performance Issues**
   ```bash
   # Check resource usage
   kubectl top pods -n lightning-extractor
   
   # Check HPA status
   kubectl get hpa -n lightning-extractor
   ```

### Debugging Commands

```bash
# Port forward for local debugging
kubectl port-forward svc/lightning-extractor-service 8000:80 -n lightning-extractor

# Execute into running container
kubectl exec -it deployment/lightning-extractor -n lightning-extractor -- /bin/bash

# Check configuration
kubectl get configmap lightning-extractor-config -o yaml -n lightning-extractor

# Check secrets
kubectl get secret lightning-extractor-secrets -o yaml -n lightning-extractor
```

### Log Analysis

```bash
# Centralized logging with ELK stack
# View logs in Kibana
GET /lightning-extractor-*/_search
{
  "query": {
    "bool": {
      "must": [
        {"range": {"@timestamp": {"gte": "now-1h"}}},
        {"term": {"level": "ERROR"}}
      ]
    }
  }
}

# Prometheus queries for debugging
# High memory usage
process_resident_memory_bytes{job="lightning-extractor"} / 1024 / 1024

# Request rate
rate(extraction_requests_total[5m])

# Error rate by status code
rate(extraction_errors_total[5m]) by (status_code)
```

This deployment guide provides comprehensive coverage of deploying the Lightning Data Extractor across various environments and platforms, with emphasis on production-ready configurations, security, monitoring, and troubleshooting.