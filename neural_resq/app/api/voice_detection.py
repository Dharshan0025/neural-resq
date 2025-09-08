from fastapi import APIRouter, WebSocket, WebSocketDisconnect, File, UploadFile, Depends
from sqlalchemy.orm import Session
from app.services.keyword_detector import KeywordDetector
from app.services.vad_service import VADService
from app.services.groq_service import GroqService
from app.services.distress_analyzer import DistressAnalyzer
from app.services.emergency_responder import EmergencyResponder
from app.services.database_service import DatabaseService
from app.core.config import settings
from app.core.database import get_db
import asyncio
import json
from datetime import datetime
from typing import Optional

router = APIRouter()

# Initialize services
vad_service = VADService()
groq_service = GroqService(settings.GROQ_API_KEY)
keyword_detector = KeywordDetector()
distress_analyzer = DistressAnalyzer()
emergency_responder = EmergencyResponder()

@router.post("/analyze-voice")
async def analyze_voice_file(
    audio_file: UploadFile = File(...),
    user_id: str = None,
    location: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Complete voice analysis pipeline with database integration
    """
    try:
        start_time = datetime.utcnow()
        
        # Parse location if provided
        location_data = None
        if location:
            import json
            location_data = json.loads(location)
        
        # Verify user if provided
        user = None
        if user_id:
            user = DatabaseService.get_user_by_id(db, user_id)
            if not user:
                return {"error": "User not found", "user_id": user_id}
        
        # Read audio file
        audio_bytes = await audio_file.read()
        
        # Step 1: VAD check
        has_voice, vad_confidence = vad_service.has_human_voice(audio_bytes)
        
        if not has_voice:
            return {
                "status": "no_voice_detected",
                "vad_confidence": vad_confidence,
                "message": "No human voice detected in audio",
                "processing_time_ms": (datetime.utcnow() - start_time).total_seconds() * 1000
            }
        
        # Step 2: Transcribe using Groq Whisper
        transcription = await groq_service.transcribe_audio(audio_bytes)
        
        if not transcription:
            return {
                "status": "transcription_failed",
                "message": "Could not transcribe audio",
                "processing_time_ms": (datetime.utcnow() - start_time).total_seconds() * 1000
            }
        
        # Step 3: Keyword detection using Groq Llama
        keyword_analysis = await keyword_detector.analyze_keywords(transcription)
        
        if not keyword_analysis.get("has_emergency_keywords", False):
            return {
                "status": "no_emergency_keywords",
                "transcription": transcription,
                "keyword_analysis": keyword_analysis,
                "message": "No emergency keywords detected",
                "processing_time_ms": (datetime.utcnow() - start_time).total_seconds() * 1000
            }
        
        # Step 4: Distress analysis using Groq Llama
        distress_analysis = await distress_analyzer.analyze_distress(transcription)
        
        # Step 5: Create incident and emergency response if needed
        incident = None
        emergency_response = None
        
        if distress_analysis.get("requires_emergency_response", False) and user:
            # Create incident record
            incident_data = {
                "transcription": transcription,
                "distress_analysis": distress_analysis,
                "location": location_data,
                "audio_file_path": f"audio/{audio_file.filename}",  # Store audio file path
                "response_type": "voice_triggered",
                "services_needed": [],
                "priority_level": 1 if distress_analysis.get("urgency") == "critical" else 2
            }
            
            incident = DatabaseService.create_emergency_incident(db, user.id, incident_data)
            
            # Trigger emergency response
            emergency_response = await emergency_responder.trigger_emergency_response(
                distress_analysis, location_data
            )
            
            # Notify emergency contacts
            contacts = DatabaseService.get_user_emergency_contacts(db, user.id)
            for contact in contacts[:3]:  # Top 3 priority contacts
                DatabaseService.log_notification(
                    db=db,
                    incident_id=incident.id,
                    recipient_type="emergency_contact",
                    recipient_id=str(contact.id),
                    notification_type="sms",
                    status="queued",
                    message_content=f"EMERGENCY: Voice distress detected for {user.first_name} {user.last_name}. Incident: {incident.incident_id}"
                )
        
        processing_time = (datetime.utcnow() - start_time).total_seconds() * 1000
        
        return {
            "status": "analysis_complete",
            "processing_time_ms": processing_time,
            "user_id": user_id,
            "incident_id": incident.incident_id if incident else None,
            "pipeline_results": {
                "vad_result": {
                    "has_voice": has_voice,
                    "confidence": vad_confidence
                },
                "transcription": transcription,
                "keyword_analysis": keyword_analysis,
                "distress_analysis": distress_analysis,
                "emergency_response": emergency_response
            },
            "ai_powered_by": "groq",
            "models_used": {
                "transcription": "whisper-large-v3",
                "analysis": "llama3-70b-8192"
            }
        }
        
    except Exception as e:
        return {
            "status": "error",
            "message": f"Analysis pipeline failed: {str(e)}",
            "error": str(e),
            "processing_time_ms": (datetime.utcnow() - start_time).total_seconds() * 1000
        }

@router.websocket("/stream/{user_id}")
async def voice_stream_websocket(websocket: WebSocket, user_id: str):
    """
    Real-time voice stream processing with database logging
    """
    await websocket.accept()
    
    # Get database session
    db = next(get_db())
    
    try:
        # Verify user
        user = DatabaseService.get_user_by_id(db, user_id)
        if not user:
            await websocket.send_text(json.dumps({
                "error": "User not found",
                "user_id": user_id
            }))
            return
        
        # Create voice session record
        from app.models.database import VoiceSession
        session = VoiceSession(
            user_id=user.id,
            session_type="realtime_stream",
            session_data={"websocket": True}
        )
        db.add(session)
        db.commit()
        db.refresh(session)
        
        await websocket.send_text(json.dumps({
            "status": "connected",
            "message": f"Neural ResQ voice stream ready for {user.first_name}",
            "session_id": session.session_id,
            "powered_by": "groq"
        }))
        
        chunks_processed = 0
        keywords_detected = 0
        incidents_triggered = 0
        
        while True:
            # Receive audio chunk
            data = await websocket.receive_bytes()
            chunks_processed += 1
            
            # Process through Groq-powered pipeline
            result = await process_audio_chunk_with_db(data, user, db)
            
            # Update counters
            if result.get("keyword_analysis", {}).get("has_emergency_keywords"):
                keywords_detected += 1
            
            if result.get("emergency_triggered"):
                incidents_triggered += 1
            
            # Send result to client
            result["session_stats"] = {
                "chunks_processed": chunks_processed,
                "keywords_detected": keywords_detected,
                "incidents_triggered": incidents_triggered
            }
            
            await websocket.send_text(json.dumps(result))
                
    except WebSocketDisconnect:
        print(f"WebSocket disconnected for user {user_id}")
    except Exception as e:
        error_msg = {"error": f"WebSocket error: {str(e)}"}
        try:
            await websocket.send_text(json.dumps(error_msg))
        except:
            pass
    finally:
        # Update session end time
        if 'session' in locals():
            session.end_time = datetime.utcnow()
            session.total_chunks_processed = chunks_processed
            session.keywords_detected_count = keywords_detected
            session.incidents_triggered = incidents_triggered
            db.commit()
        db.close()

async def process_audio_chunk_with_db(audio_bytes: bytes, user, db: Session) -> dict:
    """
    Process audio chunk with database integration
    """
    try:
        # Step 1: VAD check
        has_voice, vad_confidence = vad_service.has_human_voice(audio_bytes)
        
        if not has_voice:
            return {
                "status": "no_voice",
                "vad_confidence": vad_confidence,
                "timestamp": datetime.utcnow().isoformat()
            }
        
        # Step 2: Groq Whisper transcription
        transcription = await groq_service.transcribe_audio(audio_bytes)
        
        if not transcription:
            return {
                "status": "transcription_failed",
                "has_voice": True,
                "timestamp": datetime.utcnow().isoformat()
            }
        
        # Step 3: Groq Llama keyword detection
        keyword_result = await groq_service.detect_keywords_with_llama(transcription)
        
        if not keyword_result.get("has_emergency_keywords", False):
            return {
                "status": "monitoring",
                "transcription": transcription,
                "emergency_probability": keyword_result.get("emergency_probability", 0),
                "timestamp": datetime.utcnow().isoformat()
            }
        
        # Step 4: Groq Llama distress analysis
        distress_analysis = await groq_service.analyze_distress_with_llama(transcription)
        
        # Step 5: Create incident if needed
        response_result = {
            "status": "processed",
            "transcription": transcription,
            "keyword_analysis": keyword_result,
            "distress_analysis": distress_analysis,
            "timestamp": datetime.utcnow().isoformat(),
            "powered_by": "groq"
        }
        
        if distress_analysis.get("requires_emergency_response", False):
            # Create incident
            incident_data = {
                "transcription": transcription,
                "distress_analysis": distress_analysis,
                "response_type": "realtime_stream",
                "priority_level": 1
            }
            
            incident = DatabaseService.create_emergency_incident(db, user.id, incident_data)
            
            # Trigger emergency response
            emergency_response = await emergency_responder.trigger_emergency_response(distress_analysis)
            
            response_result.update({
                "status": "emergency_detected",
                "emergency_triggered": True,
                "incident_id": incident.incident_id,
                "emergency_response": emergency_response
            })
        
        return response_result
        
    except Exception as e:
        return {
            "status": "error",
            "message": f"Processing failed: {str(e)}",
            "timestamp": datetime.utcnow().isoformat()
        }

@router.get("/sessions/{user_id}")
async def get_user_voice_sessions(user_id: str, limit: int = 10, db: Session = Depends(get_db)):
    """Get user's voice sessions"""
    user = DatabaseService.get_user_by_id(db, user_id)
    if not user:
        return {"error": "User not found"}
    
    from app.models.database import VoiceSession
    sessions = db.query(VoiceSession).filter(
        VoiceSession.user_id == user.id
    ).order_by(
        VoiceSession.start_time.desc()
    ).limit(limit).all()
    
    return {
        "user_id": user_id,
        "sessions": [
            {
                "session_id": s.session_id,
                "start_time": s.start_time.isoformat(),
                "end_time": s.end_time.isoformat() if s.end_time else None,
                "session_type": s.session_type,
                "chunks_processed": s.total_chunks_processed,
                "keywords_detected": s.keywords_detected_count,
                "incidents_triggered": s.incidents_triggered
            } for s in sessions
        ]
    }
