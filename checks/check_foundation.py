"""Focused real-window check; does not open any other application."""
import ctypes
from ctypes import wintypes
from PySide6.QtWidgets import QApplication, QSystemTrayIcon
from PySide6.QtCore import Qt
import tempfile
from pathlib import Path
from screencue.app import Settings
from PySide6.QtTest import QTest

app = QApplication([])
app.setQuitOnLastWindowClosed(False)
temporary_preferences = tempfile.TemporaryDirectory()
window = Settings(app, Path(temporary_preferences.name) / 'settings.ini')
window.tick_timer.stop()
window.show()
window.raise_()
window.activateWindow()
QTest.qWait(300)
app.processEvents()
assert window.isVisible()
assert QSystemTrayIcon.isSystemTrayAvailable(), 'Windows tray unavailable'
assert window.tray.isVisible()
user32 = ctypes.windll.user32
user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.GetWindowLongW.restype = ctypes.c_long
user32.WindowFromPoint.argtypes = [wintypes.POINT]
user32.WindowFromPoint.restype = wintypes.HWND
user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
user32.GetAncestor.restype = wintypes.HWND
for overlay in window.overlays:
    # Compare native hit testing before and after showing the overlay.
    overlay.move(window.pos())
    handle = int(overlay.winId())
    client = wintypes.RECT()
    user32.GetClientRect(wintypes.HWND(handle), ctypes.byref(client))
    center = (max(1, client.right // 2), max(1, client.bottom // 2))
    baseline_point = wintypes.POINT(*center)
    user32.ClientToScreen(wintypes.HWND(handle), ctypes.byref(baseline_point))
    baseline_hit = user32.WindowFromPoint(baseline_point)
    overlay.show()
    QTest.qWait(200)
    app.processEvents()
    handle = int(overlay.winId())
    styles = user32.GetWindowLongW(handle, -20)
    assert styles & 0x8, 'Missing topmost style'
    assert styles & 0x20, 'Missing click-through style'
    assert styles & 0x80000, 'Missing layered transparency style'
    point = overlay.mapToGlobal(overlay.rect().center())
    native_point = wintypes.POINT(*center)
    user32.ClientToScreen(wintypes.HWND(handle), ctypes.byref(native_point))
    hit = user32.WindowFromPoint(native_point)
    assert hit == baseline_hit and hit != handle, 'Overlay intercepted native hit testing'
    assert overlay.testAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
    assert not overlay.grab().isNull()
    overlay.hide()
    app.processEvents()
print('PASS: settings, tray, both overlay renders, native topmost/transparency, click-through to underlying window')
window.close()
app.processEvents()
assert not window.isVisible()
assert window.tray.isVisible()
window.open_settings()
app.processEvents()
assert window.isVisible()
window.hide_overlays()
assert all(not item.isVisible() for item in window.overlays)
window.cleanup()
assert not window.tray.isVisible()
print('PASS: close-to-tray, reopen settings, hide overlays, cleanup')





# Trigger the actual tray Quit action while the event loop is running.
from PySide6.QtCore import QTimer
window.tray.show()
quit_action = window.tray.contextMenu().actions()[-1]
QTimer.singleShot(0, quit_action.trigger)
assert app.exec() == 0
assert not window.tray.isVisible()
assert all(not overlay.isVisible() for overlay in window.overlays)
print('PASS: tray Quit exits event loop and removes overlays/tray')

temporary_preferences.cleanup()
