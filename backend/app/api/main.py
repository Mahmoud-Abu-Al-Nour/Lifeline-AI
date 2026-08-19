from fastapi import APIRouter
from app.api.endpoints import health, chat, eval_endpoint, emergency, hospitals

api_router = APIRouter()
api_router.include_router(health.router, prefix="/health", tags=["health"])
api_router.include_router(chat.router, prefix="/chat", tags=["chat"])
api_router.include_router(emergency.router, prefix="/emergency-contacts", tags=["emergency"])
api_router.include_router(hospitals.router, prefix="/hospitals", tags=["hospitals"])

# INTERNAL EVALUATION ENDPOINT — not part of public production API
# Only used by local eval_retrieval.py script for Precision@K measurement
api_router.include_router(eval_endpoint.router, prefix="/internal", tags=["internal-eval"])
