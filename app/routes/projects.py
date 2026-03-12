"""Project API routes."""

import asyncio
import json
import logging
import os

from fastapi import APIRouter, HTTPException, UploadFile

from app.config import settings
from app.models import (
    JobStatus,
    ProjectCreate,
    ProjectResponse,
    create_project,
    get_project,
    init_db,
    update_project,
)
from app.services.pipeline import run_pipeline_background

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/projects", response_model=ProjectResponse)
async def create_new_project(data: ProjectCreate):
    """Create a new video generation project and start the full pipeline."""
    if not data.story_text or not data.story_text.strip():
        raise HTTPException(status_code=422, detail="Story text is required")

    init_db()
    project = create_project(data)

    # Start full pipeline in background (scenes -> images -> animation -> video)
    asyncio.create_task(run_pipeline_background(
        project_id=project.id,
        story_text=data.story_text,
        audio_script=data.audio_script,
        character_prefs=data.character_prefs.model_dump() if data.character_prefs else None,
        animation_quality=data.animation_quality,
        youtube_upload=data.youtube_upload or False,
    ))

    return project


@router.get("/projects/{project_id}", response_model=ProjectResponse)
async def get_project_status(project_id: str):
    """Get project status and data."""
    init_db()
    project = get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.get("/projects/{project_id}/status")
async def get_project_status_brief(project_id: str):
    """Get brief project status for polling."""
    init_db()
    project = get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return {
        "id": project.id,
        "status": project.status,
        "current_scene": project.current_scene,
        "total_scenes": project.total_scenes,
        "error": project.error,
    }


@router.get("/projects/{project_id}/scenes")
async def get_scenes(project_id: str):
    """Return all scenes for a project with image paths."""
    init_db()
    project = get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    scenes = project.scenes or []
    for i, scene in enumerate(scenes):
        scene["image_path"] = f"/workspace/{project_id}/images/scene_{i}.png"
    return scenes


@router.patch("/projects/{project_id}/scenes/{scene_idx}")
async def update_scene(project_id: str, scene_idx: int, body: dict):
    """Update a scene's description and/or sd_prompt."""
    init_db()
    project = get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    scenes = project.scenes or []
    if scene_idx < 0 or scene_idx >= len(scenes):
        raise HTTPException(status_code=404, detail="Scene not found")
    if "description" in body:
        scenes[scene_idx]["description"] = body["description"]
    if "sd_prompt" in body:
        scenes[scene_idx]["sd_prompt"] = body["sd_prompt"]
    update_project(project_id, {"scenes": scenes})
    return scenes[scene_idx]


@router.post("/projects/{project_id}/scenes/{scene_idx}/regenerate", status_code=202)
async def regenerate_scene_endpoint(project_id: str, scene_idx: int):
    """Re-generate image and animation for a single scene."""
    init_db()
    project = get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    scenes = project.scenes or []
    if scene_idx < 0 or scene_idx >= len(scenes):
        raise HTTPException(status_code=404, detail="Scene not found")
    from app.services.pipeline import regenerate_scene
    asyncio.create_task(regenerate_scene(project_id, scene_idx))
    return {"status": "regenerating", "scene_idx": scene_idx}


ALLOWED_AUDIO_EXTENSIONS = {".mp3", ".wav", ".ogg", ".m4a"}
MAX_UPLOAD_SIZE = 50 * 1024 * 1024  # 50MB


@router.post("/projects/{project_id}/music")
async def upload_music(project_id: str, file: UploadFile):
    """Upload background music for a project."""
    # Validate extension
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_AUDIO_EXTENSIONS:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid file type '{ext}'. Allowed: {', '.join(ALLOWED_AUDIO_EXTENSIONS)}",
        )

    # Read and validate size
    content = await file.read()
    if len(content) > MAX_UPLOAD_SIZE:
        raise HTTPException(status_code=422, detail="File too large. Maximum 50MB.")

    # Save to project workspace
    music_dir = os.path.join(settings.workspace_dir, project_id, "music")
    os.makedirs(music_dir, exist_ok=True)
    save_path = os.path.join(music_dir, file.filename)

    with open(save_path, "wb") as f:
        f.write(content)

    return {"filename": file.filename, "path": save_path}


@router.get("/music/tracks")
async def list_bundled_tracks():
    """List bundled royalty-free music tracks."""
    music_dir = settings.music_dir
    if not os.path.isdir(music_dir):
        return []

    tracks = []
    for name in sorted(os.listdir(music_dir)):
        if os.path.splitext(name)[1].lower() in ALLOWED_AUDIO_EXTENSIONS:
            tracks.append({"name": name, "path": os.path.join(music_dir, name)})

    return tracks
