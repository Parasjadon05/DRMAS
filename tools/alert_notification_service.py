"""Alert Notification Service - Sends alerts via multiple channels."""

import os
from typing import Dict, Any, List, Optional
from datetime import datetime
import structlog
from dotenv import load_dotenv
import httpx
import asyncio

load_dotenv()
logger = structlog.get_logger()


class AlertNotificationService:
    """Service for sending alerts via multiple channels (SMS, Email, Push, etc.)."""
    
    def __init__(self):
        """Initialize alert notification service."""
        self.logger = logger.bind(component="alert_service")
        
        # Configuration for different notification channels
        self.config = {
            "sms": {
                "enabled": os.getenv("TWILIO_ACCOUNT_SID") is not None,
                "provider": "twilio",  # or "aws_sns", "nexmo", etc.
            },
            "email": {
                "enabled": (
                    os.getenv("SMTP_HOST") is not None 
                    or os.getenv("SENDGRID_API_KEY") is not None
                    or os.getenv("EMAILJS_PUBLIC_KEY") is not None
                ),
                "provider": (
                    "emailjs" if os.getenv("EMAILJS_PUBLIC_KEY")
                    else "smtp" if os.getenv("SMTP_HOST")
                    else "sendgrid"
                ),
            },
            "push_notification": {
                "enabled": os.getenv("FCM_SERVER_KEY") is not None or os.getenv("ONESIGNAL_APP_ID") is not None,
                "provider": "fcm" if os.getenv("FCM_SERVER_KEY") else "onesignal",
            },
            "broadcast": {
                "enabled": True,  # Always enabled for logging/webhook
                "provider": "webhook",  # or "emergency_broadcast_system"
            },
        }
    
    async def send_alert(
        self,
        recipient: str,
        message: str,
        channels: List[str],
        priority: str = "medium",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Send alert to recipient via specified channels.
        
        Args:
            recipient: Recipient identifier (phone, email, user_id, etc.)
            message: Alert message content
            channels: List of channels to use (sms, email, push_notification, broadcast)
            priority: Alert priority (low, medium, high, critical)
            metadata: Additional metadata (disaster_type, location, etc.)
        
        Returns:
            Dictionary with send status for each channel
        """
        results = {}
        
        for channel in channels:
            if channel not in self.config:
                self.logger.warning("unknown_channel", channel=channel)
                continue
            
            channel_config = self.config[channel]
            if not channel_config["enabled"]:
                self.logger.info("channel_disabled", channel=channel)
                results[channel] = {"status": "skipped", "reason": "channel_not_configured"}
                continue
            
            try:
                if channel == "sms":
                    result = await self._send_sms(recipient, message, priority, metadata)
                elif channel == "email":
                    result = await self._send_email(recipient, message, priority, metadata)
                elif channel == "push_notification":
                    result = await self._send_push_notification(recipient, message, priority, metadata)
                elif channel == "broadcast":
                    result = await self._send_broadcast(recipient, message, priority, metadata)
                else:
                    result = {"status": "not_implemented", "channel": channel}
                
                results[channel] = result
                
            except Exception as e:
                self.logger.error("alert_send_failed", channel=channel, error=str(e))
                results[channel] = {"status": "error", "error": str(e)}
        
        return results
    
    async def _send_sms(self, phone_number: str, message: str, priority: str, metadata: Optional[Dict]) -> Dict[str, Any]:
        """Send SMS via Twilio or other SMS provider."""
        provider = self.config["sms"]["provider"]
        
        if provider == "twilio":
            # Twilio SMS
            account_sid = os.getenv("TWILIO_ACCOUNT_SID")
            auth_token = os.getenv("TWILIO_AUTH_TOKEN")
            from_number = os.getenv("TWILIO_PHONE_NUMBER")
            
            if not all([account_sid, auth_token, from_number]):
                return {"status": "skipped", "reason": "twilio_not_configured"}
            
            try:
                url = f"https://api.twilio.com/2010-04-01/Accounts/{account_sid}/Messages.json"
                data = {
                    "From": from_number,
                    "To": phone_number,
                    "Body": message,
                }
                
                async with httpx.AsyncClient() as client:
                    response = await client.post(
                        url,
                        data=data,
                        auth=(account_sid, auth_token),
                        timeout=10.0,
                    )
                    
                    if response.status_code == 201:
                        self.logger.info("sms_sent", to=phone_number, provider="twilio")
                        return {"status": "sent", "provider": "twilio", "message_sid": response.json().get("sid")}
                    else:
                        return {"status": "error", "error": f"HTTP {response.status_code}"}
                        
            except Exception as e:
                return {"status": "error", "error": str(e)}
        
        # Fallback: Log SMS (for demo/testing)
        self.logger.info("sms_logged", to=phone_number, message=message[:50])
        return {"status": "logged", "note": "SMS provider not configured, logged instead"}
    
    async def _send_email(self, email: str, message: str, priority: str, metadata: Optional[Dict]) -> Dict[str, Any]:
        """Send email via SMTP, SendGrid, or EmailJS."""
        provider = self.config["email"]["provider"]
        
        if provider == "emailjs":
            # EmailJS via REST API
            public_key = os.getenv("EMAILJS_PUBLIC_KEY")
            private_key = os.getenv("EMAILJS_PRIVATE_KEY")  # Required for server-side
            service_id = os.getenv("EMAILJS_SERVICE_ID")
            template_id = os.getenv("EMAILJS_TEMPLATE_ID", "default")
            
            if not all([public_key, service_id]):
                return {"status": "skipped", "reason": "emailjs_not_configured"}
            
            # Check if private key is needed (for server-side calls)
            if not private_key:
                self.logger.warning("emailjs_private_key_missing", note="Server-side calls require private key")
            
            try:
                # EmailJS REST API endpoint
                url = f"https://api.emailjs.com/api/v1.0/email/send"
                
                subject = f"Disaster Alert - {metadata.get('disaster_type', 'Alert').upper()}" if metadata else "Disaster Alert"
                
                # Use TomTom API to detect location details
                location_info = {}
                
                if metadata:
                    location = metadata.get("location", {})
                    
                    if location and (location.get("latitude") and location.get("longitude")):
                        try:
                            from tools.tomtom_tools import TomTomMapsTool
                            tomtom = TomTomMapsTool()
                            
                            lat = location.get("latitude")
                            lon = location.get("longitude")
                            
                            # Reverse geocode to get address
                            try:
                                # TomTom reverse geocoding
                                reverse_geocode_url = f"{tomtom.base_url}/search/2/reverseGeocode/{lat},{lon}.json"
                                async with httpx.AsyncClient() as client:
                                    response = await client.get(
                                        reverse_geocode_url,
                                        params={"key": tomtom.api_key},
                                        timeout=10.0
                                    )
                                    response.raise_for_status()
                                    geocode_data = response.json()
                                    
                                    # Extract address from TomTom response
                                    address_result = geocode_data.get("addresses", [{}])[0]
                                    address_info = address_result.get("address", {})
                                    
                                    # Build address string
                                    address_parts = []
                                    if address_info.get("streetName"):
                                        street = address_info.get("streetName")
                                        if address_info.get("streetNumber"):
                                            street += f" {address_info.get('streetNumber')}"
                                        address_parts.append(street)
                                    if address_info.get("municipality"):
                                        address_parts.append(address_info.get("municipality"))
                                    if address_info.get("countrySubdivision"):
                                        address_parts.append(address_info.get("countrySubdivision"))
                                    if address_info.get("country"):
                                        address_parts.append(address_info.get("country"))
                                    
                                    full_address = ", ".join(address_parts) if address_parts else "Unknown Address"
                                    
                                    # Search for nearby important places (hospitals, shelters, etc.)
                                    nearby_places = []
                                    try:
                                        hospitals = await tomtom.search_nearby_places(
                                            lat, lon, "hospital", radius_meters=5000, limit=3
                                        )
                                        shelters_places = await tomtom.search_nearby_places(
                                            lat, lon, "shelter", radius_meters=5000, limit=3
                                        )
                                        
                                        nearby_places.extend([{"name": h["name"], "type": "Hospital", "distance": h["distance_meters"]} for h in hospitals])
                                        nearby_places.extend([{"name": s["name"], "type": "Shelter", "distance": s["distance_meters"]} for s in shelters_places])
                                    except Exception as e:
                                        self.logger.warning("nearby_places_search_failed", error=str(e))
                                    
                                    location_info = {
                                        "location_name": location.get("name", full_address.split(",")[0] if full_address else "Unknown Location"),
                                        "address": full_address,
                                        "latitude": str(lat),
                                        "longitude": str(lon),
                                        "coordinates": f"{lat}, {lon}",
                                        "nearby_places": "\n".join([
                                            f"• {p['name']} ({p['type']}) - {p['distance']/1000:.1f} km away"
                                            for p in nearby_places[:5]
                                        ]) if nearby_places else "",
                                    }
                                    
                                    self.logger.info("location_detected_via_tomtom", address=full_address)
                                    
                            except Exception as e:
                                self.logger.warning("tomtom_reverse_geocode_failed", error=str(e))
                                # Fallback: use basic location info
                                location_info = {
                                    "location_name": location.get("name", "Unknown Location"),
                                    "latitude": str(lat),
                                    "longitude": str(lon),
                                    "coordinates": f"{lat}, {lon}",
                                    "address": "Address detection unavailable",
                                }
                                
                        except Exception as e:
                            self.logger.warning("tomtom_location_detection_failed", error=str(e))
                            # Fallback: basic location info
                            if location:
                                location_info = {
                                    "location_name": location.get("name", "Unknown Location"),
                                    "latitude": str(location.get("latitude", "N/A")),
                                    "longitude": str(location.get("longitude", "N/A")),
                                    "coordinates": f"{location.get('latitude', 'N/A')}, {location.get('longitude', 'N/A')}",
                                    "address": "Address detection unavailable",
                                }
                
                # Format evacuation routes info
                evacuation_info = ""
                if metadata and metadata.get("evacuation_routes"):
                    routes = metadata.get("evacuation_routes", [])
                    route_details = []
                    for i, route in enumerate(routes[:3], 1):  # Show max 3 routes
                        distance = route.get("distance_meters", 0) / 1000  # Convert to km
                        duration = route.get("duration_seconds", 0) / 60  # Convert to minutes
                        route_details.append(f"Route {i}: {distance:.1f} km ({duration:.0f} min)")
                    evacuation_info = "\n".join(route_details)
                
                # EmailJS template parameters
                template_params = {
                    "to_email": email,
                    "subject": subject,
                    "message": message,
                    "priority": priority,
                    "disaster_type": metadata.get("disaster_type", "Unknown") if metadata else "Unknown",
                    "risk_level": metadata.get("risk_level", "Unknown") if metadata else "Unknown",
                    "timestamp": datetime.utcnow().isoformat(),
                    **location_info,  # Add location fields (address, coordinates, nearby places)
                    "evacuation_routes": evacuation_info,
                }
                
                data = {
                    "service_id": service_id,
                    "template_id": template_id,
                    "user_id": public_key,
                    "template_params": template_params,
                }
                
                # Add private key for server-side calls (if available)
                headers = {}
                if private_key:
                    headers["Authorization"] = f"Bearer {private_key}"
                    # Or use accessToken in data
                    data["accessToken"] = private_key
                
                async with httpx.AsyncClient() as client:
                    response = await client.post(url, json=data, headers=headers, timeout=10.0)
                    
                    if response.status_code == 200:
                        self.logger.info("email_sent", to=email, provider="emailjs")
                        return {"status": "sent", "provider": "emailjs", "response": response.text}
                    else:
                        return {"status": "error", "error": f"HTTP {response.status_code}: {response.text}"}
                        
            except Exception as e:
                return {"status": "error", "error": str(e)}
        
        elif provider == "sendgrid":
            api_key = os.getenv("SENDGRID_API_KEY")
            from_email = os.getenv("SENDGRID_FROM_EMAIL", "alerts@drmas.system")
            
            if not api_key:
                return {"status": "skipped", "reason": "sendgrid_not_configured"}
            
            try:
                url = "https://api.sendgrid.com/v3/mail/send"
                headers = {
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                }
                
                subject = f"Disaster Alert - {metadata.get('disaster_type', 'Alert').upper()}" if metadata else "Disaster Alert"
                
                data = {
                    "personalizations": [{"to": [{"email": email}]}],
                    "from": {"email": from_email},
                    "subject": subject,
                    "content": [{"type": "text/plain", "value": message}],
                }
                
                async with httpx.AsyncClient() as client:
                    response = await client.post(url, json=data, headers=headers, timeout=10.0)
                    
                    if response.status_code == 202:
                        self.logger.info("email_sent", to=email, provider="sendgrid")
                        return {"status": "sent", "provider": "sendgrid"}
                    else:
                        return {"status": "error", "error": f"HTTP {response.status_code}"}
                        
            except Exception as e:
                return {"status": "error", "error": str(e)}
        
        elif provider == "smtp":
            # SMTP email (would use aiosmtplib in production)
            self.logger.info("email_logged", to=email, message=message[:50])
            return {"status": "logged", "note": "SMTP email would be sent here"}
        
        # Fallback: Log email
        self.logger.info("email_logged", to=email, message=message[:50])
        return {"status": "logged", "note": "Email provider not configured, logged instead"}
    
    async def _send_push_notification(self, user_id: str, message: str, priority: str, metadata: Optional[Dict]) -> Dict[str, Any]:
        """Send push notification via FCM or OneSignal."""
        provider = self.config["push_notification"]["provider"]
        
        if provider == "fcm":
            server_key = os.getenv("FCM_SERVER_KEY")
            
            if not server_key:
                return {"status": "skipped", "reason": "fcm_not_configured"}
            
            # FCM push notification would be implemented here
            self.logger.info("push_notification_logged", to=user_id, provider="fcm")
            return {"status": "logged", "note": "FCM push notification would be sent here"}
        
        elif provider == "onesignal":
            app_id = os.getenv("ONESIGNAL_APP_ID")
            api_key = os.getenv("ONESIGNAL_API_KEY")
            
            if not all([app_id, api_key]):
                return {"status": "skipped", "reason": "onesignal_not_configured"}
            
            # OneSignal push notification would be implemented here
            self.logger.info("push_notification_logged", to=user_id, provider="onesignal")
            return {"status": "logged", "note": "OneSignal push notification would be sent here"}
        
        # Fallback: Log push notification
        self.logger.info("push_notification_logged", to=user_id, message=message[:50])
        return {"status": "logged", "note": "Push notification provider not configured, logged instead"}
    
    async def _send_broadcast(self, recipient: str, message: str, priority: str, metadata: Optional[Dict]) -> Dict[str, Any]:
        """Send broadcast alert (webhook, emergency broadcast system, etc.)."""
        # Store in database for webhook/API access
        # In production, this would integrate with:
        # - Emergency Broadcast System (EBS)
        # - Webhook endpoints
        # - Public alert APIs
        # - Social media APIs
        
        webhook_url = os.getenv("ALERT_WEBHOOK_URL")
        
        if webhook_url:
            try:
                async with httpx.AsyncClient() as client:
                    response = await client.post(
                        webhook_url,
                        json={
                            "recipient": recipient,
                            "message": message,
                            "priority": priority,
                            "metadata": metadata,
                            "timestamp": datetime.utcnow().isoformat(),
                        },
                        timeout=5.0,
                    )
                    
                    if response.status_code == 200:
                        self.logger.info("broadcast_sent", webhook=webhook_url)
                        return {"status": "sent", "method": "webhook"}
            except Exception as e:
                self.logger.warning("webhook_failed", error=str(e))
        
        # Always log broadcast alerts
        self.logger.info("broadcast_logged", recipient=recipient, message=message[:50], priority=priority)
        return {"status": "logged", "note": "Broadcast alert logged (would be sent via EBS/webhook in production)"}
    
    async def send_to_recipients(
        self,
        alerts: List[Dict[str, Any]],
        recipient_mapping: Optional[Dict[str, Dict[str, str]]] = None,
    ) -> Dict[str, Any]:
        """
        Send alerts to multiple recipients.
        
        Args:
            alerts: List of alert dictionaries with recipient, message, channels, etc.
            recipient_mapping: Optional mapping of recipient types to actual contact info
                              e.g., {"public": {"sms": "+1234567890", "email": "public@example.com"}}
        
        Returns:
            Summary of send results
        """
        if recipient_mapping is None:
            # Default recipient mapping (for demo)
            recipient_mapping = {
                "public": {
                    "sms": os.getenv("PUBLIC_ALERT_PHONE", ""),
                    "email": os.getenv("PUBLIC_ALERT_EMAIL", "public@example.com"),
                    "push_notification": "public_users",
                },
                "officials": {
                    "email": os.getenv("OFFICIALS_EMAIL", "officials@example.com"),
                    "sms": os.getenv("OFFICIALS_PHONE", ""),
                },
                "emergency_services": {
                    "email": os.getenv("EMERGENCY_EMAIL", "emergency@example.com"),
                    "sms": os.getenv("EMERGENCY_PHONE", ""),
                    "broadcast": "emergency_services",
                },
            }
        
        results = {}
        
        for alert in alerts:
            recipient_type = alert.get("recipient", "public")
            message = alert.get("message", "")
            channels = alert.get("channels", [])
            priority = alert.get("priority", "medium")
            metadata = {
                "disaster_type": alert.get("disaster_type"),
                "risk_level": alert.get("risk_level"),
            }
            
            # Get actual contact info for this recipient type
            contact_info = recipient_mapping.get(recipient_type, {})
            
            recipient_results = {}
            
            # Send via each channel
            for channel in channels:
                contact = contact_info.get(channel)
                if not contact:
                    # Use recipient_type as fallback identifier
                    contact = recipient_type
                
                channel_result = await self.send_alert(
                    recipient=contact,
                    message=message,
                    channels=[channel],
                    priority=priority,
                    metadata=metadata,
                )
                
                recipient_results[channel] = channel_result
            
            results[recipient_type] = recipient_results
        
        return {
            "total_alerts": len(alerts),
            "results": results,
            "timestamp": datetime.utcnow().isoformat(),
        }

