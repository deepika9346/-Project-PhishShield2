# Project PhishShield

PhishShield is a Streamlit application for reviewing suspicious messages. It
uses Gemini to explain risk, warning signs, and safe next steps, with relevant
local hostel-safety documents as reference material. Chat history and saved
bookmark text are stored in SQLite. Submitted links are not opened or fetched.

> **Safety:** PhishShield can make mistakes and cannot verify a link by visiting
> it. Never paste passwords, one-time codes, payment details, API keys, or other
> secrets into the app.

## Requirements

- Python 3.11 or newer
- Git
- A Gemini API key to use AI checks

## Setup

Clone the repository and open a terminal in the project directory.

### Windows PowerShell

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

If PowerShell prevents virtual-environment activation, run the Python commands
through `.\.venv\Scripts\python.exe` instead.

### macOS or Linux

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` and set `GEMINI_API_KEY` to your own key. The app reads this key
locally; do not commit `.env` or paste a key into issues, screenshots, or chat
messages. `OPENAI_API_KEY` is present as a template placeholder but is not
required by the current app.

## Run the Streamlit app

```powershell
python -m streamlit run app.py
```

Open the local URL printed by Streamlit, usually
`http://localhost:8501`. Paste suspicious message text and select **Check**.
The result shows a color-coded risk level, warning signs, recommended action,
and matching local document sections. Use **Clear Session** to start a fresh
chat session.

![PhishShield sample safety report](docs/images/app-checker.png)

The screenshot uses fictional sample text and a mocked analysis; no API key or
personal data is included.

## Run the API

In another terminal, with the virtual environment active:

```powershell
python -m uvicorn api:app --reload
```

The interactive API documentation is available at `http://127.0.0.1:8000/docs`.

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/api/health` | Check API availability |
| `POST` | `/api/check` | Analyze suspicious text |
| `POST` | `/api/bookmarks` | Save link text and an optional note |
| `GET` | `/api/bookmarks` | List saved bookmarks |

Example check request:

```json
{
  "text": "Your sample account will close today. Verify your password now.",
  "session_id": 1
}
```

Example bookmark request:

```json
{
  "link_text": "https://example.invalid/sample",
  "note": "Fictional test link"
}
```

Bookmark links are stored as text only and are never navigated to or fetched.

## Run tests

The tests use mocks and temporary SQLite databases; they do not require a live
Gemini API key.

```powershell
python -m unittest discover -s tests -v
```

## Project files and local data

- `app.py` - Streamlit user interface
- `api.py` - FastAPI health, check, and bookmark endpoints
- `backend.py` - Input validation, document retrieval, and application logic
- `ai.py` - Gemini client, safety instructions, and bookmark tool handling
- `db.py` - SQLite schema and persistence helpers
- `documents/` - Local sample hostel-safety references
- `tests/` - Offline automated tests

SQLite data is written to `phishshield.db` in the project directory. The local
database and `.env` file are ignored by Git.
