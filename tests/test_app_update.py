"""Unit tests for release-note parsing and tag helpers (no GUI / no network)."""
from __future__ import annotations

import io
import json
import unittest
import urllib.error
from email.message import Message

import screencue.app_update as app_update


class _FakeResponse:
    def __init__(self, payload: dict, status: int = 200):
        self._raw = json.dumps(payload).encode("utf-8")
        self.status = status
        self.headers = Message()

    def read(self):
        return self._raw

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class AppUpdateTests(unittest.TestCase):
    def test_normalize_tag_adds_v_prefix(self):
        self.assertEqual(app_update.normalize_tag("0.1.1"), "v0.1.1")
        self.assertEqual(app_update.normalize_tag("v0.2.0"), "v0.2.0")

    def test_parse_release_payload_defaults(self):
        notes = app_update.parse_release_payload(
            {"tag_name": "v0.1.1", "html_url": "https://example.test/r"},
            "v0.1.1",
        )
        self.assertEqual(notes.title, "v0.1.1")
        self.assertTrue(notes.body.startswith("(No release notes"))
        self.assertTrue(notes.matched_exact_tag)
        self.assertEqual(notes.html_url, "https://example.test/r")

    def test_fetch_release_notes_exact_hit(self):
        payload = {
            "tag_name": "v0.1.1",
            "name": "ScreenCue 0.1.1",
            "body": "Quiet movie-night overlay.",
            "html_url": "https://github.com/introVRt-Lounge/ScreenCue/releases/tag/v0.1.1",
        }

        def opener(request, timeout=12):
            self.assertIn("/tags/v0.1.1", request.full_url)
            return _FakeResponse(payload)

        notes = app_update.fetch_release_notes("0.1.1", opener=opener)
        self.assertTrue(notes.matched_exact_tag)
        self.assertEqual(notes.title, "ScreenCue 0.1.1")
        self.assertIn("Quiet", notes.body)

    def test_fetch_release_notes_falls_back_to_latest_on_404(self):
        latest = {
            "tag_name": "v0.2.0",
            "name": "ScreenCue 0.2.0",
            "body": "Newer notes",
            "html_url": "https://example.test/latest",
        }

        def opener(request, timeout=12):
            if "/tags/" in request.full_url:
                raise urllib.error.HTTPError(
                    request.full_url, 404, "Not Found", hdrs=Message(), fp=io.BytesIO()
                )
            return _FakeResponse(latest)

        notes = app_update.fetch_release_notes("0.1.1", opener=opener)
        self.assertFalse(notes.matched_exact_tag)
        self.assertEqual(notes.tag, "v0.2.0")
        self.assertEqual(notes.body, "Newer notes")

    def test_fetch_release_notes_offline(self):
        def opener(request, timeout=12):
            raise urllib.error.URLError("offline")

        notes = app_update.fetch_release_notes("0.1.1", opener=opener)
        self.assertFalse(notes.matched_exact_tag)
        self.assertIn("network", notes.body.lower())


if __name__ == "__main__":
    unittest.main()
