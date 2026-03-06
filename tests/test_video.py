"""Tests for video compilation service."""

import json
import os
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from app.services.video import (
    build_concat_list,
    build_compile_command,
    build_probe_command,
    validate_video,
    compile_video,
)


class TestBuildConcatList:
    """Test concat list file creation."""

    def test_creates_list_file(self, tmp_path):
        clips = ["/path/to/clip1.mp4", "/path/to/clip2.mp4"]
        list_path = str(tmp_path / "concat.txt")
        result = build_concat_list(clips, list_path)

        assert result == list_path
        assert os.path.exists(list_path)

        with open(list_path) as f:
            lines = f.readlines()
        assert len(lines) == 2
        assert "clip1.mp4" in lines[0]
        assert "clip2.mp4" in lines[1]

    def test_backslash_converted(self, tmp_path):
        clips = ["C:\\workspace\\clip.mp4"]
        list_path = str(tmp_path / "concat.txt")
        build_concat_list(clips, list_path)

        with open(list_path) as f:
            content = f.read()
        assert "\\" not in content
        assert "C:/workspace/clip.mp4" in content


class TestBuildCompileCommand:
    """Test FFmpeg compile command construction."""

    def test_basic_command(self):
        cmd = build_compile_command("concat.txt", "output.mp4")
        assert cmd[0] == "ffmpeg"
        assert "-y" in cmd
        assert "concat" in cmd
        assert "concat.txt" in cmd
        assert "output.mp4" in cmd
        assert "libx264" in cmd
        assert "aac" in cmd
        assert "yuv420p" in cmd

    def test_custom_fps(self):
        cmd = build_compile_command("c.txt", "o.mp4", fps=24)
        r_idx = cmd.index("-r")
        assert cmd[r_idx + 1] == "24"


class TestBuildProbeCommand:
    """Test ffprobe command construction."""

    def test_probe_command(self):
        cmd = build_probe_command("video.mp4")
        assert cmd[0] == "ffprobe"
        assert "json" in cmd
        assert "video.mp4" in cmd


class TestValidateVideo:
    """Test video validation with ffprobe."""

    @pytest.mark.asyncio
    async def test_valid_video(self):
        probe_output = json.dumps({
            "streams": [
                {"codec_type": "video", "codec_name": "h264", "width": 1920, "height": 1080, "r_frame_rate": "30/1"},
                {"codec_type": "audio", "codec_name": "aac"},
            ],
            "format": {"duration": "14.0"},
        })

        with patch("app.services.video.asyncio.create_subprocess_exec") as mock_exec:
            mock_proc = AsyncMock()
            mock_proc.returncode = 0
            mock_proc.communicate.return_value = (probe_output.encode(), b"")
            mock_exec.return_value = mock_proc

            result = await validate_video("test.mp4")
            assert result["codec"] == "h264"
            assert result["width"] == 1920
            assert result["height"] == 1080
            assert result["duration"] == 14.0

    @pytest.mark.asyncio
    async def test_probe_failure(self):
        with patch("app.services.video.asyncio.create_subprocess_exec") as mock_exec:
            mock_proc = AsyncMock()
            mock_proc.returncode = 1
            mock_proc.communicate.return_value = (b"", b"Error")
            mock_exec.return_value = mock_proc

            with pytest.raises(RuntimeError, match="ffprobe failed"):
                await validate_video("bad.mp4")


class TestCompileVideo:
    """Test full video compilation."""

    @pytest.mark.asyncio
    async def test_missing_clip_raises(self, tmp_path):
        with patch("app.services.video.settings") as mock_settings:
            mock_settings.workspace_dir = str(tmp_path)
            with pytest.raises(FileNotFoundError):
                await compile_video(project_id="proj-1", scene_count=2)

    @pytest.mark.asyncio
    async def test_successful_compile(self, tmp_path):
        with patch("app.services.video.settings") as mock_settings:
            mock_settings.workspace_dir = str(tmp_path)

            # Create fake scene clips
            for i in range(1, 3):
                scene_dir = tmp_path / "proj-1" / "scenes" / f"scene_{i}"
                scene_dir.mkdir(parents=True)
                (scene_dir / "animation.mp4").write_bytes(b"fake-video")

            with patch("app.services.video.asyncio.create_subprocess_exec") as mock_exec:
                mock_proc = AsyncMock()
                mock_proc.returncode = 0
                mock_proc.communicate.return_value = (b"", b"")
                mock_exec.return_value = mock_proc

                result = await compile_video(project_id="proj-1", scene_count=2)

                assert "final_video.mp4" in result
                # Verify concat list was created
                concat_path = tmp_path / "proj-1" / "output" / "concat_list.txt"
                assert concat_path.exists()
                content = concat_path.read_text()
                assert "scene_1" in content
                assert "scene_2" in content

    @pytest.mark.asyncio
    async def test_ffmpeg_failure_raises(self, tmp_path):
        with patch("app.services.video.settings") as mock_settings:
            mock_settings.workspace_dir = str(tmp_path)

            scene_dir = tmp_path / "proj-1" / "scenes" / "scene_1"
            scene_dir.mkdir(parents=True)
            (scene_dir / "animation.mp4").write_bytes(b"fake")

            with patch("app.services.video.asyncio.create_subprocess_exec") as mock_exec:
                mock_proc = AsyncMock()
                mock_proc.returncode = 1
                mock_proc.communicate.return_value = (b"", b"Encoding error")
                mock_exec.return_value = mock_proc

                with pytest.raises(RuntimeError, match="Video compilation failed"):
                    await compile_video(project_id="proj-1", scene_count=1)
