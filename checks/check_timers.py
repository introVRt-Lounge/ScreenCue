"""Deterministic shortened-interval checks plus a real Qt timer/fade check."""
import tempfile
import time
from pathlib import Path
from screencue.timing import Timeline


def timeline(intervals=(3, 9), durations=(0.8, 1), gap=0.2, fade=0.15):
    t = Timeline(intervals, durations, gap, fade)
    t.movie_title = 'Test movie'
    t.advance(0)
    t.start()
    return t


t = timeline()
t.advance(2.99)
assert t.active is None
t.advance(3)
assert t.active.index == 0 and t.deadlines == [6, 9]
t.advance(3.2)
assert t.opacity_factor() == 1
t.advance(3.75)
assert 0 < t.opacity_factor() < 1
t.advance(3.81)
assert t.active is None
# At the common due time, logo wins, followed by UP NEXT after the gap.
t.hide_all()
t.advance(9)
assert t.active.index == 0 and t.queue == [1]
assert t.deadlines == [12, 18]
t.advance(9.81)
assert t.active is None and t.queue == [1]
t.advance(10.0)
assert t.active is None
t.advance(10.02)
assert t.active.index == 1 and t.deadlines == [12, 18]
# Hide All clears current/queued work, preserving running countdowns.
t.hide_all()
assert t.active is None and not t.queue and t.state == 'running'
assert t.deadlines == [12, 18]
t.advance(12)
assert t.active.index == 0
# Dismiss a collision while its second appearance is still queued.
queued = timeline()
queued.advance(9)
assert queued.active.index == 0 and queued.queue == [1]
queued.hide_all()
queued.advance(10.5)
assert not queued.active and not queued.queue
assert queued.state == 'running' and queued.deadlines == [12, 18]
# Pause freezes countdowns and scheduled fades; resume keeps remaining time.
t.advance(12.05)
t.pause_resume()
remaining, age = t.remaining(0), t.active.age
t.advance(100)
assert t.remaining(0) == remaining and t.active.age == age
t.pause_resume()
t.advance(100.1)
assert abs(t.remaining(0) - (remaining - 0.1)) < 1e-8
t.reset()
assert t.state == 'stopped' and t.deadlines == [3, 9] and not t.active
t.advance(120)
t.start()
t.advance(122.99)
assert not t.active
t.advance(123)
assert t.active.index == 0
# Preview has no effect on deadlines, and a due event preempts it.
t = timeline()
t.advance(2.9)
assert t.preview(1)
assert t.deadlines == [3, 9]
t.advance(3)
assert t.active.index == 0 and not t.active.preview
assert not t.preview(1)
assert t.deadlines == [6, 9]
# Blank title skips both due and already queued UP NEXT.
t = timeline()
t.movie_title = '   '
assert not t.preview(1)
t.advance(9)
assert t.active.index == 0 and not t.queue and t.deadlines == [12, 18]
t = timeline()
t.advance(9)
t.movie_title = ''
t.advance(9.81)
t.advance(10.02)
assert not t.active and not t.queue
# Changing one interval resets only that countdown; overdue cycles do not flood the queue.
t = timeline()
t.advance(1)
t.set_interval(0, 4)
assert t.deadlines == [5, 9]
t.advance(100)
assert len(t.queue) <= 1 and t.deadlines[0] > 100 and t.deadlines[1] > 100
print('PASS: full intervals, independent cadence, collision order/gap, pause/resume/reset, previews, blank title, Hide All, missed cycles')

from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from screencue.app import Settings
app = QApplication([])
app.setQuitOnLastWindowClosed(False)
with tempfile.TemporaryDirectory() as folder:
    w = Settings(app, Path(folder) / 'settings.ini')
    assert [s.value() for s in w.interval_inputs] == [15, 45]
    assert [s.value() for s in w.duration_inputs] == [15, 20]
    w.movie_input.setText('Short interval check')
    w.opacity_sliders[0].setValue(40)
    w.opacity_sliders[1].setValue(70)
    w.timeline.intervals = [0.5, 1.5]
    w.timeline.durations = [0.25, 0.3]
    w.timeline.fade = 0.08
    w.timeline.gap = 0.1
    w.reset_timers()
    w.show()
    w.start_button.click()
    QTest.qWait(250)
    assert not w.timeline.active
    samples = []
    started = time.monotonic()
    while time.monotonic() - started < 2.3:
        QTest.qWait(20)
        active = w.timeline.active
        if active:
            overlay = w.overlays[active.index]
            assert overlay.isVisible()
            image = overlay.grab().toImage()
            alpha = max(image.pixelColor(x, y).alpha()
                        for y in range(image.height()) for x in range(image.width()))
            assert alpha <= round(overlay.selected_opacity * 255) + 1
            assert any(image.pixelColor(x,y).alpha() == 0 for y in range(image.height()) for x in range(image.width()))
            samples.append((active.index, overlay.fade_factor, alpha))
    assert {index for index, _, _ in samples} == {0, 1}
    assert any(0 < factor < 1 and alpha > 0 for _, factor, alpha in samples)
    w.pause_button.click()
    remaining = [w.timeline.remaining(i) for i in range(2)]
    QTest.qWait(120)
    assert remaining == [w.timeline.remaining(i) for i in range(2)]
    w.pause_button.click()
    assert w.timeline.state == 'running'
    w.hide_overlays()
    assert not w.timeline.active and not w.timeline.queue and w.timeline.state == 'running'
    w.reset_button.click()
    assert w.timeline.state == 'stopped'
    # Restore defaults and verify controls/model agree before closing the test instance.
    w.timeline.intervals = [900, 2700]
    w.timeline.durations = [15, 20]
    w.timeline.fade = 0.6
    w.timeline.gap = 1.0
    w.reset_timers()
    assert [w.timeline.remaining(i) for i in range(2)] == [900, 2700]
    assert w.timeline.durations == [15, 20]
    w.cleanup()
print('PASS: real Qt ticks/buttons, fades capped by saved opacity, transparent corners; production defaults restored')
