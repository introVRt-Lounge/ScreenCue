"""Live placement preview: cinema house stage with animated overlay cues."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence

from PySide6.QtCore import QPoint, QPointF, QRect, QRectF, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QPixmap, QRadialGradient
from PySide6.QtWidgets import QFrame, QLabel, QSizePolicy, QVBoxLayout

from .animations import animation_frame, entrance_span

ASSETS = Path(__file__).resolve().parents[1] / "assets"
CINEMA_PLATE = ASSETS / "cinema-stage-plate.jpg"

# Calibrated against assets/cinema-stage-plate.jpg (1280x720) - glowing film aperture.
# Luminance edges of the hallway content: L~382 T~140 R~861 B~408 on the 1280x720 plate.
SCREEN_NORM = (0.298, 0.194, 0.374, 0.372)  # left, top, width, height of full plate
REFERENCE_SCREEN_WIDTH = 1920.0
PREVIEW_SIZE_BOOST = 2.6
PREVIEW_HOLD = 2.4
PREVIEW_GAP = 0.7
PREVIEW_LOOP_GAP = 1.1
MODE_LOOP = "loop"
MODE_SEQUENCE = "sequence"


@dataclass(frozen=True)
class OverlayCue:
    pixmap: QPixmap
    anchor: str = "bottom left"
    horizontal: int = 6
    vertical: int = 6
    opacity: float = 1.0
    animation_style: str = "None"
    overlay_index: int = 0
    heading_split: float | None = None  # fraction of height for announcement heading


def screen_rect_for_stage(stage: QRect) -> QRect:
    left, top, width, height = SCREEN_NORM
    return QRect(
        int(stage.left() + stage.width() * left),
        int(stage.top() + stage.height() * top),
        max(1, int(stage.width() * width)),
        max(1, int(stage.height() * height)),
    )


def fit_plate_to_stage(plate: QSize, stage: QSize) -> tuple[QRect, QRect]:
    """Cover-fit the plate into the stage (crop overflow). Returns (dest, source).

    dest is where the scaled plate is drawn (may extend outside stage).
    source is the plate-pixel rect that lands inside the stage after the cover crop.
    """
    if plate.width() <= 0 or plate.height() <= 0 or stage.width() <= 0 or stage.height() <= 0:
        return QRect(0, 0, max(1, stage.width()), max(1, stage.height())), QRect()
    scale = max(stage.width() / plate.width(), stage.height() / plate.height())
    fitted = QSize(max(1, int(round(plate.width() * scale))), max(1, int(round(plate.height() * scale))))
    ox = (stage.width() - fitted.width()) // 2
    oy = (stage.height() - fitted.height()) // 2
    dest = QRect(ox, oy, fitted.width(), fitted.height())
    # Visible window mapped back onto the plate.
    vis = QRect(0, 0, stage.width(), stage.height()).intersected(dest)
    if vis.isEmpty():
        return dest, QRect()
    sx = int(round((vis.left() - ox) / scale))
    sy = int(round((vis.top() - oy) / scale))
    sw = max(1, int(round(vis.width() / scale)))
    sh = max(1, int(round(vis.height() / scale)))
    source = QRect(sx, sy, sw, sh).intersected(QRect(0, 0, plate.width(), plate.height()))
    return dest, source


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


def cue_duration(cue: OverlayCue) -> float:
    return PREVIEW_HOLD + 2 * entrance_span(cue.overlay_index, cue.animation_style or "None")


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


def _scale_cue(cue: OverlayCue, screen: QRect) -> tuple[QPixmap, QPoint, float]:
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
    motion_scale = max(0.35, screen.width() / 420.0)
    return scaled, pos, motion_scale


def _draw_animated_cue(painter: QPainter, screen: QRect, cue: OverlayCue, age: float, duration: float) -> None:
    if cue.pixmap.isNull() or screen.width() <= 8:
        return
    scaled, pos, motion_scale = _scale_cue(cue, screen)
    style = cue.animation_style or "None"
    frame = animation_frame(cue.overlay_index, style, age, duration)
    base_opacity = max(0.0, min(1.0, float(cue.opacity)))

    if cue.overlay_index == 0 or not cue.heading_split:
        ox = pos.x() + frame.heading_offset[0] * motion_scale
        oy = pos.y() + frame.heading_offset[1] * motion_scale
        painter.setOpacity(base_opacity * frame.heading)
        painter.drawPixmap(QPointF(ox, oy), scaled)
        painter.setOpacity(1.0)
        return

    split = max(1, min(scaled.height() - 1, int(round(scaled.height() * cue.heading_split))))
    segments = (
        (0, split, frame.heading, frame.heading_offset),
        (split, scaled.height() - split, frame.body, frame.body_offset),
    )
    for top, height, alpha, offset in segments:
        if height <= 0 or alpha <= 0.001:
            continue
        painter.setOpacity(base_opacity * alpha)
        target = QRectF(
            pos.x() + offset[0] * motion_scale,
            pos.y() + top + offset[1] * motion_scale,
            scaled.width(),
            height,
        )
        source = QRectF(0, top, scaled.width(), height)
        painter.drawPixmap(target, scaled, source)
    painter.setOpacity(1.0)


class PlacementPreview(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("PreviewFrame")
        # Narrow column OK: refresh cover-crops the plate so the stage fills the pane.
        self.setMinimumSize(280, 240)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        self.canvas = QLabel()
        self.canvas.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.canvas.setMinimumSize(240, 200)
        self.canvas.setScaledContents(False)
        layout.addWidget(self.canvas)
        self._plate = _load_plate()
        self._cues: list[OverlayCue] = []
        self._mode = MODE_LOOP
        self._clock = 0.0
        self._timer = QTimer(self)
        self._timer.setInterval(33)
        self._timer.timeout.connect(self._tick)
        self.refresh()

    def set_overlay_image(
        self,
        image,
        anchor: str,
        horizontal: int,
        vertical: int,
        opacity: float = 1.0,
        animation_style: str = "None",
        overlay_index: int = 0,
        heading_split: float | None = None,
    ):
        """Single-cue loop used by Logo / Announcement pages."""
        self.set_overlay_cues(
            [
                OverlayCue(
                    pixmap=_as_pixmap(image),
                    anchor=(anchor or "bottom left").lower(),
                    horizontal=max(0, int(horizontal)),
                    vertical=max(0, int(vertical)),
                    opacity=max(0.0, min(1.0, float(opacity))),
                    animation_style=animation_style or "None",
                    overlay_index=int(overlay_index),
                    heading_split=heading_split,
                )
            ],
            mode=MODE_LOOP,
        )

    def set_overlay_cues(
        self,
        cues: Sequence[OverlayCue] | Iterable[OverlayCue],
        mode: str = MODE_LOOP,
    ):
        self._cues = [cue for cue in cues if cue is not None and not cue.pixmap.isNull()]
        self._mode = MODE_SEQUENCE if mode == MODE_SEQUENCE else MODE_LOOP
        self._clock = 0.0
        if self._cues:
            self._timer.start()
        else:
            self._timer.stop()
        self.refresh()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.refresh()

    def hideEvent(self, event):
        self._timer.stop()
        super().hideEvent(event)

    def showEvent(self, event):
        super().showEvent(event)
        if self._cues:
            self._timer.start()

    def _cycle_length(self) -> float:
        if not self._cues:
            return 1.0
        if self._mode == MODE_SEQUENCE:
            total = 0.0
            for cue in self._cues:
                total += cue_duration(cue) + PREVIEW_GAP
            return max(1.0, total - PREVIEW_GAP + PREVIEW_LOOP_GAP)
        return cue_duration(self._cues[0]) + PREVIEW_LOOP_GAP

    def _active_cue_state(self) -> tuple[OverlayCue | None, float, float]:
        if not self._cues:
            return None, 0.0, 1.0
        if self._mode != MODE_SEQUENCE:
            cue = self._cues[0]
            duration = cue_duration(cue)
            age = self._clock % (duration + PREVIEW_LOOP_GAP)
            if age > duration:
                return None, 0.0, duration
            return cue, age, duration

        t = self._clock % self._cycle_length()
        for cue in self._cues:
            duration = cue_duration(cue)
            if t <= duration:
                return cue, t, duration
            t -= duration
            if t <= PREVIEW_GAP:
                return None, 0.0, duration
            t -= PREVIEW_GAP
        return None, 0.0, 1.0

    def _tick(self):
        self._clock += self._timer.interval() / 1000.0
        self.refresh()

    def render_frame(self, width: int = 640, height: int = 360, clock: float | None = None) -> QPixmap:
        """Render one cinema-preview frame (for UI refresh and README GIF export)."""
        width = max(220, int(width))
        height = max(160, int(height))
        if clock is not None:
            self._clock = max(0.0, float(clock))

        stage = QPixmap(width, height)
        stage.fill(QColor("#050608"))
        # Cover-fit: scale up and crop left/right (or top/bottom) - never letterbox a postage stamp.
        fitted = self._plate.scaled(
            QSize(width, height),
            Qt.AspectRatioMode.KeepAspectRatioByExpanding,
            Qt.TransformationMode.SmoothTransformation,
        )
        ox = (width - fitted.width()) // 2
        oy = (height - fitted.height()) // 2

        painter = QPainter(stage)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.drawPixmap(ox, oy, fitted)

        plate_rect = QRect(ox, oy, fitted.width(), fitted.height())
        stage_bounds = QRect(0, 0, width, height)
        screen = screen_rect_for_stage(plate_rect).intersected(stage_bounds)

        bloom = QRadialGradient(screen.center(), max(screen.width(), screen.height()) * 0.7)
        bloom.setColorAt(0.0, QColor(255, 240, 210, 45))
        bloom.setColorAt(0.5, QColor(120, 160, 200, 20))
        bloom.setColorAt(1.0, QColor(0, 0, 0, 0))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(bloom)
        painter.drawEllipse(screen.adjusted(-28, -20, 28, 36))

        painter.fillRect(screen, QColor(6, 8, 12, 28))

        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QColor(220, 228, 240, 35))
        painter.drawRect(screen.adjusted(0, 0, -1, -1))

        cue, age, duration = self._active_cue_state()
        if cue is not None and screen.width() > 8:
            painter.setClipRect(screen)
            _draw_animated_cue(painter, screen, cue, age, duration)
            painter.setClipping(False)

        vignette = QRadialGradient(stage.rect().center(), max(width, height) * 0.75)
        vignette.setColorAt(0.6, QColor(0, 0, 0, 0))
        vignette.setColorAt(1.0, QColor(0, 0, 0, 90))
        path = QPainterPath()
        path.addRect(0.0, 0.0, float(width), float(height))
        painter.fillPath(path, vignette)

        painter.end()
        return stage

    def refresh(self):
        width = max(220, self.canvas.width() or 400)
        height = max(160, self.canvas.height() or 280)
        self.canvas.setPixmap(self.render_frame(width, height))
