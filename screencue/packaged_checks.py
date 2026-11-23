"""Optional local self-check of the actual frozen application. No network or telemetry."""
import json,time,sys,struct
from pathlib import Path
from PySide6.QtCore import Qt,QTimer,QSettings
from PySide6.QtTest import QTest
from PySide6.QtGui import QFontInfo,QImage,QColor
from .app import Settings,user_settings_path
from .typography_v3 import overlay_font


def run_package_checks(app,args):
    if len(args)!=3 or args[0] not in ('first','relaunch'):
        return 2
    phase,profile_arg,report_arg=args
    profile=Path(profile_arg);report=Path(report_arg)
    results=[]
    def check(value,message):
        if not value:raise AssertionError(message)
        results.append(message)
    try:
        check(bool(getattr(sys,'frozen',False)),'Running the frozen standalone executable')
        check(struct.calcsize('P')==8,'Windows x64 process')
        check(user_settings_path().name=='settings.ini' and user_settings_path().parent.name=='ScreenCue','Production preferences use the Windows user profile')
        w=Settings(app,profile);w.show();QTest.qWait(200)
        check(w.windowTitle()=='ScreenCue — Settings','ScreenCue application name')
        check(QFontInfo(overlay_font(42)).family()=='Oxanium','Bundled offline Oxanium font')
        if phase=='first':
            check(not w.movie_input.text(),'Fresh tester profile contains no saved movie title')
            check(w.heading_input.text()=='UP NEXT' and not any(w.image_choices),'Fresh profile has default heading and built-in artwork only')
            check(w.url_input.text()=='','Fresh profile starts with an empty house URL')
            check(w.brand_preset=='screencue','Fresh profile uses the neutral ScreenCue brand preset')
            # Image fixtures are generated inside the isolated test profile, never bundled.
            fixture=profile.parent/'custom.png'
            image=QImage(120,80,QImage.Format.Format_ARGB32);image.fill(Qt.GlobalColor.transparent)
            for y in range(10,70):
                for x in range(10,110):image.setPixelColor(x,y,QColor(30,180,90,128))
            image.save(str(fixture));original_bytes=fixture.read_bytes()
            check(w.select_image_file(0,fixture),'Packaged PNG image selection')
            managed=profile.parent/w.image_choices[0]
            fixture.unlink()
            check(managed.read_bytes()==original_bytes and w.overlays[0].logo.size()==image.size(),'Unchanged local copy survives moved/deleted source; proportions retained')
            check(w.overlays[0].logo.pixelColor(0,0).alpha()==0 and w.overlays[0].logo.pixelColor(20,20).alpha()==128,'Custom PNG alpha preserved without effects')
            w.use_image_for_both(0)
            check(w.image_choices[0]==w.image_choices[1] and all(o.custom_logo for o in w.overlays),'Use same image for both overlays')
            for suffix,format_name in [('jpg','JPEG'),('webp','WEBP')]:
                alternate=profile.parent/('custom.'+suffix)
                check(image.save(str(alternate),format_name),'Packaged '+format_name+' image encoder/plugin available')
                check(w.select_image_file(1,alternate),'Packaged '+format_name+' image selection')
            w.set_image_choice(0,'');w.set_image_choice(1,'')
            check(not any(o.custom_logo for o in w.overlays),'Restore built-in default artwork independently')
            check(w.select_image_file(0,managed),'Reuse managed image')
            w.use_image_for_both(0)
            w.heading_input.setText('MOVIE VOTING');w.movie_input.setText('Suggest and vote in Discord')
            check(w.overlays[1].heading_text=='MOVIE VOTING' and w.timeline.movie_title=='Suggest and vote in Discord','Editable announcement heading and message')
            w.movie_input.setText('')
            w.enable_up_next.setChecked(False);w.test_both_button.click()
            check(w.timeline.test_sequence and not w.test_both_button.isEnabled(),'Test both starts with timers stopped; repeat clicks disabled')
            seen=set();sampled=set();start=time.monotonic()
            while time.monotonic()-start<10.2:
                QTest.qWait(20)
                check_window_count=sum(o.isVisible() for o in w.overlays)
                if check_window_count>1:raise AssertionError('Overlapping overlay windows')
                if w.timeline.state!='stopped' or w.timeline.elapsed!=0 or w.timeline.deadlines!=[900,2700]:raise AssertionError('Test shifted stopped schedules')
                active=w.timeline.display_active
                if active:
                    seen.add(active.index)
                    if active.index==1 and w.overlays[1].temporary_title!='Example movie title.':raise AssertionError('Missing temporary test-only movie title')
                    if 1<active.age<2 and active.index not in sampled:
                        o=w.overlays[active.index];im=o.grab().toImage()
                        alpha=max(im.pixelColor(x,y).alpha() for y in range(im.height()) for x in range(im.width()))
                        if alpha>round(o.selected_opacity*255)+1:raise AssertionError('Opacity exceeded user selection')
                        if not o.testAttribute(Qt.WidgetAttribute.WA_TranslucentBackground):raise AssertionError('Transparency flag missing')
                        if not o.windowFlags() & Qt.WindowType.WindowTransparentForInput:raise AssertionError('Click-through flag missing')
                        sampled.add(active.index)
            check(seen==sampled=={0,1} and not w.timeline.test_sequence,'Complete real-time quick test, both overlays, no overlap, transparent/click-through, opacity respected')
            check(not w.movie_input.text() and w.preferences.value('content/movie')=='','Temporary title is never saved')
            w.test_both_button.click();QTest.qWait(120);w.hide_overlays()
            check(not w.timeline.test_sequence and not w.timeline.queue and all(not o.isVisible() for o in w.overlays),'Hide All cancels current and pending test appearances')
            w.movie_input.setText('Packaged timer check');w.enable_up_next.setChecked(True)
            w.timeline.intervals=[0.7,1.4];w.timeline.durations=[0.25,0.3];w.timeline.gap=0.1
            w.reset_timers();w.start_button.click();QTest.qWait(250)
            check(not w.timeline.active,'First scheduled appearance waits for a full interval')
            seen=set();start=time.monotonic()
            while time.monotonic()-start<2.5:
                QTest.qWait(15)
                if w.timeline.active:seen.add(w.timeline.active.index)
            check(seen=={0,1},'Independent shortened timers display both overlays')
            w.pause_button.click();remaining=[w.timeline.remaining(i) for i in (0,1)];QTest.qWait(120)
            check(remaining==[w.timeline.remaining(i) for i in (0,1)],'Pause freezes both countdowns')
            w.pause_button.click();check(w.timeline.state=='running','Resume continues countdowns')
            w.enable_up_next.setChecked(False)
            w.hide_overlays();start=time.monotonic()
            while time.monotonic()-start<1.7:
                QTest.qWait(15)
                if w.timeline.active and w.timeline.active.index==1:raise AssertionError('Disabled scheduled UP NEXT displayed')
            check(1 not in w.timeline.queue,'Disabled optional UP NEXT is skipped and not queued')
            w.reset_button.click();check(w.timeline.state=='stopped','Reset stops the timers')
            w.timeline.intervals=[900,2700];w.timeline.durations=[15,20];w.timeline.gap=1.0;w.reset_timers()
            w.url_size_sliders[0].setValue(136);w.url_size_sliders[1].setValue(178)
            w.opacity_sliders[0].setValue(61);w.opacity_sliders[1].setValue(73)
            w.anchor_inputs[0].setCurrentText('Bottom left');w.horizontal_inputs[0].setValue(8)
            w.animation_inputs[0].setCurrentText('Fade');w.animation_inputs[1].setCurrentText('None')
            w.set_up_next_color('#ff9900');w.movie_input.setText('Persistence check')
            check(w.overlays[1].heading_text=='MOVIE VOTING','Current heading retained throughout animations/timers')
        else:
            check(w.movie_input.text()=='Persistence check' and w.heading_input.text()=='MOVIE VOTING','Announcement heading and message persist across executable launches')
            check(all(o.custom_logo for o in w.overlays) and w.image_choices[0]==w.image_choices[1],'Per-user custom image selections persist')
            managed=profile.parent/w.image_choices[0]
            managed.unlink()
            for index in (0,1):w.load_overlay_image(index)
            check(not any(o.custom_logo for o in w.overlays),'Missing managed image gracefully falls back to the built-in logo')
            managed.write_bytes(b'Invalid image')
            for index in (0,1):w.load_overlay_image(index)
            check(not any(o.custom_logo for o in w.overlays),'Invalid managed image gracefully falls back without a crash')
            for index in (0,1):w.set_image_choice(index,'')
            check([s.value() for s in w.url_size_sliders]==[136,178],'Independent URL sizes persist')
            check([s.value() for s in w.opacity_sliders]==[61,73],'Opacity values persist')
            check(w.horizontal_inputs[0].value()==8 and w.anchor_inputs[0].currentText()=='Bottom left','Position persists')
            check([s.currentText() for s in w.animation_inputs]==['Fade','None'],'Animation styles persist')
            check(not w.enable_up_next.isChecked() and w.overlays[1].heading_color=='#ff9900','Optional UP NEXT and accent color persist')
            check(w.timeline.state=='stopped' and w.timeline.deadlines==[900,2700] and w.timeline.durations==[15,20],'Production timer defaults restored on a fresh launch')
        w.tray.contextMenu().actions()[-1].triggered.connect(lambda: results.append('Actual Quit action triggered'))
        QTimer.singleShot(0,w.tray.contextMenu().actions()[-1].trigger)
        code=app.exec()
        check(code==0 and not w.tray.isVisible() and all(not o.isVisible() for o in w.overlays),'Quit exits event loop and removes tray/overlays')
        report.parent.mkdir(parents=True,exist_ok=True)
        report.write_text(json.dumps({'passed':True,'version':'0.1.1-beta','phase':phase,'checks':results},indent=2),encoding='utf-8')
        return 0
    except Exception as error:
        report.parent.mkdir(parents=True,exist_ok=True)
        report.write_text(json.dumps({'passed':False,'phase':phase,'checks':results,'error':str(error)},indent=2),encoding='utf-8')
        return 1
