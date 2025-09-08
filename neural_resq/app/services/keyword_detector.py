from app.services.groq_service import GroqService
from app.core.config import settings

class KeywordDetector:
    def __init__(self):
        self.groq_service = GroqService(settings.GROQ_API_KEY)
    
    async def detect_keywords(self, text: str) -> bool:
        """Use Groq Llama for intelligent keyword detection"""
        try:
            result = await self.groq_service.detect_keywords_with_llama(text)
            return result.get("has_emergency_keywords", False)
        except Exception as e:
            print(f"Keyword Detection Error: {e}")
            return False
    
    async def analyze_keywords(self, text: str) -> dict:
        """Get detailed keyword analysis"""
        return await self.groq_service.detect_keywords_with_llama(text)
