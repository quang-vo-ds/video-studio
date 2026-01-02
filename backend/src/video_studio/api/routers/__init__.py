from .files import router as files_router
from .ingestion import router as ingestion_router
from .insights import router as insights_router
from .retrieval import router as retrieval_router

__all__ = ["files_router", "ingestion_router", "insights_router", "retrieval_router"]

