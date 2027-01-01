"""Tonight movie lineup model contracts."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import screencue.lineup as ln


class LineupTests(unittest.TestCase):
    def test_movie_entry_round_trip(self):
        movie = ln.MovieEntry(
            title="Freaky Friday",
            year=2003,
            runtime_minutes=97,
            tmdb_id=10330,
            plex_rating_key=217346,
            source="plex",
        )
        raw = movie.to_dict()
        restored = ln.MovieEntry.from_dict(raw)
        self.assertEqual(restored.title, "Freaky Friday")
        self.assertEqual(restored.year, 2003)
        self.assertEqual(restored.runtime_minutes, 97)
        self.assertEqual(restored.tmdb_id, 10330)
        self.assertEqual(restored.plex_rating_key, 217346)
        self.assertEqual(restored.source, "plex")

    def test_activity_entry_round_trip(self):
        activity = ln.ActivityEntry(title="VRChat games", runtime_minutes=45, source="manual")
        raw = activity.to_dict()
        self.assertEqual(raw["kind"], "activity")
        restored = ln.ActivityEntry.from_dict(raw)
        self.assertEqual(restored.title, "VRChat games")
        self.assertEqual(restored.runtime_minutes, 45)
        self.assertEqual(restored.source, "manual")

    def test_lineup_from_dict_dispatches_mixed_entries(self):
        raw = {
            "movies": [
                {"kind": "movie", "title": "Freaky Friday", "year": 2003},
                {"kind": "activity", "title": "VRChat games", "runtime_minutes": 45},
                {"title": "Legacy Movie"},  # no "kind" -> defaults to movie
            ]
        }
        night = ln.TonightLineup.from_dict(raw)
        self.assertIsInstance(night.movies[0], ln.MovieEntry)
        self.assertIsInstance(night.movies[1], ln.ActivityEntry)
        self.assertIsInstance(night.movies[2], ln.MovieEntry)

    def test_announcement_title_surfaces_activity(self):
        night = ln.TonightLineup.from_movies(
            [
                ln.MovieEntry("First", runtime_minutes=100),
                ln.ActivityEntry("VRChat games", runtime_minutes=45),
            ]
        )
        self.assertEqual(night.announcement_title(), "VRChat games")

    def test_first_runtime_minutes_with_leading_activity(self):
        with_runtime = ln.TonightLineup.from_movies([ln.ActivityEntry("Warmup", runtime_minutes=20)])
        self.assertEqual(with_runtime.first_runtime_minutes(), 20)
        without_runtime = ln.TonightLineup.from_movies([ln.ActivityEntry("Warmup")])
        self.assertIsNone(without_runtime.first_runtime_minutes())

    def test_lineup_reorder_and_announcement_title(self):
        night = ln.TonightLineup.from_movies(
            [
                ln.MovieEntry("First", runtime_minutes=100),
                ln.MovieEntry("Second", runtime_minutes=110),
            ]
        )
        self.assertEqual(night.announcement_title(), "Second")
        night.move(1, 0)
        self.assertEqual(night.movies[0].title, "Second")
        self.assertEqual(night.announcement_title(), "First")

    def test_first_runtime_and_logo_appearances(self):
        night = ln.TonightLineup.from_movies(
            [ln.MovieEntry("First", runtime_minutes=90)]
        )
        self.assertEqual(night.first_runtime_minutes(), 90)
        # 90 min movie, logo every 15 min → floor(90/15)=6 appearances if Start aligns.
        self.assertEqual(ln.estimate_logo_appearances(90, interval_minutes=15), 6)

    def test_announce_at_elapsed_minutes(self):
        # 97 min film, announce 10 min before end → at elapsed 87.
        self.assertEqual(ln.announce_at_elapsed_minutes(97, before_end=10), 87)
        self.assertIsNone(ln.announce_at_elapsed_minutes(None, before_end=10))
        self.assertIsNone(ln.announce_at_elapsed_minutes(5, before_end=10))

    def test_persist_and_migrate_legacy_title(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "lineup.json"
            night = ln.TonightLineup.migrate_legacy_title("Old Single Title")
            night.save(path)
            loaded = ln.TonightLineup.load(path)
            self.assertEqual(len(loaded.movies), 1)
            self.assertEqual(loaded.movies[0].title, "Old Single Title")
            self.assertEqual(loaded.movies[0].source, "manual")

    def test_duration_minutes_helpers(self):
        self.assertEqual(ln.minutes_to_hm(125), (2, 5))
        self.assertEqual(ln.hm_to_minutes(2, 5), 125)
        self.assertEqual(ln.format_runtime(97), "1:37")


if __name__ == "__main__":
    unittest.main()
