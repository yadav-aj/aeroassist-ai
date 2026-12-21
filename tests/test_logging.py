import logging 
from pathlib import Path
from logging.handlers import RotatingFileHandler
import pytest
from aeroassist_ai.core.logging_config import setup_logging


@pytest.fixture

def isolated_logger(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    logger = logging.getLogger("aeroassist")

    original_handlers = logger.handlers[:]
    original_level = logger.level
    original_propagate = logger.propagate

    for handler in original_handlers:
        logger.removeHandler(handler)

    yield logger

    for handler in logger.handlers[:]:
        logger.removeHandler(handler)
        handler.close()


    for handler in logger.handlers[:]:
        logger.removeHandler(handler)

    logger.setLevel(original_level)
    logger.propagate = original_propagate


def test_setup_logging_configures_handlers(isolated_logger):
    setup_logging("DEBUG")

    assert isolated_logger.level == logging.DEBUG
    assert isolated_logger.propagate is False
    assert len(isolated_logger.handlers) == 2

    assert any(
        type(handler) is logging.StreamHandler
        for handler in isolated_logger.handlers
    )

    assert any(
        isinstance(handler, RotatingFileHandler)
        for handler in isolated_logger.handlers
    )


def test_setup_logging_writes_to_file(isolated_logger):
    setup_logging()

    isolated_logger.info("AeroAssist test log entry")

    for handler in isolated_logger.handlers:
        handler.flush()

        log_file = Path("logs/aeroassist.log")

        assert log_file.exists()
        assert "AeroAssist test log entry" in log_file.read_text()



def test_setup_logging_prevents_duplicate_handlers(isolated_logger):
    setup_logging()

    original_handlers = isolated_logger.handlers[:]

    setup_logging("DEBUG")

    assert isolated_logger.handlers == original_handlers
    assert isolated_logger.level == logging.DEBUG