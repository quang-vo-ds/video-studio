"""Ingestion pipeline router."""

from functools import lru_cache
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ...config import settings
from ...demux import DemuxFactory, FfmpegDemux  # noqa: F401
from ...embedder import EmbedderFactory, JinaClipEmbedder  # noqa: F401
from ...frame_insight_extractor import FrameInsightExtractorFactory, OwlPaddleExtractor  # noqa: F401
from ...keyframe_extractor import KeyframeExtractorFactory, ImageQualityKeyframeExtractor  # noqa: F401
from ...models import Video
from ...object_tracker import ObjectTrackerFactory, ByteTrackTracker  # noqa: F401
from ...pipeline import VideoIngestionPipeline
from ...storage import MinioStorage
from ...stream_handler import StreamHandlerFactory, FfmpegMultiprocessorStreamHandler  # noqa: F401
from ...transcriptor import TranscriptorFactory, WhisperTranscriptor  # noqa: F401
from ...vector_store import QdrantClient

router = APIRouter(prefix="/ingest", tags=["ingestion"])


class IngestRequest(BaseModel):
    user_id: str
    video_id: str
    video_path: str
    output_dir: str
    chunk_length: float = Field(default=30.0, gt=0)
    overlap: float = Field(default=5.0, ge=0)
    prompts: list[str] = Field(default_factory=list)


class IngestResponse(BaseModel):
    video_id: str
    chunks_count: int
    message: str


@lru_cache
def _get_vector_store() -> QdrantClient:
    return QdrantClient(
        collection_name=settings.vector_store.COLLECTION_NAME,
        url=settings.QDRANT_URL,
        embedding_model_dims=settings.jina_clip_settings.EMBEDDING_DIM,
        common_fields=["user_id", "video_id"],
        vector_names=[
            settings.vector_store.TRANSCRIPT_VECTOR_NAME,
            settings.vector_store.KEYFRAME_VECTOR_NAME,
        ],
    )


@lru_cache
def _get_storage() -> MinioStorage:
    return MinioStorage()


def _get_object_tracker():
    if settings.pipeline.OBJECT_TRACKER:
        return ObjectTrackerFactory.create(settings.pipeline.OBJECT_TRACKER)()
    return None


def get_ingestion_pipeline() -> VideoIngestionPipeline:
    return VideoIngestionPipeline(
        stream_handler=StreamHandlerFactory.create(settings.pipeline.STREAM_HANDLER)(),
        demux=DemuxFactory.create(settings.pipeline.DEMUX)(),
        transcriptor=TranscriptorFactory.create(settings.pipeline.TRANSCRIPTOR)(),
        keyframe_extractor=KeyframeExtractorFactory.create(settings.pipeline.KEYFRAME_EXTRACTOR)(),
        frame_insight_extractor=FrameInsightExtractorFactory.create(settings.pipeline.FRAME_INSIGHT_EXTRACTOR)(),
        object_tracker=_get_object_tracker(),
        embedder=EmbedderFactory.create(settings.pipeline.EMBEDDER),
        vector_store=_get_vector_store(),
        storage=_get_storage(),
    )


@router.post("", response_model=IngestResponse)
async def ingest_video(
    request: IngestRequest,
    pipeline: VideoIngestionPipeline = Depends(get_ingestion_pipeline),
):
    """Ingest a video: chunk, transcribe, extract features, and store."""
    if not Path(request.video_path).exists():
        raise HTTPException(status_code=400, detail="Video file not found")

    video = Video(id=request.video_id, path=request.video_path)
    chunks = await pipeline.ingest(
        video=video,
        user_id=request.user_id,
        output_dir=request.output_dir,
        chunk_length=request.chunk_length,
        overlap=request.overlap,
        prompts=request.prompts,
    )
    return IngestResponse(
        video_id=video.id,
        chunks_count=len(chunks),
        message=f"Ingested {len(chunks)} chunks successfully",
    )
