from sqlalchemy.orm import Session
from app.models.database import User, EmergencyIncident, EmergencyContact, EmergencyResponse, NotificationLog
from app.schemas.emergency import UserCreate, IncidentCreate, EmergencyContactCreate
from typing import Optional, List, Dict, Any
from datetime import datetime
import uuid

class DatabaseService:
    
    @staticmethod
    def create_user(db: Session, user_data: UserCreate) -> User:
        """Create a new user"""
        db_user = User(
            user_id=str(uuid.uuid4()),
            email=user_data.email,
            phone_number=user_data.phone_number,
            first_name=user_data.first_name,
            last_name=user_data.last_name
        )
        db.add(db_user)
        db.commit()
        db.refresh(db_user)
        return db_user
    
    @staticmethod
    def get_user_by_id(db: Session, user_id: str) -> Optional[User]:
        """Get user by user_id"""
        return db.query(User).filter(User.user_id == user_id).first()
    
    @staticmethod
    def get_user_by_phone(db: Session, phone_number: str) -> Optional[User]:
        """Get user by phone number"""
        return db.query(User).filter(User.phone_number == phone_number).first()
    
    @staticmethod
    def create_emergency_incident(
        db: Session, 
        user_id: int, 
        incident_data: Dict[str, Any]
    ) -> EmergencyIncident:
        """Create new emergency incident"""
        
        distress_analysis = incident_data.get("distress_analysis", {})
        location = incident_data.get("location", {})
        
        incident = EmergencyIncident(
            incident_id=f"NR-{datetime.now().strftime('%Y%m%d%H%M')}-{str(uuid.uuid4())[:8].upper()}",
            user_id=user_id,
            audio_file_path=incident_data.get("audio_file_path"),
            transcription=incident_data.get("transcription", ""),
            
            # Distress analysis
            distress_level=distress_analysis.get("distress_level", 0.0),
            primary_emotion=distress_analysis.get("primary_emotion", "unknown"),
            emergency_type=distress_analysis.get("emergency_type", "unknown"),
            urgency=distress_analysis.get("urgency", "low"),
            keywords_detected=distress_analysis.get("keywords_detected", []),
            confidence_score=distress_analysis.get("confidence_score", 0.0),
            requires_emergency_response=distress_analysis.get("requires_emergency_response", False),
            
            # Location
            latitude=location.get("latitude"),
            longitude=location.get("longitude"),
            location_accuracy=location.get("accuracy"),
            address=location.get("address"),
            
            # Response info
            response_type=incident_data.get("response_type", "standard"),
            services_needed=incident_data.get("services_needed", []),
            priority_level=incident_data.get("priority_level", 3),
            estimated_response_time=incident_data.get("estimated_response_time", 600)
        )
        
        db.add(incident)
        db.commit()
        db.refresh(incident)
        return incident
    
    @staticmethod
    def get_user_incidents(db: Session, user_id: int, limit: int = 50) -> List[EmergencyIncident]:
        """Get user's emergency incidents"""
        return db.query(EmergencyIncident)\
                 .filter(EmergencyIncident.user_id == user_id)\
                 .order_by(EmergencyIncident.created_at.desc())\
                 .limit(limit).all()
    
    @staticmethod
    def get_incident_by_id(db: Session, incident_id: str) -> Optional[EmergencyIncident]:
        """Get incident by incident_id"""
        return db.query(EmergencyIncident)\
                 .filter(EmergencyIncident.incident_id == incident_id).first()
    
    @staticmethod
    def update_incident_status(
        db: Session, 
        incident_id: str, 
        status: str, 
        resolved_at: Optional[datetime] = None
    ) -> Optional[EmergencyIncident]:
        """Update incident status"""
        incident = db.query(EmergencyIncident)\
                    .filter(EmergencyIncident.incident_id == incident_id).first()
        
        if incident:
            incident.status = status
            if resolved_at:
                incident.resolved_at = resolved_at
            db.commit()
            db.refresh(incident)
        
        return incident
    
    @staticmethod
    def create_emergency_contact(
        db: Session, 
        user_id: int, 
        contact_data: EmergencyContactCreate
    ) -> EmergencyContact:
        """Create emergency contact for user"""
        contact = EmergencyContact(
            user_id=user_id,
            contact_name=contact_data.contact_name,
            phone_number=contact_data.phone_number,
            email=contact_data.email,
            relationship=contact_data.relationship,
            priority_order=contact_data.priority_order
        )
        
        db.add(contact)
        db.commit()
        db.refresh(contact)
        return contact
    
    @staticmethod
    def get_user_emergency_contacts(db: Session, user_id: int) -> List[EmergencyContact]:
        """Get user's emergency contacts"""
        return db.query(EmergencyContact)\
                 .filter(EmergencyContact.user_id == user_id, EmergencyContact.is_active == True)\
                 .order_by(EmergencyContact.priority_order).all()
    
    @staticmethod
    def log_notification(
        db: Session,
        incident_id: int,
        recipient_type: str,
        recipient_id: str,
        notification_type: str,
        status: str,
        message_content: str
    ) -> NotificationLog:
        """Log notification attempt"""
        log = NotificationLog(
            incident_id=incident_id,
            recipient_type=recipient_type,
            recipient_id=recipient_id,
            notification_type=notification_type,
            status=status,
            message_content=message_content
        )
        
        db.add(log)
        db.commit()
        db.refresh(log)
        return log
