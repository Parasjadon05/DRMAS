"""Volunteer Agent - Coordinates volunteer tasks and assignments."""

from typing import Dict, Any, List
from core.agent_base import BaseAgent


class VolunteerAgent(BaseAgent):
    """Agent that coordinates volunteer tasks and assignments."""

    def __init__(self, memory=None):
        """Initialize volunteer agent."""
        super().__init__(
            name="volunteer_agent",
            description="Coordinates volunteer tasks, assignments, and resource allocation",
            memory=memory,
        )

    async def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Coordinate volunteer tasks based on disaster needs.

        Expected context:
            - disaster_type: str
            - risk_level: str
            - location: dict
            - required_tasks: list (optional)
            - available_volunteers: int (optional)

        Returns:
            Volunteer coordination plan
        """
        disaster_type = context.get("disaster_type", "general")
        risk_level = context.get("risk_level", "low")
        location = context.get("location", {})
        required_tasks = context.get("required_tasks", [])
        available_volunteers = context.get("available_volunteers", 50)

        # Generate task list based on disaster type
        if not required_tasks:
            if disaster_type == "fire":
                required_tasks = [
                    "Evacuation assistance",
                    "Traffic control",
                    "Information distribution",
                    "Shelter setup",
                    "First aid support",
                ]
            elif disaster_type == "flood":
                required_tasks = [
                    "Sandbagging",
                    "Evacuation assistance",
                    "Shelter management",
                    "Food distribution",
                    "Medical support",
                ]
            elif disaster_type == "air_quality":
                required_tasks = [
                    "Mask distribution",
                    "Information distribution",
                    "Vulnerable population assistance",
                    "Shelter coordination",
                ]
            else:
                required_tasks = [
                    "General assistance",
                    "Information distribution",
                    "Resource coordination",
                ]

        # Assign volunteers to tasks
        volunteers_per_task = max(1, available_volunteers // len(required_tasks))
        task_assignments = []

        for i, task in enumerate(required_tasks):
            # Prioritize critical tasks
            priority = "high" if i < 2 else "medium"
            if risk_level == "critical":
                priority = "critical"

            task_assignments.append({
                "task": task,
                "assigned_volunteers": volunteers_per_task,
                "priority": priority,
                "location": location,
                "estimated_duration_hours": 4 if priority == "critical" else 8,
            })

        # Generate coordination recommendations
        recommendations = []
        if risk_level in ["high", "critical"]:
            recommendations.append("Activate volunteer coordination center")
            recommendations.append("Establish communication channels")
            recommendations.append("Provide safety briefings to all volunteers")
        if risk_level == "critical":
            recommendations.append("Request additional volunteers from neighboring areas")
            recommendations.append("24/7 volunteer coordination required")

        return {
            "disaster_type": disaster_type,
            "risk_level": risk_level,
            "total_volunteers": available_volunteers,
            "tasks": task_assignments,
            "recommendations": recommendations,
            "coordination_status": "active" if risk_level in ["high", "critical"] else "standby",
        }


