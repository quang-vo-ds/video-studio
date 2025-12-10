from abc import ABC, abstractmethod

from ..models import Frame


class BaseKeyframeExtractor(ABC):
    @abstractmethod
    def extract(self, frames: list[Frame]) -> list[Frame]:
        pass
