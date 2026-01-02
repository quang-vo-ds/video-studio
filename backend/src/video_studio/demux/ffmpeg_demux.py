import os
from pathlib import Path
import datetime

import ffmpeg

from .base import BaseDemux
from .factory import DemuxFactory
from .demux_result import DemuxResult
from ..models import Frame, Audio, Video


@DemuxFactory.register("ffmpeg")
class FfmpegDemux(BaseDemux):

    def __init__(self):
        pass

    async def demux_video_chunks(
        self,
        video: Video,
        output_frames_dir: str,
        output_audio_path: str,
    ) -> DemuxResult:

        return self._demux_video(video, output_frames_dir, output_audio_path)

    @staticmethod
    def _demux_video(
        video: Video, output_frames_dir: str, output_audio_path: str
    ) -> DemuxResult:
        video_path = video.path
        video_id = video.id

        # Probe video metadata
        metadata = ffmpeg.probe(video_path)
        format_duration = float(metadata["format"]["duration"])
        video_stream = next(
            s for s in metadata["streams"] if s["codec_type"] == "video"
        )
        r_frame_rate = video_stream["r_frame_rate"]
        fps = eval(r_frame_rate)

        # Check if video has an audio stream
        audio_stream = next(
            (s for s in metadata["streams"] if s["codec_type"] == "audio"),
            None
        )

        # Compute frame number offset and frame time offset from chunk start_time
        start_time_seconds = (
            video.start_time.total_seconds() if video.start_time is not None else 0.0
        )
        frame_number_offset = int(start_time_seconds * fps)
        frame_time_offset = datetime.timedelta(seconds=start_time_seconds)

        # Make a unique frame output dir for this chunk
        Path(output_frames_dir).mkdir(parents=True, exist_ok=True)
        frames_path = os.path.join(output_frames_dir, "%05d.jpg")

        # Extract frames
        (
            ffmpeg.input(video_path)
            .output(frames_path, qscale=2)
            .overwrite_output()
            .run(quiet=True)
        )

        # Collect all generated frame paths
        frame_files = sorted(Path(output_frames_dir).glob("*.jpg"))
        frames = []
        for i, frame_path in enumerate(frame_files):
            frames.append(
                Frame(
                    id=f"{video_id}_frame_{frame_number_offset + i + 1}",
                    path=str(frame_path),
                    number=frame_number_offset + i + 1,
                    time=frame_time_offset + datetime.timedelta(seconds=i / fps),
                )
            )

        # Extract audio only if the video has an audio stream
        Path(output_audio_path).parent.mkdir(parents=True, exist_ok=True)

        if audio_stream:
            (
                ffmpeg.input(video_path)
                .output(output_audio_path, acodec="pcm_s16le")  # WAV format
                .overwrite_output()
                .run(quiet=True)
            )
            audio = Audio(
                id=f"{video_id}_audio",
                path=output_audio_path,
                duration=datetime.timedelta(seconds=format_duration),
            )
        else:
            # No audio stream - create empty audio placeholder
            audio = Audio(
                id=f"{video_id}_audio",
                path="",  # Empty path indicates no audio
                duration=datetime.timedelta(seconds=0),
            )

        return DemuxResult(
            video_id=video_id,
            frames=frames,
            audio=audio,
        )
