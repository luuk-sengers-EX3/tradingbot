"""Application configuration loaded from environment variables and .env file."""

from __future__ import annotations

import logging
from pathlib import Path

from cryptography.fernet import Fernet
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    """Central configuration sourced from environment variables and .env file."""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    paper_trading: bool = True
    log_level: str = "INFO"
    database_url: str = "sqlite+aiosqlite:///./kraken_bot.db"
    fernet_key_file: str = ".fernet.key"
    cors_origins: list[str] = ["http://localhost:5173"]
    kraken_api_key: str = ""
    kraken_api_secret: str = ""
    anthropic_api_key: str = ""
    ai_reasoning_enabled: bool = False

    def get_fernet_key(self) -> bytes:
        """Return the Fernet encryption key, generating and persisting it if not present."""
        key_path = Path(self.fernet_key_file)
        if not key_path.exists():
            key = Fernet.generate_key()
            key_path.write_bytes(key)
            logger.warning(
                "Generated new Fernet key and wrote to %s — back this file up securely.",
                key_path,
            )
            return key
        return key_path.read_bytes()

    def get_fernet(self) -> Fernet:
        """Return a Fernet instance using the loaded encryption key."""
        return Fernet(self.get_fernet_key())


settings = Settings()


def get_settings() -> Settings:
    """FastAPI dependency that returns the application settings."""
    return settings
