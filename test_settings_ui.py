"""Contract tests for the Settings Tonight-hub redesign."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from PySide6.QtWidgets import QAbstractItemView, QApplication, QLabel, QPushButton


class SettingsUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setQuitOnLastWindowClosed(False)

    def setUp(self):
        from app import Settings

        self._tmp = tempfile.TemporaryDirectory()
        self.window = Settings(self.app, Path(self._tmp.name) / "settings.ini")
        self.window.tick_timer.stop()

    def tearDown(self):
        self.window.cleanup()
        self._tmp.cleanup()

    def test_window_title_uses_ascii_hyphen(self):
        self.assertEqual(self.window.windowTitle(), "ScreenCue - Settings")

    def test_nav_has_tonight_logo_announcement_about(self):
        labels = [self.window.nav.item(i).text() for i in range(self.window.nav.count())]
        self.assertEqual(labels, ["Tonight", "Logo", "Announcement", "Config", "About"])

    def test_tonight_hub_has_transport_above_fold(self):
        self.assertTrue(self.window.start_button.isVisibleTo(self.window.tonight_page))
        self.assertTrue(self.window.pause_button.isVisibleTo(self.window.tonight_page))
        self.assertTrue(self.window.reset_button.isVisibleTo(self.window.tonight_page))
        self.assertTrue(self.window.test_both_button.isVisibleTo(self.window.tonight_page))
        self.assertTrue(self.window.status_strip.isVisibleTo(self.window))
        self.assertTrue(hasattr(self.window, "tonight_preview"))
        self.assertIsNotNone(self.window.tonight_preview.canvas.pixmap())
        self.assertFalse(self.window.tonight_preview.canvas.pixmap().isNull())

    def test_settings_has_no_quit_button(self):
        quit_buttons = [
            button
            for button in self.window.findChildren(QPushButton)
            if button.text().strip().lower() == "quit"
        ]
        self.assertEqual(quit_buttons, [])

    def test_tray_quit_remains_last_action(self):
        actions = self.window.tray.contextMenu().actions()
        self.assertEqual(actions[-1].text(), "Quit")

    def test_placement_previews_exist(self):
        self.assertTrue(hasattr(self.window, "placement_previews"))
        self.assertEqual(len(self.window.placement_previews), 2)

    def test_tonight_has_lineup_widget(self):
        self.assertTrue(hasattr(self.window, "lineup_widget"))
        widget = self.window.lineup_widget
        widget._add_blank()
        widget.title_edit.setText("Test Film")
        widget._apply_editor()
        self.window.update_content()
        self.assertEqual(self.window.timeline.movie_title, "Test Film")
        self.assertEqual(widget.list.dragDropMode(), QAbstractItemView.DragDropMode.InternalMove)

    def test_tonight_page_has_section_labels(self):
        texts = [
            label.text()
            for label in self.window.tonight_page.findChildren(QLabel)
            if label.objectName() == "SubsectionTitle"
        ]
        self.assertEqual(texts, ["House", "Lineup", "Announcement", "Run"])

    def test_preview_column_narrower_than_controls(self):
        """Cinema preview must leave the majority of width to the right-hand form."""
        tonight_layout = self.window.tonight_page.layout()
        self.assertLess(tonight_layout.stretch(0), tonight_layout.stretch(1))
        self.assertGreaterEqual(tonight_layout.stretch(1), tonight_layout.stretch(0) + 1)

        for preview in self.window.placement_previews:
            layout = preview.parent().layout()
            self.assertLess(layout.stretch(0), layout.stretch(1))
            self.assertGreaterEqual(layout.stretch(1), layout.stretch(0) + 1)

    def test_theme_toggle_defaults_to_system(self):
        self.assertEqual(self.window.theme_preference, "system")
        self.assertEqual(self.window.theme_toggle.text(), "System")
        self.assertTrue(self.window.theme_toggle.isVisibleTo(self.window))


if __name__ == "__main__":
    unittest.main()
