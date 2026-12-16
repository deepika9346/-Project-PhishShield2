from ai import ai_reply


def check_message(text: str, session_id: str | None = None) -> str:
    """Validate suspicious text and delegate its analysis to the AI module."""
    del session_id

    if not text or not text.strip():
        raise ValueError("Enter suspicious text to check.")
    return ai_reply(text.strip())
