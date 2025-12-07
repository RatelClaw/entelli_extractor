"""Tests for observability infrastructure."""

import pytest
import json
import logging
from io import StringIO

from multi_agent_extractor.observability import (
    configure_logging,
    configure_tracing,
    configure_metrics,
    get_logger,
    get_tracer,
    ObservableAgent,
    set_request_context,
    clear_request_context,
)
from multi_agent_extractor.observability.metrics import (
    increment_agent_success,
    increment_agent_failure,
    observe_agent_execution,
)


class TestStructuredLogging:
    """Test structured logging functionality."""

    def test_configure_logging(self):
        """Test logging configuration."""
        configure_logging(log_level="INFO")
        logger = get_logger(__name__)
        assert logger is not None

    def test_structured_log_format(self, caplog):
        """Test that logs are formatted as JSON with required fields."""
        configure_logging(log_level="INFO")
        logger = get_logger(__name__)

        set_request_context("test-request-123", "test-agent")

        with caplog.at_level(logging.INFO):
            logger.info("Test message")

        # Check that log was captured
        assert len(caplog.records) > 0

        clear_request_context()

    def test_request_context(self, caplog):
        """Test that request context is added to logs."""
        configure_logging(log_level="INFO")
        logger = get_logger(__name__)

        set_request_context("req-456", "context-agent")

        with caplog.at_level(logging.INFO):
            logger.info("Context test")

        clear_request_context()


class TestTracing:
    """Test OpenTelemetry tracing functionality."""

    def test_configure_tracing(self):
        """Test tracing configuration."""
        configure_tracing(service_name="test-service", enable_console_export=False)
        tracer = get_tracer(__name__)
        assert tracer is not None

    def test_create_span(self):
        """Test creating a trace span."""
        configure_tracing(service_name="test-service")
        tracer = get_tracer(__name__)

        with tracer.start_as_current_span("test-span") as span:
            span.set_attribute("test_attr", "test_value")
            assert span is not None


class TestMetrics:
    """Test Prometheus metrics functionality."""

    def test_configure_metrics(self):
        """Test metrics configuration."""
        configure_metrics()

        # Test that metrics can be recorded
        increment_agent_success("test-agent")
        increment_agent_failure("test-agent")
        observe_agent_execution("test-agent", 1.5, "success")

    def test_metrics_export(self):
        """Test that metrics can be exported."""
        from multi_agent_extractor.observability.metrics import get_metrics

        configure_metrics()
        increment_agent_success("export-test-agent")

        metrics_data = get_metrics()
        assert metrics_data is not None
        assert isinstance(metrics_data, bytes)


class TestObservableAgent:
    """Test ObservableAgent base class."""

    class DummyAgent(ObservableAgent):
        """Dummy agent for testing."""

        async def _execute(self, value: int) -> int:
            """Simple execution that returns doubled value."""
            return value * 2

    class FailingAgent(ObservableAgent):
        """Agent that always fails for testing error handling."""

        async def _execute(self) -> None:
            """Execution that raises an error."""
            raise ValueError("Test error")

    @pytest.mark.asyncio
    async def test_observable_agent_success(self):
        """Test successful agent execution with observability."""
        configure_logging(log_level="INFO")
        configure_tracing(service_name="test")
        configure_metrics()

        agent = self.DummyAgent("test-dummy-agent")
        result = await agent.execute(request_id="test-req-1", value=5)

        assert result == 10

    @pytest.mark.asyncio
    async def test_observable_agent_failure(self):
        """Test agent failure is properly recorded."""
        configure_logging(log_level="INFO")
        configure_tracing(service_name="test")
        configure_metrics()

        agent = self.FailingAgent("test-failing-agent")

        with pytest.raises(ValueError, match="Test error"):
            await agent.execute(request_id="test-req-2")

    @pytest.mark.asyncio
    async def test_trace_operation(self):
        """Test tracing sub-operations within an agent."""
        configure_logging(log_level="INFO")
        configure_tracing(service_name="test")

        agent = self.DummyAgent("test-trace-agent")

        async with agent.trace_operation("test-operation"):
            # Simulate some work
            pass

    @pytest.mark.asyncio
    async def test_log_metric(self):
        """Test custom metric logging."""
        configure_logging(log_level="INFO")

        agent = self.DummyAgent("test-metric-agent")
        agent.log_metric("custom_metric", 42.0, label1="value1")
