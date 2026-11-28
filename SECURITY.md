# Security Policy

## Supported versions

The latest GitHub Release (Velopack Setup.exe) on `main` is the supported line. Older `0.x` builds are best-effort only until **1.0**.

## Reporting a vulnerability

**Do not open a public GitHub Issue** for credential exposure, auth bugs, or other vulnerabilities.

**Primary path:** use GitHub **Private vulnerability reporting**.

1. Open [Report a vulnerability](https://github.com/introVRt-Lounge/ScreenCue/security/advisories/new).
2. Maintainers triage via Security advisories; coordinated disclosure only.

**Fallback:** email an introVRt Lounge org admin (HeavyGee / Ariabel ops) with subject `introVRt-Lounge/ScreenCue security` if you cannot use the form.

Do **not** paste live secrets, session cookies, or recovery codes into the report body beyond what is needed to prove impact; redact where possible.

## Scope notes

- ScreenCue is a local Windows desktop overlay; it should not ship secrets in the repo.
- Do not commit `%LOCALAPPDATA%\ScreenCue` contents, live `settings.ini`, API tokens, or Discord bot credentials.
- Optional TMDB / Plex integrations use operator-supplied keys stored only on the local PC.
- Packaging must allowlist runtime code/default assets only (exclude user settings and uploads).
