"""Live placement preview: cinema house stage with overlay(s) on the glowing screen."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence

from PySide6.QtCore import QPoint, QRect, QSize, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QPixmap, QRadialGradient
from PySide6.QtWidgets import QFrame, QLabel, QSizePolicy, QVBoxLayout

ASSETS = Path(__file__).with_name("assets")
CINEMA_PLATE = ASSETS / "cinema-stage-plate.jpg"

# Calibrated against assets/cinema-stage-plate.jpg (1280x720) - glowing film rectangle.
SCREEN_NORM = (0.270, 0.155, 0.460, 0.385)  # left, top, width, height of plate
REFERENCE_SCREEN_WIDTH = 1920.0
# Real 220px on 1920 is ~11%; boost so the cue is readable on the mini film plane.
PREVIEW_SIZE_BOOST = 2.6


@dataclass(frozen=True)
class OverlayCue:
    pixmap: QPixmap
    anchor: str = "bottom left"
    horizontal: int = 6
    vertical: int = 6
    opacity: float = 1.0


def screen_rect_for_stage(stage: QRect) -> QRect:
    left, top, width, height = SCREEN_NORM
    return QRect(
        int(stage.left() + stage.width() * left),
        int(stage.top() + stage.height() * top),
        max(1, int(stage.width() * width)),
        max(1, int(stage.height() * height)),
    )


def overlay_top_left(
    screen: QRect,
    overlay: QSize,
    anchor: str,
    horizontal: int,
    vertical: int,
) -> QPoint:
    anchor = (anchor or "bottom left").lower()
    margin_x = max(0, min(horizontal, max(0, screen.width() - overlay.width())))
    margin_y = max(0, min(vertical, max(0, screen.height() - overlay.height())))
    if "right" in anchor:
        x = screen.right() - overlay.width() - margin_x + 1
    else:
        x = screen.left() + margin_x
    if "bottom" in anchor:
        y = screen.bottom() - overlay.height() - margin_y + 1
    else:
        y = screen.top() + margin_y
    return QPoint(x, y)


def _as_pixmap(image) -> QPixmap:
    if isinstance(image, QImage):
        return QPixmap.fromImage(image)
    if isinstance(image, QPixmap):
        return QPixmap(image)
    return QPixmap()


def _load_plate() -> QPixmap:
    if CINEMA_PLATE.exists():
        pix = QPixmap(str(CINEMA_PLATE))
        if not pix.isNull():
            return pix
    fallback = QPixmap(960, 540)
    painter = QPainter(fallback)
    painter.fillRect(fallback.rect(), QColor("#050608"))
    screen = screen_rect_for_stage(fallback.rect())
    glow = QRadialGradient(screen.center(), screen.width() * 0.7)
    glow.setColorAt(0.0, QColor(120, 150, 180, 90))
    glow.setColorAt(1.0, QColor(0, 0, 0, 0))
    painter.fillRect(fallback.rect(), glow)
    painter.fillRect(screen, QColor("#1a2430"))
    painter.setPen(QColor(200, 210, 220, 80))
    painter.drawRect(screen.adjusted(-2, -2, 2, 2))
    painter.end()
    return fallback


def _draw_cue(painter: QPainter, screen: QRect, cue: OverlayCue) -> None:
    if cue.pixmap.isNull() or screen.width() <= 8:
        return
    natural = cue.pixmap.width() / REFERENCE_SCREEN_WIDTH
    fraction = min(0.42, max(0.16, natural * PREVIEW_SIZE_BOOST))
    target_w = max(24, int(screen.width() * fraction))
    scaled = cue.pixmap.scaled(
        QSize(
            target_w,
            max(16, int(target_w * cue.pixmap.height() / max(1, cue.pixmap.width()))),
        ),
        Qt.AspectRatioMode.KeepAspectRatio,
        Qt.TransformationMode.SmoothTransformation,
    )
    scale = screen.width() / REFERENCE_SCREEN_WIDTH
    margin_x = max(2, int(cue.horizontal * scale * PREVIEW_SIZE_BOOST))
    margin_y = max(2, int(cue.vertical * scale * PREVIEW_SIZE_BOOST))
    pos = overlay_top_left(screen, scaled.size(), cue.anchor, margin_x, margin_y)
    opacity = max(0.0, min(1.0, float(cue.opacity)))
    painter.setOpacity(0.3 * opacity)
    painter.drawPixmap(pos + QPoint(1, 1), scaled)
    painter.setOpacity(opacity)
    painter.drawPixmap(pos, scaled)
    painter.setOpacity(1.0)


class PlacementPreview(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("PreviewFrame")
        self.setMinimumSize(360, 240)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        self.canvas = QLabel()
        self.canvas.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.canvas.setMinimumSize(320, 200)
        self.canvas.setScaledContents(False)
        layout.addWidget(self.canvas)
        self._plate = _load_plate()
        self._cues: list[OverlayCue] = []
        self.refresh()

    def set_overlay_image(self, image, anchor: str, horizontal: int, vertical: int, opacity: float = 1.0):
        """Single-cue convenience used by Logo / Announcement pages."""
        self.set_overlay_cues(
            [
                OverlayCue(
                    pixmap=_as_pixmap(image),
                    anchor=(anchor or "bottom left").lower(),
                    horizontal=max(0, int(horizontal)),
                    vertical=max(0, int(vertical)),
                    opacity=max(0.0, min(1.0, float(opacity))),
                )
            ]
        )

    def set_overlay_cues(self, cues: Sequence[OverlayCue] | Iterable[OverlayCue]):
        self._cues = [cue for cue in cues if cue is not None and not cue.pixmap.isNull()]
        self.refresh()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.refresh()

    def refresh(self):
        width = max(320, self.canvas.width() or 480)
        height = max(200, self.canvas.height() or 300)

        # Letterbox the plate. Cover-crop shifts SCREEN_NORM off the glowing
        # rectangle on tall canvases - lineup accuracy beats filling the frame.
        stage = QPixmap(width, height)
        stage.fill(QColor("#050608"))
        fitted = self._plate.scaled(
            QSize(width, height),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        ox = max(0, (width - fitted.width()) // 2)
        oy = max(0, (height - fitted.height()) // 2)

        painter = QPainter(stage)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.drawPixmap(ox, oy, fitted)

        plate_rect = QRect(ox, oy, fitted.width(), fitted.height())
        screen = screen_rect_for_stage(plate_rect)

        bloom = QRadialGradient(screen.center(), max(screen.width(), screen.height()) * 0.7)
        bloom.setColorAt(0.0, QColor(255, 240, 210, 45))
        bloom.setColorAt(0.5, QColor(120, 160, 200, 20))
        bloom.setColorAt(1.0, QColor(0, 0, 0, 0))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(bloom)
        painter.drawEllipse(screen.adjusted(-28, -20, 28, 36))

        # Whisper of contrast only - no gray "card" floating over the film.
        painter.fillRect(screen, QColor(6, 8, 12, 28))

        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QColor(220, 228, 240, 35))
        painter.drawRect(screen.adjusted(0, 0, -1, -1))

        if screen.width() > 8 and self._cues:
            painter.setClipRect(screen)
            for cue in self._cues:
                _draw_cue(painter, screen, cue)
            painter.setClipping(False)

        vignette = QRadialGradient(stage.rect().center(), max(width, height) * 0.75)
        vignette.setColorAt(0.6, QColor(0, 0, 0, 0))
        vignette.setColorAt(1.0, QColor(0, 0, 0, 90))
        path = QPainterPath()
        path.addRect(0.0, 0.0, float(width), float(height))
        painter.fillPath(path, vignette)

        painter.end()
        self.canvas.setPixmap(stage)
