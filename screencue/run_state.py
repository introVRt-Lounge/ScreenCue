"""House-clock run-state copy and tray badge painting.

Keep movie-screen overlays quiet: status lives in tray tooltip/icon and Settings.
"""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QIcon, QImage, QPainter, QPixmap

from .branding import paint_screencue_tile

STATE_STOPPED = "stopped"
STATE_RUNNING = "running"
STATE_PAUSED = "paused"

_DOT = {
    STATE_RUNNING: QColor("#2ecc71"),  # green - popups on
    STATE_PAUSED: QColor("#f0a500"),  # amber - held
    STATE_STOPPED: QColor("#8a9099"),  # grey - idle
}


def normalize_state(state: str | None) -> str:
    key = (state or STATE_STOPPED).strip().lower()
    if key in (STATE_RUNNING, STATE_PAUSED, STATE_STOPPED):
        return key
    return STATE_STOPPED


def status_label(state: str | None) -> str:
    return {
        STATE_RUNNING: "RUNNING",
        STATE_PAUSED: "PAUSED",
        STATE_STOPPED: "STOPPED",
    }[normalize_state(state)]


def popups_will_display(state: str | None) -> bool:
    return normalize_state(state) == STATE_RUNNING


def _film_clause(film_title: str | None, film_index: int | None, film_count: int | None) -> str:
    title = (film_title or "").strip()
    if not title:
        return ""
    if (
        film_index is not None
        and film_count is not None
        and film_count > 0
        and 0 <= int(film_index) < int(film_count)
    ):
        return f"{title} ({int(film_index) + 1}/{int(film_count)})"
    return title


def tooltip_text(
    state: str | None,
    *,
    film_title: str | None = None,
    film_index: int | None = None,
    film_count: int | None = None,
) -> str:
    label = status_label(state)
    popups = "popups on" if popups_will_display(state) else "no popups"
    parts = [f"ScreenCue - {label} ({popups})"]
    film = _film_clause(film_title, film_index, film_count)
    if film:
        parts.append(film)
    parts.append("Click to Start/Restart, double-click Settings")
    return "\n".join(parts)


def banner_text(
    state: str | None,
    *,
    film_title: str | None = None,
    film_index: int | None = None,
    film_count: int | None = None,
) -> str:
    label = status_label(state)
    if popups_will_display(state):
        line = f"{label} - will display popups"
    else:
        line = f"{label} - will not display popups"
    film = _film_clause(film_title, film_index, film_count)
    if film:
        return f"{line} - {film}"
    return line


def tray_status_icon(state: str | None) -> QIcon:
    """ScreenCue mark with a status dot for glanceable Running/Paused/Stopped."""
    key = normalize_state(state)
    color = _DOT[key]
    icon = QIcon()
    for size in (16, 20, 24, 32, 40, 48, 64):
        icon.addPixmap(_paint_tray_badge(size, color))
    return icon


def _paint_tray_badge(size: int, color: QColor) -> QPixmap:
    base = paint_screencue_tile(size)
    image = base.toImage().convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    ring = max(1.0, size * 0.06)
    dot = max(4.0, size * 0.38)
    rect_x = size - dot - ring
    rect_y = size - dot - ring
    painter.setPen(Qt.GlobalColor.white)
    from PySide6.QtGui import QPen

    pen = QPen(QColor("#ffffff"))
    pen.setWidthF(ring)
    painter.setPen(pen)
    painter.setBrush(color)
    painter.drawEllipse(rect_x, rect_y, dot, dot)
    painter.end()
    return QPixmap.fromImage(image)
