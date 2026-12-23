
import logging
from unittest.mock import MagicMock

import pytest

import aeroassist_ai.main as main_module


@pytest.fixture
def mock_app(monkeypatch):
    mock_setup_logging = MagicMock()
    mock_ai = MagicMock()

    mock_ollama_service = MagicMock(
        return_value=mock_ai
    )

    monkeypatch.setattr(
        main_module,
        "setup_logging",
        mock_setup_logging,
    )

    monkeypatch.setattr(
        main_module,
        "OllamaService",
        mock_ollama_service,
    )

    return mock_setup_logging, mock_ollama_service, mock_ai


def test_main_initializes_and_exits(mock_app, monkeypatch, capsys):
    mock_setup_logging, mock_ollama_service, mock_ai = mock_app

    monkeypatch.setattr(
        "builtins.input",
        lambda prompt="": "exit",
    )

    main_module.main()

    mock_setup_logging.assert_called_once_with(
        main_module.settings.log_level
    )

    mock_ollama_service.assert_called_once_with()

    mock_ai.chat.assert_not_called()

    output = capsys.readouterr().out

    assert "WELCOME TO AEROASSIST AI" in output
    assert "Goodbye!" in output


def test_main_streams_response_and_preserves_history(
    mock_app,
    monkeypatch,
    capsys,
):
    _, _, mock_ai = mock_app

    user_inputs = iter([
        "My destination is Mumbai",
        "What is my destination?",
        "exit",
    ])

    monkeypatch.setattr(
        "builtins.input",
        lambda prompt="": next(user_inputs),
    )

    history_snapshots = []

    def fake_chat(prompt, history):
        history_snapshots.append({
            "prompt": prompt,
            "history": [message.copy() for message in history],
        })

        if prompt == "My destination is Mumbai":
            return iter([
                "Your destination ",
                "is Mumbai.",
            ])

        return iter(["Your destination is Mumbai."])

    mock_ai.chat.side_effect = fake_chat

    main_module.main()

    assert history_snapshots[0]["history"] == []

    assert history_snapshots[1]["history"] == [
        {
            "role": "user",
            "content": "My destination is Mumbai",
        },
        {
            "role": "assistant",
            "content": "Your destination is Mumbai.",
        },
    ]

    output = capsys.readouterr().out

    assert "Your destination is Mumbai." in output


def test_main_ignores_empty_input(mock_app, monkeypatch):
    _, _, mock_ai = mock_app

    user_inputs = iter(["", "   ", "exit"])

    monkeypatch.setattr(
        "builtins.input",
        lambda prompt="": next(user_inputs),
    )

    main_module.main()

    mock_ai.chat.assert_not_called()


@pytest.mark.parametrize(
    "chat_error",
    [
        RuntimeError("Ollama is unavailable"),
        ValueError("Invalid prompt"),
    ],
)
def test_main_handles_chat_errors(
    mock_app,
    monkeypatch,
    chat_error,
):
    _, _, mock_ai = mock_app

    user_inputs = iter(["Hello", "exit"])

    monkeypatch.setattr(
        "builtins.input",
        lambda prompt="": next(user_inputs),
    )

    logger = logging.getLogger("aeroassist")
    mock_logger_error = MagicMock()

    monkeypatch.setattr(
        logger,
        "error",
        mock_logger_error,
    )

    mock_ai.chat.side_effect = chat_error

    main_module.main()

    mock_logger_error.assert_called_once_with(
    "Chat error: %s",
    chat_error,
)


@pytest.mark.parametrize(
    "input_error",
    [KeyboardInterrupt, EOFError],
)
def test_main_handles_input_interruptions(
    mock_app,
    monkeypatch,
    capsys,
    input_error,
):
    _, _, mock_ai = mock_app

    mock_input = MagicMock(side_effect=input_error)

    monkeypatch.setattr(
        "builtins.input",
        mock_input,
    )

    main_module.main()

    output = capsys.readouterr().out

    assert "Goodbye!" in output
    mock_ai.chat.assert_not_called()
