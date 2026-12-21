"""Transparent brand composition and proportionate overlay sizing."""
from pathlib import Path
import re
from .typography_v3 import overlay_text
from PySide6.QtCore import Qt, QRectF, QRect
from PySide6.QtGui import (
    QColor,
    QFont,
    QImage,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)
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

# Brand paint tokens (docs/PUBLIC.md visual system).
BRAND_CHARCOAL = QColor('#1a1d24')
BRAND_CYAN = QColor('#65e5ff')
BRAND_MAGENTA = QColor('#ff4fd8')
BRAND_SOFT_STROKE = QColor('#0d1018')
# Below this size, drop theater seats - soft edges + seats mush in the tray.
_TRAY_SIMPLIFY_BELOW = 48


def _soft_hairline(size: int) -> QPen:
    """Barely-there dark edge - style without the thick comic halo."""
    pen = QPen(BRAND_SOFT_STROKE)
    # ~0.8% of tile; floor 1px so seats still separate from the screen at mid sizes.
    pen.setWidthF(max(1.0, size * 0.008))
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    return pen


def _draw_theater_seat(painter: QPainter, cx: float, top: float, width: float, height: float, pen: QPen) -> None:
    """Simple seat: rounded backrest + cushion (Ariabel cinema read)."""
    painter.setPen(pen)
    painter.setBrush(BRAND_CYAN)
    back = QPainterPath()
    back.addRoundedRect(QRectF(cx - width / 2, top, width, height * 0.55), width * 0.35, width * 0.35)
    painter.drawPath(back)
    painter.drawRoundedRect(
        QRectF(cx - width * 0.55, top + height * 0.42, width * 1.1, height * 0.45),
        width * 0.2,
        width * 0.2,
    )


def paint_screencue_tile(size: int) -> QPixmap:
    """Square ScreenCue mark - landscape screen + corner toast (+ seats when large).

    Soft hairline strokes only. At tray sizes (<48px) seats are omitted so the
    cyan screen + magenta toast stay readable. Same paint path feeds README,
    packaging ICO, and the Windows tray via make_icon.py / load_screencue_tile.
    """
    size = max(16, int(size))
    pix = QPixmap(size, size)
    pix.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    margin = max(1, size // 16)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(BRAND_CHARCOAL)
    painter.drawRoundedRect(margin, margin, size - 2 * margin, size - 2 * margin, size // 5, size // 5)

    pen = _soft_hairline(size)
    with_seats = size >= _TRAY_SIMPLIFY_BELOW

    if with_seats:
        screen = QRectF(size * 0.12, size * 0.18, size * 0.76, size * 0.48)
    else:
        # Fill more of the tray tile; no seat budget.
        screen = QRectF(size * 0.12, size * 0.28, size * 0.76, size * 0.44)

    painter.setPen(pen)
    painter.setBrush(BRAND_CYAN)
    painter.drawRoundedRect(screen, size * 0.06, size * 0.06)

    toast_w = size * (0.30 if not with_seats else 0.28)
    toast_h = size * (0.18 if not with_seats else 0.16)
    toast = QRectF(
        screen.right() - toast_w - size * 0.04,
        screen.top() + size * 0.05,
        toast_w,
        toast_h,
    )
    painter.setBrush(BRAND_MAGENTA)
    painter.drawRoundedRect(toast, size * 0.035, size * 0.035)

    if with_seats:
        seat_w = size * 0.12
        seat_h = size * 0.16
        seat_y = screen.bottom() - size * 0.02
        for cx in (size * 0.30, size * 0.50, size * 0.70):
            _draw_theater_seat(painter, cx, seat_y - seat_h * 0.55, seat_w, seat_h, pen)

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
    url_top = 0
    for piece_index, piece in enumerate(pieces):
        if piece_index == len(pieces) - 1:
            url_top = y
        painter.drawImage((width-piece.width())//2, y, piece)
        y += piece.height()+gap
    painter.end()
    if not custom_logo:
        # tight_image may crop; record ratios so pulse can find the URL band after scale.
        full_h = max(1, image.height())
        image.setText('url_top_ratio', f'{url_top / full_h:.6f}')
        image.setText('url_height_ratio', f'{block.height() / full_h:.6f}')
        image = tight_image(image)
    else:
        image.setText('url_top_ratio', f'{url_top / max(1, height):.6f}')
        image.setText('url_height_ratio', f'{block.height() / max(1, height):.6f}')
    image.setText('layout_width', str(baseline))
    if index == 1:
        image.setText('heading_height', str(core[0].height()))
    return image


def anchored_rect(area, size, corner, horizontal, vertical):
    x = area.left() + horizontal if corner.endswith('left') else area.x() + area.width() - horizontal - size.width()
    y = area.top() + vertical if corner.startswith('top') else area.y() + area.height() - vertical - size.height()
    from PySide6.QtCore import QRect
    return QRect(x, y, size.width(), size.height())
