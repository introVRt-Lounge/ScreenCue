"""Credits-hold URL pulse timing contracts."""
from __future__ import annotations

import unittest

from screencue.url_pulse import DEFAULT_INTERVAL_S, DEFAULT_PULSE_S, pulse_intensity


class UrlPulseTests(unittest.TestCase):
    def test_defaults(self):
        self.assertEqual(DEFAULT_INTERVAL_S, 30.0)
        self.assertGreaterEqual(DEFAULT_PULSE_S, 1.0)
        self.assertLessEqual(DEFAULT_PULSE_S, 2.0)

    def test_quiet_between_pulses(self):
        self.assertEqual(pulse_intensity(0.0), 0.0)
        self.assertEqual(pulse_intensity(5.0), 0.0)
        self.assertEqual(pulse_intensity(29.0), 0.0)

    def test_pulse_window_every_interval(self):
        # First pulse starts at t=0 of the hold? Operator asked every 30s during credits.
        # Fire at 0, 30, 60... so the URL highlights immediately when credits begin, then again.
        self.assertGreater(pulse_intensity(0.1), 0.0)
        self.assertGreater(pulse_intensity(0.6), pulse_intensity(0.1))
        mid = DEFAULT_PULSE_S / 2
        self.assertAlmostEqual(pulse_intensity(mid), 1.0, places=2)
        self.assertEqual(pulse_intensity(DEFAULT_PULSE_S + 0.05), 0.0)
        self.assertGreater(pulse_intensity(30.1), 0.0)
        self.assertEqual(pulse_intensity(35.0), 0.0)


if __name__ == "__main__":
    unittest.main()
