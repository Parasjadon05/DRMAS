"""Memory Agent - Stores and retrieves historical disaster data."""

from typing import Dict, Any, List, Optional
from core.agent_base import BaseAgent
from core.memory_bank import MemoryBank


class MemoryAgent(BaseAgent):
    """Agent that manages historical disaster data storage and retrieval."""

    def __init__(self, memory_bank: Optional[MemoryBank] = None):
        """Initialize memory agent."""
        super().__init__(
            name="memory_agent",
            description="Stores and retrieves historical disaster data for pattern analysis",
            memory=memory_bank,
        )
        self.memory_bank = memory_bank

    async def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Store or retrieve disaster data from memory.

        Expected context:
            - action: str ("store" or "retrieve")
            - event_type: str (for storing)
            - location: dict (for storing/retrieving)
            - severity: str (for storing)
            - event_data: dict (for storing)
            - days_back: int (for retrieving, default 30)

        Returns:
            Memory operation result
        """
        action = context.get("action", "retrieve")
        location = context.get("location", {})

        if not self.memory_bank:
            return {
                "status": "error",
                "message": "Memory bank not initialized",
            }

        if action == "store":
            # Store a disaster event
            event_type = context.get("event_type")
            severity = context.get("severity", "medium")
            event_data = context.get("event_data", {})

            if not event_type or not location:
                return {
                    "status": "error",
                    "message": "event_type and location are required for storing",
                }

            event_id = await self.memory_bank.store_disaster_event(
                event_type=event_type,
                location=location,
                severity=severity,
                data=event_data,
            )

            return {
                "status": "success",
                "action": "stored",
                "event_id": event_id,
                "event_type": event_type,
            }

        elif action == "retrieve":
            # Retrieve historical events
            event_type = context.get("event_type")
            days_back = context.get("days_back", 30)
            severity = context.get("severity")

            events = await self.memory_bank.retrieve_historical_events(
                event_type=event_type,
                location=location,
                days_back=days_back,
                severity=severity,
            )

            # Analyze patterns
            pattern_analysis = {}
            if events:
                event_types = [e.get("event_type") for e in events]
                severities = [e.get("severity") for e in events]

                pattern_analysis = {
                    "total_events": len(events),
                    "event_types": {et: event_types.count(et) for et in set(event_types)},
                    "severity_distribution": {s: severities.count(s) for s in set(severities)},
                    "frequency_trend": "increasing" if len(events) > 10 else "stable",
                }

            return {
                "status": "success",
                "action": "retrieved",
                "events": events,
                "pattern_analysis": pattern_analysis,
                "count": len(events),
            }

        else:
            return {
                "status": "error",
                "message": f"Unknown action: {action}. Use 'store' or 'retrieve'",
            }


