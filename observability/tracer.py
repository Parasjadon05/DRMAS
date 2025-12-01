"""Tracing for agent execution."""

from typing import Dict, Any, Optional
from datetime import datetime
import structlog

logger = structlog.get_logger()


class Tracer:
    """Tracer for tracking agent execution and performance."""

    def __init__(self):
        """Initialize tracer."""
        self.traces: Dict[str, Dict[str, Any]] = {}
        self.logger = logger.bind(component="tracer")

    def start_trace(self, trace_id: str, operation: str, metadata: Optional[Dict[str, Any]] = None):
        """
        Start a trace.

        Args:
            trace_id: Unique trace identifier
            operation: Operation name
            metadata: Optional metadata
        """
        self.traces[trace_id] = {
            "trace_id": trace_id,
            "operation": operation,
            "start_time": datetime.utcnow(),
            "metadata": metadata or {},
            "spans": [],
        }
        self.logger.info("trace_started", trace_id=trace_id, operation=operation)

    def add_span(
        self,
        trace_id: str,
        span_name: str,
        agent_name: Optional[str] = None,
        duration: Optional[float] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ):
        """
        Add a span to a trace.

        Args:
            trace_id: Trace identifier
            span_name: Span name
            agent_name: Optional agent name
            duration: Optional duration in seconds
            metadata: Optional metadata
        """
        if trace_id not in self.traces:
            self.start_trace(trace_id, "unknown")

        span = {
            "span_name": span_name,
            "agent_name": agent_name,
            "duration": duration,
            "timestamp": datetime.utcnow().isoformat(),
            "metadata": metadata or {},
        }

        self.traces[trace_id]["spans"].append(span)
        self.logger.info(
            "span_added",
            trace_id=trace_id,
            span_name=span_name,
            agent=agent_name,
            duration=duration,
        )

    def end_trace(self, trace_id: str, status: str = "success", metadata: Optional[Dict[str, Any]] = None):
        """
        End a trace.

        Args:
            trace_id: Trace identifier
            status: Trace status (success, error, etc.)
            metadata: Optional metadata
        """
        if trace_id not in self.traces:
            return

        trace = self.traces[trace_id]
        trace["end_time"] = datetime.utcnow()
        trace["duration"] = (trace["end_time"] - trace["start_time"]).total_seconds()
        trace["status"] = status

        if metadata:
            trace["metadata"].update(metadata)

        self.logger.info(
            "trace_ended",
            trace_id=trace_id,
            duration=trace["duration"],
            status=status,
            spans_count=len(trace["spans"]),
        )

    def get_trace(self, trace_id: str) -> Optional[Dict[str, Any]]:
        """Get trace by ID."""
        return self.traces.get(trace_id)

    def get_all_traces(self) -> Dict[str, Dict[str, Any]]:
        """Get all traces."""
        return self.traces.copy()


