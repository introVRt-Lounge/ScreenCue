# ScreenCue

<!-- Live project state (Shields / GitHub). Product facts kept where there is no live metric. -->
[![CI](https://github.com/introVRt-Lounge/ScreenCue/actions/workflows/ci.yml/badge.svg)](https://github.com/introVRt-Lounge/ScreenCue/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/introVRt-Lounge/ScreenCue?sort=semver&cacheSeconds=60&label=release)](https://github.com/introVRt-Lounge/ScreenCue/releases/latest)
[![Release date](https://img.shields.io/github/release-date/introVRt-Lounge/ScreenCue?label=shipped)](https://github.com/introVRt-Lounge/ScreenCue/releases/latest)
[![Commits since release](https://img.shields.io/github/commits-since/introVRt-Lounge/ScreenCue/latest?label=since%20release)](https://github.com/introVRt-Lounge/ScreenCue/compare/latest...main)
[![License](https://img.shields.io/github/license/introVRt-Lounge/ScreenCue)](LICENSE)
[![Python 3.12](https://img.shields.io/badge/python-3.12_required-3776AB?logo=python&logoColor=white)](https://www.python.org/downloads/)
[![Windows](https://img.shields.io/badge/platform-Windows_x64-0078D6?logo=windows&logoColor=white)](https://github.com/introVRt-Lounge/ScreenCue/releases/latest)
[![Velopack](https://img.shields.io/github/actions/workflow/status/introVRt-Lounge/ScreenCue/release.yml?branch=main&event=push&label=Velopack)](https://github.com/introVRt-Lounge/ScreenCue/actions/workflows/release.yml)
[![Optional Plex](https://img.shields.io/badge/optional-Plex-e5a00d?logo=plex&logoColor=white)](docs/PLEX.md)
[![Optional TMDB](https://img.shields.io/badge/optional-TMDB-01d277)](docs/TMDB.md)
[![CodeQL](https://img.shields.io/github/actions/workflow/status/introVRt-Lounge/ScreenCue/dynamic/github-code-scanning/codeql?label=CodeQL)](https://github.com/introVRt-Lounge/ScreenCue/security)
[![Coverage](https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2FintroVRt-Lounge%2FScreenCue%2Fmain%2F.github%2Fbadges%2Fcoverage.json)](https://github.com/introVRt-Lounge/ScreenCue/actions/workflows/ci.yml)
[![Downloads](https://img.shields.io/github/downloads/introVRt-Lounge/ScreenCue/total?label=downloads)](https://github.com/introVRt-Lounge/ScreenCue/releases)
[![Last commit](https://img.shields.io/github/last-commit/introVRt-Lounge/ScreenCue/main)](https://github.com/introVRt-Lounge/ScreenCue/commits/main)
[![Open issues](https://img.shields.io/github/issues/introVRt-Lounge/ScreenCue)](https://github.com/introVRt-Lounge/ScreenCue/issues)
[![Open PRs](https://img.shields.io/github/issues-pr/introVRt-Lounge/ScreenCue)](https://github.com/introVRt-Lounge/ScreenCue/pulls)
[![Open bugs](https://img.shields.io/github/issues-search/introVRt-Lounge/ScreenCue?query=is%3Aissue%20is%3Aopen%20label%3Abug&label=open%20bugs)](https://github.com/introVRt-Lounge/ScreenCue/issues?q=is%3Aissue+is%3Aopen+label%3Abug)
[![Contributors](https://img.shields.io/github/contributors/introVRt-Lounge/ScreenCue)](https://github.com/introVRt-Lounge/ScreenCue/graphs/contributors)
[![Commit activity](https://img.shields.io/github/commit-activity/m/introVRt-Lounge/ScreenCue)](https://github.com/introVRt-Lounge/ScreenCue/graphs/commit-activity)
[![Stars](https://img.shields.io/github/stars/introVRt-Lounge/ScreenCue?style=social)](https://github.com/introVRt-Lounge/ScreenCue/stargazers)
[![Discord](https://img.shields.io/badge/Discord-introVRt-5865F2?logo=discord&logoColor=white)](https://tiny.cc/introvrt)
[![Website](https://img.shields.io/website?url=https%3A%2F%2Fwww.introvrtlounge.com%2F&label=website&up_message=up&down_message=down)](https://www.introvrtlounge.com/)

<p align="center">
  <img src="assets/screencue-mark.png" alt="ScreenCue logo - cyan movie screen with magenta corner overlay and theater seats" width="128" height="128" />
</p>

<p align="center"><strong>ScreenCue</strong> - the mark above is the product logo <em>and</em> the Windows tray / window / Setup icon (soft hairline; tray sizes drop the seats for clarity).</p>

Windows overlays for VR movie nights and Bigscreen hosts: a quiet house logo + invite URL, and an UP NEXT / announcement card. Created by [introVRt Lounge](https://www.introvrtlounge.com/); built so **any** host group can use their own brand.

Not a Bigscreen detector - you Start when the house is ready, or optionally let Plex Start for you.

## Install (end users)

1. Open **[Latest Release](https://github.com/introVRt-Lounge/ScreenCue/releases/latest)**.
2. Download **ScreenCue Setup.exe** (Velopack). That is the only supported install/update path (no ZIP).
3. Run Setup. ScreenCue lands in the system tray (same logo as above). Fresh profiles open a short setup wizard; Finish leaves you in the tray.

Settings live under `%LOCALAPPDATA%\ScreenCue`. Closing Settings leaves ScreenCue in the tray; quit from the tray menu.

- **Click** the tray icon → Start (or Restart) the house clock  
- **Double-click** → Settings  
- **Right-click** → menu (including **Start when Plex plays** when Plex is configured)

In-app updates use the same Velopack channel as GitHub Releases.

## What it looks like

The Settings window includes a live **cinema-house preview** of your overlays on a stage plate - the same demos these GIFs are exported from.

Logo overlay animating in the cinema preview (Tonight / Logo pages):

![Cinema preview - logo animation](assets/demo-cinema-logo.gif)

Placement sequence hopping corners (what Sequence / Random demos look like):

![Cinema preview - placement sequence](assets/demo-cinema-placement.gif)

Static overlay cards (what guests see on the VR screen):

| Logo card | UP NEXT card |
|-----------|--------------|
| ![Logo overlay](assets/preview-logo-screencue.png) | ![UP NEXT overlay](assets/preview-up-next-screencue.png) |

## First run

On a fresh profile, ScreenCue opens a setup wizard:

1. Your house Discord / invite / short URL (text on the overlay)
2. Brand graphics - ScreenCue default mark, introVRt preset, **upload**, or **logo image URL** (live preview)
3. Optional Advanced: guided TMDB API key + Plex URL/token (skip anytime; Config still works later)
4. Finish → ScreenCue stays in the **system tray**. Click the tray icon to Start.

Existing lounge installs keep their settings and skip the wizard.

## First night

1. Finish first-run (or open Settings from the tray).
2. **Tonight** - lineup, announcement timing, **Start** (or click the tray).
3. **Logo** / **Announcement** - artwork, timers, corners, placement; cinema preview on the left.
4. Optional: TMDB, Plex - see docs below.

Walkthrough: [docs/OPERATOR.md](docs/OPERATOR.md). Public readiness: [docs/PUBLIC.md](docs/PUBLIC.md).

## Releases (maintainers)

Ship train (perfect-github Tier D):

| Trigger | What ships |
|---------|------------|
| `feat:` / breaking commit lands on `main` | Auto **minor** / **major** Velopack GitHub Release |
| `fix:` / `docs:` / `chore:` on `main` | **No** auto release (use dispatch for a patch) |
| Actions → **Release** → Run workflow | Explicit version or empty = bump patch |
| Push tag `vX.Y.Z` | Publish that version |

Assets: Velopack `Setup.exe` + update packages only. Local Teemo apply: `scripts/build-velopack.ps1` then `scripts/install-local.ps1` (silent - never leave a Setup dialog for a human).

Version source: [`screencue/app_version.py`](screencue/app_version.py). History: [CHANGELOG.md](CHANGELOG.md).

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
| [AGENTS.md](AGENTS.md) | Agent / Teemo apply + ship train |
| [SUPPORT.md](SUPPORT.md) / [SECURITY.md](SECURITY.md) | Help and disclosure |

## Maintainers (short)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m screencue
```

Layout: runtime code lives in `screencue/`; tests in `tests/`; smoke scripts in `checks/`; one-off build helpers in `tools/`.

Regenerate packaging logo + README mark (same paint path as the tray icon):

```powershell
python packaging/make_icon.py
```

Regenerate cinema-preview GIFs for this README (needs Pillow once: `pip install pillow`):

```powershell
python tools/export_readme_demos.py
```

License: [LICENSE](LICENSE) (MIT).
