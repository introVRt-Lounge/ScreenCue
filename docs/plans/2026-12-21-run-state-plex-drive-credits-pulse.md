# Run-state UX + Plex-full drive + credits URL pulse

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** After Friday night failure, make house-clock state unmistakable, let a matched Plex lineup film drive ScreenCue fully, and pulse the house URL every 30s during credits hold.

**Architecture:** Pure helpers for status strings, tray badge painting, Plex↔lineup match, and URL pulse curves. `Settings` polls Plex, updates `Timeline` elapsed/state when matched, and refreshes tray/Settings banner. Credits hold layers a separately animated URL pixmap.

**Tech Stack:** PySide6, existing `screencue/plex.py` `/status/sessions` + markers, `TonightLineup` / `MovieEntry.plex_rating_key`, unittest.

**Issues:** Fixes #107, Fixes #108, Fixes #109.

**Decisions (operator):**
1. When a lineup film is playing in Plex, Plex drives ScreenCue fully (elapsed = viewOffset; pause follows Player.state; announce/credits/UP NEXT follow that slot).
2. Keep Pause as a first-class third state with loud UI. Manual Pause is an operator override until Resume.

---

### Task 1: Status copy + tray badge helpers (#107)

**Files:**
- Create: `screencue/run_state.py`
- Test: `tests/test_run_state.py`

**Step 1:** Failing tests for `status_label`, `tooltip_text`, `popups_will_display` for stopped/running/paused (+ optional film title).

**Step 2:** Implement helpers. Paint tray badge: ScreenCue mark + green/amber/grey status dot.

**Step 3:** Commit.

### Task 2: Wire tray + Settings banner (#107)

**Files:**
- Modify: `screencue/app.py` (tray tooltip/icon, Tonight Run banner, refresh on every `refresh_timer_labels`)
- Test: `tests/test_settings_ui.py`

**Step 1:** Failing UI test: after Start, banner/tooltip contain RUNNING; after Pause, PAUSED; after Reset, STOPPED.

**Step 2:** Add `house_status_banner` QLabel (large, not Muted). Update tray icon+tooltip in `refresh_timer_labels` / start / pause / reset.

**Step 3:** Commit.

### Task 3: Plex lineup match + drive helpers (#108)

**Files:**
- Create or extend: `screencue/plex_drive.py` (or functions in `plex.py`)
- Test: `tests/test_plex_drive.py`
- Modify: `screencue/plex.py` to expose `Player.state` on session rows

**Step 1:** Failing tests: match by rating_key; fallback title+year; prefer playing; derive elapsed seconds and pause from viewOffset + state; no match → None.

**Step 2:** Implement. Session rows include `player_state`.

**Step 3:** Commit.

### Task 4: Wire Plex-full drive into poll (#108)

**Files:**
- Modify: `screencue/app.py` `_poll_plex`, start/announce/UP NEXT paths
- Modify: `docs/PLEX.md`
- Test: unit tests with fake sessions; Settings integration where cheap

**Behavior when matched:**
- Auto-start if stopped.
- Set `timeline.elapsed` from viewOffset.
- If operator manual-pause override: stay paused until Resume.
- Else: Plex paused → timeline paused; playing → running.
- Current index → announcement title = next film (or current if last); announce-before-end vs that film's runtime; credits markers only for matched rating_key.
- Unmatched: keep interval clock + existing Start-on-new-session.

**Step 1:** Implement + tests.

**Step 2:** Update docs.

**Step 3:** Commit.

### Task 5: Credits URL pulse (#109)

**Files:**
- Create: `screencue/url_pulse.py` (timing + intensity curve)
- Modify: `screencue/app.py` Overlay paint / credits hold path
- Test: `tests/test_url_pulse.py`

**Step 1:** Failing tests: pulse fires every 30s of hold age; intensity curve peaking mid-pulse (~1.2s).

**Step 2:** During credits hold, keep logo static; draw URL layer with pulse scale/opacity every 30s. Outside credits, unchanged.

**Step 3:** Commit.

### Task 6: PR

- Branch includes issue numbers.
- PR body: Summary, Test plan, `Fixes #107` / `Fixes #108` / `Fixes #109`.
- CI green, triage warnings, squash-merge, happy git place.

---

## Friction / kill criteria

- If Plex sessions omit `Player.state` on a client, treat missing state as `playing` when viewOffset advances, else `paused`. Kill if we cannot distinguish pause on Teemo's actual player after one movie night.
- Manual Pause override must not be wiped by the 5s poll.
- Status UI must remain quiet visually on the movie screen (tray/Settings only) - never put a "RUNNING" HUD on the overlay monitor.
