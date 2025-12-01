"""Report Agent - Compiles comprehensive disaster reports using Google ADK LlmAgent."""

from typing import Dict, Any
from datetime import datetime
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


class ReportAgent(BaseAgent):
    """Agent that compiles comprehensive disaster reports using Google ADK LlmAgent with Gemini AI."""

    def __init__(self, memory=None):
        """Initialize report agent with Google ADK LlmAgent."""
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
            name="report_agent",
            description="Compiles comprehensive disaster reports using Gemini AI (uses Google ADK BaseTool)",
            tools=[gemini_tool] if gemini_tool else [],
            memory=memory,
        )
        
        self.gemini_tool = gemini_tool

    async def execute(self, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Compile comprehensive disaster report.

        Expected context:
            - disaster_type: str
            - location: dict
            - satellite_data: dict (optional)
            - risk_assessments: dict (optional)
            - health_advisories: dict (optional)
            - evacuation_routes: dict (optional)
            - supply_needs: dict (optional)
            - alerts: dict (optional)

        Returns:
            Comprehensive disaster report
        """
        disaster_type = context.get("disaster_type", "unknown")
        location = context.get("location", {})
        satellite_data = context.get("satellite_data", {})
        risk_assessments = context.get("risk_assessments", {})
        health_advisories = context.get("health_advisories", {})
        evacuation_routes = context.get("evacuation_routes", {})
        supply_needs = context.get("supply_needs", {})
        alerts = context.get("alerts", {})

        # Compile executive summary
        highest_risk = "low"
        if risk_assessments:
            risk_levels = [
                assessment.get("risk_level", "low")
                for assessment in risk_assessments.values()
            ]
            risk_priority = {"critical": 4, "high": 3, "medium": 2, "low": 1}
            highest_risk = max(risk_levels, key=lambda x: risk_priority.get(x, 0))

        executive_summary = {
            "disaster_type": disaster_type,
            "location": location,
            "overall_risk_level": highest_risk,
            "timestamp": datetime.utcnow().isoformat(),
            "status": "monitoring" if highest_risk == "low" else "active_response",
        }

        # Compile sections
        report_sections = {}

        if satellite_data:
            report_sections["environmental_data"] = {
                "title": "Environmental Data",
                "content": satellite_data,
            }

        if risk_assessments:
            report_sections["risk_assessments"] = {
                "title": "Risk Assessments",
                "content": risk_assessments,
            }

        if health_advisories:
            report_sections["health_advisories"] = {
                "title": "Health Advisories",
                "content": health_advisories,
            }

        if evacuation_routes:
            report_sections["evacuation_planning"] = {
                "title": "Evacuation Planning",
                "content": evacuation_routes,
            }

        if supply_needs:
            report_sections["resource_requirements"] = {
                "title": "Resource Requirements",
                "content": supply_needs,
            }

        if alerts:
            report_sections["alert_status"] = {
                "title": "Alert Status",
                "content": alerts,
            }

        # Generate recommendations using Gemini if available
        recommendations = []
        if self.gemini_tool:
            try:
                # Use Gemini to generate intelligent recommendations
                report_context = {
                    "disaster_type": disaster_type,
                    "risk_level": highest_risk,
                    "risk_assessments": risk_assessments,
                    "location": location,
                }
                
                # Enhanced Gemini report generation with structured analysis
                gemini_report = await self.gemini_tool.generate_report(
                    report_context,
                    report_type="disaster_report"
                )
                
                # Also request structured action plan
                action_plan_prompt = f"""Based on this disaster report data:

{self._format_context(report_context)}

Generate a structured action plan with:
1. Immediate actions (next 1 hour)
2. Short-term actions (next 24 hours)
3. Medium-term actions (next 3-7 days)
4. Long-term actions (next 30 days)
5. Success metrics for each phase

Format as JSON with keys: immediate, short_term, medium_term, long_term, metrics."""
                
                try:
                    action_plan_text = await self.gemini_tool.generate_text(action_plan_prompt, temperature=0.4)
                    # Try to parse JSON action plan
                    import json
                    import re
                    json_match = re.search(r'\{.*\}', action_plan_text, re.DOTALL)
                    if json_match:
                        action_plan = json.loads(json_match.group())
                        report_sections["ai_action_plan"] = {
                            "title": "AI-Generated Action Plan (Gemini)",
                            "content": action_plan,
                        }
                except Exception as e:
                    self.logger.warning("gemini_action_plan_failed", error=str(e))
                
                # Extract recommendations from Gemini response
                recommendations.append(f"AI-Generated Analysis: {gemini_report[:200]}...")
                
                # Also add structured recommendations
                if highest_risk == "critical":
                    recommendations.append("Immediate emergency response activation required")
                    recommendations.append("Evacuation should be considered")
                    recommendations.append("Alert all relevant authorities")
                elif highest_risk == "high":
                    recommendations.append("Increase monitoring frequency")
                    recommendations.append("Prepare emergency response teams")
                    recommendations.append("Issue public advisories")
                
                # Add Gemini analysis to report
                report_sections["ai_analysis"] = {
                    "title": "AI-Generated Analysis (Gemini)",
                    "content": gemini_report,
                }
                
            except Exception as e:
                self.logger.warning("gemini_report_generation_failed", error=str(e))
                # Fallback to rule-based recommendations
                if highest_risk == "critical":
                    recommendations.append("Immediate emergency response activation required")
                    recommendations.append("Evacuation should be considered")
                    recommendations.append("Alert all relevant authorities")
                elif highest_risk == "high":
                    recommendations.append("Increase monitoring frequency")
                    recommendations.append("Prepare emergency response teams")
                    recommendations.append("Issue public advisories")
        else:
            # Rule-based recommendations if Gemini not available
            if highest_risk == "critical":
                recommendations.append("Immediate emergency response activation required")
                recommendations.append("Evacuation should be considered")
                recommendations.append("Alert all relevant authorities")
            elif highest_risk == "high":
                recommendations.append("Increase monitoring frequency")
                recommendations.append("Prepare emergency response teams")
                recommendations.append("Issue public advisories")

        # Compile full report
        report = {
            "executive_summary": executive_summary,
            "sections": report_sections,
            "recommendations": recommendations,
            "report_generated_at": datetime.utcnow().isoformat(),
            "report_version": "2.0",
            "ai_powered": self.gemini_tool is not None,
        }

        return report
    
    def _format_context(self, context: Dict[str, Any]) -> str:
        """Format context dictionary into readable text."""
        import json
        return json.dumps(context, indent=2, default=str)
    
