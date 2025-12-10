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

    TRITON_URL: str = Field(default="http://10.2.76.3:8000")
    MODEL_NAME: str = Field(default="whisper-tiny_onnx")
    MODEL_VERSION: str = Field(default="1")
    INIT_TIMEOUT_S: int = Field(default=60)
    INFERENCE_TIMEOUT_S: int = Field(default=60)


class Config(BaseSettings):
    """Configuration settings for the agent."""

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=True,
    )
    PROJECT_NAME: str = Field(default="video-studio")

    # Environment
    APP_ENV: Environment = Field(default=Environment.PROD)

    # Whisper
    whisper: WhisperConfig = Field(default=WhisperConfig())
