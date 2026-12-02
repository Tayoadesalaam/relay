"""Application settings, read from environment variables or a .env file."""
import secrets
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Empty means "generate a random key at startup".
    secret_key: str = Field(default_factory=lambda: secrets.token_urlsafe(48))
    token_expire_minutes: int = 60 * 24 * 7

    database_url: str = "sqlite:///./relay.db"

    tcp_host: str = "0.0.0.0"
    tcp_port: int = 9000

    log_level: str = "INFO"
    log_dir: Path = Path("logs")

    # Built React app. Served by FastAPI when it exists (production).
    frontend_dir: Path = Path(__file__).resolve().parents[2] / "frontend" / "dist"


settings = Settings()
# An empty "SECRET_KEY=" line in .env should behave like "not set".
if not settings.secret_key:
    settings.secret_key = secrets.token_urlsafe(48)
