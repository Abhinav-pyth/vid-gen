"""Tests for Ken Burns animation service."""

import os
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from app.services.animation import (
    KenBurnsEffect,
    get_effect_for_scene,
    build_ffmpeg_command,
    animate_scene,
    EFFECT_CYCLE,
)


class TestEffectCycle:
    """Test effect selection for scenes."""

    def test_cycles_effects(self):
        effects = [get_effect_for_scene(i) for i in range(8)]
        assert effects[0] == KenBurnsEffect.ZOOM_IN
        assert effects[1] == KenBurnsEffect.PAN_RIGHT
        assert effects[2] == KenBurnsEffect.ZOOM_OUT
        assert effects[3] == KenBurnsEffect.PAN_LEFT
        # Repeats
        assert effects[4] == KenBurnsEffect.ZOOM_IN
        assert effects[5] == KenBurnsEffect.PAN_RIGHT

    def test_all_effects_in_cycle(self):
        assert len(EFFECT_CYCLE) == 4


class TestBuildFFmpegCommand:
    """Test FFmpeg command construction."""

    def test_basic_command(self):
        cmd = build_ffmpeg_command(
            input_path="input.png",
            output_path="output.mp4",
            effect=KenBurnsEffect.ZOOM_IN,
            duration=7.0,
            fps=30,
        )
        assert cmd[0] == "ffmpeg"
        assert "-y" in cmd
        assert "-loop" in cmd
        assert "input.png" in cmd
        assert "output.mp4" in cmd
        assert "-t" in cmd
        assert "7.0" in cmd
        assert "libx264" in cmd
        assert "yuv420p" in cmd

    def test_zoompan_filter_present(self):
        cmd = build_ffmpeg_command(
            input_path="in.png",
            output_path="out.mp4",
            effect=KenBurnsEffect.ZOOM_IN,
        )
        vf_idx = cmd.index("-vf")
        filter_str = cmd[vf_idx + 1]
        assert "zoompan" in filter_str
        assert "1920x1080" in filter_str

    def test_custom_resolution(self):
        cmd = build_ffmpeg_command(
            input_path="in.png",
            output_path="out.mp4",
            effect=KenBurnsEffect.PAN_LEFT,
            width=1280,
            height=720,
        )
        vf_idx = cmd.index("-vf")
        filter_str = cmd[vf_idx + 1]
        assert "1280x720" in filter_str

    def test_frames_calculation(self):
        cmd = build_ffmpeg_command(
            input_path="in.png",
            output_path="out.mp4",
            effect=KenBurnsEffect.ZOOM_OUT,
            duration=5.0,
            fps=30,
        )
        vf_idx = cmd.index("-vf")
        filter_str = cmd[vf_idx + 1]
        assert "d=150" in filter_str  # 5.0 * 30 = 150


class TestAnimateScene:
    """Test the animate_scene function."""

    @pytest.mark.asyncio
    async def test_missing_image_raises(self, tmp_path):
        with patch("app.services.animation.settings") as mock_settings:
            mock_settings.workspace_dir = str(tmp_path)
            with pytest.raises(FileNotFoundError):
                await animate_scene(project_id="proj-1", scene_index=1)

    @pytest.mark.asyncio
    async def test_successful_animation(self, tmp_path):
        with patch("app.services.animation.settings") as mock_settings:
            mock_settings.workspace_dir = str(tmp_path)

            # Create fake input image
            scene_dir = tmp_path / "proj-1" / "scenes" / "scene_1"
            scene_dir.mkdir(parents=True)
            (scene_dir / "base_image.png").write_bytes(b"fake-png")

            with patch("app.services.animation.asyncio.create_subprocess_exec") as mock_exec:
                mock_proc = AsyncMock()
                mock_proc.returncode = 0
                mock_proc.communicate.return_value = (b"", b"")
                mock_exec.return_value = mock_proc

                result = await animate_scene(project_id="proj-1", scene_index=1)

                assert "animation.mp4" in result
                mock_exec.assert_called_once()

    @pytest.mark.asyncio
    async def test_ffmpeg_failure_raises(self, tmp_path):
        with patch("app.services.animation.settings") as mock_settings:
            mock_settings.workspace_dir = str(tmp_path)

            scene_dir = tmp_path / "proj-1" / "scenes" / "scene_0"
            scene_dir.mkdir(parents=True)
            (scene_dir / "base_image.png").write_bytes(b"fake-png")

            with patch("app.services.animation.asyncio.create_subprocess_exec") as mock_exec:
                mock_proc = AsyncMock()
                mock_proc.returncode = 1
                mock_proc.communicate.return_value = (b"", b"Error: codec not found")
                mock_exec.return_value = mock_proc

                with pytest.raises(RuntimeError, match="FFmpeg animation failed"):
                    await animate_scene(project_id="proj-1", scene_index=0)
