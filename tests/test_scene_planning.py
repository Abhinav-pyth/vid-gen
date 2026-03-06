"""Tests for Ollama scene planning service."""

import json
from unittest.mock import AsyncMock, patch

import httpx
import pytest

from app.services.scene_planner import (
    SCENE_SYSTEM_PROMPT,
    _build_user_prompt,
    _inject_style_into_prompts,
    plan_scenes,
)


VALID_SCENES_RESPONSE = {
    "scenes": [
        {
            "id": 1,
            "description": "A small village at sunset with colorful houses",
            "characters": "Priya, a young girl in red lehenga, walking through the village",
            "emotion": "wonder",
            "background": "Traditional Indian village with clay houses, Diwali decorations",
            "camera_angle": "wide shot",
            "sd_prompt": "Indian village at sunset, clay houses, Diwali decorations, warm lighting, cartoon style",
            "narration": "एक छोटे से गाँव में प्रिया नाम की एक लड़की रहती थी।"
        },
        {
            "id": 2,
            "description": "Priya finds a magical lamp in the old temple",
            "characters": "Priya discovering a golden lamp, expression of surprise",
            "emotion": "excitement",
            "background": "Ancient Hindu temple interior with carved pillars",
            "camera_angle": "close-up",
            "sd_prompt": "ancient Hindu temple interior, golden lamp glowing, carved stone pillars, mysterious atmosphere",
            "narration": "मंदिर में उसे एक चमकता हुआ दीया मिला।"
        },
    ]
}


FAKE_REQUEST = httpx.Request("POST", "http://localhost:11434/api/generate")


def _make_ollama_response(scenes_data: dict) -> dict:
    """Helper to create an Ollama API response."""
    return {"response": json.dumps(scenes_data)}


def _mock_response(status_code: int, json_data: dict) -> httpx.Response:
    """Create an httpx.Response with a request attached (needed for raise_for_status)."""
    return httpx.Response(status_code, json=json_data, request=FAKE_REQUEST)


# --- Unit tests for prompt building ---


def test_build_user_prompt_basic():
    """User prompt contains story text."""
    prompt = _build_user_prompt("एक राजा था।")
    assert "एक राजा था।" in prompt
    assert "Respond with JSON only" in prompt


def test_build_user_prompt_with_audio_script():
    """User prompt includes audio script when provided."""
    prompt = _build_user_prompt("story", audio_script="narration text here")
    assert "narration text here" in prompt


def test_build_user_prompt_with_character_prefs():
    """User prompt includes character preferences."""
    prefs = {
        "style": "anime",
        "description": "A brave warrior",
        "primary_color": "gold",
        "secondary_color": "blue",
    }
    prompt = _build_user_prompt("story", character_prefs=prefs)
    assert "anime" in prompt
    assert "A brave warrior" in prompt
    assert "gold" in prompt


def test_system_prompt_contains_hindi_cultural_context():
    """System prompt references Hindi cultural elements."""
    assert "Diwali" in SCENE_SYSTEM_PROMPT
    assert "saree" in SCENE_SYSTEM_PROMPT or "lehenga" in SCENE_SYSTEM_PROMPT
    assert "Hindi" in SCENE_SYSTEM_PROMPT


# --- Unit tests for style injection ---


def test_inject_style_cartoon():
    """Style injection adds cartoon style to sd_prompt."""
    scenes = [{"sd_prompt": "a village scene"}]
    result = _inject_style_into_prompts(scenes, {"style": "cartoon"})
    assert "cartoon" in result[0]["sd_prompt"]


def test_inject_style_with_colors():
    """Style injection adds color scheme."""
    scenes = [{"sd_prompt": "a temple scene"}]
    prefs = {"style": "realistic", "primary_color": "saffron", "secondary_color": "green"}
    result = _inject_style_into_prompts(scenes, prefs)
    assert "saffron" in result[0]["sd_prompt"]


def test_inject_style_no_duplicate():
    """Style injection does not duplicate if style already present."""
    scenes = [{"sd_prompt": "a scene, cartoon style, vibrant"}]
    result = _inject_style_into_prompts(scenes, {"style": "cartoon"})
    # Should not add "cartoon" again
    assert result[0]["sd_prompt"].count("cartoon") == 1


# --- Integration tests with mocked Ollama ---


@pytest.mark.asyncio
async def test_plan_scenes_success():
    """Successful scene planning returns structured scenes."""
    mock_response = _mock_response(200, _make_ollama_response(VALID_SCENES_RESPONSE))

    with patch("app.services.scene_planner.httpx.AsyncClient") as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.post.return_value = mock_response
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_client_cls.return_value = mock_client

        scenes = await plan_scenes(
            story_text="एक छोटे से गाँव में एक लड़की रहती थी।",
            character_prefs={"style": "cartoon"},
        )

    assert len(scenes) == 2
    assert scenes[0]["id"] == 1
    assert scenes[0]["emotion"] == "wonder"
    assert "sd_prompt" in scenes[0]
    assert scenes[0]["narration"]  # Hindi narration present


@pytest.mark.asyncio
async def test_plan_scenes_retries_on_invalid_json():
    """Scene planner retries on JSON parse failure."""
    bad_response = _mock_response(200, {"response": "not valid json {{"})
    good_response = _mock_response(200, _make_ollama_response(VALID_SCENES_RESPONSE))

    with patch("app.services.scene_planner.httpx.AsyncClient") as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.post.side_effect = [bad_response, good_response]
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_client_cls.return_value = mock_client

        scenes = await plan_scenes(story_text="कहानी")

    assert len(scenes) == 2
    assert mock_client.post.call_count == 2


@pytest.mark.asyncio
async def test_plan_scenes_fails_after_max_retries():
    """Scene planner raises after 3 failed attempts."""
    bad_response = _mock_response(200, {"response": "garbage"})

    with patch("app.services.scene_planner.httpx.AsyncClient") as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.post.return_value = bad_response
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_client_cls.return_value = mock_client

        with pytest.raises(ValueError, match="Failed to get valid scene JSON"):
            await plan_scenes(story_text="कहानी")

    assert mock_client.post.call_count == 3


@pytest.mark.asyncio
async def test_plan_scenes_validates_required_fields():
    """Scene planner rejects scenes missing required fields."""
    incomplete_scenes = {
        "scenes": [{"id": 1, "description": "test"}]  # Missing many fields
    }
    bad_response = _mock_response(200, _make_ollama_response(incomplete_scenes))

    with patch("app.services.scene_planner.httpx.AsyncClient") as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.post.return_value = bad_response
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_client_cls.return_value = mock_client

        with pytest.raises(ValueError, match="Failed to get valid scene JSON"):
            await plan_scenes(story_text="कहानी")


@pytest.mark.asyncio
async def test_plan_scenes_uses_temperature_zero_on_retry():
    """Retry attempts use temperature 0 for deterministic output."""
    bad_response = _mock_response(200, {"response": "bad"})
    good_response = _mock_response(200, _make_ollama_response(VALID_SCENES_RESPONSE))

    with patch("app.services.scene_planner.httpx.AsyncClient") as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.post.side_effect = [bad_response, good_response]
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_client_cls.return_value = mock_client

        await plan_scenes(story_text="कहानी")

    # Check second call used temperature 0
    second_call_payload = mock_client.post.call_args_list[1][1]["json"]
    assert second_call_payload["options"]["temperature"] == 0.0


@pytest.mark.asyncio
async def test_plan_scenes_sends_correct_ollama_params():
    """Ollama request uses correct model, format, and stream settings."""
    mock_response = _mock_response(200, _make_ollama_response(VALID_SCENES_RESPONSE))

    with patch("app.services.scene_planner.httpx.AsyncClient") as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.post.return_value = mock_response
        mock_client.__aenter__ = AsyncMock(return_value=mock_client)
        mock_client.__aexit__ = AsyncMock(return_value=None)
        mock_client_cls.return_value = mock_client

        await plan_scenes(story_text="कहानी", model="qwen3")

    call_args = mock_client.post.call_args
    payload = call_args[1]["json"]
    assert payload["model"] == "qwen3"
    assert payload["format"] == "json"
    assert payload["stream"] is False
    assert "/api/generate" in call_args[0][0]
