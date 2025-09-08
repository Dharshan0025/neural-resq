from fastapi import APIRouter, WebSocket, WebSocketDisconnect, File, UploadFile
from app.services.keyword_detector import KeywordDetector
from app.services.groq_service import GroqService
from app.services.distress_analyzer import DistressAnalyzer
from app.services.emergency_responder import EmergencyResponder
from app.core.config import settings
import asyncio
import json
from datetime import datetime

router = APIRouter()


# Initialize services - All powered by Groq!
vad_service = VADService()
groq_service = GroqService(settings.GROQ_API_KEY)
keyword_detector = KeywordDetector()
distress_analyzer = DistressAnalyzer()
emergency_responder = EmergencyResponder()

@router.post("/analyze-voice")
async def analyze_voice_file(audio_file: UploadFile = File(...)):
    """
    Complete voice analysis pipeline using only Groq APIs
    """
    try:
        start_time = datetime.utcnow()
        
        # Read audio file
        audio_bytes = await audio_file.read()
        
        # Step 1: VAD check (only local processing needed)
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
        
        # Step 5: Emergency response using Groq Llama
        emergency_response = None
        if distress_analysis.get("requires_emergency_response", False):
            emergency_response = await emergency_responder.trigger_emergency_response(
                distress_analysis
            )
        
        processing_time = (datetime.utcnow() - start_time).total_seconds() * 1000
        
        return {
            "status": "analysis_complete",
            "processing_time_ms": processing_time,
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

@router.websocket("/stream")
async def voice_stream_websocket(websocket: WebSocket):
    """
    Real-time voice stream processing with Groq
    """
    await websocket.accept()
    
    try:
        await websocket.send_text(json.dumps({
            "status": "connected",
            "message": "Neural ResQ voice stream ready",
            "powered_by": "groq"
        }))
        
        while True:
            # Receive audio chunk
            data = await websocket.receive_bytes()
            
            # Process through Groq-powered pipeline
            result = await process_audio_chunk_groq(data)
            
            # Send result to client
            await websocket.send_text(json.dumps(result))
            
            # If emergency triggered, maintain connection for updates
            if result.get("emergency_triggered"):
                await websocket.send_text(json.dumps({
                    "status": "emergency_active",
                    "message": "Emergency response has been triggered. Monitoring continues.",
                    "incident_id": result.get("incident", {}).get("incident_id")
                }))
                
    except WebSocketDisconnect:
        print("WebSocket disconnected")
    except Exception as e:
        error_msg = {"error": f"WebSocket error: {str(e)}"}
        try:
            await websocket.send_text(json.dumps(error_msg))
        except:
            pass

async def process_audio_chunk_groq(audio_bytes: bytes) -> dict:
    """
    Process audio chunk using only Groq services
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
        
        # Step 5: Emergency response if needed
        response_result = {
            "status": "processed",
            "transcription": transcription,
            "keyword_analysis": keyword_result,
            "distress_analysis": distress_analysis,
            "timestamp": datetime.utcnow().isoformat(),
            "powered_by": "groq"
        }
        
        if distress_analysis.get("requires_emergency_response", False):
            emergency_response = await emergency_responder.trigger_emergency_response(distress_analysis)
            response_result.update({
                "status": "emergency_detected",
                "emergency_triggered": True,
                "emergency_response": emergency_response
            })
        
        return response_result
        
    except Exception as e:
        return {
            "status": "error",
            "message": f"Processing failed: {str(e)}",
            "timestamp": datetime.utcnow().isoformat()
        }

@router.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "Neural ResQ Voice Detection",
        "powered_by": "groq",
        "timestamp": datetime.utcnow().isoformat(),
        "models": {
            "whisper": "whisper-large-v3",
            "llm": "llama3-70b-8192"
        }
    }
