"""ASS subtitle generation for Devanagari text."""

import logging
import subprocess
from dataclasses import dataclass

import pysubs2

logger = logging.getLogger(__name__)


@dataclass
class SubtitleSegment:
    """A timed text segment."""
    start: float  # seconds
    end: float    # seconds
    text: str


def create_subtitles(
    segments: list[SubtitleSegment],
    font: str = "Noto Sans Devanagari",
) -> pysubs2.SSAFile:
    """Create ASS subtitle file with Devanagari styling."""
    subs = pysubs2.SSAFile()

    # Configure default style
    style = subs.styles["Default"]
    style.fontname = font
    style.fontsize = 48
    style.bold = True
    style.primarycolor = pysubs2.Color(255, 255, 255, 0)  # white
    style.outlinecolor = pysubs2.Color(0, 0, 0, 0)  # black
    style.outline = 2
    style.alignment = 2  # bottom center

    for seg in segments:
        event = pysubs2.SSAEvent(
            start=int(seg.start * 1000),
            end=int(seg.end * 1000),
            text=seg.text,
        )
        subs.events.append(event)

    return subs


def burn_subtitles(input_video: str, ass_path: str, output_video: str) -> None:
    """Burn ASS subtitles into video using FFmpeg."""
    # Escape path for FFmpeg filter (Windows backslashes)
    escaped_ass = ass_path.replace("\\", "/").replace(":", "\\:")
    cmd = [
        "ffmpeg", "-y",
        "-i", input_video,
        "-vf", f"ass={escaped_ass}",
        "-c:a", "copy",
        output_video,
    ]
    subprocess.run(cmd, check=True, capture_output=True)
    logger.info("Burned subtitles: %s -> %s", ass_path, output_video)
