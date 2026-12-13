from pathlib import Path
from secrets import token_urlsafe

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="TASKFLOW_", env_file=".env", env_file_encoding="utf-8",
        env_ignore_empty=True, extra="ignore",
    )

    database_path: Path = Path("data/taskflow.db")
    jwt_secret: SecretStr = Field(default_factory=lambda: SecretStr(token_urlsafe(48)))
    token_minutes: int = Field(default=120, ge=1, le=1440)

    @field_validator("jwt_secret")
    @classmethod
    def validate_secret(cls, value: SecretStr) -> SecretStr:
        if len(value.get_secret_value().encode()) < 32:
            raise ValueError("JWT secret must be at least 32 bytes")
        return value


settings = Settings()
