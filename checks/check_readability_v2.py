"""Readability v2 checks and sample-scene previews; user settings stay untouched."""
import hashlib
import json
import tempfile
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPainter, QColor, QFont, QLinearGradient
from PySide6.QtWidgets import QApplication
from screencue.app import Settings
from screencue.branding import ASSETS, compose, tight_image, wordmark, signature_wordmark
from readability_v2 import readable_wordmark, readable_text, readable_movie

app=QApplication([])
app.setQuitOnLastWindowClosed(False)
root=Path(__file__).resolve().parents[1]
# A saved manifest verifies all assets that existed before this batch, not just the logo.
manifest=json.loads((root/'readability-v2-original-assets.json').read_text(encoding='utf-8'))
for path, checksum in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest() == checksum, f'Original asset changed: {Path(path).name}'
settings_hash=json.loads((root/'readability-v2-original-settings.json').read_text())['sha256']
assert hashlib.sha256((root/'settings.ini').read_bytes()).hexdigest() == settings_hash
mark=wordmark()
assert mark.width()/mark.height() > 6, 'Unexpected decoration or extra lines'
assert signature_wordmark().width() < mark.width()/2
colors=[mark.pixelColor(x,y) for y in range(mark.height()) for x in range(mark.width())]
assert any(c.alpha()==255 and c.red()>240 and c.green()>240 and c.blue()>240 for c in colors)
assert any(c.alpha()==255 and c.red()>230 and 70<c.green()<160 and c.blue()>160 for c in colors)
assert any(c.alpha()==255 and c.red()==c.green()==c.blue()==0 for c in colors), 'Missing outline'
assert any(0<c.alpha()<180 and c.red()==c.green()==c.blue()==0 for c in colors), 'Missing subtle shadow'
assert mark.pixelColor(0,0).alpha()==0
assert readable_movie('A long movie title that needs to wrap without shrinking its font size').height() > readable_movie('Movie Title').height()

with tempfile.TemporaryDirectory() as folder:
    copied=Path(folder)/'settings.ini'
    copied.write_bytes((root/'settings.ini').read_bytes())
    w=Settings(app,copied)
    w.tick_timer.stop()
    w.show()
    for index,overlay in enumerate(w.overlays):
        assert overlay.anchor=='bottom left'
        screen=app.primaryScreen().geometry()
        assert overlay.x()==screen.x()+overlay.horizontal
        assert overlay.y()+overlay.height()==screen.y()+screen.height()-overlay.vertical
        overlay.show()
        overlay.fade_factor=1.0
        before=overlay.rendered.copy()
        image=overlay.grab().toImage()
        assert image.hasAlphaChannel()
        assert any(image.pixelColor(x,y).alpha()==0 for y in range(image.height()) for x in range(image.width()))
        # Group opacity must include the black outline and dark shadow as well as fills.
        w.opacity_sliders[index].setValue(50)
        app.processEvents()
        half=overlay.grab().toImage()
        assert max(half.pixelColor(x,y).alpha() for y in range(half.height()) for x in range(half.width())) <= 128
        assert overlay.rendered==before
        overlay.hide()
    # Exact native renderer images, at the currently saved width and opacity.
    for index,overlay in enumerate(w.overlays):
        percent=int(w.preferences.value(f'overlay{index+1}/opacity'))
        # The temporary test changed opacity, so restore from the original settings copy.
        from PySide6.QtCore import QSettings
        original=QSettings(str(root/'settings.ini'),QSettings.Format.IniFormat)
        percent=int(original.value(f'overlay{index+1}/opacity',100))
        overlay.set_selected_opacity(percent)
        overlay.fade_factor=1.0
        pix=QImage(overlay.size(),QImage.Format.Format_ARGB32)
        pix.fill(Qt.GlobalColor.transparent)
        painter=QPainter(pix)
        painter.setOpacity(percent/100)
        painter.drawImage(0,0,overlay.rendered)
        painter.end()
        name=('logo','up-next')[index]
        assert pix.save(str(ASSETS/f'preview-{name}-readability-v2.png'))
        # Flat example backgrounds are preview aids only, not part of the alpha assets.
        for theme,top,bottom in [('light','#f4f1e7','#c4d1df'),('dark','#121722','#364252')]:
            board=QImage(700,300,QImage.Format.Format_ARGB32)
            painter=QPainter(board)
            gradient=QLinearGradient(0,0,700,300)
            gradient.setColorAt(0,QColor(top));gradient.setColorAt(1,QColor(bottom))
            painter.fillRect(board.rect(),gradient)
            painter.setPen(QColor('#313744' if theme=='light' else '#dce1ec'))
            painter.setFont(QFont('Segoe UI',11))
            painter.drawText(20,28,f'{name.upper()} — {theme} sample — 2× detail view')
            painter.setFont(QFont('Segoe UI',9))
            painter.drawText(20,49,f'Saved width and opacity retained: {overlay.width_pixels} px / {percent}%')
            detail=pix.scaledToWidth(pix.width()*2,Qt.TransformationMode.SmoothTransformation)
            painter.drawImage(12,300-12-detail.height(),detail)
            painter.end()
            assert board.save(str(ASSETS/f'review-{name}-{theme}-readability-v2.png'))
    w.cleanup()
assert hashlib.sha256((root/'settings.ini').read_bytes()).hexdigest()==settings_hash
for path, checksum in manifest.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==checksum
print('PASS: original assets/settings unchanged; white/pink flat wordmarks; glyph-only outline/shadow; saved positions/width/opacity preserved; four sample previews exported')

# One review sheet: light/dark columns, logo/UP NEXT rows, each at 2x native pixels.
board=QImage(1040,520,QImage.Format.Format_ARGB32)
painter=QPainter(board)
for row,name in enumerate(['logo','up-next']):
    image=QImage(str(ASSETS/f'preview-{name}-readability-v2.png'))
    detail=image.scaledToWidth(image.width()*2,Qt.TransformationMode.SmoothTransformation)
    for col,theme in enumerate(['light','dark']):
        x,y=col*520,row*260
        gradient=QLinearGradient(x,y,x+520,y+260)
        gradient.setColorAt(0,QColor('#f4f1e7' if theme=='light' else '#121722'))
        gradient.setColorAt(1,QColor('#c4d1df' if theme=='light' else '#364252'))
        painter.fillRect(x,y,520,260,gradient)
        painter.setPen(QColor('#313744' if theme=='light' else '#dce1ec'))
        painter.setFont(QFont('Segoe UI',10))
        painter.drawText(x+16,y+26,f'{name.upper()} / {theme.upper()} SAMPLE / 2x DETAIL')
        painter.drawImage(x+12,y+260-12-detail.height(),detail)
painter.end()
assert board.save(str(ASSETS/'review-comparison-readability-v2.png'))
