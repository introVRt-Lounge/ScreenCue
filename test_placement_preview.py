"""Placement preview cinema-stage contracts."""
from __future__ import annotations

import unittest

from PySide6.QtCore import QRect, QSize, Qt
from PySide6.QtGui import QColor, QImage
from PySide6.QtWidgets import QApplication

import placement_preview as pp


class PlacementPreviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_screen_rect_is_inset_cinema_plane(self):
        stage = QRect(0, 0, 800, 450)
        screen = pp.screen_rect_for_stage(stage)
        self.assertGreater(screen.left(), stage.left())
        self.assertGreater(screen.top(), stage.top())
        self.assertLess(screen.right(), stage.right())
        self.assertLess(screen.bottom(), int(stage.height() * 0.55))
        self.assertGreater(screen.width() / screen.height(), 1.4)

    def test_overlay_anchor_bottom_left_on_screen(self):
        screen = QRect(100, 40, 500, 200)
        overlay = QSize(120, 60)
        pos = pp.overlay_top_left(screen, overlay, "bottom left", 10, 8)
        self.assertEqual(pos.x(), 110)
        self.assertEqual(pos.y(), 172)

    def test_refresh_draws_non_null_stage_with_plate(self):
        widget = pp.PlacementPreview()
        widget.resize(640, 400)
        image = QImage(80, 40, QImage.Format.Format_ARGB32)
        image.fill(QColor("#65e5ff"))
        widget.set_overlay_image(image, "bottom left", 6, 6, 1.0)
        pix = widget.canvas.pixmap()
        self.assertFalse(pix.isNull())
        self.assertGreaterEqual(pix.width(), 280)
        # Cover-crop remaps SCREEN_NORM from the expanded plate into the visible stage.
        plate = widget._plate.scaled(
            QSize(pix.width(), pix.height()),
            Qt.AspectRatioMode.KeepAspectRatioByExpanding,
            Qt.TransformationMode.SmoothTransformation,
        )
        x0 = max(0, (plate.width() - pix.width()) // 2)
        y0 = max(0, (plate.height() - pix.height()) // 2)
        screen_on_plate = pp.screen_rect_for_stage(QRect(0, 0, plate.width(), plate.height()))
        screen = screen_on_plate.translated(-x0, -y0).intersected(pix.rect())
        sample = pix.toImage().pixelColor(screen.left() + 20, screen.bottom() - 20)
        self.assertGreater(sample.blue() + sample.green(), 40)


if __name__ == "__main__":
    unittest.main()
