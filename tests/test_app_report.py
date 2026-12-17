import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

import backend
import db


class SafetyReportTests(unittest.TestCase):
    def test_report_shows_risk_warnings_and_retrieved_source_labels(self):
        project_path = Path(__file__).resolve().parents[1]
        reply = (
            "Risk: High\n"
            "Warning signs:\n"
            "- Urgent payment request\n"
            "- Prize claim\n"
            "Recommended action: Do not pay or click the link."
        )

        with tempfile.TemporaryDirectory() as directory:
            with patch.object(db, "DB_PATH", Path(directory) / "app.sqlite3"):
                session_id = backend.create_chat_session()
                db.save_messages(
                    session_id,
                    [
                        ("user", "What should I do if a message asks for my OTP?"),
                        ("assistant", reply),
                    ],
                )
                with patch.object(
                    backend,
                    "create_chat_session",
                    return_value=session_id,
                ):
                    with patch("streamlit.badge") as badge:
                        app = AppTest.from_file(str(project_path / "app.py")).run()

        self.assertIn("Risk level: **High**", app.error[0].value)
        markdown = [element.value for element in app.markdown]
        self.assertIn("**Warning signs**", markdown)
        self.assertIn("**Recommended action**", markdown)
        captions = [element.value for element in app.caption]
        self.assertIn("Retrieved sources", captions)
        self.assertTrue(
            any("hostel_cybersecurity_faq.md" in caption for caption in captions)
        )
        badge.assert_any_call("Urgent payment request", color="orange")
        badge.assert_any_call("Prize claim", color="orange")


if __name__ == "__main__":
    unittest.main(verbosity=2)
