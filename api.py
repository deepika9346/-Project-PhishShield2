import re
import sqlite3
from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator

from ai import AIServiceError
import backend


MAX_MESSAGE_LENGTH = 4000

app = FastAPI(title="PhishShield API")


class CheckRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str = Field(min_length=1, max_length=MAX_MESSAGE_LENGTH)
    session_id: int | None = Field(default=None, gt=0, strict=True)

    @field_validator("text")
    @classmethod
    def text_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Enter suspicious text to check.")
        return value


class CheckResponse(BaseModel):
    risk_level: Literal["Low", "Medium", "High"]
    warning_signs: list[str]
    advice: str
    tool_result: dict[str, bool | int | str] | None


class BookmarkCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    link_text: str = Field(min_length=1, max_length=2000)
    note: str = Field(default="", max_length=500)

    @field_validator("link_text")
    @classmethod
    def link_text_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Bookmark link text must not be empty.")
        return value


class BookmarkCreateResponse(BaseModel):
    saved: bool
    bookmark_id: int


class BookmarkRecord(BaseModel):
    id: int
    link_text: str
    note: str
    created_at: str


class BookmarkListResponse(BaseModel):
    bookmarks: list[BookmarkRecord]


def _parse_analysis(reply: str) -> CheckResponse:
    risk_match = re.search(
        r"(?im)^[ \t]*risk(?:[ \t]+level)?[ \t]*:[ \t]*(Low|Medium|High)\b",
        reply,
    )
    warning_match = re.search(
        r"(?ims)^[ \t]*warning signs?[ \t]*:[ \t]*(.*?)(?="
        r"^[ \t]*(?:risk(?:[ \t]+level)?|recommended action|recommendation|"
        r"advice|action|explanation|tool result)[ \t]*:|"
        r"^[ \t]*bookmark saved[ \t]*\(|\Z)",
        reply,
    )
    advice_match = re.search(
        r"(?ims)^[ \t]*(?:recommended action|recommendation|advice|action)"
        r"[ \t]*:[ \t]*(.*?)(?=^[ \t]*(?:risk(?:[ \t]+level)?|warning signs?|"
        r"explanation|tool result)[ \t]*:|^[ \t]*bookmark saved[ \t]*\(|\Z)",
        reply,
    )
    if not risk_match or not warning_match or not advice_match:
        raise ValueError("AI response did not contain the required analysis fields.")

    warning_signs = []
    for line in warning_match.group(1).splitlines():
        item = re.sub(r"^[ \t]*(?:[-*•]|\d+[.)])[ \t]*", "", line).strip()
        if item:
            warning_signs.append(item)
    if not warning_signs:
        raise ValueError("AI response did not contain any warning signs.")

    advice = advice_match.group(1).strip()
    if not advice:
        raise ValueError("AI response did not contain recommended advice.")

    tool_result = None
    saved_match = re.search(r"Bookmark saved \(ID:\s*(\d+)\)", reply, re.IGNORECASE)
    failed_match = re.search(r"Bookmark not saved:\s*(.+)", reply, re.IGNORECASE)
    if saved_match:
        tool_result = {"saved": True, "bookmark_id": int(saved_match.group(1))}
    elif failed_match:
        tool_result = {"saved": False, "error": failed_match.group(1).strip()}

    return CheckResponse(
        risk_level=risk_match.group(1).capitalize(),
        warning_signs=warning_signs,
        advice=advice,
        tool_result=tool_result,
    )


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/check", response_model=CheckResponse)
def check(request: CheckRequest) -> CheckResponse:
    try:
        reply = backend.check_message(request.text, request.session_id)
    except AIServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except backend.DatabaseError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except sqlite3.Error as exc:
        raise HTTPException(
            status_code=503,
            detail="Chat storage is unavailable. Please try again later.",
        ) from exc

    try:
        return _parse_analysis(reply)
    except ValueError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@app.post(
    "/api/bookmarks",
    response_model=BookmarkCreateResponse,
    status_code=201,
)
def create_bookmark(request: BookmarkCreateRequest) -> BookmarkCreateResponse:
    try:
        bookmark_id = backend.create_link_bookmark(request.link_text, request.note)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except backend.DatabaseError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except sqlite3.Error as exc:
        raise HTTPException(
            status_code=503,
            detail="Bookmark storage is unavailable. Please try again later.",
        ) from exc
    return BookmarkCreateResponse(saved=True, bookmark_id=bookmark_id)


@app.get("/api/bookmarks", response_model=BookmarkListResponse)
def list_bookmarks() -> BookmarkListResponse:
    try:
        bookmarks = backend.get_saved_bookmarks()
    except backend.DatabaseError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except sqlite3.Error as exc:
        raise HTTPException(
            status_code=503,
            detail="Bookmark storage is unavailable. Please try again later.",
        ) from exc
    return BookmarkListResponse(bookmarks=bookmarks)
