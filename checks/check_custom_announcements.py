"""Custom image handling, flexible announcements, and upgrade compatibility."""
from pathlib import Path
import tempfile,hashlib,subprocess,sys,time
from unittest.mock import patch
from PySide6.QtCore import Qt,QSettings
from PySide6.QtGui import QImage,QColor,QImageReader
from PySide6.QtWidgets import QApplication
from PyInstaller.archive.readers import CArchiveReader
from screencue.app import Settings,user_settings_path
from screencue.branding import compose,wordmark

app=QApplication([]);app.setQuitOnLastWindowClosed(False)
root=Path(__file__).resolve().parents[1]
zip_path=root/'release/ScreenCue-0.1.0-beta-windows-x64.zip'
zip_hash=hashlib.sha256(zip_path.read_bytes()).hexdigest()
user_path=user_settings_path()
user_hash=hashlib.sha256(user_path.read_bytes()).hexdigest() if user_path.exists() else None
# Compare original default renderer from the already-built beta to the revision.
archive=CArchiveReader(str(root/'release/ScreenCue/ScreenCue.exe')).open_embedded_archive('PYZ.pyz')
old={'__file__':str(root/'branding.py'),'__name__':'original_branding'}
exec(archive.extract('branding'),old)
for index,text in [(0,'tiny.cc/introVRt'),(1,'Example movie')]:
    assert compose(index,text)==old['compose'](index,text), 'Built-in default appearance changed'

with tempfile.TemporaryDirectory() as directory:
    folder=Path(directory);profile=folder/'profile/settings.ini';profile.parent.mkdir()
    prefs=QSettings(str(profile),QSettings.Format.IniFormat)
    legacy={'content/movie':'Retained movie','content/url':'tiny.cc/introVRt','overlay1/width':220,
            'overlay2/width':324,'overlay1/opacity':90,'overlay2/opacity':74,
            'overlay1/anchor':'bottom left','overlay2/anchor':'bottom left','overlay1/horizontal':6,
            'overlay2/vertical':6,'overlay1/url_size':142,'overlay2/url_size':127,
            'appearance/up_next_color':'#65e5ff','overlay1/animation':'Slide + fade',
            'overlay2/animation':'Slide + fade','schedule/up_next_enabled':True}
    for key,value in legacy.items():prefs.setValue(key,value)
    prefs.sync()
    source=folder/'source.png'
    image=QImage(120,80,QImage.Format.Format_ARGB32);image.fill(Qt.GlobalColor.transparent)
    # Transparent border, semitransparent interior and distinct-color corner marks.
    for y in range(10,70):
        for x in range(10,110):image.setPixelColor(x,y,QColor(30,180,90,128))
    image.setPixelColor(10,10,QColor(255,0,0,255));image.setPixelColor(109,69,QColor(0,0,255,255))
    assert image.save(str(source));source_bytes=source.read_bytes()
    # The complete custom-art rectangle is painted as-is, including transparent padding.
    custom=compose(0,'tiny.cc/introVRt',image,custom_logo=True)
    fitted=image.scaled(640,320,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation)
    from PySide6.QtGui import QPainter
    expected=QImage(fitted.size(),QImage.Format.Format_ARGB32);expected.fill(Qt.GlobalColor.transparent)
    painter=QPainter(expected);painter.drawImage(0,0,fitted);painter.end()
    x=(custom.width()-fitted.width())//2
    assert custom.copy(x,0,fitted.width(),fitted.height()).convertToFormat(QImage.Format.Format_RGBA8888)==expected.convertToFormat(QImage.Format.Format_RGBA8888)
    portrait=QImage(70,700,QImage.Format.Format_ARGB32);portrait.fill(QColor('#e49c31'))
    assert portrait.save(str(folder/'portrait.jpg'))
    webp=folder/'image.webp';assert image.save(str(webp),'WEBP')
    w=Settings(app,profile);w.tick_timer.stop();w.show()
    assert w.heading_input.text()=='UP NEXT' and w.movie_input.text()=='Retained movie'
    for key,value in legacy.items():assert str(w.preferences.value(key)).lower()==str(value).lower()
    assert not any(o.custom_logo for o in w.overlays)
    deadlines=w.timeline.deadlines.copy();w.preview(0);w.tick_timer.stop()
    with patch('app.QFileDialog.getOpenFileName',return_value=(str(source),'Images')):
        w.choose_image(0)
    copied=profile.parent/w.image_choices[0]
    assert copied.is_file() and copied.read_bytes()==source_bytes
    assert not Path(w.image_choices[0]).is_absolute()
    source.unlink()
    assert w.overlays[0].custom_logo and not w.overlays[1].custom_logo
    assert w.overlays[0].logo.size()==image.size() and w.overlays[0].logo.pixelColor(0,0).alpha()==0
    assert w.overlays[0].logo.pixelColor(20,20)==QColor(30,180,90,128)
    assert not w.image_thumbnails[0].pixmap().isNull()
    assert w.overlays[0].isVisible()
    # Both uses the managed copy, not the deleted original.
    w.use_image_for_both(0)
    assert w.image_choices[0]==w.image_choices[1]
    assert all(o.custom_logo and o.logo.size()==image.size() for o in w.overlays)
    # JPEG, WebP, and extreme proportions fit complete artwork in independent rows.
    assert w.select_image_file(0,folder/'portrait.jpg')
    assert w.overlays[0].logo.width()/w.overlays[0].logo.height()==0.1
    assert w.overlays[0].rendered.height()<app.primaryScreen().geometry().height()
    assert w.select_image_file(1,webp)
    for index in (0,1):
        original=w.overlays[index].logo.copy()
        for size in (120,240,480):
            w.size_sliders[index].setValue(size)
            assert w.overlays[index].logo==original
            assert w.overlays[index].composition.hasAlphaChannel()
    # Extreme size/URL combinations fit on screen without clipping the artwork or rows.
    for index in (0,1):
        w.size_sliders[index].setValue(1000)
        w.url_size_sliders[index].setValue(300)
        overlay=w.overlays[index]
        assert overlay.rendered.width()<=app.primaryScreen().geometry().width()
        assert overlay.rendered.height()<=app.primaryScreen().geometry().height()
    # Invalid selection/cancel retains current art and preferences; errors stay local.
    invalid=folder/'invalid.png';invalid.write_text('Not an image')
    before=w.image_choices.copy()
    with patch('app.QMessageBox.warning') as warning:
        assert not w.select_image_file(0,invalid)
        assert warning.called
    assert w.image_choices==before
    with patch('app.QFileDialog.getOpenFileName',return_value=('','')):w.choose_image(0)
    assert w.image_choices==before
    w.set_image_choice(0,'')
    assert not w.overlays[0].custom_logo and w.overlays[1].custom_logo
    assert w.overlays[0].logo==wordmark()
    assert w.select_image_file(0,webp)
    w.heading_input.setText('MOVIE VOTING');w.movie_input.setText('Suggest and vote in Discord')
    assert w.overlays[1].heading_text=='MOVIE VOTING'
    assert w.timeline.movie_title=='Suggest and vote in Discord'
    assert w.timeline.deadlines==deadlines and w.timeline.state=='stopped'
    # Disabled announcements still test the current content without enabling schedules.
    w.hide_overlays();w.enable_up_next.setChecked(False);w.test_both()
    started=w.timeline.last;w.timeline.advance(started+5.3);w.render_timeline()
    assert w.timeline.display_active.index==1 and w.overlays[1].temporary_title is None
    assert w.overlays[1].heading_text=='MOVIE VOTING' and w.overlays[1].subtitle=='Suggest and vote in Discord'
    assert not w.enable_up_next.isChecked()
    w.hide_overlays();w.movie_input.setText('');w.test_both();started=w.timeline.last
    w.timeline.advance(started+5.3);w.render_timeline()
    assert w.overlays[1].temporary_title=='Example movie title.'
    assert w.preferences.value('content/movie')=='' and not w.movie_input.text()
    w.hide_overlays();w.movie_input.setText('Suggest and vote in Discord')
    choices=w.image_choices.copy();w.cleanup()
    child='''
import sys
from PySide6.QtWidgets import QApplication
from screencue.app import Settings
app=QApplication([]);w=Settings(app,sys.argv[1])
assert w.heading_input.text()=='MOVIE VOTING'
assert w.movie_input.text()=='Suggest and vote in Discord'
assert all(o.custom_logo for o in w.overlays)
assert w.image_choices[0]==w.image_choices[1]
assert w.overlays[0].logo.hasAlphaChannel()
assert not w.enable_up_next.isChecked()
w.cleanup()
'''
    subprocess.run([sys.executable,'-c',child,str(profile)],check=True)
    # Missing/invalid managed files fall back without changing a retained setting.
    for choice in choices:(profile.parent/choice).unlink(missing_ok=True)
    missing=Settings(app,profile);missing.tick_timer.stop()
    assert all(not o.custom_logo for o in missing.overlays)
    assert all('unavailable' in label.text().lower() for label in missing.image_labels)
    with patch('app.QMessageBox.warning') as warning:
        missing.use_image_for_both(0)
        assert warning.called
    corrupt=profile.parent/choices[0]
    corrupt.write_bytes(b'Broken managed image')
    missing.load_overlay_image(0)
    assert not missing.overlays[0].custom_logo and 'unavailable' in missing.image_labels[0].text().lower()
    missing.set_image_choice(0,'');missing.set_image_choice(1,'')
    assert all(not o.custom_logo for o in missing.overlays)
    missing.cleanup()
assert hashlib.sha256(zip_path.read_bytes()).hexdigest()==zip_hash
assert (hashlib.sha256(user_path.read_bytes()).hexdigest() if user_path.exists() else None)==user_hash
print('PASS: unchanged built-in appearance and old settings; PNG/JPEG/WebP; copied unchanged bytes; moved source; alpha/colors/proportions; own/both choices; thumbnails; invalid/cancel/missing fallback; restore defaults; announcement editing/current test content; blank test placeholder never saved; persistence; ZIP untouched')
