"""Fire Risk Agent - Analyzes fire risk using Gemini AI for intelligent analysis."""

from typing import Dict, Any
from core.agent_base import BaseAgent
import os
from dotenv import load_dotenv

load_dotenv()


class FireRiskAgent(BaseAgent):
    """Agent that analyzes and predicts fire risk using Gemini AI for intelligent analysis."""

    def __init__(self, memory=None):
        """Initialize fire risk agent with Gemini AI."""
        # Initialize Gemini tool if available
        gemini_tool = None
        try:
            from tools.gemini_tool import GeminiTool
            if os.getenv("GOOGLE_AI_API_KEY"):
                gemini_tool = GeminiTool()
        except Exception:
            pass
        
        super().__init__(
            name="fire_risk_agent",
            description="Analyzes environmental data to predict fire risk levels using Gemini AI",
            tools=[gemini_tool] if gemini_tool else [],
            memory=memory,
        )
        self.gemini_tool = gemini_tool

    async def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyze fire risk based on environmental data.

        Expected context:
            - weather: dict with temperature, humidity, wind_speed
            - ndvi: dict with vegetation health
            - soil_moisture: dict with moisture levels
            - historical_fires: list (optional)

        Returns:
            Fire risk assessment
        """
        weather = context.get("weather", {}).get("current", {})
        ndvi = context.get("ndvi", {})
        soil_moisture = context.get("soil_moisture", {})

        # Extract key parameters
        temperature = weather.get("temperature", 20)
        humidity = weather.get("humidity", 50)
        wind_speed = weather.get("wind_speed", 0)
        vegetation_health = ndvi.get("vegetation_health", "unknown")
        moisture = soil_moisture.get("soil_moisture", 0.5)

        # Fire risk calculation (simplified model)
        risk_score = 0.0
        risk_factors = []

        # Temperature factor (higher temp = higher risk)
        if temperature > 30:
            risk_score += 0.3
            risk_factors.append("High temperature")
        elif temperature > 25:
            risk_score += 0.15

        # Humidity factor (lower humidity = higher risk)
        if humidity < 30:
            risk_score += 0.3
            risk_factors.append("Low humidity")
        elif humidity < 50:
            risk_score += 0.15

        # Wind factor (higher wind = higher risk)
        if wind_speed > 15:
            risk_score += 0.2
            risk_factors.append("High wind speed")
        elif wind_speed > 10:
            risk_score += 0.1

        # Vegetation factor
        if vegetation_health == "dry" or ndvi.get("ndvi", 0.5) < 0.3:
            risk_score += 0.2
            risk_factors.append("Dry vegetation")

        # Soil moisture factor
        if moisture < 0.3:
            risk_score += 0.15
            risk_factors.append("Low soil moisture")

        # Normalize risk score (0-1 scale)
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
            recommendations.append("Issue fire warning alerts")
            recommendations.append("Increase fire monitoring")
            recommendations.append("Prepare firefighting resources")
        if risk_level == "critical":
            recommendations.append("Consider evacuation planning")
            recommendations.append("Alert emergency services")

        # Use Gemini AI for intelligent risk analysis with historical context
        gemini_analysis = None
        if self.gemini_tool:
            try:
                # Get historical fire events if memory bank available
                historical_context = {}
                if self.memory:
                    try:
                        historical_events = await self.memory.get_historical_events(
                            event_type="fire",
                            location={"latitude": context.get("latitude"), "longitude": context.get("longitude")},
                            days=365,
                        )
                        if historical_events:
                            historical_context["historical_fires"] = len(historical_events)
                            historical_context["recent_fire_severity"] = [e.get("severity") for e in historical_events[:5]]
                    except:
                        pass
                
                # Prepare risk data for Gemini analysis
                risk_data = {
                    "risk_score": risk_score,
                    "risk_level": risk_level,
                    "risk_factors": risk_factors,
                    "environmental_conditions": {
                        "temperature": temperature,
                        "humidity": humidity,
                        "wind_speed": wind_speed,
                        "vegetation_health": vegetation_health,
                        "soil_moisture": moisture,
                    },
                    "historical_context": historical_context,
                    "location": context.get("location", {}),
                }
                
                # Get intelligent analysis from Gemini
                gemini_analysis = await self.gemini_tool.analyze_risk(risk_data)
                
                # Enhance recommendations with Gemini insights
                if gemini_analysis and isinstance(gemini_analysis, dict):
                    if "risk_factors" in gemini_analysis:
                        # Add Gemini-identified risk factors
                        gemini_factors = gemini_analysis.get("risk_factors", [])
                        if isinstance(gemini_factors, list):
                            risk_factors.extend([f for f in gemini_factors if f not in risk_factors])
                    
                    if "monitoring_recommendation" in gemini_analysis:
                        monitoring = gemini_analysis.get("monitoring_recommendation", "")
                        if monitoring:
                            recommendations.append(f"AI Recommendation: {monitoring}")
                
            except Exception as e:
                self.logger.warning("gemini_risk_analysis_failed", error=str(e))

        return {
            "risk_level": risk_level,
            "risk_score": round(risk_score, 2),
            "risk_factors": risk_factors,
            "recommendations": recommendations,
            "assessment_data": {
                "temperature": temperature,
                "humidity": humidity,
                "wind_speed": wind_speed,
                "vegetation_health": vegetation_health,
                "soil_moisture": moisture,
            },
            "ai_analysis": gemini_analysis if gemini_analysis else None,
            "ai_powered": self.gemini_tool is not None,
        }


