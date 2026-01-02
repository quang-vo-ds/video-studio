from abc import ABC, abstractmethod

from ..models import Frame


class BaseObjectTracker(ABC):
    """Base class for object tracking across frames."""

    @abstractmethod
    def track(self, frames: list[Frame]) -> list[Frame]:
        """
        Assign consistent track IDs to objects across frames.

        Args:
            frames: List of frames with detected objects.
                    Frames should be in temporal order.

        Returns:
            List of frames with track_id assigned to each object.
        """
        pass

    @abstractmethod
    def reset(self) -> None:
        """Reset the tracker state for a new video/sequence."""
        pass

