import numpy as np
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from .base import BaseFrameInsightExtractor
from .factory import FrameInsightExtractorFactory
from ..models import Object
from ..config import settings

# Retry decorator for transient network errors
triton_retry = retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_exception_type((httpx.ReadError, httpx.WriteError, httpx.ConnectError)),
)


@FrameInsightExtractorFactory.register("owl_paddle")
class OwlPaddleExtractor(BaseFrameInsightExtractor):
    def __init__(
        self,
        server_url: str = settings.TRITON_URL,
        owl_model: str = settings.owl_settings.MODEL_NAME,
        owl_model_version: str = settings.owl_settings.MODEL_VERSION,
        paddle_model: str = settings.paddle_settings.MODEL_NAME,
        paddle_model_version: str = settings.paddle_settings.MODEL_VERSION,
        timeout: int = settings.owl_settings.INIT_TIMEOUT_S,
        score_thresh: float = 0.3,
    ):
        self.server_url = server_url
        self.owl_model = owl_model
        self.owl_model_version = owl_model_version
        self.paddle_model = paddle_model
        self.paddle_model_version = paddle_model_version
        self.timeout = timeout
        self.score_thresh = score_thresh

    async def extract(
        self,
        image_arr: np.ndarray,
        prompts: list[str],
    ) -> list[Object]:
        """Extract objects and OCR text from a frame using Owl + Paddle."""
        detections = await self._detect_objects(image_arr, prompts)

        objects = []
        for det in detections:
            x1, y1, x2, y2, label, score = det
            if score < self.score_thresh:
                continue

            bbox = [int(x1), int(y1), int(x2), int(y2)]
            crop = image_arr[bbox[1]:bbox[3], bbox[0]:bbox[2]]
            text = await self._run_ocr(crop) if crop.size > 0 else ""

            objects.append(Object(
                label=label,
                bounding_box=bbox,
                confidence=float(score),
                text=text,
            ))

        return objects

    @triton_retry
    async def _detect_objects(self, image_arr: np.ndarray, prompts: list[str]) -> list[list]:
        """Send image to Owl model for object detection."""
        url = f"{self.server_url}/v2/models/{self.owl_model}/versions/{self.owl_model_version}/infer"
        payload = {
            "inputs": [
                {"name": "image_arr", "shape": [1, *image_arr.shape], "datatype": "UINT8", "data": image_arr.tolist()},
                {"name": "prompts", "shape": [1, len(prompts)], "datatype": "BYTES", "data": [prompts]},
            ],
            "outputs": [{"name": "detections"}],
        }

        timeout_config = httpx.Timeout(self.timeout, write=None)
        async with httpx.AsyncClient(timeout=timeout_config) as client:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
            result = resp.json()

        outputs = result.get("outputs", [])
        if not outputs or not outputs[0].get("data"):
            return []

        data = outputs[0]["data"]
        shape = outputs[0].get("shape", [])

        if len(shape) >= 3:
            num_detections = shape[1]
            detections = []
            for i in range(num_detections):
                idx = i * 6
                det = [
                    float(data[idx]), float(data[idx + 1]), float(data[idx + 2]),
                    float(data[idx + 3]), data[idx + 4], float(data[idx + 5]),
                ]
                detections.append(det)
            return detections

        return []

    @triton_retry
    async def _run_ocr(self, image_arr: np.ndarray) -> str:
        """Send cropped region to Paddle OCR model."""
        if image_arr.size == 0:
            return ""

        url = f"{self.server_url}/v2/models/{self.paddle_model}/versions/{self.paddle_model_version}/infer"
        payload = {
            "inputs": [
                {"name": "image_arr", "shape": [1, *image_arr.shape], "datatype": "UINT8", "data": image_arr.tolist()},
            ],
            "outputs": [{"name": "text"}],
        }

        timeout_config = httpx.Timeout(self.timeout, write=None)
        async with httpx.AsyncClient(timeout=timeout_config) as client:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
            result = resp.json()

        outputs = result.get("outputs", [])
        if not outputs or not outputs[0].get("data"):
            return ""

        return outputs[0]["data"][0] if outputs[0]["data"] else ""
