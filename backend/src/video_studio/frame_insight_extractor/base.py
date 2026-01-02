from abc import ABC, abstractmethod

import numpy as np

from ..models import Object


class BaseFrameInsightExtractor(ABC):

    @abstractmethod
    async def extract(
        self,
        image_arr: np.ndarray,
        prompts: list[str],
    ) -> list[Object]:
        pass

