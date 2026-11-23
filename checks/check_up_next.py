"""Focused regression check for the text-only UP NEXT refinement."""
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QImage
from screencue.branding import compose, signature_wordmark, ASSETS
app=QApplication([])
def rgba(image):
    return image.convertToFormat(QImage.Format.Format_RGBA8888)
assert rgba(compose(0, 'tiny.cc/introVRt')) == rgba(QImage(str(ASSETS / 'preview-logo-readability-v2-reference.png')))
blank=QImage(20,20,QImage.Format.Format_ARGB32)
blank.fill(0)
assert compose(1, 'Movie Title', blank) == compose(1, 'Movie Title')
image=compose(1, 'Movie Title')
assert signature_wordmark().height() < 32
assert signature_wordmark().width() < image.width()
assert image.height() < 180
assert compose(1, 'Movie Title', url='changed.example') != image
assert image.hasAlphaChannel()
assert image.save(str(ASSETS / 'preview-up-next-readability-v2-test.png'))
print('PASS: invitation unchanged; text-only UP NEXT signature; transparent compact layout')
