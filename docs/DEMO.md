# PhishShield 10-Minute Demo and Quiz

This walkthrough uses fictional examples and mocked Gemini responses. It does
not need a real API key or make AI-provider requests; tests that touch SQLite
use temporary databases.

## Before the demo

- Use Python 3.11+ with project dependencies installed.
- Do not display a real `.env` file, API key, personal message, or existing chat
  history.
- The automated tests mock Gemini; database tests use temporary databases. The
  screenshots and sample links are fictional.
- Start the API only if you want to show its interactive docs and health route:

  ```powershell
  python -m uvicorn api:app --port 8000
  ```

  Keep it running in a separate terminal. Stop it with `Ctrl+C` after the demo.

## Timed walkthrough

| Time | Presenter | Demo and explanation |
| --- | --- | --- |
| 0:00-0:45 | G. Deepika | Introduce PhishShield and its scope: identify suspicious content, give safe next steps, and never visit submitted links. Remind the audience to use only fake data. |
| 0:45-2:00 | C. Vani | Show the sample report in the README screenshot: a fictional hostel prize message, high-risk rating, warning signs, advice, and local source labels. Explain that this is a mocked report, not a live Gemini result. |
| 2:00-3:30 | C. Loukya | Run the backend tests below. Point out the OTP/RAG test: matching FAQ sections are passed as evidence. Explain that Gemini calls are mocked and the demo key is a test-only placeholder. |
| 3:30-4:45 | C. Loukya | In the same test output, show the bookmark-tool test. The model selects the fixed `save_link_bookmark` tool; it stores the `example.invalid` text in a temporary database and never opens it. |
| 4:45-6:00 | G. Nagamallika | Open `http://127.0.0.1:8000/docs` and call `GET /api/health`. Explain that the API bookmark tests use a temporary database to verify create/list and input validation without contacting Gemini. |
| 6:00-7:00 | G. Nagamallika | Point out the chat persistence test in the backend test output: the user message and mocked assistant reply survive reopening the temporary SQLite database. |
| 7:00-8:00 | G. Deepika | Review the Community Cloud instructions in the README. If the team has a deployed app, open its actual public URL; otherwise say deployment is pending and do not invent a URL or claim it is live. |
| 8:00-9:30 | All | Ask the quiz questions below and let the audience answer before revealing the key. |
| 9:30-10:00 | G. Deepika | Recap safe-use limits, thank the audience, and take one short question. |

### Offline demo commands

Run these in the project directory; each uses mocks and a temporary database:

```powershell
python -m unittest discover -s tests -p "test_app_report.py" -v
python -m unittest discover -s tests -p "test_backend.py" -v
python -m unittest discover -s tests -p "test_api.py" -v
```

The report test verifies risk, warning signs, and retrieved-source labels. The
backend tests cover FAQ retrieval, the fixed bookmark tool, and chat-history
persistence. The API tests cover bookmark endpoints and validation.

With the API running, this health check needs no key and does not read chat data:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/health
```

Expected response:

```text
status
------
ok
```

Use the automated API tests for bookmark create/list rather than querying a
local database that may contain prior demo data.

## Presenter notes

- **G. Deepika — Team Lead:** Keep time, introduce the problem and safety scope,
  explain deployment status honestly, and close the demo.
- **C. Vani — Frontend and Documentation:** Walk through the report screenshot,
  risk colors, warning signs, recommended action, source labels, and Clear
  Session behavior.
- **C. Loukya — AI and Prompt Engineering:** Explain the evidence supplied by
  local retrieval, refusal of unrelated or unsafe requests, and the explicit
  consent required before the bookmark tool can be used.
- **G. Nagamallika — Backend and Database:** Explain FastAPI validation, SQLite
  parameterized queries, bookmark persistence, and isolated test databases.

## Quick quiz

Ask the audience to answer before reading the key.

1. Should PhishShield open a submitted link to decide if it is safe?
2. What does retrieval add to an answer about an OTP or hostel notice?
3. What must be true before the AI can save a bookmark?

**Answer key**

1. No. The app analyzes the submitted text and does not navigate to or fetch the
   link.
2. Relevant sections from the local safety documents are supplied as evidence
   and shown as source labels.
3. The user must explicitly ask to save it. The tool stores link text only.
