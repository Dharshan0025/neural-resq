from app.services.groq_service import GroqService
from app.core.config import settings
from typing import Dict
from datetime import datetime
import uuid

class EmergencyResponder:
    def __init__(self):
        self.groq_service = GroqService(settings.GROQ_API_KEY)
    
    async def trigger_emergency_response(self, distress_analysis: Dict, user_location: Dict = None) -> Dict:
        """
        Generate and trigger emergency response using Groq AI
        """
        try:
            if not distress_analysis.get("requires_emergency_response", False):
                return {
                    "status": "no_action",
                    "message": "No emergency response required",
                    "distress_level": distress_analysis.get("distress_level", 0)
                }
            
            # Generate response plan using Groq
            response_plan = await self.groq_service.generate_emergency_response(
                distress_analysis, user_location
            )
            
            # Create incident record
            incident = {
                "incident_id": self._generate_incident_id(),
                "timestamp": datetime.utcnow().isoformat(),
                "status": "active",
                "location": user_location,
                "distress_analysis": distress_analysis,
                "response_plan": response_plan,
                "services_dispatched": [],
                "notifications_sent": []
            }
            
            # Execute response plan
            dispatch_result = await self._execute_response_plan(incident, response_plan)
            incident["services_dispatched"] = dispatch_result.get("services", [])
            
            # Send notifications
            notification_result = await self._send_notifications(incident)
            incident["notifications_sent"] = notification_result.get("notifications", [])
            
            return {
                "status": "emergency_triggered",
                "incident": incident,
                "message": f"Emergency response activated for {response_plan.get('response_type', 'standard')} priority incident"
            }
            
        except Exception as e:
            print(f"Emergency Response Error: {e}")
            return {
                "status": "error",
                "message": f"Emergency response failed: {str(e)}",
                "error": str(e)
            }
    
    def _generate_incident_id(self) -> str:
        """Generate unique incident ID"""
        return f"NR-{datetime.now().strftime('%Y%m%d%H%M')}-{str(uuid.uuid4())[:8].upper()}"
    
    async def _execute_response_plan(self, incident: Dict, response_plan: Dict) -> Dict:
        """Execute the AI-generated response plan"""
        services_dispatched = []
        
        for service in response_plan.get("services_needed", []):
            # Simulate service dispatch (replace with real API integrations)
            service_dispatch = {
                "service": service,
                "status": "dispatched",
                "dispatch_time": datetime.utcnow().isoformat(),
                "eta_seconds": response_plan.get("estimated_response_time", 600),
                "priority": response_plan.get("priority_level", 3)
            }
            services_dispatched.append(service_dispatch)
        
        return {"services": services_dispatched}
    
    async def _send_notifications(self, incident: Dict) -> Dict:
        """Send emergency notifications"""
        notifications = []
        
        # Emergency contacts notification
        notifications.append({
            "type": "emergency_contact",
            "recipient": "primary_contact",
            "status": "sent",
            "timestamp": datetime.utcnow().isoformat(),
            "message": f"Emergency incident {incident['incident_id']} has been triggered"
        })
        
        # Nearby volunteers notification
        if incident["location"]:
            notifications.append({
                "type": "volunteer_alert",
                "recipient": "nearby_volunteers",
                "status": "sent",
                "timestamp": datetime.utcnow().isoformat(),
                "radius_km": 5
            })
        
        # Emergency services notification
        notifications.append({
            "type": "emergency_services",
            "recipient": "dispatch_center",
            "status": "sent",
            "timestamp": datetime.utcnow().isoformat(),
            "incident_data": incident["distress_analysis"]
        })
        
        return {"notifications": notifications}
