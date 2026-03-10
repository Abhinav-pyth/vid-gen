"""Tests for pipeline quality toggle and character consistency branching."""

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest


@pytest.fixture
def mock_pipeline_deps():
    """Mock all pipeline dependencies."""
    with patch("app.services.pipeline.plan_scenes") as mock_plan, \
         patch("app.services.pipeline.generate_scene_image") as mock_gen_img, \
         patch("app.services.pipeline.animate_scene") as mock_anim, \
         patch("app.services.pipeline.compile_video") as mock_compile, \
         patch("app.services.pipeline.TTSService") as mock_tts_cls, \
         patch("app.services.pipeline.mix_with_ducking"), \
         patch("app.services.pipeline.concatenate_audio"), \
         patch("app.services.pipeline.create_subtitles") as mock_subs, \
         patch("app.services.pipeline.burn_subtitles"), \
         patch("app.services.pipeline.update_project"), \
         patch("app.services.pipeline.broadcaster"), \
         patch("app.services.pipeline.generate_wan22_video") as mock_wan22, \
         patch("app.services.pipeline.animate_scene_wan22") as mock_wan22_anim, \
         patch("app.services.pipeline.generate_character_sheet") as mock_charsheet, \
         patch("app.services.pipeline.generate_consistent_image") as mock_consistent:

        mock_plan.return_value = [
            {"sd_prompt": "scene 1", "narration": "hello", "description": "desc1"},
        ]
        mock_gen_img.return_value = "/workspace/test/scenes/scene_1/base_image.png"
        mock_anim.return_value = "/workspace/test/scenes/scene_1/animation.mp4"
        mock_wan22.return_value = "/workspace/test/scenes/scene_1/wan22.mp4"
        mock_wan22_anim.return_value = "/workspace/test/scenes/scene_1/animation.mp4"
        mock_charsheet.return_value = "/workspace/test/character_ref.png"
        mock_consistent.return_value = "/workspace/test/scenes/scene_1/base_image.png"
        mock_compile.return_value = "/workspace/test/output/final.mp4"

        tts_instance = MagicMock()
        tts_instance.generate_scene_audio = AsyncMock(return_value=5.0)
        mock_tts_cls.return_value = tts_instance

        mock_subs_obj = MagicMock()
        mock_subs.return_value = mock_subs_obj

        yield {
            "plan_scenes": mock_plan,
            "generate_scene_image": mock_gen_img,
            "animate_scene": mock_anim,
            "compile_video": mock_compile,
            "generate_wan22_video": mock_wan22,
            "animate_scene_wan22": mock_wan22_anim,
            "generate_character_sheet": mock_charsheet,
            "generate_consistent_image": mock_consistent,
        }


@pytest.mark.asyncio
async def test_quality_toggle_kenburns(mock_pipeline_deps):
    """With quality='kenburns', animate_scene is called (not wan22)."""
    from app.services.pipeline import run_pipeline

    await run_pipeline("test-proj", "A story", animation_quality="kenburns")

    mock_pipeline_deps["animate_scene"].assert_called()
    mock_pipeline_deps["generate_wan22_video"].assert_not_called()


@pytest.mark.asyncio
async def test_quality_toggle_wan22(mock_pipeline_deps):
    """With quality='wan22', generate_wan22_video is called."""
    from app.services.pipeline import run_pipeline

    await run_pipeline("test-proj", "A story", animation_quality="wan22")

    mock_pipeline_deps["animate_scene_wan22"].assert_called()


@pytest.mark.asyncio
async def test_character_sheet_generated_when_prefs_provided(mock_pipeline_deps):
    """Character sheet is generated when character_prefs set."""
    from app.services.pipeline import run_pipeline

    await run_pipeline(
        "test-proj", "A story",
        character_prefs={"name": "hero", "description": "tall warrior"},
        animation_quality="kenburns",
    )

    mock_pipeline_deps["generate_character_sheet"].assert_called()


@pytest.mark.asyncio
async def test_ip_adapter_used_with_reference(mock_pipeline_deps):
    """generate_consistent_image called instead of generate_scene_image when reference exists."""
    from app.services.pipeline import run_pipeline

    await run_pipeline(
        "test-proj", "A story",
        character_prefs={"name": "hero", "description": "tall warrior"},
        animation_quality="kenburns",
    )

    mock_pipeline_deps["generate_consistent_image"].assert_called()
    mock_pipeline_deps["generate_scene_image"].assert_not_called()
