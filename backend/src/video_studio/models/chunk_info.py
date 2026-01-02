import datetime
from pydantic import BaseModel, Field

from .video import Video
from .frame import Frame
from .transcript import Transcript


class ChunkInfo(BaseModel):
    """Aggregated information for a video chunk."""

    chunk_id: str
    video_id: str
    user_id: str
    start_time: datetime.timedelta
    end_time: datetime.timedelta
    transcripts: list[Transcript] = Field(default_factory=list)
    keyframes: list[Frame] = Field(default_factory=list)
    metadata: dict = Field(default_factory=dict)

    @property
    def duration(self) -> datetime.timedelta:
        return self.end_time - self.start_time

