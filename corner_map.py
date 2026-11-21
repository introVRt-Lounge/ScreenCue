"""Visual screen-corner picker: one square, four corner tiles, no text labels."""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QGridLayout, QSizePolicy, QToolButton, QWidget

CORNER_CELLS = (
    (0, 0, "top left"),
    (0, 2, "top right"),
    (2, 0, "bottom left"),
    (2, 2, "bottom right"),
)


class CornerMap(QFrame):
    """Mini screen: toggle squares sit in the four corners of a square frame."""

    changed = Signal()

    def __init__(self, parent: QWidget | None = None, accessible_prefix: str = ""):
        super().__init__(parent)
        self.setObjectName("CornerMap")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setFixedSize(104, 104)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.setToolTip("Enable overlay corners - position is the label.")

        grid = QGridLayout(self)
        grid.setContentsMargins(10, 10, 10, 10)
        grid.setHorizontalSpacing(0)
        grid.setVerticalSpacing(0)
        grid.setRowStretch(1, 1)
        grid.setColumnStretch(1, 1)

        self.buttons: dict[str, QToolButton] = {}
        for row, col, corner in CORNER_CELLS:
            tile = QToolButton(self)
            tile.setObjectName("CornerTile")
            tile.setCheckable(True)
            tile.setAutoRaise(False)
            tile.setText("")
            tile.setFixedSize(22, 22)
            tile.setCursor(Qt.CursorShape.PointingHandCursor)
            tile.setToolTip(corner.title())
            name = f"{accessible_prefix} {corner}".strip()
            tile.setAccessibleName(name)
            tile.toggled.connect(self._emit_changed)
            grid.addWidget(tile, row, col, Qt.AlignmentFlag.AlignCenter)
            self.buttons[corner] = tile

    def _emit_changed(self, _checked: bool = False) -> None:
        self.changed.emit()

    def set_corners(self, corners: list[str] | tuple[str, ...] | set[str]) -> None:
        selected = {str(c).lower() for c in corners}
        for name, tile in self.buttons.items():
            tile.blockSignals(True)
            tile.setChecked(name in selected)
            tile.blockSignals(False)

    def selected_corners(self) -> list[str]:
        return [name for name, tile in self.buttons.items() if tile.isChecked()]
