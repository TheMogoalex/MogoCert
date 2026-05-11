from __future__ import annotations

from functools import lru_cache

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    api_bearer_token: SecretStr = SecretStr("")
    database_path: str = "/data/mogocert.sqlite3"
    cert_expiry_threshold_days: int = Field(default=7, ge=0)
    smtp_enabled: bool = True
    smtp_host: str = ""
    smtp_port: int = Field(default=587, ge=1, le=65535)
    smtp_username: str = ""
    smtp_password: SecretStr = SecretStr("")
    smtp_from_email: str = ""
    smtp_use_tls: bool = True
    telegram_enabled: bool = True
    telegram_bot_token: SecretStr = SecretStr("")
    log_level: str = "INFO"
    log_file: str = "/data/logs/app.log"
    log_max_bytes: int = 10485760
    log_backup_count: int = 5
    app_name: str = "MogoCert"
    app_version: str = "1.0.0"
    retry_delays_seconds: list[int] = [300, 600]
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @field_validator("log_level")
    @classmethod
    def normalize_log_level(cls, value: str) -> str:
        return value.upper()


@lru_cache
def get_settings() -> Settings:
    return Settings()
