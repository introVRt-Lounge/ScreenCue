"""House-clock run-state copy and tray badge contracts."""
from __future__ import annotations

import unittest

from screencue.run_state import (
    STATE_PAUSED,
    STATE_RUNNING,
    STATE_STOPPED,
    banner_text,
    popups_will_display,
    status_label,
    tooltip_text,
)


class RunStateCopyTests(unittest.TestCase):
    def test_status_labels(self):
        self.assertEqual(status_label(STATE_RUNNING), "RUNNING")
        self.assertEqual(status_label(STATE_PAUSED), "PAUSED")
        self.assertEqual(status_label(STATE_STOPPED), "STOPPED")
        self.assertEqual(status_label("weird"), "STOPPED")

    def test_popups_only_when_running(self):
        self.assertTrue(popups_will_display(STATE_RUNNING))
        self.assertFalse(popups_will_display(STATE_PAUSED))
        self.assertFalse(popups_will_display(STATE_STOPPED))

    def test_tooltip_states_popups_clearly(self):
        running = tooltip_text(STATE_RUNNING)
        self.assertIn("RUNNING", running)
        self.assertIn("popups on", running.lower())
        paused = tooltip_text(STATE_PAUSED)
        self.assertIn("PAUSED", paused)
        self.assertIn("no popups", paused.lower())
        stopped = tooltip_text(STATE_STOPPED)
        self.assertIn("STOPPED", stopped)
        self.assertIn("no popups", stopped.lower())

    def test_tooltip_includes_film_when_known(self):
        tip = tooltip_text(STATE_RUNNING, film_title="The Time Machine", film_index=0, film_count=2)
        self.assertIn("The Time Machine", tip)
        self.assertIn("1/2", tip)

    def test_banner_mentions_popups(self):
        banner = banner_text(STATE_RUNNING, film_title="In Time")
        self.assertIn("RUNNING", banner)
        self.assertIn("will display popups", banner.lower())
        self.assertIn("In Time", banner)
        paused = banner_text(STATE_PAUSED)
        self.assertIn("will not display popups", paused.lower())


if __name__ == "__main__":
    unittest.main()
