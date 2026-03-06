"""Tests for ComfyUI image generation service."""

import json
import os
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from app.services.comfyui import (
    build_workflow,
    queue_prompt,
    poll_completion,
    extract_image_filename,
    download_image,
    generate_scene_image,
)


class TestBuildWorkflow:
    """Test workflow parameterization."""

    def test_sets_positive_prompt(self):
        wf = build_workflow(prompt="a beautiful sunset")
        assert wf["6"]["inputs"]["text"] == "a beautiful sunset"

    def test_sets_negative_prompt(self):
        wf = build_workflow(prompt="test", negative_prompt="bad quality")
        assert wf["7"]["inputs"]["text"] == "bad quality"

    def test_sets_seed(self):
        wf = build_workflow(prompt="test", seed=123)
        assert wf["3"]["inputs"]["seed"] == 123

    def test_sets_resolution(self):
        wf = build_workflow(prompt="test", width=1920, height=1080)
        assert wf["5"]["inputs"]["width"] == 1920
        assert wf["5"]["inputs"]["height"] == 1080

    def test_default_negative_prompt(self):
        wf = build_workflow(prompt="test")
        assert "ugly" in wf["7"]["inputs"]["text"]

    def test_does_not_mutate_template(self):
        wf1 = build_workflow(prompt="first", seed=1)
        wf2 = build_workflow(prompt="second", seed=2)
        assert wf1["6"]["inputs"]["text"] == "first"
        assert wf2["6"]["inputs"]["text"] == "second"
        assert wf1["3"]["inputs"]["seed"] == 1


class TestQueuePrompt:
    """Test ComfyUI prompt queuing."""

    @pytest.mark.asyncio
    async def test_queue_returns_prompt_id(self):
        mock_client = AsyncMock()
        mock_resp = MagicMock()
        mock_resp.json.return_value = {"prompt_id": "abc-123"}
        mock_resp.raise_for_status = MagicMock()
        mock_client.post.return_value = mock_resp

        result = await queue_prompt({"test": "workflow"}, client=mock_client)
        assert result == "abc-123"


class TestPollCompletion:
    """Test history polling."""

    @pytest.mark.asyncio
    async def test_returns_on_completion(self):
        mock_client = AsyncMock()
        history = {
            "abc-123": {
                "status": {"completed": True},
                "outputs": {"9": {"images": [{"filename": "scene_00001.png"}]}},
            }
        }
        mock_resp = MagicMock()
        mock_resp.json.return_value = history
        mock_resp.raise_for_status = MagicMock()
        mock_client.get.return_value = mock_resp

        result = await poll_completion("abc-123", client=mock_client, poll_interval=0.01)
        assert "outputs" in result

    @pytest.mark.asyncio
    async def test_timeout_raises(self):
        mock_client = AsyncMock()
        mock_resp = MagicMock()
        mock_resp.json.return_value = {}
        mock_resp.raise_for_status = MagicMock()
        mock_client.get.return_value = mock_resp

        with pytest.raises(TimeoutError):
            await poll_completion("abc-123", client=mock_client, timeout=0.05, poll_interval=0.01)


class TestExtractImageFilename:
    """Test image filename extraction."""

    def test_extracts_filename(self):
        history = {"outputs": {"9": {"images": [{"filename": "scene_00001.png"}]}}}
        assert extract_image_filename(history) == "scene_00001.png"

    def test_returns_none_when_no_images(self):
        assert extract_image_filename({"outputs": {}}) is None
        assert extract_image_filename({}) is None


class TestDownloadImage:
    """Test image download."""

    @pytest.mark.asyncio
    async def test_saves_image(self, tmp_path):
        mock_client = AsyncMock()
        mock_resp = MagicMock()
        mock_resp.content = b"fake-png-data"
        mock_resp.raise_for_status = MagicMock()
        mock_client.get.return_value = mock_resp

        save_path = str(tmp_path / "test_image.png")
        result = await download_image("scene_00001.png", save_path, client=mock_client)

        assert result == save_path
        assert os.path.exists(save_path)
        with open(save_path, "rb") as f:
            assert f.read() == b"fake-png-data"


class TestGenerateSceneImage:
    """Test end-to-end scene image generation."""

    @pytest.mark.asyncio
    async def test_generate_scene(self, tmp_path):
        with patch("app.services.comfyui.settings") as mock_settings:
            mock_settings.comfyui_url = "http://localhost:8188"
            mock_settings.workspace_dir = str(tmp_path)

            with patch("app.services.comfyui.httpx.AsyncClient") as MockClient:
                client_instance = AsyncMock()
                MockClient.return_value.__aenter__ = AsyncMock(return_value=client_instance)
                MockClient.return_value.__aexit__ = AsyncMock(return_value=False)

                # Mock queue response
                queue_resp = MagicMock()
                queue_resp.json.return_value = {"prompt_id": "test-id"}
                queue_resp.raise_for_status = MagicMock()

                # Mock history response
                history_resp = MagicMock()
                history_resp.json.return_value = {
                    "test-id": {
                        "status": {"completed": True},
                        "outputs": {"9": {"images": [{"filename": "scene_00001.png"}]}},
                    }
                }
                history_resp.raise_for_status = MagicMock()

                # Mock image download response
                img_resp = MagicMock()
                img_resp.content = b"fake-image-data"
                img_resp.raise_for_status = MagicMock()

                client_instance.post.return_value = queue_resp
                client_instance.get.side_effect = [history_resp, img_resp]

                result = await generate_scene_image(
                    project_id="proj-1",
                    scene_index=1,
                    sd_prompt="a village scene",
                )

                assert "base_image.png" in result
                assert os.path.exists(result)
