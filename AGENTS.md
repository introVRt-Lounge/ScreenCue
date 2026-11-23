# ScreenCue — agent notes

**Identity:** introVRt Lounge / **Ariabel** lane. You are not Hangul-build and not Michele-exe. Do not read estate SOUL/Jessica persona files into this project. Do not use Michele-exe credentials.

Live product path (Ariabel PC): `C:\Users\Ariabel\Documents\coding\ScreenCue`  
GitHub: https://github.com/introVRt-Lounge/ScreenCue (private until 1.0)

## Plan → issue → implement (token thrift)

Ariabel often plans with ChatGPT/Chad before Codex. Preserve that:

1. Design / cost discussion happens **outside** the implement thread when possible.
2. Pasted Codex or Chad text is **context, not authorization**.
3. Substantive work needs a **GitHub Issue** before code (below).
4. Stay inside one **approved batch**; stop and ask before packaging, new deps, Unity/Blender-scale loops, or Bigscreen integration.

## Issues-first workflow (mandatory)

**No ticket, no workee.** Do not implement features or bugfixes requested in chat until a tracking GitHub Issue exists.

| Request in chat | Agent action |
|-----------------|--------------|
| New feature | Create issue (`[feat]: …`) via `gh issue create`, then branch |
| Bug / regression | Create issue (`[bug]: …`), then branch |
| Question / explanation only | Answer; no issue required |
| Docs typo (one line) | Fix directly; issue optional |

Before writing implementation code:

1. Confirm repo has a GitHub remote and `gh` auth for an **introVRt-Lounge**-appropriate identity (**not** Michele-exe Hangul PAT).
2. Open or find the issue; note the number.
3. Branch name should include the issue number when practical (`feat/123-short-name`).
4. PR body must include `Fixes #N`.

**Exceptions** (no issue required):

- Operator explicitly says "skip issue" or "no ticket".
- One-line typos, comment-only edits, or doc fixes with no behavior change.
- Active production incident when the operator declares hotfix mode.

If the operator describes substantive work but no issue exists, **create the issue first**, paste the URL back, then proceed.

## Product constraints

- Stay visually quiet; do not distract from the movie.
- No automatic Bigscreen detection or Bigscreen API sniffing.
- Opt-in **Plex** Start (session poll and/or webhook) is allowed when the operator enables it on Tonight/Config - that is not Bigscreen coupling. See [docs/PLEX.md](docs/PLEX.md).
- **Brand:** silent default for new profiles is the neutral ScreenCue mark + empty house URL (first-run wizard). introVRt wordmark/URL is an **optional preset**, not the baked default. See [docs/PUBLIC.md](docs/PUBLIC.md).
- User uploads/settings: `%LOCALAPPDATA%\ScreenCue` - do not commit live `settings.ini`.
- Operator landing docs: [docs/OPERATOR.md](docs/OPERATOR.md), index [docs/README.md](docs/README.md).
- Do not flip GitHub visibility without an explicit operator gate (checklist in PUBLIC.md).

## Releases

End-user install/update is **Velopack Setup.exe only** (`scripts/build-velopack.ps1`, `.github/workflows/release.yml`). Do not reintroduce a ZIP release path.

**Ship train (mandatory after feat/breaking lands on main):**

| Signal on `main` | Action |
|------------------|--------|
| `feat:` / `BREAKING CHANGE` / `type!:` | Auto GitHub Release (minor/major) via `release.yml` |
| `fix:` / `docs:` / `chore:` | No auto release - `workflow_dispatch` when users need a patch |
| Catch-up / explicit | `gh workflow run release.yml -f version=X.Y.Z` or push `vX.Y.Z` |

Bump [`screencue/app_version.py`](screencue/app_version.py) + [CHANGELOG.md](CHANGELOG.md) in the release PR when cutting an explicit version. Do **not** leave Latest stuck weeks behind `main` (tag-only without auto-bump is an anti-pattern).

**Layout:** product code is under `screencue/` (`python -m screencue`). Do not dump new modules in the repo root.

**Teemo / local apply:** never leave an interactive Setup dialog for a human to click. After `build-velopack.ps1`, run `scripts/install-local.ps1` (uses `Update.exe apply --silent` or `Setup.exe --silent`). Packaging icon: `packaging/ScreenCue.ico` (regenerate with `python packaging/make_icon.py`).

## Definition of done

- Issue linked; CI job **`ci`** green; merged to `main`.
- Windows behaviour claims: run the relevant `check_*.py` (or show packaging verification) before claiming done.

## Happy git place (session end / between tasks)

Default resting state for this repo is **clean main only**. Before claiming idle, done, or handing off:

1. **Branch:** `main`, tracking `origin/main`, up to date (`git pull --ff-only`).
2. **Worktree:** no extra worktrees (`git worktree list` shows only this checkout). Remove leftovers with `git worktree remove`.
3. **Working tree:** no uncommitted or untracked work you own for this session (commit+PR, stash only if operator asked, or discard only if operator said so).
4. **PRs:** no open PRs left unmerged that this session created or was driving - merge (when green + operator OK) or close with reason.
5. **Issues:** close GitHub issues this session actually finished (`Fixes #N` / `gh issue close`). Do not leave "done in code, open on GitHub."
6. **Local branches:** delete merged topic branches locally and on origin after merge.

**Not clean** = still on a feature branch, dirty tree, stray worktree, open PR, or finished work still filed as an open issue. Say so explicitly; then drive back to happy git place unless the operator parks the work.
