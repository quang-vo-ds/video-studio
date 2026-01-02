import numpy as np
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from .base import BaseEmbedder
from .factory import EmbedderFactory
from ..config import settings

# Retry decorator for transient network errors
triton_retry = retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_exception_type((httpx.ReadError, httpx.WriteError, httpx.ConnectError)),
)


@EmbedderFactory.register("jina_clip")
class JinaClipEmbedder(BaseEmbedder):
    def __init__(
        self,
        server_url: str = settings.TRITON_URL,
        text_model: str = settings.jina_clip_settings.TEXT_MODEL_NAME,
        image_model: str = settings.jina_clip_settings.IMAGE_MODEL_NAME,
        model_version: str = settings.jina_clip_settings.MODEL_VERSION,
        timeout: int = settings.jina_clip_settings.INFERENCE_TIMEOUT_S,
    ):
        self.server_url = server_url
        self.text_model = text_model
        self.image_model = image_model
        self.model_version = model_version
        self.timeout = timeout

    async def embed_text(self, texts: list[str], batch_size: int = 8) -> list[list[float]]:
        """Embed text using jina-clip via Triton."""
        url = f"{self.server_url}/v2/models/{self.text_model}/versions/{self.model_version}/infer"
        all_embeddings = []

        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            payload = {
                "inputs": [{"name": "texts", "shape": [len(batch), 1], "datatype": "BYTES", "data": [[t] for t in batch]}],
                "outputs": [{"name": "embeddings"}],
            }
            result = await self._post_triton(url, payload)
            all_embeddings.extend(self._parse_embeddings(result, "embeddings", len(batch)))

        return all_embeddings

    async def embed_image(self, images: list[np.ndarray], batch_size: int = 8) -> list[list[float]]:
        """Embed images using jina-clip via Triton."""
        url = f"{self.server_url}/v2/models/{self.image_model}/versions/{self.model_version}/infer"
        all_embeddings = []

        for i in range(0, len(images), batch_size):
            batch_images = images[i:i + batch_size]
            batch = np.stack(batch_images, axis=0)
            payload = {
                "inputs": [{"name": "image_arr", "shape": list(batch.shape), "datatype": "UINT8", "data": batch.tolist()}],
                "outputs": [{"name": "embeddings"}],
            }
            result = await self._post_triton(url, payload)
            all_embeddings.extend(self._parse_embeddings(result, "embeddings", len(batch_images)))

        return all_embeddings

    @triton_retry
    async def _post_triton(self, url: str, payload: dict) -> dict:
        """POST to Triton with retry."""
        timeout_config = httpx.Timeout(self.timeout, write=None)
        async with httpx.AsyncClient(timeout=timeout_config) as client:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
            return resp.json()

    @staticmethod
    def _parse_embeddings(result: dict, output_name: str, batch_size: int) -> list[list[float]]:
        """Parse embeddings from Triton response."""
        outputs = result.get("outputs", [])
        for output in outputs:
            if output["name"] == output_name:
                data = output["data"]
                shape = output.get("shape", [])
                if len(shape) >= 2:
                    emb_dim = shape[-1]
                    return [data[i * emb_dim:(i + 1) * emb_dim] for i in range(batch_size)]
                return [data]
        return []
