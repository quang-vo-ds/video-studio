from abc import ABC, abstractmethod

from .stream_handler_result import StreamHandlerResult
from ..models import Video


class BaseStreamHandler(ABC):

    @abstractmethod
    async def process_videos_into_chunks(
        self,
        video: Video,
        output_dir: str,
        chunk_length: float,
        overlap: float,
    ) -> list[StreamHandlerResult]:
        pass
