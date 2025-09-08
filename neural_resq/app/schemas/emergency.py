from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime

class UserCreate(BaseModel):
    email: str
    phone_number: str
    first_name: str
    last_name: str

class UserResponse(BaseModel):
    id: int
    user_id: str
    email: str
    phone_number: str
    first_name: str
    last_name: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True

class EmergencyContactCreate(BaseModel):
    contact_name: str
    phone_number: str
    email: Optional[str] = None
    relationship: str
    priority_order: int = 1

class EmergencyContactResponse(BaseModel):
    id: int
    contact_name: str
    phone_number: str
    email: Optional[str]
    relationship: str
    priority_order: int
    is_active: bool

    class Config:
        from_attributes = True

class IncidentCreate(BaseModel):
    transcription: str
    distress_analysis: Dict[str, Any]
    location: Optional[Dict[str, float]] = None
    audio_file_path: Optional[str] = None

class IncidentResponse(BaseModel):
    id: int
    incident_id: str
    transcription: str
    distress_level: float
    primary_emotion: str
    emergency_type: str
    urgency: str
    status: str
    created_at: datetime
    location: Optional[Dict[str, float]] = None

    class Config:
        from_attributes = True

class VoiceAnalysisRequest(BaseModel):
    audio_file: Optional[str] = None
    location: Optional[Dict[str, float]] = None
    user_id: str

class VoiceAnalysisResponse(BaseModel):
    status: str
    processing_time_ms: float
    transcription: Optional[str] = None
    distress_analysis: Optional[Dict[str, Any]] = None
    emergency_response: Optional[Dict[str, Any]] = None
    incident_id: Optional[str] = None
