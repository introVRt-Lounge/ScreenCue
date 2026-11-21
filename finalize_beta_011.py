# DEPRECATED: legacy ZIP finalize for 0.1.1-beta.
# End-user distribution is Velopack Setup.exe only (scripts/build-velopack.ps1).
from pathlib import Path
import shutil,json,hashlib,zipfile,marshal,types,re
from PyInstaller.archive.readers import CArchiveReader
root=Path('release/0.1.1-beta/ScreenCue')
shutil.copytree('package-staging/licenses',root/'licenses',dirs_exist_ok=True)
font=root/'_internal/assets/fonts/oxanium'
(root/'licenses/Oxanium').mkdir(parents=True,exist_ok=True)
shutil.copy2(font/'OFL.txt',root/'licenses/Oxanium/OFL.txt')
(root/'START-HERE.txt').write_text(r'''ScreenCue 0.1.1-beta — Windows x64 local test build

GET STARTED
1. Extract the entire ZIP to a folder you can write to. Do not run it from inside the ZIP.
2. Keep ScreenCue.exe and the _internal folder together. Double-click ScreenCue.exe.
3. Python is included. You do not need to install Python, fonts, or development tools.
4. Enter an announcement heading, movie title/message, and your server URL, then click Test both overlays near the top.
5. Timers start STOPPED. Click Start only when you want scheduled announcements.
6. Closing settings keeps ScreenCue in the system tray. Right-click its icon for Settings or Quit.
   Use Quit to exit completely and remove all overlays.

YOUR SETTINGS
Preferences are saved only for your Windows account at:
%LOCALAPPDATA%\ScreenCue\settings.ini
The package contains no sender settings, movie titles, credentials, or development environment.
Heading, message, URL, position, sizes, opacity, color, animation style, custom artwork and the announcement enable switch persist.
Your copied custom images are stored under %LOCALAPPDATA%\ScreenCue\images; no selected uploads ship in this ZIP.
Timer intervals/durations start at 15/45 minutes and 15/20 seconds each launch; timers never auto-start.

ANIMATIONS AND TESTING
Test both overlays runs logo entrance + 3-second hold + exit, a 1-second gap, then UP NEXT the same way.
With default styles this takes about 9.7 seconds. It does not start or alter timer schedules.
Tests use your current heading and message even with scheduled announcements disabled.
Only a blank message gets a temporary Example movie title. for the test; it is never saved.
Hide All immediately cancels tests and queued appearances, while countdowns continue.
Scheduled overlays wait behind a running test without changing future deadlines.
Repeated tests are disabled while playback or scheduled work is active/queued.

CUSTOM IMAGES AND ANNOUNCEMENTS
Each overlay has Choose image, a thumbnail, Restore default and Use for both overlays.
PNG, JPEG and WebP are supported. Files are copied unchanged into your own ScreenCue data folder.
Moving the original file will not break an imported image. Transparency and proportions are preserved.
No automatic recoloring, outlines or effects are added to custom artwork. JPEG backgrounds remain opaque.
Missing or invalid saved images fall back to the built-in IntroVRt Lounge artwork.
Invalid new selections leave your current image unchanged. Very large images (50 MB / 40 megapixels) are rejected.
Artwork fits its own layout row and scales using the existing controls; large compositions fit within the screen.
Use for both shares the image only; position, size and opacity remain independent.
The heading defaults to UP NEXT. Movie title / announcement retains existing movie titles on upgrade.
Example: MOVIE VOTING + Suggest and vote in Discord. Blank messages skip scheduled announcements.
ScreenCue continues independently during movie pauses/intermissions; there is no playback/transition detection.

UNSIGNED BETA
This executable is not digitally signed. Windows may show an unknown-publisher or unrecognized-app warning.
An unsigned warning does not establish whether a file is safe. Run only the copy you expected from a trusted sender.
If Windows or your security software blocks or flags it, stop and report the exact warning to the sender.
Do not disable Windows security or antivirus protections to run this beta.
The sender can provide the ZIP's SHA-256 checksum to help confirm an unchanged transfer.

REPORT PROBLEMS
Reply to the person who sent you this beta, using the same chat or email channel.
There is no public issue tracker, support account, automatic upload, telemetry, or crash-report service.
Include ScreenCue 0.1.1-beta, Windows version, display scaling/multiple-monitor setup, steps to reproduce,
expected/actual behavior, and a screenshot or exact warning if useful. Remove private information first.
Do not send settings files or custom artwork unless specifically requested and reviewed for private content.

LIMITATIONS
This is a portable, unsigned early beta. No installer or automatic updates are included.
Validated locally on Windows 11 x64; other Windows versions and a clean PC without Python have not been tested.
It bundles Python and Qt; the standalone executable was tested without Python on its launch search path.
Bigscreen, VR capture, exclusive fullscreen and multi-monitor hot-plug behavior have not been tested.
The existing purple M icon is intentionally retained pending replacement artwork.
IntroVRt Lounge branding inside the overlays is unchanged.

See TESTER-CHECKLIST.txt and THIRD-PARTY-NOTICES.txt.
''',encoding='utf-8')
(root/'TESTER-CHECKLIST.txt').write_text('''ScreenCue 0.1.1-beta — short tester checklist

[ ] Extract the full folder; open ScreenCue.exe without installing Python.
[ ] Confirm settings opens and tray Settings/Quit are available.
[ ] Enter a heading, message and URL; test both overlays with timers stopped.
[ ] Change UP NEXT to MOVIE VOTING and enter a short announcement; check the heading color and typography.
[ ] Select PNG, JPEG and WebP files. Check thumbnail, transparency, proportions and no added effects.
[ ] Move/delete the original image file after selection; the overlay should still work from its local copy.
[ ] Try different images for each overlay, Use for both, Restore default, and size controls.
[ ] Quit/reopen; image selections and editable announcement content should persist.
[ ] An invalid selection should leave the current image unchanged; a missing managed copy should fall back gracefully.
[ ] Check entrance/hold/exit, one-second gap, no overlap, transparent background and click-through.
[ ] Try Fade, Slide + fade and None; adjust sizes, URL sizes, position, accent color and opacity.
[ ] Click Hide All during the first overlay and during the gap; nothing queued should appear afterward.
[ ] Disable UP NEXT and clear the title; Test both should show a temporary example without saving it.
[ ] Set both intervals to 1 minute and short durations (for example 3 seconds). Start.
[ ] Nothing should appear immediately. After a full minute, logo should show before UP NEXT if enabled.
[ ] Pause/resume countdowns; reset; verify each countdown is separate.
[ ] Disable UP NEXT; scheduled UP NEXT should be skipped and any queued one cleared.
[ ] Run a quick test while timers run; no overlap and future scheduled deadlines should stay unchanged.
[ ] Restore 15/45-minute intervals and 15/20-second durations; Reset to leave timers stopped.
[ ] Quit from the tray; overlays and tray icon should disappear.
[ ] Reopen: content/appearance/UP NEXT preference should persist, timers should be stopped.

Report results to the person who sent the ZIP. Include Windows version, steps, expected/actual result,
and exact warning text. Do not disable security protections or include private information in screenshots.
''',encoding='utf-8')
(root/'THIRD-PARTY-NOTICES.txt').write_text('''ScreenCue 0.1.1-beta — third-party components

Python 3.12.10: Python Software Foundation license and bundled dependency notices, licenses/Python-LICENSE.txt.
PyInstaller 6.22.3 bootloader: GPL with the PyInstaller distribution exception, licenses/pyinstaller/COPYING.txt.
PySide6 / Shiboken6 / Qt 6.12.0: open-source LGPL/GPL licensing, license texts and third-party notices under licenses/.
This build uses unmodified dynamically linked libraries; shared DLLs remain separate in _internal.
The applicable LGPL rights to replace/debug modified library components are not restricted by this test build.
Library sources for this exact version are available from the upstream release tags:
https://code.qt.io/cgit/qt/qtbase.git/tag/?h=v6.12.0
https://code.qt.io/cgit/qt/qtsvg.git/tag/?h=v6.12.0
https://code.qt.io/cgit/pyside/pyside-setup.git/tag/?h=v6.12.0
Ask the sender for any library/source/license questions. No Qt library modifications were made.
Oxanium Medium: Copyright 2019 The Oxanium Project Authors; SIL Open Font License 1.1.
The unmodified font and copyright/license are in _internal/assets/fonts/oxanium and licenses/Oxanium.
Discord Clyde artwork: retained from the supplied official Discord artwork; Discord marks belong to Discord.
IntroVRt Lounge branding is supplied for this test; this package does not grant rights to reuse the branding elsewhere.

The licenses folder includes upstream Qt/PySide license texts and QtBase dependency attribution/license records.
''',encoding='utf-8')
Path('package-verification/0.1.1-beta').mkdir(parents=True,exist_ok=True)
# Scan raw distribution data and decompressed code for the builder's identity/personal paths.
# Whole identity matches avoid false positives such as Dutch 'variabele' in Qt translations.
patterns=[re.compile(r'(?<![a-z])'+re.escape(name)+r'(?![a-z])',re.I)
          for name in ['Ariabel','ariabelvr','Michele-exe','Freaky Friday']]
hits=[]
def scan(data,label):
    candidates=[data.decode('latin1',errors='ignore'),data.decode('utf-16-le',errors='ignore')]
    if any(pattern.search(value) for value in candidates for pattern in patterns):hits.append(label)
for path in root.rglob('*'):
    if path.is_file():scan(path.read_bytes(),str(path.relative_to(root)))
reader=CArchiveReader(str(root/'ScreenCue.exe'))
pyz=reader.open_embedded_archive('PYZ.pyz')
for name in pyz.toc:
    value=pyz.extract(name)
    if isinstance(value,types.CodeType):scan(marshal.dumps(value),'compiled:'+name)
for name,entry in reader.toc.items():
    if name!='PYZ.pyz':scan(reader.extract(name),'executable:'+name)
with zipfile.ZipFile(root/'_internal/base_library.zip') as archive:
    for name in archive.namelist():scan(archive.read(name),'stdlib:'+name)
Path('package-verification/0.1.1-beta/privacy-report.json').write_text(json.dumps({'passed':not hits,'private_identity_matches':hits,'excluded':['development environment','saved settings','prior previews','credentials','personal paths']},indent=2),encoding='utf-8')
assert not hits, f'Privacy scan found {len(hits)} matching items; see local report'
assert not list(root.rglob('settings.ini'))
assert not list(root.rglob('pyvenv.cfg'))
allowed_assets={'wordmark-original-readability-v4.png','discord.svg','fonts/oxanium/Oxanium-Medium.ttf','fonts/oxanium/OFL.txt'}
asset_root=root/'_internal/assets'
assert {p.relative_to(asset_root).as_posix() for p in asset_root.rglob('*') if p.is_file()}==allowed_assets
assert not list(root.rglob('images'))

(root/'CHECKSUMS.txt').write_text('\n'.join(f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(root).as_posix()}' for p in sorted(root.rglob('*')) if p.is_file() and p.name!='CHECKSUMS.txt')+'\n',encoding='utf-8')
print('Prepared tester instructions/checklist/license notices; raw and decompressed-code privacy scan passed')
