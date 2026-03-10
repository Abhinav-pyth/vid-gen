"""Tests for scene viewing, editing, and regeneration endpoints."""

import json
import os
import tempfile

import pytest
from httpx import ASGITransport, AsyncClient

from app.models import init_db, create_project, update_project, ProjectCreate


@pytest.fixture
def setup_project(monkeypatch):
    """Create a project in the app's configured DB."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test.db")
        # Patch settings so the app uses this temp DB
        from app.config import settings
        monkeypatch.setattr(settings, "database_path", db_path)
        init_db(db_path)
        project = create_project(ProjectCreate(story_text="a test story"), db_path)
        scenes = [
            {"id": 1, "description": "Scene one", "sd_prompt": "a forest", "narration": "narr1", "emotion": "happy", "camera_angle": "wide"},
            {"id": 2, "description": "Scene two", "sd_prompt": "a river", "narration": "narr2", "emotion": "sad", "camera_angle": "close"},
        ]
        update_project(project.id, {"scenes": scenes, "total_scenes": 2}, db_path)
        yield project.id, db_path


@pytest.mark.anyio
async def test_get_scenes_returns_list(setup_project):
    project_id, db = setup_project
    from app.main import app

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get(f"/api/projects/{project_id}/scenes")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 2
        assert data[0]["description"] == "Scene one"


@pytest.mark.anyio
async def test_patch_scene_updates_data(setup_project):
    project_id, db = setup_project
    from app.main import app

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.patch(
            f"/api/projects/{project_id}/scenes/0",
            json={"description": "Updated scene", "sd_prompt": "new prompt"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["description"] == "Updated scene"
        assert data["sd_prompt"] == "new prompt"


@pytest.mark.anyio
async def test_regenerate_endpoint_returns_202(setup_project):
    project_id, db = setup_project
    from app.main import app

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.post(f"/api/projects/{project_id}/scenes/0/regenerate")
        assert resp.status_code == 202
