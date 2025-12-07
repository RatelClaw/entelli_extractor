"""
Demo script showing observability features in action.

This script demonstrates:
1. Structured logging with request_id and agent_name
2. Distributed tracing with OpenTelemetry
3. Prometheus metrics collection
4. ObservableAgent base class usage
"""

import asyncio
from multi_agent_extractor.observability import (
    configure_logging,
    configure_tracing,
    configure_metrics,
    ObservableAgent,
    get_logger,
)


class DemoAgent(ObservableAgent):
    """Example agent demonstrating observability features."""

    async def _execute(self, task: str, duration: float = 0.5) -> str:
        """
        Execute a demo task with tracing.

        Args:
            task: Task description
            duration: Simulated task duration

        Returns:
            Task result
        """
        self.logger.info(f"Processing task: {task}")

        # Trace a sub-operation
        async with self.trace_operation("data_processing"):
            await asyncio.sleep(duration)
            self.logger.debug("Data processing complete")

        # Log a custom metric
        self.log_metric("items_processed", 42.0, task_type=task)

        return f"Completed: {task}"


async def main():
    """Run the observability demo."""
    # Configure observability
    configure_logging(log_level="INFO")
    configure_tracing(service_name="demo-service", enable_console_export=True)
    configure_metrics()

    logger = get_logger(__name__)
    logger.info("Starting observability demo")

    # Create and execute agent
    agent = DemoAgent("demo-agent")

    try:
        result = await agent.execute(
            request_id="demo-req-001", task="data_extraction", duration=0.3
        )
        logger.info(f"Agent result: {result}")

        # Simulate another task
        result = await agent.execute(
            request_id="demo-req-002", task="data_validation", duration=0.2
        )
        logger.info(f"Agent result: {result}")

    except Exception as e:
        logger.error(f"Demo failed: {e}", exc_info=True)

    logger.info("Observability demo complete")

    # Export metrics
    from multi_agent_extractor.observability.metrics import get_metrics

    metrics = get_metrics()
    print("\n=== Prometheus Metrics ===")
    print(metrics.decode("utf-8"))


if __name__ == "__main__":
    asyncio.run(main())
