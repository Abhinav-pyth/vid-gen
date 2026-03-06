"""Ken Burns animation service using FFmpeg zoompan filter."""

import asyncio
import logging
import os
import random
from enum import Enum
from typing import Optional

from app.config import settings

logger = logging.getLogger(__name__)


class KenBurnsEffect(str, Enum):
    """Available Ken Burns animation effects."""
    ZOOM_IN = "zoom_in"
    ZOOM_OUT = "zoom_out"
    PAN_LEFT = "pan_left"
    PAN_RIGHT = "pan_right"


# FFmpeg zoompan filter strings for each effect
EFFECT_FILTERS = {
    KenBurnsEffect.ZOOM_IN: (
        "zoompan=z='min(zoom+0.001,1.5)'"
        ":d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
        ":s={width}x{height}"
    ),
    KenBurnsEffect.ZOOM_OUT: (
        "zoompan=z='if(eq(on,1),1.5,max(zoom-0.001,1.0))'"
        ":d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
        ":s={width}x{height}"
    ),
    KenBurnsEffect.PAN_LEFT: (
        "zoompan=z='1.1'"
        ":d={frames}:x='iw/2-(iw/zoom/2)-on*2':y='ih/2-(ih/zoom/2)'"
        ":s={width}x{height}"
    ),
    KenBurnsEffect.PAN_RIGHT: (
        "zoompan=z='1.1'"
        ":d={frames}:x='iw/2-(iw/zoom/2)+on*2':y='ih/2-(ih/zoom/2)'"
        ":s={width}x{height}"
    ),
}

# Cycle effects for variety across scenes
EFFECT_CYCLE = [
    KenBurnsEffect.ZOOM_IN,
    KenBurnsEffect.PAN_RIGHT,
    KenBurnsEffect.ZOOM_OUT,
    KenBurnsEffect.PAN_LEFT,
]


def get_effect_for_scene(scene_index: int) -> KenBurnsEffect:
    """Get a Ken Burns effect for a scene, cycling for variety."""
    return EFFECT_CYCLE[scene_index % len(EFFECT_CYCLE)]


def build_ffmpeg_command(
    input_path: str,
    output_path: str,
    effect: KenBurnsEffect,
    duration: float = 7.0,
    fps: int = 30,
    width: int = 1920,
    height: int = 1080,
) -> list[str]:
    """Build the FFmpeg command for Ken Burns animation."""
    frames = int(duration * fps)
    zoompan_filter = EFFECT_FILTERS[effect].format(
        frames=frames, width=width, height=height
    )

    return [
        "ffmpeg", "-y",
        "-loop", "1",
        "-i", input_path,
        "-vf", zoompan_filter,
        "-t", str(duration),
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-r", str(fps),
        output_path,
    ]


async def animate_scene(
    project_id: str,
    scene_index: int,
    input_image: Optional[str] = None,
    duration: float = 7.0,
    fps: int = 30,
    width: int = 1920,
    height: int = 1080,
    effect: Optional[KenBurnsEffect] = None,
) -> str:
    """Apply Ken Burns animation to a scene image.

    Returns the path to the output animation MP4.
    """
    scene_dir = os.path.join(
        settings.workspace_dir, project_id, "scenes", f"scene_{scene_index}"
    )

    if input_image is None:
        input_image = os.path.join(scene_dir, "base_image.png")

    if not os.path.exists(input_image):
        raise FileNotFoundError(f"Input image not found: {input_image}")

    output_path = os.path.join(scene_dir, "animation.mp4")
    os.makedirs(scene_dir, exist_ok=True)

    if effect is None:
        effect = get_effect_for_scene(scene_index)

    cmd = build_ffmpeg_command(
        input_path=input_image,
        output_path=output_path,
        effect=effect,
        duration=duration,
        fps=fps,
        width=width,
        height=height,
    )

    logger.info("Animating scene %d with %s effect", scene_index, effect.value)
    logger.debug("FFmpeg command: %s", " ".join(cmd))

    process = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await process.communicate()

    if process.returncode != 0:
        error_msg = stderr.decode() if stderr else "Unknown FFmpeg error"
        raise RuntimeError(
            f"FFmpeg animation failed for scene {scene_index}: {error_msg}"
        )

    logger.info("Animation saved to %s", output_path)
    return output_path
