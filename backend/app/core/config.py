"""Application settings, loaded from the .env file in the project root."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# config.py -> core -> app -> backend -> project root
PROJECT_ROOT = Path(__file__).resolve().parents[3]
BACKEND_DIR = PROJECT_ROOT / "backend"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,  # an empty "KEY=" line uses the default below
        extra="ignore",
    )

    app_name: str = "AI Interview Assistant"
    app_env: str = "development"

    database_url: str = "sqlite:///./interview_assistant.db"
    secret_key: str = "change-this-to-a-long-random-string"
    access_token_expire_minutes: int = 60

    cors_origins: str = "http://localhost:5173"

    base_model_name: str = "Qwen/Qwen2.5-1.5B-Instruct"
    llm_dtype: str = "auto"
    adapter_path: str = ""
    use_fine_tuned_model: bool = False

    embedding_model_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    upload_dir: str = "backend/storage/uploads"
    faiss_index_dir: str = "backend/storage/faiss_index"

    hf_token: str = ""

    @property
    def cors_origins_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()