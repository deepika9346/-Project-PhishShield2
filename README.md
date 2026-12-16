# Project PhishShield

Project PhishShield is a Streamlit-based phishing and suspicious-link analysis application.

## Prerequisites

- Python 3.11 or newer
- Git

## Setup

1. Clone the repository and open it in a terminal.

2. Create and activate a virtual environment:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. Install the dependencies:

   ```powershell
   python -m pip install --upgrade pip
   python -m pip install -r requirements.txt
   ```

4. Create your local environment file:

   ```powershell
   Copy-Item .env.example .env
   ```

   Replace the placeholder values in `.env` with your own API keys.

## Run

The Streamlit application entry point will be added in a later build step. After it is added, run:

```powershell
streamlit run app.py
```

For a FastAPI service entry point, use:

```powershell
uvicorn main:app --reload
```
