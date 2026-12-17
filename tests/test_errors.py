import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient
from openai import APIStatusError, APITimeoutError, _httpx
from streamlit.testing.v1 import AppTest

import ai
import api
import backend
import db


class AIErrorHandlingTests(unittest.TestCase):
    def run_ai_with_error(self, error, api_key):
        completion = Mock(side_effect=error)
        client = SimpleNamespace(
            chat=SimpleNamespace(
                completions=SimpleNamespace(create=completion),
            )
        )
        with patch.dict(os.environ, {"GEMINI_API_KEY": api_key}, clear=True):
            with patch("ai.load_dotenv"):
                with patch("ai.OpenAI", return_value=client):
                    return ai.generate_text("Check this suspicious message.")

    def test_missing_key_has_configuration_message(self):
        with patch.dict(os.environ, {}, clear=True):
            with patch("ai.load_dotenv"):
                with self.assertLogs("ai", level="ERROR") as captured:
                    with self.assertRaises(ai.MissingAPIKeyError) as error:
                        ai.generate_text("Check this suspicious message.")

        self.assertIn("Configure GEMINI_API_KEY", str(error.exception))
        self.assertIn("API key is not configured", "\n".join(captured.output))

    def test_invalid_key_message_and_log_do_not_expose_key(self):
        secret = "test-key-must-not-appear"
        request = _httpx.Request("GET", "https://example.invalid")
        response = _httpx.Response(401, request=request)
        provider_error = APIStatusError(
            f"Rejected credential {secret}",
            response=response,
            body={"credential": secret},
        )

        with self.assertLogs("ai", level="ERROR") as captured:
            with self.assertRaises(ai.InvalidAPIKeyError) as error:
                self.run_ai_with_error(provider_error, secret)

        self.assertIn("Verify GEMINI_API_KEY", str(error.exception))
        self.assertNotIn(secret, str(error.exception))
        self.assertNotIn(secret, "\n".join(captured.output))

    def test_timeout_has_distinct_retry_message_without_logging_key(self):
        secret = "timeout-key-must-not-appear"
        timeout = APITimeoutError(
            request=_httpx.Request("GET", "https://example.invalid")
        )

        with self.assertLogs("ai", level="WARNING") as captured:
            with self.assertRaises(ai.AIRequestTimeoutError) as error:
                self.run_ai_with_error(timeout, secret)

        self.assertIn("timed out", str(error.exception))
        self.assertIn("retry", str(error.exception).lower())
        self.assertNotIn(secret, "\n".join(captured.output))

    def test_rate_limit_has_retry_message(self):
        response = _httpx.Response(
            429,
            request=_httpx.Request("GET", "https://example.invalid"),
        )
        provider_error = APIStatusError(
            "Rate limit exceeded",
            response=response,
            body={"error": "rate limit"},
        )

        with self.assertRaises(ai.AIRequestBusyError) as error:
            self.run_ai_with_error(provider_error, "test-only-key")

        self.assertIn("rate-limited", str(error.exception))
        self.assertIn("retry", str(error.exception).lower())


class DatabaseErrorHandlingTests(unittest.TestCase):
    def test_locked_database_returns_safe_retry_error(self):
        secret = "database-error-must-not-appear"
        with patch.object(
            db,
            "create_session",
            side_effect=sqlite3.OperationalError(f"database is locked {secret}"),
        ):
            with self.assertLogs("backend", level="WARNING") as captured:
                with self.assertRaises(backend.DatabaseBusyError) as error:
                    backend.create_chat_session()

        self.assertIn("busy", str(error.exception).lower())
        self.assertIn("retry", str(error.exception).lower())
        self.assertNotIn(secret, str(error.exception))
        self.assertNotIn(secret, "\n".join(captured.output))

    def test_database_failure_returns_safe_unavailable_error(self):
        secret = "database-error-must-not-appear"
        with patch.object(
            db,
            "create_session",
            side_effect=sqlite3.OperationalError(f"file is corrupt {secret}"),
        ):
            with self.assertLogs("backend", level="ERROR") as captured:
                with self.assertRaises(backend.DatabaseUnavailableError) as error:
                    backend.create_chat_session()

        self.assertIn("unavailable", str(error.exception).lower())
        self.assertNotIn(secret, "\n".join(captured.output))


class APIErrorHandlingTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(api.app)

    def test_missing_key_and_timeout_have_distinct_502_details(self):
        with patch.object(
            backend,
            "check_message",
            side_effect=ai.MissingAPIKeyError(
                "Gemini API key is missing. Configure GEMINI_API_KEY in .env and restart."
            ),
        ):
            missing_key = self.client.post("/api/check", json={"text": "Suspicious"})

        with patch.object(
            backend,
            "check_message",
            side_effect=ai.AIRequestTimeoutError(
                "The Gemini request timed out. Please retry in a moment."
            ),
        ):
            timed_out = self.client.post("/api/check", json={"text": "Suspicious"})

        self.assertEqual(missing_key.status_code, 502)
        self.assertEqual(timed_out.status_code, 502)
        self.assertIn("Configure GEMINI_API_KEY", missing_key.json()["detail"])
        self.assertIn("timed out", timed_out.json()["detail"])
        self.assertNotEqual(missing_key.json()["detail"], timed_out.json()["detail"])


class StreamlitErrorHandlingTests(unittest.TestCase):
    def test_missing_key_and_timeout_have_distinct_ui_messages(self):
        project_path = Path(__file__).resolve().parents[1]
        errors = (
            (
                ai.MissingAPIKeyError(
                    "Gemini API key is missing. Configure GEMINI_API_KEY in .env and restart."
                ),
                "Configure GEMINI_API_KEY",
            ),
            (
                ai.AIRequestTimeoutError(
                    "The Gemini request timed out. Please retry in a moment."
                ),
                "timed out",
            ),
        )

        with tempfile.TemporaryDirectory() as directory:
            with patch.object(db, "DB_PATH", Path(directory) / "app.sqlite3"):
                for error, expected_message in errors:
                    with self.subTest(expected_message=expected_message):
                        with patch.object(
                            backend,
                            "check_message",
                            side_effect=error,
                        ):
                            app = AppTest.from_file(str(project_path / "app.py")).run()
                            app.text_area[0].set_value("Check this suspicious message.")
                            app.button[1].click().run()

                        self.assertEqual(len(app.error), 1)
                        self.assertIn(expected_message, app.error[0].value)


if __name__ == "__main__":
    unittest.main(verbosity=2)
