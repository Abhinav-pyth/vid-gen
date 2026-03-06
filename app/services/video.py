"""Video compilation service using FFmpeg concat demuxer."""

import asyncio
import logging
import os
from typing import Optional

from app.config import settings

logger = logging.getLogger(__name__)


def build_concat_list(clip_paths: list[str], list_file_path: str) -> str:
    """Create an FFmpeg concat demuxer list file.

    Returns the path to the list file.
    """
    os.makedirs(os.path.dirname(list_file_path), exist_ok=True)
    with open(list_file_path, "w") as f:
        for clip in clip_paths:
            # FFmpeg concat requires forward slashes and escaped single quotes
            safe_path = clip.replace("\\", "/")
            f.write(f"file '{safe_path}'\n")
    return list_file_path


def build_compile_command(
    concat_list_path: str,
    output_path: str,
    fps: int = 30,
    width: int = 1920,
    height: int = 1080,
) -> list[str]:
    """Build FFmpeg command for video compilation to YouTube spec."""
    return [
        "ffmpeg", "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", concat_list_path,
        # Add silent audio track for YouTube compatibility
        "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "23",
        "-pix_fmt", "yuv420p",
        "-r", str(fps),
        "-vf", f"scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2",
        "-c:a", "aac",
        "-b:a", "128k",
        "-shortest",
        output_path,
    ]


def build_probe_command(video_path: str) -> list[str]:
    """Build ffprobe command to validate output video."""
    return [
        "ffprobe",
        "-v", "quiet",
        "-print_format", "json",
        "-show_format",
        "-show_streams",
        video_path,
    ]


async def validate_video(video_path: str) -> dict:
    """Validate output video with ffprobe. Returns stream info dict."""
    cmd = build_probe_command(video_path)

    process = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await process.communicate()

    if process.returncode != 0:
        raise RuntimeError(f"ffprobe failed: {stderr.decode()}")

    import json
    probe_data = json.loads(stdout.decode())

    # Validate basic properties
    streams = probe_data.get("streams", [])
    video_stream = next((s for s in streams if s["codec_type"] == "video"), None)

    if not video_stream:
        raise ValueError("No video stream found in output")

    codec = video_stream.get("codec_name", "")
    if codec != "h264":
        logger.warning("Expected h264 codec, got: %s", codec)

    return {
        "codec": codec,
        "width": int(video_stream.get("width", 0)),
        "height": int(video_stream.get("height", 0)),
        "fps": video_stream.get("r_frame_rate", ""),
        "duration": float(probe_data.get("format", {}).get("duration", 0)),
    }


async def compile_video(
    project_id: str,
    scene_count: int,
    fps: int = 30,
    width: int = 1920,
    height: int = 1080,
) -> str:
    """Compile all scene animation clips into a final video.

    Returns the path to the final output MP4.
    """
    workspace = settings.workspace_dir

    # Collect scene clips
    clip_paths = []
    for i in range(1, scene_count + 1):
        clip = os.path.join(workspace, project_id, "scenes", f"scene_{i}", "animation.mp4")
        if not os.path.exists(clip):
            raise FileNotFoundError(f"Scene clip not found: {clip}")
        clip_paths.append(os.path.abspath(clip))

    if not clip_paths:
        raise ValueError("No scene clips to compile")

    # Create output directory
    output_dir = os.path.join(workspace, project_id, "output")
    os.makedirs(output_dir, exist_ok=True)

    # Write concat list
    concat_list_path = os.path.join(output_dir, "concat_list.txt")
    build_concat_list(clip_paths, concat_list_path)

    # Compile
    output_path = os.path.join(output_dir, "final_video.mp4")
    cmd = build_compile_command(
        concat_list_path=concat_list_path,
        output_path=output_path,
        fps=fps,
        width=width,
        height=height,
    )

    logger.info("Compiling %d scenes into final video", len(clip_paths))
    logger.debug("FFmpeg command: %s", " ".join(cmd))

    process = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, stderr = await process.communicate()

    if process.returncode != 0:
        error_msg = stderr.decode() if stderr else "Unknown FFmpeg error"
        raise RuntimeError(f"Video compilation failed: {error_msg}")

    logger.info("Final video saved to %s", output_path)
    return output_path
