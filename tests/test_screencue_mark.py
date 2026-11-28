"""ScreenCue product mark - Ariabel cinema + soft hairline."""
from __future__ import annotations

import unittest

from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication

from screencue.branding import (
    BRAND_CYAN,
    BRAND_MAGENTA,
    paint_screencue_tile,
)


class ScreenCueMarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setQuitOnLastWindowClosed(False)

    def _has_near(self, image, target: QColor, tolerance: int = 40) -> bool:
        for y in range(image.height()):
            for x in range(image.width()):
                pixel = image.pixelColor(x, y)
                if pixel.alpha() < 200:
                    continue
                if (
                    abs(pixel.red() - target.red()) <= tolerance
                    and abs(pixel.green() - target.green()) <= tolerance
                    and abs(pixel.blue() - target.blue()) <= tolerance
                ):
                    return True
        return False

    def test_large_mark_has_cyan_and_magenta(self):
        tile = paint_screencue_tile(128).toImage()
        self.assertFalse(tile.isNull())
        self.assertEqual(tile.width(), 128)
        self.assertTrue(self._has_near(tile, BRAND_CYAN), 'expected cyan screen fill')
        self.assertTrue(self._has_near(tile, BRAND_MAGENTA), 'expected magenta toast')

    def test_tray_mark_still_has_cyan_and_magenta(self):
        tile = paint_screencue_tile(16).toImage()
        self.assertEqual(tile.width(), 16)
        self.assertTrue(self._has_near(tile, BRAND_CYAN, tolerance=55))
        self.assertTrue(self._has_near(tile, BRAND_MAGENTA, tolerance=55))

    def test_no_white_s_letter_blob(self):
        """Old mark centered a white S - new mark must not be letter-led."""
        tile = paint_screencue_tile(64).toImage()
        whiteish = 0
        total = 0
        for y in range(tile.height()):
            for x in range(tile.width()):
                pixel = tile.pixelColor(x, y)
                if pixel.alpha() < 200:
                    continue
                total += 1
                if pixel.red() > 230 and pixel.green() > 230 and pixel.blue() > 230:
                    whiteish += 1
        self.assertLess(whiteish / max(1, total), 0.05, 'unexpected white letter fill')


if __name__ == '__main__':
    unittest.main()
