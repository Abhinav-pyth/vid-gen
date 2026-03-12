"""Pipeline orchestrator: story -> scenes -> images -> animation -> audio -> video."""

import asyncio
import logging
import os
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

    try:
        # Initialize RAG knowledge base (idempotent)
        try:
            init_rag_db(settings.rag_db_path)
        except Exception as e:
            logger.warning("[%s] RAG init failed (non-fatal): %s", project_id, e)

        # Stage 1: Scene Planning (Ollama GPU)
        logger.info("[%s] Stage 1: Scene planning", project_id)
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

        logger.info("[%s] Planned %d scenes", project_id, scene_count)

        # Resolve animation quality
        if animation_quality is None:
            animation_quality = settings.animation_quality

        # Stage 1b: Character Sheet (if character_prefs provided)
        character_ref_path = None
        if character_prefs and character_prefs.get("description"):
            logger.info("[%s] Generating character reference sheet", project_id)
            broadcaster.emit(project_id, {"stage": "generating_character_sheet", "status": "generating", "progress": 10, "message": "Generating character sheet..."})
            char_dir = os.path.join(workspace, project_id, "character")
            os.makedirs(char_dir, exist_ok=True)
            character_ref_path = await generate_character_sheet(
                character_description=character_prefs["description"],
                output_path=os.path.join(char_dir, "reference_sheet.png"),
            )

        # Stage 2: Image Generation (ComfyUI GPU)
        logger.info("[%s] Stage 2: Image generation", project_id)
        update_project(project_id, {"status": JobStatus.GENERATING.value}, db_path)
        broadcaster.emit(project_id, {"stage": "generating", "status": "generating", "progress": 15, "message": "Generating images..."})

        for i, scene in enumerate(scenes, start=1):
            logger.info("[%s] Generating image for scene %d/%d", project_id, i, scene_count)
            update_project(project_id, {"current_scene": i}, db_path)

            if character_ref_path:
                # Use IP-Adapter for character consistency
                scene_dir = os.path.join(workspace, project_id, "scenes", f"scene_{i}")
                os.makedirs(scene_dir, exist_ok=True)
                await generate_consistent_image(
                    prompt=scene.get("sd_prompt", ""),
                    reference_image_path=character_ref_path,
                    output_path=os.path.join(scene_dir, "base_image.png"),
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

        # Stage 3: Narration (TTS - before animation so audio drives duration)
        logger.info("[%s] Stage 3: Narrating", project_id)
        update_project(project_id, {"status": JobStatus.NARRATING.value}, db_path)
        broadcaster.emit(project_id, {"stage": "narrating", "status": "narrating", "progress": 35, "message": "Generating narration..."})

        tts = TTSService(
            model_path=getattr(settings, "tts_model_path", "models/kokoro-v1.0.onnx"),
            voices_path=getattr(settings, "tts_voices_path", "models/voices-v1.0.bin"),
        )

        audio_dir = os.path.join(workspace, project_id, "audio")
        os.makedirs(audio_dir, exist_ok=True)

        scene_audio_paths = []
        scene_durations = []
        for i, scene in enumerate(scenes, start=1):
            narration_text = scene.get("narration", "") or scene.get("description", "")
            audio_path = os.path.join(audio_dir, f"scene_{i}.wav")
            duration = await tts.generate_scene_audio(narration_text, audio_path)
            scene_audio_paths.append(audio_path)
            scene_durations.append(duration)

        # Stage 4: Animation (duration driven by audio)
        logger.info("[%s] Stage 4: Animation", project_id)
        update_project(project_id, {"status": JobStatus.ANIMATING.value}, db_path)
        broadcaster.emit(project_id, {"stage": "animating", "status": "animating", "progress": 50, "message": "Animating scenes..."})

        for i, dur in enumerate(scene_durations, start=1):
            logger.info("[%s] Animating scene %d/%d (%.1fs)", project_id, i, scene_count, dur)
            anim_duration = max(dur, 3.0)  # minimum 3s animation

            if animation_quality == "wan22":
                broadcaster.emit(project_id, {"stage": "wan22_animating", "status": "animating", "progress": 50 + int(25 * i / scene_count), "message": f"AI animating scene {i}..."})
                scene_dir = os.path.join(workspace, project_id, "scenes", f"scene_{i}")
                image_path = os.path.join(scene_dir, "base_image.png")
                output_path = os.path.join(scene_dir, "animation.mp4")
                await animate_scene_wan22(
                    image_path=image_path,
                    prompt=scenes[i - 1].get("sd_prompt", ""),
                    output_path=output_path,
                    duration=anim_duration,
                    num_frames=settings.wan22_num_frames,
                )
            else:
                await animate_scene(
                    project_id=project_id,
                    scene_index=i,
                    duration=anim_duration,
                )

        # Stage 5: Audio Mixing
        logger.info("[%s] Stage 5: Mixing", project_id)
        update_project(project_id, {"status": JobStatus.MIXING.value}, db_path)
        broadcaster.emit(project_id, {"stage": "mixing", "status": "mixing", "progress": 70, "message": "Mixing audio..."})

        # Concatenate all scene audio
        full_narration_path = os.path.join(audio_dir, "narration_full.wav")
        concatenate_audio(scene_audio_paths, full_narration_path)

        # Mix with background music if available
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

        # Stage 6: Compilation
        logger.info("[%s] Stage 6: Video compilation", project_id)
        update_project(project_id, {"status": JobStatus.COMPILING.value}, db_path)
        broadcaster.emit(project_id, {"stage": "compiling", "status": "compiling", "progress": 85, "message": "Compiling final video..."})

        output_path = await compile_video(
            project_id=project_id,
            scene_count=scene_count,
        )

        # Burn subtitles into video
        subtitled_path = os.path.join(workspace, project_id, "output", "final_subtitled.mp4")
        burn_subtitles(output_path, ass_path, subtitled_path)

        # Store generated scenes into RAG knowledge base for future use
        try:
            for scene in scenes:
                store_generated_scene(settings.rag_db_path, scene)
            logger.info("[%s] Stored %d scenes into RAG knowledge base", project_id, len(scenes))
        except Exception as e:
            logger.warning("[%s] RAG scene storage failed (non-fatal): %s", project_id, e)

        # Optional YouTube upload
        video_id = None
        if youtube_upload and settings.youtube_enabled and settings.youtube_client_secrets:
            try:
                broadcaster.emit(project_id, {"stage": "youtube_uploading", "status": "uploading", "progress": 92, "message": "Uploading to YouTube..."})
                logger.info("[%s] Uploading to YouTube", project_id)

                # Generate thumbnail from first scene image
                scene_1_dir = os.path.join(workspace, project_id, "scenes", "scene_1")
                first_image = os.path.join(scene_1_dir, "base_image.png")
                if not os.path.exists(first_image):
                    # Fallback to any image in scene_1 directory
                    first_image = os.path.join(workspace, project_id, "images", "scene_0.png")

                thumb_path = os.path.join(workspace, project_id, "output", "thumbnail.jpg")
                if os.path.exists(first_image):
                    generate_thumbnail(first_image, story_text[:50], thumb_path)

                # Upload video
                yt_service = get_youtube_service(
                    settings.youtube_client_secrets,
                    settings.youtube_token_path,
                )
                video_id = upload_video(
                    yt_service,
                    file_path=subtitled_path,
                    title=story_text[:100],
                    description=f"Generated Hindi animated video\n\n{story_text[:500]}",
                    privacy="private",
                )

                # Set thumbnail if generated
                if os.path.exists(thumb_path):
                    set_thumbnail(yt_service, video_id, thumb_path)

                logger.info("[%s] YouTube upload complete: https://youtube.com/watch?v=%s", project_id, video_id)
                broadcaster.emit(project_id, {"stage": "youtube_complete", "status": "uploaded", "progress": 98, "message": f"Uploaded: https://youtube.com/watch?v={video_id}"})

            except Exception as e:
                logger.warning("[%s] YouTube upload failed (non-fatal): %s", project_id, e)

        # Done
        update_project(project_id, {
            "status": JobStatus.COMPLETED.value,
            "output_path": subtitled_path,
        }, db_path)

        broadcaster.emit(project_id, {"stage": "completed", "status": "completed", "progress": 100, "message": "Video complete!"})
        logger.info("[%s] Pipeline complete: %s", project_id, subtitled_path)
        return subtitled_path

    except Exception as e:
        logger.error("[%s] Pipeline failed: %s", project_id, str(e))
        update_project(project_id, {
            "status": JobStatus.FAILED.value,
            "error": str(e),
        }, db_path)
        broadcaster.emit(project_id, {"stage": "failed", "status": "failed", "progress": 0, "message": str(e)})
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
