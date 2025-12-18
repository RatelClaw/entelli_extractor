"""
Prometheus metrics collection and management.

Provides comprehensive metrics for system performance, LLM usage,
cache hit rates, and custom business metrics.
"""

import time
from typing import Dict, Any, Optional, List
from contextlib import contextmanager
from functools import wraps

from prometheus_client import (
    Counter, Histogram, Gauge, Summary, Info,
    CollectorRegistry, generate_latest, CONTENT_TYPE_LATEST,
    start_http_server
)


class MetricsManager:
    """Manages Prometheus metrics collection and export."""
    
    def __init__(self, registry: Optional[CollectorRegistry] = None):
        self.registry = registry or CollectorRegistry()
        self._initialize_metrics()
    
    def _initialize_metrics(self) -> None:
        """Initialize all system metrics."""
        
        # Request metrics
        self.request_count = Counter(
            'lightning_extractor_requests_total',
            'Total number of extraction requests',
            ['method', 'endpoint', 'status_code'],
            registry=self.registry
        )
        
        self.request_duration = Histogram(
            'lightning_extractor_request_duration_seconds',
            'Request processing duration in seconds',
            ['method', 'endpoint'],
            buckets=[0.1, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0, 120.0, 300.0],
            registry=self.registry
        )
        
        # Processing metrics
        self.extraction_duration = Histogram(
            'lightning_extractor_extraction_duration_seconds',
            'Data extraction processing duration',
            ['intent', 'sector', 'source_type'],
            buckets=[0.1, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0, 120.0, 300.0],
            registry=self.registry
        )
        
        self.parallel_tasks = Gauge(
            'lightning_extractor_parallel_tasks_active',
            'Number of active parallel processing tasks',
            registry=self.registry
        )
        
        self.queue_size = Gauge(
            'lightning_extractor_queue_size',
            'Number of requests in processing queue',
            registry=self.registry
        )
        
        # LLM and OpenRouter metrics
        self.llm_requests = Counter(
            'lightning_extractor_llm_requests_total',
            'Total LLM API requests',
            ['provider', 'model', 'operation_type'],
            registry=self.registry
        )
        
        self.llm_duration = Histogram(
            'lightning_extractor_llm_duration_seconds',
            'LLM API request duration',
            ['provider', 'model', 'operation_type'],
            buckets=[0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 20.0, 30.0],
            registry=self.registry
        )
        
        self.llm_tokens = Counter(
            'lightning_extractor_llm_tokens_total',
            'Total tokens processed by LLM',
            ['provider', 'model', 'token_type'],  # token_type: input, output
            registry=self.registry
        )
        
        self.llm_cost = Counter(
            'lightning_extractor_llm_cost_total',
            'Total LLM API costs in USD',
            ['provider', 'model'],
            registry=self.registry
        )
        
        self.llm_errors = Counter(
            'lightning_extractor_llm_errors_total',
            'Total LLM API errors',
            ['provider', 'model', 'error_type'],
            registry=self.registry
        )
        
        # Cache metrics
        self.cache_operations = Counter(
            'lightning_extractor_cache_operations_total',
            'Total cache operations',
            ['operation', 'cache_type', 'result'],  # operation: get, set, delete; result: hit, miss, success, error
            registry=self.registry
        )
        
        self.cache_hit_rate = Gauge(
            'lightning_extractor_cache_hit_rate',
            'Cache hit rate percentage',
            ['cache_type'],
            registry=self.registry
        )
        
        self.cache_size = Gauge(
            'lightning_extractor_cache_size_bytes',
            'Cache size in bytes',
            ['cache_type'],
            registry=self.registry
        )
        
        # Data processing metrics
        self.documents_processed = Counter(
            'lightning_extractor_documents_processed_total',
            'Total documents processed',
            ['document_type', 'processing_method'],  # processing_method: direct, rag
            registry=self.registry
        )
        
        self.document_size = Histogram(
            'lightning_extractor_document_size_bytes',
            'Document size in bytes',
            ['document_type'],
            buckets=[1024, 10240, 102400, 1048576, 10485760, 104857600],  # 1KB to 100MB
            registry=self.registry
        )
        
        self.queries_executed = Counter(
            'lightning_extractor_queries_executed_total',
            'Total database queries executed',
            ['query_type', 'status'],
            registry=self.registry
        )
        
        self.query_duration = Histogram(
            'lightning_extractor_query_duration_seconds',
            'Database query execution duration',
            ['query_type'],
            buckets=[0.01, 0.05, 0.1, 0.5, 1.0, 2.0, 5.0, 10.0],
            registry=self.registry
        )
        
        # Error metrics
        self.errors_total = Counter(
            'lightning_extractor_errors_total',
            'Total system errors',
            ['component', 'error_type', 'severity'],
            registry=self.registry
        )
        
        self.circuit_breaker_state = Gauge(
            'lightning_extractor_circuit_breaker_state',
            'Circuit breaker state (0=closed, 1=open, 2=half_open)',
            ['service'],
            registry=self.registry
        )
        
        # Performance thresholds
        self.performance_threshold_violations = Counter(
            'lightning_extractor_performance_threshold_violations_total',
            'Performance threshold violations',
            ['metric_name', 'threshold_type'],
            registry=self.registry
        )
        
        # System resource metrics
        self.memory_usage = Gauge(
            'lightning_extractor_memory_usage_bytes',
            'Memory usage in bytes',
            ['memory_type'],  # heap, rss, vms
            registry=self.registry
        )
        
        self.cpu_usage = Gauge(
            'lightning_extractor_cpu_usage_percent',
            'CPU usage percentage',
            registry=self.registry
        )
        
        # Business metrics
        self.extraction_quality_score = Histogram(
            'lightning_extractor_quality_score',
            'Extraction quality score',
            ['intent', 'sector'],
            buckets=[0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0],
            registry=self.registry
        )
        
        self.confidence_score = Histogram(
            'lightning_extractor_confidence_score',
            'Extraction confidence score',
            ['intent', 'sector', 'source_type'],
            buckets=[0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0],
            registry=self.registry
        )
    
    def record_request(
        self,
        method: str,
        endpoint: str,
        status_code: int,
        duration: float
    ) -> None:
        """Record HTTP request metrics."""
        self.request_count.labels(
            method=method,
            endpoint=endpoint,
            status_code=str(status_code)
        ).inc()
        
        self.request_duration.labels(
            method=method,
            endpoint=endpoint
        ).observe(duration)
    
    def record_extraction(
        self,
        intent: str,
        sector: str,
        source_type: str,
        duration: float,
        quality_score: Optional[float] = None
    ) -> None:
        """Record extraction processing metrics."""
        self.extraction_duration.labels(
            intent=intent,
            sector=sector,
            source_type=source_type
        ).observe(duration)
        
        if quality_score is not None:
            self.extraction_quality_score.labels(
                intent=intent,
                sector=sector
            ).observe(quality_score)
    
    def record_llm_request(
        self,
        provider: str,
        model: str,
        operation_type: str,
        duration: float,
        input_tokens: int = 0,
        output_tokens: int = 0,
        cost: float = 0.0,
        error_type: Optional[str] = None
    ) -> None:
        """Record LLM API request metrics."""
        self.llm_requests.labels(
            provider=provider,
            model=model,
            operation_type=operation_type
        ).inc()
        
        self.llm_duration.labels(
            provider=provider,
            model=model,
            operation_type=operation_type
        ).observe(duration)
        
        if input_tokens > 0:
            self.llm_tokens.labels(
                provider=provider,
                model=model,
                token_type="input"
            ).inc(input_tokens)
        
        if output_tokens > 0:
            self.llm_tokens.labels(
                provider=provider,
                model=model,
                token_type="output"
            ).inc(output_tokens)
        
        if cost > 0:
            self.llm_cost.labels(
                provider=provider,
                model=model
            ).inc(cost)
        
        if error_type:
            self.llm_errors.labels(
                provider=provider,
                model=model,
                error_type=error_type
            ).inc()
    
    def record_cache_operation(
        self,
        operation: str,
        cache_type: str,
        result: str,
        hit_rate: Optional[float] = None,
        cache_size: Optional[int] = None
    ) -> None:
        """Record cache operation metrics."""
        self.cache_operations.labels(
            operation=operation,
            cache_type=cache_type,
            result=result
        ).inc()
        
        if hit_rate is not None:
            self.cache_hit_rate.labels(cache_type=cache_type).set(hit_rate)
        
        if cache_size is not None:
            self.cache_size.labels(cache_type=cache_type).set(cache_size)
    
    def record_document_processing(
        self,
        document_type: str,
        processing_method: str,
        document_size: int,
        confidence_score: Optional[float] = None,
        intent: Optional[str] = None,
        sector: Optional[str] = None
    ) -> None:
        """Record document processing metrics."""
        self.documents_processed.labels(
            document_type=document_type,
            processing_method=processing_method
        ).inc()
        
        self.document_size.labels(document_type=document_type).observe(document_size)
        
        if confidence_score is not None and intent and sector:
            self.confidence_score.labels(
                intent=intent,
                sector=sector,
                source_type=document_type
            ).observe(confidence_score)
    
    def record_query_execution(
        self,
        query_type: str,
        duration: float,
        status: str = "success"
    ) -> None:
        """Record database query metrics."""
        self.queries_executed.labels(
            query_type=query_type,
            status=status
        ).inc()
        
        self.query_duration.labels(query_type=query_type).observe(duration)
    
    def record_error(
        self,
        component: str,
        error_type: str,
        severity: str = "error"
    ) -> None:
        """Record system error metrics."""
        self.errors_total.labels(
            component=component,
            error_type=error_type,
            severity=severity
        ).inc()
    
    def record_performance_violation(
        self,
        metric_name: str,
        threshold_type: str
    ) -> None:
        """Record performance threshold violation."""
        self.performance_threshold_violations.labels(
            metric_name=metric_name,
            threshold_type=threshold_type
        ).inc()
    
    def update_system_metrics(
        self,
        memory_usage: Dict[str, int],
        cpu_usage: float,
        parallel_tasks: int,
        queue_size: int
    ) -> None:
        """Update system resource metrics."""
        for memory_type, usage in memory_usage.items():
            self.memory_usage.labels(memory_type=memory_type).set(usage)
        
        self.cpu_usage.set(cpu_usage)
        self.parallel_tasks.set(parallel_tasks)
        self.queue_size.set(queue_size)
    
    def update_circuit_breaker_state(self, service: str, state: int) -> None:
        """Update circuit breaker state (0=closed, 1=open, 2=half_open)."""
        self.circuit_breaker_state.labels(service=service).set(state)
    
    @contextmanager
    def time_operation(self, metric_name: str, labels: Dict[str, str]):
        """Context manager for timing operations."""
        start_time = time.time()
        try:
            yield
        finally:
            duration = time.time() - start_time
            if hasattr(self, metric_name):
                metric = getattr(self, metric_name)
                metric.labels(**labels).observe(duration)
    
    def get_metrics(self) -> str:
        """Get metrics in Prometheus format."""
        return generate_latest(self.registry).decode('utf-8')
    
    def start_metrics_server(self, port: int = 8001) -> None:
        """Start Prometheus metrics HTTP server."""
        start_http_server(port, registry=self.registry)


# Global metrics manager instance
_metrics_manager: Optional[MetricsManager] = None


def initialize_metrics(registry: Optional[CollectorRegistry] = None) -> MetricsManager:
    """Initialize global metrics manager."""
    global _metrics_manager
    _metrics_manager = MetricsManager(registry)
    return _metrics_manager


def get_metrics_manager() -> MetricsManager:
    """Get the global metrics manager instance."""
    global _metrics_manager
    if not _metrics_manager:
        # Auto-initialize with defaults
        _metrics_manager = MetricsManager()
    return _metrics_manager


def time_function(metric_name: str, labels: Optional[Dict[str, str]] = None):
    """Decorator for timing function execution."""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            metrics = get_metrics_manager()
            func_labels = labels or {}
            func_labels.update({
                'function': func.__name__,
                'module': func.__module__
            })
            
            with metrics.time_operation(metric_name, func_labels):
                return func(*args, **kwargs)
        return wrapper
    return decorator


def time_async_function(metric_name: str, labels: Optional[Dict[str, str]] = None):
    """Decorator for timing async function execution."""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            metrics = get_metrics_manager()
            func_labels = labels or {}
            func_labels.update({
                'function': func.__name__,
                'module': func.__module__
            })
            
            with metrics.time_operation(metric_name, func_labels):
                return await func(*args, **kwargs)
        return wrapper
    return decorator