"""
Monitoring system initialization and configuration.

Provides centralized setup for all monitoring components including
tracing, metrics, logging, performance monitoring, and alerting.
"""

import os
from typing import Optional

from ..core.config import get_settings
from .tracing import initialize_tracing, get_tracing_manager
from .metrics import initialize_metrics, get_metrics_manager
from .logging import initialize_logging, get_logger_manager, LogLevel
from .performance import initialize_performance_monitoring, get_performance_monitor
from .alerts import initialize_alerting, get_alert_manager


class MonitoringSystem:
    """Centralized monitoring system management."""
    
    def __init__(self):
        self.settings = get_settings()
        self.initialized = False
        
        # Component managers
        self.tracing_manager = None
        self.metrics_manager = None
        self.logger_manager = None
        self.performance_monitor = None
        self.alert_manager = None
    
    async def initialize(self) -> None:
        """Initialize all monitoring components."""
        
        if self.initialized:
            return
        
        # Initialize logging first (other components may need it)
        self._initialize_logging()
        
        # Initialize metrics
        if self.settings.enable_metrics:
            self._initialize_metrics()
        
        # Initialize tracing
        if self.settings.enable_tracing:
            self._initialize_tracing()
        
        # Initialize performance monitoring
        if self.settings.performance_monitoring_enabled:
            await self._initialize_performance_monitoring()
        
        # Initialize alerting
        self._initialize_alerting()
        
        # Connect performance monitor to alert manager
        self._connect_performance_alerts()
        
        self.initialized = True
        
        # Log successful initialization
        logger = self.logger_manager.get_logger("monitoring.setup")
        logger.info(
            "Monitoring system initialized",
            tracing_enabled=self.settings.enable_tracing,
            metrics_enabled=self.settings.enable_metrics,
            performance_monitoring_enabled=self.settings.performance_monitoring_enabled,
            metrics_port=self.settings.metrics_port if self.settings.enable_metrics else None
        )
    
    def _initialize_logging(self) -> None:
        """Initialize structured logging system."""
        
        # Determine log level from environment
        log_level_str = os.getenv('LOG_LEVEL', 'INFO').upper()
        log_level = LogLevel.INFO
        
        try:
            log_level = LogLevel(log_level_str.lower())
        except ValueError:
            pass  # Use default INFO level
        
        # Configure audit logging
        audit_enabled = os.getenv('AUDIT_LOGGING_ENABLED', 'true').lower() == 'true'
        audit_file = os.getenv('AUDIT_LOG_FILE')
        
        self.logger_manager = initialize_logging(
            default_level=log_level,
            audit_enabled=audit_enabled,
            audit_file=audit_file
        )
    
    def _initialize_metrics(self) -> None:
        """Initialize Prometheus metrics system."""
        
        self.metrics_manager = initialize_metrics()
        
        # Start metrics HTTP server
        try:
            self.metrics_manager.start_metrics_server(self.settings.metrics_port)
            
            logger = self.logger_manager.get_logger("monitoring.metrics")
            logger.info(
                "Metrics server started",
                port=self.settings.metrics_port,
                endpoint=f"http://localhost:{self.settings.metrics_port}/metrics"
            )
            
        except Exception as e:
            logger = self.logger_manager.get_logger("monitoring.metrics")
            logger.error(
                "Failed to start metrics server",
                error=str(e),
                port=self.settings.metrics_port
            )
    
    def _initialize_tracing(self) -> None:
        """Initialize OpenTelemetry tracing system."""
        
        self.tracing_manager = initialize_tracing(
            service_name=self.settings.app_name,
            service_version=self.settings.app_version,
            environment=self.settings.environment,
            jaeger_endpoint=self.settings.jaeger_endpoint,
            otlp_endpoint=self.settings.otlp_endpoint
        )
        
        logger = self.logger_manager.get_logger("monitoring.tracing")
        logger.info(
            "Distributed tracing initialized",
            service_name=self.settings.app_name,
            service_version=self.settings.app_version,
            environment=self.settings.environment,
            jaeger_endpoint=self.settings.jaeger_endpoint,
            otlp_endpoint=self.settings.otlp_endpoint
        )
    
    async def _initialize_performance_monitoring(self) -> None:
        """Initialize performance monitoring system."""
        
        self.performance_monitor = initialize_performance_monitoring()
        
        # Start monitoring with configured interval
        await self.performance_monitor.start_monitoring(
            interval=self.settings.performance_monitoring_interval
        )
        
        logger = self.logger_manager.get_logger("monitoring.performance")
        logger.info(
            "Performance monitoring started",
            interval_seconds=self.settings.performance_monitoring_interval,
            thresholds_configured=len(self.performance_monitor.thresholds)
        )
    
    def _initialize_alerting(self) -> None:
        """Initialize alert management system."""
        
        self.alert_manager = initialize_alerting()
        
        # Configure webhook notifier if URL provided
        if self.settings.alert_webhook_url:
            self.alert_manager.configure_webhook_notifier(
                webhook_url=self.settings.alert_webhook_url
            )
            
            logger = self.logger_manager.get_logger("monitoring.alerts")
            logger.info(
                "Webhook alerting configured",
                webhook_url=self.settings.alert_webhook_url
            )
        
        # Update cooldown settings
        for rule in self.alert_manager.rules.values():
            rule.cooldown_seconds = self.settings.alert_cooldown_seconds
        
        logger = self.logger_manager.get_logger("monitoring.alerts")
        logger.info(
            "Alert management initialized",
            rules_configured=len(self.alert_manager.rules),
            cooldown_seconds=self.settings.alert_cooldown_seconds
        )
    
    def _connect_performance_alerts(self) -> None:
        """Connect performance monitor to alert manager."""
        
        if not (self.performance_monitor and self.alert_manager):
            return
        
        # Add alert callback to performance monitor
        self.performance_monitor.add_alert_callback(
            self.alert_manager.handle_threshold_violation
        )
        
        logger = self.logger_manager.get_logger("monitoring.setup")
        logger.info("Performance monitoring connected to alert system")
    
    def instrument_fastapi_app(self, app) -> None:
        """Instrument FastAPI application with monitoring."""
        
        if not self.initialized:
            raise RuntimeError("Monitoring system not initialized")
        
        # Add tracing instrumentation
        if self.tracing_manager:
            self.tracing_manager.instrument_fastapi(app)
        
        # Add metrics middleware
        if self.metrics_manager:
            from .middleware import add_metrics_middleware
            add_metrics_middleware(app, self.metrics_manager)
        
        # Add logging middleware
        if self.logger_manager:
            from .middleware import add_logging_middleware
            add_logging_middleware(app, self.logger_manager)
        
        logger = self.logger_manager.get_logger("monitoring.setup")
        logger.info("FastAPI application instrumented with monitoring")
    
    async def shutdown(self) -> None:
        """Shutdown monitoring system gracefully."""
        
        if not self.initialized:
            return
        
        logger = self.logger_manager.get_logger("monitoring.setup")
        logger.info("Shutting down monitoring system")
        
        # Stop performance monitoring
        if self.performance_monitor:
            await self.performance_monitor.stop_monitoring()
        
        # Clear logging context
        if self.logger_manager:
            self.logger_manager.clear_global_context()
        
        self.initialized = False
        logger.info("Monitoring system shutdown complete")
    
    def get_system_status(self) -> dict:
        """Get monitoring system status."""
        
        status = {
            "initialized": self.initialized,
            "components": {
                "logging": self.logger_manager is not None,
                "metrics": self.metrics_manager is not None,
                "tracing": self.tracing_manager is not None,
                "performance_monitoring": self.performance_monitor is not None,
                "alerting": self.alert_manager is not None
            }
        }
        
        if self.alert_manager:
            status["alert_stats"] = self.alert_manager.get_alert_stats()
        
        if self.performance_monitor:
            status["threshold_status"] = self.performance_monitor.get_threshold_status()
        
        return status


# Global monitoring system instance
_monitoring_system: Optional[MonitoringSystem] = None


async def initialize_monitoring_system() -> MonitoringSystem:
    """Initialize the global monitoring system."""
    
    global _monitoring_system
    
    if not _monitoring_system:
        _monitoring_system = MonitoringSystem()
        await _monitoring_system.initialize()
    
    return _monitoring_system


def get_monitoring_system() -> MonitoringSystem:
    """Get the global monitoring system instance."""
    
    if not _monitoring_system:
        raise RuntimeError("Monitoring system not initialized. Call initialize_monitoring_system() first.")
    
    return _monitoring_system


async def shutdown_monitoring_system() -> None:
    """Shutdown the global monitoring system."""
    
    global _monitoring_system
    
    if _monitoring_system:
        await _monitoring_system.shutdown()
        _monitoring_system = None