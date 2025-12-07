# Observability Module

This module provides comprehensive observability infrastructure for the multi-agent data extractor system, including structured logging, distributed tracing, and metrics collection.

## Features

### 1. Structured Logging

Structured JSON logging with automatic context propagation:

```python
from multi_agent_extractor.observability import configure_logging, get_logger, set_request_context

# Configure logging
configure_logging(log_level="INFO")

# Get a logger
logger = get_logger(__name__)

# Set request context (automatically added to all logs)
set_request_context(request_id="req-123", agent_name="my-agent")

# Log messages
logger.info("Processing started", extra={"items": 10})
```

Log output format:
```json
{
  "timestamp": "2024-12-01T10:30:45.123456Z",
  "level": "INFO",
  "logger": "my_module",
  "message": "Processing started",
  "request_id": "req-123",
  "agent_name": "my-agent",
  "items": 10
}
```

### 2. Distributed Tracing

OpenTelemetry-based distributed tracing for agent workflows:

```python
from multi_agent_extractor.observability import configure_tracing, get_tracer

# Configure tracing
configure_tracing(service_name="my-service", enable_console_export=True)

# Get a tracer
tracer = get_tracer(__name__)

# Create spans
with tracer.start_as_current_span("operation-name") as span:
    span.set_attribute("key", "value")
    # Do work
```

### 3. Prometheus Metrics

Pre-configured Prometheus metrics for monitoring:

```python
from multi_agent_extractor.observability import configure_metrics
from multi_agent_extractor.observability.metrics import (
    increment_request_counter,
    observe_request_duration,
    observe_agent_execution,
    get_metrics,
)

# Configure metrics
configure_metrics()

# Record metrics
increment_request_counter(status="success")
observe_request_duration(duration=1.5, status="success")
observe_agent_execution(agent_name="my-agent", duration=0.5, status="success")

# Export metrics (for /metrics endpoint)
metrics_data = get_metrics()
```

Available metrics:
- `extraction_requests_total` - Total extraction requests by status
- `extraction_duration_seconds` - Request processing duration
- `agent_execution_seconds` - Agent execution time by agent and status
- `agent_executions_success_total` - Successful agent executions
- `agent_executions_failure_total` - Failed agent executions
- `errors_total` - Total errors by type and agent
- `active_requests` - Currently active requests

### 4. ObservableAgent Base Class

Base class that automatically instruments agents with logging, tracing, and metrics:

```python
from multi_agent_extractor.observability import ObservableAgent

class MyAgent(ObservableAgent):
    async def _execute(self, *args, **kwargs):
        """Implement your agent logic here."""
        self.logger.info("Agent executing")
        
        # Trace sub-operations
        async with self.trace_operation("sub-task"):
            # Do work
            pass
        
        # Log custom metrics
        self.log_metric("items_processed", 100)
        
        return result

# Use the agent
agent = MyAgent("my-agent")
result = await agent.execute(request_id="req-123", arg1="value1")
```

The `ObservableAgent` automatically:
- Sets up logging context with request_id and agent_name
- Creates distributed tracing spans
- Records execution time metrics
- Tracks success/failure rates
- Handles errors and records them in traces

## Configuration

### Environment Variables

- `LOG_LEVEL` - Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
- `OTEL_SERVICE_NAME` - Service name for tracing
- `OTEL_EXPORTER_OTLP_ENDPOINT` - OpenTelemetry collector endpoint

### Initialization

Initialize observability at application startup:

```python
from multi_agent_extractor.observability import (
    configure_logging,
    configure_tracing,
    configure_metrics,
)

def initialize_observability():
    configure_logging(log_level="INFO")
    configure_tracing(service_name="multi-agent-extractor")
    configure_metrics()
```

## Integration with FastAPI

Example FastAPI integration:

```python
from fastapi import FastAPI
from multi_agent_extractor.observability import configure_metrics
from multi_agent_extractor.observability.metrics import get_metrics

app = FastAPI()

# Configure metrics on startup
@app.on_event("startup")
async def startup():
    configure_metrics()

# Metrics endpoint
@app.get("/metrics")
async def metrics():
    return Response(content=get_metrics(), media_type="text/plain")
```

## Best Practices

1. **Always set request context** at the beginning of request processing
2. **Use trace_operation** for sub-operations within agents
3. **Log at appropriate levels**: DEBUG for detailed info, INFO for important events, ERROR for failures
4. **Include relevant context** in log messages using the `extra` parameter
5. **Record custom metrics** for domain-specific measurements
6. **Clean up context** after request processing (automatically handled by ObservableAgent)

## Requirements

This module satisfies the following system requirements:

- **12.1**: Structured logs with timestamps, request_id, and agent identifiers
- **12.2**: Metrics for request latency, agent performance, and extraction quality
- **12.3**: Distributed tracing across all agents for each request
- **12.4**: Agent performance metrics including success rates and processing times
