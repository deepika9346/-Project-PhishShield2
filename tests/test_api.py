import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

import api
import backend
import db


class BookmarkApiTests(unittest.TestCase):
    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()
        self.db_path_patch = patch.object(
            db,
            "DB_PATH",
            Path(self.temp_directory.name) / "bookmarks.sqlite3",
        )
        self.db_path_patch.start()
        self.addCleanup(self.db_path_patch.stop)
        self.addCleanup(self.temp_directory.cleanup)
        self.client = TestClient(api.app)

    def test_create_bookmark_and_list_it(self):
        response = self.client.post(
            "/api/bookmarks",
            json={
                "link_text": "https://example.invalid/prize",
                "note": "fake prize sample",
            },
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            response.json(),
            {"saved": True, "bookmark_id": 1},
        )

        response = self.client.get("/api/bookmarks")
        self.assertEqual(response.status_code, 200)
        bookmarks = response.json()["bookmarks"]
        self.assertEqual(len(bookmarks), 1)
        self.assertEqual(
            {key: bookmarks[0][key] for key in ("id", "link_text", "note")},
            {
                "id": 1,
                "link_text": "https://example.invalid/prize",
                "note": "fake prize sample",
            },
        )
        self.assertIn("created_at", bookmarks[0])

    def test_invalid_bookmark_payloads_return_422(self):
        payloads = (
            {"link_text": " "},
            {"link_text": "x" * 2001},
            {"link_text": "valid", "note": "n" * 501},
            {"note": "missing link"},
            {"link_text": "valid", "unexpected": True},
        )
        for payload in payloads:
            with self.subTest(payload=payload):
                response = self.client.post("/api/bookmarks", json=payload)
                self.assertEqual(response.status_code, 422)

    def test_database_errors_return_503(self):
        with patch.object(
            backend,
            "get_saved_bookmarks",
            side_effect=sqlite3.OperationalError("database unavailable"),
        ):
            response = self.client.get("/api/bookmarks")

        self.assertEqual(response.status_code, 503)


if __name__ == "__main__":
    unittest.main(verbosity=2)
