from pathlib import Path
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    """Application Configuration."""

    database_path: Path = Path("data/aeroassist.db")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "AeroAssist AI"
    app_env: str = "development"
    log_level: str = "INFO"

    ollama_base_url: str = "http://localhost:11434"

    ollama_model: str = Field(
    default="llama3.2:3b",
    min_length=1,
    )

    ollama_timeout_seconds: float = Field(
        default=120.0,
        gt=0,
        le=600,
    )

    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, value: str) -> str:
        allowed = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}

        normalized = value.upper()

        if normalized not in allowed:
            raise ValueError ("Invalid logging level")

        return normalized

    @field_validator("ollama_base_url")
    @classmethod
    def clean_base_url(cls, value: str) -> str:
        return value.rstrip("/")

settings = Settings() 