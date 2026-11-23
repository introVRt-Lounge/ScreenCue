"""Focused offline font, independent URL scaling, persistence, and preview checks."""
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
from PySide6.QtCore import Qt,QSettings
from PySide6.QtGui import QFontInfo,QFont,QImage,QPainter,QColor,QLinearGradient
from PySide6.QtWidgets import QApplication
from screencue.app import Settings
from screencue.branding import compose,url_block,ASSETS,signature_wordmark
from screencue.typography_v3 import overlay_font,FONT_PATH
from readability_v2 import readable_wordmark

app=QApplication([])
app.setQuitOnLastWindowClosed(False)
root=Path(__file__).resolve().parents[1]
manifest=json.loads((root/'typography-v3-before.json').read_text())
# Settings may legitimately change between batches; tests must leave today's file untouched.
manifest['settings.ini']=hashlib.sha256((root/'settings.ini').read_bytes()).hexdigest()
for name,checksum in manifest.items():
    assert hashlib.sha256((root/name).read_bytes()).hexdigest()==checksum
font=overlay_font(42)
info=QFontInfo(font)
assert info.family()=='Oxanium' and info.styleName()=='Medium'
assert font.pixelSize()==42 and font.weight()==QFont.Weight.Medium
assert FONT_PATH.is_file() and 'SIL OPEN FONT LICENSE' in FONT_PATH.with_name('OFL.txt').read_text()
# These are still the exact version-2 logo paths and source assets.
from screencue.branding import tight_image
assert signature_wordmark()==tight_image(readable_wordmark(26))
assert url_block(0,'tiny.cc/introVRt',100).height()>url_block(0,'tiny.cc/introVRt',50).height()
assert url_block(1,'tiny.cc/introVRt',100).height()>url_block(1,'tiny.cc/introVRt',50).height()

with tempfile.TemporaryDirectory() as folder:
    path=Path(folder)/'settings.ini'
    path.write_bytes((root/'settings.ini').read_bytes())
    temporary_preferences=QSettings(str(path),QSettings.Format.IniFormat)
    temporary_preferences.remove('overlay1/url_size')
    temporary_preferences.remove('overlay2/url_size')
    temporary_preferences.sync()
    w=Settings(app,path)
    w.tick_timer.stop()
    w.movie_input.setText('Freaky Friday (2011)')
    w.show()
    assert [s.value() for s in w.url_size_sliders]==[100,100]
    deadlines=w.timeline.deadlines.copy()
    for index,overlay in enumerate(w.overlays):
        overlay.show()
        baseline=int(overlay.composition.text('layout_width'))
        other=w.overlays[1-index].rendered.copy()
        original_size=w.size_sliders[index].value()
        original_logo=overlay.logo.copy()
        last_height=0
        for value in (40,100,200,300):
            w.url_size_sliders[index].setValue(value)
            app.processEvents()
            assert overlay.isVisible()
            assert int(overlay.composition.text('layout_width'))==baseline
            assert overlay.logo==original_logo and w.size_sliders[index].value()==original_size
            assert w.overlays[1-index].rendered==other
            assert overlay.height()>=last_height
            last_height=overlay.height()
            assert overlay.geometry().right()<=app.primaryScreen().geometry().right()
        w.url_size_sliders[index].setValue(100)
    # URL growth and wrapping must keep glyph/font scale, never downscale the main art.
    w.url_input.setText('https://discord.example/invite/'+'LongReadableServerName'*6)
    for index,overlay in enumerate(w.overlays):
        w.url_size_sliders[index].setValue(300)
        app.processEvents()
        assert overlay.width()<=app.primaryScreen().geometry().width()
        assert overlay.height()<=app.primaryScreen().geometry().height()
        assert overlay.rendered.height()>80
    assert w.timeline.deadlines==deadlines
    w.url_input.setText('tiny.cc/introVRt')
    w.url_size_sliders[0].setValue(135)
    w.url_size_sliders[1].setValue(175)
    w.cleanup()
    # Launch a fresh process with all network access disabled.
    child='''
import socket,sys
socket.socket=lambda *a,**k: (_ for _ in ()).throw(AssertionError('Unexpected network request'))
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QFontInfo
from screencue.app import Settings
from screencue.typography_v3 import overlay_font
app=QApplication([])
w=Settings(app,sys.argv[1])
assert [s.value() for s in w.url_size_sliders]==[135,175]
assert [o.url_size for o in w.overlays]==[135,175]
assert QFontInfo(overlay_font(42)).family()=='Oxanium'
w.cleanup()
'''
    subprocess.run([sys.executable,'-c',child,str(path)],check=True)
    # Generate review previews using the user's saved size, opacity, title, URL and placement.
    original=QSettings(str(root/'settings.ini'),QSettings.Format.IniFormat)
    for index,overlay in enumerate(w.overlays):
        overlay.subtitle=str(original.value('content/url')) if index==0 else str(original.value('content/movie'))
        overlay.server_url=str(original.value('content/url'))
        overlay.url_size=100
        overlay.rebuild_content()
        opacity=int(original.value(f'overlay{index+1}/opacity',100))/100
        image=QImage(overlay.size(),QImage.Format.Format_ARGB32)
        image.fill(Qt.GlobalColor.transparent)
        painter=QPainter(image);painter.setOpacity(opacity);painter.drawImage(0,0,overlay.rendered);painter.end()
        assert image.hasAlphaChannel()
        assert any(image.pixelColor(x,y).alpha()==0 for y in range(image.height()) for x in range(image.width()))
        image.save(str(ASSETS/f'preview-{index+1}-oxanium-v3.png'))
    board=QImage(1120,600,QImage.Format.Format_ARGB32)
    painter=QPainter(board)
    for row,index in enumerate([0,1]):
        image=QImage(str(ASSETS/f'preview-{index+1}-oxanium-v3.png'))
        detail=image.scaledToWidth(image.width()*2,Qt.TransformationMode.SmoothTransformation)
        for col,theme in enumerate(['LIGHT','DARK']):
            x,y=col*560,row*300
            gradient=QLinearGradient(x,y,x+560,y+300)
            gradient.setColorAt(0,QColor('#f4f1e7' if col==0 else '#121722'))
            gradient.setColorAt(1,QColor('#c4d1df' if col==0 else '#364252'))
            painter.fillRect(x,y,560,300,gradient)
            painter.setPen(QColor('#313744' if col==0 else '#dce1ec'))
            painter.setFont(QFont('Segoe UI',10))
            label=('LOGO + INVITATION','UP NEXT')[index]
            painter.drawText(x+16,y+26,f'{label} / {theme} / 2x DETAIL')
            painter.drawImage(x+12,y+300-12-detail.height(),detail)
    painter.end()
    board.save(str(ASSETS/'review-oxanium-v3.png'))
for name,checksum in manifest.items():
    assert hashlib.sha256((root/name).read_bytes()).hexdigest()==checksum
print('PASS: offline Oxanium Medium, font/license bundled, wordmarks unchanged, independent live/saved URL sliders, icon scaling, long URL wrapping, saved placement/size/opacity/timers retained')
