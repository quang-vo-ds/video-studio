"""FastAPI application entry point."""

from fastapi import FastAPI

from .routers import files_router, ingestion_router, insights_router, retrieval_router

app = FastAPI(
    title="Video Studio API",
    description="API for video ingestion and retrieval pipelines",
    version="0.1.0",
)

app.include_router(files_router, prefix="/api/v1")
app.include_router(ingestion_router, prefix="/api/v1")
app.include_router(insights_router, prefix="/api/v1")
app.include_router(retrieval_router, prefix="/api/v1")


@app.get("/health")
async def health():
    return {"status": "ok"}

