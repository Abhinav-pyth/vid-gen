from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    app_name: str = "Hindi Animated Video Generator"
    debug: bool = False

    # Service URLs
    ollama_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5"
    ollama_timeout: int = 300
    comfyui_url: str = "http://localhost:8188"
    n8n_url: str = "http://localhost:5678"

    # Database
    database_path: str = "./data/projects.db"

    # Database
    postgres_user: str = "n8n"
    postgres_password: str = "n8n_password"
    postgres_db: str = "n8n"

    # Ollama GPU management
    ollama_num_parallel: int = 1
    ollama_max_loaded_models: int = 1

    # TTS / Audio
    tts_model_path: str = "models/kokoro-v1.0.onnx"
    tts_voices_path: str = "models/voices-v1.0.bin"
    tts_voice: str = "hi_alpha"
    tts_speed: float = 1.0
    music_dir: str = "static/music"
    font_path: str = "static/fonts/NotoSansDevanagari-Bold.ttf"

    # Animation / AI Video
    animation_quality: str = "kenburns"  # "kenburns" or "wan22"
    ip_adapter_weight: float = 0.6
    wan22_num_frames: int = 81

    # RAG Knowledge Base
    rag_db_path: str = "./data/rag_knowledge.db"
    rag_enabled: bool = True

    # YouTube
    youtube_client_secrets: str = ""
    youtube_token_path: str = "./data/youtube_token.json"
    youtube_enabled: bool = False

    # Workspace
    workspace_dir: str = "./workspace"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
