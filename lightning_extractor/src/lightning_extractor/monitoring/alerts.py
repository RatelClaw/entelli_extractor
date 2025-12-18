"""
Alert management and notification system.

Handles performance threshold violations and system alerts
with configurable notification channels.
"""

import asyncio
import json
import time
from typing import Dict, Any, Optional, List, Callable, Protocol
from dataclasses import dataclass, field
from enum import Enum
from abc import ABC, abstractmethod

from .performance import PerformanceThreshold, PerformanceMetric, Severity


class AlertChannel(str, Enum):
    """Available alert notification channels."""
    LOG = "log"
    EMAIL = "email"
    SLACK = "slack"
    WEBHOOK = "webhook"
    CONSOLE = "console"


@dataclass
class AlertRule:
    """Defines when and how to send alerts."""
    name: str
    threshold_names: List[str]  # Threshold names that trigger this rule
    channels: List[AlertChannel]
    severity_filter: Optional[Severity] = None  # Only alert on this severity or higher
    cooldown_seconds: int = 300  # Minimum time between alerts for same threshold
    enabled: bool = True
    last_alert_time: Dict[str, float] = field(default_factory=dict, init=False)


@dataclass
class Alert:
    """Represents an alert notification."""
    id: str
    timestamp: float
    severity: Severity
    threshold_name: str
    metric_name: str
    metric_value: float
    threshold_value: float
    message: str
    labels: Dict[str, str] = field(default_factory=dict)
    resolved: bool = False
    resolved_at: Optional[float] = None


class AlertNotifier(Protocol):
    """Protocol for alert notification implementations."""
    
    async def send_alert(self, alert: Alert) -> bool:
        """Send alert notification. Returns True if successful."""
        ...


class ConsoleNotifier:
    """Console/stdout alert notifier."""
    
    async def send_alert(self, alert: Alert) -> bool:
        """Send alert to console."""
        try:
            timestamp_str = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(alert.timestamp))
            
            print(f"\n🚨 ALERT [{alert.severity.value.upper()}] - {timestamp_str}")
            print(f"   ID: {alert.id}")
            print(f"   Threshold: {alert.threshold_name}")
            print(f"   Metric: {alert.metric_name} = {alert.metric_value}")
            print(f"   Threshold Value: {alert.threshold_value}")
            print(f"   Message: {alert.message}")
            
            if alert.labels:
                print(f"   Labels: {alert.labels}")
            
            print("-" * 60)
            
            return True
            
        except Exception as e:
            print(f"Failed to send console alert: {e}")
            return False


class LogNotifier:
    """Structured log alert notifier."""
    
    def __init__(self, logger=None):
        self.logger = logger
    
    async def send_alert(self, alert: Alert) -> bool:
        """Send alert to structured logs."""
        try:
            alert_data = {
                "alert_id": alert.id,
                "timestamp": alert.timestamp,
                "severity": alert.severity.value,
                "threshold_name": alert.threshold_name,
                "metric_name": alert.metric_name,
                "metric_value": alert.metric_value,
                "threshold_value": alert.threshold_value,
                "message": alert.message,
                "labels": alert.labels,
                "resolved": alert.resolved,
                "resolved_at": alert.resolved_at
            }
            
            if self.logger:
                if alert.severity in [Severity.ERROR, Severity.CRITICAL]:
                    self.logger.error("Performance alert triggered", extra=alert_data)
                elif alert.severity == Severity.WARNING:
                    self.logger.warning("Performance alert triggered", extra=alert_data)
                else:
                    self.logger.info("Performance alert triggered", extra=alert_data)
            else:
                # Fallback to print with JSON format
                print(f"ALERT: {json.dumps(alert_data, indent=2)}")
            
            return True
            
        except Exception as e:
            print(f"Failed to send log alert: {e}")
            return False


class WebhookNotifier:
    """Webhook alert notifier."""
    
    def __init__(self, webhook_url: str, headers: Optional[Dict[str, str]] = None):
        self.webhook_url = webhook_url
        self.headers = headers or {"Content-Type": "application/json"}
    
    async def send_alert(self, alert: Alert) -> bool:
        """Send alert via webhook."""
        try:
            import httpx
            
            payload = {
                "alert_id": alert.id,
                "timestamp": alert.timestamp,
                "severity": alert.severity.value,
                "threshold_name": alert.threshold_name,
                "metric_name": alert.metric_name,
                "metric_value": alert.metric_value,
                "threshold_value": alert.threshold_value,
                "message": alert.message,
                "labels": alert.labels,
                "resolved": alert.resolved,
                "resolved_at": alert.resolved_at
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.webhook_url,
                    json=payload,
                    headers=self.headers,
                    timeout=10.0
                )
                
                return response.status_code < 400
                
        except Exception as e:
            print(f"Failed to send webhook alert: {e}")
            return False


class AlertManager:
    """Manages alert rules, notifications, and alert lifecycle."""
    
    def __init__(self):
        self.rules: Dict[str, AlertRule] = {}
        self.notifiers: Dict[AlertChannel, AlertNotifier] = {}
        self.active_alerts: Dict[str, Alert] = {}
        self.alert_history: List[Alert] = []
        self.max_history_size = 1000
        
        # Initialize default notifiers
        self._initialize_default_notifiers()
        
        # Initialize default alert rules
        self._initialize_default_rules()
    
    def _initialize_default_notifiers(self) -> None:
        """Initialize default alert notifiers."""
        self.notifiers[AlertChannel.CONSOLE] = ConsoleNotifier()
        self.notifiers[AlertChannel.LOG] = LogNotifier()
    
    def _initialize_default_rules(self) -> None:
        """Initialize default alert rules."""
        
        # Critical system alerts
        self.add_rule(AlertRule(
            name="critical_system_alerts",
            threshold_names=[
                "memory_usage",
                "cpu_usage",
                "error_rate_1min"
            ],
            channels=[AlertChannel.CONSOLE, AlertChannel.LOG],
            severity_filter=Severity.ERROR,
            cooldown_seconds=60
        ))
        
        # Performance warnings
        self.add_rule(AlertRule(
            name="performance_warnings",
            threshold_names=[
                "request_latency_p95",
                "llm_latency_avg",
                "cache_hit_rate",
                "processing_queue_size"
            ],
            channels=[AlertChannel.LOG],
            severity_filter=Severity.WARNING,
            cooldown_seconds=300
        ))
        
        # All critical alerts
        self.add_rule(AlertRule(
            name="critical_alerts",
            threshold_names=["*"],  # All thresholds
            channels=[AlertChannel.CONSOLE, AlertChannel.LOG],
            severity_filter=Severity.CRITICAL,
            cooldown_seconds=30
        ))
    
    def add_notifier(self, channel: AlertChannel, notifier: AlertNotifier) -> None:
        """Add custom alert notifier."""
        self.notifiers[channel] = notifier
    
    def add_rule(self, rule: AlertRule) -> None:
        """Add alert rule."""
        self.rules[rule.name] = rule
    
    def remove_rule(self, name: str) -> None:
        """Remove alert rule."""
        self.rules.pop(name, None)
    
    def _generate_alert_id(self, threshold: PerformanceThreshold, metric: PerformanceMetric) -> str:
        """Generate unique alert ID."""
        return f"{threshold.name}_{metric.name}_{int(metric.timestamp)}"
    
    def _should_send_alert(self, rule: AlertRule, threshold: PerformanceThreshold) -> bool:
        """Check if alert should be sent based on cooldown and filters."""
        
        # Check severity filter
        if rule.severity_filter:
            severity_levels = {
                Severity.INFO: 0,
                Severity.WARNING: 1,
                Severity.ERROR: 2,
                Severity.CRITICAL: 3
            }
            
            if severity_levels[threshold.severity] < severity_levels[rule.severity_filter]:
                return False
        
        # Check cooldown
        last_alert_time = rule.last_alert_time.get(threshold.name, 0)
        current_time = time.time()
        
        if current_time - last_alert_time < rule.cooldown_seconds:
            return False
        
        return True
    
    async def handle_threshold_violation(
        self,
        threshold: PerformanceThreshold,
        metric: PerformanceMetric
    ) -> None:
        """Handle threshold violation by creating and sending alerts."""
        
        # Create alert
        alert_id = self._generate_alert_id(threshold, metric)
        
        alert = Alert(
            id=alert_id,
            timestamp=metric.timestamp,
            severity=threshold.severity,
            threshold_name=threshold.name,
            metric_name=metric.name,
            metric_value=metric.value,
            threshold_value=threshold.value,
            message=f"{threshold.description} (current: {metric.value}, threshold: {threshold.value})",
            labels=metric.labels
        )
        
        # Store active alert
        self.active_alerts[alert_id] = alert
        
        # Add to history
        self.alert_history.append(alert)
        if len(self.alert_history) > self.max_history_size:
            self.alert_history.pop(0)
        
        # Find applicable rules and send notifications
        for rule in self.rules.values():
            if not rule.enabled:
                continue
            
            # Check if threshold matches rule
            if (threshold.name in rule.threshold_names or 
                "*" in rule.threshold_names):
                
                if self._should_send_alert(rule, threshold):
                    # Send alert through configured channels
                    await self._send_alert_through_channels(alert, rule.channels)
                    
                    # Update last alert time
                    rule.last_alert_time[threshold.name] = time.time()
    
    async def _send_alert_through_channels(
        self,
        alert: Alert,
        channels: List[AlertChannel]
    ) -> None:
        """Send alert through specified channels."""
        
        tasks = []
        
        for channel in channels:
            notifier = self.notifiers.get(channel)
            if notifier:
                task = asyncio.create_task(notifier.send_alert(alert))
                tasks.append(task)
        
        if tasks:
            # Send all notifications concurrently
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Log any failures
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    print(f"Failed to send alert via {channels[i]}: {result}")
    
    async def resolve_alert(self, alert_id: str) -> bool:
        """Mark alert as resolved."""
        
        alert = self.active_alerts.get(alert_id)
        if not alert:
            return False
        
        alert.resolved = True
        alert.resolved_at = time.time()
        
        # Remove from active alerts
        self.active_alerts.pop(alert_id, None)
        
        return True
    
    def get_active_alerts(self) -> List[Alert]:
        """Get all active (unresolved) alerts."""
        return list(self.active_alerts.values())
    
    def get_alert_history(self, limit: Optional[int] = None) -> List[Alert]:
        """Get alert history."""
        if limit:
            return self.alert_history[-limit:]
        return self.alert_history.copy()
    
    def get_alert_stats(self) -> Dict[str, Any]:
        """Get alert statistics."""
        
        total_alerts = len(self.alert_history)
        active_alerts = len(self.active_alerts)
        
        # Count by severity
        severity_counts = {}
        for alert in self.alert_history:
            severity = alert.severity.value
            severity_counts[severity] = severity_counts.get(severity, 0) + 1
        
        # Count by threshold
        threshold_counts = {}
        for alert in self.alert_history:
            threshold = alert.threshold_name
            threshold_counts[threshold] = threshold_counts.get(threshold, 0) + 1
        
        return {
            "total_alerts": total_alerts,
            "active_alerts": active_alerts,
            "severity_distribution": severity_counts,
            "threshold_distribution": threshold_counts,
            "rules_configured": len(self.rules),
            "notifiers_configured": len(self.notifiers)
        }
    
    def configure_webhook_notifier(
        self,
        webhook_url: str,
        headers: Optional[Dict[str, str]] = None
    ) -> None:
        """Configure webhook notifier."""
        self.notifiers[AlertChannel.WEBHOOK] = WebhookNotifier(webhook_url, headers)
    
    def test_alert_system(self) -> None:
        """Send test alert to verify configuration."""
        
        test_alert = Alert(
            id="test_alert_" + str(int(time.time())),
            timestamp=time.time(),
            severity=Severity.INFO,
            threshold_name="test_threshold",
            metric_name="test_metric",
            metric_value=1.0,
            threshold_value=0.5,
            message="This is a test alert to verify alert system configuration",
            labels={"test": "true"}
        )
        
        # Send through all configured channels
        asyncio.create_task(
            self._send_alert_through_channels(
                test_alert,
                list(self.notifiers.keys())
            )
        )


# Global alert manager instance
_alert_manager: Optional[AlertManager] = None


def get_alert_manager() -> AlertManager:
    """Get the global alert manager instance."""
    global _alert_manager
    
    if not _alert_manager:
        _alert_manager = AlertManager()
    
    return _alert_manager


def initialize_alerting() -> AlertManager:
    """Initialize alert management."""
    return get_alert_manager()