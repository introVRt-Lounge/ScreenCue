"""What's New dialog backed by GitHub release notes."""
from __future__ import annotations

import webbrowser

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices, QFont
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
)

from .app_update import ReleaseNotes
from .app_version import APP_NAME


def _open(url: str) -> None:
    try:
        QDesktopServices.openUrl(QUrl(url))
    except Exception:
        webbrowser.open(url)


class WhatsNewDialog(QDialog):
    def __init__(self, notes: ReleaseNotes, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"What's New - {APP_NAME}")
        self.setModal(True)
        self.resize(560, 480)

        title_text = (
            notes.title
            if notes.matched_exact_tag
            else f"{notes.title} (showing latest; no notes for exact tag)"
        )
        title = QLabel(title_text)
        font = QFont(title.font())
        font.setBold(True)
        title.setFont(font)
        title.setWordWrap(True)

        body = QTextEdit()
        body.setReadOnly(True)
        body.setPlainText(notes.body)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.button(QDialogButtonBox.StandardButton.Close).clicked.connect(self.accept)
        if notes.html_url:
            open_btn = QPushButton("Open on GitHub")
            open_btn.clicked.connect(lambda: _open(notes.html_url))
            row = QHBoxLayout()
            row.addWidget(open_btn)
            row.addStretch(1)
            row.addWidget(buttons)
            footer = row
        else:
            footer = buttons

        root = QVBoxLayout(self)
        root.addWidget(title)
        root.addWidget(body, stretch=1)
        if isinstance(footer, QHBoxLayout):
            root.addLayout(footer)
        else:
            root.addWidget(footer)


def show_whats_new(notes: ReleaseNotes, parent=None) -> None:
    dialog = WhatsNewDialog(notes, parent)
    dialog.exec()
