
from pathlib import Path

import pytest

from aeroassist_ai.database import connection
from aeroassist_ai.database.repository import (
    initialize_database,
    create_conversation,
    add_message,
    get_messages,
    delete_conversation,
    list_conversations,
)


@pytest.fixture
def database(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    """Give every test its own temporary database."""
    test_db = tmp_path / "test.db"

    monkeypatch.setattr(connection.settings, "database_path", test_db)

    initialize_database()


def test_create_conversation(database: None):
    conversation_id = create_conversation()

    assert conversation_id is not None
    assert isinstance(conversation_id, str)


def test_save_and_retrieve_messages(database: None):
    conversation_id = create_conversation()

    add_message(conversation_id, "user", "Hello")
    add_message(conversation_id, "assistant", "Hello! How can I help?")

    messages = get_messages(conversation_id)

    assert len(messages) == 2
    assert messages[0]["role"] == "user"
    assert messages[0]["content"] == "Hello"
    assert messages[1]["role"] == "assistant"
    assert messages[1]["content"] == "Hello! How can I help?"


def test_delete_conversation(database: None):
    conversation_id = create_conversation()

    add_message(conversation_id, "user", "Please delete this chat")

    delete_conversation(conversation_id)

    assert get_messages(conversation_id) == []


def test_add_message_rejects_invalid_role(database: None):
    conversation_id = create_conversation()

    with pytest.raises(ValueError, match="Invalid message role"):
        add_message(
            conversation_id,
            "system",
            "This role is not allowed.",
        )

    assert get_messages(conversation_id) == []

def test_add_message_rejects_empty_content(database: None):
    conversation_id = create_conversation()

    with pytest.raises(ValueError, match="Message cannot be empty"):
        add_message(
            conversation_id,
            "user",
            "   ",
        )

    assert get_messages(conversation_id) == []

def test_add_message_rejects_nonexistent_conversation(database: None):
    with pytest.raises(
        ValueError,
        match="Conversation does not exist",
    ):
        add_message(
            "non-existent-id",
            "user",
            "Hello",
        )

def test_first_user_message_sets_conversation_title(database: None):
    conversation_id = create_conversation()

    add_message(
        conversation_id,
        "user",
        "I need help with my flight booking",
    )

    conversations = list_conversations()

    assert len(conversations) == 1
    assert conversations[0]["id"] == conversation_id
    assert conversations[0]["title"] == "I need help with my flight booking"

def test_long_message_title_is_truncated(database: None):
    conversation_id = create_conversation()

    long_message = "A" * 50

    add_message(
        conversation_id,
        "user",
        long_message,
    )

    conversations = list_conversations()

    expected_title = ("A" * 45) + "..."

    assert conversations[0]["title"] == expected_title

def test_list_conversations_returns_newest_first(database: None, monkeypatch: pytest.MonkeyPatch):
    timestamps = iter([
        "2026-01-01T10:00:00+00:00",
        "2026-01-01T10:01:00+00:00",
    ])

    monkeypatch.setattr(
        "aeroassist_ai.database.repository.get_current_time",
        lambda: next(timestamps),
    )

    older_id = create_conversation("Older conversation")
    newer_id = create_conversation("Newer conversation")

    conversations = list_conversations()

    assert len(conversations) == 2
    assert conversations[0]["id"] == newer_id
    assert conversations[1]["id"] == older_id


def test_later_messages_do_not_overwrite_conversation_title(
    database: None,
    monkeypatch: pytest.MonkeyPatch,
):
    timestamps = iter([
        "2026-01-01T10:00:00+00:00",
        "2026-01-01T10:01:00+00:00",
        "2026-01-01T10:02:00+00:00",
    ])

    monkeypatch.setattr(
        "aeroassist_ai.database.repository.get_current_time",
        lambda: next(timestamps),
    )

    conversation_id = create_conversation()

    add_message(
        conversation_id,
        "user",
        "I need help with my flight",
    )

    add_message(
        conversation_id,
        "user",
        "Also tell me about baggage allowance",
    )

    conversations = list_conversations()

    assert conversations[0]["title"] == "I need help with my flight"

    assert conversations[0]["updated_at"] == (
        "2026-01-01T10:02:00+00:00"
    )