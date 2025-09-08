from app.services.groq_service import GroqService
from app.core.config import settings
from typing import Dict
from datetime import datetime

class DistressAnalyzer:
    def __init__(self):
        self.groq_service = GroqService(settings.GROQ_API_KEY)
    
    async def analyze_distress(self, text: str) -> Dict:
        """
        Comprehensive distress analysis using Groq Llama
        """
        try:
            # Get distress analysis from Groq
            analysis = await self.groq_service.analyze_distress_with_llama(text)
            
            # Add metadata
            analysis.update({
                "text": text,
                "timestamp": datetime.utcnow().isoformat(),
                "analysis_method": "groq_llama",
                "processed": True
            })
            
            return analysis
            
        except Exception as e:
            print(f"Distress Analysis Error: {e}")
            return {
                "text": text,
                "distress_level": 0.0,
                "primary_emotion": "unknown",
                "emergency_type": "none",
                "urgency": "low",
                "keywords_detected": [],
                "requires_emergency_response": False,
                "confidence_score": 0.0,
                "reasoning": f"Analysis failed: {str(e)}",
                "timestamp": datetime.utcnow().isoformat(),
                "analysis_method": "groq_llama",
                "processed": False,
                "error": str(e)
            }
