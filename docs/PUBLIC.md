# Public readiness

ScreenCue is maintained by introVRt Lounge and intended for **any** Bigscreen / VR movie-night host group that wants quiet Windows overlays.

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

## First run

Fresh `%LOCALAPPDATA%\ScreenCue` profiles open a short wizard: house URL + brand graphics with live previews. Existing installs (non-empty `settings.ini`) skip it and keep lounge art if they never set `content/brand_preset`.

## Flip-public kill criteria

Do **not** flip GitHub visibility until:

1. Fresh Windows profile shows no `tiny.cc/introVRt` and no lounge lettering unless the user picks that preset.
2. About shows TMDB attribution.
3. README / OPERATOR speak to any host group.
4. CI job `ci` green; operator explicitly approves the visibility flip (target: 1.0).

This document is the checklist; visibility flip is a separate operator action.
