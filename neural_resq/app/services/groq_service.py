from groq import Groq
import tempfile
import os
import json
from typing import Optional, Dict, List
import aiohttp
import asyncio

class GroqService:
    def __init__(self, api_key: str):
        self.client = Groq(api_key=api_key)
        self.models = {
            "whisper": "whisper-large-v3",
            "llama": "llama3-70b-8192",  # For text analysis
            "mixtral": "mixtral-8x7b-32768"  # Alternative for analysis
        }
    
    async def transcribe_audio(self, audio_bytes: bytes, filename: str = "audio.wav") -> Optional[str]:
        """
        Transcribe audio using Groq Whisper API
        """
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as temp_file:
                temp_file.write(audio_bytes)
                temp_file_path = temp_file.name
            
            with open(temp_file_path, "rb") as audio_file:
                transcription = self.client.audio.transcriptions.create(
                    file=audio_file,
                    model=self.models["whisper"],
                    response_format="text",
                    language="en"
                )
            
            os.unlink(temp_file_path)
            return transcription
            
        except Exception as e:
            print(f"Transcription Error: {e}")
            return None
    
    async def analyze_distress_with_llama(self, text: str) -> Dict:
        """
        Use Groq's Llama model for comprehensive distress analysis
        """
        try:
            distress_prompt = f"""
            Analyze the following text for emergency distress and emotional state. Provide a JSON response with:
            
            1. distress_level: float (0.0 to 1.0, where 1.0 is maximum distress)
            2. primary_emotion: string (fear, anger, sadness, panic, calm, neutral)
            3. emergency_type: string (medical, violence, fire, accident, mental_health, none)
            4. urgency: string (critical, urgent, moderate, low)
            5. keywords_detected: array of emergency keywords found
            6. requires_emergency_response: boolean
            7. confidence_score: float (0.0 to 1.0)
            8. reasoning: string explaining the analysis
            
            Text to analyze: "{text}"
            
            Respond ONLY with valid JSON, no other text:
            """
            
            response = self.client.chat.completions.create(
                messages=[{
                    "role": "system",
                    "content": "You are an expert emergency response AI that analyzes text for distress signals. Always respond with valid JSON only."
                }, {
                    "role": "user",
                    "content": distress_prompt
                }],
                model=self.models["llama"],
                temperature=0.1,
                max_tokens=500
            )
            
            # Parse JSON response
            analysis_json = response.choices[0].message.content.strip()
            analysis = json.loads(analysis_json)
            
            return analysis
            
        except Exception as e:
            print(f"Distress Analysis Error: {e}")
            return {
                "distress_level": 0.0,
                "primary_emotion": "unknown",
                "emergency_type": "none",
                "urgency": "low",
                "keywords_detected": [],
                "requires_emergency_response": False,
                "confidence_score": 0.0,
                "reasoning": f"Analysis failed: {str(e)}"
            }
    
    async def detect_keywords_with_llama(self, text: str) -> Dict:
        """
        Use Groq's Llama for intelligent keyword detection
        """
        try:
            keyword_prompt = f"""
            Analyze this text for emergency keywords and phrases. Return JSON with:
            
            1. has_emergency_keywords: boolean
            2. detected_keywords: array of specific emergency words/phrases found
            3. context_analysis: string describing the context
            4. emergency_probability: float (0.0 to 1.0)
            
            Emergency keywords include: help, emergency, rescue, danger, hurt, injured, attack, fire, accident, medical, etc.
            
            Text: "{text}"
            
            Respond with valid JSON only:
            """
            
            response = self.client.chat.completions.create(
                messages=[{
                    "role": "system",
                    "content": "You are an emergency keyword detection AI. Respond with JSON only."
                }, {
                    "role": "user",
                    "content": keyword_prompt
                }],
                model=self.models["llama"],
                temperature=0.1,
                max_tokens=200
            )
            
            result = json.loads(response.choices[0].message.content.strip())
            return result
            
        except Exception as e:
            print(f"Keyword Detection Error: {e}")
            return {
                "has_emergency_keywords": False,
                "detected_keywords": [],
                "context_analysis": "Analysis failed",
                "emergency_probability": 0.0
            }
    
    async def generate_emergency_response(self, distress_analysis: Dict, location: Dict = None) -> Dict:
        """
        Use Groq's Llama to generate appropriate emergency response
        """
        try:
            location_info = f"Location: {location}" if location else "Location: Unknown"
            
            response_prompt = f"""
            Based on this distress analysis, generate an emergency response plan. Return JSON with:
            
            1. response_type: string (immediate, urgent, standard, monitoring)
            2. services_needed: array of services (ambulance, police, fire, mental_health)
            3. priority_level: integer (1=highest, 5=lowest)
            4. estimated_response_time: integer (seconds)
            5. actions_to_take: array of immediate actions
            6. follow_up_required: boolean
            7. incident_summary: string
            
            Distress Analysis:
            - Distress Level: {distress_analysis.get('distress_level', 0)}
            - Emergency Type: {distress_analysis.get('emergency_type', 'unknown')}
            - Urgency: {distress_analysis.get('urgency', 'low')}
            - Primary Emotion: {distress_analysis.get('primary_emotion', 'unknown')}
            
            {location_info}
            
            Respond with valid JSON only:
            """
            
            response = self.client.chat.completions.create(
                messages=[{
                    "role": "system",
                    "content": "You are an emergency response coordinator AI. Generate appropriate response plans based on distress analysis."
                }, {
                    "role": "user",
                    "content": response_prompt
                }],
                model=self.models["llama"],
                temperature=0.2,
                max_tokens=400
            )
            
            response_plan = json.loads(response.choices[0].message.content.strip())
            return response_plan
            
        except Exception as e:
            print(f"Emergency Response Generation Error: {e}")
            return {
                "response_type": "standard",
                "services_needed": ["emergency_services"],
                "priority_level": 3,
                "estimated_response_time": 600,
                "actions_to_take": ["Contact emergency services"],
                "follow_up_required": True,
                "incident_summary": f"Emergency response generation failed: {str(e)}"
            }
