"""Placement preview cinema-stage contracts."""
from __future__ import annotations

import unittest

from PySide6.QtCore import QRect, QSize, Qt
from PySide6.QtGui import QColor, QImage, QPixmap
from PySide6.QtWidgets import QApplication

import placement_preview as pp


class PlacementPreviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_screen_rect_is_calibrated_film_plane(self):
        stage = QRect(0, 0, 800, 450)
        screen = pp.screen_rect_for_stage(stage)
        # Locked to luminance edges of cinema-stage-plate.jpg (~382,140)-(861,408).
        self.assertAlmostEqual(screen.left() / stage.width(), 0.298, places=2)
        self.assertAlmostEqual(screen.top() / stage.height(), 0.194, places=2)
        self.assertAlmostEqual(screen.width() / stage.width(), 0.374, places=2)
        self.assertAlmostEqual(screen.height() / stage.height(), 0.372, places=2)
        self.assertLess(screen.bottom(), int(stage.height() * 0.60))
        # ~16:9 film plane in plate pixels (~1.79), not a tall square patch.
        self.assertGreater(screen.width() / screen.height(), 1.75)
        self.assertLess(screen.width() / screen.height(), 2.1)

    def test_overlay_anchor_bottom_left_on_screen(self):
        screen = QRect(100, 40, 500, 200)
        overlay = QSize(120, 60)
        pos = pp.overlay_top_left(screen, overlay, "bottom left", 10, 8)
        self.assertEqual(pos.x(), 110)
        self.assertEqual(pos.y(), 172)

    def test_refresh_keeps_overlay_inside_film_plane(self):
        widget = pp.PlacementPreview()
        widget.resize(720, 520)
        QApplication.processEvents()
        image = QImage(220, 90, QImage.Format.Format_ARGB32)
        image.fill(QColor("#65e5ff"))
        widget.set_overlay_image(image, "bottom left", 6, 6, 1.0)
        pix = widget.canvas.pixmap()
        self.assertFalse(pix.isNull())

        fitted = widget._plate.scaled(
            pix.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        ox = max(0, (pix.width() - fitted.width()) // 2)
        oy = max(0, (pix.height() - fitted.height()) // 2)
        screen = pp.screen_rect_for_stage(QRect(ox, oy, fitted.width(), fitted.height()))

        sample = pix.toImage().pixelColor(screen.left() + 16, screen.bottom() - 16)
        self.assertGreater(sample.blue() + sample.green(), 40)

        # House wall above the film plane must stay free of cyan branding.
        outside = pix.toImage().pixelColor(screen.left() + 16, max(2, oy + 6))
        self.assertLess(outside.blue() + outside.green(), 90)

    def test_sequence_mode_never_stacks_two_cues(self):
        widget = pp.PlacementPreview()
        widget.resize(720, 420)
        QApplication.processEvents()
        left = QImage(120, 50, QImage.Format.Format_ARGB32)
        left.fill(QColor("#65e5ff"))
        right = QImage(120, 50, QImage.Format.Format_ARGB32)
        right.fill(QColor("#ff66aa"))
        widget.set_overlay_cues(
            [
                pp.OverlayCue(
                    QPixmap.fromImage(left),
                    "bottom left",
                    6,
                    6,
                    1.0,
                    animation_style="None",
                    overlay_index=0,
                ),
                pp.OverlayCue(
                    QPixmap.fromImage(right),
                    "top right",
                    6,
                    6,
                    1.0,
                    animation_style="None",
                    overlay_index=1,
                ),
            ],
            mode=pp.MODE_SEQUENCE,
        )
        self.assertEqual(len(widget._cues), 2)
        cue, age, duration = widget._active_cue_state()
        self.assertIsNotNone(cue)
        self.assertEqual(cue.overlay_index, 0)
        # Jump into second cue window - still only one active.
        widget._clock = pp.cue_duration(widget._cues[0]) + pp.PREVIEW_GAP + 0.2
        cue2, _, _ = widget._active_cue_state()
        self.assertIsNotNone(cue2)
        self.assertEqual(cue2.overlay_index, 1)

    def test_loop_mode_exposes_animation_style(self):
        widget = pp.PlacementPreview()
        image = QImage(80, 40, QImage.Format.Format_ARGB32)
        image.fill(QColor("#65e5ff"))
        widget.set_overlay_image(image, "bottom left", 6, 6, 1.0, animation_style="Slide + fade", overlay_index=0)
        self.assertEqual(widget._cues[0].animation_style, "Slide + fade")
        self.assertEqual(widget._mode, pp.MODE_LOOP)


if __name__ == "__main__":
    unittest.main()
