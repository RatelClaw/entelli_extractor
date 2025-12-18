"""
Tests for monitoring and observability components.

Tests the core functionality of tracing, metrics, logging,
performance monitoring, and alerting systems.
"""

import asyncio
import pytest
import time
from unittest.mock import Mock, patch

from lightning_extractor.monitoring import (
    initialize_monitoring_system,
    get_logger,
    get_metrics_manager,
    get_tracer,
    AuditEvent,
    AuditEventType,
    PerformanceThreshold,
    Severity,
    Alert,
    AlertChannel
)
from lightning_extractor.monitoring.logging import LogLevel
from lightning_extractor.monitoring.performance import ThresholdType, PerformanceMetric


class TestStructuredLogging:
    """Test structured logging functionality."""
    
    def test_logger_creation(self):
        """Test logger creation and basic functionality."""
        logger = get_logger("test.component")
        
        assert logger is not None
        assert logger.name == "test.component"
    
    def test_audit_logging(self):
        """Test audit event logging."""
        logger = get_logger("test.audit")
        
        event = AuditEvent(
            event_type=AuditEventType.DATA_ACCESS,
            event_id="test_event_123",
            timestamp="2024-01-01T00:00:00Z",
            request_id="req_123",
            user_id="user_456",
            component="test_component",
            action="read_data",
            resource="test_table",
            result="success",
            details={"rows": 100}
        )
        
        # Should not raise exception
        logger.audit(event)
    
    def test_extraction_logging(self):
        """Test extraction-specific logging methods."""
        logger = get_logger("test.extraction")
        
        # Test extraction start logging
        logger.log_extraction_start(
            request_id="req_123",
            intent="persona",
            sector="finance",
            data_sources=["table1", "doc1.pdf"],
            user_id="user_456"
        )
        
        # Test extraction completion logging
        logger.log_extraction_complete(
            request_id="req_123",
            duration_seconds=5.5,
            fields_extracted=10,
            quality_score=0.95,
            user_id="user_456"
        )
        
        # Should not raise exceptions
        assert True


class TestMetricsCollection:
    """Test Prometheus metrics collection."""
    
    def test_metrics_manager_initialization(self):
        """Test metrics manager initialization."""
        metrics = get_metrics_manager()
        
        assert metrics is not None
        assert hasattr(metrics, 'request_count')
        assert hasattr(metrics, 'llm_requests')
        assert hasattr(metrics, 'cache_operations')
    
    def test_request_metrics(self):
        """Test HTTP request metrics recording."""
        metrics = get_metrics_manager()
        
        # Record a request
        metrics.record_request(
            method="POST",
            endpoint="/api/v1/extract",
            status_code=200,
            duration=2.5
        )
        
        # Should not raise exception
        assert True
    
    def test_llm_metrics(self):
        """Test LLM request metrics recording."""
        metrics = get_metrics_manager()
        
        # Record LLM request
        metrics.record_llm_request(
            provider="openrouter",
            model="gpt-4",
            operation_type="generation",
            duration=1.5,
            input_tokens=100,
            output_tokens=50,
            cost=0.01
        )
        
        # Should not raise exception
        assert True
    
    def test_extraction_metrics(self):
        """Test extraction processing metrics."""
        metrics = get_metrics_manager()
        
        # Record extraction
        metrics.record_extraction(
            intent="persona",
            sector="finance",
            source_type="structured",
            duration=3.2,
            quality_score=0.88
        )
        
        # Should not raise exception
        assert True


class TestDistributedTracing:
    """Test OpenTelemetry distributed tracing."""
    
    def test_tracer_initialization(self):
        """Test tracer initialization."""
        tracer = get_tracer()
        
        assert tracer is not None
    
    def test_span_creation(self):
        """Test manual span creation."""
        tracer = get_tracer()
        
        with tracer.start_as_current_span("test_operation") as span:
            span.set_attribute("test.attribute", "test_value")
            # Simulate some work
            time.sleep(0.1)
        
        # Should complete without exception
        assert True


class TestPerformanceMonitoring:
    """Test performance monitoring and thresholds."""
    
    def test_threshold_creation(self):
        """Test performance threshold creation."""
        threshold = PerformanceThreshold(
            name="test_latency",
            threshold_type=ThresholdType.LATENCY,
            value=5.0,
            operator="gt",
            severity=Severity.WARNING,
            description="Test latency threshold"
        )
        
        assert threshold.name == "test_latency"
        assert threshold.threshold_type == ThresholdType.LATENCY
        assert threshold.value == 5.0
        assert threshold.severity == Severity.WARNING
    
    def test_threshold_violation_detection(self):
        """Test threshold violation detection."""
        from lightning_extractor.monitoring.performance import PerformanceMonitor
        
        monitor = PerformanceMonitor()
        
        # Create test threshold
        threshold = PerformanceThreshold(
            name="test_threshold",
            threshold_type=ThresholdType.LATENCY,
            value=2.0,
            operator="gt",
            severity=Severity.WARNING,
            description="Test threshold"
        )
        
        # Test metric that violates threshold
        metric = PerformanceMetric(
            name="test_metric",
            value=3.0,  # Exceeds threshold of 2.0
            timestamp=time.time()
        )
        
        # Check violation
        is_violation = monitor.check_threshold(metric, threshold)
        assert is_violation is True
        
        # Test metric that doesn't violate threshold
        metric_ok = PerformanceMetric(
            name="test_metric",
            value=1.0,  # Below threshold of 2.0
            timestamp=time.time()
        )
        
        is_violation_ok = monitor.check_threshold(metric_ok, threshold)
        assert is_violation_ok is False


class TestAlertSystem:
    """Test alert management and notifications."""
    
    def test_alert_creation(self):
        """Test alert object creation."""
        alert = Alert(
            id="test_alert_123",
            timestamp=time.time(),
            severity=Severity.WARNING,
            threshold_name="test_threshold",
            metric_name="test_metric",
            metric_value=5.0,
            threshold_value=3.0,
            message="Test alert message"
        )
        
        assert alert.id == "test_alert_123"
        assert alert.severity == Severity.WARNING
        assert alert.metric_value == 5.0
    
    @pytest.mark.asyncio
    async def test_console_notifier(self):
        """Test console alert notifier."""
        from lightning_extractor.monitoring.alerts import ConsoleNotifier
        
        notifier = ConsoleNotifier()
        
        alert = Alert(
            id="test_alert_123",
            timestamp=time.time(),
            severity=Severity.WARNING,
            threshold_name="test_threshold",
            metric_name="test_metric",
            metric_value=5.0,
            threshold_value=3.0,
            message="Test alert message"
        )
        
        # Should send successfully
        result = await notifier.send_alert(alert)
        assert result is True


@pytest.mark.asyncio
async def test_monitoring_system_initialization():
    """Test full monitoring system initialization."""
    
    # Mock settings to avoid requiring actual configuration
    with patch('lightning_extractor.monitoring.setup.get_settings') as mock_settings:
        mock_settings.return_value = Mock(
            app_name="test-app",
            app_version="0.1.0",
            environment="test",
            enable_tracing=True,
            enable_metrics=True,
            metrics_port=8001,
            jaeger_endpoint=None,
            otlp_endpoint=None,
            performance_monitoring_enabled=True,
            performance_monitoring_interval=30,
            alert_webhook_url=None,
            alert_cooldown_seconds=300
        )
        
        # Initialize monitoring system
        monitoring_system = await initialize_monitoring_system()
        
        assert monitoring_system is not None
        assert monitoring_system.initialized is True
        
        # Test system status
        status = monitoring_system.get_system_status()
        assert status["initialized"] is True
        assert status["components"]["logging"] is True
        
        # Cleanup
        await monitoring_system.shutdown()


@pytest.mark.asyncio 
async def test_integration_workflow():
    """Test integrated monitoring workflow."""
    
    # Get logger and set context
    logger = get_logger("test.integration")
    
    from lightning_extractor.monitoring.logging import set_request_context
    set_request_context(
        request_id="req_123",
        user_id="user_456",
        component_name="test_component"
    )
    
    # Get metrics manager
    metrics = get_metrics_manager()
    
    # Simulate extraction workflow
    start_time = time.time()
    
    # Log extraction start
    logger.log_extraction_start(
        request_id="req_123",
        intent="persona",
        sector="finance", 
        data_sources=["table1", "doc1.pdf"],
        user_id="user_456"
    )
    
    # Record LLM request
    metrics.record_llm_request(
        provider="openrouter",
        model="gpt-4",
        operation_type="generation",
        duration=1.2,
        input_tokens=150,
        output_tokens=75,
        cost=0.015
    )
    
    # Simulate processing time
    await asyncio.sleep(0.1)
    
    # Record extraction completion
    duration = time.time() - start_time
    logger.log_extraction_complete(
        request_id="req_123",
        duration_seconds=duration,
        fields_extracted=8,
        quality_score=0.92,
        user_id="user_456"
    )
    
    # Record final metrics
    metrics.record_extraction(
        intent="persona",
        sector="finance",
        source_type="mixed",
        duration=duration,
        quality_score=0.92
    )
    
    # Should complete without errors
    assert True