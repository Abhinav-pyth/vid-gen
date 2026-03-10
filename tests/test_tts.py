"""Tests for TTS service."""

import os
from unittest.mock import AsyncMock, MagicMock, patch

import numpy as np
import pytest


@pytest.fixture
def tmp_output(tmp_path):
    return str(tmp_path / "output.wav")


@pytest.mark.asyncio
async def test_generate_scene_audio_returns_duration(tmp_output):
    """TTS generates WAV and returns duration float."""
    fake_audio = np.zeros(24000, dtype=np.float32)  # 1 second at 24kHz

    with patch("app.services.tts.Kokoro") as MockKokoro:
        instance = MockKokoro.return_value
        # kokoro-onnx create() is async generator yielding (samples, sample_rate)
        async def fake_create(text, voice, speed):
            yield fake_audio, 24000

        instance.create = fake_create

        from app.services.tts import TTSService

        svc = TTSService.__new__(TTSService)
        svc.model = instance

        duration = await svc.generate_scene_audio("नमस्ते दुनिया", tmp_output)

        assert isinstance(duration, float)
        assert duration > 0.0
        assert os.path.exists(tmp_output)


@pytest.mark.asyncio
async def test_generate_scene_audio_empty_text(tmp_output):
    """Empty text returns 0.0 duration."""
    with patch("app.services.tts.Kokoro") as MockKokoro:
        from app.services.tts import TTSService

        svc = TTSService.__new__(TTSService)
        svc.model = MockKokoro.return_value

        duration = await svc.generate_scene_audio("", tmp_output)
        assert duration == 0.0
