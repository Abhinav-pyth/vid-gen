"""Tests for web input form and project API endpoints."""

import os
import tempfile

import pytest

from app.main import app
from app.models import (
    CharacterPrefs,
    JobStatus,
    ProjectCreate,
    create_project,
    get_project,
    init_db,
    update_project,
)


@pytest.fixture
def client():
    """Synchronous test client."""
    from starlette.testclient import TestClient
    return TestClient(app)


@pytest.fixture
def tmp_db():
    """Create a temporary database for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test.db")
        init_db(db_path)
        yield db_path


def test_index_returns_html_form(client):
    """GET / returns the input form with Hindi support."""
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]


def test_index_contains_hindi_elements(client):
    """Form includes Hindi text and Devanagari font."""
    response = client.get("/")
    html = response.text
    # Check for Hindi content
    assert "कहानी" in html
    assert "Noto Sans Devanagari" in html
    # Check charset
    assert 'charset="UTF-8"' in html or "charset=UTF-8" in html


def test_index_contains_form_fields(client):
    """Form has all required input fields."""
    response = client.get("/")
    html = response.text
    assert 'name="story_text"' in html
    assert 'name="audio_script"' in html
    assert 'name="character_style"' in html
    assert 'name="character_description"' in html


def test_index_contains_style_options(client):
    """Form has cartoon/realistic/anime style options."""
    response = client.get("/")
    html = response.text
    assert 'value="cartoon"' in html
    assert 'value="realistic"' in html
    assert 'value="anime"' in html


def test_index_form_posts_to_api(client):
    """Form submits to POST /api/projects."""
    response = client.get("/")
    html = response.text
    assert "/api/projects" in html


# --- Data model tests ---


def test_create_project_returns_id(tmp_db):
    """Creating a project returns a valid project with ID."""
    data = ProjectCreate(story_text="एक राजा था।")
    project = create_project(data, db_path=tmp_db)
    assert project.id
    assert len(project.id) == 8
    assert project.status == JobStatus.PENDING.value
    assert project.story_text == "एक राजा था।"


def test_create_project_with_character_prefs(tmp_db):
    """Project stores character preferences as JSON."""
    prefs = CharacterPrefs(style="anime", description="A brave girl", primary_color="red")
    data = ProjectCreate(
        story_text="कहानी",
        audio_script="narration text",
        character_prefs=prefs,
    )
    project = create_project(data, db_path=tmp_db)
    assert project.character_prefs["style"] == "anime"
    assert project.character_prefs["description"] == "A brave girl"
    assert project.audio_script == "narration text"


def test_get_project_by_id(tmp_db):
    """Can retrieve a project by its ID."""
    data = ProjectCreate(story_text="दीवाली की कहानी")
    created = create_project(data, db_path=tmp_db)
    fetched = get_project(created.id, db_path=tmp_db)
    assert fetched is not None
    assert fetched.id == created.id
    assert fetched.story_text == "दीवाली की कहानी"


def test_get_nonexistent_project(tmp_db):
    """Getting a non-existent project returns None."""
    result = get_project("nonexist", db_path=tmp_db)
    assert result is None


def test_update_project_status(tmp_db):
    """Can update project status and fields."""
    data = ProjectCreate(story_text="test")
    created = create_project(data, db_path=tmp_db)
    updated = update_project(
        created.id,
        {"status": JobStatus.PLANNING.value, "total_scenes": 5},
        db_path=tmp_db,
    )
    assert updated.status == "planning"
    assert updated.total_scenes == 5


def test_update_project_scenes(tmp_db):
    """Can store and retrieve scenes as JSON."""
    data = ProjectCreate(story_text="test")
    created = create_project(data, db_path=tmp_db)
    scenes = [
        {"id": 1, "description": "Opening scene", "sd_prompt": "village, sunset"},
        {"id": 2, "description": "Festival scene", "sd_prompt": "diwali, lights"},
    ]
    updated = update_project(created.id, {"scenes": scenes}, db_path=tmp_db)
    assert updated.scenes is not None
    assert len(updated.scenes) == 2
    assert updated.scenes[0]["sd_prompt"] == "village, sunset"


def test_hindi_text_roundtrip(tmp_db):
    """Hindi Devanagari text survives database round-trip."""
    hindi_story = "एक छोटे से गाँव में एक बहादुर लड़की रहती थी। दीवाली के दिन उसने एक जादुई दीया पाया।"
    data = ProjectCreate(story_text=hindi_story)
    created = create_project(data, db_path=tmp_db)
    fetched = get_project(created.id, db_path=tmp_db)
    assert fetched.story_text == hindi_story


# --- API endpoint tests ---


def test_api_create_project(client):
    """POST /api/projects creates a project and returns JSON."""
    response = client.post("/api/projects", json={
        "story_text": "एक कहानी",
        "character_prefs": {"style": "cartoon"}
    })
    assert response.status_code == 200
    data = response.json()
    assert "id" in data
    assert data["status"] == "pending"
    assert data["story_text"] == "एक कहानी"


def test_api_get_project(client):
    """GET /api/projects/{id} returns project data."""
    # First create
    create_resp = client.post("/api/projects", json={"story_text": "test"})
    project_id = create_resp.json()["id"]
    # Then fetch
    response = client.get(f"/api/projects/{project_id}")
    assert response.status_code == 200
    assert response.json()["id"] == project_id


def test_api_get_nonexistent_project(client):
    """GET /api/projects/{id} returns 404 for missing project."""
    response = client.get("/api/projects/nonexist")
    assert response.status_code == 404


# --- Status page tests ---


def test_status_page_returns_html(client):
    """GET /status/{id} returns the status page HTML."""
    response = client.get("/status/test123")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]


def test_status_page_contains_project_id(client):
    """Status page contains the project ID."""
    response = client.get("/status/abc12345")
    assert "abc12345" in response.text


def test_status_page_has_polling_script(client):
    """Status page includes JavaScript for polling."""
    response = client.get("/status/test123")
    html = response.text
    assert "pollStatus" in html
    assert "/api/projects/" in html


def test_api_project_status_brief(client):
    """GET /api/projects/{id}/status returns brief status."""
    # Create a project first
    create_resp = client.post("/api/projects", json={"story_text": "test"})
    project_id = create_resp.json()["id"]
    # Get brief status
    response = client.get(f"/api/projects/{project_id}/status")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert "current_scene" in data
    assert "total_scenes" in data


def test_api_create_project_triggers_background_task(client):
    """POST /api/projects returns immediately (background task started)."""
    response = client.post("/api/projects", json={
        "story_text": "एक छोटी कहानी",
        "character_prefs": {"style": "cartoon"}
    })
    # Should return immediately with pending status
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "pending"
    assert data["id"]  # Has a project ID
