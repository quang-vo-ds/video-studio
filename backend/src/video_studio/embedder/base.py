from abc import ABC, abstractmethod

import numpy as np


class BaseEmbedder(ABC):

    @abstractmethod
    async def embed_text(self, texts: list[str]) -> list[list[float]]:
        pass

    @abstractmethod
    async def embed_image(self, images: list[np.ndarray]) -> list[list[float]]:
        pass

