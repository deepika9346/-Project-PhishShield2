import logging
import re
import sqlite3
from collections.abc import Callable
from pathlib import Path
from typing import TypeVar

import db
from ai import ai_reply


logger = logging.getLogger(__name__)
T = TypeVar("T")


MAX_MESSAGE_LENGTH = 4000
DOCUMENTS_DIR = Path(__file__).resolve().parent / "documents"


class DatabaseError(RuntimeError):
    """Base class for safe, user-facing database errors."""


class DatabaseBusyError(DatabaseError):
    pass


class DatabaseUnavailableError(DatabaseError):
    pass


def _database_call(operation: Callable[[], T]) -> T:
    try:
        return operation()
    except sqlite3.OperationalError as exc:
        if "locked" in str(exc).lower() or "busy" in str(exc).lower():
            logger.warning("SQLite database is busy.")
            raise DatabaseBusyError(
                "Database is busy. Please retry in a moment."
            ) from None
        logger.error("SQLite database operation failed.")
        raise DatabaseUnavailableError(
            "Database is unavailable. Please try again later."
        ) from None
    except sqlite3.Error:
        logger.error("SQLite database operation failed.")
        raise DatabaseUnavailableError(
            "Database is unavailable. Please try again later."
        ) from None


def split_document_chunks(path: Path) -> list[dict[str, str]]:
    text = path.read_text(encoding="utf-8")
    chunks = []
    current_title = ""
    current_lines = []

    for line in text.splitlines():
        if line.startswith("## "):
            if current_title and current_lines:
                chunks.append(
                    {
                        "source": path.name,
                        "title": current_title,
                        "text": "\n".join(current_lines).strip(),
                    }
                )
            current_title = line.removeprefix("## ").strip()
            current_lines = []
        elif current_title:
            current_lines.append(line)

    if current_title and current_lines:
        chunks.append(
            {
                "source": path.name,
                "title": current_title,
                "text": "\n".join(current_lines).strip(),
            }
        )

    return chunks


def keyword_search(query: str, limit: int = 3) -> list[dict[str, str]]:
    query_terms = set(re.findall(r"[a-z0-9]+", query.lower()))
    matches = []

    for path in sorted(DOCUMENTS_DIR.glob("*.md")):
        for chunk in split_document_chunks(path):
            searchable = f"{chunk['title']} {chunk['text']}".lower()
            chunk_terms = set(re.findall(r"[a-z0-9]+", searchable))
            score = len(query_terms & chunk_terms)
            if score:
                matches.append({**chunk, "score": str(score)})

    matches.sort(
        key=lambda chunk: (
            -int(chunk["score"]),
            chunk["source"],
            chunk["title"],
        )
    )
    return matches[:limit]


def create_chat_session() -> int:
    """Create and return a persistent chat session ID."""
    return _database_call(db.create_session)


def get_chat_messages(session_id: int) -> list[dict[str, str | int]]:
    """Load all persisted messages for a chat session."""
    return _database_call(lambda: db.get_messages(session_id))


def save_link_bookmark(
    link_text: str,
    note: str = "",
) -> dict[str, bool | int | str]:
    """Save copied link text without opening or fetching it."""
    try:
        bookmark_id = create_link_bookmark(link_text, note)
    except ValueError as exc:
        return {"saved": False, "error": str(exc)}
    except DatabaseError as exc:
        return {"saved": False, "error": str(exc)}
    return {"saved": True, "bookmark_id": bookmark_id}


def create_link_bookmark(link_text: str, note: str = "") -> int:
    """Persist bookmark text and return its database ID."""
    return _database_call(lambda: db.save_bookmark(link_text, note))


def get_saved_bookmarks() -> list[dict[str, str | int]]:
    """Return saved bookmarks without navigating to their links."""
    return _database_call(db.get_bookmarks)


def check_message(text: str, session_id: int | None = None) -> str:
    """Validate, analyze, and persist a user message and its AI reply."""

    if not isinstance(text, str) or not text.strip():
        raise ValueError("Enter suspicious text to check.")

    cleaned_text = text.strip()
    if len(cleaned_text) > MAX_MESSAGE_LENGTH:
        raise ValueError(
            f"Suspicious text must be {MAX_MESSAGE_LENGTH:,} characters or fewer."
        )
    if session_id is not None and (
        isinstance(session_id, bool)
        or not isinstance(session_id, int)
        or session_id < 1
    ):
        raise ValueError("Session ID must be a positive integer.")

    context = keyword_search(cleaned_text)
    reply = ai_reply(cleaned_text, context=context)

    active_session_id = (
        _database_call(db.create_session) if session_id is None else session_id
    )
    _database_call(
        lambda: db.save_messages(
            active_session_id,
            [("user", cleaned_text), ("assistant", reply)],
        )
    )
    return reply
