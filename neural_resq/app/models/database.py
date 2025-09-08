from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Text, JSON, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
import uuid

Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, unique=True, default=lambda: str(uuid.uuid4()))
    email = Column(String, unique=True, index=True)
    phone_number = Column(String, unique=True, index=True)
    first_name = Column(String)
    last_name = Column(String)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    emergency_contacts = relationship("EmergencyContact", back_populates="user")
    incidents = relationship("EmergencyIncident", back_populates="user")
    user_profile = relationship("UserProfile", back_populates="user", uselist=False)

class UserProfile(Base):
    __tablename__ = "user_profiles"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    medical_conditions = Column(JSON)  # Store medical info as JSON
    medications = Column(JSON)
    allergies = Column(JSON)
    blood_type = Column(String)
    emergency_preferences = Column(JSON)  # Notification preferences, etc.
    location_sharing_enabled = Column(Boolean, default=True)
    
    # Relationship
    user = relationship("User", back_populates="user_profile")

class EmergencyContact(Base):
    __tablename__ = "emergency_contacts"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    contact_name = Column(String)
    phone_number = Column(String)
    email = Column(String)
    relationship = Column(String)  # "family", "friend", "doctor", etc.
    priority_order = Column(Integer, default=1)  # 1 = highest priority
    is_active = Column(Boolean, default=True)
    
    # Relationship
    user = relationship("User", back_populates="emergency_contacts")

class EmergencyIncident(Base):
    __tablename__ = "emergency_incidents"
    
    id = Column(Integer, primary_key=True, index=True)
    incident_id = Column(String, unique=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    
    # Audio and Analysis Data
    audio_file_path = Column(String)
    transcription = Column(Text)
    
    # AI Analysis Results
    distress_level = Column(Float)
    primary_emotion = Column(String)
    emergency_type = Column(String)
    urgency = Column(String)
    keywords_detected = Column(JSON)
    confidence_score = Column(Float)
    
    # Location Data
    latitude = Column(Float)
    longitude = Column(Float)
    location_accuracy = Column(Float)
    address = Column(String)
    
    # Response Data
    requires_emergency_response = Column(Boolean)
    response_type = Column(String)
    services_needed = Column(JSON)
    priority_level = Column(Integer)
    estimated_response_time = Column(Integer)
    
    # Status Tracking
    status = Column(String, default="active")  # active, resolved, false_alarm
    created_at = Column(DateTime, default=func.now())
    resolved_at = Column(DateTime)
    
    # Relationships
    user = relationship("User", back_populates="incidents")
    responses = relationship("EmergencyResponse", back_populates="incident")
    notifications = relationship("NotificationLog", back_populates="incident")

class EmergencyResponse(Base):
    __tablename__ = "emergency_responses"
    
    id = Column(Integer, primary_key=True, index=True)
    incident_id = Column(Integer, ForeignKey("emergency_incidents.id"))
    service_type = Column(String)  # ambulance, police, fire, etc.
    status = Column(String)  # dispatched, en_route, arrived, completed
    dispatch_time = Column(DateTime, default=func.now())
    arrival_time = Column(DateTime)
    completion_time = Column(DateTime)
    response_details = Column(JSON)
    
    # Relationship
    incident = relationship("EmergencyIncident", back_populates="responses")

class NotificationLog(Base):
    __tablename__ = "notification_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    incident_id = Column(Integer, ForeignKey("emergency_incidents.id"))
    recipient_type = Column(String)  # emergency_contact, volunteer, service
    recipient_id = Column(String)
    notification_type = Column(String)  # sms, email, push, call
    status = Column(String)  # sent, delivered, failed
    sent_at = Column(DateTime, default=func.now())
    delivered_at = Column(DateTime)
    message_content = Column(Text)
    
    # Relationship
    incident = relationship("EmergencyIncident", back_populates="notifications")

class VoiceSession(Base):
    __tablename__ = "voice_sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, unique=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(Integer, ForeignKey("users.id"))
    start_time = Column(DateTime, default=func.now())
    end_time = Column(DateTime)
    session_type = Column(String)  # continuous, triggered, manual
    total_chunks_processed = Column(Integer, default=0)
    keywords_detected_count = Column(Integer, default=0)
    incidents_triggered = Column(Integer, default=0)
    session_data = Column(JSON)  # Store session metadata
