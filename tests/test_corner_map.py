"""Unit tests for the visual CornerMap widget."""
from __future__ import annotations

import unittest

from PySide6.QtWidgets import QApplication


class CornerMapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_square_with_four_corner_tiles_and_no_labels(self):
        from screencue.corner_map import CornerMap

        widget = CornerMap(accessible_prefix="Logo")
        self.assertEqual(widget.width(), widget.height())
        self.assertEqual(set(widget.buttons), {"top left", "top right", "bottom left", "bottom right"})
        for name, tile in widget.buttons.items():
            self.assertEqual(tile.text(), "")
            self.assertIn(name, tile.accessibleName().lower())
            self.assertEqual(tile.toolTip().lower(), name)

    def test_set_and_read_corners(self):
        from screencue.corner_map import CornerMap

        widget = CornerMap()
        widget.set_corners(["bottom left", "top right"])
        self.assertEqual(set(widget.selected_corners()), {"bottom left", "top right"})
        self.assertTrue(widget.buttons["bottom left"].isChecked())
        self.assertFalse(widget.buttons["top left"].isChecked())


if __name__ == "__main__":
    unittest.main()
