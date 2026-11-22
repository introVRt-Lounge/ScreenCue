# ScreenCue

[![CI](https://github.com/introVRt-Lounge/ScreenCue/actions/workflows/ci.yml/badge.svg)](https://github.com/introVRt-Lounge/ScreenCue/actions/workflows/ci.yml)

Windows overlays for VR movie nights and Bigscreen hosts: a quiet house logo + invite URL, and an UP NEXT / announcement card. Created by [introVRt Lounge](https://www.introvrtlounge.com/); built so **any** host group can use their own brand.

Not a Bigscreen detector - you Start when the house is ready, or optionally let Plex Start for you.

## Overlays

Default ScreenCue mark (cyan / magenta cue + invite placeholder):

![Logo overlay preview](assets/preview-logo-screencue.png)

UP NEXT card (heading, title, signature + invite):

![UP NEXT overlay preview](assets/preview-up-next-screencue.png)

## Install

Use the **Velopack Setup.exe** from [GitHub Releases](https://github.com/introVRt-Lounge/ScreenCue/releases). That is the only supported install/update path (no ZIP).

Settings live under `%LOCALAPPDATA%\ScreenCue`. Closing Settings leaves ScreenCue in the system tray; quit from the tray menu.

## First run

On a fresh profile, ScreenCue opens a short setup wizard:

1. Your house Discord / invite / short URL
2. Brand graphics - ScreenCue default mark, optional introVRt Lounge preset, or upload your logo (live preview)
3. Finish → Tonight Settings

Existing lounge installs keep their settings and skip the wizard.

## First night

1. Finish first-run (or open Settings from the tray).
2. **Tonight** - lineup, announcement timing, **Start**.
3. **Logo** / **Announcement** - artwork, timers, corners, placement; preview on the left.
4. Optional: TMDB, Plex - see docs below.

Walkthrough: [docs/OPERATOR.md](docs/OPERATOR.md). Public readiness: [docs/PUBLIC.md](docs/PUBLIC.md).

## Docs

| Doc | For |
|-----|-----|
| [docs/README.md](docs/README.md) | Doc index |
| [docs/OPERATOR.md](docs/OPERATOR.md) | Movie-night Settings map |
| [docs/PUBLIC.md](docs/PUBLIC.md) | Other host groups / flip-public checklist |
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
