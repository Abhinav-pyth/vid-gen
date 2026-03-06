"""Tests for web input form and project API endpoints."""

import pytest
from httpx import AsyncClient, ASGITransport

from app.main import app


@pytest.fixture
def client():
    """Synchronous test client."""
    from starlette.testclient import TestClient
    return TestClient(app)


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
