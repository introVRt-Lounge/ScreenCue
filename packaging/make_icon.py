"""Write packaging/ScreenCue.ico + assets/screencue-mark.png from one paint path."""
from __future__ import annotations

import struct
import sys
import tempfile
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QApplication

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from screencue.branding import paint_screencue_tile  # noqa: E402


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
    base = paint_screencue_tile(256)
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
    mark_png = ROOT / "assets" / "screencue-mark.png"
    base.save(str(mark_png), "PNG")
    print(f"Wrote {out}")
    print(f"Wrote {mark_png}")
    app.quit()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
