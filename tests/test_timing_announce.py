"""Announce-before-end schedule contracts."""
from __future__ import annotations

import unittest

from screencue.timing import Timeline


class TimingAnnounceTests(unittest.TestCase):
    def test_one_shot_announce_queues_near_end(self):
        timeline = Timeline(intervals=(900.0, 2700.0), durations=(15.0, 20.0))
        timeline.movie_title = "Next Film"
        timeline.configure_announce_before_end(runtime_minutes=100, before_end_minutes=10)
        timeline.start()
        # Just before the shot
        timeline.advance(0.0)
        timeline.elapsed = 89 * 60
        timeline.advance(timeline.last or 0.0)
        self.assertFalse(timeline.announce_fired)
        # Cross the threshold
        now = (timeline.last or 0.0) + 120.0
        timeline.advance(now)
        self.assertTrue(timeline.announce_fired)
        self.assertTrue(
            (timeline.active and timeline.active.index == 1)
            or 1 in timeline.queue
        )

    def test_recurring_announce_when_not_configured(self):
        timeline = Timeline(intervals=(60.0, 30.0), durations=(5.0, 5.0))
        timeline.movie_title = "Solo"
        timeline.configure_announce_before_end(None, None)
        timeline.start()
        timeline.advance(0.0)
        timeline.advance((timeline.last or 0.0) + 35.0)
        self.assertTrue(1 in timeline.queue or (timeline.active and timeline.active.index == 1))


if __name__ == "__main__":
    unittest.main()
