"""Air Quality Agent - Monitors and forecasts AQI levels."""

from typing import Dict, Any
from core.agent_base import BaseAgent
from tools.data_fetching_tools import AirQualityTool


class AirQualityAgent(BaseAgent):
    """Agent that monitors and forecasts air quality."""

    def __init__(self, memory=None):
        """Initialize air quality agent."""
        air_quality_tool = AirQualityTool()
        super().__init__(
            name="air_quality_agent",
            description="Monitors air quality index (AQI) and provides forecasts",
            tools=[air_quality_tool],
            memory=memory,
        )

    async def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyze air quality and provide forecasts.

        Expected context:
            - latitude: float
            - longitude: float

        Returns:
            Air quality assessment and forecast
        """
        lat = context.get("latitude")
        lon = context.get("longitude")

        if not lat or not lon:
            raise ValueError("Latitude and longitude are required")

        air_quality_tool = self.tools[0]
        aqi_data = await air_quality_tool.get_air_quality(lat, lon)

        aqi = aqi_data.get("aqi", 0)
        level = aqi_data.get("level", "good")

        # Determine severity
        if level == "hazardous":
            severity = "critical"
        elif level == "very_unhealthy":
            severity = "high"
        elif level == "unhealthy":
            severity = "high"
        elif level == "unhealthy_sensitive":
            severity = "medium"
        elif level == "moderate":
            severity = "low"
        else:
            severity = "low"

        # Generate recommendations
        recommendations = []
        if severity in ["high", "critical"]:
            recommendations.append("Issue air quality alert")
            recommendations.append("Advise vulnerable populations to stay indoors")
            recommendations.append("Consider closing outdoor activities")
        if severity == "critical":
            recommendations.append("Emergency air quality response required")
            recommendations.append("Distribute masks if available")

        # Forecast (simplified - would use historical data in production)
        forecast = {
            "next_24h": level,
            "next_48h": level,
            "trend": "stable",  # Would calculate from historical data
        }

        return {
            "current_aqi": aqi,
            "level": level,
            "severity": severity,
            "pollutants": {
                "pm25": aqi_data.get("pm25", 0),
                "pm10": aqi_data.get("pm10", 0),
                "o3": aqi_data.get("o3", 0),
                "no2": aqi_data.get("no2", 0),
                "co": aqi_data.get("co", 0),
            },
            "forecast": forecast,
            "recommendations": recommendations,
            "location": {"latitude": lat, "longitude": lon},
        }


