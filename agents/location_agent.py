"""Location Agent - Identifies affected districts and coordinates."""

from typing import Dict, Any, List
from core.agent_base import BaseAgent
from tools.tomtom_tools import TomTomMapsTool


class LocationAgent(BaseAgent):
    """Agent that identifies affected locations and districts."""

    def __init__(self, memory=None):
        """Initialize location agent."""
        tomtom_tool = TomTomMapsTool()
        super().__init__(
            name="location_agent",
            description="Identifies affected districts, coordinates, and nearby resources",
            tools=[tomtom_tool],
            memory=memory,
        )

    async def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Identify affected locations and nearby resources.

        Expected context:
            - latitude: float
            - longitude: float
            - radius_km: float (optional, default 10)
            - resource_types: list (optional, e.g., ["hospital", "shelter"])

        Returns:
            Location information and nearby resources
        """
        lat = context.get("latitude")
        lon = context.get("longitude")
        radius_km = context.get("radius_km", 10)
        resource_types = context.get("resource_types", ["hospital", "shelter", "evacuation center"])

        if not lat or not lon:
            raise ValueError("Latitude and longitude are required")

        tomtom_tool = self.tools[0]

        # Geocode to get address (if needed)
        location_info = {
            "coordinates": {"latitude": lat, "longitude": lon},
            "radius_km": radius_km,
        }

        # Find nearby resources
        nearby_resources = {}
        for resource_type in resource_types:
            try:
                places = await tomtom_tool.search_nearby_places(
                    lat, lon, resource_type, radius_meters=radius_km * 1000, limit=10
                )
                nearby_resources[resource_type] = places
            except Exception as e:
                self.logger.warning(f"Failed to find {resource_type}", error=str(e))
                nearby_resources[resource_type] = []

        # Determine affected area (simplified - would use actual district boundaries)
        affected_area = {
            "center": {"latitude": lat, "longitude": lon},
            "radius_km": radius_km,
            "estimated_population": "Unknown",  # Would integrate with census data
        }

        return {
            "location": location_info,
            "affected_area": affected_area,
            "nearby_resources": nearby_resources,
            "resource_count": {
                resource_type: len(places)
                for resource_type, places in nearby_resources.items()
            },
        }


