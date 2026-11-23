"""Transparent brand composition and proportionate overlay sizing."""
from pathlib import Path
import re
from .typography_v3 import overlay_text
from PySide6.QtCore import Qt, QRectF, QRect
from PySide6.QtGui import QImage, QPainter, QPixmap, QColor, QFont, QFontMetrics
from PySide6.QtSvg import QSvgRenderer

ASSETS = Path(__file__).resolve().parents[1] / 'assets'
SCREENCUE_MARK_PATH = ASSETS / 'screencue-mark.png'

# Product defaults for public / non-lounge installs.
DEFAULT_HOUSE_URL = ''
DEFAULT_HOUSE_URL_PLACEHOLDER = 'discord.gg/your-invite'
DEFAULT_BRAND_PRESET = 'screencue'
BRAND_PRESET_SCREENCUE = 'screencue'
BRAND_PRESET_INTROVRT = 'introvrt'
INTROVRT_HOUSE_URL = 'tiny.cc/introVRt'


def paint_screencue_tile(size: int) -> QPixmap:
    """Square ScreenCue mark tile - same art as README / packaging ICO / tray."""
    size = max(16, int(size))
    pix = QPixmap(size, size)
    pix.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    margin = max(1, size // 16)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor('#1a1d24'))
    painter.drawRoundedRect(margin, margin, size - 2 * margin, size - 2 * margin, size // 5, size // 5)
    bar_w = int(size * 0.28)
    bar_h = int(size * 0.55)
    radius = max(2, size // 14)
    cyan_x = int(size * 0.22)
    cyan_y = int(size * 0.22)
    painter.setBrush(QColor('#65e5ff'))
    painter.drawRoundedRect(cyan_x, cyan_y, bar_w, bar_h, radius, radius)
    painter.setBrush(QColor('#ff4fd8'))
    painter.drawRoundedRect(
        cyan_x + int(bar_w * 0.45),
        cyan_y + int(size * 0.08),
        bar_w,
        int(bar_h * 0.85),
        radius,
        radius,
    )
    painter.setPen(QColor('white'))
    font_size = max(8, int(size * 0.42))
    painter.setFont(QFont('Segoe UI', font_size, QFont.Weight.Bold))
    painter.drawText(QRectF(0, 0, size, size), int(Qt.AlignmentFlag.AlignCenter), 'S')
    painter.end()
    return pix


def load_screencue_tile(size: int = 256) -> QPixmap:
    """Prefer committed assets/screencue-mark.png so README logo === app icon."""
    if SCREENCUE_MARK_PATH.is_file():
        pix = QPixmap(str(SCREENCUE_MARK_PATH))
        if not pix.isNull():
            if pix.width() != size or pix.height() != size:
                return pix.scaled(
                    size,
                    size,
                    Qt.AspectRatioMode.IgnoreAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            return pix
    return paint_screencue_tile(size)


def tight_image(image):
    """Trim transparent perimeter without flattening any source alpha."""
    image = image.convertToFormat(QImage.Format.Format_RGBA8888)
    left, top, right, bottom = image.width(), image.height(), -1, -1
    alpha = bytes(image.constBits())[3::4]
    nonzero = re.compile(b'[^\x00]')
    stride = image.bytesPerLine() // 4
    for y in range(image.height()):
        row = alpha[y * stride:y * stride + image.width()]
        first = nonzero.search(row)
        if first:
            last = len(row) - 1 - nonzero.search(row[::-1]).start()
            left, top = min(left, first.start()), min(top, y)
            right, bottom = max(right, last), max(bottom, y)
    if right < left:
        empty = QImage(1, 1, QImage.Format.Format_ARGB32)
        empty.fill(Qt.GlobalColor.transparent)
        return empty
    return image.copy(left, top, right - left + 1, bottom - top + 1)


def text_image(text, size, color='white', bold=False):
    return tight_image(overlay_text(text, size, color=color))


def wordmark():
    image = QImage(str(ASSETS / 'wordmark-original-readability-v4.png'))
    if image.isNull():
        raise RuntimeError('The bundled original-lettering wordmark is missing.')
    return tight_image(image)


def screencue_mark():
    """Neutral product header - square mark tile + ScreenCue word. Safe default for other hosts."""
    tile = load_screencue_tile(120).toImage()
    mark = tight_image(tile)
    label = tight_image(overlay_text('ScreenCue', 72, 520, color='white'))
    width = max(mark.width(), label.width())
    height = mark.height() + 18 + label.height()
    image = QImage(width, height, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.drawImage((width - mark.width()) // 2, 0, mark)
    painter.drawImage((width - label.width()) // 2, mark.height() + 18, label)
    painter.end()
    return tight_image(image)


def brand_mark(preset: str = DEFAULT_BRAND_PRESET):
    """Built-in artwork for a brand preset (custom uploads bypass this)."""
    if str(preset or '').strip().lower() == BRAND_PRESET_INTROVRT:
        return wordmark()
    return screencue_mark()


def normalize_brand_preset(value) -> str:
    raw = str(value or '').strip().lower()
    if raw == BRAND_PRESET_INTROVRT:
        return BRAND_PRESET_INTROVRT
    return BRAND_PRESET_SCREENCUE


def discord_icon():
    image = QImage(64, 49, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    QSvgRenderer(str(ASSETS / 'discord.svg')).render(painter, QRectF(0, 0, 64, 49))
    painter.end()
    return tight_image(image)


def scaled(image, width):
    return image.scaledToWidth(max(1, int(width)), Qt.TransformationMode.SmoothTransformation)


def signature_wordmark():
    """Original source lettering, independently reduced for a subtle signature."""
    return tight_image(scaled(wordmark(), 150))


def movie_title_image(text):
    return tight_image(overlay_text(text, 42, 640))


def url_block(index, url, url_size=100, max_width=1280):
    """Official Discord icon immediately followed by the shared editable URL."""
    size = max(1, round((44 if index == 0 else 34) * url_size / 100))
    first_line = tight_image(overlay_text('Ag', size))
    icon = discord_icon().scaledToHeight(max(1, round(size * 0.8)), Qt.TransformationMode.SmoothTransformation)
    icon_gap = max(5, round(size * 0.2))
    available = max(40, max_width - icon.width() - icon_gap)
    text = tight_image(overlay_text(url, size, available, centered=False))
    line_height = max(first_line.height(), icon.height())
    width = icon.width() + icon_gap + text.width()
    height = max(line_height, text.height())
    image = QImage(width, height, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    x = 0
    painter.drawImage(x, max(0, (line_height - icon.height()) // 2), icon)
    x += icon.width() + icon_gap
    painter.drawImage(x, 0, text)
    painter.end()
    return tight_image(image)


def compose(index, content, logo=None, url=DEFAULT_HOUSE_URL_PLACEHOLDER, url_size=100, max_width=1280, heading_color='#65e5ff', heading_text='UP NEXT', custom_logo=False):
    """URL growth expands/wraps the canvas without reducing the other elements."""
    if index == 0:
        image = logo if logo is not None else screencue_mark()
        if custom_logo:
            # Fit the complete artwork; never trim its padding, stretch it, or add effects.
            image = image.scaled(640,320,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation)
        else:
            image = scaled(image,640)
        core = [image]
        block = url_block(index, content or DEFAULT_HOUSE_URL_PLACEHOLDER, url_size, max_width)
    else:
        heading = tight_image(overlay_text(heading_text,42,640,color=heading_color))
        movie = movie_title_image(content)
        if logo is not None and custom_logo:
            signature = logo.scaled(150, 90, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        elif logo is not None:
            signature = tight_image(scaled(logo, 150))
        else:
            signature = tight_image(scaled(screencue_mark(), 150))
        core = [heading, movie, signature]
        block = url_block(index, url or DEFAULT_HOUSE_URL_PLACEHOLDER, url_size, max_width)
    baseline = 640 if index == 0 else max(150,max(piece.width() for piece in core))
    pieces = core + [block]
    width = max(piece.width() for piece in pieces)
    gap = 14
    height = sum(piece.height() for piece in pieces) + gap * (len(pieces)-1)
    image = QImage(width, height, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    y = 0
    for piece in pieces:
        painter.drawImage((width-piece.width())//2, y, piece)
        y += piece.height()+gap
    painter.end()
    if not custom_logo:
        image = tight_image(image)
    image.setText('layout_width', str(baseline))
    if index == 1:
        image.setText('heading_height', str(core[0].height()))
    return image


def anchored_rect(area, size, corner, horizontal, vertical):
    x = area.left() + horizontal if corner.endswith('left') else area.x() + area.width() - horizontal - size.width()
    y = area.top() + vertical if corner.startswith('top') else area.y() + area.height() - vertical - size.height()
    from PySide6.QtCore import QRect
    return QRect(x, y, size.width(), size.height())
