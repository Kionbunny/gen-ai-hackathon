"""
FastAPI Application — REST API gateway for the IT Helpdesk Agent.
"""
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes import tickets, health

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    logger.info("Starting AI IT Helpdesk Agent API...")
    # Warm up vector store on startup
    try:
        from knowledge_base.vectorstore import get_vectorstore
        get_vectorstore()
        logger.info("Knowledge Base vector store loaded ✓")
    except Exception as e:
        logger.warning(f"KB not loaded (run `python -m knowledge_base.loader` first): {e}")
    yield
    logger.info("Shutting down AI IT Helpdesk Agent API")


app = FastAPI(
    title="AI IT Helpdesk Agent",
    description=(
        "Agentic AI system for autonomous IT support ticket resolution. "
        "Uses a multi-agent Perceive → Plan → Act → Reflect pipeline with "
        "confidence-gated human escalation."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# CORS — allow chat front-end origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:8080"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routes
app.include_router(health.router, prefix="/api/v1", tags=["Health"])
app.include_router(tickets.router, prefix="/api/v1/tickets", tags=["Tickets"])
