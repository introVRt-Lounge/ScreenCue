"""First-run onboarding and neutral brand defaults."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from PySide6.QtCore import QSettings
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication, QWizard

from screencue.branding import (
    BRAND_PRESET_INTROVRT,
    BRAND_PRESET_SCREENCUE,
    SCREENCUE_MARK_PATH,
    brand_mark,
    load_screencue_tile,
    screencue_mark,
    wordmark,
)
from screencue.custom_images import ImageError
from screencue.first_run_wizard import (
    FirstRunWizard,
    apply_first_run_to_settings,
    fetch_logo_from_url,
    mark_onboarding_complete,
    needs_first_run,
)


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

    def test_app_icon_tile_matches_readme_mark_file(self):
        self.assertTrue(SCREENCUE_MARK_PATH.is_file(), "assets/screencue-mark.png missing")
        from screencue.app import app_icon

        icon = app_icon()
        self.assertFalse(icon.isNull())
        tile = load_screencue_tile(64)
        self.assertFalse(tile.isNull())
        self.assertEqual(tile.width(), 64)
        self.assertEqual(tile.height(), 64)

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

    def test_fetch_logo_from_url_rejects_non_http(self):
        with self.assertRaises(ImageError):
            fetch_logo_from_url("file:///C:/secret.png")
        with self.assertRaises(ImageError):
            fetch_logo_from_url("not-a-url")

    def test_fetch_logo_from_url_writes_valid_png(self):
        image = QImage(32, 32, QImage.Format.Format_ARGB32)
        image.fill(0xFF112233)
        with tempfile.TemporaryDirectory() as folder:
            raw = Path(folder) / "src.png"
            self.assertTrue(image.save(str(raw), "PNG"))
            payload = raw.read_bytes()

            class _Resp:
                headers = mock.Mock()
                headers.get_content_type = mock.Mock(return_value="image/png")

                def read(self, _n):
                    return payload

                def __enter__(self):
                    return self

                def __exit__(self, *_args):
                    return False

            with mock.patch(
                "screencue.first_run_wizard.urllib.request.urlopen",
                return_value=_Resp(),
            ):
                dest = Path(folder) / "out"
                path = fetch_logo_from_url("https://example.com/logo.png", dest_dir=dest)
            self.assertTrue(path.is_file())
            loaded = QImage(str(path))
            self.assertFalse(loaded.isNull())

    def test_ready_page_next_id_branches_on_advanced(self):
        wizard = FirstRunWizard()
        wizard.ready.advanced_check.setChecked(False)
        self.assertEqual(wizard.ready.nextId(), -1)
        self.assertTrue(wizard.ready.isFinalPage())
        wizard.ready.advanced_check.setChecked(True)
        self.assertEqual(wizard.ready.nextId(), wizard.id_tmdb)
        self.assertFalse(wizard.ready.isFinalPage())
        self.assertEqual(wizard.tmdb.nextId(), wizard.id_plex)
        self.assertEqual(wizard.plex.nextId(), -1)
        wizard.deleteLater()

    def test_welcome_page_has_mark_and_tip_cards(self):
        from PySide6.QtWidgets import QFrame, QLabel

        wizard = FirstRunWizard()
        try:
            tip_names = {frame.objectName() for frame in wizard.welcome.findChildren(QFrame)}
            self.assertIn("TipCard", tip_names)
            self.assertIn("TipCardMagenta", tip_names)
            heroes = [
                label
                for label in wizard.welcome.findChildren(QLabel)
                if label.objectName() == "HeroTitle"
            ]
            self.assertEqual(len(heroes), 1)
            self.assertEqual(heroes[0].text(), "ScreenCue")
            logo = wizard.pixmap(QWizard.WizardPixmap.LogoPixmap)
            self.assertFalse(logo.isNull())
        finally:
            wizard.deleteLater()

    def test_brand_page_choices_are_selectable_cards(self):
        from PySide6.QtWidgets import QFrame, QLabel

        wizard = FirstRunWizard()
        try:
            hints = [
                label
                for label in wizard.brand.findChildren(QLabel)
                if label.objectName() == "ChoiceHint"
            ]
            self.assertEqual(len(hints), 1)
            self.assertIn("CHOOSE ONE", hints[0].text())
            cards = [
                frame
                for frame in wizard.brand.findChildren(QFrame)
                if frame.objectName() == "ChoiceCard"
            ]
            self.assertEqual(len(cards), 4)
            self.assertTrue(wizard.brand.radio_screencue.isChecked())
            self.assertEqual(cards[0].property("selected"), "true")
            wizard.brand.radio_upload.setChecked(True)
            # isVisible() is false until ancestors are shown; isHidden tracks setVisible.
            self.assertFalse(wizard.brand.upload_panel.isHidden())
            self.assertTrue(wizard.brand.url_panel.isHidden())
            wizard.brand.radio_url.setChecked(True)
            self.assertFalse(wizard.brand.url_panel.isHidden())
            self.assertTrue(wizard.brand.upload_panel.isHidden())
        finally:
            wizard.deleteLater()

    def test_ready_advanced_flips_finish_to_next_and_continues(self):
        """Regression #77: Advanced must refresh Next/Finish, not just nextId()."""
        wizard = FirstRunWizard()
        try:
            wizard.restart()
            wizard.show()
            self.app.processEvents()
            wizard.house.url_edit.setText("discord.gg/test-house")
            self.app.processEvents()
            # Welcome → House → Brand → Ready (next() is void in Qt/PySide)
            for _ in range(3):
                before = wizard.currentId()
                wizard.next()
                self.app.processEvents()
                self.assertNotEqual(
                    wizard.currentId(),
                    before,
                    f"stuck before Ready at id={before}",
                )
            self.assertEqual(wizard.currentId(), wizard.id_ready)

            next_btn = wizard.button(QWizard.WizardButton.NextButton)
            finish_btn = wizard.button(QWizard.WizardButton.FinishButton)
            self.assertTrue(finish_btn.isVisible())
            self.assertFalse(next_btn.isVisible())

            wizard.ready.advanced_check.setChecked(True)
            self.app.processEvents()
            self.assertFalse(wizard.ready.isFinalPage())
            self.assertTrue(next_btn.isVisible())
            self.assertFalse(finish_btn.isVisible())

            wizard.next()
            self.app.processEvents()
            self.assertEqual(wizard.currentId(), wizard.id_tmdb)
            wizard.next()
            self.app.processEvents()
            self.assertEqual(wizard.currentId(), wizard.id_plex)
            self.assertTrue(wizard.button(QWizard.WizardButton.FinishButton).isVisible())
        finally:
            wizard.close()
            wizard.deleteLater()
            self.app.processEvents()

    def test_apply_first_run_advanced_writes_integrations(self):
        from screencue.app import Settings

        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "settings.ini"
            window = Settings(self.app, path)
            window.tick_timer.stop()
            try:
                wizard = FirstRunWizard(window)
                wizard.house.url_edit.setText("discord.gg/hosts")
                wizard.ready.advanced_check.setChecked(True)
                wizard.tmdb.key_edit.setText("tmdb-test-key")
                wizard.plex.url_edit.setText("http://192.168.1.5:32400")
                wizard.plex.token_edit.setText("plex-token")
                wizard.plex.start_enabled.setChecked(True)
                apply_first_run_to_settings(window, wizard)
                self.assertEqual(window.url_input.text(), "discord.gg/hosts")
                self.assertEqual(window.tmdb_api_key(), "tmdb-test-key")
                self.assertEqual(
                    window.plex_config(),
                    ("http://192.168.1.5:32400", "plex-token"),
                )
                self.assertTrue(window._plex_start_is_enabled())
                self.assertTrue(window.plex_tray_action.isVisible())
                wizard.deleteLater()
            finally:
                window.cleanup()


if __name__ == "__main__":
    unittest.main()
