"""Application configuration loaded from environment variables and .env."""

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for the SciAgent application."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="SCIAGENT_",
        extra="ignore",
    )

    deepseek_api_key: str | None = None
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-chat"
    request_timeout_s: float = 60.0
    data_dir: Path = Field(default=Path("data"))


def get_settings() -> Settings:
    """Load settings from the environment and optional .env file."""
    return Settings()
