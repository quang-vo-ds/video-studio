"""Configuration module"""

import os
import logging
from enum import Enum
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import BaseModel, Field


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class Environment(str, Enum):
    DEV = "dev"
    PROD = "prod"


class WhisperConfig(BaseModel):
    """Configuration settings for the whisper model."""

    MODEL_NAME: str = Field(default="whisper-base_onnx")
    MODEL_VERSION: str = Field(default="1")
    INIT_TIMEOUT_S: int = Field(default=60)
    INFERENCE_TIMEOUT_S: int = Field(default=60)

class OwlConfig(BaseModel):
    """Configuration settings for the owl model."""

    MODEL_NAME: str = Field(default="owlvit-base-patch32")
    MODEL_VERSION: str = Field(default="1")
    INIT_TIMEOUT_S: int = Field(default=60)
    INFERENCE_TIMEOUT_S: int = Field(default=60)

class PaddleConfig(BaseModel):
    """Configuration settings for the paddle model."""

    MODEL_NAME: str = Field(default="paddle-ocr")
    MODEL_VERSION: str = Field(default="1")
    INIT_TIMEOUT_S: int = Field(default=60)
    INFERENCE_TIMEOUT_S: int = Field(default=60)


class JinaClipConfig(BaseModel):
    """Configuration settings for the jina-clip model."""

    TEXT_MODEL_NAME: str = Field(default="jina-clip-v1-text")
    IMAGE_MODEL_NAME: str = Field(default="jina-clip-v1-image")
    MODEL_VERSION: str = Field(default="1")
    EMBEDDING_DIM: int = Field(default=768)
    INIT_TIMEOUT_S: int = Field(default=60)
    INFERENCE_TIMEOUT_S: int = Field(default=60)


class PipelineConfig(BaseModel):
    """Configuration for pipeline component factory names."""

    DEMUX: str = Field(default="ffmpeg")
    STREAM_HANDLER: str = Field(default="ffmpeg_multiprocessor")
    TRANSCRIPTOR: str = Field(default="whisper")
    KEYFRAME_EXTRACTOR: str = Field(default="image_quality")
    FRAME_INSIGHT_EXTRACTOR: str = Field(default="owl_paddle")
    OBJECT_TRACKER: str | None = Field(default="bytetrack")
    EMBEDDER: str = Field(default="jina_clip")
    MAX_KEYFRAMES_FOR_EMBEDDING: int | None = Field(default=3, description="Max keyframes to sample per chunk for embedding (None = use all)")
    MAX_CONCURRENT_CHUNKS: int = Field(default=8, description="Max chunks to process concurrently to avoid overwhelming inference servers")


class VectorStoreConfig(BaseModel):
    """Configuration for vector store."""

    COLLECTION_NAME: str = Field(default="video_chunks")
    TRANSCRIPT_VECTOR_NAME: str = Field(default="transcript")
    KEYFRAME_VECTOR_NAME: str = Field(default="keyframe")


class MinioConfig(BaseModel):
    """Configuration for MinIO object storage."""

    ENDPOINT: str = Field(default="minio:9000")
    ACCESS_KEY: str = Field(default="minioadmin")
    SECRET_KEY: str = Field(default="minioadmin")
    BUCKET_NAME: str = Field(default="video-studio")
    SECURE: bool = Field(default=False)


class InsightsConfig(BaseModel):
    """Configuration for insights agent."""

    MODEL_NAME: str = Field(default="gemini-2.0-flash")


class Config(BaseSettings):
    """Configuration settings for the agent."""

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=True,
    )
    PROJECT_NAME: str = Field(default="video-studio")

    # Environment
    APP_ENV: Environment = Field(default=Environment.PROD)

    # Credentials
    GOOGLE_API_KEY: str = Field(default="")

    # Triton
    TRITON_URL: str = Field(default="")

    # Qdrant
    QDRANT_URL: str = Field(default="")

    # Storage
    UPLOAD_DIR: str = Field(default="data/uploads")
    OUTPUT_DIR: str = Field(default="data/output")

    # Pipeline components
    pipeline: PipelineConfig = Field(default_factory=PipelineConfig)

    # Vector store
    vector_store: VectorStoreConfig = Field(default_factory=VectorStoreConfig)

    # MinIO object storage
    minio: MinioConfig = Field(default_factory=MinioConfig)

    # Insights agent
    insights: InsightsConfig = Field(default_factory=InsightsConfig)

    # Model settings
    whisper_settings: WhisperConfig = Field(default_factory=WhisperConfig)
    owl_settings: OwlConfig = Field(default_factory=OwlConfig)
    paddle_settings: PaddleConfig = Field(default_factory=PaddleConfig)
    jina_clip_settings: JinaClipConfig = Field(default_factory=JinaClipConfig)


settings = Config()
