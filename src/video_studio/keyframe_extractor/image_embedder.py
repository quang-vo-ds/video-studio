from pydantic import BaseModel
import torch
from PIL import Image
from transformers import AutoProcessor, AutoModel


class ImageEmbedding(BaseModel):
    image_path: str
    embedding: list[float]


class ImageEmbedder:
    def __init__(self) -> None:
        super().__init__()
        self.model = AutoModel.from_pretrained("google/siglip-so400m-patch14-384")
        self.processor = AutoProcessor.from_pretrained(
            "google/siglip-so400m-patch14-384"
        )

    @property
    def dim(self):
        return self.model.config.projection_dim

    async def encode(self, image_paths: list[str]) -> list[ImageEmbedding]:

        images = [Image.open(path) for path in image_paths]

        inputs = self.processor(
            images=images, padding="max_length", return_tensors="pt"
        )

        with torch.no_grad():
            image_embeds = self.model.get_image_features(**inputs)

        return [
            ImageEmbedding(image_path=path, embedding=embedding)
            for path, embedding in zip(image_paths, image_embeds.tolist())
        ]
