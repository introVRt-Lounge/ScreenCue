Movie Night Overlay — animation and quick-test controls

Double-click Launch.cmd to open settings. Timers start stopped on each launch.
Logo + URL: every 15 minutes by default, visible for 15 seconds.
UP NEXT + title + small logo + URL: every 45 minutes, visible for 20 seconds.
The first appearance follows a full interval. Blank movie titles skip UP NEXT.
Start begins the countdowns. Pause/Resume freezes/continues countdowns and scheduled fades.
Reset stops and restores full countdowns. Hide All dismisses current and queued appearances without stopping the schedules.
When due together, logo appears first, followed by UP NEXT after a one-second gap. Future deadlines stay unchanged.
Previews never change schedules and yield to scheduled appearances.

Current appearance:
Both overlays use the original IntroVRt Lounge letter shapes and cyan/pink colors extracted from the supplied image.
No circle, orbital arcs, surrounding decoration, or Vote. Watch. Play. tagline is included.
The new wordmark has reduced glow, a thin black outline, and a subtle dark shadow.
The UP NEXT wordmark is independently reduced to a small signature.
Both layouts show only the Discord Clyde icon immediately before the shared editable server URL beneath the logo.
There is no Join us at: prefix. The preset URL is tiny.cc/introVRt.
UP NEXT starts cyan; click its color button to choose another color. Changes apply live and are saved.
Movie titles and URLs remain white. Heading and movie title both use Oxanium Medium at 42 design pixels.
Long movie titles and URLs wrap rather than shrink or clip.
All non-logo overlay text uses the bundled Oxanium Medium font offline.
All content has transparent surroundings. There are no backing panels, boxes, borders, or window frames.

Each overlay has independent, saved controls for:
- Corner anchor and horizontal/vertical edge distances, including zero.
- Overall size (main logo/title reference width).
- URL size (scales the Discord icon and URL without shrinking the other elements).
- Opacity (affects all visible elements, including outlines and shadows, with fades respecting the selected opacity).
Changing appearance controls updates visible previews immediately.
Default and saved placement is bottom left; existing custom values are retained.
Screen-edge placement includes the taskbar region. Windows are click-through and always on top.
Closing settings keeps the app in the tray. Double-click the tray icon or choose Settings to reopen. Quit exits fully.

Saved content/appearance values are in settings.ini. Intervals and durations start at their approved defaults each launch.
Python dependencies are isolated in .venv. The font is registered with Qt locally, without Windows installation or runtime network access.
Font and license: assets/fonts/oxanium/Oxanium-Medium.ttf and OFL.txt. Retain the license when redistributing the font.
Current wordmark: assets/wordmark-original-readability-v4.png. Earlier image assets and the supplied source are retained unchanged.
Current light/dark review: assets/review-original-v4.png, enlarged 2x using the saved sizes, URL sizes, and opacities.
The sample backgrounds are review aids only, not part of the actual overlays.

Focused checks (use temporary preferences without changing user values):
.venv\Scripts\python.exe check_appearance_v4.py
.venv\Scripts\python.exe check_branding.py
.venv\Scripts\python.exe check_foundation.py
.venv\Scripts\python.exe check_appearance.py
.venv\Scripts\python.exe check_timers.py
Earlier version-specific snapshots/checks are historical references.

No Bigscreen integration/testing, packaging, paid services, image generation, or Git/GitHub operations were performed.
Exclusive fullscreen and capture behavior remain untested.

Animation styles and quick test:
Each overlay has a saved Animation style: Fade, Slide + fade, or None.
Both default to Slide + fade.
Logo: 0.6-second fade with a 10 px upward entrance, hold, then 0.6-second fade with reverse movement.
UP NEXT: 14 px slide from the left and fade. Heading appears first; title/logo/URL follow 0.15 seconds later.
UP NEXT entrance/exit each finish in 0.75 seconds. Exit reverses the order: body first, heading last.
Fade keeps the stagger but removes movement. None disables entrance/exit animation.
Motion is drawn relative to the saved artwork position; saved corner/spacing values do not change.
Selected opacity applies to every animated element. Transparent motion margins never intercept clicks.
The existing display-duration controls continue to include entrance/exit time for scheduled and single previews.

Test both overlays (near the top of settings):
Logo entrance, full 3-second hold, exit; 1-second gap; UP NEXT entrance, full 3-second hold, exit.
With default styles this takes about 9.7 seconds. None removes the entrance/exit time.
Uses current branding/text, size, position, color, URL size, opacity, and animation style.
Disabled UP NEXT or a blank movie title uses Example movie title. only inside the test.
The placeholder is never written into the title field or saved, and testing never enables announcements.
Tests work with timers stopped or paused, and never start/reset/pause their schedules.
If timers are running, countdowns continue. Due appearances wait until the test finishes; future deadlines stay unchanged.
Testing is unavailable while scheduled work is active/queued, and repeat test clicks are disabled during playback.
Hide All immediately cancels the test, removes its placeholder, and clears all pending appearances without stopping countdowns.

Enable up-next announcements controls scheduled UP NEXT only and is saved.
Turning it off clears queued UP NEXT and dismisses a currently scheduled UP NEXT. The quick test still works.

Additional focused checks:
.venv\Scripts\python.exe check_animations.py
.venv\Scripts\python.exe check_animation_realtime.py
The real-time check exercises the full production-length sequence and verifies schedules and settled rendering.

Custom images and flexible announcements — implementation review (not yet repackaged):
Each overlay has Choose image, a thumbnail, Restore default, and Use for both overlays.
PNG, JPEG, and WebP files are copied unchanged into the current Windows user's ScreenCue/images folder.
Only a managed relative filename is stored in preferences; moving the original file does not break the image.
Images preserve their alpha/color data, orientation, and proportions. No recoloring, outline, shadow, stretch, or crop is added to custom art.
Artwork fits in its own bounded layout row, above the URL, and existing size controls continue to scale it.
Each overlay can use different art; Use for both shares only the image, leaving size/opacity/position independent.
Restore default switches back to the built-in approved IntroVRt Lounge logo. Existing managed copies are retained locally.
PNG/WebP may be transparent; JPEG retains its original opaque background. Animated image formats use their first frame.
Unreadable/invalid selections leave the existing image unchanged. Missing or invalid saved copies fall back to the built-in logo.
Very large files (over 50 MB / 40 megapixels) are rejected with a readable message.

Announcement heading is editable, default UP NEXT. Movie title / announcement retains the old saved movie-title value.
Examples: UP NEXT + a movie title, or MOVIE VOTING + Suggest and vote in Discord.
Heading color, Oxanium Medium, small artwork, Discord icon, shared URL and its size controls remain unchanged.
The announcement enable checkbox affects only scheduled messages, with the same 45-minute default and blank-message skipping.
Test both uses the current heading and message even when scheduled announcements are disabled.
Only a blank message receives a temporary example; it is never saved. Testing still does not change schedules.
ScreenCue continues normally during movie pauses/intermissions. It does not monitor or detect playback/transitions.

Focused check: .venv\Scripts\python.exe check_custom_announcements.py
The existing 0.1.0-beta ZIP is unchanged. Rebuilding 0.1.1-beta requires separate approval after review.
The future package must continue to allowlist only runtime code/default assets and exclude user settings and uploads.
