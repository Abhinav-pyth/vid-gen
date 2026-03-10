"""Tests for audio mixer service."""

import os

import pytest
from pydub import AudioSegment
from pydub.generators import Sine


@pytest.fixture
def wav_files(tmp_path):
    """Create short WAV fixtures."""
    narration = Sine(440).to_audio_segment(duration=2000)  # 2s
    music = Sine(220).to_audio_segment(duration=1000)  # 1s (shorter, should loop)
    narration_path = str(tmp_path / "narration.wav")
    music_path = str(tmp_path / "music.wav")
    narration.export(narration_path, format="wav")
    music.export(music_path, format="wav")
    return narration_path, music_path


def test_mix_with_ducking_creates_output(wav_files, tmp_path):
    """Ducked mix creates output file."""
    from app.services.audio_mixer import mix_with_ducking

    narration_path, music_path = wav_files
    output_path = str(tmp_path / "mixed.wav")

    mix_with_ducking(narration_path, music_path, output_path, duck_db=-15)

    assert os.path.exists(output_path)
    result = AudioSegment.from_wav(output_path)
    assert len(result) > 0


def test_mix_with_ducking_loops_short_music(wav_files, tmp_path):
    """Music shorter than narration gets looped."""
    from app.services.audio_mixer import mix_with_ducking

    narration_path, music_path = wav_files
    output_path = str(tmp_path / "mixed.wav")

    mix_with_ducking(narration_path, music_path, output_path)

    result = AudioSegment.from_wav(output_path)
    narration = AudioSegment.from_wav(narration_path)
    # Output should be at least as long as narration
    assert len(result) >= len(narration) - 50  # 50ms tolerance


def test_concatenate_audio(wav_files, tmp_path):
    """Concatenation joins WAVs sequentially."""
    from app.services.audio_mixer import concatenate_audio

    narration_path, music_path = wav_files
    output_path = str(tmp_path / "concat.wav")

    total_duration = concatenate_audio([narration_path, music_path], output_path)

    assert os.path.exists(output_path)
    assert isinstance(total_duration, float)
    assert total_duration > 0.0
