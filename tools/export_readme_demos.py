"""Export cinema-preview GIFs for the README from the real PlacementPreview.

Maintainer-only. Needs Pillow (not a runtime ScreenCue dependency):

  .venv\\Scripts\\pip install pillow
  .venv\\Scripts\\python tools\\export_readme_demos.py
"""
from __future__ import annotations

import io
import sys
from pathlib import Path

from PySide6.QtCore import QSize
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import QApplication

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from screencue.branding import DEFAULT_HOUSE_URL_PLACEHOLDER, compose  # noqa: E402
from screencue.placement_preview import (  # noqa: E402
    MODE_LOOP,
    MODE_SEQUENCE,
    OverlayCue,
    PlacementPreview,
)


def _qpixmap_to_pil(pixmap: QPixmap):
    from PIL import Image
    from PySide6.QtCore import QBuffer, QIODevice

    image = pixmap.toImage().convertToFormat(QImage.Format.Format_RGBA8888)
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    if not image.save(buffer, "PNG"):
        raise RuntimeError("QImage.save to buffer failed")
    return Image.open(io.BytesIO(bytes(buffer.data()))).convert("RGB")


def _save_gif(frames, path: Path, duration_ms: int = 80) -> None:
    from PIL import Image

    if not frames:
        raise RuntimeError(f"No frames for {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(
        path,
        save_all=True,
        append_images=frames[1:],
        duration=duration_ms,
        loop=0,
        optimize=True,
        disposal=2,
    )
    print(f"Wrote {path} ({len(frames)} frames, {path.stat().st_size // 1024} KB)")


def _logo_pixmap() -> QPixmap:
    return QPixmap.fromImage(compose(0, DEFAULT_HOUSE_URL_PLACEHOLDER))


def _announce_pixmap() -> QPixmap:
    return QPixmap.fromImage(
        compose(1, "Sample Film Title", url=DEFAULT_HOUSE_URL_PLACEHOLDER)
    )


def _quantize(frames):
    from PIL import Image

    return [frame.convert("P", palette=Image.Palette.ADAPTIVE, colors=128) for frame in frames]


def export_logo_loop(out: Path, size: QSize = QSize(480, 270)) -> None:
    preview = PlacementPreview()
    preview._timer.stop()
    cue = OverlayCue(
        pixmap=_logo_pixmap(),
        anchor="bottom left",
        horizontal=6,
        vertical=6,
        opacity=1.0,
        animation_style="Slide + fade",
        overlay_index=0,
    )
    preview.set_overlay_cues([cue], mode=MODE_LOOP)
    preview._timer.stop()
    cycle = min(preview._cycle_length(), 4.5)
    step = 0.12
    frames = []
    t = 0.0
    while t < cycle - 1e-6:
        frames.append(_qpixmap_to_pil(preview.render_frame(size.width(), size.height(), clock=t)))
        t += step
    _save_gif(_quantize(frames), out, duration_ms=int(step * 1000))


def export_placement_sequence(out: Path, size: QSize = QSize(420, 236)) -> None:
    preview = PlacementPreview()
    preview._timer.stop()
    logo = _logo_pixmap()
    announce = _announce_pixmap()
    cues = [
        OverlayCue(logo, "bottom left", 6, 6, 1.0, "Slide + fade", 0),
        OverlayCue(logo, "top right", 6, 6, 1.0, "Slide + fade", 0),
        OverlayCue(announce, "bottom right", 6, 6, 1.0, "Slide + fade", 1, heading_split=0.28),
        OverlayCue(logo, "top left", 6, 6, 1.0, "Fade", 0),
    ]
    preview.set_overlay_cues(cues, mode=MODE_SEQUENCE)
    preview._timer.stop()
    cycle = preview._cycle_length()
    step = 0.16
    frames = []
    t = 0.0
    # Cap length so the README GIF stays GitHub-friendly.
    end = min(cycle, 6.5)
    while t < end - 1e-6:
        frames.append(_qpixmap_to_pil(preview.render_frame(size.width(), size.height(), clock=t)))
        t += step
    _save_gif(_quantize(frames), out, duration_ms=int(step * 1000))


def main() -> int:
    app = QApplication([])
    assets = ROOT / "assets"
    export_logo_loop(assets / "demo-cinema-logo.gif")
    export_placement_sequence(assets / "demo-cinema-placement.gif")
    app.quit()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
