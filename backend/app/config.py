from functools import lru_cache
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "AV Quality Ops Hub"
    app_env: str = "development"
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:55432/av_quality_ops"
    openai_api_key: Optional[str] = None
    openai_model: str = "gpt-4o-mini"
    cors_origins: str = "*"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    @property
    def normalized_database_url(self) -> str:
        # Railway and some providers expose postgres://, while SQLAlchemy expects postgresql://.
        if self.database_url.startswith("postgres://"):
            return self.database_url.replace("postgres://", "postgresql+psycopg://", 1)
        if self.database_url.startswith("postgresql://") and "+psycopg" not in self.database_url:
            return self.database_url.replace("postgresql://", "postgresql+psycopg://", 1)
        return self.database_url


@lru_cache
def get_settings() -> Settings:
    return Settings()
