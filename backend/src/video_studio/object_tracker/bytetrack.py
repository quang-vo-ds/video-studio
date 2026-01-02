import logging

import numpy as np
import supervision as sv

from .base import BaseObjectTracker
from .factory import ObjectTrackerFactory
from ..models import Frame, Object

logger = logging.getLogger(__name__)


@ObjectTrackerFactory.register("bytetrack")
class ByteTrackTracker(BaseObjectTracker):
    """Object tracker using ByteTrack algorithm via supervision library."""

    def __init__(
        self,
        track_activation_threshold: float = 0.25,
        lost_track_buffer: int = 30,
        minimum_matching_threshold: float = 0.8,
        frame_rate: int = 30,
    ):
        """
        Initialize ByteTrack tracker.

        Args:
            track_activation_threshold: Detection confidence threshold for
                track activation.
            lost_track_buffer: Number of frames to buffer when a track is lost.
            minimum_matching_threshold: Threshold for matching detections to
                tracks.
            frame_rate: Frame rate of the video (used for internal timing).
        """
        self.tracker = sv.ByteTrack(
            track_activation_threshold=track_activation_threshold,
            lost_track_buffer=lost_track_buffer,
            minimum_matching_threshold=minimum_matching_threshold,
            frame_rate=frame_rate,
        )
        self._label_to_class_id: dict[str, int] = {}
        self._class_id_to_label: dict[int, str] = {}

    def track(self, frames: list[Frame]) -> list[Frame]:
        """
        Assign consistent track IDs to objects across frames.

        Args:
            frames: List of frames with detected objects.
                    Frames should be in temporal order.

        Returns:
            List of frames with track_id assigned to each object.
        """
        self.reset()
        tracked_frames = []

        for frame in frames:
            # Convert objects to supervision detections
            detections = self._objects_to_detections(frame.objects)

            # Update tracker with detections
            tracked_detections = self.tracker.update_with_detections(
                detections
            )

            # Update objects with track IDs
            tracked_objects = self._update_objects_with_tracks(
                frame.objects, tracked_detections
            )

            # Create new frame with tracked objects
            tracked_frames.append(
                Frame(
                    id=frame.id,
                    path=frame.path,
                    number=frame.number,
                    time=frame.time,
                    objects=tracked_objects,
                )
            )

        return tracked_frames

    def reset(self) -> None:
        """Reset the tracker state for a new video/sequence."""
        self.tracker.reset()
        self._label_to_class_id.clear()
        self._class_id_to_label.clear()

    def _get_class_id(self, label: str) -> int:
        """Get or create a numeric class ID for a label."""
        if label not in self._label_to_class_id:
            class_id = len(self._label_to_class_id)
            self._label_to_class_id[label] = class_id
            self._class_id_to_label[class_id] = label
        return self._label_to_class_id[label]

    def _objects_to_detections(
        self, objects: list[Object]
    ) -> sv.Detections:
        """Convert Object list to supervision Detections."""
        if not objects:
            return sv.Detections.empty()

        xyxy = np.array(
            [obj.bounding_box for obj in objects], dtype=np.float32
        )
        confidence = np.array(
            [obj.confidence for obj in objects], dtype=np.float32
        )
        class_id = np.array(
            [self._get_class_id(obj.label) for obj in objects], dtype=np.int32
        )

        return sv.Detections(
            xyxy=xyxy,
            confidence=confidence,
            class_id=class_id,
        )

    def _compute_iou(self, box1: list[int], box2: np.ndarray) -> float:
        """Compute IoU between two bounding boxes."""
        x1 = max(box1[0], box2[0])
        y1 = max(box1[1], box2[1])
        x2 = min(box1[2], box2[2])
        y2 = min(box1[3], box2[3])

        inter_area = max(0, x2 - x1) * max(0, y2 - y1)
        box1_area = (box1[2] - box1[0]) * (box1[3] - box1[1])
        box2_area = (box2[2] - box2[0]) * (box2[3] - box2[1])
        union_area = box1_area + box2_area - inter_area

        if union_area == 0:
            return 0.0
        return inter_area / union_area

    def _update_objects_with_tracks(
        self,
        objects: list[Object],
        tracked_detections: sv.Detections,
    ) -> list[Object]:
        """Update objects with track IDs from tracked detections by IoU matching."""
        if len(tracked_detections) == 0:
            # No tracks - return objects without track IDs
            return [
                Object(
                    label=obj.label,
                    bounding_box=obj.bounding_box,
                    confidence=obj.confidence,
                    text=obj.text,
                    track_id=None,
                )
                for obj in objects
            ]

        updated_objects = []
        for obj in objects:
            # Find best matching tracked detection by IoU
            best_iou = 0.0
            best_track_id = None

            for i in range(len(tracked_detections)):
                iou = self._compute_iou(obj.bounding_box, tracked_detections.xyxy[i])
                if iou > best_iou:
                    best_iou = iou
                    if tracked_detections.tracker_id is not None:
                        best_track_id = int(tracked_detections.tracker_id[i])

            # Only assign track_id if IoU is high enough (same detection)
            track_id = best_track_id if best_iou > 0.5 else None

            updated_objects.append(
                Object(
                    label=obj.label,
                    bounding_box=obj.bounding_box,
                    confidence=obj.confidence,
                    text=obj.text,
                    track_id=track_id,
                )
            )
        return updated_objects

