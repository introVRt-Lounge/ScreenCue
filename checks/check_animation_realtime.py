"""Real-time end-to-end test at production animation/hold/gap timings."""
import tempfile,time
from pathlib import Path
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from PySide6.QtGui import QImage,QPainter
from PySide6.QtCore import Qt
from screencue.app import Settings
app=QApplication([]);app.setQuitOnLastWindowClosed(False)
with tempfile.TemporaryDirectory() as folder:
    w=Settings(app,Path(folder)/'settings.ini')
    w.movie_input.setText('Example movie title');w.show()
    w.opacity_sliders[0].setValue(55);w.opacity_sliders[1].setValue(65)
    w.test_both_button.click()
    started=time.monotonic();seen=set();verified=set();had_gap=False
    while time.monotonic()-started<10.2:
        QTest.qWait(20)
        active=w.timeline.display_active
        assert sum(o.isVisible() for o in w.overlays)<=1
        assert w.timeline.state=='stopped' and w.timeline.elapsed==0 and w.timeline.deadlines==[900,2700]
        if w.timeline.test_sequence and active is None:had_gap=True
        if active:
            seen.add(active.index)
            overlay=w.overlays[active.index]
            if 1<active.age<2 and active.index not in verified:
                actual=overlay.grab().toImage()
                dpr=actual.devicePixelRatio()
                margin=round(overlay.motion_margin*dpr)
                actual=actual.copy(margin,margin,round(overlay.rendered.width()*dpr),round(overlay.rendered.height()*dpr))
                if dpr!=1:
                    actual=actual.scaled(overlay.rendered.size(),Qt.AspectRatioMode.IgnoreAspectRatio,Qt.TransformationMode.SmoothTransformation)
                expected=QImage(overlay.rendered.size(),QImage.Format.Format_ARGB32);expected.fill(Qt.GlobalColor.transparent)
                painter=QPainter(expected);painter.setOpacity(overlay.selected_opacity);painter.drawImage(0,0,overlay.rendered);painter.end()
                # Compare the settled design, allowing native alpha-compositing roundoff.
                actual=actual.convertToFormat(QImage.Format.Format_RGBA8888)
                expected=expected.convertToFormat(QImage.Format.Format_RGBA8888)
                a=bytes(actual.constBits());b=bytes(expected.constBits())
                diffs=[abs(x-y) for x,y in zip(a,b)]
                assert sum(diffs)/len(diffs)<3, 'Settled artwork differs from static design' 
                verified.add(active.index)
    assert seen==verified=={0,1} and had_gap
    assert not w.timeline.test_sequence and w.test_both_button.isEnabled()
    assert all(not o.isVisible() and o.motion_margin==0 for o in w.overlays)
    w.cleanup()
print('PASS: full real-time 9.7-second test, both production animations/holds/gap, no overlap, stopped schedules unchanged, settled design preserved within native compositing roundoff, automatic completion')
