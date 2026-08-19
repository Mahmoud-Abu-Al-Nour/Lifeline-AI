from fastapi import APIRouter
from app.core.config import settings

router = APIRouter()

@router.get("")
def health_check():
    """
    Basic health check endpoint.
    """
    return {
        "status": "ok", 
        "service": "Lifeline AI",
        "llm_configured": bool(settings.GEMINI_API_KEY)
    }
