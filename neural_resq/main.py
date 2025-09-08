from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from app.api import voice_detection, emergency
from app.core.config import settings
from app.core.database import init_db
import uvicorn

# Initialize database tables
init_db()

app = FastAPI(
    title="Neural ResQ - AI Emergency Response",
    description="Voice-triggered emergency detection system with database persistence",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(voice_detection.router, prefix="/api/v1/voice", tags=["Voice Detection"])
app.include_router(emergency.router, prefix="/api/v1/emergency", tags=["Emergency"])

@app.get("/")
async def root():
    return {
        "message": "Neural ResQ - AI Emergency Response System",
        "version": settings.VERSION,
        "powered_by": "groq",
        "database": "connected"
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
