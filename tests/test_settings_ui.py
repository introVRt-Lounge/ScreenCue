"""Contract tests for the Settings Tonight-hub redesign."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QComboBox,
    QGridLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QSystemTrayIcon,
    QToolButton,
)

from screencue.corner_map import CornerMap
from screencue.placement_preview import MODE_LOOP, MODE_SEQUENCE


class SettingsUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setQuitOnLastWindowClosed(False)

    def setUp(self):
        from screencue.app import Settings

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

    def test_plex_tray_action_hidden_until_configured(self):
        self.assertFalse(self.window.plex_tray_action.isVisible())
        self.window.plex_url_input.setText("http://192.168.1.10:32400")
        self.window.plex_token_input.setText("secret-token")
        self.window._save_plex_settings()
        self.assertTrue(self.window.plex_tray_action.isVisible())
        self.window.plex_tray_action.setChecked(True)
        self.assertTrue(self.window._plex_start_is_enabled())
        self.assertTrue(self.window.plex_start_enabled.isChecked())

    def test_tray_single_click_starts_after_debounce(self):
        self.window.tray_activated(QSystemTrayIcon.ActivationReason.Trigger)
        self.assertTrue(self.window._tray_click_timer.isActive())
        self.window._tray_click_timer.stop()
        self.window.tray_start_house_clock()
        self.assertEqual(self.window.timeline.state, "running")
        self.window.tray_start_house_clock()
        self.assertEqual(self.window.timeline.state, "running")

    def test_house_status_banner_and_tray_follow_clock_state(self):
        banner = self.window.house_status_banner
        self.assertIsInstance(banner, QLabel)
        self.assertIn("STOPPED", banner.text())
        self.assertIn("will not display popups", banner.text().lower())
        self.assertIn("STOPPED", self.window.tray.toolTip())
        self.assertIn("no popups", self.window.tray.toolTip().lower())

        self.window.start_timers()
        self.assertIn("RUNNING", banner.text())
        self.assertIn("will display popups", banner.text().lower())
        self.assertIn("RUNNING", self.window.tray.toolTip())
        self.assertIn("popups on", self.window.tray.toolTip().lower())

        self.window.pause_timers()
        self.assertIn("PAUSED", banner.text())
        self.assertIn("will not display popups", banner.text().lower())
        self.assertIn("PAUSED", self.window.tray.toolTip())

        self.window.reset_timers()
        self.assertIn("STOPPED", banner.text())
        self.assertIn("STOPPED", self.window.tray.toolTip())

    def test_tray_double_click_cancels_start_opens_settings(self):
        self.window.hide()
        self.window.tray_activated(QSystemTrayIcon.ActivationReason.Trigger)
        self.assertTrue(self.window._tray_click_timer.isActive())
        self.window.tray_activated(QSystemTrayIcon.ActivationReason.DoubleClick)
        self.assertFalse(self.window._tray_click_timer.isActive())
        self.assertTrue(self.window.isVisible())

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
        self.assertTrue(hasattr(widget, "plex_search_button"))
        self.assertTrue(hasattr(widget, "plex_now_button"))

    def test_config_has_optional_plex_fields(self):
        self.assertTrue(hasattr(self.window, "plex_url_input"))
        self.assertTrue(hasattr(self.window, "plex_token_input"))
        self.assertEqual(self.window.plex_config(), ("", ""))
        self.window.plex_url_input.setText("http://192.168.1.10:32400")
        self.window.plex_token_input.setText("secret-token")
        self.window._save_plex_settings()
        self.assertEqual(
            self.window.plex_config(),
            ("http://192.168.1.10:32400", "secret-token"),
        )
        self.assertTrue(hasattr(self.window, "plex_start_enabled"))
        self.assertFalse(self.window.plex_start_enabled.isChecked())
        self.assertTrue(hasattr(self.window, "plex_credits_logo_enabled"))
        self.assertTrue(self.window.plex_credits_logo_enabled.isChecked())

    def test_overlay_screen_picker_defaults_to_windows_primary(self):
        combo = self.window.overlay_screen_input
        self.assertIsInstance(combo, QComboBox)
        self.assertEqual(combo.currentData(), "primary")
        self.assertGreaterEqual(combo.count(), 2)
        combo.setCurrentIndex(1)
        self.assertEqual(
            str(self.window.preferences.value("appearance/overlay_screen")),
            str(combo.currentData()),
        )
        overlay = self.window.overlays[0]
        screen = overlay.target_screen()
        self.assertIsNotNone(screen)
        geo = overlay.target_geometry()
        self.assertEqual(geo, screen.geometry())

    def test_tonight_page_has_section_labels(self):
        texts = [
            label.text()
            for label in self.window.tonight_page.findChildren(QLabel)
            if label.objectName() == "SubsectionTitle"
        ]
        self.assertEqual(texts, ["House", "Lineup", "Announcement", "Run"])

    def test_announce_before_end_label_carries_meaning(self):
        """#74: Timing spinbox was too narrow; meaning lives on the form label."""
        spin = self.window.announce_before_end
        self.assertIsInstance(spin, QSpinBox)
        self.assertEqual(spin.suffix(), " min")
        self.assertEqual(spin.specialValueText(), "Off (use intervals)")
        labels = [label.text() for label in self.window.tonight_page.findChildren(QLabel)]
        self.assertIn("Minutes before first film ends", labels)
        self.assertTrue(
            any(
                "One-shot on Start" in label.text() and label.objectName() == "Muted"
                for label in self.window.tonight_page.findChildren(QLabel)
            )
        )

    def test_overlay_pages_have_section_labels(self):
        expected = ["Artwork", "Timing", "Appearance", "Corners", "Margins", "Motion"]
        for page in self.window.overlay_pages:
            texts = [
                label.text()
                for label in page.findChildren(QLabel)
                if label.objectName() == "SubsectionTitle"
            ]
            self.assertEqual(texts, expected)

    def test_overlay_corners_are_visual_screen_map(self):
        for index, checks in enumerate(self.window.corner_checks):
            self.assertEqual(
                set(checks),
                {"top left", "top right", "bottom left", "bottom right"},
            )
            host = checks["top left"].parentWidget()
            self.assertIsInstance(host, CornerMap)
            self.assertEqual(host.objectName(), "CornerMap")
            self.assertEqual(host.width(), host.height())
            grid = host.layout()
            self.assertIsInstance(grid, QGridLayout)
            # Corners of a 3x3: empty center stretch, tiles only at screen corners.
            self.assertIs(grid.itemAtPosition(0, 0).widget(), checks["top left"])
            self.assertIs(grid.itemAtPosition(0, 2).widget(), checks["top right"])
            self.assertIs(grid.itemAtPosition(2, 0).widget(), checks["bottom left"])
            self.assertIs(grid.itemAtPosition(2, 2).widget(), checks["bottom right"])
            self.assertIsNone(grid.itemAtPosition(0, 1))
            self.assertIsNone(grid.itemAtPosition(1, 1))
            for tile in checks.values():
                self.assertIsInstance(tile, QToolButton)
                self.assertEqual(tile.text(), "")
                self.assertTrue(tile.isCheckable())
            page = self.window.overlay_pages[index]
            for label in page.findChildren(QLabel):
                self.assertNotIn("rotate", label.text().lower())
                self.assertNotEqual(label.text().strip().lower(), "every")
                self.assertNotEqual(label.text().strip().lower(), "show for")
                self.assertNotIn("top left", label.text().lower())
            for box in page.findChildren(QCheckBox):
                self.assertNotIn("rotate", box.text().lower())
                self.assertNotIn("top left", box.text().lower())
                self.assertNotIn("bottom right", box.text().lower())

    def test_overlay_timing_uses_interval_and_on_screen(self):
        for index, interval in enumerate(self.window.interval_inputs):
            self.assertIn("interval", interval.accessibleName().lower())
            duration = self.window.duration_inputs[index]
            self.assertIn("duration", duration.accessibleName().lower())
        for page in self.window.overlay_pages:
            for label in page.findChildren(QLabel):
                text = label.text().strip().lower()
                self.assertNotEqual(text, "h")
                self.assertNotEqual(text, "v")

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

    def test_placement_preview_demonstrates_sequence_and_random(self):
        checks = self.window.corner_checks[0]
        for box in checks.values():
            box.setChecked(True)
        mode = self.window.placement_mode_inputs[0]
        mode.setCurrentText("Sequence")
        self.window._change_placement_policy(0)
        cues = self.window._preview_cues_for_overlay(0)
        self.assertEqual([c.anchor for c in cues], ["top left", "top right", "bottom left", "bottom right"])
        self.assertEqual(self.window.placement_previews[0]._mode, MODE_SEQUENCE)

        mode.setCurrentText("Random")
        self.window._change_placement_policy(0)
        random_cues = self.window._preview_cues_for_overlay(0)
        self.assertGreaterEqual(len(random_cues), 6)
        self.assertTrue(len({c.anchor for c in random_cues}) >= 2)
        self.assertEqual(self.window.placement_previews[0]._mode, MODE_SEQUENCE)

        mode.setCurrentText("Fixed")
        for name, box in checks.items():
            box.setChecked(name == "bottom left")
        self.window._change_placement_policy(0)
        fixed = self.window._preview_cues_for_overlay(0)
        self.assertEqual(len(fixed), 1)
        self.assertEqual(fixed[0].anchor, "bottom left")
        self.assertEqual(self.window.placement_previews[0]._mode, MODE_LOOP)


if __name__ == "__main__":
    unittest.main()
