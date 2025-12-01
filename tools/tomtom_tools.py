"""TomTom Maps integration tools for route planning and geospatial analysis using Google ADK."""

import os
from typing import Dict, Any, Optional, List
import httpx
from dotenv import load_dotenv
import structlog

load_dotenv()
logger = structlog.get_logger()

# Use Google ADK's BaseTool if available
try:
    from google.adk.tools import BaseTool as ADKBaseTool
    ADK_AVAILABLE = True
except ImportError:
    ADK_AVAILABLE = False
    ADKBaseTool = object


class TomTomMapsTool(ADKBaseTool if ADK_AVAILABLE else object):
    """Tool for interacting with TomTom Maps API using Google ADK BaseTool."""
    
    if ADK_AVAILABLE:
        name = "tomtom_maps"
        description = "Calculate routes, find nearby places, and geocode addresses using TomTom Maps API"

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize TomTom Maps tool using Google ADK BaseTool.

        Args:
            api_key: TomTom API key (defaults to env variable)
        """
        self.api_key = api_key or os.getenv("TOMTOM_API_KEY")
        if not self.api_key:
            raise ValueError(
                "TOMTOM_API_KEY not configured. Please set it in your .env file.\n"
                "Get a free API key at https://developer.tomtom.com/"
            )
        
        if ADK_AVAILABLE:
            super().__init__(
                name="tomtom_maps",
                description="Calculate routes, find nearby places, and geocode addresses using TomTom Maps API"
            )
        
        self.base_url = "https://api.tomtom.com"
        self.logger = logger.bind(component="tomtom_tool")

    async def calculate_route(
        self,
        start_lat: float,
        start_lon: float,
        end_lat: float,
        end_lon: float,
        route_type: str = "fastest",
        avoid: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Calculate route between two points.

        Args:
            start_lat: Start latitude
            start_lon: Start longitude
            end_lat: End latitude
            end_lon: End longitude
            route_type: Route type (fastest, shortest, eco, thrilling)
            avoid: List of features to avoid (e.g., ['tollRoads', 'ferries'])

        Returns:
            Route information dictionary
        """
        url = f"{self.base_url}/routing/1/calculateRoute/{start_lat},{start_lon}:{end_lat},{end_lon}/json"
        
        params = {
            "key": self.api_key,
            "routeType": route_type,
        }

        if avoid:
            params["avoid"] = ",".join(avoid)

        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(url, params=params, timeout=30.0)
                response.raise_for_status()
                data = response.json()

            route = data.get("routes", [{}])[0]
            summary = route.get("summary", {})

            result = {
                "distance_meters": summary.get("lengthInMeters", 0),
                "duration_seconds": summary.get("travelTimeInSeconds", 0),
                "route_type": route_type,
                "waypoints": [
                    {"lat": start_lat, "lon": start_lon},
                    {"lat": end_lat, "lon": end_lon},
                ],
                "legs": route.get("legs", []),
            }

            self.logger.info(
                "route_calculated",
                distance_km=result["distance_meters"] / 1000,
                duration_min=result["duration_seconds"] / 60,
            )

            return result

        except Exception as e:
            self.logger.error("route_calculation_failed", error=str(e))
            raise

    async def find_alternative_routes(
        self,
        start_lat: float,
        start_lon: float,
        end_lat: float,
        end_lon: float,
        max_alternatives: int = 3,
    ) -> List[Dict[str, Any]]:
        """
        Find alternative routes between two points.

        Args:
            start_lat: Start latitude
            start_lon: Start longitude
            end_lat: End latitude
            end_lon: End longitude
            max_alternatives: Maximum number of alternative routes

        Returns:
            List of alternative routes
        """
        url = f"{self.base_url}/routing/1/calculateRoute/{start_lat},{start_lon}:{end_lat},{end_lon}/json"
        
        params = {
            "key": self.api_key,
            "maxAlternatives": max_alternatives,
        }

        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(url, params=params, timeout=30.0)
                response.raise_for_status()
                data = response.json()

            routes = []
            for route in data.get("routes", []):
                summary = route.get("summary", {})
                routes.append({
                    "distance_meters": summary.get("lengthInMeters", 0),
                    "duration_seconds": summary.get("travelTimeInSeconds", 0),
                    "legs": route.get("legs", []),
                })

            self.logger.info("alternative_routes_found", count=len(routes))
            return routes

        except Exception as e:
            self.logger.error("alternative_routes_failed", error=str(e))
            raise

    async def search_nearby_places(
        self,
        lat: float,
        lon: float,
        query: str,
        radius_meters: int = 5000,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        """
        Search for nearby places.

        Args:
            lat: Latitude
            lon: Longitude
            query: Search query (e.g., "hospital", "shelter", "evacuation center")
            radius_meters: Search radius in meters
            limit: Maximum number of results

        Returns:
            List of nearby places
        """
        url = f"{self.base_url}/search/2/search/{query}.json"
        
        params = {
            "key": self.api_key,
            "lat": lat,
            "lon": lon,
            "radius": radius_meters,
            "limit": limit,
        }

        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(url, params=params, timeout=30.0)
                response.raise_for_status()
                data = response.json()

            results = []
            for result in data.get("results", []):
                position = result.get("position", {})
                results.append({
                    "name": result.get("poi", {}).get("name", "Unknown"),
                    "category": result.get("poi", {}).get("categories", [""])[0],
                    "lat": position.get("lat"),
                    "lon": position.get("lon"),
                    "distance_meters": result.get("dist", 0),
                })

            self.logger.info("nearby_places_found", query=query, count=len(results))
            return results

        except Exception as e:
            self.logger.error("nearby_places_search_failed", error=str(e))
            raise

    async def geocode_address(self, address: str) -> Dict[str, float]:
        """
        Geocode an address to coordinates.

        Args:
            address: Address string

        Returns:
            Dictionary with lat and lon
        """
        url = f"{self.base_url}/search/2/geocode/{address}.json"
        
        params = {
            "key": self.api_key,
        }

        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(url, params=params, timeout=30.0)
                response.raise_for_status()
                data = response.json()

            results = data.get("results", [])
            if not results:
                raise ValueError(f"Address not found: {address}")

            position = results[0].get("position", {})
            result = {
                "lat": position.get("lat"),
                "lon": position.get("lon"),
            }

            self.logger.info("address_geocoded", address=address)
            return result

        except Exception as e:
            self.logger.error("geocoding_failed", address=address, error=str(e))
            raise

