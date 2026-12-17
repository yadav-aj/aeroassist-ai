
from types import SimpleNamespace
from unittest.mock import MagicMock
from ollama import ResponseError
import pytest

from aeroassist_ai.llm.ollama_client import (
    OllamaService,
    AIRLINE_SYSTEM_PROMPT,
)


@pytest.fixture
def mock_ollama(monkeypatch):
    mock_client = MagicMock()

    monkeypatch.setattr(
        "aeroassist_ai.llm.ollama_client.Client",
        lambda **kwargs: mock_client,
    )

    service = OllamaService()

    return service, mock_client


def make_chunk(content):
    """Create a fake Ollama streaming chunk."""
    return SimpleNamespace(
        message=SimpleNamespace(content=content)
    )


def test_chat_streams_response(mock_ollama):
    service, mock_client = mock_ollama

    mock_client.chat.return_value = iter([
        make_chunk("Hello"),
        make_chunk(" there!"),
        make_chunk(""),
    ])

    result = list(service.chat("Hi"))

    assert result == ["Hello", " there!"]

    mock_client.chat.assert_called_once()

    call_args = mock_client.chat.call_args.kwargs

    assert call_args["stream"] is True
    assert call_args["messages"][0] == {
        "role": "system",
        "content": AIRLINE_SYSTEM_PROMPT,
    }
    assert call_args["messages"][-1] == {
        "role": "user",
        "content": "Hi",
    }


def test_chat_includes_conversation_history(mock_ollama):
    service, mock_client = mock_ollama

    mock_client.chat.return_value = iter([
        make_chunk("Your destination is Mumbai.")
    ])

    history = [
        {"role": "user", "content": "I am travelling to Mumbai."},
        {"role": "assistant", "content": "Understood."},
    ]

    list(service.chat("What is my destination?", history))

    messages = mock_client.chat.call_args.kwargs["messages"]

    assert messages[1:3] == history
    assert messages[-1]["content"] == "What is my destination?"


def test_chat_rejects_empty_prompt(mock_ollama):
    service, mock_client = mock_ollama

    with pytest.raises(ValueError):
        list(service.chat("   "))

    mock_client.chat.assert_not_called()


def test_chat_handles_connection_error(mock_ollama):
    service, mock_client = mock_ollama

    # Simulate Ollama server connection failure
    mock_client.chat.side_effect = ConnectionError(
        "Connection refused"
    )

    # Our service should convert it into RuntimeError
    with pytest.raises(
        RuntimeError,
        match="Could not connect to Ollama",
    ):
        list(service.chat("Hello"))

def test_chat_rejects_empty_string(mock_ollama):
    service, mock_client = mock_ollama

    with pytest.raises(ValueError, match="Prompt cannot be empty"):
        list(service.chat(""))

    mock_client.chat.assert_not_called()

def test_chat_handles_response_error(mock_ollama):
    service, mock_client = mock_ollama

    mock_client.chat.side_effect = ResponseError(
        "Model not found",
        status_code=404,
    )

    with pytest.raises(
        RuntimeError,
        match="Ollama API error: Model not found",
    ):
        list(service.chat("Hello"))