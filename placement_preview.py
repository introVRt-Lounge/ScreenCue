"""Live placement preview: cinema house stage with overlay on the glowing screen."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QPoint, QRect, QSize, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QPixmap, QRadialGradient
from PySide6.QtWidgets import QFrame, QLabel, QSizePolicy, QVBoxLayout

ASSETS = Path(__file__).with_name("assets")
CINEMA_PLATE = ASSETS / "cinema-stage-plate.jpg"

# Normalized screen plane inside the theater plate (calibrated to the baked seat/screen shot).
SCREEN_NORM = (0.175, 0.075, 0.65, 0.365)  # left, top, width, height fractions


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


def _load_plate() -> QPixmap:
    if CINEMA_PLATE.exists():
        pix = QPixmap(str(CINEMA_PLATE))
        if not pix.isNull():
            return pix
    # Procedural fallback if the plate is missing from a broken package.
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


class PlacementPreview(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("PreviewFrame")
        self.setMinimumSize(360, 240)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        self.canvas = QLabel()
        self.canvas.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.canvas.setMinimumSize(320, 200)
        self.canvas.setScaledContents(False)
        layout.addWidget(self.canvas)
        self._plate = _load_plate()
        self._overlay_pixmap = QPixmap()
        self._anchor = "bottom left"
        self._horizontal = 6
        self._vertical = 6
        self._opacity = 1.0
        self.refresh()

    def set_overlay_image(self, image, anchor: str, horizontal: int, vertical: int, opacity: float = 1.0):
        if isinstance(image, QImage):
            self._overlay_pixmap = QPixmap.fromImage(image)
        elif isinstance(image, QPixmap):
            self._overlay_pixmap = QPixmap(image)
        else:
            self._overlay_pixmap = QPixmap()
        self._anchor = (anchor or "bottom left").lower()
        self._horizontal = max(0, int(horizontal))
        self._vertical = max(0, int(vertical))
        self._opacity = max(0.0, min(1.0, float(opacity)))
        self.refresh()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.refresh()

    def refresh(self):
        width = max(320, self.canvas.width() or 480)
        height = max(200, self.canvas.height() or 300)
        # Cover the canvas with the theater plate, crop centered.
        plate = self._plate.scaled(
            QSize(width, height),
            Qt.AspectRatioMode.KeepAspectRatioByExpanding,
            Qt.TransformationMode.SmoothTransformation,
        )
        x0 = max(0, (plate.width() - width) // 2)
        y0 = max(0, (plate.height() - height) // 2)
        stage = plate.copy(x0, y0, width, height)

        painter = QPainter(stage)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        # Lock the screen plane to the plate's glowing rectangle even after cover-crop.
        screen_on_plate = screen_rect_for_stage(QRect(0, 0, plate.width(), plate.height()))
        screen = screen_on_plate.translated(-x0, -y0).intersected(stage.rect())
        if screen.isEmpty():
            screen = screen_rect_for_stage(stage.rect())

        # Soft screen bloom so the film plane reads as a light source.
        bloom = QRadialGradient(screen.center(), max(screen.width(), screen.height()) * 0.65)
        bloom.setColorAt(0.0, QColor(255, 240, 210, 55))
        bloom.setColorAt(0.45, QColor(120, 160, 200, 28))
        bloom.setColorAt(1.0, QColor(0, 0, 0, 0))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(bloom)
        painter.drawEllipse(screen.adjusted(-40, -30, 40, 50))

        # Slight dim on the baked hallway so the Lounge overlay pops.
        painter.fillRect(screen, QColor(8, 10, 14, 70))

        # Thin luminous bezel around the screen plane.
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QColor(230, 235, 245, 55))
        painter.drawRect(screen.adjusted(-1, -1, 1, 1))
        painter.setPen(QColor(20, 24, 30, 160))
        painter.drawRect(screen.adjusted(-3, -3, 3, 3))

        if not self._overlay_pixmap.isNull() and screen.width() > 8 and screen.height() > 8:
            # Fit overlay to a fraction of the screen - mirrors real corner branding scale.
            max_w = max(48, int(screen.width() * 0.38))
            max_h = max(32, int(screen.height() * 0.55))
            scaled = self._overlay_pixmap.scaled(
                QSize(max_w, max_h),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            # Map real pixel offsets into the mini screen (preview is ~1/3 of a Full HD edge).
            scale = screen.width() / 1920.0
            margin_x = max(4, int(self._horizontal * scale))
            margin_y = max(4, int(self._vertical * scale))
            pos = overlay_top_left(screen, scaled.size(), self._anchor, margin_x, margin_y)

            # Clip hard to the film plane - never paint branding onto the seats.
            painter.setClipRect(screen)
            painter.setOpacity(0.35 * self._opacity)
            painter.drawPixmap(pos + QPoint(2, 2), scaled)
            painter.setOpacity(self._opacity)
            painter.drawPixmap(pos, scaled)
            painter.setOpacity(1.0)
            painter.setClipping(False)

        # Vignette - keep eyes on the house screen.
        vignette = QRadialGradient(stage.rect().center(), max(width, height) * 0.72)
        vignette.setColorAt(0.55, QColor(0, 0, 0, 0))
        vignette.setColorAt(1.0, QColor(0, 0, 0, 110))
        path = QPainterPath()
        path.addRect(float(stage.rect().x()), float(stage.rect().y()), float(stage.rect().width()), float(stage.rect().height()))
        painter.fillPath(path, vignette)

        painter.end()
        self.canvas.setPixmap(stage)
