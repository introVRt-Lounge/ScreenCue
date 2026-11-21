"""Live placement preview for Settings overlay pages."""
from __future__ import annotations

from PySide6.QtCore import Qt, QRect, QSize
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPixmap
from PySide6.QtWidgets import QFrame, QLabel, QSizePolicy, QVBoxLayout


class PlacementPreview(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("PreviewFrame")
        self.setMinimumSize(320, 220)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        self.canvas = QLabel()
        self.canvas.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.canvas.setMinimumSize(280, 180)
        layout.addWidget(self.canvas)
        self._overlay_pixmap = QPixmap()
        self._anchor = "bottom left"
        self._horizontal = 6
        self._vertical = 6
        self._opacity = 1.0
        self.refresh()

    def set_overlay_image(self, image, anchor: str, horizontal: int, vertical: int, opacity: float = 1.0):
        if hasattr(image, "copy"):
            # QImage -> QPixmap
            from PySide6.QtGui import QImage

            if isinstance(image, QImage):
                self._overlay_pixmap = QPixmap.fromImage(image)
            else:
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
        width = max(280, self.canvas.width() or 360)
        height = max(180, self.canvas.height() or 220)
        stage = QPixmap(width, height)
        painter = QPainter(stage)
        gradient = QLinearGradient(0, 0, width, height)
        gradient.setColorAt(0.0, QColor("#141820"))
        gradient.setColorAt(0.55, QColor("#1b2230"))
        gradient.setColorAt(1.0, QColor("#0c0f14"))
        painter.fillRect(0, 0, width, height, gradient)
        # Fake "film" letterbox
        painter.fillRect(0, int(height * 0.12), width, int(height * 0.76), QColor(18, 22, 30, 220))
        painter.setPen(QColor(80, 90, 105, 120))
        painter.drawRect(12, 12, width - 24, height - 24)

        if not self._overlay_pixmap.isNull():
            max_w = int(width * 0.42)
            scaled = self._overlay_pixmap.scaled(
                QSize(max_w, int(height * 0.5)),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            margin_x = min(self._horizontal, max(0, width - scaled.width() - 16))
            margin_y = min(self._vertical, max(0, height - scaled.height() - 16))
            # Scale offsets down for the mini stage.
            margin_x = max(8, min(width - scaled.width() - 8, int(margin_x * 0.35) + 8))
            margin_y = max(8, min(height - scaled.height() - 8, int(margin_y * 0.35) + 8))
            if "right" in self._anchor:
                x = width - scaled.width() - margin_x
            else:
                x = margin_x
            if "bottom" in self._anchor:
                y = height - scaled.height() - margin_y
            else:
                y = margin_y
            painter.setOpacity(self._opacity)
            painter.drawPixmap(x, y, scaled)
            painter.setOpacity(1.0)

        painter.end()
        self.canvas.setPixmap(stage)
