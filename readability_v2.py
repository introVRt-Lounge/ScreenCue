"""Version 2: flat, outlined lettering with a light directional dark shadow.

Only glyph paths are painted. There are no panels, glow layers, or decorations.
"""
from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import (QImage, QPainter, QPainterPath, QPen, QColor,
                          QFont, QFontMetricsF)

WHITE = '#ffffff'
PINK = '#ff69cd'


def font_for(size, bold=False):
    font = QFont('Segoe UI')
    font.setPixelSize(size)
    font.setBold(bold)
    return font


def paint_paths(runs, size):
    """Runs are (glyph path, fill color); shadows and outlines share their alpha."""
    bounds = QRectF()
    for path, color in runs:
        bounds = bounds.united(path.boundingRect())
    if bounds.isEmpty():
        image = QImage(1, 1, QImage.Format.Format_ARGB32)
        image.fill(Qt.GlobalColor.transparent)
        return image
    stroke = max(1.1, size * 0.030)
    shadow_offset = max(1.4, size * 0.035)
    padding = int(stroke + shadow_offset + 3)
    image = QImage(int(bounds.width()) + 2 * padding + 1,
                   int(bounds.height()) + 2 * padding + 1,
                   QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.translate(padding - bounds.left(), padding - bounds.top())
    # Low-alpha feather plus a restrained directional shadow, confined to glyphs.
    for offset, alpha, extra in ((shadow_offset + 0.8, 30, 1.2), (shadow_offset, 95, 0.0)):
        painter.save()
        painter.translate(offset, offset)
        for path, color in runs:
            shadow = QColor(0, 0, 0, alpha)
            painter.setPen(QPen(shadow, stroke + extra, Qt.PenStyle.SolidLine,
                                Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            painter.setBrush(shadow)
            painter.drawPath(path)
        painter.restore()
    for path, color in runs:
        painter.setPen(QPen(QColor('black'), stroke, Qt.PenStyle.SolidLine,
                            Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        painter.setBrush(QColor(color))
        painter.drawPath(path)
        # Keep the full white/pink glyph face; the stroke belongs outside it.
        painter.fillPath(path, QColor(color))
    painter.end()
    return image


def readable_text(text, size, bold=False):
    path = QPainterPath()
    path.addText(QPointF(0, 0), font_for(size, bold), text)
    return paint_paths([(path, WHITE)], size)


def readable_wordmark(size=90):
    font = font_for(size, True)
    metrics = QFontMetricsF(font)
    runs = []
    x = 0.0
    for text, color in [('Intro', WHITE), ('VR', PINK), ('t Lounge', WHITE)]:
        path = QPainterPath()
        path.addText(QPointF(x, 0), font, text)
        runs.append((path, color))
        x += metrics.horizontalAdvance(text)
    return paint_paths(runs, size)


def readable_movie(text, size=42, width=640):
    """Keep the heading's font size; wrap long titles into centered lines."""
    font = font_for(size, True)
    metrics = QFontMetricsF(font)
    lines = []
    current = ''
    for word in text.split():
        proposed = f'{current} {word}'.strip()
        if current and metrics.horizontalAdvance(proposed) > width - 10:
            lines.append(current)
            current = word
        else:
            current = proposed
        # Split an unusually long unbroken word instead of clipping or shrinking.
        while metrics.horizontalAdvance(current) > width - 10:
            cut = 1
            while cut < len(current) and metrics.horizontalAdvance(current[:cut + 1]) <= width - 10:
                cut += 1
            lines.append(current[:cut])
            current = current[cut:]
    if current:
        lines.append(current)
    path = QPainterPath()
    for index, line in enumerate(lines):
        x = (width - metrics.horizontalAdvance(line)) / 2
        path.addText(QPointF(x, index * metrics.lineSpacing()), font, line)
    return paint_paths([(path, WHITE)], size)
