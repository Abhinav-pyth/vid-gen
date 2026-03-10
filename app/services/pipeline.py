"""Pipeline orchestrator: story -> scenes -> images -> animation -> video."""

import asyncio
import logging
from typing import Optional

from app.config import settings
from app.models import JobStatus, get_project, update_project
from app.services.scene_planner import plan_scenes
from app.services.comfyui import generate_scene_image
from app.services.animation import animate_scene
from app.services.video import compile_video

logger = logging.getLogger(__name__)


async def run_pipeline(
    project_id: str,
    story_text: str,
    audio_script: Optional[str] = None,
    character_prefs: Optional[dict] = None,
    db_path: Optional[str] = None,
) -> str:
    """Run the full video generation pipeline.

    Stages: scene planning -> image generation -> animation -> compilation.
    GPU resources are used sequentially (Ollama first, then ComfyUI).

    Returns the path to the final video.
    """
    try:
        # Stage 1: Scene Planning (Ollama GPU)
        logger.info("[%s] Stage 1: Scene planning", project_id)
        update_project(project_id, {"status": JobStatus.PLANNING.value}, db_path)

        scenes = await plan_scenes(
            story_text=story_text,
            audio_script=audio_script,
            character_prefs=character_prefs,
        )

        scene_count = len(scenes)
        update_project(project_id, {
            "scenes": scenes,
            "total_scenes": scene_count,
            "current_scene": 0,
        }, db_path)

        logger.info("[%s] Planned %d scenes", project_id, scene_count)

        # Stage 2: Image Generation (ComfyUI GPU - sequential after Ollama)
        logger.info("[%s] Stage 2: Image generation", project_id)
        update_project(project_id, {"status": JobStatus.GENERATING.value}, db_path)

        for i, scene in enumerate(scenes, start=1):
            logger.info("[%s] Generating image for scene %d/%d", project_id, i, scene_count)
            update_project(project_id, {"current_scene": i}, db_path)

            await generate_scene_image(
                project_id=project_id,
                scene_index=i,
                sd_prompt=scene.get("sd_prompt", ""),
                negative_prompt="ugly, blurry, low quality, deformed, nsfw",
                seed=i * 1000 + 42,
            )

        # Stage 3: Ken Burns Animation (CPU-bound FFmpeg)
        logger.info("[%s] Stage 3: Animation", project_id)
        update_project(project_id, {"status": JobStatus.ANIMATING.value}, db_path)

        for i in range(1, scene_count + 1):
            logger.info("[%s] Animating scene %d/%d", project_id, i, scene_count)
            await animate_scene(
                project_id=project_id,
                scene_index=i,
            )

        # Stage 4: Video Compilation (CPU-bound FFmpeg)
        logger.info("[%s] Stage 4: Video compilation", project_id)
        update_project(project_id, {"status": JobStatus.COMPILING.value}, db_path)

        output_path = await compile_video(
            project_id=project_id,
            scene_count=scene_count,
        )

        # Done
        update_project(project_id, {
            "status": JobStatus.COMPLETED.value,
            "output_path": output_path,
        }, db_path)

        logger.info("[%s] Pipeline complete: %s", project_id, output_path)
        return output_path

    except Exception as e:
        logger.error("[%s] Pipeline failed: %s", project_id, str(e))
        update_project(project_id, {
            "status": JobStatus.FAILED.value,
            "error": str(e),
        }, db_path)
        raise


async def regenerate_scene(
    project_id: str,
    scene_idx: int,
    db_path: Optional[str] = None,
) -> None:
    """Re-generate image and animation for a single scene."""
    try:
        project = get_project(project_id, db_path)
        if not project or not project.scenes:
            raise ValueError(f"Project {project_id} has no scenes")
        scene = project.scenes[scene_idx]

        await generate_scene_image(
            project_id=project_id,
            scene_index=scene_idx + 1,
            sd_prompt=scene.get("sd_prompt", ""),
            negative_prompt="ugly, blurry, low quality, deformed, nsfw",
            seed=scene_idx * 1000 + 99,
        )

        await animate_scene(
            project_id=project_id,
            scene_index=scene_idx + 1,
        )

        logger.info("[%s] Scene %d regenerated", project_id, scene_idx)
    except Exception as e:
        logger.error("[%s] Scene %d regeneration failed: %s", project_id, scene_idx, str(e))


async def run_pipeline_background(
    project_id: str,
    story_text: str,
    audio_script: Optional[str] = None,
    character_prefs: Optional[dict] = None,
    db_path: Optional[str] = None,
) -> None:
    """Background wrapper for run_pipeline. Catches all exceptions to prevent task crashes."""
    try:
        await run_pipeline(project_id, story_text, audio_script, character_prefs, db_path)
    except Exception:
        # Already logged and status updated in run_pipeline
        pass
