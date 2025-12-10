from pydantic import BaseModel

from ..models import Transcript


class TranscriptorResult(BaseModel):
    audio_id: str
    transcripts: list[Transcript]
