"""Project API routes."""

from fastapi import APIRouter, HTTPException

from app.models import (
    ProjectCreate,
    ProjectResponse,
    create_project,
    get_project,
    init_db,
)

router = APIRouter()


@router.post("/projects", response_model=ProjectResponse)
async def create_new_project(data: ProjectCreate):
    """Create a new video generation project from form input."""
    if not data.story_text or not data.story_text.strip():
        raise HTTPException(status_code=422, detail="Story text is required")

    init_db()
    project = create_project(data)
    return project


@router.get("/projects/{project_id}", response_model=ProjectResponse)
async def get_project_status(project_id: str):
    """Get project status and data."""
    init_db()
    project = get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project
