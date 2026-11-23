# FUE Expansion + Tray Start Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Expand first-run into a movie-night FUE (logo upload/URL, optional TMDB/Plex guides) and make tray single-click Start with a Plex Start menu toggle.

**Architecture:** Grow `first_run_wizard.py` with optional advanced pages via `nextId()`; fetch logo bytes with urllib into ImageStore; tray Trigger/DoubleClick debounce in `app.py`; checkable `plex_start_enabled` menu action when Plex is configured.

**Tech Stack:** PySide6 QWizard, urllib, existing ImageStore / plex.ping / QSettings.

**Issue:** #67

**Locked decisions:** No font picker. Single-click Start/Restart, double-click Settings. Plex menu = `plex_start_enabled` only when URL+token set.

---

### Task 1: Logo URL fetch helper + brand page

**Files:** `screencue/first_run_wizard.py`, `tests/test_first_run.py`

### Task 2: Advanced TMDB + Plex wizard pages + Ready branch

**Files:** `screencue/first_run_wizard.py`, apply into Settings fields

### Task 3: Tray Start debounce + Plex menu toggle

**Files:** `screencue/app.py`, `tests/test_settings_ui.py`

### Task 4: Docs + finish hides to tray tip

**Files:** `README.md`, `docs/OPERATOR.md`, `docs/PUBLIC.md`, `CHANGELOG.md`
