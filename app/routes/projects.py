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
