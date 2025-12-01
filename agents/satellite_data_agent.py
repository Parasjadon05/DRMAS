"""Satellite Data Agent - Fetches weather, NDVI, and rainfall data."""

from typing import Dict, Any
from core.agent_base import BaseAgent
from tools.data_fetching_tools import WeatherDataTool, SatelliteDataTool


class SatelliteDataAgent(BaseAgent):
    """Agent responsible for fetching satellite and environmental data."""

    def __init__(self, memory=None):
        """Initialize satellite data agent with tools."""
        weather_tool = WeatherDataTool()
        # Pass weather API key to satellite tool for rainfall/soil moisture estimation
        import os
        from dotenv import load_dotenv
        load_dotenv()
        weather_api_key = os.getenv("WEATHER_API_KEY")
        satellite_tool = SatelliteDataTool(weather_api_key=weather_api_key)
        
        super().__init__(
            name="satellite_data_agent",
            description="Fetches weather, NDVI, rainfall, and soil moisture data from various sources",
            tools=[weather_tool, satellite_tool],
            memory=memory,
        )

    async def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Fetch satellite and environmental data.

        Expected context:
            - latitude: float
            - longitude: float
            - data_types: list of strings (optional, defaults to all)

        Returns:
            Dictionary with fetched data
        """
        lat = context.get("latitude")
        lon = context.get("longitude")
        data_types = context.get("data_types", ["weather", "ndvi", "rainfall", "soil_moisture"])

        if not lat or not lon:
            raise ValueError("Latitude and longitude are required")

        weather_tool = self.tools[0]
        satellite_tool = self.tools[1]

        results = {}

        # Fetch weather data
        if "weather" in data_types:
            weather_data = await weather_tool.get_current_weather(lat, lon)
            forecast_data = await weather_tool.get_forecast(lat, lon, days=5)
            results["weather"] = {
                "current": weather_data,
                "forecast": forecast_data.get("forecast", []),
            }

        # Fetch NDVI data
        if "ndvi" in data_types:
            ndvi_data = await satellite_tool.get_ndvi_data(lat, lon)
            results["ndvi"] = ndvi_data

        # Fetch rainfall data
        if "rainfall" in data_types:
            rainfall_data = await satellite_tool.get_rainfall_data(lat, lon, days=7)
            results["rainfall"] = rainfall_data

        # Fetch soil moisture data
        if "soil_moisture" in data_types:
            soil_data = await satellite_tool.get_soil_moisture(lat, lon)
            results["soil_moisture"] = soil_data

        return {
            "location": {"latitude": lat, "longitude": lon},
            "data": results,
            "timestamp": self.created_at.isoformat(),
        }

