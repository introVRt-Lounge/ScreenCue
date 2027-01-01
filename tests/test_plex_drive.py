"""Plex-full drive: match lineup slots and derive clock from sessions."""
from __future__ import annotations

import unittest

from screencue.lineup import ActivityEntry, MovieEntry
from screencue.plex_drive import (
    DriveDecision,
    apply_drive_to_state,
    match_lineup_session,
    normalize_title,
)


def _movie(**kwargs) -> MovieEntry:
    defaults = dict(title="Film", year=None, runtime_minutes=100, plex_rating_key=None, source="manual")
    defaults.update(kwargs)
    return MovieEntry(**defaults)


def _session(**kwargs) -> dict:
    defaults = dict(
        session_key="s1",
        rating_key="100",
        title="Film",
        year=2020,
        view_offset_ms=600_000,
        duration_ms=6_000_000,
        player_state="playing",
        entry=_movie(title="Film", year=2020, plex_rating_key=100),
    )
    defaults.update(kwargs)
    return defaults


class PlexDriveTests(unittest.TestCase):
    def test_normalize_title_collapses_noise(self):
        self.assertEqual(normalize_title("  The Time Machine "), "the time machine")
        self.assertEqual(normalize_title("In Time (Extended)"), "in time extended")

    def test_match_prefers_rating_key(self):
        lineup = [
            _movie(title="A", plex_rating_key=1),
            _movie(title="B", plex_rating_key=2),
        ]
        rows = [_session(rating_key="2", title="Wrong Title", year=1999, entry=_movie(title="Wrong", plex_rating_key=2))]
        self.assertEqual(match_lineup_session(lineup, rows), 1)

    def test_match_falls_back_to_title_year(self):
        lineup = [
            _movie(title="The Time Machine", year=2002),
            _movie(title="In Time", year=2011),
        ]
        rows = [
            _session(
                rating_key="999",
                title="In Time",
                year=2011,
                entry=_movie(title="In Time", year=2011, plex_rating_key=999),
            )
        ]
        self.assertEqual(match_lineup_session(lineup, rows), 1)

    def test_match_prefers_playing_over_paused(self):
        lineup = [_movie(title="A", plex_rating_key=1), _movie(title="B", plex_rating_key=2)]
        rows = [
            _session(session_key="p", rating_key="1", player_state="paused", entry=_movie(title="A", plex_rating_key=1)),
            _session(session_key="q", rating_key="2", player_state="playing", entry=_movie(title="B", plex_rating_key=2)),
        ]
        self.assertEqual(match_lineup_session(lineup, rows), 1)

    def test_no_match_returns_none(self):
        lineup = [_movie(title="A", year=2000)]
        rows = [_session(title="Z", year=1999, rating_key="9", entry=_movie(title="Z", year=1999))]
        self.assertIsNone(match_lineup_session(lineup, rows))

    def test_drive_decision_from_playing_session(self):
        lineup = [_movie(title="A", plex_rating_key=10, runtime_minutes=90)]
        rows = [
            _session(
                rating_key="10",
                view_offset_ms=1_800_000,
                player_state="playing",
                entry=_movie(title="A", plex_rating_key=10),
            )
        ]
        decision = apply_drive_to_state(
            lineup,
            rows,
            clock_state="stopped",
            manual_pause_override=False,
        )
        self.assertIsInstance(decision, DriveDecision)
        self.assertEqual(decision.film_index, 0)
        self.assertEqual(decision.elapsed_seconds, 1800.0)
        self.assertEqual(decision.desired_state, "running")
        self.assertTrue(decision.should_autostart)

    def test_drive_pauses_with_plex_unless_manual_override(self):
        lineup = [_movie(title="A", plex_rating_key=10)]
        rows = [
            _session(
                rating_key="10",
                view_offset_ms=1000,
                player_state="paused",
                entry=_movie(title="A", plex_rating_key=10),
            )
        ]
        paused = apply_drive_to_state(lineup, rows, clock_state="running", manual_pause_override=False)
        self.assertEqual(paused.desired_state, "paused")
        overridden = apply_drive_to_state(lineup, rows, clock_state="paused", manual_pause_override=True)
        self.assertEqual(overridden.desired_state, "paused")
        # Manual override while Plex is playing: stay paused.
        rows[0]["player_state"] = "playing"
        held = apply_drive_to_state(lineup, rows, clock_state="paused", manual_pause_override=True)
        self.assertEqual(held.desired_state, "paused")

    def test_activity_entry_never_matched_even_by_coincidental_title(self):
        lineup = [
            _movie(title="A", plex_rating_key=10, runtime_minutes=90),
            ActivityEntry(title="VRChat games", runtime_minutes=45),
        ]
        rows = [
            _session(
                rating_key=None,
                title="VRChat games",
                year=None,
                entry=ActivityEntry(title="VRChat games"),
            )
        ]
        self.assertIsNone(match_lineup_session(lineup, rows))

    def test_announcement_shows_trailing_activity_title(self):
        lineup = [
            _movie(title="A", plex_rating_key=10, runtime_minutes=90),
            ActivityEntry(title="VRChat games", runtime_minutes=45),
        ]
        rows = [
            _session(
                rating_key="10",
                view_offset_ms=1_800_000,
                player_state="playing",
                entry=_movie(title="A", plex_rating_key=10),
            )
        ]
        decision = apply_drive_to_state(lineup, rows, clock_state="stopped", manual_pause_override=False)
        self.assertEqual(decision.film_index, 0)
        self.assertEqual(decision.announcement_title, "VRChat games")

    def test_up_next_title_is_next_film(self):
        lineup = [
            _movie(title="First", plex_rating_key=1),
            _movie(title="Second", plex_rating_key=2),
        ]
        rows = [_session(rating_key="1", entry=_movie(title="First", plex_rating_key=1))]
        decision = apply_drive_to_state(lineup, rows, clock_state="running", manual_pause_override=False)
        self.assertEqual(decision.announcement_title, "Second")


if __name__ == "__main__":
    unittest.main()
