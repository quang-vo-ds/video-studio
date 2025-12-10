import datetime

from pydantic import BaseModel, field_validator

from ..models import Video


class StreamHandlerResult(BaseModel):
    video_id: str
    video_chunks: list[Video]

    @field_validator("video_chunks", mode="before")
    def sort_video_chunks(cls, chunks):
        return sorted(chunks, key=lambda v: v.path)
