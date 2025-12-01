"""Evacuation Route Agent - Finds safest evacuation routes using TomTom Maps."""

from typing import Dict, Any, List
from core.agent_base import BaseAgent
from tools.tomtom_tools import TomTomMapsTool


class EvacuationRouteAgent(BaseAgent):
    """Agent that finds safest evacuation routes."""

    def __init__(self, memory=None):
        """Initialize evacuation route agent."""
        tomtom_tool = TomTomMapsTool()
        super().__init__(
            name="evacuation_route_agent",
            description="Finds safest evacuation routes using TomTom Maps API",
            tools=[tomtom_tool],
            memory=memory,
        )

    async def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Find evacuation routes from danger zone to safe locations.

        Expected context:
            - start_latitude: float
            - start_longitude: float
            - safe_locations: list of dicts with lat/lon (optional)
            - avoid_hazards: list (optional, e.g., ["flooded_areas", "fire_zones"])

        Returns:
            Evacuation route information
        """
        start_lat = context.get("start_latitude") or context.get("latitude")
        start_lon = context.get("start_longitude") or context.get("longitude")
        safe_locations = context.get("safe_locations", [])
        avoid_hazards = context.get("avoid_hazards", [])

        if not start_lat or not start_lon:
            raise ValueError("Start coordinates are required")

        tomtom_tool = self.tools[0]

        # If no safe locations provided, search for nearby shelters
        if not safe_locations:
            shelters = await tomtom_tool.search_nearby_places(
                start_lat, start_lon, "shelter", radius_meters=50000, limit=5
            )
            safe_locations = [
                {"latitude": s["lat"], "longitude": s["lon"], "name": s["name"]}
                for s in shelters
            ]

        # Calculate routes to each safe location
        routes = []
        for safe_loc in safe_locations:
            end_lat = safe_loc["latitude"]
            end_lon = safe_loc["longitude"]

            try:
                # Calculate primary route
                route = await tomtom_tool.calculate_route(
                    start_lat,
                    start_lon,
                    end_lat,
                    end_lon,
                    route_type="fastest",
                    avoid=["tollRoads"] if "tollRoads" not in avoid_hazards else [],
                )

                # Get alternative routes
                alternatives = await tomtom_tool.find_alternative_routes(
                    start_lat, start_lon, end_lat, end_lon, max_alternatives=2
                )

                routes.append({
                    "destination": {
                        "name": safe_loc.get("name", "Safe Location"),
                        "latitude": end_lat,
                        "longitude": end_lon,
                    },
                    "primary_route": route,
                    "alternative_routes": alternatives,
                    "distance_km": route["distance_meters"] / 1000,
                    "duration_minutes": route["duration_seconds"] / 60,
                })

            except Exception as e:
                self.logger.warning("route_calculation_failed", destination=safe_loc, error=str(e))
                continue

        # Sort routes by distance (shortest first)
        routes.sort(key=lambda x: x["distance_km"])

        # Generate recommendations
        recommendations = []
        if routes:
            best_route = routes[0]
            recommendations.append(f"Primary evacuation route: {best_route['distance_km']:.1f} km, {best_route['duration_minutes']:.0f} minutes")
            if len(routes) > 1:
                recommendations.append(f"{len(routes)} alternative routes available")
        else:
            recommendations.append("No safe routes found - seek immediate shelter")

        return {
            "start_location": {"latitude": start_lat, "longitude": start_lon},
            "routes": routes,
            "recommended_route": routes[0] if routes else None,
            "recommendations": recommendations,
            "safe_locations_count": len(safe_locations),
        }


