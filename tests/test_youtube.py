"""Tests for YouTube upload and thumbnail generation service."""

import os
from unittest.mock import MagicMock, patch

import pytest


def test_generate_thumbnail_creates_jpeg(tmp_path):
    """Generate thumbnail, verify file exists, is JPEG, dimensions 1280x720."""
    from PIL import Image

    from app.services.youtube import generate_thumbnail

    # Create a test input image
    input_img = Image.new("RGB", (800, 600), color="blue")
    input_path = str(tmp_path / "input.png")
    input_img.save(input_path)

    output_path = str(tmp_path / "thumbnail.jpg")
    result = generate_thumbnail(input_path, "Test Title", output_path)

    assert result == output_path
    assert os.path.exists(output_path)

    # Verify dimensions
    thumb = Image.open(output_path)
    assert thumb.size == (1280, 720)
    assert thumb.format == "JPEG"


def test_thumbnail_has_text(tmp_path):
    """Generate with known title, verify image is not identical to input (text was drawn)."""
    from PIL import Image

    from app.services.youtube import generate_thumbnail

    # Create a test input image
    input_img = Image.new("RGB", (1280, 720), color="red")
    input_path = str(tmp_path / "input.png")
    input_img.save(input_path)

    output_path = str(tmp_path / "thumbnail.jpg")
    generate_thumbnail(input_path, "Hindi Title Test", output_path)

    # The thumbnail should differ from a plain resized input (overlay + text were applied)
    thumb = Image.open(output_path)
    # Compare pixel at center-bottom where text overlay goes
    pixel = thumb.getpixel((640, 600))
    # The overlay darkens pixels, so it should NOT be pure red (255, 0, 0)
    assert pixel != (255, 0, 0), "Thumbnail should have dark overlay applied"


def test_upload_video_calls_api():
    """Mock google API client, verify videos().insert() called with correct params."""
    from app.services.youtube import upload_video

    mock_youtube = MagicMock()
    mock_insert = MagicMock()
    mock_insert.next_chunk.return_value = (None, {"id": "abc123"})
    mock_youtube.videos.return_value.insert.return_value = mock_insert

    with patch("app.services.youtube.MediaFileUpload") as mock_upload:
        mock_upload.return_value = MagicMock()
        result = upload_video(
            mock_youtube,
            file_path="test_video.mp4",
            title="Test Video",
            description="Test Description",
            privacy="private",
        )

    assert result == "abc123"
    mock_youtube.videos.return_value.insert.assert_called_once()
    call_kwargs = mock_youtube.videos.return_value.insert.call_args
    assert call_kwargs[1]["body"]["snippet"]["title"] == "Test Video"
    assert call_kwargs[1]["body"]["status"]["privacyStatus"] == "private"


def test_set_thumbnail_calls_api():
    """Mock google API client, verify thumbnails().set() called."""
    from app.services.youtube import set_thumbnail

    mock_youtube = MagicMock()
    mock_set = MagicMock()
    mock_set.execute.return_value = {"kind": "youtube#thumbnailSetResponse"}
    mock_youtube.thumbnails.return_value.set.return_value = mock_set

    with patch("app.services.youtube.MediaFileUpload") as mock_upload:
        mock_upload.return_value = MagicMock()
        set_thumbnail(mock_youtube, "abc123", "thumb.jpg")

    mock_youtube.thumbnails.return_value.set.assert_called_once()
    call_kwargs = mock_youtube.thumbnails.return_value.set.call_args
    assert call_kwargs[1]["videoId"] == "abc123"


def test_upload_returns_video_id():
    """Mock response with id='xyz789', verify return value."""
    from app.services.youtube import upload_video

    mock_youtube = MagicMock()
    mock_insert = MagicMock()
    mock_insert.next_chunk.return_value = (None, {"id": "xyz789"})
    mock_youtube.videos.return_value.insert.return_value = mock_insert

    with patch("app.services.youtube.MediaFileUpload"):
        result = upload_video(
            mock_youtube,
            file_path="video.mp4",
            title="Title",
            description="Desc",
        )

    assert result == "xyz789"
