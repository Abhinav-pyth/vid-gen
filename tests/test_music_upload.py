"""Tests for music upload and bundled tracks endpoints."""

import io
import os
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client(tmp_path):
    """Create test client with tmp workspace."""
    with patch("app.config.settings") as mock_settings:
        mock_settings.workspace_dir = str(tmp_path / "workspace")
        mock_settings.music_dir = str(tmp_path / "music")
        mock_settings.database_path = str(tmp_path / "test.db")
        os.makedirs(mock_settings.workspace_dir, exist_ok=True)
        os.makedirs(mock_settings.music_dir, exist_ok=True)

        from app.main import app

        yield TestClient(app)


@pytest.fixture
def project_dir(tmp_path):
    """Create a fake project workspace directory."""
    workspace = tmp_path / "workspace"
    workspace.mkdir(exist_ok=True)
    project = workspace / "test-project-123"
    project.mkdir()
    return project


def test_upload_valid_wav(client, tmp_path):
    """Upload valid WAV file succeeds."""
    # Create project workspace dir
    workspace = tmp_path / "workspace" / "test-proj"
    workspace.mkdir(parents=True, exist_ok=True)

    with patch("app.routes.projects.settings") as mock_s:
        mock_s.workspace_dir = str(tmp_path / "workspace")

        wav_content = b"RIFF" + b"\x00" * 100  # Minimal WAV-like content
        response = client.post(
            "/api/projects/test-proj/music",
            files={"file": ("test.wav", io.BytesIO(wav_content), "audio/wav")},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["filename"] == "test.wav"


def test_upload_rejects_non_audio(client, tmp_path):
    """Non-audio files are rejected."""
    with patch("app.routes.projects.settings") as mock_s:
        mock_s.workspace_dir = str(tmp_path / "workspace")

        response = client.post(
            "/api/projects/test-proj/music",
            files={"file": ("readme.txt", io.BytesIO(b"hello"), "text/plain")},
        )
        assert response.status_code == 422


def test_list_bundled_tracks(client, tmp_path):
    """GET /api/music/tracks lists bundled tracks."""
    music_dir = tmp_path / "music"
    music_dir.mkdir(exist_ok=True)
    (music_dir / "track1.mp3").write_bytes(b"fake")

    with patch("app.routes.projects.settings") as mock_s:
        mock_s.music_dir = str(music_dir)

        response = client.get("/api/music/tracks")
        assert response.status_code == 200
        tracks = response.json()
        assert isinstance(tracks, list)
        assert any(t["name"] == "track1.mp3" for t in tracks)


def test_list_bundled_tracks_empty(client, tmp_path):
    """GET /api/music/tracks returns empty list when no tracks."""
    empty_dir = tmp_path / "empty_music"
    empty_dir.mkdir(exist_ok=True)

    with patch("app.routes.projects.settings") as mock_s:
        mock_s.music_dir = str(empty_dir)

        response = client.get("/api/music/tracks")
        assert response.status_code == 200
        assert response.json() == []
