"""First-run onboarding and neutral brand defaults."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from PySide6.QtCore import QSettings
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication

from screencue.branding import (
    BRAND_PRESET_INTROVRT,
    BRAND_PRESET_SCREENCUE,
    brand_mark,
    screencue_mark,
    wordmark,
)
from screencue.first_run_wizard import mark_onboarding_complete, needs_first_run


class FirstRunTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setQuitOnLastWindowClosed(False)

    def test_screencue_mark_differs_from_lounge_wordmark(self):
        neutral = screencue_mark()
        lounge = wordmark()
        self.assertFalse(neutral.isNull())
        self.assertNotEqual(neutral.cacheKey(), lounge.cacheKey())
        self.assertNotEqual(
            (neutral.width(), neutral.height()),
            (lounge.width(), lounge.height()),
        )

    def test_brand_mark_presets(self):
        self.assertEqual(
            brand_mark(BRAND_PRESET_INTROVRT).size(),
            wordmark().size(),
        )
        self.assertEqual(
            brand_mark(BRAND_PRESET_SCREENCUE).size(),
            screencue_mark().size(),
        )

    def test_needs_first_run_fresh_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "settings.ini"
            prefs = QSettings(str(path), QSettings.Format.IniFormat)
            self.assertTrue(needs_first_run(prefs, settings_file=path))

    def test_needs_first_run_legacy_skips(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "settings.ini"
            path.write_text("[content]\nurl=tiny.cc/introVRt\n", encoding="utf-8")
            prefs = QSettings(str(path), QSettings.Format.IniFormat)
            self.assertFalse(needs_first_run(prefs, settings_file=path))
            self.assertEqual(str(prefs.value("onboarding/completed")).lower(), "true")

    def test_fresh_settings_pending_first_run_and_neutral_defaults(self):
        from screencue.app import Settings

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "settings.ini"
            window = Settings(self.app, path)
            window.tick_timer.stop()
            try:
                self.assertTrue(window._pending_first_run)
                self.assertEqual(window.url_input.text(), "")
                self.assertEqual(window.brand_preset, BRAND_PRESET_SCREENCUE)
            finally:
                window.cleanup()

    def test_legacy_settings_skip_wizard_keep_lounge_preset(self):
        from screencue.app import Settings

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "settings.ini"
            path.write_text(
                "[content]\nurl=tiny.cc/introVRt\n[overlay1]\ninterval_minutes=15\n",
                encoding="utf-8",
            )
            window = Settings(self.app, path)
            window.tick_timer.stop()
            try:
                self.assertFalse(window._pending_first_run)
                self.assertEqual(window.brand_preset, BRAND_PRESET_INTROVRT)
                self.assertEqual(window.url_input.text(), "tiny.cc/introVRt")
            finally:
                window.cleanup()

    def test_apply_first_run_writes_url_and_preset(self):
        from screencue.app import Settings

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "settings.ini"
            window = Settings(self.app, path)
            window.tick_timer.stop()
            try:
                window.url_input.setText("discord.gg/example-hosts")
                window.brand_preset = BRAND_PRESET_SCREENCUE
                window.preferences.setValue("content/url", "discord.gg/example-hosts")
                window.preferences.setValue("content/brand_preset", BRAND_PRESET_SCREENCUE)
                mark_onboarding_complete(window.preferences)
                window.update_content()
                self.assertEqual(window.url_input.text(), "discord.gg/example-hosts")
                self.assertEqual(window.brand_preset, BRAND_PRESET_SCREENCUE)
                self.assertEqual(
                    str(window.preferences.value("onboarding/completed")).lower(),
                    "true",
                )
            finally:
                window.cleanup()


if __name__ == "__main__":
    unittest.main()
