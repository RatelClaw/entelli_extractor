"""
Recovery manager for coordinating system recovery actions.

Provides centralized recovery coordination, health-based throttling,
and automatic system stabilization under high error rates.
"""

import asyncio
import time
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass
from enum import Enum
import logging

from .resilience import SystemStabilityMonitor, SystemHealth, StabilityConfig
from .circuit_breaker import CircuitBreaker
from .exceptions import LightningExtractorError

logger = logging.getLogger(__name__)


class RecoveryAction(Enum):
    """Types of recovery actions."""
    RESET_CIRCUIT_BREAKERS = "reset_circuit_breakers"
    REDUCE_LOAD = "reduce_load"
    CLEAR_CACHES = "clear_caches"
    RESTART_CONNECTIONS = "restart_connections"
    THROTTLE_REQUESTS = "throttle_requests"
    EMERGENCY_SHUTDOWN = "emergency_shutdown"


@dataclass
class RecoveryPlan:
    """Recovery plan configuration."""
    actions: List[RecoveryAction]
    trigger_health: SystemHealth
    cooldown_seconds: int = 60
    max_attempts: int = 3
    enabled: bool = True


class RecoveryManager:
    """Manages system recovery actions and coordination."""
    
    def __init__(
        self,
        stability_monitor: SystemStabilityMonitor,
        circuit_breakers: Optional[Dict[str, CircuitBreaker]] = None
    ):
        self.stability_monitor = stability_monitor
        self.circuit_breakers = circuit_breakers or {}
        
        # Recovery plans by health level
        self.recovery_plans: Dict[SystemHealth, RecoveryPlan] = {
            SystemHealth.DEGRADED: RecoveryPlan(
                actions=[RecoveryAction.CLEAR_CACHES],
                trigger_health=SystemHealth.DEGRADED,
                cooldown_seconds=30,
                max_attempts=2
            ),
            SystemHealth.CRITICAL: RecoveryPlan(
                actions=[
                    RecoveryAction.RESET_CIRCUIT_BREAKERS,
                    RecoveryAction.CLEAR_CACHES,
                    RecoveryAction.THROTTLE_REQUESTS
                ],
                trigger_health=SystemHealth.CRITICAL,
                cooldown_seconds=60,
                max_attempts=3
            ),
            SystemHealth.FAILING: RecoveryPlan(
                actions=[
                    RecoveryAction.RESET_CIRCUIT_BREAKERS,
                    RecoveryAction.REDUCE_LOAD,
                    RecoveryAction.RESTART_CONNECTIONS,
                    RecoveryAction.THROTTLE_REQUESTS
                ],
                trigger_health=SystemHealth.FAILING,
                cooldown_seconds=120,
                max_attempts=2
            )
        }
        
        # Recovery action handlers
        self.action_handlers: Dict[RecoveryAction, Callable] = {
            RecoveryAction.RESET_CIRCUIT_BREAKERS: self._reset_circuit_breakers,
            RecoveryAction.REDUCE_LOAD: self._reduce_load,
            RecoveryAction.CLEAR_CACHES: self._clear_caches,
            RecoveryAction.RESTART_CONNECTIONS: self._restart_connections,
            RecoveryAction.THROTTLE_REQUESTS: self._throttle_requests,
            RecoveryAction.EMERGENCY_SHUTDOWN: self._emergency_shutdown
        }
        
        # Recovery state tracking
        self.recovery_history: List[Dict[str, Any]] = []
        self.last_recovery_times: Dict[SystemHealth, float] = {}
        self.recovery_attempts: Dict[SystemHealth, int] = {}
        
        # External handlers (can be registered by other components)
        self.external_handlers: Dict[RecoveryAction, List[Callable]] = {
            action: [] for action in RecoveryAction
        }
        
        # Throttling state
        self.request_throttle_factor = 1.0  # 1.0 = no throttling, 0.5 = 50% throttling
        self.throttle_start_time: Optional[float] = None
        
        # Register with stability monitor
        self.stability_monitor.add_recovery_callback(self._handle_health_change)
        
        logger.info("Recovery manager initialized")
    
    async def _handle_health_change(self) -> None:
        """Handle system health changes and trigger recovery if needed."""
        current_health = self.stability_monitor.get_health_status()
        
        # Check if we have a recovery plan for this health level
        if current_health not in self.recovery_plans:
            return
        
        recovery_plan = self.recovery_plans[current_health]
        
        # Check if recovery is enabled
        if not recovery_plan.enabled:
            logger.info(f"Recovery disabled for health level: {current_health.value}")
            return
        
        # Check cooldown
        current_time = time.time()
        last_recovery = self.last_recovery_times.get(current_health, 0)
        if current_time - last_recovery < recovery_plan.cooldown_seconds:
            logger.info(
                f"Recovery for {current_health.value} skipped due to cooldown "
                f"({current_time - last_recovery:.1f}s < {recovery_plan.cooldown_seconds}s)"
            )
            return
        
        # Check max attempts
        attempts = self.recovery_attempts.get(current_health, 0)
        if attempts >= recovery_plan.max_attempts:
            logger.error(
                f"Maximum recovery attempts ({recovery_plan.max_attempts}) "
                f"reached for health level: {current_health.value}"
            )
            return
        
        # Execute recovery plan
        await self._execute_recovery_plan(recovery_plan, current_health)
    
    async def _execute_recovery_plan(
        self,
        recovery_plan: RecoveryPlan,
        health_level: SystemHealth
    ) -> None:
        """Execute a recovery plan."""
        current_time = time.time()
        self.last_recovery_times[health_level] = current_time
        self.recovery_attempts[health_level] = self.recovery_attempts.get(health_level, 0) + 1
        
        logger.warning(
            f"Executing recovery plan for {health_level.value} "
            f"(attempt {self.recovery_attempts[health_level]})"
        )
        
        recovery_record = {
            "timestamp": current_time,
            "health_level": health_level.value,
            "actions": [action.value for action in recovery_plan.actions],
            "attempt": self.recovery_attempts[health_level],
            "results": {}
        }
        
        # Execute each recovery action
        for action in recovery_plan.actions:
            try:
                logger.info(f"Executing recovery action: {action.value}")
                
                # Execute internal handler
                if action in self.action_handlers:
                    result = await self.action_handlers[action]()
                    recovery_record["results"][action.value] = {
                        "status": "success",
                        "result": result
                    }
                
                # Execute external handlers
                if action in self.external_handlers:
                    for handler in self.external_handlers[action]:
                        try:
                            if asyncio.iscoroutinefunction(handler):
                                await handler()
                            else:
                                handler()
                        except Exception as e:
                            logger.error(f"External recovery handler failed: {e}")
                
                logger.info(f"Recovery action {action.value} completed successfully")
                
            except Exception as e:
                logger.error(f"Recovery action {action.value} failed: {e}")
                recovery_record["results"][action.value] = {
                    "status": "error",
                    "error": str(e)
                }
        
        self.recovery_history.append(recovery_record)
        logger.info(f"Recovery plan execution completed for {health_level.value}")
    
    async def _reset_circuit_breakers(self) -> Dict[str, bool]:
        """Reset all circuit breakers."""
        results = {}
        for name, breaker in self.circuit_breakers.items():
            try:
                breaker.reset()
                results[name] = True
                logger.info(f"Circuit breaker '{name}' reset successfully")
            except Exception as e:
                results[name] = False
                logger.error(f"Failed to reset circuit breaker '{name}': {e}")
        
        return results
    
    async def _reduce_load(self) -> Dict[str, Any]:
        """Reduce system load by throttling requests."""
        # Increase throttling
        self.request_throttle_factor = max(0.1, self.request_throttle_factor * 0.5)
        self.throttle_start_time = time.time()
        
        logger.warning(f"Load reduced, throttle factor: {self.request_throttle_factor}")
        
        return {
            "throttle_factor": self.request_throttle_factor,
            "start_time": self.throttle_start_time
        }
    
    async def _clear_caches(self) -> Dict[str, bool]:
        """Clear system caches."""
        # This would integrate with actual cache managers
        # For now, just log the action
        logger.info("Cache clearing requested (placeholder)")
        
        return {"cache_cleared": True}
    
    async def _restart_connections(self) -> Dict[str, bool]:
        """Restart connection pools."""
        # This would integrate with actual connection pools
        # For now, just log the action
        logger.info("Connection restart requested (placeholder)")
        
        return {"connections_restarted": True}
    
    async def _throttle_requests(self) -> Dict[str, Any]:
        """Enable request throttling."""
        if self.request_throttle_factor >= 1.0:
            self.request_throttle_factor = 0.7  # Start with 30% throttling
            self.throttle_start_time = time.time()
        
        logger.warning(f"Request throttling enabled: {self.request_throttle_factor}")
        
        return {
            "throttle_factor": self.request_throttle_factor,
            "start_time": self.throttle_start_time
        }
    
    async def _emergency_shutdown(self) -> Dict[str, bool]:
        """Emergency shutdown procedures."""
        logger.critical("Emergency shutdown requested")
        
        # This would trigger graceful shutdown
        # For now, just log the action
        return {"shutdown_initiated": True}
    
    def register_recovery_handler(
        self,
        action: RecoveryAction,
        handler: Callable
    ) -> None:
        """Register external recovery handler."""
        if action not in self.external_handlers:
            self.external_handlers[action] = []
        
        self.external_handlers[action].append(handler)
        logger.info(f"Registered recovery handler for {action.value}: {handler.__name__}")
    
    def should_throttle_request(self) -> bool:
        """Check if requests should be throttled."""
        if self.request_throttle_factor >= 1.0:
            return False
        
        # Simple probability-based throttling
        import random
        return random.random() > self.request_throttle_factor
    
    def get_throttle_delay(self) -> float:
        """Get delay for throttled requests."""
        if self.request_throttle_factor >= 1.0:
            return 0.0
        
        # Calculate delay based on throttle factor
        base_delay = 1.0
        return base_delay * (1.0 - self.request_throttle_factor)
    
    def update_recovery_plan(
        self,
        health_level: SystemHealth,
        recovery_plan: RecoveryPlan
    ) -> None:
        """Update recovery plan for health level."""
        self.recovery_plans[health_level] = recovery_plan
        logger.info(f"Updated recovery plan for {health_level.value}")
    
    def disable_recovery(self, health_level: SystemHealth) -> None:
        """Disable recovery for specific health level."""
        if health_level in self.recovery_plans:
            self.recovery_plans[health_level].enabled = False
            logger.info(f"Recovery disabled for {health_level.value}")
    
    def enable_recovery(self, health_level: SystemHealth) -> None:
        """Enable recovery for specific health level."""
        if health_level in self.recovery_plans:
            self.recovery_plans[health_level].enabled = True
            logger.info(f"Recovery enabled for {health_level.value}")
    
    def reset_throttling(self) -> None:
        """Reset request throttling to normal."""
        self.request_throttle_factor = 1.0
        self.throttle_start_time = None
        logger.info("Request throttling reset to normal")
    
    def get_recovery_stats(self) -> Dict[str, Any]:
        """Get recovery statistics."""
        return {
            "recovery_history_count": len(self.recovery_history),
            "recent_recoveries": self.recovery_history[-10:],
            "recovery_attempts": dict(self.recovery_attempts),
            "last_recovery_times": {
                health.value: timestamp
                for health, timestamp in self.last_recovery_times.items()
            },
            "current_throttle_factor": self.request_throttle_factor,
            "throttle_active": self.request_throttle_factor < 1.0,
            "recovery_plans_enabled": {
                health.value: plan.enabled
                for health, plan in self.recovery_plans.items()
            }
        }