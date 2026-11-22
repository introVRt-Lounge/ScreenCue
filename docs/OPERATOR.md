# Operator guide (movie night)

Windows only. Settings stay on this PC under `%LOCALAPPDATA%\ScreenCue` (never commit live `settings.ini`).

## First night

1. Install **Velopack Setup.exe** from [Releases](https://github.com/introVRt-Lounge/ScreenCue/releases) (or silent apply via `scripts/install-local.ps1` on Teemo).
2. Open **Settings** from the tray (double-click the tray icon).
3. **Tonight**
   - House: Discord / Lounge URL (default `tiny.cc/introVRt`).
   - Lineup: add films (drag to reorder). Optional **TMDB** / **Plex** fill - see [TMDB.md](TMDB.md), [PLEX.md](PLEX.md).
   - Announcement: heading, timing before first film ends, enable checkbox, accent color.
   - Run: **Start** begins the house clock. **Pause** / **Reset** / **Test both overlays** as needed.
4. **Logo** and **Announcement** pages: artwork, Interval / On screen, opacity/size, **Corners** (visual map), Placement mode, margins, animation. Left cinema preview shows placement (including Sequence / Random).
5. **Config**: TMDB key, Plex URL/token, lineup API bind, optional **Start house clock when Plex movie plays** (also on Tonight).
6. Close Settings - ScreenCue stays in the tray. **Quit** only from the tray menu.

## What Start means

**Start** is the house clock: logo / announcement intervals and announce-before-end run from that moment. ScreenCue does **not** sniff Bigscreen. Optional Plex Start (poll or webhook) is an explicit opt-in - see [PLEX.md](PLEX.md).

## Settings map

| Nav | Purpose |
|-----|---------|
| Tonight | Lineup, announce, Start / Pause / Reset, house preview reel |
| Logo | Overlay 1 (logo + URL) |
| Announcement | Overlay 2 (UP NEXT / heading + title) |
| Config | Integrations + local API |
| About | Version, Lounge links, updates |

## Overlays behaviour (short)

- Click-through, always on top, transparent chrome.
- Default intervals are roughly logo every 15 min / announcement every 45 min (editable).
- Blank announcement title skips scheduled UP NEXT.
- Closing Settings does not quit the app.

## Help

[SUPPORT.md](../SUPPORT.md) - Discord / Issues. Security: [SECURITY.md](../SECURITY.md).
