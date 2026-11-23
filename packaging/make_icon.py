"""Write packaging/ScreenCue.ico from the ScreenCue cyan/magenta mark (no Pillow)."""
from __future__ import annotations

import struct
import tempfile
from pathlib import Path

from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QColor, QFont, QPainter, QPixmap
from PySide6.QtWidgets import QApplication


def _png_bytes(pixmap: QPixmap) -> bytes:
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as handle:
        path = Path(handle.name)
    try:
        if not pixmap.save(str(path), "PNG"):
            raise RuntimeError("QPixmap.save failed")
        return path.read_bytes()
    finally:
        path.unlink(missing_ok=True)


def write_ico(path: Path, images: list[QPixmap]) -> None:
    entries = []
    image_blobs = []
    offset = 6 + 16 * len(images)
    for image in images:
        blob = _png_bytes(image)
        width = 0 if image.width() >= 256 else image.width()
        height = 0 if image.height() >= 256 else image.height()
        entries.append(struct.pack("<BBBBHHII", width, height, 0, 0, 1, 32, len(blob), offset))
        image_blobs.append(blob)
        offset += len(blob)
    header = struct.pack("<HHH", 0, 1, len(images))
    path.write_bytes(header + b"".join(entries) + b"".join(image_blobs))


def paint_mark(size: int) -> QPixmap:
    """Match branding.screencue_mark / app_icon palette: charcoal + cyan + magenta + S."""
    pix = QPixmap(size, size)
    pix.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    margin = max(1, size // 16)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#1a1d24"))
    painter.drawRoundedRect(margin, margin, size - 2 * margin, size - 2 * margin, size // 5, size // 5)
    bar_w = int(size * 0.28)
    bar_h = int(size * 0.55)
    radius = max(2, size // 14)
    cyan_x = int(size * 0.22)
    cyan_y = int(size * 0.22)
    painter.setBrush(QColor("#65e5ff"))
    painter.drawRoundedRect(cyan_x, cyan_y, bar_w, bar_h, radius, radius)
    painter.setBrush(QColor("#ff4fd8"))
    painter.drawRoundedRect(cyan_x + int(bar_w * 0.45), cyan_y + int(size * 0.08), bar_w, int(bar_h * 0.85), radius, radius)
    painter.setPen(QColor("white"))
    font_size = max(8, int(size * 0.42))
    painter.setFont(QFont("Segoe UI", font_size, QFont.Weight.Bold))
    painter.drawText(QRectF(0, 0, size, size), int(Qt.AlignmentFlag.AlignCenter), "S")
    painter.end()
    return pix


def main() -> int:
    app = QApplication([])
    base = paint_mark(256)
    # Largest first helps Windows pick a sharp icon for Setup.exe / explorer.
    sizes = [256, 128, 64, 48, 32, 24, 16]
    images = [
        base.scaled(
            size,
            size,
            Qt.AspectRatioMode.IgnoreAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        for size in sizes
    ]
    out = Path(__file__).resolve().parent / "ScreenCue.ico"
    write_ico(out, images)
    # Square mark for README / docs (PNG).
    mark_png = Path(__file__).resolve().parent.parent / "assets" / "screencue-mark.png"
    base.save(str(mark_png), "PNG")
    print(f"Wrote {out}")
    print(f"Wrote {mark_png}")
    app.quit()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
