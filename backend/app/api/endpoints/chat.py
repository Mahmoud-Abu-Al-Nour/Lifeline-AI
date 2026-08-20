from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import logging
from app.services.rag_service import process_chat_query
from app.core.config import settings

logger = logging.getLogger(__name__)

router = APIRouter()

class ChatRequest(BaseModel):
    message: str
    language: str = "EN"

class SourceModel(BaseModel):
    citation_number: Optional[int] = None
    document: str
    page: Optional[int]
    section: Optional[str]
    score: Optional[float]

class ImageModel(BaseModel):
    image_id: str
    page: int
    caption: str
    path: str
    source_name: str
    source_url: str

class VideoModel(BaseModel):
    video_id: str
    category: str
    title: str
    provider: str
    url: str
    embed_url: str
    duration_seconds: Optional[int] = None
    source_name: str
    source_url: str

class ChatResponse(BaseModel):
    answer: str
    sources: List[SourceModel]
    images: List[ImageModel]
    videos: List[VideoModel] = Field(default_factory=list)
    claims: Optional[List[Dict[str, Any]]] = Field(default_factory=list)
    risk_level: Optional[str] = None
    triage_level: Optional[str] = None
    emergency_override: bool = False
    emergency: Optional[Dict[str, Any]] = None
    confidence_level: Optional[str] = None
    guardrail3_metrics: Optional[Dict[str, Any]] = Field(default=None)

@router.post("/", response_model=ChatResponse)
def chat_endpoint(request: ChatRequest):
    try:
        result = process_chat_query(request.message, language=request.language)
        
        # Safely convert Enums to values for Pydantic V2
        triage_lvl = result.get("triage_level")
        if hasattr(triage_lvl, "value"):
            triage_lvl = triage_lvl.value
            
        risk_lvl = result.get("risk_level")
        if hasattr(risk_lvl, "value"):
            risk_lvl = risk_lvl.value
            
        videos = result.get("videos", [])
        for v in videos:
            if hasattr(v.get("category"), "value"):
                v["category"] = v["category"].value
        
        import logging
        logging.error(f"DEBUG VIDEOS BEFORE ChatResponse: {videos}")

        return ChatResponse(
            answer=result["answer"],
            sources=result["sources"],
            images=result["images"],
            videos=result.get("videos", []),
            claims=result.get("claims", []),
            risk_level=risk_lvl,
            triage_level=triage_lvl,
            emergency_override=result.get("emergency_override", False),
            emergency=result.get("emergency"),
            confidence_level=result.get("confidence_level"),
            guardrail3_metrics=result.get("guardrail3_metrics"),
        )
    except ValueError as e:
        if "GEMINI_API_KEY" in str(e):
            raise HTTPException(status_code=400, detail="LLM provider is not configured. Please configure GEMINI_API_KEY.")
        raise HTTPException(status_code=400, detail=str(e))
    except RuntimeError as e:
        error_msg = str(e)
        if "LLM generation failed" in error_msg or "LLM constrained regeneration failed" in error_msg:
            # Hide sensitive api details from LLM errors
            if "API_KEY_INVALID" in error_msg or "401" in error_msg or "400" in error_msg:
                raise HTTPException(status_code=401, detail="Invalid LLM API key.")
            elif "429" in error_msg or "quota" in error_msg.lower() or "rate limit" in error_msg.lower():
                raise HTTPException(status_code=429, detail="LLM rate limit exceeded.")
            else:
                raise HTTPException(status_code=503, detail="LLM API is unavailable or returned a malformed response.")
        elif "Qdrant unavailable" in error_msg:
            raise HTTPException(status_code=503, detail="Knowledge base (Qdrant) is currently unavailable.")
        elif "Embedding failure" in error_msg:
            raise HTTPException(status_code=500, detail="Failed to generate embeddings for the query.")
        elif "Retrieval failure" in error_msg:
            raise HTTPException(status_code=500, detail="Failed to retrieve context from the knowledge base.")
        else:
            if settings.DEBUG:
                logger.exception("Chat endpoint failed with RuntimeError")
                raise HTTPException(status_code=500, detail={"message": "Internal server error", "error_type": type(e).__name__})
            raise HTTPException(status_code=500, detail="An unexpected internal error occurred.")
    except Exception as e:
        if settings.DEBUG:
            logger.exception("Chat endpoint failed with an unexpected exception")
            raise HTTPException(
                status_code=500,
                detail={
                    "message": "Internal server error",
                    "error_type": type(e).__name__
                }
            )
        raise HTTPException(status_code=500, detail="An unexpected internal error occurred.")
