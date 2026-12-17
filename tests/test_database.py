
import pytest

from aeroassist_ai.database import connection
from aeroassist_ai.database.repository import (
    initialize_database,
    create_conversation,
    add_message,
    get_messages,
    delete_conversation,
)


@pytest.fixture
def database(monkeypatch, tmp_path):
    """Give every test its own temporary database."""
    test_db = tmp_path / "test.db"

    monkeypatch.setattr(connection.settings, "database_path", test_db)

    initialize_database()


def test_create_conversation(database):
    conversation_id = create_conversation()

    assert conversation_id is not None
    assert isinstance(conversation_id, str)


def test_save_and_retrieve_messages(database):
    conversation_id = create_conversation()

    add_message(conversation_id, "user", "Hello")
    add_message(conversation_id, "assistant", "Hello! How can I help?")

    messages = get_messages(conversation_id)

    assert len(messages) == 2
    assert messages[0]["role"] == "user"
    assert messages[0]["content"] == "Hello"
    assert messages[1]["role"] == "assistant"
    assert messages[1]["content"] == "Hello! How can I help?"


def test_delete_conversation(database):
    conversation_id = create_conversation()

    add_message(conversation_id, "user", "Please delete this chat")

    delete_conversation(conversation_id)

    assert get_messages(conversation_id) == []
