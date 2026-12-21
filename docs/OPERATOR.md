# Operator guide (movie night)

Windows only. Settings stay on this PC under `%LOCALAPPDATA%\ScreenCue` (never commit live `settings.ini`).

## First night

1. Install **Velopack Setup.exe** from [Releases](https://github.com/introVRt-Lounge/ScreenCue/releases) (or silent apply via `scripts/install-local.ps1` on Teemo).
2. On a **fresh** profile, complete the first-run wizard (house URL, brand upload or logo image URL, optional Advanced TMDB/Plex). Existing installs skip it. Finish leaves ScreenCue in the tray.
3. **Click** the tray icon to **Start** the house clock (or Restart if already running). **Double-click** (or right-click → Settings) for the Settings window.
4. **Tonight**
   - House: Discord / invite URL (placeholder `discord.gg/your-invite`). Brand: ScreenCue default, introVRt preset, or custom upload on Logo pages. **Overlay screen**: Windows primary, or pin overlays to one monitor so they stay put if Windows/Bigscreen changes primary.
   - Lineup: add films (drag to reorder). Optional **TMDB** / **Plex** fill - see [TMDB.md](TMDB.md), [PLEX.md](PLEX.md).
   - Announcement: heading, minutes before first film ends, enable checkbox, accent color.
   - Optional Plex: when a lineup film is playing in Plex, Plex drives the house clock; otherwise opt-in Start-on-play. Credits logo hold pulses the house URL every 30s. Run banner + tray show RUNNING / PAUSED / STOPPED clearly.
   - Run: **Start** begins the house clock. **Pause** / **Reset** / **Test both overlays** as needed.
5. **Logo** and **Announcement** pages: artwork, Interval / On screen, opacity/size, **Corners** (visual map), Placement mode, margins, animation. Left cinema preview shows placement (including Sequence / Random).
6. **Config**: TMDB key, Plex URL/token, lineup API bind, optional **Start house clock when Plex movie plays** (also on Tonight; also a checkable tray menu item when Plex is configured).
7. Close Settings - ScreenCue stays in the tray. **Quit** only from the tray menu.

## What Start means

**Start** is the house clock: logo / announcement intervals and announce-before-end run from that moment. ScreenCue does **not** sniff Bigscreen. Optional Plex Start (poll or webhook) is an explicit opt-in - see [PLEX.md](PLEX.md).

## Settings map

| Nav | Purpose |
|-----|---------|
| Tonight | Lineup, announce, Start / Pause / Reset, house preview reel |
| Logo | Overlay 1 (logo + URL) |
| Announcement | Overlay 2 (UP NEXT / heading + title) |
| Config | Integrations + local API |
| About | Version, project links, TMDB attribution, updates |

## Overlays behaviour (short)

- Click-through, always on top, transparent chrome.
- Default intervals are roughly logo every 15 min / announcement every 45 min (editable).
- Blank announcement title skips scheduled UP NEXT.
- Closing Settings does not quit the app.

## Other host groups

Neutral defaults + first-run wizard: [PUBLIC.md](PUBLIC.md).

## Help

[SUPPORT.md](../SUPPORT.md) - Discord / Issues. Security: [SECURITY.md](../SECURITY.md).
