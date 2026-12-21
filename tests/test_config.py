
from pathlib import Path

import pytest
from pydantic import ValidationError

from aeroassist_ai.core.config import Settings


@pytest.fixture
def clean_settings_environment(monkeypatch):
    env_variables = [
        "DATABASE_PATH",
        "APP_NAME",
        "APP_ENV",
        "LOG_LEVEL",
        "OLLAMA_BASE_URL",
        "OLLAMA_MODEL",
        "OLLAMA_TIMEOUT_SECONDS",
    ]

    for variable in env_variables:
        monkeypatch.delenv(variable, raising=False)


def test_settings_default_values(clean_settings_environment):
    config = Settings(_env_file=None)

    assert config.app_name == "AeroAssist AI"
    assert config.app_env == "development"
    assert config.log_level == "INFO"
    assert config.ollama_model == "llama3.2:3b"
    assert config.ollama_timeout_seconds == 120.0
    assert config.database_path == Path("data/aeroassist.db")


def test_log_level_is_normalized(clean_settings_environment):
    config = Settings(_env_file=None, log_level="debug")

    assert config.log_level == "DEBUG"


def test_invalid_log_level_is_rejected(clean_settings_environment):
    with pytest.raises(ValidationError, match="Invalid logging level"):
        Settings(_env_file=None, log_level="VERBOSE")


def test_ollama_base_url_removes_trailing_slashes(
    clean_settings_environment,
):
    config = Settings(
        _env_file=None,
        ollama_base_url="http://localhost:11434///",
    )

    assert config.ollama_base_url == "http://localhost:11434"


def test_empty_ollama_model_is_rejected(clean_settings_environment):
    with pytest.raises(ValidationError):
        Settings(_env_file=None, ollama_model="")


def test_maximum_timeout_is_allowed(clean_settings_environment):
    config = Settings(_env_file=None, ollama_timeout_seconds=600)

    assert config.ollama_timeout_seconds == 600


@pytest.mark.parametrize("timeout", [0, -1, 601])
def test_invalid_timeout_is_rejected(
    clean_settings_environment,
    timeout,
):
    with pytest.raises(ValidationError):
        Settings(_env_file=None, ollama_timeout_seconds=timeout)
