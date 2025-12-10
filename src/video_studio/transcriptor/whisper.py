import datetime
import json

import numpy as np
import librosa
import httpx

from .base import BaseTranscriptor
from .factory import TranscriptorFactory
from .transcriptor_result import TranscriptorResult
from ..models import Transcript, Audio


@TranscriptorFactory.register("whisper")
class WhisperTranscriptor(BaseTranscriptor):
    def __init__(self):
        self.server_url = "http://10.2.76.3:8000"
        self.model_name = "whisper-tiny_onnx"
        self.model_version = "1"
        self.init_timeout_s = 60
        self.inference_timeout_s = 60

    async def transcribe(self, audio: Audio) -> TranscriptorResult:
        """
        Transcribe an audio file using the Whisper model via Triton Inference Server.
        """

        # Load audio and resample to 16kHz (Whisper's expected sample rate)
        audio_arr, sampling_rate = librosa.load(audio.path)

        # Send request to Triton server
        outputs = await self._send_triton_request(
            server_url=self.server_url,
            model_name=self.model_name,
            model_version=self.model_version,
            audio_arr=audio_arr,
            timeout=self.inference_timeout_s,
        )

        # Parse transcription from response
        transcripts = self._parse_triton_response(audio, outputs)

        return TranscriptorResult(
            audio_id=audio.id,
            transcripts=transcripts,
        )

    @staticmethod
    async def _send_triton_request(
        server_url: str,
        model_name: str,
        model_version: str,
        audio_arr: np.ndarray,
        timeout: int,
    ) -> list:
        """
        Send POST request to Triton Inference Server.

        Returns the outputs from the Triton response.
        """
        inference_url = (
            f"{server_url}/v2/models/{model_name}/versions/{model_version}/infer"
        )

        # Triton expects input in a specific format
        payload = {
            "inputs": [
                {
                    "name": "audio_arr",
                    "shape": [1, len(audio_arr)],
                    "datatype": "FP32",
                    "data": audio_arr.tolist(),
                }
            ],
            "outputs": [{"name": "transcripts"}],
        }

        # Send POST request to Triton server
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(inference_url, json=payload)
            response.raise_for_status()
            result = response.json()

        return result.get("outputs", [])

    @staticmethod
    def _parse_triton_response(
        audio: Audio,
        outputs: list,
    ) -> list[Transcript]:
        """
        Parse Triton server response and convert to Transcript objects.

        Triton output format:
        [{'name': 'transcripts', 'datatype': 'BYTES', 'shape': [1, 1],
          'data': ['[{"text": "...", "start_time": 0, "end_time": 13}, ...]']}]
        """
        if not outputs or not outputs[0].get("data"):
            return []

        # Parse the JSON string from the data field
        transcripts_json_str = outputs[0]["data"][0]
        transcripts_data = json.loads(transcripts_json_str)

        # Convert to Transcript objects
        transcripts = []
        for idx, segment in enumerate(transcripts_data):
            transcript = Transcript(
                id=f"{audio.id}_transcript_{idx}",
                text=segment["text"],
                start_time=datetime.timedelta(seconds=segment["start_time"]),
                end_time=datetime.timedelta(seconds=segment["end_time"]),
            )
            transcripts.append(transcript)

        return transcripts
