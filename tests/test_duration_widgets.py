"""Duration / interval QTimeEdit helpers."""
from __future__ import annotations

import unittest

from PySide6.QtWidgets import QApplication

import screencue.duration_widgets as dw


class DurationWidgetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_minutes_round_trip(self):
        self.assertEqual(dw.qtime_to_minutes(dw.minutes_to_qtime(125)), 125)

    def test_seconds_round_trip(self):
        self.assertEqual(dw.qtime_to_seconds(dw.seconds_to_qtime(95)), 95)

    def test_make_editors(self):
        hm = dw.make_hm_edit(45)
        self.assertEqual(dw.qtime_to_minutes(hm.time()), 45)
        ms = dw.make_ms_edit(20)
        self.assertEqual(dw.qtime_to_seconds(ms.time()), 20)


if __name__ == "__main__":
    unittest.main()
