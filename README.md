# ScreenCue

Windows overlays for VR movie nights: a quiet logo + Lounge URL, and an UP NEXT / announcement card. Built for introVRt Lounge hosts (Teemo and friends). Not a Bigscreen detector - you Start when the house is ready, or optionally let Plex Start for you.

## Install (end users)

Use the **Velopack Setup.exe** from [GitHub Releases](https://github.com/introVRt-Lounge/ScreenCue/releases). That is the only supported install/update path (no ZIP).

Settings live under `%LOCALAPPDATA%\ScreenCue`. Closing Settings leaves ScreenCue in the system tray; quit from the tray menu.

## First night (operators)

1. Install Setup.exe and open Settings from the tray.
2. **Tonight** - set House URL, build a lineup, tweak announcement timing, hit **Start**.
3. **Logo** / **Announcement** - artwork, timers, corners, placement mode; preview on the left.
4. Optional: TMDB search, Plex library / now-playing / Start-from-Plex - see docs below.

Full walkthrough: [docs/OPERATOR.md](docs/OPERATOR.md).

## Docs

| Doc | For |
|-----|-----|
| [docs/README.md](docs/README.md) | Doc index |
| [docs/OPERATOR.md](docs/OPERATOR.md) | Movie-night Settings map |
| [docs/TMDB.md](docs/TMDB.md) | Catalogue search key |
| [docs/PLEX.md](docs/PLEX.md) | Library, sessions, opt-in Start, webhook |
| [docs/LINEUP_API.md](docs/LINEUP_API.md) | Local HTTP lineup + Plex webhook |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Dev setup, checks, PR habit |
| [AGENTS.md](AGENTS.md) | Agent / Teemo apply rules |
| [SUPPORT.md](SUPPORT.md) / [SECURITY.md](SECURITY.md) | Help and disclosure |

## Maintainers (short)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

Local Velopack build + silent apply on Teemo: `scripts/build-velopack.ps1` then `scripts/install-local.ps1` (never leave an interactive Setup dialog).

Version and history: [CHANGELOG.md](CHANGELOG.md). License: [LICENSE](LICENSE) (MIT).
