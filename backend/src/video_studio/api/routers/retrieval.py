"""Retrieval pipeline router."""

from functools import lru_cache

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field

from ...config import settings
from ...embedder import EmbedderFactory, JinaClipEmbedder  # noqa: F401
from ...pipeline import VideoRetrievalPipeline
from ...vector_store import QdrantClient

router = APIRouter(prefix="/retrieve", tags=["retrieval"])


class RetrieveRequest(BaseModel):
    user_id: str
    video_ids: list[str] | None = Field(default=None, description="Filter by video IDs")
    query: str = Field(default="", description="Search query. If empty, returns all chunks")
    limit: int | None = Field(default=10, gt=0, le=100, description="Max results. None for no limit (only when query is empty)")
    score_threshold: float = Field(default=0.1, ge=0, le=1)


class RetrieveResultItem(BaseModel):
    chunk_id: str
    video_id: str
    start_time: float
    end_time: float
    score: float
    transcripts: list[str]


class RetrieveResponse(BaseModel):
    results: list[RetrieveResultItem]
    total: int


@lru_cache
def _get_vector_store() -> QdrantClient:
    return QdrantClient(
        collection_name=settings.vector_store.COLLECTION_NAME,
        url=settings.QDRANT_URL,
        embedding_model_dims=settings.jina_clip_settings.EMBEDDING_DIM,
        vector_names=[
            settings.vector_store.TRANSCRIPT_VECTOR_NAME,
            settings.vector_store.KEYFRAME_VECTOR_NAME,
        ],
    )


def get_retrieval_pipeline() -> VideoRetrievalPipeline:
    return VideoRetrievalPipeline(
        embedder=EmbedderFactory.create(settings.pipeline.EMBEDDER),
        vector_store=_get_vector_store(),
        transcript_vector_name=settings.vector_store.TRANSCRIPT_VECTOR_NAME,
        keyframe_vector_name=settings.vector_store.KEYFRAME_VECTOR_NAME,
    )


@router.post("", response_model=RetrieveResponse)
async def retrieve_chunks(
    request: RetrieveRequest,
    pipeline: VideoRetrievalPipeline = Depends(get_retrieval_pipeline),
):
    """Retrieve video chunks matching the query. If query is empty, returns all chunks up to limit."""
    filters = {"user_id": request.user_id}
    if request.video_ids:
        filters["video_id"] = request.video_ids

    # If query is empty, list all chunks; otherwise, do semantic search
    if not request.query.strip():
        results = await pipeline.list_chunks(
            limit=request.limit,
            filters=filters,
        )
    else:
        results = await pipeline.retrieve_text(
            text=request.query,
            limit=request.limit,
            score_threshold=request.score_threshold,
            filters=filters,
        )

    items = [
        RetrieveResultItem(
            chunk_id=r.chunk_info.chunk_id,
            video_id=r.chunk_info.video_id,
            start_time=r.chunk_info.start_time.total_seconds(),
            end_time=r.chunk_info.end_time.total_seconds(),
            score=r.score,
            transcripts=[t.text for t in r.chunk_info.transcripts],
        )
        for r in results
    ]
    return RetrieveResponse(results=items, total=len(items))


class VideoItem(BaseModel):
    video_id: str
    chunk_count: int


class VideosResponse(BaseModel):
    videos: list[VideoItem]
    total: int


@router.get("/videos", response_model=VideosResponse)
async def list_videos(
    user_id: str = Query(..., description="User ID to list videos for"),
    pipeline: VideoRetrievalPipeline = Depends(get_retrieval_pipeline),
):
    """List all videos for a user."""
    results = await pipeline.list_chunks(
        limit=None,  # Get all chunks
        filters={"user_id": user_id},
    )

    # Group by video_id and count chunks
    video_counts: dict[str, int] = {}
    for r in results:
        vid = r.chunk_info.video_id
        video_counts[vid] = video_counts.get(vid, 0) + 1

    videos = [
        VideoItem(video_id=vid, chunk_count=count)
        for vid, count in video_counts.items()
    ]

    return VideosResponse(videos=videos, total=len(videos))
