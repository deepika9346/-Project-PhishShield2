import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path


DB_PATH = Path(__file__).resolve().parent / "phishshield.db"
MAX_MESSAGE_LENGTH = 4000


def get_connection() -> sqlite3.Connection:
    connection = sqlite3.connect(DB_PATH)
    connection.execute("PRAGMA foreign_keys = ON")
    connection.row_factory = sqlite3.Row
    return connection


def init_db() -> None:
    with closing(get_connection()) as connection:
        with connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS chat_sessions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS chat_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id INTEGER NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (session_id) REFERENCES chat_sessions(id) ON DELETE CASCADE
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS saved_bookmarks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    link_text TEXT NOT NULL,
                    note TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL
                )
                """
            )


def _validate_session_id(session_id: int) -> None:
    invalid_id = (
        isinstance(session_id, bool)
        or not isinstance(session_id, int)
        or session_id < 1
    )
    if invalid_id:
        raise ValueError("Session ID must be a positive integer.")


def _utc_timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


def _validate_message(role: str, content: str) -> str:
    if not isinstance(role, str) or role not in {"user", "assistant"}:
        raise ValueError("Message role must be 'user' or 'assistant'.")
    if not isinstance(content, str) or not content.strip():
        raise ValueError("Message content must not be empty.")

    cleaned_content = content.strip()
    if len(cleaned_content) > MAX_MESSAGE_LENGTH:
        raise ValueError(
            f"Message content must be {MAX_MESSAGE_LENGTH:,} characters or fewer."
        )
    return cleaned_content


def create_session() -> int:
    init_db()
    with closing(get_connection()) as connection:
        with connection:
            cursor = connection.execute(
                "INSERT INTO chat_sessions (created_at) VALUES (?)",
                (_utc_timestamp(),),
            )
            return int(cursor.lastrowid)


def save_message(session_id: int, role: str, content: str) -> int:
    return save_messages(session_id, [(role, content)])[0]


def save_messages(session_id: int, messages: list[tuple[str, str]]) -> list[int]:
    _validate_session_id(session_id)
    if not messages:
        raise ValueError("At least one message is required.")

    validated_messages = [
        (role, _validate_message(role, content)) for role, content in messages
    ]
    init_db()

    message_ids = []
    with closing(get_connection()) as connection:
        with connection:
            for role, content in validated_messages:
                cursor = connection.execute(
                    """
                    INSERT INTO chat_messages (session_id, role, content, created_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (session_id, role, content, _utc_timestamp()),
                )
                message_ids.append(int(cursor.lastrowid))
    return message_ids


def get_messages(session_id: int) -> list[dict[str, str | int]]:
    _validate_session_id(session_id)
    init_db()

    with closing(get_connection()) as connection:
        rows = connection.execute(
            """
            SELECT id, session_id, role, content, created_at
            FROM chat_messages
            WHERE session_id = ?
            ORDER BY id
            """,
            (session_id,),
        ).fetchall()
    return [dict(row) for row in rows]


def save_bookmark(link_text: str, note: str = "") -> int:
    if not isinstance(link_text, str) or not link_text.strip():
        raise ValueError("Bookmark link text must not be empty.")
    if len(link_text.strip()) > 2000:
        raise ValueError("Bookmark link text must be 2,000 characters or fewer.")
    if not isinstance(note, str):
        raise ValueError("Bookmark note must be text.")

    cleaned_link_text = link_text.strip()
    cleaned_note = note.strip()
    if len(cleaned_note) > 500:
        raise ValueError("Bookmark note must be 500 characters or fewer.")

    init_db()
    with closing(get_connection()) as connection:
        with connection:
            cursor = connection.execute(
                """
                INSERT INTO saved_bookmarks (link_text, note, created_at)
                VALUES (?, ?, ?)
                """,
                (cleaned_link_text, cleaned_note, _utc_timestamp()),
            )
            return int(cursor.lastrowid)


def get_bookmarks() -> list[dict[str, str | int]]:
    init_db()
    with closing(get_connection()) as connection:
        rows = connection.execute(
            """
            SELECT id, link_text, note, created_at
            FROM saved_bookmarks
            ORDER BY id
            """
        ).fetchall()
    return [dict(row) for row in rows]


if __name__ == "__main__":
    init_db()
