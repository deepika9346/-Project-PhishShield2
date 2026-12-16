from ai import ai_reply


MAX_MESSAGE_LENGTH = 4000


def check_message(text: str, session_id: str | None = None) -> str:
    """Validate suspicious text and delegate its analysis to the AI module."""
    del session_id

    if not isinstance(text, str) or not text.strip():
        raise ValueError("Enter suspicious text to check.")

    cleaned_text = text.strip()
    if len(cleaned_text) > MAX_MESSAGE_LENGTH:
        raise ValueError(
            f"Suspicious text must be {MAX_MESSAGE_LENGTH:,} characters or fewer."
        )

    return ai_reply(cleaned_text)
