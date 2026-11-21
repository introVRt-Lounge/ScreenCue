# Repository settings — ScreenCue

| Item | Value |
|------|--------|
| Org / repo | `introVRt-Lounge/ScreenCue` |
| Visibility | **Private** until explicit **1.0** public flip |
| Identity lane | Ariabel / introVRt Lounge (**not** Michele-exe) |
| Default branch | `main` |
| License | MIT |
| Org `default_repository_permission` | `none` — members do **not** auto-see private repos; collaborators are granted explicitly on this repo |
| Collaborators | All org members with **write** (admins: maintainers as needed) |
| Required CI check | Aggregate job **`ci`** (when branch protection available) |
| Secret scanning / push protection | Enable when GitHub plan allows; until then rely on CI `secret-scan` + local discipline |
| Dependabot | Version updates + security updates; auto-merge on green `ci` via `dependabot-auto-merge.yml` |
| Path to public | Build OSS hygiene while private; flip visibility only after operator approval at 1.0 |
| Releases | Tag-gated (`v*`) Velopack Setup.exe via `.github/workflows/release.yml` - no ZIP dual path |

## Local backup (Ariabel PC)

- FreeFileSync batch: `C:\Users\Ariabel\Documents\mirror_docs.ffs_batch`
- Pair: `Documents` → `E:\Documents backup (do not use)` (one-way to E:, no deletes on left)
- Filter excludes `*.git/` — working tree is mirrored; git history lives on GitHub
- Canonical clone path: `Documents\coding\ScreenCue` so source is covered (Desktop was **not** in this pair)
