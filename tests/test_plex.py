"""Plex client contracts (mocked HTTP)."""
from __future__ import annotations

import unittest
from unittest import mock

import screencue.plex as plex


class PlexTests(unittest.TestCase):
    def test_normalize_and_ms(self):
        self.assertEqual(plex.normalize_base_url("192.168.1.10:32400"), "http://192.168.1.10:32400")
        self.assertEqual(plex.normalize_base_url("https://plex.example/"), "https://plex.example")
        self.assertEqual(plex.ms_to_minutes(7_561_717), 126)
        self.assertIsNone(plex.ms_to_minutes(0))
        self.assertFalse(plex.configured("", "tok"))
        self.assertTrue(plex.configured("http://x:32400", "tok"))

    def test_search_movies_filters_movie_hub(self):
        payload = {
            "MediaContainer": {
                "Hub": [
                    {
                        "type": "movie",
                        "Metadata": [
                            {
                                "type": "movie",
                                "ratingKey": "217346",
                                "title": "Iron Man",
                                "year": 2008,
                                "duration": 7561717,
                            }
                        ],
                    },
                    {
                        "type": "track",
                        "Metadata": [{"type": "track", "ratingKey": "1", "title": "Song", "duration": 1000}],
                    },
                ]
            }
        }
        with mock.patch("screencue.plex._get_json", return_value=payload) as get_json:
            hits = plex.search_movies("http://plex:32400", "token", "Iron")
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["title"], "Iron Man")
        self.assertEqual(hits[0]["runtime_minutes"], 126)
        self.assertEqual(get_json.call_args.args[2], "/hubs/search")

    def test_movie_to_entry_and_now_playing(self):
        meta = {
            "MediaContainer": {
                "Metadata": [
                    {
                        "type": "movie",
                        "ratingKey": "99",
                        "title": "Freaky Friday",
                        "year": 2003,
                        "duration": 5_820_000,
                    }
                ]
            }
        }
        with mock.patch("screencue.plex._get_json", return_value=meta):
            entry = plex.movie_to_entry("http://plex:32400", "token", 99)
        self.assertEqual(entry.title, "Freaky Friday")
        self.assertEqual(entry.year, 2003)
        self.assertEqual(entry.runtime_minutes, 97)
        self.assertEqual(entry.plex_rating_key, 99)
        self.assertEqual(entry.source, "plex")

        sessions = {
            "MediaContainer": {
                "Metadata": [
                    {
                        "type": "movie",
                        "ratingKey": "99",
                        "title": "Freaky Friday",
                        "year": 2003,
                        "duration": 5_820_000,
                    },
                    {"type": "track", "ratingKey": "2", "title": "Noise", "duration": 1000},
                ]
            }
        }
        with mock.patch("screencue.plex._get_json", return_value=sessions):
            playing = plex.now_playing("http://plex:32400", "token")
        self.assertEqual(len(playing), 1)
        self.assertEqual(playing[0].title, "Freaky Friday")

    def test_blank_query_returns_empty(self):
        self.assertEqual(plex.search_movies("http://x", "t", "  "), [])

    def test_parse_markers_and_end_credits_window(self):
        markers = plex.parse_markers(
            {
                "MediaContainer": {
                    "Metadata": [
                        {
                            "Marker": [
                                {
                                    "type": "intro",
                                    "startTimeOffset": 1000,
                                    "endTimeOffset": 5000,
                                },
                                {
                                    "type": "credits",
                                    "startTimeOffset": 7_000_000,
                                    "endTimeOffset": 7_100_000,
                                },
                                {
                                    "type": "credits",
                                    "final": True,
                                    "startTimeOffset": 7_800_000,
                                    "endTimeOffset": 8_200_000,
                                },
                            ]
                        }
                    ]
                }
            }
        )
        self.assertEqual(len(markers), 3)
        window = plex.end_credits_window(markers)
        self.assertEqual(window, (7_800_000, 8_200_000))
        self.assertTrue(plex.view_offset_in_end_credits(7_900_000, markers))
        self.assertFalse(plex.view_offset_in_end_credits(7_050_000, markers))
        self.assertFalse(plex.view_offset_in_end_credits(1000, markers))

    def test_end_credits_falls_back_to_last_credits_marker(self):
        markers = [
            {"type": "credits", "start_ms": 1_000_000, "end_ms": 1_100_000, "final": False},
            {"type": "credits", "start_ms": 1_500_000, "end_ms": 1_800_000, "final": False},
        ]
        self.assertEqual(plex.end_credits_window(markers), (1_500_000, 1_800_000))

    def test_active_movie_sessions_include_view_offset(self):
        sessions = {
            "MediaContainer": {
                "Metadata": [
                    {
                        "type": "movie",
                        "ratingKey": "99",
                        "sessionKey": "s1",
                        "title": "In Time",
                        "year": 2011,
                        "duration": 6_540_000,
                        "viewOffset": 6_000_000,
                    }
                ]
            }
        }
        with mock.patch("screencue.plex._get_json", return_value=sessions):
            rows = plex.active_movie_sessions("http://plex:32400", "token")
        self.assertEqual(rows[0]["view_offset_ms"], 6_000_000)
        self.assertEqual(rows[0]["rating_key"], "99")
        self.assertEqual(rows[0]["duration_ms"], 6_540_000)
        self.assertEqual(rows[0]["player_state"], "playing")
        self.assertEqual(rows[0]["year"], 2011)

    def test_credits_markers_fetch(self):
        payload = {
            "MediaContainer": {
                "Metadata": [
                    {
                        "Marker": [
                            {
                                "type": "credits",
                                "final": "1",
                                "startTimeOffset": 100,
                                "endTimeOffset": 200,
                            }
                        ]
                    }
                ]
            }
        }
        with mock.patch("screencue.plex._get_json", return_value=payload) as get_json:
            markers = plex.credits_markers("http://plex:32400", "token", 42)
        self.assertEqual(markers[0]["start_ms"], 100)
        self.assertTrue(markers[0]["final"])
        self.assertEqual(get_json.call_args.args[2], "/library/metadata/42")
        self.assertEqual(get_json.call_args.args[3].get("includeMarkers"), "1")

    def test_webhook_start_and_multipart_parse(self):
        self.assertTrue(
            plex.webhook_requests_start(
                {"event": "media.play", "Metadata": {"type": "movie", "title": "X"}}
            )
        )
        self.assertFalse(
            plex.webhook_requests_start(
                {"event": "media.play", "Metadata": {"type": "track", "title": "Y"}}
            )
        )
        self.assertFalse(plex.webhook_requests_start({"event": "media.pause", "Metadata": {"type": "movie"}}))

        boundary = "----Bound"
        body = (
            f"--{boundary}\r\n"
            'Content-Disposition: form-data; name="payload"\r\n'
            "Content-Type: application/json\r\n\r\n"
            '{"event":"media.play","Metadata":{"type":"movie","title":"Iron Man"}}\r\n'
            f"--{boundary}--\r\n"
        ).encode("utf-8")
        parsed = plex.parse_webhook_body(f"multipart/form-data; boundary={boundary}", body)
        self.assertEqual(parsed["event"], "media.play")
        self.assertTrue(plex.webhook_requests_start(parsed))


if __name__ == "__main__":
    unittest.main()
