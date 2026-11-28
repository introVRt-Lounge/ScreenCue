# Public readiness

ScreenCue is maintained by introVRt Lounge and intended for **any** Bigscreen / VR movie-night host group that wants quiet Windows overlays.

Baseline governance follows **perfect-github-setup-and-operation** (Tier A–E + F-lite + H while private; finish Tier H UI toggles after flip).

## What is user-owned (required for other groups)

| Item | Where |
|------|--------|
| House Discord / invite URL | First-run wizard + Tonight → Logo URL |
| Logo / header art | First-run (ScreenCue default, introVRt preset, or upload) + Logo / Announcement pages |
| Lineup, announce timing, corners | Tonight / Logo / Announcement |
| TMDB / Plex | Optional Config keys - bring your own |

## What stays introVRt-specific

- Optional **introVRt Lounge preset** wordmark (bundled; not the silent default).
- About / SUPPORT links to the introVRt site, Discord, and GitHub org (project home).
- Velopack pack author metadata and repo under `introVRt-Lounge/ScreenCue`.

## Visual system (keep coherent)

| Token | Value |
|-------|--------|
| Charcoal | `#1a1d24` |
| Cyan cue | `#65e5ff` |
| Magenta cue | `#ff4fd8` |
| Soft hairline | `#0d1018` at ~0.8% of tile size (not thick comic outlines) |
| Product mark | Landscape cyan screen + magenta corner toast + theater seats (seats omit below 48px for tray) |
| Social / OG | [`.github/social-preview.png`](../.github/social-preview.png) 1280×640 |
| README previews | `assets/preview-*-screencue.png` (neutral mark, not lounge lettering) |

Regenerate mark / ICO / social / README overlay stills with `python packaging/make_icon.py`. Operator still uploads the social PNG in **Settings → General → Social preview** (GitHub does not pick it up from git alone).

## First run

Fresh `%LOCALAPPDATA%\ScreenCue` profiles open a setup wizard: house URL, brand graphics (default / introVRt / upload / image URL), optional Advanced TMDB + Plex key walkthroughs, then tray-ready Finish (click tray = Start). Existing installs (non-empty `settings.ini`) skip it and keep lounge art if they never set `content/brand_preset`. Font picker is not part of first-run (bundled Oxanium).

## Public status

Repo is **public** as of 2026-11-28 (operator-approved; product still maturing toward **1.0**). Post-flip Tier H work lives in [#59](https://github.com/introVRt-Lounge/ScreenCue/issues/59).

Operator still uploads [`.github/social-preview.png`](../.github/social-preview.png) in **Settings → General → Social preview** (git alone does not set the OG image).

### Pre-flip kill criteria (historical)

1. Fresh Windows profile shows no `tiny.cc/introVRt` and no lounge lettering unless the user picks that preset.
2. About shows TMDB attribution.
3. README / OPERATOR speak to any host group; CI badge green.
4. Prep issue [#58](https://github.com/introVRt-Lounge/ScreenCue/issues/58) checklist done (social asset committed, SECURITY public draft ready).
5. Operator explicitly approves the visibility flip.
