# Security Policy

## Supported versions

Pre-1.0 private builds (`0.x-beta`) are supported for introVRt Lounge operators. After public **1.0**, the latest release on `main` / GitHub Releases is the supported line.

## Reporting a vulnerability

**Do not** open a public GitHub issue for security problems.

Email or Discord-DM an introVRt Lounge org admin (HeavyGee / Ariabel ops as appropriate) with:

- Description and impact
- Reproduction steps
- Affected version / commit if known

We will acknowledge and coordinate a fix before any public disclosure.

## Scope notes

- ScreenCue is a local Windows desktop overlay; it should not ship secrets in the repo.
- Do not commit `%LOCALAPPDATA%\ScreenCue` contents, live `settings.ini`, API tokens, or Discord bot credentials.
- Packaging must allowlist runtime code/default assets only (exclude user settings and uploads).
