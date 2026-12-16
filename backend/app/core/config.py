"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import List
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized, validated runtime settings."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "ScholarMind Autonomous Research Agent"
    environment: str = "development"
    secret_key: str = Field(
        default="dev-only-insecure-secret-key-change-in-production-64-chars-min",
        min_length=16,
    )
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 1440

    cors_origins: str = "http://localhost:5173,http://localhost:3000"
    rate_limit_per_minute: int = 60

    database_url: str = "sqlite:///./research_agent.db"

    # LLM configuration
    llm_provider: str = "gemini"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    huggingface_api_token: str = ""
    huggingface_model: str = "Qwen/Qwen2.5-7B-Instruct"

    # Research search APIs
    tavily_api_key: str = ""
    semantic_scholar_api_key: str = ""

    # RAG & storage
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    vector_store_dir: str = "./storage/vector_stores"
    report_export_dir: str = "./storage/reports"
    chunk_size: int = 900
    chunk_overlap: int = 150

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    def ensure_storage_dirs(self) -> None:
        Path(self.vector_store_dir).mkdir(parents=True, exist_ok=True)
        Path(self.report_export_dir).mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.ensure_storage_dirs()
    return settings
