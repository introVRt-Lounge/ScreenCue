# Repository settings — ScreenCue

| Item | Value |
|------|--------|
| Org / repo | `introVRt-Lounge/ScreenCue` |
| Visibility | **Public** (flipped 2026-11-28; product maturity still tracking toward **1.0**) |
| Identity lane | introVRt Lounge / Ariabel |
| Default branch | `main` |
| License | MIT |
| Org `default_repository_permission` | `none` — members do **not** auto-see private repos; collaborators are granted explicitly on this repo |
| Collaborators | All org members with **write** (admins: maintainers as needed) |
| Required CI check | Aggregate job **`ci`** (when branch protection available) |
| Secret scanning / push protection | **Enabled** (native) + CI `secret-scan` |
| Private vulnerability reporting | **Enabled**; policy in [SECURITY.md](SECURITY.md) |
| Dependabot | Version updates + security updates; auto-merge on green `ci` via `dependabot-auto-merge.yml` |
| Social preview | Asset [`.github/social-preview.png`](.github/social-preview.png) (1280×640). **Operator must Upload** in Settings → General → Social preview |
| Path to public | Prep [#58](https://github.com/introVRt-Lounge/ScreenCue/issues/58) done; post-flip [#59](https://github.com/introVRt-Lounge/ScreenCue/issues/59); product checklist [docs/PUBLIC.md](docs/PUBLIC.md) |
| Releases | Velopack Setup.exe via `.github/workflows/release.yml`: auto major/minor on `main` (`feat`/breaking), `workflow_dispatch` for patch/explicit, optional `v*` tags. No ZIP dual path. Icon: `packaging/ScreenCue.ico` |
| Discord release ping | Actions secret `DISCORD_RELEASE_WEBHOOK` - final step of `release.yml` posts a tight embed (tag + truncated notes + release URL). Skip if unset; `continue-on-error` so Discord never blocks ship. |

## Perfect-github map

| Tier | Status (private now) |
|------|----------------------|
| A Community health | Present (COC, CONTRIBUTING, AGENTS issue-gate + happy-git, templates, LICENSE) |
| B Maintainer hygiene | Present (SUPPORT, CHANGELOG, editorconfig, labels) |
| C CI gates | Present (`ci` aggregate, gitleaks, owasp-sast, pip-audit) |
| D Releases | Present (Velopack tag workflow) |
| E Docs site | Deferred (optional Pages - offer at public) |
| F-lite | Present (pip-audit + Dependabot) |
| H Platform security | Public: PVR + branch protection (`ci`) + secret scanning / push protection + Dependabot security updates + CodeQL; coverage upload via `actions/upload-code-coverage` in `ci.yml` (Code Quality); live README badges (CI/release/CodeQL/coverage endpoint/issues/PRs/website up); operator still uploads Social preview in Settings → General |

## Local backup (Ariabel PC)

- FreeFileSync batch: `C:\Users\Ariabel\Documents\mirror_docs.ffs_batch`
- Pair: `Documents` → `E:\Documents backup (do not use)` (one-way to E:, no deletes on left)
- Filter excludes `*.git/` — working tree is mirrored; git history lives on GitHub
- Canonical clone path: `Documents\coding\ScreenCue` so source is covered (Desktop was **not** in this pair)
