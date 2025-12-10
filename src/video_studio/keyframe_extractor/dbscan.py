from sklearn.cluster import DBSCAN
import numpy as np

from .base import BaseKeyframeExtractor
from .factory import KeyframeExtractorFactory
from .image_embedder import ImageEmbedder
from ..models import Frame


@KeyframeExtractorFactory.register("dbscan")
class DBScanKeyframeExtractor(BaseKeyframeExtractor):
    def __init__(
        self,
        eps: float = 0.5,
        min_samples: int = 5,
        metric: str = "euclidean",
    ):
        self.model = DBSCAN(eps=eps, min_samples=min_samples, metric=metric)
        self.image_embedder = ImageEmbedder()

    async def extract(self, frames: list[Frame]) -> list[Frame]:
        frame_paths = [frame.path for frame in frames]

        image_embeddings = await self.image_embedder.encode(frame_paths)

        embeddings = np.array([embedding.embedding for embedding in image_embeddings])

        clustering = self.model.fit(embeddings)

        labels = clustering.labels_

        keyframes = []

        for label in set(labels):
            idxs = np.where(labels == label)[0]
            if len(idxs) == 0:
                continue
            # pick first frame in the cluster
            keyframes.append(frames[idxs[0]])

        return keyframes
