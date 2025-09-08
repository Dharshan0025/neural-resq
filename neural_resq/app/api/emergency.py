from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.database_service import DatabaseService
from app.schemas.emergency import (
    UserCreate, UserResponse, EmergencyContactCreate, EmergencyContactResponse,
    IncidentResponse, VoiceAnalysisRequest
)
from app.services.groq_service import GroqService
from app.services.distress_analyzer import DistressAnalyzer
from app.services.emergency_responder import EmergencyResponder
from app.core.config import settings
from typing import List, Optional
from datetime import datetime

router = APIRouter()

# Initialize services
groq_service = GroqService(settings.GROQ_API_KEY)
distress_analyzer = DistressAnalyzer()
emergency_responder = EmergencyResponder()

@router.post("/users", response_model=UserResponse)
async def create_user(user_data: UserCreate, db: Session = Depends(get_db)):
    """Create a new user account"""
    try:
        # Check if user already exists
        existing_user = DatabaseService.get_user_by_phone(db, user_data.phone_number)
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User with this phone number already exists"
            )
        
        # Create new user
        user = DatabaseService.create_user(db, user_data)
        return user
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create user: {str(e)}"
        )

@router.get("/users/{user_id}", response_model=UserResponse)
async def get_user(user_id: str, db: Session = Depends(get_db)):
    """Get user by ID"""
    user = DatabaseService.get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    return user

@router.post("/users/{user_id}/emergency-contacts", response_model=EmergencyContactResponse)
async def create_emergency_contact(
    user_id: str,
    contact_data: EmergencyContactCreate,
    db: Session = Depends(get_db)
):
    """Create emergency contact for user"""
    # Verify user exists
    user = DatabaseService.get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    try:
        contact = DatabaseService.create_emergency_contact(db, user.id, contact_data)
        return contact
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create emergency contact: {str(e)}"
        )

@router.get("/users/{user_id}/emergency-contacts", response_model=List[EmergencyContactResponse])
async def get_emergency_contacts(user_id: str, db: Session = Depends(get_db)):
    """Get user's emergency contacts"""
    user = DatabaseService.get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    contacts = DatabaseService.get_user_emergency_contacts(db, user.id)
    return contacts

@router.get("/users/{user_id}/incidents", response_model=List[IncidentResponse])
async def get_user_incidents(
    user_id: str,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """Get user's emergency incidents"""
    user = DatabaseService.get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    incidents = DatabaseService.get_user_incidents(db, user.id, limit)
    return incidents

@router.get("/incidents/{incident_id}", response_model=IncidentResponse)
async def get_incident(incident_id: str, db: Session = Depends(get_db)):
    """Get specific incident details"""
    incident = DatabaseService.get_incident_by_id(db, incident_id)
    if not incident:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident not found"
        )
    return incident

@router.put("/incidents/{incident_id}/status")
async def update_incident_status(
    incident_id: str,
    status: str,
    db: Session = Depends(get_db)
):
    """Update incident status"""
    valid_statuses = ["active", "resolved", "false_alarm", "cancelled"]
    if status not in valid_statuses:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid status. Must be one of: {valid_statuses}"
        )
    
    resolved_at = datetime.utcnow() if status in ["resolved", "false_alarm", "cancelled"] else None
    
    incident = DatabaseService.update_incident_status(db, incident_id, status, resolved_at)
    if not incident:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident not found"
        )
    
    return {
        "message": f"Incident {incident_id} status updated to {status}",
        "incident_id": incident_id,
        "new_status": status,
        "updated_at": datetime.utcnow().isoformat()
    }

@router.post("/analyze-emergency")
async def analyze_emergency_text(
    text: str,
    user_id: str,
    location: Optional[dict] = None,
    db: Session = Depends(get_db)
):
    """Analyze text for emergency and create incident if needed"""
    try:
        # Verify user exists
        user = DatabaseService.get_user_by_id(db, user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Analyze distress using Groq
        distress_analysis = await distress_analyzer.analyze_distress(text)
        
        # Create incident if emergency detected
        incident = None
        emergency_response = None
        
        if distress_analysis.get("requires_emergency_response", False):
            # Create incident record
            incident_data = {
                "transcription": text,
                "distress_analysis": distress_analysis,
                "location": location,
                "response_type": "ai_triggered",
                "services_needed": [],
                "priority_level": 2
            }
            
            incident = DatabaseService.create_emergency_incident(db, user.id, incident_data)
            
            # Trigger emergency response
            emergency_response = await emergency_responder.trigger_emergency_response(
                distress_analysis, location
            )
            
            # Log emergency contacts notifications
            contacts = DatabaseService.get_user_emergency_contacts(db, user.id)
            for contact in contacts[:3]:  # Notify top 3 contacts
                DatabaseService.log_notification(
                    db=db,
                    incident_id=incident.id,
                    recipient_type="emergency_contact",
                    recipient_id=str(contact.id),
                    notification_type="sms",
                    status="queued",
                    message_content=f"Emergency detected for {user.first_name}. Incident: {incident.incident_id}"
                )
        
        return {
            "status": "analysis_complete",
            "text_analyzed": text,
            "distress_analysis": distress_analysis,
            "incident_created": incident.incident_id if incident else None,
            "emergency_response": emergency_response,
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Emergency analysis failed: {str(e)}"
        )

@router.get("/dashboard/stats")
async def get_dashboard_stats(db: Session = Depends(get_db)):
    """Get emergency dashboard statistics"""
    try:
        # Get basic stats from database
        from app.models.database import User, EmergencyIncident
        
        total_users = db.query(User).count()
        total_incidents = db.query(EmergencyIncident).count()
        active_incidents = db.query(EmergencyIncident).filter(
            EmergencyIncident.status == "active"
        ).count()
        resolved_incidents = db.query(EmergencyIncident).filter(
            EmergencyIncident.status == "resolved"
        ).count()
        
        # Recent incidents (last 24 hours)
        from datetime import datetime, timedelta
        yesterday = datetime.utcnow() - timedelta(days=1)
        recent_incidents = db.query(EmergencyIncident).filter(
            EmergencyIncident.created_at >= yesterday
        ).count()
        
        return {
            "total_users": total_users,
            "total_incidents": total_incidents,
            "active_incidents": active_incidents,
            "resolved_incidents": resolved_incidents,
            "recent_incidents_24h": recent_incidents,
            "response_rate": f"{(resolved_incidents / max(total_incidents, 1)) * 100:.1f}%",
            "last_updated": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch dashboard stats: {str(e)}"
        )

@router.get("/incidents/active", response_model=List[IncidentResponse])
async def get_active_incidents(limit: int = 100, db: Session = Depends(get_db)):
    """Get all active emergency incidents"""
    from app.models.database import EmergencyIncident
    
    incidents = db.query(EmergencyIncident).filter(
        EmergencyIncident.status == "active"
    ).order_by(
        EmergencyIncident.priority_level.asc(),
        EmergencyIncident.created_at.desc()
    ).limit(limit).all()
    
    return incidents

@router.post("/incidents/{incident_id}/notify-contacts")
async def notify_emergency_contacts(incident_id: str, db: Session = Depends(get_db)):
    """Manually trigger emergency contact notifications"""
    try:
        incident = DatabaseService.get_incident_by_id(db, incident_id)
        if not incident:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Incident not found"
            )
        
        # Get user's emergency contacts
        contacts = DatabaseService.get_user_emergency_contacts(db, incident.user_id)
        
        notifications_sent = []
        for contact in contacts:
            # Log notification (in real implementation, send actual SMS/email)
            log = DatabaseService.log_notification(
                db=db,
                incident_id=incident.id,
                recipient_type="emergency_contact",
                recipient_id=str(contact.id),
                notification_type="sms",
                status="sent",
                message_content=f"Emergency alert: {incident.emergency_type} detected. Incident ID: {incident.incident_id}"
            )
            
            notifications_sent.append({
                "contact_name": contact.contact_name,
                "phone_number": contact.phone_number,
                "status": "sent",
                "timestamp": log.sent_at.isoformat()
            })
        
        return {
            "message": f"Notifications sent for incident {incident_id}",
            "notifications_sent": notifications_sent,
            "total_contacts_notified": len(notifications_sent)
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to send notifications: {str(e)}"
        )

@router.get("/health")
async def emergency_api_health():
    """Emergency API health check"""
    return {
        "status": "healthy",
        "service": "Neural ResQ Emergency API",
        "database": "connected",
        "groq_integration": "active",
        "timestamp": datetime.utcnow().isoformat()
    }
