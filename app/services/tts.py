"""Hindi TTS service using kokoro-onnx."""

import logging
import os

import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

logger = logging.getLogger(__name__)


class TTSService:
    """Text-to-speech service wrapping kokoro-onnx for Hindi audio generation."""

    def __init__(self, model_path: str, voices_path: str):
        self.model = Kokoro(model_path, voices_path)

    async def generate_scene_audio(
        self, text: str, output_path: str, voice: str = "hi_alpha", speed: float = 1.0
    ) -> float:
        """Generate WAV audio from text. Returns duration in seconds."""
        if not text or not text.strip():
            return 0.0

        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)

        all_samples = []
        sample_rate = 24000

        async for samples, sr in self.model.create(text, voice=voice, speed=speed):
            all_samples.append(samples)
            sample_rate = sr

        if not all_samples:
            return 0.0

        audio = np.concatenate(all_samples)
        sf.write(output_path, audio, sample_rate)

        duration = len(audio) / sample_rate
        logger.info("TTS generated %.2fs audio: %s", duration, output_path)
        return float(duration)
