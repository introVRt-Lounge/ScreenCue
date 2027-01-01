"""Local lineup HTTP API contracts."""
from __future__ import annotations

import json
import time
import unittest
import urllib.error
import urllib.request

from screencue.lineup import MovieEntry, TonightLineup
from screencue.lineup_api import LineupApiServer


class LineupApiTests(unittest.TestCase):
    def setUp(self):
        self.night = TonightLineup.from_movies([MovieEntry("Alpha", runtime_minutes=90)])
        self.server = LineupApiServer(
            get_lineup=lambda: self.night,
            set_lineup=self._set,
            host="127.0.0.1",
            port=18765,
        )
        self.server.start()
        time.sleep(0.05)

    def tearDown(self):
        self.server.stop()

    def _set(self, night: TonightLineup):
        self.night = night

    def _json(self, method: str, path: str, payload: dict | None = None):
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            self.server.base_url + path,
            data=data,
            method=method,
            headers={"Content-Type": "application/json"} if data else {},
        )
        with urllib.request.urlopen(request, timeout=2) as response:
            return json.loads(response.read().decode("utf-8"))

    def test_health_and_get_lineup(self):
        health = self._json("GET", "/v1/health")
        self.assertTrue(health["ok"])
        lineup = self._json("GET", "/v1/lineup")
        self.assertEqual(lineup["movies"][0]["title"], "Alpha")

    def test_put_replaces_lineup(self):
        body = {
            "movies": [{"title": "Beta", "runtime_minutes": 100, "source": "api"}],
            "announce_before_end_minutes": 8,
            "heading": "UP NEXT",
        }
        updated = self._json("PUT", "/v1/lineup", body)
        self.assertEqual(updated["movies"][0]["title"], "Beta")
        self.assertEqual(self.night.movies[0].source, "api")
        self.assertEqual(self.night.announce_before_end_minutes, 8)

    def test_put_round_trips_activity_entry(self):
        body = {
            "movies": [
                {"title": "Beta", "runtime_minutes": 100, "source": "manual"},
                {"kind": "activity", "title": "VRChat games", "runtime_minutes": 45},
            ],
            "announce_before_end_minutes": 8,
            "heading": "UP NEXT",
        }
        updated = self._json("PUT", "/v1/lineup", body)
        self.assertEqual(updated["movies"][1]["kind"], "activity")
        self.assertEqual(updated["movies"][1]["title"], "VRChat games")
        fetched = self._json("GET", "/v1/lineup")
        self.assertEqual(fetched["movies"][1]["kind"], "activity")
        self.assertEqual(self.night.movies[1].title, "VRChat games")

    def test_plex_webhook_endpoint(self):
        seen = []

        def on_hook(payload):
            seen.append(payload)

        self.server.stop()
        self.server = LineupApiServer(
            get_lineup=lambda: self.night,
            set_lineup=self._set,
            host="127.0.0.1",
            port=18766,
            on_plex_webhook=on_hook,
        )
        self.server.start()
        time.sleep(0.05)
        payload = {"event": "media.play", "Metadata": {"type": "movie", "title": "Iron Man"}}
        result = self._json("POST", "/v1/plex/webhook", payload)
        self.assertTrue(result["ok"])
        self.assertTrue(result["start"])
        self.assertEqual(seen[0]["event"], "media.play")


if __name__ == "__main__":
    unittest.main()
