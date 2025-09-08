from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "Neural ResQ"
    VERSION: str = "1.0.0"
    
    # Groq API (only external dependency)
    GROQ_API_KEY: str
    
    # Database
    DATABASE_URL: str = "postgresql://user:password@localhost/neural_resq"
    
    # Audio Processing
    AUDIO_SAMPLE_RATE: int = 16000
    VAD_AGGRESSIVENESS: int = 2
    
    # Emergency Response
    EMERGENCY_RESPONSE_TIMEOUT: int = 30
    
    # Groq Models
    GROQ_WHISPER_MODEL: str = "whisper-large-v3"
    GROQ_LLM_MODEL: str = "llama3-70b-8192"
    
    class Config:
        env_file = ".env"

settings = Settings()
