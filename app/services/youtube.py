"""YouTube upload and thumbnail generation service."""

import logging
import os
from typing import Optional

from PIL import Image, ImageDraw, ImageFont

from app.config import settings

logger = logging.getLogger(__name__)

# Lazy import for Google API client (optional dependency)
try:
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request

    GOOGLE_API_AVAILABLE = True
except ImportError:
    GOOGLE_API_AVAILABLE = False
    # Provide stub for MediaFileUpload so tests can mock it
    class MediaFileUpload:  # type: ignore[no-redef]
        """Stub for when google-api-python-client is not installed."""
        def __init__(self, *args, **kwargs):
            raise ImportError("google-api-python-client is not installed")

YOUTUBE_UPLOAD_SCOPE = ["https://www.googleapis.com/auth/youtube.upload"]


def generate_thumbnail(
    image_path: str,
    title_text: str,
    output_path: str,
) -> str:
    """Generate a YouTube thumbnail with dark overlay and centered title text.

    Creates a 1280x720 JPEG with the input image as background,
    a semi-transparent dark overlay, and the title text near the bottom.

    Args:
        image_path: Path to the source image.
        title_text: Title text to overlay (supports Hindi/Devanagari).
        output_path: Where to save the thumbnail JPEG.

    Returns:
        The output_path on success.
    """
    # Open and resize to YouTube thumbnail dimensions
    img = Image.open(image_path).convert("RGB")
    img = img.resize((1280, 720), Image.LANCZOS)

    # Apply dark RGBA overlay for text readability
    overlay = Image.new("RGBA", (1280, 720), (0, 0, 0, 128))
    img_rgba = img.convert("RGBA")
    img_with_overlay = Image.alpha_composite(img_rgba, overlay)
    img_final = img_with_overlay.convert("RGB")

    # Draw title text
    draw = ImageDraw.Draw(img_final)

    # Try to load the configured font, fall back to default
    font = None
    font_size = 72
    try:
        font_path = getattr(settings, "font_path", "")
        if font_path and os.path.exists(font_path):
            font = ImageFont.truetype(font_path, font_size)
    except (OSError, IOError):
        pass

    if font is None:
        try:
            # Try common system fonts
            font = ImageFont.truetype("arial.ttf", font_size)
        except (OSError, IOError):
            font = ImageFont.load_default()

    # Center text horizontally, position near bottom (y=570)
    bbox = draw.textbbox((0, 0), title_text, font=font)
    text_width = bbox[2] - bbox[0]
    x = (1280 - text_width) // 2
    y = 570

    # Draw text with white color
    draw.text((x, y), title_text, fill="white", font=font)

    # Save as JPEG
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
    img_final.save(output_path, "JPEG", quality=95)

    logger.info("Thumbnail generated: %s", output_path)
    return output_path


def get_youtube_service(
    client_secrets_path: str,
    token_path: str,
):
    """Authenticate and return a YouTube API service object.

    Uses OAuth 2.0 InstalledAppFlow. Checks for existing token first,
    refreshes if expired, otherwise runs the full auth flow.

    Args:
        client_secrets_path: Path to client_secrets.json from Google Cloud Console.
        token_path: Path to store/load the OAuth token.

    Returns:
        A googleapiclient Resource object for youtube v3.
    """
    if not GOOGLE_API_AVAILABLE:
        raise ImportError(
            "google-api-python-client, google-auth-oauthlib required. "
            "Install with: pip install google-api-python-client google-auth-oauthlib"
        )

    credentials = None

    # Load existing token
    if os.path.exists(token_path):
        credentials = Credentials.from_authorized_user_file(token_path, YOUTUBE_UPLOAD_SCOPE)

    # Refresh or run new auth flow
    if not credentials or not credentials.valid:
        if credentials and credentials.expired and credentials.refresh_token:
            credentials.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                client_secrets_path, YOUTUBE_UPLOAD_SCOPE
            )
            credentials = flow.run_local_server(port=0)

        # Save token for next use
        os.makedirs(os.path.dirname(os.path.abspath(token_path)), exist_ok=True)
        with open(token_path, "w") as f:
            f.write(credentials.to_json())

    return build("youtube", "v3", credentials=credentials)


def upload_video(
    youtube_service,
    file_path: str,
    title: str,
    description: str,
    privacy: str = "private",
) -> str:
    """Upload a video to YouTube.

    Args:
        youtube_service: Authenticated YouTube API service.
        file_path: Path to the video file.
        title: Video title.
        description: Video description.
        privacy: Privacy status ('private', 'public', 'unlisted').

    Returns:
        The YouTube video ID.
    """
    body = {
        "snippet": {
            "title": title,
            "description": description,
            "categoryId": "22",  # People & Blogs
        },
        "status": {
            "privacyStatus": privacy,
        },
    }

    media = MediaFileUpload(file_path, mimetype="video/mp4", resumable=True)

    request = youtube_service.videos().insert(
        part="snippet,status",
        body=body,
        media_body=media,
    )

    # Upload with resumable protocol
    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            logger.info("Upload progress: %d%%", int(status.progress() * 100))

    video_id = response["id"]
    logger.info("Video uploaded: https://youtube.com/watch?v=%s", video_id)
    return video_id


def set_thumbnail(
    youtube_service,
    video_id: str,
    thumbnail_path: str,
) -> None:
    """Set a custom thumbnail for a YouTube video.

    Args:
        youtube_service: Authenticated YouTube API service.
        video_id: The YouTube video ID.
        thumbnail_path: Path to the thumbnail JPEG.
    """
    media = MediaFileUpload(thumbnail_path, mimetype="image/jpeg")

    youtube_service.thumbnails().set(
        videoId=video_id,
        media_body=media,
    ).execute()

    logger.info("Thumbnail set for video %s", video_id)
