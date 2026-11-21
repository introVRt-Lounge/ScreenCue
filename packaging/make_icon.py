"""Write packaging/ScreenCue.ico (PNG-compressed ICO) without Pillow."""
from __future__ import annotations

import struct
import tempfile
from pathlib import Path

from PySide6.QtCore import Qt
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


def main() -> int:
    app = QApplication([])
    base = QPixmap(256, 256)
    base.fill(Qt.GlobalColor.transparent)
    painter = QPainter(base)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setBrush(QColor("#7048c6"))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawRoundedRect(16, 16, 224, 224, 48, 48)
    painter.setPen(QColor("white"))
    painter.setFont(QFont("Segoe UI", 96, QFont.Weight.Bold))
    painter.drawText(base.rect(), Qt.AlignmentFlag.AlignCenter, "S")
    painter.end()

    sizes = [16, 32, 48, 64, 128, 256]
    images = [
        base.scaled(
            size,
            size,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        for size in sizes
    ]
    out = Path(__file__).resolve().parent / "ScreenCue.ico"
    write_ico(out, images)
    print(f"Wrote {out}")
    app.quit()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
