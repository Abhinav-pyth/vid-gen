# Hindi Animated Video Generator

A local web application that generates animated YouTube videos from Hindi stories using local AI models.

## Features
- **Hindi Story Input**: Provide stories in Hindi text.
- **Scene Planning**: Automated script breakdown and scene planning using Ollama (qwen2.5).
- **Character Consistency**: Maintain consistent character designs across scenes.
- **AI Animation**: Generate video sequences from images using ComfyUI.
- **Local TTS**: High-quality Hindi narration using local text-to-speech models.
- **Subtitles**: Automated subtitle generation for Hindi audio.

## Prerequisites
- **Python**: 3.10 or higher.
- **Ollama**: Installed and running with the `qwen2.5` model.
- **ComfyUI**: Installed and running for image/video generation.
- **n8n**: (Optional) For advanced workflow orchestration.
- **FFmpeg**: Required for audio/video processing.

## Installation

1.  Clone the repository.
2.  Install dependencies:
    ```bash
    pip install -r requirements.txt
    ```
3.  Set up environment variables by copying `.env.example` to `.env` and configuring your service URLs.

## Running the Application

Start the FastAPI server:
```bash
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Access the web interface at `http://localhost:8000`.

## Testing

Run the automated tests to verify the installation:
```bash
python -m pytest tests/test_health.py tests/test_pipeline_v3.py
```

## Project Results (Verified)

| Test Case | Status | Description |
|-----------|--------|-------------|
| Health Check | ✅ Passed | Root endpoint and service status logic verified. |
| Pipeline Logic | ✅ Passed | Scene planning and animation orchestration verified with mocks. |
| Connectivity | ✅ Fixed | Switched `localhost` to `127.0.0.1` for better stability on Windows. |
| Timeouts | ✅ Optimized | Increased Ollama timeout to 10 minutes for complex generation. |

> [!TIP]
> If you encounter stability issues on Windows, ensure your service URLs in `app/config.py` use `127.0.0.1` instead of `localhost` to avoid IPv6 resolution delays.

---
*Verified on 2026-03-13*
