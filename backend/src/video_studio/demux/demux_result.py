import datetime

from pydantic import BaseModel

from ..models import Frame, Audio


class DemuxResult(BaseModel):
    video_id: str
    frames: list[Frame]
    audio: Audio
