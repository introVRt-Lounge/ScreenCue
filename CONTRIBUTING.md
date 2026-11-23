# Contributing to ScreenCue

ScreenCue is an **introVRt Lounge** project (Ariabel lane). Org members collaborate here. It is **not** Michele-exe / Hangul — do not mix identities, PATs, or commit authors across those worlds.

## Who can contribute

Private for now; **all `introVRt-Lounge` org members** should have write access (org default permission is `none`, so collaborators are granted on this repo). When we flip to public at **1.0**, the same org membership remains the maintainer circle.

| Role | Expectation |
|------|-------------|
| Org members | Issues, PRs, review, Friday night dogfooding |
| Agents / Codex | Follow [AGENTS.md](AGENTS.md); issues-first |

## Setup

1. Clone: `git clone git@github.com:introVRt-Lounge/ScreenCue.git`
2. Canonical checkout on Ariabel’s PC: `C:\Users\Ariabel\Documents\coding\ScreenCue` (under Documents so FreeFileSync mirrors source to `E:\Documents backup (do not use)` — note `*.git/` is excluded from that mirror; GitHub holds git history).
3. `py -3 -m venv .venv` → `pip install -r requirements.txt`
4. `copy settings.example.ini settings.ini` (gitignored)
5. Run: `python -m screencue` (runtime code is under `screencue/`)

## Workflow

1. **Discuss / plan** costly or design-heavy work first (ChatGPT/Chad or a lounge thread). Pasted plans are context, not authorization.
2. **Open a GitHub Issue** for features and bugs (**no ticket, no workee** — see AGENTS.md).
3. Branch from `main`: `feat/123-short-name` or `fix/123-short-name`.
4. Keep changes in an **approved batch**. Packaging, new dependencies, and Bigscreen experiments need explicit approval. End-user installs use **Velopack Setup.exe** only (`scripts/build-velopack.ps1`); do not reintroduce a ZIP release path.
5. PR → squash merge with `Fixes #N`. Prefer green CI.

Solo maintainer direct-to-`main` is allowed for tiny docs/typos; for everything else prefer PR.

## Checks

Windows (with venv) - smoke scripts as needed for the change:

```bat
.venv\Scripts\python.exe checks\check_foundation.py
.venv\Scripts\python.exe checks\check_branding.py
.venv\Scripts\python.exe checks\check_animations.py
.venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v
```

CI (Linux): `python -m compileall`, gitleaks, Semgrep OWASP, `pip-audit` on `requirements.txt`. Behaviour claims still need the relevant `check_*.py` / unittest on Windows before "done".

## Branding assets

- Product mark / tray / Setup icon: `assets/screencue-mark.png` (regenerate with `python packaging/make_icon.py` → also writes `packaging/ScreenCue.ico`).
- README cinema-preview GIFs: `python tools/export_readme_demos.py` (optional `pip install pillow`; not a runtime dependency).

Docs: start at [docs/README.md](docs/README.md); operators use [docs/OPERATOR.md](docs/OPERATOR.md).
## Commits

Conventional commits preferred (`feat:`, `fix:`, `docs:`, `chore:`).

## Identity reminder

- **This repo:** introVRt Lounge / Ariabel lane (`introVRt-Lounge` org).
- **Hangul:** Michele-exe only (`Michele-exe/hangul`). Never use Hangul PATs or Michele-exe commit identity here, and never put ScreenCue under Michele-exe.
