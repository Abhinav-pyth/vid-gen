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
from app.services.scene_planner import plan_scenes

logger = logging.getLogger(__name__)

router = APIRouter()


async def _run_scene_planning(project_id: str) -> None:
    """Background task: run scene planning and update project."""
    try:
        # Get project data
        project = get_project(project_id)
        if not project:
            logger.error("Project %s not found for scene planning", project_id)
            return

        # Update status to planning
        update_project(project_id, {"status": JobStatus.PLANNING.value})

        # Run scene planning
        scenes = await plan_scenes(
            story_text=project.story_text,
            audio_script=project.audio_script,
            character_prefs=project.character_prefs,
        )

        # Save scenes to workspace
        workspace_dir = os.path.join(settings.workspace_dir, project_id, "scenes")
        os.makedirs(workspace_dir, exist_ok=True)

        scenes_file = os.path.join(workspace_dir, "scenes.json")
        with open(scenes_file, "w", encoding="utf-8") as f:
            json.dump(scenes, f, ensure_ascii=False, indent=2)

        # Update project with scenes
        update_project(project_id, {
            "status": JobStatus.PLANNING.value,
            "scenes": scenes,
            "total_scenes": len(scenes),
            "current_scene": len(scenes),
        })

        logger.info("Scene planning complete for project %s: %d scenes", project_id, len(scenes))

    except Exception as e:
        logger.error("Scene planning failed for project %s: %s", project_id, str(e))
        update_project(project_id, {
            "status": JobStatus.FAILED.value,
            "error": str(e),
        })


@router.post("/projects", response_model=ProjectResponse)
async def create_new_project(data: ProjectCreate):
    """Create a new video generation project and start scene planning."""
    if not data.story_text or not data.story_text.strip():
        raise HTTPException(status_code=422, detail="Story text is required")

    init_db()
    project = create_project(data)

    # Start scene planning in background
    asyncio.create_task(_run_scene_planning(project.id))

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
