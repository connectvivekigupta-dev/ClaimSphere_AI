"""Application configuration loaded from environment variables."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """ClaimSphere AI runtime configuration."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # LLM
    openai_api_key: str = ""
    llm_mode: str = "fake"
    llm_model: str = "gpt-4o-mini"
    llm_base_url: str | None = None
    embedding_model: str = "text-embedding-3-small"

    # Data & Checkpointer
    data_dir: str = "./data"
    checkpoint_db: str = "./checkpoints.sqlite"

    # MCP
    mcp_url: str = "http://claims-mcp:8001/mcp"
    mcp_read_token: str = "dev-read-token-change-in-prod"
    mcp_decide_token: str = "dev-decide-token-change-in-prod"

    # Guardrails & Budgets
    max_steps: int = 12
    max_cost_usd_per_claim: float = 0.02
    max_statement_chars: int = 8000

    # Operational Infrastructure (PostgreSQL, Redis, Celery)
    database_url: str = ""
    redis_url: str = ""
    celery_broker_url: str = ""
    celery_result_backend: str = ""

    # Observability
    langchain_tracing_v2: bool = False
    langchain_api_key: str = ""
    langchain_project: str = "claimsphere-ai"

    @property
    def data_path(self) -> Path:
        return Path(self.data_dir)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
