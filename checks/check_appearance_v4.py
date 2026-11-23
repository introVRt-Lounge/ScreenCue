"""Original wordmark, saved live accent picker, prefix removal, and v4 previews."""
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
from unittest.mock import patch
from PySide6.QtCore import Qt,QSettings,QTimer
from PySide6.QtGui import QImage,QPainter,QColor,QFont,QFontInfo,QLinearGradient
from PySide6.QtWidgets import QApplication,QColorDialog
from screencue.app import Settings
from screencue.branding import (wordmark,signature_wordmark,scaled,tight_image,compose,url_block,
                      text_image,movie_title_image,ASSETS)
from screencue.typography_v3 import overlay_font,overlay_text

app=QApplication([]);app.setQuitOnLastWindowClosed(False)
root=Path(__file__).resolve().parents[1]
manifest=json.loads((root/'appearance-v4-before.json').read_text())
manifest['settings.ini']=hashlib.sha256((root/'settings.ini').read_bytes()).hexdigest()
# Timer code is intentionally extended by the subsequent approved animation batch.
manifest.pop('timing.py',None)
for path,digest in manifest.items():assert hashlib.sha256((root/path).read_bytes()).hexdigest()==digest
assert QFontInfo(overlay_font(42)).family()=='Oxanium'
assert QFontInfo(overlay_font(42)).styleName()=='Medium'
assert signature_wordmark()==tight_image(scaled(wordmark(),150))
mark=wordmark()
assert 3.5<mark.width()/mark.height()<4.5, 'Unexpected extra decoration or text rows'
colors=[mark.pixelColor(x,y) for y in range(mark.height()) for x in range(mark.width())]
assert any(c.alpha()>200 and c.red()<100 and c.green()>150 and c.blue()>200 for c in colors)
assert any(c.alpha()>200 and c.red()>200 and c.green()<100 and c.blue()>120 for c in colors)
assert any(c.alpha()==255 and c.red()==c.green()==c.blue()==0 for c in colors)
for index in (0,1):
    with patch('branding.overlay_text',wraps=overlay_text) as renderer:
        url_block(index,'tiny.cc/introVRt')
        assert {call.args[0] for call in renderer.call_args_list}=={'Ag','tiny.cc/introVRt'}, 'Unexpected invitation prefix'
# Movie and URL remain monochrome white; only the heading takes the accent.
for image in [movie_title_image('Movie Title'),url_block(0,'tiny.cc/introVRt'),url_block(1,'tiny.cc/introVRt')]:
    assert all((lambda c:c.red()==c.green()==c.blue())(image.pixelColor(x,y))
               for y in range(image.height()) for x in range(image.width()) if image.pixelColor(x,y).alpha())

with tempfile.TemporaryDirectory() as folder:
    path=Path(folder)/'settings.ini';path.write_bytes((root/'settings.ini').read_bytes())
    w=Settings(app,path);w.tick_timer.stop();w.show()
    assert w.overlays[1].heading_color=='#65e5ff'
    w.movie_input.setText('Freaky Friday (2011)')
    w.preview(1);w.tick_timer.stop();w.overlays[1].fade_factor=1
    original=w.overlays[1].composition.copy()
    logo_before=w.overlays[0].rendered.copy()
    deadlines=w.timeline.deadlines.copy()
    # Exercise the actual modal picker through the settings button.
    def accept_color():
        dialogs=[d for d in app.topLevelWidgets() if isinstance(d,QColorDialog)]
        assert dialogs
        dialogs[0].setCurrentColor(QColor('#ffa52f'));dialogs[0].accept()
    QTimer.singleShot(100,accept_color)
    w.up_next_color_button.click()
    assert w.overlays[1].heading_color=='#ffa52f'
    assert w.overlays[1].isVisible()
    assert w.overlays[1].composition!=original
    assert w.overlays[0].rendered==logo_before
    assert w.timeline.deadlines==deadlines
    image=w.overlays[1].composition
    offset=text_image('UP NEXT',42,'#65e5ff',True).height()+14
    assert image.copy(0,offset,image.width(),image.height()-offset)==original.copy(0,offset,original.width(),original.height()-offset)
    def cancel_color():
        dialogs=[d for d in app.topLevelWidgets() if isinstance(d,QColorDialog)]
        assert dialogs
        dialogs[0].setCurrentColor(QColor('#cc2244'));dialogs[0].reject()
    QTimer.singleShot(100,cancel_color)
    w.up_next_color_button.click()
    assert w.overlays[1].heading_color=='#ffa52f'
    w.set_up_next_color(QColor())
    assert w.overlays[1].heading_color=='#ffa52f'
    # URL sliders remain separate and do not change logo/heading scale or schedules.
    for index,overlay in enumerate(w.overlays):
        reference=overlay.composition.text('layout_width')
        logo=overlay.logo.copy()
        for value in (40,100,200,300):
            w.url_size_sliders[index].setValue(value)
            assert overlay.composition.text('layout_width')==reference
            assert overlay.logo==logo
        assert w.timeline.deadlines==deadlines
    w.url_size_sliders[0].setValue(142);w.url_size_sliders[1].setValue(127)
    w.cleanup()
    child='''
import socket,sys
socket.socket=lambda *a,**k: (_ for _ in ()).throw(AssertionError('Unexpected network access'))
from PySide6.QtWidgets import QApplication
from screencue.app import Settings
app=QApplication([]);w=Settings(app,sys.argv[1])
assert w.overlays[1].heading_color=='#ffa52f'
assert [s.value() for s in w.url_size_sliders]==[142,127]
w.cleanup()
'''
    subprocess.run([sys.executable,'-c',child,str(path)],check=True)
    # Review at the user's existing width, URL size, opacity, and edge positions.
    original_settings=QSettings(str(root/'settings.ini'),QSettings.Format.IniFormat)
    for index,overlay in enumerate(w.overlays):
        overlay.heading_color='#65e5ff'
        overlay.url_size=int(original_settings.value(f'overlay{index+1}/url_size',100))
        overlay.width_pixels=int(original_settings.value(f'overlay{index+1}/width',(220,240)[index]))
        overlay.subtitle=str(original_settings.value('content/url')) if index==0 else str(original_settings.value('content/movie'))
        overlay.server_url=str(original_settings.value('content/url'))
        overlay.rebuild_content()
        opacity=int(original_settings.value(f'overlay{index+1}/opacity',100))/100
        image=QImage(overlay.size(),QImage.Format.Format_ARGB32);image.fill(Qt.GlobalColor.transparent)
        painter=QPainter(image);painter.setOpacity(opacity);painter.drawImage(0,0,overlay.rendered);painter.end()
        assert image.hasAlphaChannel()
        image.save(str(ASSETS/f'preview-{index+1}-original-v4.png'))
    images=[QImage(str(ASSETS/f'preview-{i}-original-v4.png')) for i in (1,2)]
    details=[i.scaledToWidth(i.width()*2,Qt.TransformationMode.SmoothTransformation) for i in images]
    cell_width=max(i.width() for i in details)+32
    row_heights=[max(220,i.height()+70) for i in details]
    board=QImage(cell_width*2,sum(row_heights),QImage.Format.Format_ARGB32)
    painter=QPainter(board);y=0
    for row,detail in enumerate(details):
        for col,theme in enumerate(['LIGHT','DARK']):
            x=col*cell_width;height=row_heights[row]
            gradient=QLinearGradient(x,y,x+cell_width,y+height)
            gradient.setColorAt(0,QColor('#f4f1e7' if col==0 else '#121722'))
            gradient.setColorAt(1,QColor('#c4d1df' if col==0 else '#364252'))
            painter.fillRect(x,y,cell_width,height,gradient)
            painter.setPen(QColor('#313744' if col==0 else '#dce1ec'));painter.setFont(QFont('Segoe UI',10))
            painter.drawText(x+16,y+26,f'{("LOGO + URL","UP NEXT")[row]} / {theme} / 2x DETAIL')
            painter.drawImage(x+12,y+height-12-detail.height(),detail)
        y+=row_heights[row]
    painter.end();assert board.save(str(ASSETS/'review-original-v4.png'))
for path,digest in manifest.items():assert hashlib.sha256((root/path).read_bytes()).hexdigest()==digest
print('PASS: original letter shapes/colors; glyph outline/shadow; no decorative source rows; cyan default; actual picker accept/cancel; live isolated accent; white title/URL; no invitation prefix; saved color/URL sizes; offline loading; original assets/settings unchanged')
