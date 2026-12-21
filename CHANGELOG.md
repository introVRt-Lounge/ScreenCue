# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Tonight Run: large **RUNNING / PAUSED / STOPPED** status banner; tray tooltip and status-dot icon state whether popups will display (#107).
- When a Plex session matches a Tonight lineup film, Plex drives the house clock fully (elapsed, pause, UP NEXT, credits) (#108).
- During Plex end-credits logo hold, the house URL ripples every 30 seconds (#109).

### Fixed

- House overlays stay on the chosen monitor. Tonight has an Overlay screen picker (Windows primary or a named display). Placement re-resolves on primary/hot-plug/geometry changes instead of sticking to a stale screen. Empty-serial pins follow the panel name and fingerprint, not virtual-desktop origin, so a Windows primary hop does not drag overlays onto the new primary.

### Added

- Tonight: **Show logo during Plex end credits** (default on) - when Plex has credit markers, hold the house logo for the final titles window.
- GitHub Release deploy pings Discord (`DISCORD_RELEASE_WEBHOOK`) with a tight embed: tag, truncated notes, Setup link.
- First-run FUE: logo from upload or image URL; optional Advanced pages that walk through TMDB API key and Plex URL/token setup.
- Tray: single-click Starts (or Restarts) the house clock; double-click opens Settings; right-click **Start when Plex plays** when Plex is configured.
- README cinema-preview GIFs (`assets/demo-cinema-*.gif`) exported from the real Settings placement preview; `tools/export_readme_demos.py` regenerates them.

### Fixed

- Tonight announce Timing: form label carries "Minutes before first film ends"; spinbox keeps a short `min` suffix so the value is readable on the narrow Tonight layout.

### Changed

- README badges are live project-state indicators (release date, commits since release, CodeQL workflow, Velopack release pipeline, coverage %, open issues/PRs/bugs, website up/down) while keeping product fact badges (Python 3.12, Windows, optional Plex/TMDB, Discord).
- First-run wizard uses cinema chrome + ScreenCue mark hero, tip cards, and live brand preview well (helpful, not bare QWizard text).
- GitHub repo is public; `SECURITY.md` uses Private vulnerability reporting; in-tree `APP_VERSION` synced to **0.7.0**.
- CI uploads Cobertura coverage to GitHub Code Quality and refreshes `.github/badges/coverage.json` for the Shields endpoint.

### Changed

- Product mark is the Ariabel cinema seed: landscape cyan screen, magenta corner toast, theater seats, soft hairline edges (replaces portrait bars + letter S). Tray sizes (<48px) omit seats. `python packaging/make_icon.py` regenerates mark, ICO, social preview, and README overlay stills.
- Tray / window / Setup icon load `assets/screencue-mark.png` (same mark as the README hero) via `branding.load_screencue_tile`.
- First-run Finish leaves ScreenCue in the tray (balloon tip) and no longer re-opens Settings immediately after.
- Repo layout: runtime code under `screencue/` (`python -m screencue`); tests in `tests/`; smoke scripts in `checks/`; one-off helpers in `tools/`.

## [0.4.0] - 2026-11-23

### Added

- First-run wizard for fresh profiles: house URL + brand graphics (ScreenCue default, introVRt preset, or upload) with live overlay previews.
- Neutral ScreenCue default mark; [docs/PUBLIC.md](docs/PUBLIC.md) readiness checklist.
- GitHub social preview asset + coherent README / packaging logo (cyan/magenta cue).
- Public-ready SECURITY draft at [docs/SECURITY.public.md](docs/SECURITY.public.md) (swap on flip day).
- Docs index [docs/README.md](docs/README.md), [docs/OPERATOR.md](docs/OPERATOR.md), [docs/TMDB.md](docs/TMDB.md), [docs/PLEX.md](docs/PLEX.md).
- About: TMDB attribution for public redistribution.
- Release ship train: auto major/minor on `main` (`feat` / breaking), `workflow_dispatch` for patch/explicit, Velopack Setup.exe with proper `--icon`.

### Changed

- Fresh installs no longer default to `tiny.cc/introVRt` or lounge lettering; legacy installs keep lounge preset when `brand_preset` was never set.
- Packaging / Setup icon is the ScreenCue mark (not the old purple tile).
- README is the product landing with logo, overlay previews, and Releases install path.

## [0.3.1] - 2026-11-22

### Added

- Opt-in **Start house clock when Plex movie plays** (Tonight): polls sessions; optional Plex Pass webhook `POST /v1/plex/webhook`.
- Config notes: Plex URL must be reachable from this PC (LAN/Tailscale); webhook needs API host the Plex server can reach.

## [0.3.0] - 2026-11-21

### Added

- Optional Plex integration (Config URL + token): Tonight **Plex** library search uses file duration; **Plex now** imports an active Plex movie session into the lineup.
- Explicit non-goal: no Bigscreen coupling (Plex Start is a separate opt-in).

## [0.2.7] - 2026-11-21

### Fixed

- Logo/Announcement cinema preview demonstrates Sequence (ordered corners) and Random (hopping corners), not a stuck single corner.

## [0.2.6] - 2026-11-21

### Fixed

- Corners control is a square screen map with four corner tiles - no Top Left / Top Right text checkboxes.

## [0.2.5] - 2026-11-21

### Changed

- Logo and Announcement settings split into Artwork / Timing / Appearance / Corners / Margins / Motion.
- Corner picks are a 2x2 grid (screen map), not a horizontal strip.
- Placement mode is labeled Placement (never Rotate); margins are their own From side / From edge fields.
- Timing uses Interval and On screen labels instead of Every / show for.

## [0.2.4] - 2026-11-21

### Changed

- Tonight UI split into House / Lineup / Announcement / Run sections.
- Lineup is compact (1-2 film height), drag-to-reorder, inline edit + TMDB/remove - no Add|Up|Down button strip.

## [0.2.3] - 2026-11-21

### Added

- Local lineup HTTP API (`GET/PUT /v1/lineup`, `GET /v1/health`) on configurable host/port (default `127.0.0.1:8765`, no auth). See `docs/LINEUP_API.md`.

## [0.2.2] - 2026-11-21

### Added

- Logo/Announcement corner multi-select with Fixed / Sequence / Random rotate per appearance.

## [0.2.1] - 2026-11-21

### Added

- Config page with TMDB API key; Tonight Search TMDB fills title/year/runtime (runtime locked when from TMDB).
- Announce N minutes before the first film ends (one-shot on Start house clock).

## [0.2.0] - 2026-11-21

### Added

- Tonight ordered movie lineup (add / remove / reorder) with runtime time fields and persistence in `lineup.json`.
- Subtle first-film logo appearance estimate from runtime × logo interval.
- Overlay interval / duration use proper time editors (`H:mm` / `m:ss`).

## [0.1.9] - 2026-11-21

### Fixed

- Cinema Settings preview cover-crops the house plate (slices L/R) so the stage fills the narrow pane instead of letterboxing a postage stamp.

## [0.1.8] - 2026-11-21

### Changed

- Settings cinema previews are the minority column (2:3 vs controls) so Logo / Announcement / Tonight forms need less scrolling.

## [0.1.7] - 2026-11-21

### Fixed

- Cinema preview `SCREEN_NORM` recalibrated to the plate film aperture (was high/left/oversized).

## [0.1.6] - 2026-11-21

### Changed

- Logo/Announcement previews play the selected animation; Tonight plays cues sequentially (never stacked).

## [0.1.5] - 2026-11-21

### Added

- Tonight hub cinema house view compositing logo + announcement cues on the film plane.
- `scripts/install-local.ps1` for silent Velopack apply on Teemo (no Setup clicks).

## [0.1.4] - 2026-11-21

### Added

- Settings appearance: System (default, follows Windows) / Light / Dark via a quiet status-strip toggle.

## [0.1.3] - 2026-11-21

### Fixed

- Cinema placement preview SCREEN_NORM calibrated to the glowing film plane; letterbox plate so lineup stays locked.
- Settings form chrome uses Fusion + dark Base palette so inputs are not white/black Windows native leftovers.

## [0.1.2] - 2026-11-21

### Added

- Settings Tonight hub with sidebar (Tonight / Logo / Announcement / About), cinema-house placement previews (seats + glowing screen), quiet dark chrome, branded tray glyph.
- Velopack-only Windows install/update path (Setup.exe + GitHub Releases), tag-gated `v*` workflow.
- Tray About / Credits / Feedback, What's New (GitHub release notes), and Check for updates.
- Label sync workflow + README single-install story with Lounge links.

### Changed

- End-user distribution no longer uses portable ZIP releases.
- Placement preview locks overlays to the plate screen plane after cover-crop (no branding on seats).

### Added (earlier)

- GitHub home under `introVRt-Lounge/ScreenCue` (private pre-1.0).
- Governance baseline: CONTRIBUTING, AGENTS (issues-first), SECURITY, CI security gates.

## [0.1.1-beta] - 2026-11-10

### Added

- Custom images / flexible announcements.
- Packaged Windows x64 ZIP verification notes.

## [0.1.0-beta] - 2026-11-10

### Added

- Initial ScreenCue overlay: timers, branding, animations, tray settings, PyInstaller package.
