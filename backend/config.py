"""
Application configuration via environment variables and defaults.
All settings can be overridden with env vars (e.g., OLLAMA_BASE_URL).
"""
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


# Base paths relative to project root (config lives in backend/)
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
DATA_DIR.mkdir(exist_ok=True)


class Settings(BaseSettings):
    """Central config for backend. Load from env and .env file."""
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Ollama (local LLM)
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3"

    # SQLite
    sqlite_path: str = str(DATA_DIR / "project37.db")

    # Chroma (vector store)
    chroma_persist_dir: str = str(DATA_DIR / "chroma")
    chroma_collection_name: str = "project37_memory"

    # API
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_prefix: str = "/api/v1"

    # Logging
    log_level: str = "INFO"


settings = Settings()
