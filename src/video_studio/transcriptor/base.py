from abc import ABC, abstractmethod

from .transcriptor_result import TranscriptorResult
from ..models import Audio, Transcript


class BaseTranscriptor(ABC):

    @abstractmethod
    async def transcribe(
        self,
        audio: Audio,
        delimiter: list = [".", "!", "?"],
        min_sentence_length: int = 10,
        **kwargs,
    ) -> TranscriptorResult:
        pass
