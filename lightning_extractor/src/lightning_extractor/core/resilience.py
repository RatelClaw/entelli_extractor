"""
Resilience and recovery mechanisms for system stability.

Provides system stability monitoring, health checks, and recovery mechanisms
to maintain system reliability under high error rates and load.
"""

import asyncio
import time
from collections import deque
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Callable, Any
from enum import Enum
import logging

from .exceptions import LightningExtractorError, TransientError, PermanentError
from .circuit_breaker import CircuitBreaker, CircuitBreakerState

logger = logging.getLogger(__name__)


class SystemHealth(Enum):
    """System health states."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    CRITICAL = "critical"
    FAILING = "failing"


@dataclass
class HealthMetrics:
    """Health metrics for system monitoring."""
    timestamp: float = field(default_factory=time.time)
    error_rate: float = 0.0
    response_time_p95: float = 0.0
    active_requests: int = 0
    circuit_breakers_open: int = 0
    memory_usage_mb: float = 0.0
    cpu_usage_percent: float = 0.0


@dataclass
class StabilityConfig:
    """Configuration for system stability monitoring."""
    # Error rate thresholds
    healthy_error_rate: float = 0.01  # 1%
    degraded_error_rate: float = 0.05  # 5%
    critical_error_rate: float = 0.15  # 15%
    
    # Response time thresholds (seconds)
    healthy_response_time: float = 2.0
    degraded_response_time: float = 5.0
    critical_response_time: float = 10.0
    
    # Monitoring window
    monitoring_window_seconds: int = 300  # 5 minutes
    health_check_interval: int = 30  # 30 seconds
    
    # Recovery settings
    auto_recovery_enabled: bool = True
    recovery_cooldown_seconds: int = 60
    max_recovery_attempts: int = 3


class SystemStabilityMonitor:
    """Monitors system stability and triggers recovery actions."""
    
    def __init__(self, config: Optional[StabilityConfig] = None):
        self.config = config or StabilityConfig()
        self.current_health = SystemHealth.HEALTHY
        self.health_history: deque = deque(maxlen=100)
        self.error_history: deque = deque(maxlen=1000)
        self.response_time_history: deque = deque(maxlen=1000)
        
        # Recovery tracking
        self.last_recovery_time: Optional[float] = None
        self.recovery_attempts = 0
        self.recovery_callbacks: List[Callable] = []
        
        # Metrics
        self.total_requests = 0
        self.total_errors = 0
        self.active_requests = 0
        
        # Monitoring task
        self._monitoring_task: Optional[asyncio.Task] = None
        self._shutdown_event = asyncio.Event()
        
        logger.info("System stability monitor initialized")
    
    def start_monitoring(self) -> None:
        """Start background monitoring task."""
        if self._monitoring_task is None or self._monitoring_task.done():
            self._monitoring_task = asyncio.create_task(self._monitoring_loop())
            logger.info("System stability monitoring started")
    
    def stop_monitoring(self) -> None:
        """Stop background monitoring task."""
        self._shutdown_event.set()
        if self._monitoring_task and not self._monitoring_task.done():
            self._monitoring_task.cancel()
        logger.info("System stability monitoring stopped")
    
    async def _monitoring_loop(self) -> None:
        """Background monitoring loop."""
        while not self._shutdown_event.is_set():
            try:
                await self._check_system_health()
                await asyncio.sleep(self.config.health_check_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                await asyncio.sleep(self.config.health_check_interval)
    
    async def _check_system_health(self) -> None:
        """Check system health and update status."""
        current_time = time.time()
        
        # Calculate metrics
        error_rate = self._calculate_error_rate(current_time)
        response_time_p95 = self._calculate_response_time_p95(current_time)
        
        # Determine health status
        new_health = self._determine_health_status(error_rate, response_time_p95)
        
        # Update health if changed
        if new_health != self.current_health:
            old_health = self.current_health
            self.current_health = new_health
            
            logger.warning(
                f"System health changed from {old_health.value} to {new_health.value} "
                f"(error_rate: {error_rate:.3f}, response_time_p95: {response_time_p95:.3f}s)"
            )
            
            # Trigger recovery if needed
            if (new_health in [SystemHealth.CRITICAL, SystemHealth.FAILING] and
                self.config.auto_recovery_enabled):
                await self._trigger_recovery()
        
        # Record health metrics
        metrics = HealthMetrics(
            timestamp=current_time,
            error_rate=error_rate,
            response_time_p95=response_time_p95,
            active_requests=self.active_requests
        )
        self.health_history.append(metrics)
    
    def _calculate_error_rate(self, current_time: float) -> float:
        """Calculate error rate over monitoring window."""
        window_start = current_time - self.config.monitoring_window_seconds
        
        # Filter errors in window
        recent_errors = [
            error_time for error_time in self.error_history
            if error_time >= window_start
        ]
        
        # Calculate total requests in window (approximate)
        window_requests = max(1, len(recent_errors) * 10)  # Rough estimate
        
        return len(recent_errors) / window_requests if window_requests > 0 else 0.0
    
    def _calculate_response_time_p95(self, current_time: float) -> float:
        """Calculate 95th percentile response time over monitoring window."""
        window_start = current_time - self.config.monitoring_window_seconds
        
        # Filter response times in window
        recent_times = [
            (timestamp, response_time) for timestamp, response_time in self.response_time_history
            if timestamp >= window_start
        ]
        
        if not recent_times:
            return 0.0
        
        # Calculate 95th percentile
        response_times = [rt for _, rt in recent_times]
        response_times.sort()
        
        if len(response_times) == 0:
            return 0.0
        
        p95_index = int(0.95 * len(response_times))
        return response_times[min(p95_index, len(response_times) - 1)]
    
    def _determine_health_status(self, error_rate: float, response_time_p95: float) -> SystemHealth:
        """Determine system health status based on metrics."""
        # Check for failing conditions
        if (error_rate >= self.config.critical_error_rate and
            response_time_p95 >= self.config.critical_response_time):
            return SystemHealth.FAILING
        
        # Check for critical conditions
        if (error_rate >= self.config.critical_error_rate or
            response_time_p95 >= self.config.critical_response_time):
            return SystemHealth.CRITICAL
        
        # Check for degraded conditions
        if (error_rate >= self.config.degraded_error_rate or
            response_time_p95 >= self.config.degraded_response_time):
            return SystemHealth.DEGRADED
        
        # Healthy if all metrics are good
        if (error_rate <= self.config.healthy_error_rate and
            response_time_p95 <= self.config.healthy_response_time):
            return SystemHealth.HEALTHY
        
        # Default to degraded for edge cases
        return SystemHealth.DEGRADED
    
    async def _trigger_recovery(self) -> None:
        """Trigger system recovery actions."""
        current_time = time.time()
        
        # Check recovery cooldown
        if (self.last_recovery_time and
            current_time - self.last_recovery_time < self.config.recovery_cooldown_seconds):
            logger.info("Recovery skipped due to cooldown period")
            return
        
        # Check max recovery attempts
        if self.recovery_attempts >= self.config.max_recovery_attempts:
            logger.error(
                f"Maximum recovery attempts ({self.config.max_recovery_attempts}) reached"
            )
            return
        
        self.last_recovery_time = current_time
        self.recovery_attempts += 1
        
        logger.warning(f"Triggering system recovery (attempt {self.recovery_attempts})")
        
        # Execute recovery callbacks
        for callback in self.recovery_callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback()
                else:
                    callback()
            except Exception as e:
                logger.error(f"Recovery callback failed: {e}")
    
    def record_request_start(self) -> None:
        """Record start of a request."""
        self.total_requests += 1
        self.active_requests += 1
    
    def record_request_end(self, success: bool, response_time: float) -> None:
        """Record end of a request."""
        self.active_requests = max(0, self.active_requests - 1)
        
        current_time = time.time()
        self.response_time_history.append((current_time, response_time))
        
        if not success:
            self.total_errors += 1
            self.error_history.append(current_time)
    
    def add_recovery_callback(self, callback: Callable) -> None:
        """Add recovery callback function."""
        self.recovery_callbacks.append(callback)
        logger.info(f"Added recovery callback: {callback.__name__}")
    
    def get_health_status(self) -> SystemHealth:
        """Get current system health status."""
        return self.current_health
    
    def get_health_metrics(self) -> HealthMetrics:
        """Get current health metrics."""
        current_time = time.time()
        return HealthMetrics(
            timestamp=current_time,
            error_rate=self._calculate_error_rate(current_time),
            response_time_p95=self._calculate_response_time_p95(current_time),
            active_requests=self.active_requests
        )
    
    def get_health_history(self, limit: int = 50) -> List[HealthMetrics]:
        """Get recent health history."""
        return list(self.health_history)[-limit:]
    
    def reset_recovery_state(self) -> None:
        """Reset recovery state (for manual intervention)."""
        self.recovery_attempts = 0
        self.last_recovery_time = None
        logger.info("Recovery state manually reset")


class ErrorClassifier:
    """Advanced error classifier for intelligent retry decisions."""
    
    def __init__(self):
        self.error_patterns = {
            # Transient patterns
            "network": [
                "timeout", "connection", "network", "socket", "dns",
                "temporary", "unavailable", "overloaded", "busy"
            ],
            "rate_limit": [
                "rate limit", "quota", "throttle", "too many requests"
            ],
            "service": [
                "service unavailable", "bad gateway", "gateway timeout",
                "internal server error", "502", "503", "504"
            ],
            
            # Permanent patterns
            "auth": [
                "unauthorized", "forbidden", "authentication", "permission",
                "invalid key", "invalid token", "access denied", "401", "403"
            ],
            "validation": [
                "validation", "invalid", "malformed", "parse error",
                "schema", "format", "bad request", "400"
            ],
            "not_found": [
                "not found", "404", "does not exist", "missing"
            ]
        }
    
    def classify_error(self, error: Exception) -> tuple[bool, str, float]:
        """Classify error with confidence score.
        
        Returns:
            Tuple of (is_transient, category, confidence)
        """
        # Handle already classified exceptions
        if isinstance(error, TransientError):
            return True, "transient", 1.0
        elif isinstance(error, PermanentError):
            return False, "permanent", 1.0
        
        error_message = str(error).lower()
        error_type = type(error).__name__.lower()
        
        # Check HTTP status codes if available
        if hasattr(error, 'status_code'):
            status_code = getattr(error, 'status_code')
            if status_code in [429, 502, 503, 504]:
                return True, "http_transient", 0.9
            elif status_code in [400, 401, 403, 404]:
                return False, "http_permanent", 0.9
        
        # Pattern matching with confidence scoring
        best_match = None
        best_confidence = 0.0
        
        for category, patterns in self.error_patterns.items():
            for pattern in patterns:
                if pattern in error_message or pattern in error_type:
                    confidence = len(pattern) / len(error_message)  # Longer matches = higher confidence
                    if confidence > best_confidence:
                        best_match = category
                        best_confidence = confidence
        
        if best_match:
            is_transient = best_match in ["network", "rate_limit", "service"]
            return is_transient, best_match, min(best_confidence * 2, 1.0)
        
        # Default classification for unknown errors
        logger.warning(f"Unknown error pattern, defaulting to transient: {error}")
        return True, "unknown", 0.3