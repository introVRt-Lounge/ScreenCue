"""TMDB client contracts (mocked HTTP)."""
from __future__ import annotations

import json
import unittest
from unittest import mock

import screencue.tmdb as tmdb


class TmdbTests(unittest.TestCase):
    def test_search_movies_parses_results(self):
        payload = {
            "results": [
                {
                    "id": 11,
                    "title": "Star Wars",
                    "release_date": "1977-05-25",
                    "overview": "A long time ago",
                }
            ]
        }
        with mock.patch("screencue.tmdb._get_json", return_value=payload) as get_json:
            hits = tmdb.search_movies("fake-key", "Star Wars")
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["id"], 11)
        self.assertEqual(hits[0]["title"], "Star Wars")
        self.assertEqual(hits[0]["year"], 1977)
        get_json.assert_called_once()

    def test_movie_details_builds_entry(self):
        payload = {
            "id": 11,
            "title": "Star Wars",
            "release_date": "1977-05-25",
            "runtime": 121,
        }
        with mock.patch("screencue.tmdb._get_json", return_value=payload):
            entry = tmdb.movie_to_entry("fake-key", 11)
        self.assertEqual(entry.title, "Star Wars")
        self.assertEqual(entry.year, 1977)
        self.assertEqual(entry.runtime_minutes, 121)
        self.assertEqual(entry.tmdb_id, 11)
        self.assertEqual(entry.source, "tmdb")

    def test_blank_query_returns_empty(self):
        self.assertEqual(tmdb.search_movies("key", "  "), [])


if __name__ == "__main__":
    unittest.main()
