"""
Performance monitoring and threshold management.

Monitors system performance against defined thresholds and
triggers alerts when violations occur.
"""

import asyncio
import psutil
import time
from typing import Dict, Any, Optional, List, Callable
from dataclasses import dataclass, field
from enum import Enum

from .metrics import get_metrics_manager


class ThresholdType(str, Enum):
    """Types of performance thresholds."""
    LATENCY = "latency"
    THROUGHPUT = "throughput"
    ERROR_RATE = "error_rate"
    MEMORY = "memory"
    CPU = "cpu"
    CACHE_HIT_RATE = "cache_hit_rate"
    QUEUE_SIZE = "queue_size"


class Severity(str, Enum):
    """Alert severity levels."""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


@dataclass
class PerformanceThreshold:
    """Defines a performance threshold with alerting."""
    name: str
    threshold_type: ThresholdType
    value: float
    operator: str  # "gt", "lt", "gte", "lte", "eq"
    severity: Severity
    description: str
    enabled: bool = True
    violation_count: int = field(default=0, init=False)
    last_violation: Optional[float] = field(default=None, init=False)


@dataclass
class PerformanceMetric:
    """Current performance metric value."""
    name: str
    value: float
    timestamp: float
    labels: Dict[str, str] = field(default_factory=dict)


class PerformanceMonitor:
    """Monitors system performance and manages thresholds."""
    
    def __init__(self):
        self.thresholds: Dict[str, PerformanceThreshold] = {}
        self.alert_callbacks: List[Callable[[PerformanceThreshold, PerformanceMetric], None]] = []
        self._monitoring_task: Optional[asyncio.Task] = None
        self._monitoring_interval = 30  # seconds
        self._is_monitoring = False
        
        # Initialize default thresholds
        self._initialize_default_thresholds()
    
    def _initialize_default_thresholds(self) -> None:
        """Initialize default performance thresholds."""
        
        # Latency thresholds
        self.add_threshold(PerformanceThreshold(
            name="request_latency_p95",
            threshold_type=ThresholdType.LATENCY,
            value=10.0,  # 10 seconds
            operator="gt",
            severity=Severity.WARNING,
            description="95th percentile request latency exceeds 10 seconds"
        ))
        
        self.add_threshold(PerformanceThreshold(
            name="request_latency_p99",
            threshold_type=ThresholdType.LATENCY,
            value=30.0,  # 30 seconds
            operator="gt",
            severity=Severity.ERROR,
            description="99th percentile request latency exceeds 30 seconds"
        ))
        
        self.add_threshold(PerformanceThreshold(
            name="llm_latency_avg",
            threshold_type=ThresholdType.LATENCY,
            value=5.0,  # 5 seconds
            operator="gt",
            severity=Severity.WARNING,
            description="Average LLM request latency exceeds 5 seconds"
        ))
        
        # Error rate thresholds
        self.add_threshold(PerformanceThreshold(
            name="error_rate_5min",
            threshold_type=ThresholdType.ERROR_RATE,
            value=0.05,  # 5%
            operator="gt",
            severity=Severity.WARNING,
            description="Error rate exceeds 5% over 5 minutes"
        ))
        
        self.add_threshold(PerformanceThreshold(
            name="error_rate_1min",
            threshold_type=ThresholdType.ERROR_RATE,
            value=0.10,  # 10%
            operator="gt",
            severity=Severity.ERROR,
            description="Error rate exceeds 10% over 1 minute"
        ))
        
        # System resource thresholds
        self.add_threshold(PerformanceThreshold(
            name="memory_usage",
            threshold_type=ThresholdType.MEMORY,
            value=0.85,  # 85%
            operator="gt",
            severity=Severity.WARNING,
            description="Memory usage exceeds 85%"
        ))
        
        self.add_threshold(PerformanceThreshold(
            name="cpu_usage",
            threshold_type=ThresholdType.CPU,
            value=0.80,  # 80%
            operator="gt",
            severity=Severity.WARNING,
            description="CPU usage exceeds 80%"
        ))
        
        # Cache performance thresholds
        self.add_threshold(PerformanceThreshold(
            name="cache_hit_rate",
            threshold_type=ThresholdType.CACHE_HIT_RATE,
            value=0.70,  # 70%
            operator="lt",
            severity=Severity.WARNING,
            description="Cache hit rate below 70%"
        ))
        
        # Queue size thresholds
        self.add_threshold(PerformanceThreshold(
            name="processing_queue_size",
            threshold_type=ThresholdType.QUEUE_SIZE,
            value=100,
            operator="gt",
            severity=Severity.WARNING,
            description="Processing queue size exceeds 100 items"
        ))
    
    def add_threshold(self, threshold: PerformanceThreshold) -> None:
        """Add a performance threshold."""
        self.thresholds[threshold.name] = threshold
    
    def remove_threshold(self, name: str) -> None:
        """Remove a performance threshold."""
        self.thresholds.pop(name, None)
    
    def add_alert_callback(
        self,
        callback: Callable[[PerformanceThreshold, PerformanceMetric], None]
    ) -> None:
        """Add callback for threshold violations."""
        self.alert_callbacks.append(callback)
    
    def check_threshold(
        self,
        metric: PerformanceMetric,
        threshold: PerformanceThreshold
    ) -> bool:
        """Check if metric violates threshold."""
        
        if not threshold.enabled:
            return False
        
        value = metric.value
        threshold_value = threshold.value
        
        if threshold.operator == "gt":
            return value > threshold_value
        elif threshold.operator == "lt":
            return value < threshold_value
        elif threshold.operator == "gte":
            return value >= threshold_value
        elif threshold.operator == "lte":
            return value <= threshold_value
        elif threshold.operator == "eq":
            return value == threshold_value
        
        return False
    
    def check_metric(self, metric: PerformanceMetric) -> List[PerformanceThreshold]:
        """Check metric against all relevant thresholds."""
        
        violations = []
        
        for threshold in self.thresholds.values():
            if self.check_threshold(metric, threshold):
                # Record violation
                threshold.violation_count += 1
                threshold.last_violation = metric.timestamp
                
                # Record in metrics
                metrics_manager = get_metrics_manager()
                metrics_manager.record_performance_violation(
                    metric_name=metric.name,
                    threshold_type=threshold.threshold_type.value
                )
                
                violations.append(threshold)
                
                # Trigger alert callbacks
                for callback in self.alert_callbacks:
                    try:
                        callback(threshold, metric)
                    except Exception as e:
                        # Log callback error but don't fail monitoring
                        print(f"Alert callback error: {e}")
        
        return violations
    
    async def collect_system_metrics(self) -> List[PerformanceMetric]:
        """Collect current system performance metrics."""
        
        metrics = []
        timestamp = time.time()
        
        try:
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=1)
            metrics.append(PerformanceMetric(
                name="cpu_usage",
                value=cpu_percent / 100.0,  # Convert to ratio
                timestamp=timestamp
            ))
            
            # Memory usage
            memory = psutil.virtual_memory()
            metrics.append(PerformanceMetric(
                name="memory_usage",
                value=memory.percent / 100.0,  # Convert to ratio
                timestamp=timestamp
            ))
            
            # Process-specific metrics
            process = psutil.Process()
            
            # Process memory
            process_memory = process.memory_info()
            metrics.append(PerformanceMetric(
                name="process_memory_rss",
                value=process_memory.rss,
                timestamp=timestamp
            ))
            
            # Process CPU
            process_cpu = process.cpu_percent()
            metrics.append(PerformanceMetric(
                name="process_cpu_usage",
                value=process_cpu / 100.0,
                timestamp=timestamp
            ))
            
        except Exception as e:
            print(f"Error collecting system metrics: {e}")
        
        return metrics
    
    async def collect_application_metrics(self) -> List[PerformanceMetric]:
        """Collect application-specific performance metrics."""
        
        metrics = []
        timestamp = time.time()
        
        try:
            metrics_manager = get_metrics_manager()
            
            # Get current queue size from metrics
            # This would need to be implemented based on actual queue monitoring
            # For now, we'll use a placeholder
            
            # Cache hit rates would be calculated from cache operation metrics
            # This is a simplified example
            
        except Exception as e:
            print(f"Error collecting application metrics: {e}")
        
        return metrics
    
    async def monitor_performance(self) -> None:
        """Main monitoring loop."""
        
        while self._is_monitoring:
            try:
                # Collect system metrics
                system_metrics = await self.collect_system_metrics()
                
                # Collect application metrics
                app_metrics = await self.collect_application_metrics()
                
                # Check all metrics against thresholds
                all_metrics = system_metrics + app_metrics
                
                for metric in all_metrics:
                    violations = self.check_metric(metric)
                    
                    if violations:
                        print(f"Performance violations detected for {metric.name}: "
                              f"{len(violations)} thresholds exceeded")
                
                # Update metrics manager with system metrics
                if system_metrics:
                    metrics_manager = get_metrics_manager()
                    
                    memory_usage = {}
                    cpu_usage = 0.0
                    
                    for metric in system_metrics:
                        if metric.name == "cpu_usage":
                            cpu_usage = metric.value * 100  # Convert back to percentage
                        elif metric.name == "memory_usage":
                            memory_usage["total"] = int(metric.value * 100)
                        elif metric.name == "process_memory_rss":
                            memory_usage["rss"] = int(metric.value)
                    
                    metrics_manager.update_system_metrics(
                        memory_usage=memory_usage,
                        cpu_usage=cpu_usage,
                        parallel_tasks=0,  # Would be tracked separately
                        queue_size=0  # Would be tracked separately
                    )
                
            except Exception as e:
                print(f"Error in performance monitoring: {e}")
            
            # Wait for next monitoring interval
            await asyncio.sleep(self._monitoring_interval)
    
    async def start_monitoring(self, interval: int = 30) -> None:
        """Start performance monitoring."""
        
        if self._is_monitoring:
            return
        
        self._monitoring_interval = interval
        self._is_monitoring = True
        self._monitoring_task = asyncio.create_task(self.monitor_performance())
        
        print(f"Performance monitoring started with {interval}s interval")
    
    async def stop_monitoring(self) -> None:
        """Stop performance monitoring."""
        
        self._is_monitoring = False
        
        if self._monitoring_task:
            self._monitoring_task.cancel()
            try:
                await self._monitoring_task
            except asyncio.CancelledError:
                pass
            self._monitoring_task = None
        
        print("Performance monitoring stopped")
    
    def get_threshold_status(self) -> Dict[str, Dict[str, Any]]:
        """Get status of all thresholds."""
        
        status = {}
        
        for name, threshold in self.thresholds.items():
            status[name] = {
                "enabled": threshold.enabled,
                "threshold_type": threshold.threshold_type.value,
                "value": threshold.value,
                "operator": threshold.operator,
                "severity": threshold.severity.value,
                "violation_count": threshold.violation_count,
                "last_violation": threshold.last_violation,
                "description": threshold.description
            }
        
        return status


# Global performance monitor instance
_performance_monitor: Optional[PerformanceMonitor] = None


def get_performance_monitor() -> PerformanceMonitor:
    """Get the global performance monitor instance."""
    global _performance_monitor
    
    if not _performance_monitor:
        _performance_monitor = PerformanceMonitor()
    
    return _performance_monitor


def initialize_performance_monitoring() -> PerformanceMonitor:
    """Initialize performance monitoring."""
    return get_performance_monitor()