# ScreenCue

[![CI](https://github.com/introVRt-Lounge/ScreenCue/actions/workflows/ci.yml/badge.svg)](https://github.com/introVRt-Lounge/ScreenCue/actions/workflows/ci.yml)

Unobtrusive Windows overlay for introVRt Lounge movie nights (Bigscreen / Plex nights). Logo + Discord URL on a timer; optional **UP NEXT** announcements. Click-through, always-on-top, tray settings.

**Status:** private pre-1.0. Intended to become **public** when we call **1.0**.  
**Identity lane:** **Ariabel / introVRt Lounge** — not Michele-exe / Hangul. Keep those worlds separate.

## Docs

- [CONTRIBUTING.md](CONTRIBUTING.md) — how org members build together
- [AGENTS.md](AGENTS.md) — agent / Codex workflow (issues-first, plan-before-spend)
- [SECURITY.md](SECURITY.md) — reporting
- [REPO_SETTINGS.md](REPO_SETTINGS.md) — GitHub knobs + private→public path
- [CHANGELOG.md](CHANGELOG.md)

## Quick start (Windows)

```bat
cd ScreenCue
py -3 -m venv .venv
.venv\Scripts\pip install -r requirements.txt
copy settings.example.ini settings.ini
Launch.cmd
```

Use `py -3` (not the Microsoft Store `python` alias). Full UI / packaging checks are Windows-local; CI covers compile + security gates.

## Releases

Packaged Windows ZIPs (`ScreenCue-*-windows-x64.zip`) ship as **GitHub Releases**, not as blobs in `main`. Packaging scripts stay in-tree (`build_beta.py`, `finalize_beta_011.py`, …).

## Product notes

- Stay simple — do not distract from the film.
- No Bigscreen playback detection; overlay keeps running through intermissions.
- Custom images / settings live under `%LOCALAPPDATA%\ScreenCue` at runtime.
- Font: Oxanium Medium (OFL) under `assets/fonts/oxanium/`.
