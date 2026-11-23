"""Native preview placement, sizing, composition, and persistence checks."""
import tempfile
import subprocess
import sys
from pathlib import Path
from PySide6.QtCore import QRect, QSize
from PySide6.QtGui import QImage, QColor
from PySide6.QtWidgets import QApplication
from screencue.app import Settings
from screencue.branding import anchored_rect, tight_image, wordmark, compose

app = QApplication([])
app.setQuitOnLastWindowClosed(False)
area = QRect(-1920, -180, 1920, 1080)
for corner, expected in [('top left', (-1920, -180)), ('top right', (-220, -180)),
                         ('bottom left', (-1920, 790)), ('bottom right', (-220, 790))]:
    assert anchored_rect(area, QSize(220, 110), corner, 0, 0).topLeft().toTuple() == expected
# Trim padding without altering source holes or partial alpha.
padded = QImage(40, 30, QImage.Format.Format_ARGB32)
padded.fill(0)
padded.setPixelColor(10, 5, QColor(255, 255, 255, 128))
padded.setPixelColor(30, 24, QColor(255, 255, 255, 255))
trim = tight_image(padded)
assert trim.size() == QSize(21, 20)
assert trim.pixelColor(0, 0).alpha() == 128
assert trim.pixelColor(5, 5).alpha() == 0
logo = wordmark()
assert logo.hasAlphaChannel()
alpha = bytes(logo.convertToFormat(QImage.Format.Format_RGBA8888).constBits())[3::4]
assert 0 in alpha and 255 in alpha and any(0 < a < 255 for a in alpha)
with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / 'preferences.ini'
    w = Settings(app, path)
    w.tick_timer.stop()
    w.show()
    assert w.url_input.text() == ''
    assert w.brand_preset == 'screencue'
    assert [s.value() for s in w.size_sliders] == [220, 240]
    assert [s.value() for s in w.horizontal_inputs] == [6, 6]
    w.lineup_widget._add_blank()
    w.lineup_widget.title_edit.setText('Test Movie')
    w.lineup_widget._apply_editor()
    w.update_content()
    deadlines = w.timeline.deadlines.copy()
    for index, overlay in enumerate(w.overlays):
        overlay.show()
        for corner in ['Top left', 'Top right', 'Bottom left', 'Bottom right']:
            w.anchor_inputs[index].setCurrentText(corner)
            for x, y in [(0, 0), (13, 27)]:
                w.horizontal_inputs[index].setValue(x)
                w.vertical_inputs[index].setValue(y)
                app.processEvents()
                screen = app.primaryScreen().geometry()
                expected = anchored_rect(screen, overlay.size(), corner.lower(), x, y)
                assert overlay.geometry() == expected
                assert overlay.isVisible()
        ratio = overlay.composition.width() / overlay.composition.height()
        for width in (60, 120, 220, 480, 1000):
            w.size_sliders[index].setValue(width)
            app.processEvents()
            expected_width = overlay.composition.width() * width / int(overlay.composition.text('layout_width'))
            assert overlay.isVisible() and abs(overlay.width() - expected_width) <= 2
            assert abs(overlay.height() - overlay.width() / ratio) <= 2
            image = overlay.rendered
            # Tight visible bounds touch all four window edges.
            assert any(image.pixelColor(0, y).alpha() for y in range(image.height()))
            assert any(image.pixelColor(image.width() - 1, y).alpha() for y in range(image.height()))
            assert any(image.pixelColor(x, 0).alpha() for x in range(image.width()))
            assert any(image.pixelColor(x, image.height() - 1).alpha() for x in range(image.width()))
        w.size_sliders[index].setValue((180, 260)[index])
        w.anchor_inputs[index].setCurrentText(('Top left', 'Bottom right')[index])
        w.horizontal_inputs[index].setValue((3, 9)[index])
        w.vertical_inputs[index].setValue((4, 12)[index])
    assert w.timeline.deadlines == deadlines and w.timeline.state == 'stopped'
    # Editing the shared URL affects both overlays; movie editing affects UP NEXT only.
    logo_before = w.overlays[0].rendered.copy()
    up_before = w.overlays[1].rendered.copy()
    w.url_input.setText('tiny.cc/edited')
    assert w.overlays[0].rendered != logo_before
    assert w.overlays[1].rendered != up_before
    logo_after = w.overlays[0].rendered.copy()
    w.lineup_widget.title_edit.setText('Different Movie')
    w.lineup_widget._apply_editor()
    w.update_content()
    assert w.overlays[0].rendered == logo_after
    assert w.overlays[1].rendered != up_before
    # Export lounge-preset compositions for visual review (explicit wordmark).
    compose(0, 'tiny.cc/introVRt', wordmark()).save('assets/preview-logo-original-v4-test.png')
    compose(1, 'Movie Title', wordmark(), 'tiny.cc/introVRt').save('assets/preview-up-next-original-v4-test.png')
    w.cleanup()
    child = '''
import sys
from PySide6.QtWidgets import QApplication
from screencue.app import Settings
app = QApplication([])
w = Settings(app, sys.argv[1])
assert [s.value() for s in w.size_sliders] == [180, 260]
assert [s.value() for s in w.horizontal_inputs] == [3, 9]
assert [s.value() for s in w.vertical_inputs] == [4, 12]
assert [s.currentText() for s in w.anchor_inputs] == ['Top left', 'Bottom right']
assert w.url_input.text() == 'tiny.cc/edited'
assert w.lineup.movies and w.lineup.movies[0].title == 'Different Movie'
w.cleanup()
'''
    subprocess.run([sys.executable, '-c', child, str(path)], check=True)
print('PASS: four corners, zero/nonzero offsets, negative screen coordinates, live proportional sizing, trimmed alpha bounds, independent content, saved placement across launches')
