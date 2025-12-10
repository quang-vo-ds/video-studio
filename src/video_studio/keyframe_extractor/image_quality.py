import os
import logging
from collections import defaultdict
from typing import Dict, List, Tuple, Optional, Callable
import datetime
import asyncio
from concurrent.futures import ProcessPoolExecutor

import cv2
import numpy as np
import torch

from .base import BaseKeyframeExtractor
from .factory import KeyframeExtractorFactory
from ..models import Frame

logger = logging.getLogger(__name__)


@KeyframeExtractorFactory.register("image_quality")
class ImageQualityKeyframeExtractor(BaseKeyframeExtractor):
    def __init__(self, time_window: float = 1.0):
        """
        Initialize the quality-based keyframe extractor.

        Args:
            time_window: Time window in seconds to group frames for keyframe selection
        """
        self.time_window = time_window

    async def extract(self, frames: list[Frame]) -> list[Frame]:
        """
        Extract keyframes by selecting the highest quality frame for each time window.

        Args:
            frames: List of frames to process

        Returns:
            List of keyframes (one per time window)
        """
        if not frames:
            return []

        # Group frames by time window
        frames_by_window = self._group_frames_by_time_window(frames, self.time_window)

        keyframes = []

        for window_start, window_frames in frames_by_window.items():
            if not window_frames:
                continue

            # Calculate quality scores for all frames in this time window
            frame_qualities = []
            for frame in window_frames:
                quality_score = self._calculate_frame_quality(frame)
                frame_qualities.append((frame, quality_score))

            # Sort by quality score and select the best frame
            frame_qualities.sort(key=lambda x: x[1], reverse=True)
            best_frame, best_quality = frame_qualities[0]

            keyframes.append(best_frame)

        # Sort keyframes by time
        keyframes.sort(key=lambda x: x.time or datetime.timedelta(seconds=0))

        return keyframes

    @staticmethod
    def _group_frames_by_time_window(
        frames: list[Frame], time_window: float
    ) -> Dict[float, List[Frame]]:
        """Group frames by time window based on their timestamp."""
        frames_by_window = defaultdict(list)

        for frame in frames:
            if frame.time is None:
                continue

            # Calculate which time window this frame belongs to
            seconds = frame.time.total_seconds()
            window_start = (seconds // time_window) * time_window

            frames_by_window[window_start].append(frame)

        return frames_by_window

    @staticmethod
    def _calculate_frame_quality(frame: Frame) -> float:
        """
        Calculate sharpness score for a frame.

        Args:
            frame: Frame to evaluate

        Returns:
            Quality score
        """
        try:
            # Load image using OpenCV
            image = cv2.imread(frame.path, cv2.IMREAD_GRAYSCALE)

            if image is None:
                return 0.0

            # Sharpness
            laplacian = cv2.Laplacian(image, cv2.CV_64F)
            sharpness = float(laplacian.var())

            return sharpness

        except Exception as e:
            # Return low quality score if there's an error
            return 0.0
