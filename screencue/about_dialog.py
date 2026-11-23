"""About / Credits / Feedback dialog (quiet movie-night tone)."""
from __future__ import annotations

import webbrowser

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices, QFont, QPixmap
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from .app_update import current_version
from .app_version import APP_NAME
from .branding import BRAND_PRESET_INTROVRT, brand_mark, screencue_mark
from .lounge_links import (
    DISCORD_INVITE,
    FEEDBACK_ISSUES,
    GITHUB_ORG,
    PULL_REQUESTS,
    REPO,
    VRCHAT_GROUP,
    WEBSITE,
)

TMDB_ATTRIBUTION = (
    "This product uses the TMDB API but is not endorsed or certified by TMDB."
)


def _open(url: str) -> None:
    try:
        QDesktopServices.openUrl(QUrl(url))
    except Exception:
        webbrowser.open(url)


def _plain(text: str) -> QLabel:
    label = QLabel(text)
    label.setWordWrap(True)
    label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    return label


def _link_row(label: str, url: str) -> QWidget:
    row = QWidget()
    layout = QHBoxLayout(row)
    layout.setContentsMargins(0, 2, 0, 2)
    caption = QLabel(f"{label}:")
    caption.setStyleSheet("color: #888;")
    link = QLabel(f'<a href="{url}">{url.removeprefix("https://")}</a>')
    link.setOpenExternalLinks(False)
    link.linkActivated.connect(lambda _href, target=url: _open(target))
    layout.addWidget(caption)
    layout.addWidget(link, stretch=1)
    return row


def _section(title: str) -> QLabel:
    label = QLabel(title)
    font = QFont(label.font())
    font.setBold(True)
    label.setFont(font)
    return label


class AboutDialog(QDialog):
    def __init__(self, parent=None, *, embedded: bool = False, brand_preset: str | None = None):
        super().__init__(parent)
        self.setWindowTitle(f"About - {APP_NAME}")
        self.setModal(not embedded)
        if not embedded:
            self.resize(520, 560)

        from PySide6.QtWidgets import QFrame

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        body = QWidget()
        stack = QVBoxLayout(body)
        stack.setSpacing(8)
        stack.setContentsMargins(24 if embedded else 8, 20 if embedded else 8, 24 if embedded else 8, 8)

        try:
            mark_image = brand_mark(brand_preset) if brand_preset else screencue_mark()
            if brand_preset == BRAND_PRESET_INTROVRT:
                mark_image = brand_mark(BRAND_PRESET_INTROVRT)
            mark = QLabel()
            mark.setPixmap(
                QPixmap.fromImage(mark_image).scaled(
                    220, 90, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
                )
            )
            stack.addWidget(mark)
        except Exception:
            pass

        title = QLabel(APP_NAME)
        title_font = QFont(title.font())
        title_font.setPointSize(title_font.pointSize() + 4)
        title_font.setBold(True)
        title.setFont(title_font)
        stack.addWidget(title)
        stack.addWidget(_plain(f"Version {current_version()}"))
        stack.addWidget(
            _plain(
                "Unobtrusive Windows overlays for VR movie nights and Bigscreen hosts. "
                "Quiet branding on a timer - stay out of the way of the film. "
                "Not affiliated with Bigscreen, Inc."
            )
        )
        stack.addSpacing(8)
        stack.addWidget(_section("Credits"))
        stack.addWidget(
            _plain(
                "Created by the introVRt Lounge - movies, games, and VR hangouts "
                "with fellow introverts. Built so any host group can use their own brand."
            )
        )
        stack.addWidget(_link_row("Website", WEBSITE))
        stack.addWidget(_link_row("Discord", DISCORD_INVITE))
        stack.addWidget(_link_row("VRChat group", VRCHAT_GROUP))
        stack.addWidget(_link_row("GitHub org", GITHUB_ORG))
        stack.addSpacing(8)
        stack.addWidget(_section("Feedback"))
        stack.addWidget(
            _plain(
                "Bugs and ideas go to GitHub Issues. Pull requests are welcome - "
                "see CONTRIBUTING in the repo."
            )
        )
        stack.addWidget(_link_row("File feedback (Issues)", FEEDBACK_ISSUES))
        stack.addWidget(_link_row("Pull requests", PULL_REQUESTS))
        stack.addWidget(_link_row("Source repository", REPO))
        stack.addSpacing(8)
        stack.addWidget(_section("Attribution"))
        stack.addWidget(_plain(TMDB_ATTRIBUTION))
        stack.addWidget(
            _plain("TMDB: https://www.themoviedb.org - optional catalogue search only.")
        )
        stack.addSpacing(8)
        stack.addWidget(_plain("MIT License. Unofficial community tooling."))
        stack.addStretch(1)

        scroll.setWidget(body)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.addWidget(scroll)
        if not embedded:
            buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
            close = buttons.button(QDialogButtonBox.StandardButton.Close)
            close.clicked.connect(self.accept)
            root.addWidget(buttons)


def show_about(parent=None) -> None:
    brand = getattr(parent, "brand_preset", None) if parent is not None else None
    dialog = AboutDialog(parent, brand_preset=brand)
    dialog.exec()
