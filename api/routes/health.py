"""
Health Check Routes
"""
from fastapi import APIRouter
from pydantic import BaseModel
from datetime import datetime, UTC

router = APIRouter()


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    timestamp: str
    kb_loaded: bool


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    kb_loaded = False
    try:
        from knowledge_base.vectorstore import _vectorstore_instance
        kb_loaded = _vectorstore_instance is not None
    except Exception:
        pass

    return HealthResponse(
        status="healthy",
        service="AI IT Helpdesk Agent",
        version="1.0.0",
        timestamp=datetime.now(UTC).isoformat(),
        kb_loaded=kb_loaded,
    )
