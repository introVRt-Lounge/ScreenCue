"""Theme preference + resolve contracts."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from PySide6.QtWidgets import QApplication

import screencue.ui_theme as theme


class UiThemeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_normalize_defaults_to_system(self):
        self.assertEqual(theme.normalize_theme_preference(""), theme.THEME_SYSTEM)
        self.assertEqual(theme.normalize_theme_preference("AUTO"), theme.THEME_SYSTEM)
        self.assertEqual(theme.normalize_theme_preference("Dark"), theme.THEME_DARK)
        self.assertEqual(theme.normalize_theme_preference("light"), theme.THEME_LIGHT)

    def test_resolve_system_is_light_or_dark(self):
        resolved = theme.resolve_effective_theme(theme.THEME_SYSTEM)
        self.assertIn(resolved, (theme.THEME_LIGHT, theme.THEME_DARK))

    def test_resolve_explicit_modes(self):
        self.assertEqual(theme.resolve_effective_theme(theme.THEME_LIGHT), theme.THEME_LIGHT)
        self.assertEqual(theme.resolve_effective_theme(theme.THEME_DARK), theme.THEME_DARK)

    def test_settings_persists_theme_cycle(self):
        from screencue.app import Settings

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "settings.ini"
            window = Settings(self.app, path)
            window.tick_timer.stop()
            self.assertEqual(window.theme_preference, theme.THEME_SYSTEM)
            self.assertEqual(window.theme_toggle.text(), "System")
            window.cycle_theme()
            self.assertEqual(window.theme_preference, theme.THEME_LIGHT)
            self.assertEqual(window.theme_toggle.text(), "Light")
            window.cleanup()

            again = Settings(self.app, path)
            again.tick_timer.stop()
            self.assertEqual(again.theme_preference, theme.THEME_LIGHT)
            again.cycle_theme()
            self.assertEqual(again.theme_preference, theme.THEME_DARK)
            again.cycle_theme()
            self.assertEqual(again.theme_preference, theme.THEME_SYSTEM)
            again.cleanup()


if __name__ == "__main__":
    unittest.main()
