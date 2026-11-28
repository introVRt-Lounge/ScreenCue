"""What's New dialog should render Markdown, not dump raw markup."""
from __future__ import annotations

import unittest

from PySide6.QtWidgets import QApplication, QTextBrowser

from screencue.app_update import ReleaseNotes
from screencue.whats_new_dialog import WhatsNewDialog, apply_release_notes_body


class WhatsNewDialogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setQuitOnLastWindowClosed(False)

    def test_apply_release_notes_renders_markdown(self):
        browser = QTextBrowser()
        apply_release_notes_body(
            browser,
            "## ScreenCue v0.8.0\n\nChanges since `v0.7.0`:\n\n"
            "- feat: example\n\nInstall: download **ScreenCue-win-Setup.exe**.\n",
        )
        plain = browser.toPlainText()
        self.assertNotIn("## ", plain)
        self.assertNotIn("**ScreenCue", plain)
        self.assertIn("ScreenCue v0.8.0", plain)
        self.assertIn("ScreenCue-win-Setup.exe", plain)
        self.assertIn("v0.7.0", plain)

    def test_dialog_body_is_markdown_browser(self):
        notes = ReleaseNotes(
            tag="v0.8.0",
            title="ScreenCue v0.8.0",
            body="## Heading\n\n**bold** and `code`",
            html_url="https://example.test/r",
            matched_exact_tag=True,
        )
        dialog = WhatsNewDialog(notes)
        try:
            self.assertIsInstance(dialog.body, QTextBrowser)
            plain = dialog.body.toPlainText()
            self.assertNotIn("## ", plain)
            self.assertNotIn("**bold**", plain)
            self.assertIn("bold", plain)
            self.assertIn("code", plain)
        finally:
            dialog.deleteLater()


if __name__ == "__main__":
    unittest.main()
