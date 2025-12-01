"""Alert Agent - Generates intelligent alerts using Gemini AI."""

from typing import Dict, Any, List
from core.agent_base import BaseAgent
from datetime import datetime
import os
from dotenv import load_dotenv

load_dotenv()


class AlertAgent(BaseAgent):
    """Agent that generates intelligent, contextual alerts using Gemini AI."""

    def __init__(self, memory=None):
        """Initialize alert agent with Gemini AI."""
        # Initialize Gemini tool if available
        gemini_tool = None
        try:
            from tools.gemini_tool import GeminiTool
            if os.getenv("GOOGLE_AI_API_KEY"):
                gemini_tool = GeminiTool()
        except Exception:
            pass
        
        super().__init__(
            name="alert_agent",
            description="Generates intelligent, contextual alerts using Gemini AI",
            tools=[gemini_tool] if gemini_tool else [],
            memory=memory,
        )
        self.gemini_tool = gemini_tool

    async def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate and send alerts.

        Expected context:
            - disaster_type: str
            - risk_level: str
            - location: dict with location info
            - message: str (optional, will be generated if not provided)
            - recipients: list (optional, ["public", "officials", "emergency_services"])

        Returns:
            Alert information and status
        """
        disaster_type = context.get("disaster_type", "disaster")
        risk_level = context.get("risk_level", "medium")
        location = context.get("location", {})
        custom_message = context.get("message")
        recipients = context.get("recipients", ["public", "officials", "emergency_services"])

        # Generate alert message if not provided
        if not custom_message:
            # Use Gemini AI to generate contextual, natural language alerts
            if self.gemini_tool:
                try:
                    alert_context = {
                        "disaster_type": disaster_type,
                        "risk_level": risk_level,
                        "location": location,
                        "timestamp": datetime.utcnow().isoformat(),
                        "additional_context": context.get("additional_context", {}),
                    }
                    
                    # Generate contextual alert message using Gemini
                    gemini_prompt = f"""Generate a clear, actionable alert message for a {disaster_type} disaster with {risk_level} risk level.

Location: {location.get('name', 'Unknown')} ({location.get('latitude', 'N/A')}, {location.get('longitude', 'N/A')})
Time: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}

Requirements:
1. Be clear and direct
2. Include specific actions people should take
3. Use appropriate urgency level for {risk_level} risk
4. Be empathetic and reassuring
5. Include next steps

Generate a professional alert message:"""
                    
                    custom_message = await self.gemini_tool.generate_text(gemini_prompt, temperature=0.5)
                    
                except Exception as e:
                    self.logger.warning("gemini_alert_generation_failed", error=str(e))
                    # Fallback to rule-based message
                    severity_text = {
                        "low": "Low risk",
                        "medium": "Moderate risk",
                        "high": "HIGH RISK",
                        "critical": "CRITICAL RISK - IMMEDIATE ACTION REQUIRED",
                    }.get(risk_level, "Risk detected")
                    
                    custom_message = (
                        f"{severity_text} {disaster_type.upper()} ALERT\n"
                        f"Location: {location.get('latitude', 'N/A')}, {location.get('longitude', 'N/A')}\n"
                        f"Time: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}\n"
                        f"Please follow safety guidelines and monitor official updates."
                    )
            else:
                # Rule-based fallback
                severity_text = {
                    "low": "Low risk",
                    "medium": "Moderate risk",
                    "high": "HIGH RISK",
                    "critical": "CRITICAL RISK - IMMEDIATE ACTION REQUIRED",
                }.get(risk_level, "Risk detected")

                custom_message = (
                    f"{severity_text} {disaster_type.upper()} ALERT\n"
                    f"Location: {location.get('latitude', 'N/A')}, {location.get('longitude', 'N/A')}\n"
                    f"Time: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}\n"
                    f"Please follow safety guidelines and monitor official updates."
                )

        # Determine alert channels based on risk level
        alert_channels = []
        if risk_level in ["high", "critical"]:
            alert_channels.extend(["sms", "email", "push_notification", "broadcast"])
        else:
            alert_channels.extend(["email", "push_notification"])

        # Generate recipient-specific messages using Gemini AI
        alerts = []
        for recipient in recipients:
            if self.gemini_tool:
                try:
                    # Use Gemini to adapt message for specific audience
                    audience_prompt = f"""Adapt the following alert message for {recipient} audience:

Original Alert:
{custom_message}

Disaster Type: {disaster_type}
Risk Level: {risk_level}

Requirements for {recipient}:
- {"Use clear, simple language that general public can understand" if recipient == "public" else ""}
- {"Include technical details and policy references" if recipient == "officials" else ""}
- {"Include deployment readiness information and resource needs" if recipient == "emergency_services" else ""}
- Maintain appropriate tone and urgency
- Include specific actionable steps

Generate the adapted message:"""
                    
                    message = await self.gemini_tool.generate_text(audience_prompt, temperature=0.6)
                    
                except Exception as e:
                    self.logger.warning("gemini_audience_adaptation_failed", recipient=recipient, error=str(e))
                    # Fallback to rule-based
                    if recipient == "public":
                        message = custom_message + "\n\nStay safe and follow evacuation orders if issued."
                    elif recipient == "officials":
                        message = (
                            f"OFFICIAL ALERT - {disaster_type.upper()}\n"
                            f"{custom_message}\n"
                            f"Risk Level: {risk_level.upper()}\n"
                            f"Action Required: Review emergency response protocols."
                        )
                    elif recipient == "emergency_services":
                        message = (
                            f"EMERGENCY SERVICES ALERT\n"
                            f"{custom_message}\n"
                            f"Risk Level: {risk_level.upper()}\n"
                            f"Prepare for potential deployment."
                        )
                    else:
                        message = custom_message
            else:
                # Rule-based fallback
                if recipient == "public":
                    message = custom_message + "\n\nStay safe and follow evacuation orders if issued."
                elif recipient == "officials":
                    message = (
                        f"OFFICIAL ALERT - {disaster_type.upper()}\n"
                        f"{custom_message}\n"
                        f"Risk Level: {risk_level.upper()}\n"
                        f"Action Required: Review emergency response protocols."
                    )
                elif recipient == "emergency_services":
                    message = (
                        f"EMERGENCY SERVICES ALERT\n"
                        f"{custom_message}\n"
                        f"Risk Level: {risk_level.upper()}\n"
                        f"Prepare for potential deployment."
                    )
                else:
                    message = custom_message

            alerts.append({
                "recipient": recipient,
                "message": message,
                "channels": alert_channels,
                "priority": "high" if risk_level in ["high", "critical"] else "medium",
                "timestamp": datetime.utcnow().isoformat(),
            })

        # Actually send alerts via notification service
        send_results = {}
        try:
            from tools.alert_notification_service import AlertNotificationService
            notification_service = AlertNotificationService()
            
            # Prepare metadata with location and evacuation routes
            alert_metadata = {
                "disaster_type": disaster_type,
                "risk_level": risk_level,
                "location": location,
                "evacuation_routes": context.get("evacuation_routes", []),
                "shelters": context.get("shelters", []),
            }
            
            # Add metadata to each alert
            for alert in alerts:
                alert["metadata"] = alert_metadata
            
            # Send alerts to recipients
            send_results = await notification_service.send_to_recipients(alerts)
            
            self.logger.info(
                "alerts_sent",
                count=len(alerts),
                risk_level=risk_level,
                channels=alert_channels,
                send_status=send_results.get("results", {}),
            )
        except Exception as e:
            self.logger.warning("alert_sending_failed", error=str(e))
            # Fallback: Just log alerts
            self.logger.info("alerts_generated", count=len(alerts), risk_level=risk_level)

        return {
            "disaster_type": disaster_type,
            "risk_level": risk_level,
            "alerts": alerts,
            "channels_used": alert_channels,
            "status": "sent" if risk_level in ["high", "critical"] else "prepared",
            "send_results": send_results,
            "timestamp": datetime.utcnow().isoformat(),
            "ai_powered": self.gemini_tool is not None,
            "ai_generated_messages": self.gemini_tool is not None,
        }


