"""Tests for extended pipeline with audio stages."""

import asyncio
import os
import tempfile
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.models import init_db, create_project, get_project, ProjectCreate
from app.services.progress import ProgressBroadcaster


@pytest.fixture
def mock_env(monkeypatch):
    """Set up a temp workspace and DB for pipeline tests."""
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test.db")
        workspace = os.path.join(tmpdir, "workspace")
        os.makedirs(workspace)

        from app.config import settings
        monkeypatch.setattr(settings, "database_path", db_path)
        monkeypatch.setattr(settings, "workspace_dir", workspace)

        init_db(db_path)
        project = create_project(ProjectCreate(story_text="A test Hindi story"), db_path)
        yield {
            "project_id": project.id,
            "db_path": db_path,
            "workspace": workspace,
            "tmpdir": tmpdir,
        }


@pytest.mark.anyio
async def test_pipeline_runs_six_stages(mock_env):
    """Pipeline should run: planning -> generating -> animating -> narrating -> mixing -> compiling."""
    pid = mock_env["project_id"]
    db = mock_env["db_path"]
    ws = mock_env["workspace"]

    # Create scene directories with dummy files
    scenes = [
        {"id": 1, "description": "Scene 1", "sd_prompt": "p1", "narration": "Hindi text 1"},
        {"id": 2, "description": "Scene 2", "sd_prompt": "p2", "narration": "Hindi text 2"},
    ]

    # Track emitted events
    events = []
    test_broadcaster = ProgressBroadcaster()
    q = test_broadcaster.subscribe(pid)

    with patch("app.services.pipeline.plan_scenes", new_callable=AsyncMock, return_value=scenes) as mock_plan, \
         patch("app.services.pipeline.generate_scene_image", new_callable=AsyncMock) as mock_img, \
         patch("app.services.pipeline.animate_scene", new_callable=AsyncMock) as mock_anim, \
         patch("app.services.pipeline.broadcaster", test_broadcaster), \
         patch("app.services.pipeline.TTSService") as MockTTS, \
         patch("app.services.pipeline.concatenate_audio", return_value=10.0) as mock_concat, \
         patch("app.services.pipeline.mix_with_ducking") as mock_mix, \
         patch("app.services.pipeline.create_subtitles") as mock_subs, \
         patch("app.services.pipeline.burn_subtitles") as mock_burn, \
         patch("app.services.pipeline.compile_video", new_callable=AsyncMock, return_value="/out/video.mp4") as mock_compile:

        # Mock TTS instance
        tts_instance = AsyncMock()
        tts_instance.generate_scene_audio = AsyncMock(return_value=5.0)
        MockTTS.return_value = tts_instance

        # Mock subtitle creation
        mock_subs_file = MagicMock()
        mock_subs.return_value = mock_subs_file

        from app.services.pipeline import run_pipeline
        result = await run_pipeline(pid, "A test story", db_path=db)

        # Verify all stages were called
        mock_plan.assert_called_once()
        assert mock_img.call_count == 2  # 2 scenes
        assert mock_anim.call_count == 2
        assert tts_instance.generate_scene_audio.call_count == 2
        mock_concat.assert_called_once()
        mock_compile.assert_called_once()

    # Check progress events were emitted
    collected = []
    while not q.empty():
        collected.append(await q.get())
    stages = [e.get("stage") for e in collected]
    assert "planning" in stages
    assert "generating" in stages
    assert "animating" in stages
    assert "narrating" in stages
    assert "mixing" in stages
    assert "compiling" in stages


@pytest.mark.anyio
async def test_audio_duration_drives_animation(mock_env):
    """Animation duration should be set by audio duration, not hardcoded."""
    pid = mock_env["project_id"]
    db = mock_env["db_path"]

    scenes = [{"id": 1, "description": "Scene 1", "sd_prompt": "p1", "narration": "text"}]

    with patch("app.services.pipeline.plan_scenes", new_callable=AsyncMock, return_value=scenes), \
         patch("app.services.pipeline.generate_scene_image", new_callable=AsyncMock), \
         patch("app.services.pipeline.animate_scene", new_callable=AsyncMock) as mock_anim, \
         patch("app.services.pipeline.broadcaster", ProgressBroadcaster()), \
         patch("app.services.pipeline.TTSService") as MockTTS, \
         patch("app.services.pipeline.concatenate_audio", return_value=8.5), \
         patch("app.services.pipeline.mix_with_ducking"), \
         patch("app.services.pipeline.create_subtitles") as mock_subs, \
         patch("app.services.pipeline.burn_subtitles"), \
         patch("app.services.pipeline.compile_video", new_callable=AsyncMock, return_value="/out/v.mp4"):

        tts_instance = AsyncMock()
        tts_instance.generate_scene_audio = AsyncMock(return_value=8.5)
        MockTTS.return_value = tts_instance
        mock_subs.return_value = MagicMock()

        from app.services.pipeline import run_pipeline
        await run_pipeline(pid, "Story", db_path=db)

        # Check animate_scene was called with the audio duration
        call_kwargs = mock_anim.call_args
        assert call_kwargs.kwargs.get("duration") == 8.5 or (len(call_kwargs.args) > 2 and call_kwargs.args[2] == 8.5)


@pytest.mark.anyio
async def test_regenerate_scene_calls_image_and_animation(mock_env):
    """regenerate_scene should only re-run image gen and animation for one scene."""
    pid = mock_env["project_id"]
    db = mock_env["db_path"]

    from app.models import update_project
    scenes = [
        {"id": 1, "description": "S1", "sd_prompt": "p1", "narration": "n1"},
        {"id": 2, "description": "S2", "sd_prompt": "p2", "narration": "n2"},
    ]
    update_project(pid, {"scenes": scenes, "total_scenes": 2}, db)

    with patch("app.services.pipeline.generate_scene_image", new_callable=AsyncMock) as mock_img, \
         patch("app.services.pipeline.animate_scene", new_callable=AsyncMock) as mock_anim:

        from app.services.pipeline import regenerate_scene
        await regenerate_scene(pid, 0, db_path=db)

        mock_img.assert_called_once()
        mock_anim.assert_called_once()
        # Should only regenerate scene index 0 (scene_index=1 in 1-based)
        assert mock_img.call_args.kwargs["scene_index"] == 1
