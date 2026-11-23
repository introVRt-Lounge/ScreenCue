"""Appearance checks use temporary preferences and real Qt rendering."""
import subprocess
import sys
import tempfile
from pathlib import Path
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QSettings
from PySide6.QtGui import QPixmap, QColor, QPainter
from screencue.app import Settings

app = QApplication([])
app.setQuitOnLastWindowClosed(False)

def pixels(overlay):
    app.processEvents()
    image = overlay.grab().toImage()
    return image, [image.pixelColor(x, y).alpha()
                   for y in range(image.height()) for x in range(image.width())]

with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / 'settings.ini'
    window = Settings(app, path)
    window.tick_timer.stop()
    window.show()
    for index, overlay in enumerate(window.overlays):
        overlay.show()
        slider = window.opacity_sliders[index]
        slider.setValue(100)
        image, full = pixels(overlay)
        assert max(full) == 255
        assert any(image.pixelColor(x,y).alpha() == 0 for y in range(image.height()) for x in range(image.width()))
        assert sum(a > 0 for a in full) < len(full) * 0.7, 'Unexpected background panel'
        slider.setValue(50)
        _, half = pixels(overlay)
        assert 125 <= max(half) <= 129
        assert all(b == 0 for a, b in zip(full, half) if a == 0)
        slider.setValue(0)
        _, invisible = pixels(overlay)
        assert max(invisible) == 0
        slider.setValue(40)
        overlay.fade_factor = 0.5
        _, faded = pixels(overlay)
        assert 49 <= max(faded) <= 53, 'Fade exceeded selected opacity'
        overlay.fade_factor = 1.0
        _, restored = pixels(overlay)
        assert 100 <= max(restored) <= 104
        # Every transparent hole in the composed artwork must remain clear.
        source = overlay.rendered
        for y in range(image.height()):
            for x in range(image.width()):
                sx = min(source.width() - 1, int(x / image.devicePixelRatio()))
                sy = min(source.height() - 1, int(y / image.devicePixelRatio()))
                if source.pixelColor(sx, sy).alpha() == 0:
                    assert image.pixelColor(x, y).alpha() == 0
        overlay.hide()
    window.opacity_sliders[0].setValue(23)
    window.opacity_sliders[1].setValue(81)
    window.cleanup()
    # A fresh interpreter verifies persistence across launches, not cached settings.
    child = '''
import sys
from PySide6.QtWidgets import QApplication
from screencue.app import Settings
app = QApplication([])
w = Settings(app, sys.argv[1])
assert [s.value() for s in w.opacity_sliders] == [23, 81]
assert [o.selected_opacity for o in w.overlays] == [0.23, 0.81]
w.cleanup()
'''
    subprocess.run([sys.executable, '-c', child, str(path)], check=True)
print('PASS: both overlays have clear backgrounds; live 0/50/100% opacity; logo alpha; fade multiplier; independent saved values across launches')
