import os
import sys

from dotenv import load_dotenv
from openai import OpenAI


GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
DEFAULT_MODEL = "gemini-2.5-flash"


def generate_text(prompt: str) -> str:
    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key or api_key == "your-gemini-api-key":
        raise ValueError(
            "GEMINI_API_KEY is missing. Copy .env.example to .env and add your Gemini API key."
        )

    client = OpenAI(
        api_key=api_key,
        base_url=GEMINI_BASE_URL,
    )

    response = client.chat.completions.create(
        model=os.getenv("GEMINI_MODEL", DEFAULT_MODEL),
        messages=[
            {"role": "user", "content": prompt},
        ],
    )

    text = response.choices[0].message.content
    if not text:
        return ""
    return text


def main() -> None:
    prompt = " ".join(sys.argv[1:]).strip()
    if not prompt:
        prompt = "Reply with one short confirmation sentence."

    try:
        print(generate_text(prompt))
    except ValueError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        raise SystemExit(2)
    except Exception as exc:
        print(f"Gemini API request failed: {exc}", file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
