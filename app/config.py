from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    app_name: str = "MCP RAG AI"
    debug: bool = False

    # Service URLs
    ollama_url: str = "http://localhost:11434"
    comfyui_url: str = "http://localhost:8188"
    n8n_url: str = "http://localhost:5678"

    # Database
    postgres_user: str = "n8n"
    postgres_password: str = "n8n_password"
    postgres_db: str = "n8n"

    # Ollama GPU management
    ollama_num_parallel: int = 1
    ollama_max_loaded_models: int = 1

    # Workspace
    workspace_dir: str = "./workspace"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
