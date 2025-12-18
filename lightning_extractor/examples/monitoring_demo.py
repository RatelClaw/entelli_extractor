#!/usr/bin/env python3
"""
Monitoring System Demo

Demonstrates the comprehensive monitoring and observability features
of the Lightning Data Extractor system.
"""

import asyncio
import time
from lightning_extractor.monitoring import (
    get_logger,
    get_metrics_manager,
    get_tracer,
    set_request_context,
    clear_request_context,
    AuditEvent,
    AuditEventType,
    initialize_monitoring_system,
    get_monitoring_system
)


async def demo_structured_logging():
    """Demonstrate structured logging capabilities."""
    
    print("\n=== Structured Logging Demo ===")
    
    # Get logger for this component
    logger = get_logger("demo.logging")
    
    # Set request context
    set_request_context(
        request_id="demo_req_123",
        user_id="demo_user_456",
        component_name="demo_component"
    )
    
    # Basic logging
    logger.info("Starting logging demo", demo_type="structured_logging")
    logger.warning("This is a warning message", warning_code="DEMO_001")
    
    # Audit logging
    logger.log_extraction_start(
        request_id="demo_req_123",
        intent="persona",
        sector="finance",
        data_sources=["demo_table.csv", "demo_doc.pdf"],
        user_id="demo_user_456"
    )
    
    # Simulate some processing
    await asyncio.sleep(0.1)
    
    logger.log_extraction_complete(
        request_id="demo_req_123",
        duration_seconds=0.1,
        fields_extracted=5,
        quality_score=0.95,
        user_id="demo_user_456"
    )
    
    # Data access logging
    logger.log_data_access(
        resource="demo_database.users",
        action="read",
        user_id="demo_user_456",
        request_id="demo_req_123",
        sensitive_data=True,
        details={"rows_accessed": 100}
    )
    
    # LLM request logging
    logger.log_llm_request(
        provider="openrouter",
        model="gpt-4",
        operation_type="generation",
        input_tokens=150,
        output_tokens=75,
        cost=0.015,
        duration_seconds=1.2,
        request_id="demo_req_123",
        user_id="demo_user_456"
    )
    
    # Clear context
    clear_request_context()
    
    print("✓ Structured logging demo completed")


def demo_metrics_collection():
    """Demonstrate Prometheus metrics collection."""
    
    print("\n=== Metrics Collection Demo ===")
    
    # Get metrics manager
    metrics = get_metrics_manager()
    
    # Record HTTP request metrics
    metrics.record_request(
        method="POST",
        endpoint="/api/v1/extract",
        status_code=200,
        duration=2.5
    )
    
    # Record extraction metrics
    metrics.record_extraction(
        intent="persona",
        sector="finance",
        source_type="structured",
        duration=3.2,
        quality_score=0.88
    )
    
    # Record LLM request metrics
    metrics.record_llm_request(
        provider="openrouter",
        model="gpt-4",
        operation_type="generation",
        duration=1.5,
        input_tokens=100,
        output_tokens=50,
        cost=0.01
    )
    
    # Record cache operations
    metrics.record_cache_operation(
        operation="get",
        cache_type="query_cache",
        result="hit",
        hit_rate=0.85,
        cache_size=1024000
    )
    
    # Record document processing
    metrics.record_document_processing(
        document_type="pdf",
        processing_method="rag",
        document_size=5242880,  # 5MB
        confidence_score=0.92,
        intent="persona",
        sector="finance"
    )
    
    # Record query execution
    metrics.record_query_execution(
        query_type="persona_extraction",
        duration=0.8,
        status="success"
    )
    
    # Record system metrics
    metrics.update_system_metrics(
        memory_usage={"rss": 104857600, "vms": 2147483648},  # 100MB RSS, 2GB VMS
        cpu_usage=25.5,
        parallel_tasks=3,
        queue_size=5
    )
    
    print("✓ Metrics collection demo completed")
    print(f"✓ Metrics available at: http://localhost:8001/metrics")


def demo_distributed_tracing():
    """Demonstrate OpenTelemetry distributed tracing."""
    
    print("\n=== Distributed Tracing Demo ===")
    
    # Get tracer
    tracer = get_tracer()
    
    # Create parent span
    with tracer.start_as_current_span("demo_extraction_workflow") as parent_span:
        parent_span.set_attribute("request_id", "demo_req_123")
        parent_span.set_attribute("intent", "persona")
        parent_span.set_attribute("sector", "finance")
        
        # Simulate schema analysis
        with tracer.start_as_current_span("schema_analysis") as schema_span:
            schema_span.set_attribute("tables_analyzed", 3)
            schema_span.set_attribute("columns_scored", 25)
            time.sleep(0.05)  # Simulate work
        
        # Simulate query generation
        with tracer.start_as_current_span("query_generation") as query_span:
            query_span.set_attribute("queries_generated", 5)
            query_span.set_attribute("optimization_level", "high")
            time.sleep(0.03)  # Simulate work
        
        # Simulate parallel data extraction
        with tracer.start_as_current_span("parallel_extraction") as extraction_span:
            extraction_span.set_attribute("parallel_tasks", 3)
            extraction_span.set_attribute("data_sources", 2)
            
            # Simulate concurrent operations
            tasks = []
            for i in range(3):
                with tracer.start_as_current_span(f"extract_task_{i}") as task_span:
                    task_span.set_attribute("task_id", i)
                    task_span.set_attribute("source_type", "structured" if i < 2 else "unstructured")
                    time.sleep(0.02)  # Simulate work
        
        # Simulate output synthesis
        with tracer.start_as_current_span("output_synthesis") as synthesis_span:
            synthesis_span.set_attribute("fields_synthesized", 8)
            synthesis_span.set_attribute("quality_score", 0.95)
            time.sleep(0.01)  # Simulate work
    
    print("✓ Distributed tracing demo completed")
    print("✓ Trace spans created with hierarchical structure")


async def demo_performance_monitoring():
    """Demonstrate performance monitoring and alerting."""
    
    print("\n=== Performance Monitoring Demo ===")
    
    # Initialize monitoring system
    monitoring_system = await initialize_monitoring_system()
    
    # Get performance monitor
    performance_monitor = monitoring_system.performance_monitor
    
    if performance_monitor:
        # Show current thresholds
        thresholds = performance_monitor.get_threshold_status()
        print(f"✓ Performance thresholds configured: {len(thresholds)}")
        
        # Show some example thresholds
        for name, status in list(thresholds.items())[:3]:
            print(f"  - {name}: {status['value']} {status['operator']} threshold")
    
    # Get alert manager
    alert_manager = monitoring_system.alert_manager
    
    if alert_manager:
        # Show alert statistics
        stats = alert_manager.get_alert_stats()
        print(f"✓ Alert system configured:")
        print(f"  - Rules: {stats['rules_configured']}")
        print(f"  - Notifiers: {stats['notifiers_configured']}")
        print(f"  - Total alerts: {stats['total_alerts']}")
        print(f"  - Active alerts: {stats['active_alerts']}")
    
    # Get system status
    status = monitoring_system.get_system_status()
    print(f"✓ Monitoring system status:")
    for component, enabled in status["components"].items():
        print(f"  - {component}: {'✓' if enabled else '✗'}")
    
    print("✓ Performance monitoring demo completed")


async def demo_full_workflow():
    """Demonstrate a complete monitored workflow."""
    
    print("\n=== Full Monitored Workflow Demo ===")
    
    # Get all monitoring components
    logger = get_logger("demo.workflow")
    metrics = get_metrics_manager()
    tracer = get_tracer()
    
    # Set request context
    set_request_context(
        request_id="workflow_demo_123",
        user_id="demo_user",
        component_name="demo_workflow"
    )
    
    # Start workflow tracing
    with tracer.start_as_current_span("complete_extraction_workflow") as workflow_span:
        workflow_span.set_attribute("workflow_type", "demo")
        
        start_time = time.time()
        
        # Log workflow start
        logger.log_extraction_start(
            request_id="workflow_demo_123",
            intent="persona",
            sector="healthcare",
            data_sources=["patients.csv", "medical_records.pdf"],
            user_id="demo_user"
        )
        
        # Simulate processing steps with monitoring
        steps = [
            ("schema_analysis", 0.5),
            ("query_generation", 0.3),
            ("data_extraction", 1.2),
            ("llm_processing", 2.1),
            ("output_synthesis", 0.4)
        ]
        
        for step_name, duration in steps:
            with tracer.start_as_current_span(step_name) as step_span:
                logger.info(f"Starting {step_name}", step=step_name)
                
                # Simulate work
                await asyncio.sleep(duration / 10)  # Scale down for demo
                
                # Record step metrics
                metrics.record_extraction(
                    intent="persona",
                    sector="healthcare",
                    source_type="mixed",
                    duration=duration / 10,
                    quality_score=0.9
                )
                
                step_span.set_attribute("duration_seconds", duration / 10)
                logger.info(f"Completed {step_name}", step=step_name, duration=duration / 10)
        
        # Simulate LLM request
        logger.log_llm_request(
            provider="openrouter",
            model="gpt-4",
            operation_type="extraction",
            input_tokens=500,
            output_tokens=200,
            cost=0.05,
            duration_seconds=2.1,
            request_id="workflow_demo_123",
            user_id="demo_user"
        )
        
        # Record final metrics
        total_duration = time.time() - start_time
        
        logger.log_extraction_complete(
            request_id="workflow_demo_123",
            duration_seconds=total_duration,
            fields_extracted=12,
            quality_score=0.94,
            user_id="demo_user"
        )
        
        metrics.record_request(
            method="POST",
            endpoint="/api/v1/extract",
            status_code=200,
            duration=total_duration
        )
        
        workflow_span.set_attribute("total_duration", total_duration)
        workflow_span.set_attribute("fields_extracted", 12)
        workflow_span.set_attribute("quality_score", 0.94)
    
    # Clear context
    clear_request_context()
    
    print(f"✓ Complete workflow monitored successfully")
    print(f"✓ Total duration: {total_duration:.3f} seconds")


async def main():
    """Run all monitoring demos."""
    
    print("🚀 Lightning Data Extractor - Monitoring System Demo")
    print("=" * 60)
    
    try:
        # Run individual demos
        await demo_structured_logging()
        demo_metrics_collection()
        demo_distributed_tracing()
        await demo_performance_monitoring()
        await demo_full_workflow()
        
        print("\n" + "=" * 60)
        print("✅ All monitoring demos completed successfully!")
        print("\nMonitoring Features Demonstrated:")
        print("• Structured logging with request correlation")
        print("• Audit logging for compliance")
        print("• Prometheus metrics collection")
        print("• OpenTelemetry distributed tracing")
        print("• Performance monitoring and alerting")
        print("• Complete workflow observability")
        
        print(f"\n📊 View metrics at: http://localhost:8001/metrics")
        print("📋 Check logs above for structured output")
        print("🔍 Trace data shown in console (JSON format)")
        
    except Exception as e:
        print(f"\n❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())