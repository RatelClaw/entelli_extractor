"""Base class for observable agents with automatic tracing and metrics."""

import time
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
from contextlib import asynccontextmanager

from .logger import get_logger, set_request_context, agent_name_var
from .tracer import get_tracer, set_span_error
from .metrics import (
    observe_agent_execution,
    increment_agent_success,
    increment_agent_failure,
    increment_error_counter,
)


class ObservableAgent(ABC):
    """
    Base class for agents with built-in observability.

    This class provides automatic:
    - Structured logging with request_id and agent_name
    - Distributed tracing with OpenTelemetry
    - Prometheus metrics for execution time and success/failure rates
    """

    def __init__(self, agent_name: str):
        """
        Initialize the observable agent.

        Args:
            agent_name: Unique name for this agent
        """
        self.agent_name = agent_name
        self.logger = get_logger(f"agent.{agent_name}")
        self.tracer = get_tracer(f"agent.{agent_name}")

    @abstractmethod
    async def _execute(self, *args: Any, **kwargs: Any) -> Any:
        """
        Execute the agent's core logic.

        This method must be implemented by subclasses.

        Args:
            *args: Positional arguments
            **kwargs: Keyword arguments

        Returns:
            Agent execution result
        """
        pass

    async def execute(
        self, request_id: Optional[str] = None, *args: Any, **kwargs: Any
    ) -> Any:
        """
        Execute the agent with observability instrumentation.

        This method wraps the agent's _execute method with:
        - Logging context
        - Distributed tracing
        - Metrics collection
        - Error handling

        Args:
            request_id: Optional request identifier for correlation
            *args: Positional arguments passed to _execute
            **kwargs: Keyword arguments passed to _execute

        Returns:
            Result from _execute

        Raises:
            Exception: Any exception raised by _execute is re-raised after recording
        """
        # Set logging context
        if request_id:
            set_request_context(request_id, self.agent_name)
        else:
            agent_name_var.set(self.agent_name)

        # Start tracing span
        with self.tracer.start_as_current_span(
            f"agent.{self.agent_name}.execute"
        ) as span:
            # Add span attributes
            if request_id:
                span.set_attribute("request_id", request_id)
            span.set_attribute("agent_name", self.agent_name)

            start_time = time.time()
            status = "success"

            try:
                self.logger.info(
                    f"Agent {self.agent_name} starting execution",
                    extra={"event": "agent_start"},
                )

                # Execute agent logic
                result = await self._execute(*args, **kwargs)

                # Record success
                increment_agent_success(self.agent_name)

                self.logger.info(
                    f"Agent {self.agent_name} completed successfully",
                    extra={"event": "agent_complete"},
                )

                return result

            except Exception as error:
                status = "failure"

                # Record error in span
                set_span_error(span, error)

                # Record metrics
                increment_agent_failure(self.agent_name)
                increment_error_counter(
                    error_type=type(error).__name__, agent_name=self.agent_name
                )

                # Log error
                self.logger.error(
                    f"Agent {self.agent_name} failed: {str(error)}",
                    extra={"event": "agent_error", "error_type": type(error).__name__},
                    exc_info=True,
                )

                # Re-raise the exception
                raise

            finally:
                # Record execution time
                duration = time.time() - start_time
                observe_agent_execution(self.agent_name, duration, status)

                span.set_attribute("duration_seconds", duration)
                span.set_attribute("status", status)

    @asynccontextmanager
    async def trace_operation(self, operation_name: str):
        """
        Context manager for tracing sub-operations within an agent.

        Args:
            operation_name: Name of the operation to trace

        Yields:
            The span for the operation
        """
        with self.tracer.start_as_current_span(
            f"agent.{self.agent_name}.{operation_name}"
        ) as span:
            start_time = time.time()
            try:
                self.logger.debug(
                    f"Starting operation: {operation_name}",
                    extra={"operation": operation_name},
                )
                yield span
            except Exception as error:
                set_span_error(span, error)
                self.logger.error(
                    f"Operation {operation_name} failed: {str(error)}",
                    extra={"operation": operation_name, "error": str(error)},
                )
                raise
            finally:
                duration = time.time() - start_time
                span.set_attribute("duration_seconds", duration)
                self.logger.debug(
                    f"Completed operation: {operation_name}",
                    extra={"operation": operation_name, "duration": duration},
                )

    def log_metric(self, metric_name: str, value: float, **labels: str) -> None:
        """
        Log a custom metric value.

        Args:
            metric_name: Name of the metric
            value: Metric value
            **labels: Additional labels for the metric
        """
        self.logger.info(
            f"Metric: {metric_name}={value}",
            extra={"metric_name": metric_name, "metric_value": value, **labels},
        )
