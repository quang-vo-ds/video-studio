import datetime
import json
import os

import numpy as np
import librosa
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from .base import BaseTranscriptor
from .factory import TranscriptorFactory
from .transcriptor_result import TranscriptorResult
from ..models import Transcript, Audio
from ..config import settings

# Retry decorator for transient network errors
triton_retry = retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_exception_type((httpx.ReadError, httpx.WriteError, httpx.ConnectError)),
)


@TranscriptorFactory.register("whisper")
class WhisperTranscriptor(BaseTranscriptor):
    def __init__(self):
        self.server_url = settings.TRITON_URL
        self.model_name = settings.whisper_settings.MODEL_NAME
        self.model_version = settings.whisper_settings.MODEL_VERSION
        self.inference_timeout_s = settings.whisper_settings.INFERENCE_TIMEOUT_S

    async def transcribe(self, audio: Audio) -> TranscriptorResult:
        """Transcribe an audio file using the Whisper model via Triton."""
        # Handle videos without audio (empty path or file doesn't exist)
        if not audio.path or not os.path.isfile(audio.path):
            return TranscriptorResult(audio_id=audio.id, transcripts=[])

        audio_arr, _ = librosa.load(audio.path)
        outputs = await self._send_triton_request(audio_arr)
        transcripts = self._parse_triton_response(audio, outputs)
        return TranscriptorResult(audio_id=audio.id, transcripts=transcripts)

    @triton_retry
    async def _send_triton_request(self, audio_arr: np.ndarray) -> list:
        """Send POST request to Triton Inference Server with retry."""
        url = f"{self.server_url}/v2/models/{self.model_name}/versions/{self.model_version}/infer"
        payload = {
            "inputs": [{
                "name": "audio_arr",
                "shape": [1, len(audio_arr)],
                "datatype": "FP32",
                "data": audio_arr.tolist(),
            }],
            "outputs": [{"name": "transcripts"}],
        }

        timeout_config = httpx.Timeout(self.inference_timeout_s, write=None)
        async with httpx.AsyncClient(timeout=timeout_config) as client:
            response = await client.post(url, json=payload)
            response.raise_for_status()
            return response.json().get("outputs", [])

    @staticmethod
    def _parse_triton_response(audio: Audio, outputs: list) -> list[Transcript]:
        """Parse Triton server response and convert to Transcript objects."""
        if not outputs or not outputs[0].get("data"):
            return []

        transcripts_data = json.loads(outputs[0]["data"][0])
        return [
            Transcript(
                id=f"{audio.id}_transcript_{idx}",
                text=segment["text"],
                start_time=datetime.timedelta(seconds=segment["start_time"]),
                end_time=datetime.timedelta(seconds=segment["end_time"]),
            )
            for idx, segment in enumerate(transcripts_data)
        ]
