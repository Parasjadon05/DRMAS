"""Metrics collection for agent performance."""

from typing import Dict, Any, List, Optional
from datetime import datetime
from collections import defaultdict
import structlog

logger = structlog.get_logger()


class MetricsCollector:
    """Collects metrics for agent performance and system health."""

    def __init__(self):
        """Initialize metrics collector."""
        self.metrics: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        self.counters: Dict[str, int] = defaultdict(int)
        self.logger = logger.bind(component="metrics")

    def record_metric(
        self,
        metric_name: str,
        value: float,
        tags: Optional[Dict[str, str]] = None,
        timestamp: Optional[datetime] = None,
    ):
        """
        Record a metric.

        Args:
            metric_name: Name of the metric
            value: Metric value
            tags: Optional tags
            timestamp: Optional timestamp
        """
        metric = {
            "name": metric_name,
            "value": value,
            "tags": tags or {},
            "timestamp": (timestamp or datetime.utcnow()).isoformat(),
        }

        self.metrics[metric_name].append(metric)
        self.logger.debug("metric_recorded", metric_name=metric_name, value=value)

    def increment_counter(self, counter_name: str, value: int = 1, tags: Optional[Dict[str, str]] = None):
        """
        Increment a counter.

        Args:
            counter_name: Name of the counter
            value: Value to increment by
            tags: Optional tags
        """
        key = f"{counter_name}:{str(tags) if tags else 'default'}"
        self.counters[key] += value
        self.logger.debug("counter_incremented", counter_name=counter_name, value=value)

    def record_agent_execution(
        self,
        agent_name: str,
        duration: float,
        status: str,
        error: Optional[str] = None,
    ):
        """
        Record agent execution metrics.

        Args:
            agent_name: Name of the agent
            duration: Execution duration in seconds
            status: Execution status
            error: Optional error message
        """
        self.record_metric(
            "agent_execution_duration",
            duration,
            tags={"agent": agent_name, "status": status},
        )

        self.increment_counter(
            "agent_executions",
            tags={"agent": agent_name, "status": status},
        )

        if error:
            self.increment_counter(
                "agent_errors",
                tags={"agent": agent_name},
            )

    def get_metrics_summary(self) -> Dict[str, Any]:
        """Get summary of all metrics."""
        summary = {
            "counters": dict(self.counters),
            "metric_counts": {name: len(values) for name, values in self.metrics.items()},
        }

        # Calculate averages for duration metrics
        duration_metrics = {
            name: values
            for name, values in self.metrics.items()
            if "duration" in name.lower()
        }

        for metric_name, values in duration_metrics.items():
            if values:
                avg_value = sum(m["value"] for m in values) / len(values)
                summary[f"{metric_name}_average"] = avg_value

        return summary

    def get_agent_metrics(self, agent_name: str) -> Dict[str, Any]:
        """Get metrics for a specific agent."""
        agent_metrics = {
            "executions": 0,
            "errors": 0,
            "average_duration": 0.0,
        }

        # Count executions
        for counter_key, count in self.counters.items():
            if agent_name in counter_key and "agent_executions" in counter_key:
                if "status=success" in counter_key:
                    agent_metrics["executions"] += count

        # Count errors
        for counter_key, count in self.counters.items():
            if agent_name in counter_key and "agent_errors" in counter_key:
                agent_metrics["errors"] += count

        # Calculate average duration
        durations = [
            m["value"]
            for metrics_list in self.metrics.values()
            for m in metrics_list
            if m.get("tags", {}).get("agent") == agent_name and "duration" in m["name"]
        ]

        if durations:
            agent_metrics["average_duration"] = sum(durations) / len(durations)

        return agent_metrics

