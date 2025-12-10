from abc import ABC, abstractmethod

from .demux_result import DemuxResult
from ..models import Video


class BaseDemux(ABC):

    @abstractmethod
    async def demux_video_chunks(
        self,
        video: Video,
        output_frames_dir: str,
        output_audio_path: str,
    ) -> DemuxResult:
        pass
