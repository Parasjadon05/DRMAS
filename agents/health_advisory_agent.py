"""Health Advisory Agent - Provides health tips using Google ADK LlmAgent."""

from typing import Dict, Any, List
import os
from dotenv import load_dotenv

load_dotenv()

# Import Google ADK for tool compatibility
try:
    from google.adk.agents import LlmAgent
    from google.adk.tools import BaseTool
    ADK_AVAILABLE = True
except ImportError:
    ADK_AVAILABLE = False

from core.agent_base import BaseAgent


class HealthAdvisoryAgent(BaseAgent):
    """Agent that provides health advisories using Google ADK LlmAgent with Gemini AI."""

    def __init__(self, memory=None):
        """Initialize health advisory agent with Google ADK LlmAgent."""
        # Initialize Gemini tool if API key is available
        gemini_tool = None
        try:
            from tools.gemini_tool import GeminiTool
            if os.getenv("GOOGLE_AI_API_KEY"):
                gemini_tool = GeminiTool()
        except Exception as e:
            # Gemini is optional - agent will work without it
            pass
        
        # Use custom BaseAgent with ADK BaseTool for tools
        # All tools (including GeminiTool) extend ADK's BaseTool
        super().__init__(
            name="health_advisory_agent",
            description="Provides health tips using Gemini AI (uses Google ADK BaseTool)",
            tools=[gemini_tool] if gemini_tool else [],
            memory=memory,
        )
        
        self.gemini_tool = gemini_tool

    async def execute(self, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Generate health advisories based on disaster conditions.

        Expected context:
            - disaster_type: str (fire, flood, air_quality, etc.)
            - risk_level: str (low, medium, high, critical)
            - location: dict with location info
            - additional_data: dict (optional)

        Returns:
            Health advisories and recommendations
        """
        disaster_type = context.get("disaster_type", "general")
        risk_level = context.get("risk_level", "low")
        additional_data = context.get("additional_data", {})

        advisories = []
        precautions = []
        vulnerable_populations = []

        # Fire-related health advisories
        if disaster_type == "fire":
            if risk_level in ["high", "critical"]:
                advisories.append("Stay indoors and keep windows closed")
                advisories.append("Use air purifiers if available")
                advisories.append("Avoid outdoor exercise")
                precautions.append("Wear N95 masks if going outside")
                precautions.append("Monitor for respiratory symptoms")
                vulnerable_populations.append("People with asthma or respiratory conditions")
                vulnerable_populations.append("Elderly individuals")
                vulnerable_populations.append("Children")

        # Flood-related health advisories
        elif disaster_type == "flood":
            if risk_level in ["high", "critical"]:
                advisories.append("Avoid contact with floodwater")
                advisories.append("Do not drink contaminated water")
                advisories.append("Watch for signs of waterborne diseases")
                precautions.append("Use bottled or boiled water")
                precautions.append("Wash hands frequently")
                precautions.append("Avoid wading through floodwater")
                vulnerable_populations.append("People with open wounds")
                vulnerable_populations.append("Immunocompromised individuals")

        # Air quality health advisories
        elif disaster_type == "air_quality":
            aqi_level = additional_data.get("level", "good")
            if aqi_level in ["unhealthy", "very_unhealthy", "hazardous"]:
                advisories.append("Limit outdoor activities")
                advisories.append("Keep windows closed")
                advisories.append("Use air purifiers indoors")
                precautions.append("Wear masks rated for air pollution")
                precautions.append("Avoid strenuous outdoor activities")
                vulnerable_populations.append("People with heart or lung disease")
                vulnerable_populations.append("Children and elderly")
                vulnerable_populations.append("Pregnant women")

        # Heatwave health advisories
        elif disaster_type == "heatwave":
            if risk_level in ["high", "critical"]:
                advisories.append("Stay hydrated")
                advisories.append("Avoid direct sunlight during peak hours")
                advisories.append("Take cool showers")
                precautions.append("Wear light-colored, loose clothing")
                precautions.append("Never leave children or pets in vehicles")
                vulnerable_populations.append("Elderly individuals")
                vulnerable_populations.append("People with chronic illnesses")
                vulnerable_populations.append("Outdoor workers")

        # General health tips
        if risk_level == "critical":
            advisories.append("Seek medical attention if experiencing severe symptoms")
            advisories.append("Follow emergency services instructions")

        # Use Gemini to enhance advisories if available
        if self.gemini_tool:
            try:
                advisory_context = {
                    "disaster_type": disaster_type,
                    "risk_level": risk_level,
                    "additional_data": additional_data,
                    "current_advisories": advisories,
                }
                
                gemini_advisory = await self.gemini_tool.generate_report(
                    advisory_context,
                    report_type="health_advisory"
                )
                
                # Add Gemini-generated advisory
                advisories.insert(0, f"AI Health Advisory: {gemini_advisory[:300]}...")
                
            except Exception as e:
                self.logger.warning("gemini_advisory_generation_failed", error=str(e))
                # Continue with rule-based advisories

        return {
            "disaster_type": disaster_type,
            "risk_level": risk_level,
            "advisories": advisories,
            "precautions": precautions,
            "vulnerable_populations": vulnerable_populations,
            "emergency_contact": "Call 911 for emergencies",
            "ai_powered": self.gemini_tool is not None,
        }

