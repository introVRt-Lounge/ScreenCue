"""Write packaging/ScreenCue.ico + mark PNG + social/README brand assets."""
from __future__ import annotations

import struct
import sys
import tempfile
from pathlib import Path

from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QColor, QFont, QPainter, QPixmap
from PySide6.QtWidgets import QApplication

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from screencue.branding import (  # noqa: E402
    BRAND_CHARCOAL,
    BRAND_MAGENTA,
    DEFAULT_HOUSE_URL_PLACEHOLDER,
    compose,
    paint_screencue_tile,
    screencue_mark,
)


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


def paint_social_preview(width: int = 1280, height: int = 640) -> QPixmap:
    """GitHub social / OG banner - mark + ScreenCue + tagline."""
    pix = QPixmap(width, height)
    pix.fill(QColor('#0d0f14'))
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)

    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(BRAND_CHARCOAL)
    painter.drawRoundedRect(48, 80, width - 96, height - 160, 28, 28)

    # Soft cyan/magenta wash (quiet atmosphere, not glow spam).
    painter.setBrush(QColor(101, 229, 255, 36))
    painter.drawEllipse(width - 420, 40, 360, 260)
    painter.setBrush(QColor(255, 79, 216, 32))
    painter.drawEllipse(width - 280, 280, 300, 240)

    mark = paint_screencue_tile(220)
    painter.drawPixmap(100, (height - 220) // 2, mark)

    painter.setPen(QColor('white'))
    painter.setFont(QFont('Segoe UI', 56, QFont.Weight.Bold))
    title = 'ScreenCue'
    title_x = 360
    title_y = height // 2 - 10
    painter.drawText(title_x, title_y, title)
    metrics = painter.fontMetrics()
    screen_w = metrics.horizontalAdvance('Screen')
    cue_w = metrics.horizontalAdvance('Cue')
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(BRAND_MAGENTA)
    painter.drawRoundedRect(QRectF(title_x + screen_w, title_y + 8, cue_w, 6), 3, 3)

    painter.setPen(QColor('#9aa3b2'))
    painter.setFont(QFont('Segoe UI', 20))
    painter.drawText(360, height // 2 + 40, 'Quiet overlays for VR movie nights.')
    painter.setFont(QFont('Segoe UI', 14))
    painter.drawText(360, height // 2 + 78, 'For any Bigscreen host group.')

    painter.end()
    return pix


def main() -> int:
    app = QApplication([])
    # Paint each ICO size from the size-aware path so tray tiles drop seats.
    sizes = [256, 128, 64, 48, 32, 24, 16]
    images = [paint_screencue_tile(size) for size in sizes]
    out = Path(__file__).resolve().parent / 'ScreenCue.ico'
    write_ico(out, images)

    mark_png = ROOT / 'assets' / 'screencue-mark.png'
    images[0].save(str(mark_png), 'PNG')

    social = ROOT / '.github' / 'social-preview.png'
    social.parent.mkdir(parents=True, exist_ok=True)
    paint_social_preview().save(str(social), 'PNG')

    logo_preview = ROOT / 'assets' / 'preview-logo-screencue.png'
    up_preview = ROOT / 'assets' / 'preview-up-next-screencue.png'
    compose(0, DEFAULT_HOUSE_URL_PLACEHOLDER).save(str(logo_preview))
    compose(1, 'Movie Title', screencue_mark(), DEFAULT_HOUSE_URL_PLACEHOLDER).save(str(up_preview))

    print(f'Wrote {out}')
    print(f'Wrote {mark_png}')
    print(f'Wrote {social}')
    print(f'Wrote {logo_preview}')
    print(f'Wrote {up_preview}')
    app.quit()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
