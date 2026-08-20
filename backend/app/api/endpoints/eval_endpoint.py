"""
eval_endpoint.py
Internal-only evaluation endpoint for retrieval quality measurement.

This endpoint is NOT part of the production API.
It is only used by the local evaluation script (eval_retrieval.py).
It MUST NOT be added to production routing.

Route: POST /api/v1/internal/eval_retrieve
Request: { "query": "...", "k": 10 }
Response: { "chunks": [...], "retrieval_time_ms": ... }

No LLM is called. No scope classification is applied.
Raw retrieval only — for measuring Precision@K.
"""
from fastapi import APIRouter
from pydantic import BaseModel
from typing import List, Optional
import time
import logging

from app.services.hybrid_retrieval import get_hybrid_service, COLLECTION_NAME

logger = logging.getLogger(__name__)
router = APIRouter()


class EvalRetrieveRequest(BaseModel):
    query: str
    k: int = 10


class RetrievedChunkModel(BaseModel):
    chunk_id: str
    page: Optional[int]
    section: Optional[str]
    subsection: Optional[str]
    scope: Optional[str]
    score: float
    text_preview: str


class EvalRetrieveResponse(BaseModel):
    query: str
    k: int
    chunks: List[RetrievedChunkModel]
    retrieval_time_ms: float


@router.post("/eval_retrieve", response_model=EvalRetrieveResponse)
def eval_retrieve(request: EvalRetrieveRequest):
    """
    INTERNAL EVALUATION ENDPOINT — not part of public API.
    Raw retrieval only: embedding + Qdrant query, no LLM, no scope guard.
    Used exclusively by eval_retrieval.py for Precision@K measurement.
    """
    if request.k < 1 or request.k > 50:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail="k must be between 1 and 50")
    
    t0 = time.perf_counter()
    
    hybrid_service = get_hybrid_service()
    embedder = hybrid_service.embedder
    query_vector = embedder.encode(request.query).tolist()
    
    q_client = hybrid_service.qdrant
    search_result = q_client.query_points(
        collection_name=COLLECTION_NAME,
        query=query_vector,
        limit=request.k,
    ).points
    
    t1 = time.perf_counter()
    retrieval_ms = round((t1 - t0) * 1000, 2)
    
    chunks = []
    for hit in search_result:
        payload = hit.payload
        chunks.append(RetrievedChunkModel(
            chunk_id=payload.get("chunk_id", str(hit.id)),
            page=payload.get("page"),
            section=payload.get("section"),
            subsection=payload.get("subsection"),
            scope=payload.get("scope"),
            score=round(hit.score, 6),
            text_preview=(payload.get("text") or "")[:200],
        ))
    
    logger.debug(
        "eval_retrieve | k=%d | retrieved=%d | time=%.1fms | query=%r",
        request.k, len(chunks), retrieval_ms, request.query[:60],
    )
    
    return EvalRetrieveResponse(
        query=request.query,
        k=request.k,
        chunks=chunks,
        retrieval_time_ms=retrieval_ms,
    )
