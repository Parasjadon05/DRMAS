"""Flood Risk Agent - Predicts flood risk using rainfall and terrain data."""

from typing import Dict, Any
from core.agent_base import BaseAgent


class FloodRiskAgent(BaseAgent):
    """Agent that analyzes and predicts flood risk."""

    def __init__(self, memory=None):
        """Initialize flood risk agent."""
        super().__init__(
            name="flood_risk_agent",
            description="Analyzes rainfall and terrain data to predict flood risk",
            memory=memory,
        )

    async def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyze flood risk based on rainfall and environmental data.

        Expected context:
            - rainfall: dict with rainfall data
            - weather: dict with current weather
            - location: dict with location info

        Returns:
            Flood risk assessment
        """
        rainfall = context.get("rainfall", {})
        weather = context.get("weather", {}).get("current", {})
        forecast = context.get("weather", {}).get("forecast", [])

        # Extract key parameters
        total_rainfall = rainfall.get("total_rainfall_mm", 0)
        avg_daily = rainfall.get("average_daily", 0)
        max_daily = rainfall.get("max_daily", 0)
        current_humidity = weather.get("humidity", 50)
        current_precipitation = weather.get("description", "")

        # Check forecast for upcoming rain
        upcoming_rain = False
        forecast_rainfall = 0
        for forecast_item in forecast[:3]:  # Check next 3 periods
            if "rain" in forecast_item.get("weather", [{}])[0].get("main", "").lower():
                upcoming_rain = True
                forecast_rainfall += forecast_item.get("rain", {}).get("3h", 0)

        # Flood risk calculation
        risk_score = 0.0
        risk_factors = []

        # Historical rainfall factor
        if total_rainfall > 100:
            risk_score += 0.3
            risk_factors.append(f"High total rainfall ({total_rainfall}mm)")
        elif total_rainfall > 50:
            risk_score += 0.15

        # Daily rainfall factor
        if max_daily > 50:
            risk_score += 0.25
            risk_factors.append(f"Extreme daily rainfall ({max_daily}mm)")
        elif max_daily > 25:
            risk_score += 0.15

        # Current conditions
        if "rain" in current_precipitation.lower():
            risk_score += 0.1
            risk_factors.append("Currently raining")

        # Forecast factor
        if upcoming_rain:
            risk_score += 0.2
            risk_factors.append(f"Rain forecasted ({forecast_rainfall}mm expected)")

        # High humidity can indicate saturation
        if current_humidity > 80:
            risk_score += 0.1
            risk_factors.append("High humidity (saturated ground)")

        # Normalize risk score
        risk_score = min(risk_score, 1.0)

        # Determine risk level
        if risk_score >= 0.7:
            risk_level = "critical"
        elif risk_score >= 0.5:
            risk_level = "high"
        elif risk_score >= 0.3:
            risk_level = "medium"
        else:
            risk_level = "low"

        # Generate recommendations
        recommendations = []
        if risk_level in ["high", "critical"]:
            recommendations.append("Issue flood warning alerts")
            recommendations.append("Monitor water levels")
            recommendations.append("Prepare evacuation routes")
        if risk_level == "critical":
            recommendations.append("Activate emergency response")
            recommendations.append("Alert authorities immediately")
            recommendations.append("Prepare shelters")

        return {
            "risk_level": risk_level,
            "risk_score": round(risk_score, 2),
            "risk_factors": risk_factors,
            "recommendations": recommendations,
            "assessment_data": {
                "total_rainfall_mm": total_rainfall,
                "max_daily_rainfall_mm": max_daily,
                "forecast_rainfall_mm": forecast_rainfall,
                "current_humidity": current_humidity,
            },
        }


