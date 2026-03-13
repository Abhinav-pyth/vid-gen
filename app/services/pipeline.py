"""Pipeline orchestrator: story -> scenes -> images -> animation -> audio -> video."""

import asyncio
import logging
import os
import traceback
import wave
from typing import Optional

from app.config import settings
from app.models import JobStatus, get_project, update_project
from app.services.scene_planner import plan_scenes
from app.services.comfyui import generate_scene_image, generate_wan22_video
from app.services.animation import animate_scene, animate_scene_wan22
from app.services.character import generate_character_sheet, generate_consistent_image
from app.services.video import compile_video
from app.services.tts import TTSService
from app.services.audio_mixer import mix_with_ducking, concatenate_audio
from app.services.subtitles import create_subtitles, SubtitleSegment, burn_subtitles
from app.services.progress import broadcaster
from app.services.rag import init_rag_db, store_generated_scene
from app.services.youtube import generate_thumbnail, get_youtube_service, upload_video, set_thumbnail

logger = logging.getLogger(__name__)


async def _check_service_health(url: str, name: str) -> None:
    """Check if a service is reachable."""
    async with httpx.AsyncClient(timeout=5.0) as client:
        try:
            resp = await client.get(url)
            if resp.status_code >= 500:
                raise ConnectionError(f"{name} returned error {resp.status_code}")
        except Exception as e:
            raise ConnectionError(f"Cannot reach {name} at {url}: {e}")


async def run_pipeline(
    project_id: str,
    story_text: str,
    audio_script: Optional[str] = None,
    character_prefs: Optional[dict] = None,
    db_path: Optional[str] = None,
    animation_quality: Optional[str] = None,
    youtube_upload: bool = False,
) -> str:
    """Run the full video generation pipeline.

    Stages: planning -> generating -> animating -> narrating -> mixing -> compiling.
    GPU resources are used sequentially (Ollama first, then ComfyUI).

    Returns the path to the final video.
    """
    workspace = settings.workspace_dir
    project = get_project(project_id, db_path)
    if not project:
        raise ValueError(f"Project {project_id} not found")

    # Current state
    status = JobStatus(project.status)
    scenes = project.scenes or []
    scene_count = len(scenes)
    
    # Resolve animation quality
    if animation_quality is None:
        animation_quality = settings.animation_quality

    try:
        # Initialize RAG knowledge base (idempotent)
        if status == JobStatus.PENDING:
            try:
                init_rag_db(settings.rag_db_path)
            except Exception as e:
                logger.warning("[%s] RAG init failed (non-fatal): %s", project_id, e)

        # Stage 1: Scene Planning (Ollama GPU)
        if status == JobStatus.PENDING:
            logger.info("[%s] Stage 1: Scene planning", project_id)
            await _check_service_health(f"{settings.ollama_url}/api/tags", "Ollama")
            update_project(project_id, {"status": JobStatus.PLANNING.value}, db_path)
            broadcaster.emit(project_id, {"stage": "planning", "status": "planning", "progress": 0, "message": "Planning scenes..."})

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
            status = JobStatus.PLANNING
            logger.info("[%s] Planned %d scenes", project_id, scene_count)

        # Stage 1b: Character Sheet (if character_prefs provided)
        character_ref_path = os.path.join(workspace, project_id, "character", "reference_sheet.png")
        if character_prefs and character_prefs.get("description") and not os.path.exists(character_ref_path):
            logger.info("[%s] Generating character reference sheet", project_id)
            await _check_service_health(f"{settings.comfyui_url}/prompt", "ComfyUI")
            broadcaster.emit(project_id, {"stage": "generating_character_sheet", "status": "generating", "progress": 10, "message": "Generating character sheet..."})
            char_dir = os.path.join(workspace, project_id, "character")
            os.makedirs(char_dir, exist_ok=True)
            await generate_character_sheet(
                character_description=character_prefs["description"],
                output_path=character_ref_path,
            )

        # Stage 2: Image Generation (ComfyUI GPU)
        if status in [JobStatus.PENDING, JobStatus.PLANNING]:
            logger.info("[%s] Stage 2: Image generation", project_id)
            await _check_service_health(f"{settings.comfyui_url}/prompt", "ComfyUI")
            update_project(project_id, {"status": JobStatus.GENERATING.value}, db_path)
            broadcaster.emit(project_id, {"stage": "generating", "status": "generating", "progress": 15, "message": "Generating images..."})

            for i in range(1, scene_count + 1):
                scene_img = os.path.join(workspace, project_id, "scenes", f"scene_{i}", "base_image.png")
                if os.path.exists(scene_img):
                    continue

                logger.info("[%s] Generating image for scene %d/%d", project_id, i, scene_count)
                update_project(project_id, {"current_scene": i}, db_path)
                scene = scenes[i-1]

                if os.path.exists(character_ref_path):
                    # Use IP-Adapter for character consistency
                    scene_dir = os.path.dirname(scene_img)
                    os.makedirs(scene_dir, exist_ok=True)
                    await generate_consistent_image(
                        prompt=scene.get("sd_prompt", ""),
                        reference_image_path=character_ref_path,
                        output_path=scene_img,
                        weight=settings.ip_adapter_weight,
                        seed=i * 1000 + 42,
                    )
                else:
                    await generate_scene_image(
                        project_id=project_id,
                        scene_index=i,
                        sd_prompt=scene.get("sd_prompt", ""),
                        negative_prompt="ugly, blurry, low quality, deformed, nsfw",
                        seed=i * 1000 + 42,
                    )
            status = JobStatus.GENERATING

        # Stage 3: Narration (TTS)
        audio_dir = os.path.join(workspace, project_id, "audio")
        scene_audio_paths = [os.path.join(audio_dir, f"scene_{i}.wav") for i in range(1, scene_count + 1)]
        
        if status == JobStatus.GENERATING:
            logger.info("[%s] Stage 3: Narrating", project_id)
            update_project(project_id, {"status": JobStatus.NARRATING.value}, db_path)
            broadcaster.emit(project_id, {"stage": "narrating", "status": "narrating", "progress": 35, "message": "Generating narration..."})

            tts = TTSService(
                model_path=getattr(settings, "tts_model_path", "models/kokoro-v1.0.onnx"),
                voices_path=getattr(settings, "tts_voices_path", "models/voices-v1.0.bin"),
            )
            os.makedirs(audio_dir, exist_ok=True)

            for i, scene in enumerate(scenes, start=1):
                audio_path = scene_audio_paths[i-1]
                if os.path.exists(audio_path):
                    continue
                narration_text = scene.get("narration", "") or scene.get("description", "")
                await tts.generate_scene_audio(narration_text, audio_path)
            status = JobStatus.NARRATING

        # Calculate durations for all scenes (even if resumed)
        scene_durations = []
        for path in scene_audio_paths:
            with wave.open(path, 'rb') as f:
                scene_durations.append(f.getnframes() / f.getframerate())

        # Stage 4: Animation
        if status == JobStatus.NARRATING:
            logger.info("[%s] Stage 4: Animation", project_id)
            if animation_quality == "wan22":
                await _check_service_health(f"{settings.comfyui_url}/prompt", "ComfyUI")
            update_project(project_id, {"status": JobStatus.ANIMATING.value}, db_path)
            broadcaster.emit(project_id, {"stage": "animating", "status": "animating", "progress": 50, "message": "Animating scenes..."})

            for i, dur in enumerate(scene_durations, start=1):
                scene_dir = os.path.join(workspace, project_id, "scenes", f"scene_{i}")
                anim_path = os.path.join(scene_dir, "animation.mp4")
                if os.path.exists(anim_path):
                    continue

                logger.info("[%s] Animating scene %d/%d (%.1fs)", project_id, i, scene_count, dur)
                anim_duration = max(dur, 3.0)

                if animation_quality == "wan22":
                    broadcaster.emit(project_id, {"stage": "wan22_animating", "status": "animating", "progress": 50 + int(25 * i / scene_count), "message": f"AI animating scene {i}..."})
                    image_path = os.path.join(scene_dir, "base_image.png")
                    await animate_scene_wan22(
                        image_path=image_path,
                        prompt=scenes[i - 1].get("sd_prompt", ""),
                        output_path=anim_path,
                        duration=anim_duration,
                        num_frames=settings.wan22_num_frames,
                    )
                else:
                    await animate_scene(
                        project_id=project_id,
                        scene_index=i,
                        duration=anim_duration,
                    )
            status = JobStatus.ANIMATING

        # Stage 5: Audio Mixing
        if status == JobStatus.ANIMATING:
            logger.info("[%s] Stage 5: Mixing", project_id)
            update_project(project_id, {"status": JobStatus.MIXING.value}, db_path)
            broadcaster.emit(project_id, {"stage": "mixing", "status": "mixing", "progress": 70, "message": "Mixing audio..."})

            full_narration_path = os.path.join(audio_dir, "narration_full.wav")
            concatenate_audio(scene_audio_paths, full_narration_path)

            final_audio_path = full_narration_path
            music_dir = os.path.join(workspace, project_id, "music")
            if os.path.isdir(music_dir):
                music_files = [f for f in os.listdir(music_dir) if f.endswith((".mp3", ".wav", ".ogg", ".m4a"))]
                if music_files:
                    music_path = os.path.join(music_dir, music_files[0])
                    mixed_path = os.path.join(audio_dir, "mixed_final.wav")
                    mix_with_ducking(full_narration_path, music_path, mixed_path)
                    final_audio_path = mixed_path

            # Generate subtitles
            segments = []
            cumulative = 0.0
            for i, scene in enumerate(scenes):
                text = scene.get("narration", "") or scene.get("description", "")
                dur = scene_durations[i]
                segments.append(SubtitleSegment(start=cumulative, end=cumulative + dur, text=text))
                cumulative += dur

            subs = create_subtitles(segments)
            ass_path = os.path.join(workspace, project_id, "subtitles.ass")
            subs.save(ass_path)
            
            update_project(project_id, {"status": JobStatus.MIXING.value}, db_path)
            status = JobStatus.MIXING

        # Stage 6: Compilation
        if status == JobStatus.MIXING:
            logger.info("[%s] Stage 6: Video compilation", project_id)
            update_project(project_id, {"status": JobStatus.COMPILING.value}, db_path)
            broadcaster.emit(project_id, {"stage": "compiling", "status": "compiling", "progress": 85, "message": "Compiling final video..."})

            output_path = await compile_video(
                project_id=project_id,
                scene_count=scene_count,
            )
            update_project(project_id, {"output_path": output_path}, db_path)
            status = JobStatus.COMPILING

        # Post-processing: Burn subtitles and upload
        if status == JobStatus.COMPILING:
            # We use the saved output_path from project
            raw_video_path = project.output_path or os.path.join(workspace, project_id, "output", "final_video.mp4")
            ass_path = os.path.join(workspace, project_id, "subtitles.ass")
            subtitled_path = os.path.join(workspace, project_id, "output", "final_subtitled.mp4")
            
            if not os.path.exists(subtitled_path):
                broadcaster.emit(project_id, {"stage": "post_processing", "status": "processing", "progress": 90, "message": "Burning subtitles..."})
                burn_subtitles(raw_video_path, ass_path, subtitled_path)

            # Store generated scenes into RAG knowledge base
            try:
                for scene in scenes:
                    store_generated_scene(settings.rag_db_path, scene)
            except Exception as e:
                logger.warning("[%s] RAG storage failed: %s", project_id, e)

            # Optional YouTube upload
            if youtube_upload and settings.youtube_enabled:
                try:
                    broadcaster.emit(project_id, {"stage": "youtube_uploading", "status": "uploading", "progress": 95, "message": "Uploading to YouTube..."})
                    yt_service = get_youtube_service(settings.youtube_client_secrets, settings.youtube_token_path)
                    video_id = upload_video(yt_service, subtitled_path, story_text[:100], privacy="private")
                    logger.info("[%s] YouTube ID: %s", project_id, video_id)
                except Exception as e:
                    logger.warning("[%s] YouTube failed: %s", project_id, e)

            # Done
            update_project(project_id, {
                "status": JobStatus.COMPLETED.value,
                "output_path": subtitled_path,
            }, db_path)

            broadcaster.emit(project_id, {"stage": "completed", "status": "completed", "progress": 100, "message": "Video complete!"})
            logger.info("[%s] Pipeline complete: %s", project_id, subtitled_path)
            return subtitled_path

    except Exception as e:
        err_msg = f"{type(e).__name__}: {str(e) or repr(e)}"
        logger.error("[%s] Pipeline failed: %s", project_id, err_msg)
        logger.error(traceback.format_exc())
        update_project(project_id, {
            "status": JobStatus.FAILED.value,
            "error": err_msg,
        }, db_path)
        broadcaster.emit(project_id, {"stage": "failed", "status": "failed", "progress": 0, "message": err_msg})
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
    animation_quality: Optional[str] = None,
    youtube_upload: bool = False,
) -> None:
    """Background wrapper for run_pipeline. Catches all exceptions to prevent task crashes."""
    try:
        await run_pipeline(project_id, story_text, audio_script, character_prefs, db_path, animation_quality, youtube_upload)
    except Exception:
        # Already logged and status updated in run_pipeline
        pass
