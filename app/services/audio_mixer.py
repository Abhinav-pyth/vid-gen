"""Audio mixing service with background music ducking."""

import logging
import os

from pydub import AudioSegment

logger = logging.getLogger(__name__)


def mix_with_ducking(
    narration_path: str,
    music_path: str,
    output_path: str,
    duck_db: int = -15,
) -> None:
    """Mix narration with background music, ducking music volume.

    If music is shorter than narration, it is looped to match.
    """
    narration = AudioSegment.from_file(narration_path)
    music = AudioSegment.from_file(music_path)

    # Loop music if shorter than narration
    if len(music) < len(narration):
        repeats = (len(narration) // len(music)) + 1
        music = music * repeats

    # Trim music to narration length
    music = music[: len(narration)]

    # Duck music volume
    music = music + duck_db

    # Overlay
    mixed = narration.overlay(music)

    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    mixed.export(output_path, format="wav")
    logger.info("Mixed audio exported: %s", output_path)


def concatenate_audio(audio_paths: list[str], output_path: str) -> float:
    """Join multiple audio files sequentially. Returns total duration in seconds."""
    combined = AudioSegment.empty()

    for path in audio_paths:
        segment = AudioSegment.from_file(path)
        combined += segment

    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    combined.export(output_path, format="wav")

    total_duration = len(combined) / 1000.0
    logger.info("Concatenated %d files, total %.2fs: %s", len(audio_paths), total_duration, output_path)
    return total_duration
