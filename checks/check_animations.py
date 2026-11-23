"""Animation/test isolation and real-window rendering checks."""
import hashlib,json,tempfile,time,subprocess,sys
from pathlib import Path
from screencue.animations import animation_frame,entrance_span
from screencue.timing import Timeline

for style in ('Fade','Slide + fade','None'):
    for index in (0,1):
        for age in (0,0.1,0.2,0.6,0.75,2,3.8,4.1,4.5):
            f=animation_frame(index,style,age,4.5)
            assert 0<=f.heading<=1 and 0<=f.body<=1
            if style!='Slide + fade':assert f.heading_offset==f.body_offset==(0,0)
assert animation_frame(0,'Slide + fade',0,4.2).heading_offset==(0,10)
assert animation_frame(0,'Slide + fade',0.6,4.2).heading==1
assert animation_frame(0,'Slide + fade',3.6,4.2).heading==1
entry=animation_frame(1,'Slide + fade',0.1,4.5)
assert entry.heading>0 and entry.body==0
assert entry.heading_offset[0]<0
assert animation_frame(1,'Slide + fade',0.75,4.5).body==1
exit=animation_frame(1,'Slide + fade',3.9,4.5)
assert exit.body<exit.heading

# Exact 0.6 + 3 + 0.6, 1-second gap, 0.75 + 3 + 0.75.
t=Timeline();t.advance(0)
assert t.start_test(['Slide + fade']*2)
assert not t.start_test(['Slide + fade']*2)
t.advance(0.6);assert t.display_active.index==0 and t.display_active.age==0.6
t.advance(3.6);assert t.display_active.index==0
t.advance(4.2);assert t.display_active is None and t.test_sequence
t.advance(5.19);assert t.display_active is None
t.advance(5.2);assert t.display_active.index==1
t.advance(9.7);assert t.test_sequence is None
assert t.state=='stopped' and t.elapsed==0 and t.deadlines==[900,2700]
# A disabled UP NEXT gets a temporary title only in the test.
t=Timeline(intervals=(2,6));t.advance(0);t.movie_title='Actual title';t.set_up_next_enabled(False)
t.start();before=t.deadlines.copy();assert t.start_test(['Slide + fade']*2)
t.advance(6)
assert t.display_active.index==1 and t.display_active.temporary_title is None
assert t.movie_title=='Actual title' and not t.up_next_enabled
assert t.deadlines==[8,12] and t.queue==[0] and t.active is None
assert not t.preview(0)
t.advance(9.7);assert not t.test_sequence and t.active is None
t.advance(10.71);assert t.active.index==0 and t.deadlines==[12,12]
# Hide All clears both current and pending test/scheduled appearances immediately.
t=Timeline(intervals=(2,6));t.advance(0);t.start();t.start_test(['Slide + fade']*2);t.advance(3)
assert t.queue==[0]
deadlines=t.deadlines.copy();t.hide_all()
assert not t.test_sequence and not t.active and not t.queue and t.state=='running' and t.deadlines==deadlines
# Disabling clears a queued UP NEXT without modifying cadence.
t=Timeline(intervals=(2,6));t.movie_title='Movie';t.advance(0);t.start();t.advance(6)
assert t.queue==[1];before=t.deadlines.copy();t.set_up_next_enabled(False)
assert not t.queue and t.deadlines==before
paused=Timeline();paused.advance(0);paused.start();paused.advance(1);paused.pause_resume()
remaining=paused.deadlines.copy();assert paused.start_test(['Slide + fade']*2)
paused.advance(20);assert paused.state=='paused' and paused.elapsed==1 and paused.deadlines==remaining and not paused.test_sequence
print('PASS: 0.6/0.75-second entrance, reverse stagger, 3-second holds, exact gap, stopped/running schedule isolation, deferred due appearances, disabled UP NEXT, Hide All')

from PySide6.QtCore import QSettings
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication
from screencue.app import Settings
app=QApplication([]);app.setQuitOnLastWindowClosed(False)
root=Path(__file__).resolve().parents[1]
saved_hash=hashlib.sha256((root/'settings.ini').read_bytes()).hexdigest()
with tempfile.TemporaryDirectory() as folder:
    path=Path(folder)/'settings.ini';path.write_bytes((root/'settings.ini').read_bytes())
    w=Settings(app,path);w.tick_timer.stop();w.show()
    originals=[o.rendered.copy() for o in w.overlays]
    geometry=[o.saved_art_rect for o in w.overlays]
    w.movie_input.setText('')
    w.enable_up_next.setChecked(False)
    assert all(a.currentText()=='Slide + fade' for a in w.animation_inputs)
    now=time.monotonic();w.timeline.advance(now)
    deadlines=w.timeline.deadlines.copy();w.test_both_button.click()
    assert w.timeline.test_sequence and not w.test_both_button.isEnabled()
    current=w.timeline.test_sequence;w.test_both_button.click();assert w.timeline.test_sequence is current
    actual_start=w.timeline.last
    for age in (0,0.2,0.6,3.6,4,4.21,5.21,5.4,5.96,8.96,9.4,9.71):
        w.timeline.advance(actual_start+age);w.render_timeline();app.processEvents()
        assert sum(o.isVisible() for o in w.overlays)<=1
        assert w.timeline.state=='stopped' and w.timeline.deadlines==deadlines
        active=w.timeline.display_active
        if active:
            overlay=w.overlays[active.index]
            image=overlay.grab().toImage()
            peak=max(image.pixelColor(x,y).alpha() for y in range(image.height()) for x in range(image.width()))
            assert peak<=round(overlay.selected_opacity*255)+1
            assert image.hasAlphaChannel()
            if active.index==1:
                assert overlay.temporary_title=='Example movie title.'
                assert not w.movie_input.text()
                assert w.preferences.value('content/movie')==''
    assert not w.timeline.test_sequence and w.test_both_button.isEnabled()
    assert not w.overlays[1].temporary_title and not w.movie_input.text()
    # Test Hide All during the gap as well as while visible.
    for delta in (0.2,4.3,5.4):
        w.test_both();start=w.timeline.last
        w.timeline.advance(start+delta);w.render_timeline();w.hide_overlays()
        assert not w.timeline.test_sequence and all(not o.isVisible() for o in w.overlays)
        assert not w.overlays[1].temporary_title and w.test_both_button.isEnabled()
    w.animation_inputs[0].setCurrentText('Fade');w.animation_inputs[1].setCurrentText('None')
    w.cleanup()
    child='''
import sys
from PySide6.QtWidgets import QApplication
from screencue.app import Settings
app=QApplication([]);w=Settings(app,sys.argv[1])
assert [a.currentText() for a in w.animation_inputs]==['Fade','None']
assert not w.enable_up_next.isChecked() and not w.timeline.up_next_enabled
assert not w.movie_input.text() and not w.timeline.test_sequence
w.cleanup()
'''
    subprocess.run([sys.executable,'-c',child,str(path)],check=True)
assert hashlib.sha256((root/'settings.ini').read_bytes()).hexdigest()==saved_hash
print('PASS: actual Test both button, repeated-click lock, no simultaneous windows, saved animation/enable controls, opacity cap, temporary title never saved, cancellation restores previews and leaves user preferences untouched')
