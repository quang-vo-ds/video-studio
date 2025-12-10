import datetime
import logging
import math
import asyncio
import os
from typing import Callable
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor

import ffmpeg
from tqdm import tqdm

from .base import BaseStreamHandler
from .factory import StreamHandlerFactory
from .stream_handler_result import StreamHandlerResult
from ..models import Video

logger = logging.getLogger(__name__)


@StreamHandlerFactory.register("ffmpeg_multiprocessor")
class FfmpegMultiprocessorStreamHandler(BaseStreamHandler):

    def __init__(self):
        self.executor = ProcessPoolExecutor(max_workers=os.cpu_count())

    async def process_videos_into_chunks(
        self,
        video: Video,
        output_dir: str,
        chunk_length: float,
        overlap: float,
    ) -> StreamHandlerResult:
        """
        Splits videos into chunks of a specified duration using ffmpeg-python.

        Args:
            video (Video): Input video to split.
            output_dir (str): Directory to save the video chunks.
            chunk_length (float): Desired duration of each chunk in seconds.
            overlap (float): Overlap duration between consecutive chunks in seconds.

        Returns:
            StreamHandlerResult: Result containing the video chunks.
        """
        Path(output_dir).mkdir(parents=True, exist_ok=True)

        results = []
        async with asyncio.TaskGroup() as tg:
            duration = float(ffmpeg.probe(video.path)["format"]["duration"])

            # Compute chunk start times
            step = chunk_length - overlap
            chunk_starts = [i for i in range(0, math.ceil(duration), int(step))]

            # Run in parallel using all CPU cores
            for idx, start in tqdm(enumerate(chunk_starts), total=len(chunk_starts)):
                task = tg.create_task(
                    self._run_function_in_executor(
                        self.executor,
                        self._run_ffmpeg_chunk,
                        video.id,
                        video.path,
                        start,
                        min(chunk_length, duration - start),
                        os.path.join(output_dir, f"raw_chunk_{idx:08d}.mp4"),
                    )
                )

                # Add callback to collect result as soon as it's ready
                task.add_done_callback(lambda t: results.append(t.result()))

        return StreamHandlerResult(
            video_id=video.id,
            video_chunks=results,
        )

    @staticmethod
    def _run_ffmpeg_chunk(
        video_id: str,
        video_path: str,
        chunk_start: float,
        chunk_duration: float,
        output_path: str,
    ):
        try:
            (
                ffmpeg.input(video_path, ss=chunk_start)
                .output(output_path, t=chunk_duration, c="copy")
                .overwrite_output()
                .run(quiet=True)
            )
        except ffmpeg.Error as e:
            logger.error(e)
            raise e

        return Video(
            id=f"{video_id}_{Path(output_path).stem}",
            path=output_path,
            start_time=datetime.timedelta(seconds=chunk_start),
            end_time=datetime.timedelta(seconds=chunk_start + chunk_duration),
        )

    @staticmethod
    async def _run_function_in_executor(
        executor: ProcessPoolExecutor,
        func: Callable,
        *args,
        **kwargs,
    ):
        return await asyncio.get_running_loop().run_in_executor(
            executor,
            func,
            *args,
            **kwargs,
        )
