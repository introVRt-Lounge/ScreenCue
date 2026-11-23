"""Offline Oxanium Medium for non-logo overlay text only."""
from pathlib import Path
from PySide6.QtCore import QPointF
from PySide6.QtGui import QFont, QFontDatabase, QFontMetricsF, QPainterPath
from .readability_v2 import paint_paths, WHITE

FONT_PATH = Path(__file__).resolve().parents[1] / 'assets' / 'fonts' / 'oxanium' / 'Oxanium-Medium.ttf'
_font_id = None


def overlay_font(size):
    global _font_id
    if _font_id is None:
        _font_id = QFontDatabase.addApplicationFont(str(FONT_PATH))
        if _font_id < 0:
            raise RuntimeError('Bundled Oxanium Medium font could not be loaded.')
    families = QFontDatabase.applicationFontFamilies(_font_id)
    font = QFont(families[0])
    font.setStyleName('Medium')
    font.setWeight(QFont.Weight.Medium)
    font.setPixelSize(size)
    return font


def overlay_text(text, size, width=None, centered=True, color=WHITE):
    """Outlined/shadowed Medium type; wrap without changing the requested size."""
    font = overlay_font(size)
    metrics = QFontMetricsF(font)
    if width is None:
        lines = [text]
    else:
        limit = max(1, width - 14)  # Reserve stroke/shadow overhang.
        lines, current = [], ''
        for word in text.split():
            proposed = f'{current} {word}'.strip()
            if current and metrics.horizontalAdvance(proposed) > limit:
                lines.append(current)
                current = word
            else:
                current = proposed
            while metrics.horizontalAdvance(current) > limit:
                cut = 1
                while cut < len(current) and metrics.horizontalAdvance(current[:cut+1]) <= limit:
                    cut += 1
                lines.append(current[:cut])
                current = current[cut:]
        if current:
            lines.append(current)
    path = QPainterPath()
    line_width = max((metrics.horizontalAdvance(line) for line in lines), default=0)
    for index, line in enumerate(lines):
        x = (line_width - metrics.horizontalAdvance(line))/2 if centered else 0
        path.addText(QPointF(x, index * metrics.lineSpacing()), font, line)
    return paint_paths([(path, color)], size)
