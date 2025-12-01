"""Policy Agent - Uses Gemini AI to interpret and apply government policies intelligently."""

from typing import Dict, Any, List
from core.agent_base import BaseAgent
import os
from dotenv import load_dotenv

load_dotenv()


class PolicyAgent(BaseAgent):
    """Agent that uses Gemini AI to intelligently interpret and apply government policies and SOPs."""

    def __init__(self, memory=None):
        """Initialize policy agent with Gemini AI."""
        # Initialize Gemini tool if available
        gemini_tool = None
        try:
            from tools.gemini_tool import GeminiTool
            if os.getenv("GOOGLE_AI_API_KEY"):
                gemini_tool = GeminiTool()
        except Exception:
            pass
        
        super().__init__(
            name="policy_agent",
            description="Uses Gemini AI to interpret and apply government policies intelligently",
            tools=[gemini_tool] if gemini_tool else [],
            memory=memory,
        )
        self.gemini_tool = gemini_tool

        # Policy framework (simplified - would load from actual policy documents)
        self.policy_framework = {
            "fire": {
                "evacuation_threshold": "high",
                "authority_notification": ["fire_department", "emergency_services"],
                "public_alert_threshold": "medium",
            },
            "flood": {
                "evacuation_threshold": "high",
                "authority_notification": ["emergency_management", "local_government"],
                "public_alert_threshold": "medium",
            },
            "air_quality": {
                "evacuation_threshold": "critical",
                "authority_notification": ["health_department", "environmental_agency"],
                "public_alert_threshold": "moderate",
            },
        }

    async def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Review recommendations against policy framework.

        Expected context:
            - disaster_type: str
            - risk_level: str
            - recommendations: list (from other agents)
            - proposed_actions: dict (optional)

        Returns:
            Policy-compliant recommendations
        """
        disaster_type = context.get("disaster_type", "general")
        risk_level = context.get("risk_level", "low")
        recommendations = context.get("recommendations", [])
        proposed_actions = context.get("proposed_actions", {})

        # Get policy for this disaster type
        policy = self.policy_framework.get(disaster_type, {})

        # Review recommendations against policy
        approved_actions = []
        required_actions = []
        policy_notes = []

        # Check evacuation threshold
        evacuation_threshold = policy.get("evacuation_threshold", "high")
        if risk_level in ["high", "critical"] and evacuation_threshold in ["high", "medium"]:
            if "evacuation" in str(recommendations).lower():
                approved_actions.append("Evacuation order authorized per policy")
            else:
                required_actions.append("Consider evacuation per policy threshold")

        # Check authority notification requirements
        authorities = policy.get("authority_notification", [])
        if risk_level in ["high", "critical"]:
            for authority in authorities:
                required_actions.append(f"Notify {authority.replace('_', ' ').title()}")

        # Check public alert threshold
        alert_threshold = policy.get("public_alert_threshold", "medium")
        risk_priority = {"critical": 4, "high": 3, "medium": 2, "low": 1}
        if risk_priority.get(risk_level, 0) >= risk_priority.get(alert_threshold, 0):
            required_actions.append("Issue public alert per policy")

        # Policy compliance check
        compliance_status = "compliant"
        if required_actions:
            compliance_status = "requires_action"

        policy_notes.append(f"Policy framework: {disaster_type}")
        policy_notes.append(f"Risk level: {risk_level}")
        policy_notes.append(f"Compliance status: {compliance_status}")

        # Use Gemini AI to interpret policies and provide intelligent recommendations
        gemini_policy_analysis = None
        if self.gemini_tool:
            try:
                policy_context = {
                    "disaster_type": disaster_type,
                    "risk_level": risk_level,
                    "policy_framework": policy,
                    "recommendations": recommendations,
                    "proposed_actions": proposed_actions,
                    "approved_actions": approved_actions,
                    "required_actions": required_actions,
                }
                
                policy_prompt = f"""You are a policy compliance expert. Analyze the following disaster response scenario and provide intelligent policy interpretation:

DISASTER SCENARIO:
- Type: {disaster_type}
- Risk Level: {risk_level}
- Proposed Actions: {proposed_actions}
- Recommendations: {recommendations}

POLICY FRAMEWORK:
{self._format_context(policy)}

Please provide:
1. Policy compliance assessment (compliant/requires_review/non_compliant)
2. Policy rationale explanation (why actions are approved or not)
3. Alternative policy-compliant actions if needed
4. Policy interpretation notes for stakeholders

Respond in JSON format with keys: compliance_assessment, rationale, alternative_actions, interpretation_notes."""
                
                analysis_text = await self.gemini_tool.generate_text(policy_prompt, temperature=0.3)
                
                # Try to parse JSON
                try:
                    import json
                    import re
                    json_match = re.search(r'\{.*\}', analysis_text, re.DOTALL)
                    if json_match:
                        gemini_policy_analysis = json.loads(json_match.group())
                    else:
                        gemini_policy_analysis = {"analysis": analysis_text}
                except:
                    gemini_policy_analysis = {"analysis": analysis_text}
                
                # Enhance policy notes with Gemini insights
                if gemini_policy_analysis and isinstance(gemini_policy_analysis, dict):
                    if "rationale" in gemini_policy_analysis:
                        policy_notes.append(f"AI Policy Rationale: {gemini_policy_analysis['rationale']}")
                    if "alternative_actions" in gemini_policy_analysis:
                        alt_actions = gemini_policy_analysis.get("alternative_actions", [])
                        if isinstance(alt_actions, list):
                            required_actions.extend([a for a in alt_actions if a not in required_actions])
                
            except Exception as e:
                self.logger.warning("gemini_policy_analysis_failed", error=str(e))

        return {
            "disaster_type": disaster_type,
            "risk_level": risk_level,
            "policy_framework": policy,
            "approved_actions": approved_actions,
            "required_actions": required_actions,
            "policy_notes": policy_notes,
            "compliance_status": compliance_status,
            "original_recommendations": recommendations,
            "ai_policy_analysis": gemini_policy_analysis if gemini_policy_analysis else None,
            "ai_powered": self.gemini_tool is not None,
        }
    
    def _format_context(self, context: Dict[str, Any]) -> str:
        """Format context dictionary into readable text."""
        import json
        return json.dumps(context, indent=2, default=str)


