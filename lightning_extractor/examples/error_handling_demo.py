"""
Demonstration of the Lightning Error Handler with circuit breakers and resilience.

This example shows how to use the error handling system with circuit breakers,
retry strategies, and system stability monitoring.
"""

import asyncio
import random
import time
from typing import Any

from lightning_extractor.core import (
    LightningErrorHandler,
    CircuitBreakerConfig,
    RetryConfig,
    ExponentialBackoffStrategy,
    SystemStabilityMonitor,
    StabilityConfig,
    RecoveryManager,
    RecoveryAction,
    ExtractionContext,
    ExtractionIntent,
    TargetSector,
    PerformanceRequirements,
    TransientError,
    PermanentError,
    RateLimitError,
)


class MockExternalService:
    """Mock external service for demonstration."""
    
    def __init__(self, failure_rate: float = 0.3):
        self.failure_rate = failure_rate
        self.call_count = 0
        self.consecutive_failures = 0
    
    async def unreliable_operation(self, data: str) -> str:
        """Simulate an unreliable external service call."""
        self.call_count += 1
        await asyncio.sleep(0.1)  # Simulate network delay
        
        # Simulate various failure modes
        if random.random() < self.failure_rate:
            self.consecutive_failures += 1
            
            # Different types of failures
            failure_type = random.choice([
                "network", "rate_limit", "timeout", "auth", "validation"
            ])
            
            if failure_type == "network":
                raise TransientError("Network connection failed", "NETWORK_ERROR")
            elif failure_type == "rate_limit":
                raise RateLimitError("Rate limit exceeded", "external_service", retry_after=5)
            elif failure_type == "timeout":
                raise TransientError("Request timeout", "TIMEOUT")
            elif failure_type == "auth":
                raise PermanentError("Authentication failed", "AUTH_ERROR")
            elif failure_type == "validation":
                raise PermanentError("Invalid request format", "VALIDATION_ERROR")
        
        self.consecutive_failures = 0
        return f"Processed: {data} (call #{self.call_count})"


async def demonstrate_basic_error_handling():
    """Demonstrate basic error handling with retry and circuit breaker."""
    print("\n=== Basic Error Handling Demo ===")
    
    # Create error handler
    error_handler = LightningErrorHandler()
    
    # Create mock service
    service = MockExternalService(failure_rate=0.4)
    
    # Create extraction context
    context = ExtractionContext(
        request_id="demo-001",
        intent=ExtractionIntent.PERSONA,
        sector=TargetSector.FINANCE,
        output_schema={"name": "string", "age": "integer"},
        performance_requirements=PerformanceRequirements()
    )
    
    # Configure retry and circuit breaker
    retry_config = RetryConfig(
        max_attempts=3,
        base_delay=0.5,
        max_delay=5.0,
        jitter=True
    )
    
    circuit_config = CircuitBreakerConfig(
        failure_threshold=3,
        recovery_timeout=10.0,
        success_threshold=2
    )
    
    # Test multiple operations
    for i in range(10):
        try:
            result = await error_handler.execute_with_resilience(
                service.unreliable_operation,
                context,
                f"data-{i}",
                operation_name="external_service_call",
                service_name="mock_service",
                retry_config=retry_config,
                circuit_config=circuit_config
            )
            print(f"✓ Operation {i}: {result}")
            
        except Exception as e:
            print(f"✗ Operation {i} failed: {e}")
        
        # Small delay between operations
        await asyncio.sleep(0.2)
    
    # Print statistics
    stats = error_handler.get_error_handler_stats()
    print(f"\nError Handler Stats: {stats}")
    
    cb_stats = error_handler.get_circuit_breaker_stats()
    print(f"Circuit Breaker Stats: {cb_stats}")


async def demonstrate_graceful_degradation():
    """Demonstrate graceful degradation with fallback operations."""
    print("\n=== Graceful Degradation Demo ===")
    
    error_handler = LightningErrorHandler()
    
    # Primary service (unreliable)
    primary_service = MockExternalService(failure_rate=0.8)
    
    # Fallback service (more reliable)
    fallback_service = MockExternalService(failure_rate=0.2)
    
    context = ExtractionContext(
        request_id="demo-002",
        intent=ExtractionIntent.KNOWLEDGE_GRAPH,
        sector=TargetSector.HEALTHCARE,
        output_schema={"entities": "list", "relationships": "list"},
        performance_requirements=PerformanceRequirements()
    )
    
    # Test graceful degradation
    for i in range(5):
        result = await error_handler.execute_with_graceful_degradation(
            primary_service.unreliable_operation,
            fallback_service.unreliable_operation,
            context,
            f"entity-{i}",
            f"data-{i}",
            operation_name="entity_extraction"
        )
        
        print(f"Field '{result.field_name}': "
              f"data={result.data}, confidence={result.confidence:.2f}, "
              f"source={result.source}")


async def demonstrate_system_stability_monitoring():
    """Demonstrate system stability monitoring and recovery."""
    print("\n=== System Stability Monitoring Demo ===")
    
    # Configure stability monitoring
    stability_config = StabilityConfig(
        healthy_error_rate=0.05,
        degraded_error_rate=0.15,
        critical_error_rate=0.30,
        monitoring_window_seconds=30,
        health_check_interval=2
    )
    
    # Create stability monitor
    stability_monitor = SystemStabilityMonitor(stability_config)
    
    # Create error handler
    error_handler = LightningErrorHandler()
    
    # Create recovery manager
    recovery_manager = RecoveryManager(
        stability_monitor,
        error_handler.circuit_breakers
    )
    
    # Register custom recovery handler
    async def custom_cache_clear():
        print("🔧 Custom cache clearing executed")
    
    recovery_manager.register_recovery_handler(
        RecoveryAction.CLEAR_CACHES,
        custom_cache_clear
    )
    
    # Start monitoring
    stability_monitor.start_monitoring()
    
    try:
        # Simulate varying load and error conditions
        service = MockExternalService(failure_rate=0.1)  # Start healthy
        
        context = ExtractionContext(
            request_id="demo-003",
            intent=ExtractionIntent.FINANCIAL_ANALYSIS,
            sector=TargetSector.FINANCE,
            output_schema={"transactions": "list", "risk_score": "float"},
            performance_requirements=PerformanceRequirements()
        )
        
        print("Starting with healthy system...")
        
        for phase in range(4):
            print(f"\n--- Phase {phase + 1} ---")
            
            # Gradually increase failure rate to trigger health changes
            if phase == 1:
                service.failure_rate = 0.2  # Degraded
                print("Increasing failure rate to 20% (degraded)")
            elif phase == 2:
                service.failure_rate = 0.4  # Critical
                print("Increasing failure rate to 40% (critical)")
            elif phase == 3:
                service.failure_rate = 0.6  # Failing
                print("Increasing failure rate to 60% (failing)")
            
            # Execute operations
            for i in range(10):
                start_time = time.time()
                stability_monitor.record_request_start()
                
                try:
                    await error_handler.execute_with_resilience(
                        service.unreliable_operation,
                        context,
                        f"data-{phase}-{i}",
                        operation_name="financial_analysis",
                        enable_circuit_breaker=False  # Disable to see error rate effects
                    )
                    success = True
                except Exception:
                    success = False
                
                response_time = time.time() - start_time
                stability_monitor.record_request_end(success, response_time)
                
                # Check for throttling
                if recovery_manager.should_throttle_request():
                    delay = recovery_manager.get_throttle_delay()
                    print(f"⏳ Request throttled, waiting {delay:.2f}s")
                    await asyncio.sleep(delay)
                
                await asyncio.sleep(0.1)
            
            # Check health status
            health = stability_monitor.get_health_status()
            metrics = stability_monitor.get_health_metrics()
            
            print(f"System Health: {health.value}")
            print(f"Error Rate: {metrics.error_rate:.3f}")
            print(f"Response Time P95: {metrics.response_time_p95:.3f}s")
            
            # Wait for monitoring to detect changes
            await asyncio.sleep(3)
        
        # Show recovery statistics
        recovery_stats = recovery_manager.get_recovery_stats()
        print(f"\nRecovery Stats: {recovery_stats}")
        
    finally:
        # Stop monitoring
        stability_monitor.stop_monitoring()


async def main():
    """Run all demonstrations."""
    print("Lightning Error Handler Demonstration")
    print("=" * 50)
    
    await demonstrate_basic_error_handling()
    await demonstrate_graceful_degradation()
    await demonstrate_system_stability_monitoring()
    
    print("\n" + "=" * 50)
    print("Demonstration completed!")


if __name__ == "__main__":
    asyncio.run(main())