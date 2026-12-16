import re
from pathlib import Path

from ai import ai_reply


MAX_MESSAGE_LENGTH = 4000
DOCUMENTS_DIR = Path(__file__).resolve().parent / "documents"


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

    context = keyword_search(cleaned_text)
    return ai_reply(cleaned_text, context=context)
