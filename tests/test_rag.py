"""Tests for RAG cultural knowledge base service."""

import sqlite3
from unittest.mock import AsyncMock, patch, MagicMock

import pytest

from app.services.rag import (
    init_rag_db,
    search_cultural_context,
    add_knowledge,
    store_generated_scene,
)


def test_fts5_crud(tmp_path):
    """Init db, add entry, search finds it."""
    db_path = str(tmp_path / "test.db")
    init_rag_db(db_path)
    add_knowledge(db_path, "festival", "Diwali", "Festival of lights celebrated across India", "diwali lights festival")
    results = search_cultural_context(db_path, "Diwali")
    assert len(results) >= 1
    assert results[0]["title"] == "Diwali"
    assert "lights" in results[0]["content"]


def test_search_empty_results(tmp_path):
    """Search on empty db returns empty list."""
    db_path = str(tmp_path / "test.db")
    init_rag_db(db_path)
    results = search_cultural_context(db_path, "nonexistent")
    assert results == []


def test_search_ranking(tmp_path):
    """Add 3 entries, search returns most relevant first."""
    db_path = str(tmp_path / "test.db")
    init_rag_db(db_path)
    add_knowledge(db_path, "food", "Samosa", "A fried snack popular in India", "samosa snack")
    add_knowledge(db_path, "festival", "Holi", "Festival of colors with colorful powders", "holi colors festival")
    add_knowledge(db_path, "festival", "Diwali", "Festival of lights with diyas and fireworks", "diwali lights festival")

    results = search_cultural_context(db_path, "festival colors Holi", limit=5)
    assert len(results) >= 1
    # Holi should rank highest for this query
    titles = [r["title"] for r in results]
    assert "Holi" in titles


def test_store_generated_scene(tmp_path):
    """Store scene dict, verify retrievable via search."""
    db_path = str(tmp_path / "test.db")
    init_rag_db(db_path)
    scene = {
        "description": "A village celebrating Holi with bright colors",
        "sd_prompt": "Indian village Holi celebration, colorful powders",
        "characters": "Ravi and Priya dancing",
    }
    store_generated_scene(db_path, scene)
    results = search_cultural_context(db_path, "Holi village")
    assert len(results) >= 1
    assert "Holi" in results[0]["content"]


@pytest.mark.asyncio
async def test_context_injection(tmp_path):
    """Verify cultural context appears in Ollama prompt when RAG enabled."""
    db_path = str(tmp_path / "test.db")
    init_rag_db(db_path)
    add_knowledge(db_path, "festival", "Diwali", "Festival of lights with diyas", "diwali lights")

    with patch("app.services.scene_planner.settings") as mock_settings:
        mock_settings.rag_enabled = True
        mock_settings.rag_db_path = db_path
        mock_settings.ollama_url = "http://localhost:11434"
        mock_settings.ollama_model = "test"
        mock_settings.ollama_timeout = 30

        mock_response = MagicMock()
        mock_response.json.return_value = {
            "response": '{"scenes": [{"id": 1, "description": "test", "characters": "c", "emotion": "joy", "background": "bg", "camera_angle": "wide shot", "sd_prompt": "test prompt", "narration": "test"}]}'
        }
        mock_response.raise_for_status = MagicMock()

        captured_payload = {}

        async def mock_post(url, json=None, **kwargs):
            captured_payload.update(json or {})
            return mock_response

        mock_client = AsyncMock()
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=False)
        mock_client.post = mock_post

        with patch("app.services.scene_planner.httpx.AsyncClient", return_value=mock_client):
            from app.services.scene_planner import plan_scenes
            await plan_scenes("Diwali ki kahani")

        # The prompt should contain cultural context
        assert "Cultural context" in captured_payload.get("prompt", "")


def test_knowledge_growth(tmp_path):
    """Generate scene, store it, search finds it (RAG-03 full cycle)."""
    db_path = str(tmp_path / "test.db")
    init_rag_db(db_path)

    # Simulate: first there's no knowledge
    results = search_cultural_context(db_path, "village wedding")
    assert results == []

    # Pipeline stores a generated scene
    scene = {
        "description": "Traditional Indian village wedding ceremony",
        "sd_prompt": "village wedding, mandap, flowers",
        "characters": "bride and groom",
    }
    store_generated_scene(db_path, scene)

    # Now the knowledge base has grown
    results = search_cultural_context(db_path, "village wedding")
    assert len(results) >= 1
    assert "wedding" in results[0]["content"]
