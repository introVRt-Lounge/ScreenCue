"""QTimeEdit helpers for intervals (H:mm) and short durations (m:ss)."""
from __future__ import annotations

from PySide6.QtCore import QTime
from PySide6.QtWidgets import QTimeEdit


def make_hm_edit(total_minutes: int = 0, maximum_hours: int = 23) -> QTimeEdit:
    edit = QTimeEdit()
    edit.setDisplayFormat("H:mm")
    edit.setTimeRange(QTime(0, 0), QTime(maximum_hours, 59))
    edit.setTime(minutes_to_qtime(total_minutes))
    edit.setButtonSymbols(QTimeEdit.ButtonSymbols.UpDownArrows)
    return edit


def make_ms_edit(total_seconds: int = 0) -> QTimeEdit:
    """Minutes:seconds for overlay on-screen duration (up to 59:59)."""
    edit = QTimeEdit()
    edit.setDisplayFormat("m:ss")
    edit.setTimeRange(QTime(0, 0, 1), QTime(0, 59, 59))
    edit.setTime(seconds_to_qtime(total_seconds))
    edit.setButtonSymbols(QTimeEdit.ButtonSymbols.UpDownArrows)
    return edit


def minutes_to_qtime(total_minutes: int) -> QTime:
    hours, minutes = divmod(max(0, int(total_minutes)), 60)
    return QTime(min(23, hours), minutes)


def qtime_to_minutes(time: QTime) -> int:
    if not time.isValid():
        return 0
    return time.hour() * 60 + time.minute()


def seconds_to_qtime(total_seconds: int) -> QTime:
    total = max(1, int(total_seconds))
    minutes, seconds = divmod(total, 60)
    if minutes > 59:
        minutes, seconds = 59, 59
    return QTime(0, minutes, seconds)


def qtime_to_seconds(time: QTime) -> int:
    if not time.isValid():
        return 1
    return max(1, time.minute() * 60 + time.second())
