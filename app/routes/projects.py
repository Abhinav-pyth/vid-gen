"""Project API routes."""

import asyncio
import json
import logging
import os

from fastapi import APIRouter, HTTPException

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
