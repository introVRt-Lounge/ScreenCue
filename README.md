# ScreenCue

[![CI](https://github.com/introVRt-Lounge/ScreenCue/actions/workflows/ci.yml/badge.svg)](https://github.com/introVRt-Lounge/ScreenCue/actions/workflows/ci.yml)

Unobtrusive Windows overlay for introVRt Lounge movie nights (Bigscreen / Plex nights). Logo + Discord URL on a timer; optional **UP NEXT** announcements. Click-through, always-on-top, tray settings.

Brought to you by the **[introVRt Lounge](https://vrchat.com/home/group/grp_481c4787-5fca-44b2-b6e4-d2d8c585f125)** - movies, games, and quiet company for fellow introverts. Discord: **[tiny.cc/introvrt](https://tiny.cc/introvrt)**. Website: [introvrtlounge.com](https://www.introvrtlounge.com/).

**Status:** private pre-1.0. Intended to become **public** when we call **1.0**.  
**Identity lane:** **Ariabel / introVRt Lounge** - not Michele-exe / Hangul. Keep those worlds separate.

## Install (end users)

One path only: **Velopack Setup.exe** from the latest [GitHub Release](https://github.com/introVRt-Lounge/ScreenCue/releases).

1. Download **Setup.exe** (or `ScreenCue-*-Setup.exe`) from the release.
2. Run it. Tray icon appears; open **Settings** from the tray (double-click also opens / foregrounds settings).
3. Tray → **Check for updates…** / **What's New…** / **About…** for updates, release notes, and Lounge links.

In-app updates use the same Velopack channel. Releases are **tag-gated** (`v*`). There is no portable ZIP install path.

Maintainer pack (Windows):

```powershell
.\scripts\build-velopack.ps1 -Version 0.3.1
.\scripts\install-local.ps1
```

## Quick start (dev)

```bat
cd ScreenCue
py -3 -m venv .venv
.venv\Scripts\pip install -r requirements.txt
copy settings.example.ini settings.ini
Launch.cmd
```

Use `py -3` (not the Microsoft Store `python` alias). Full UI / packaging checks are Windows-local; CI covers compile, unit tests, and security gates.

## Docs

- [docs/TMDB.md](docs/TMDB.md) - optional TMDB API key + Tonight search
- [docs/PLEX.md](docs/PLEX.md) - optional Plex library / now-playing / Start-from-Plex + webhook
- [docs/LINEUP_API.md](docs/LINEUP_API.md) - local lineup HTTP API (OpenACP) + Plex webhook path
- [CONTRIBUTING.md](CONTRIBUTING.md) - how org members build together
- [AGENTS.md](AGENTS.md) - agent / Codex workflow (issues-first, plan-before-spend)
- [SECURITY.md](SECURITY.md) - reporting
- [SUPPORT.md](SUPPORT.md) - where to get help
- [REPO_SETTINGS.md](REPO_SETTINGS.md) - GitHub knobs + private→public path
- [CHANGELOG.md](CHANGELOG.md)

## Product notes

- Stay simple - do not distract from the film.
- No Bigscreen playback detection; overlay keeps running through intermissions.
- Optional integrations: [TMDB](docs/TMDB.md), [Plex](docs/PLEX.md) (Plex is not Bigscreen).
- Custom images / settings live under `%LOCALAPPDATA%\ScreenCue` at runtime.
- Font: Oxanium Medium (OFL) under `assets/fonts/oxanium/`.

## License

[MIT](LICENSE). Unofficial community tooling.
