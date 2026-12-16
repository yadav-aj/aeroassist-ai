
from datetime import datetime, timezone
from uuid import uuid4

from aeroassist_ai.database.connection import get_connection


def get_current_time() -> str:
    """Return the current UTC timestamp."""

    return datetime.now(timezone.utc).isoformat(
        timespec="seconds"
    )


def initialize_database() -> None:
    """Create database tables if they do not exist."""

    with get_connection() as connection:

        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL DEFAULT 'New chat',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,

                conversation_id TEXT NOT NULL,

                role TEXT NOT NULL
                    CHECK(role IN ('user', 'assistant')),

                content TEXT NOT NULL
                    CHECK(length(content) > 0),

                created_at TEXT NOT NULL,

                FOREIGN KEY (conversation_id)
                    REFERENCES conversations(id)
                    ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS
                idx_messages_conversation
            ON messages(conversation_id);
            """
        )


def create_conversation(
    title: str = "New chat",
) -> str:
    """Create a new conversation and return its ID."""

    conversation_id = str(uuid4())
    timestamp = get_current_time()

    with get_connection() as connection:

        connection.execute(
            """
            INSERT INTO conversations
            (id, title, created_at, updated_at)
            VALUES (?, ?, ?, ?)
            """,
            (conversation_id, title, timestamp, timestamp),
        )

    return conversation_id


def add_message(
    conversation_id: str,
    role: str,
    content: str,
) -> None:
    """Save a user or assistant message."""

    if role not in {"user", "assistant"}:
        raise ValueError("Invalid message role.")

    content = content.strip()

    if not content:
        raise ValueError("Message cannot be empty.")

    timestamp = get_current_time()

    with get_connection() as connection:

        conversation = connection.execute(
            "SELECT title FROM conversations WHERE id = ?",
            (conversation_id,),
        ).fetchone()

        if conversation is None:
            raise ValueError("Conversation does not exist.")

        connection.execute(
            """
            INSERT INTO messages
            (conversation_id, role, content, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (conversation_id, role, content, timestamp),
        )

        # Use the first customer message as conversation title
        if role == "user" and conversation["title"] == "New chat":
            title = content.replace("\n", " ")[:45]

            if len(content) > 45:
                title += "..."

            connection.execute(
                """
                UPDATE conversations
                SET title = ?, updated_at = ?
                WHERE id = ?
                """,
                (title, timestamp, conversation_id),
            )

        else:
            connection.execute(
                """
                UPDATE conversations
                SET updated_at = ?
                WHERE id = ?
                """,
                (timestamp, conversation_id),
            )


def get_messages(
    conversation_id: str,
) -> list[dict[str, str]]:
    """Retrieve all messages from a conversation."""

    with get_connection() as connection:

        rows = connection.execute(
            """
            SELECT role, content
            FROM messages
            WHERE conversation_id = ?
            ORDER BY id ASC
            """,
            (conversation_id,),
        ).fetchall()

    return [
        {
            "role": row["role"],
            "content": row["content"],
        }
        for row in rows
    ]


def list_conversations() -> list[dict]:
    """Retrieve recent conversations."""

    with get_connection() as connection:

        rows = connection.execute(
            """
            SELECT id, title, created_at, updated_at
            FROM conversations
            ORDER BY updated_at DESC
            """
        ).fetchall()

    return [dict(row) for row in rows]


def delete_conversation(conversation_id: str) -> None:
    """Delete a conversation and its associated messages."""

    with get_connection() as connection:

        connection.execute(
            "DELETE FROM conversations WHERE id = ?",
            (conversation_id,),
        )
