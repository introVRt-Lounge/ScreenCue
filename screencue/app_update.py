"""Velopack update checks + GitHub release notes for What's New."""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Optional

from .app_version import APP_NAME, APP_VERSION
from .lounge_links import RELEASES, RELEASES_API, REPO

try:
    import velopack
except Exception:  # pragma: no cover - bindings missing on odd platforms
    velopack = None  # type: ignore


@dataclass
class ReleaseNotes:
    tag: str
    title: str
    body: str
    html_url: Optional[str] = None
    matched_exact_tag: bool = True


def current_version() -> str:
    """Installed Velopack version when available; otherwise the in-tree APP_VERSION."""
    manager = _update_manager()
    if manager is None:
        return APP_VERSION
    try:
        return str(manager.get_current_version())
    except Exception:
        return APP_VERSION


def is_velopack_installed() -> bool:
    return _update_manager() is not None


def _update_manager() -> Any:
    if velopack is None:
        return None
    try:
        source = velopack.GithubSource(REPO, None, False)
        return velopack.UpdateManager(source)
    except Exception:
        return None


def check_for_updates() -> Any:
    """Return UpdateInfo when a newer Velopack release exists; else None."""
    manager = _update_manager()
    if manager is None:
        return None
    return manager.check_for_updates()


def download_and_apply(update_info: Any) -> None:
    manager = _update_manager()
    if manager is None:
        raise RuntimeError("ScreenCue is not installed via Setup.exe")
    manager.download_updates(update_info)
    manager.apply_updates_and_restart(update_info)


def update_target_version(update_info: Any) -> str:
    try:
        target = update_info.TargetFullRelease
        if target is not None and getattr(target, "Version", None) is not None:
            return str(target.Version)
    except Exception:
        pass
    return "a newer build"


def normalize_tag(version: str) -> str:
    version = (version or "").strip()
    if not version:
        return f"v{APP_VERSION}"
    return version if version.startswith("v") else f"v{version}"


def parse_release_payload(payload: dict, requested_tag: str) -> ReleaseNotes:
    tag = payload.get("tag_name") or requested_tag
    name = payload.get("name")
    body = payload.get("body")
    url = payload.get("html_url") or RELEASES
    return ReleaseNotes(
        tag=str(tag),
        title=(name.strip() if isinstance(name, str) and name.strip() else str(tag)),
        body=(
            body.strip()
            if isinstance(body, str) and body.strip()
            else "(No release notes were published for this version.)"
        ),
        html_url=url if isinstance(url, str) else RELEASES,
        matched_exact_tag=str(tag).lower() == requested_tag.lower(),
    )


def fetch_release_notes(
    version: Optional[str] = None,
    opener=urllib.request.urlopen,
) -> ReleaseNotes:
    """Load GitHub release notes for the current/latest tag. Graceful offline/404."""
    tag = normalize_tag(version or current_version())
    headers = {
        "User-Agent": f"{APP_NAME}/{APP_VERSION}",
        "Accept": "application/vnd.github+json",
    }

    exact_status = None
    try:
        exact = _get_json(f"{RELEASES_API}/tags/{tag}", headers, opener)
        return parse_release_payload(exact, tag)
    except urllib.error.HTTPError as err:
        exact_status = err.code
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError):
        return ReleaseNotes(
            tag=tag,
            title="Release notes unavailable",
            body="Could not load release notes. Check your network.",
            html_url=RELEASES,
            matched_exact_tag=False,
        )

    try:
        latest = _get_json(f"{RELEASES_API}/latest", headers, opener)
        notes = parse_release_payload(latest, tag)
        notes.matched_exact_tag = False
        return notes
    except urllib.error.HTTPError as err:
        detail = (
            f"No GitHub release found for {tag}, and latest is also unavailable ({err.code})."
            if exact_status == 404
            else f"Could not load release notes ({exact_status or err.code}). Check your network."
        )
        return ReleaseNotes(
            tag=tag,
            title="Release notes unavailable",
            body=detail,
            html_url=RELEASES,
            matched_exact_tag=False,
        )
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError):
        return ReleaseNotes(
            tag=tag,
            title="Release notes unavailable",
            body=(
                f"No GitHub release found for {tag}, and latest is also unavailable."
                if exact_status == 404
                else "Could not load release notes. Check your network."
            ),
            html_url=RELEASES,
            matched_exact_tag=False,
        )


def _get_json(url: str, headers: dict, opener) -> dict:
    request = urllib.request.Request(url, headers=headers)
    with opener(request, timeout=12) as response:
        raw = response.read()
    data = json.loads(raw.decode("utf-8"))
    if not isinstance(data, dict):
        raise json.JSONDecodeError("expected object", raw.decode("utf-8", errors="replace"), 0)
    return data


def open_releases_page() -> None:
    import webbrowser

    webbrowser.open(RELEASES)


def bootstrap_velopack() -> None:
    """Must run before other app startup when the velopack package is present."""
    if velopack is None:
        return
    try:
        velopack.App().run()
    except Exception:
        # Dev / non-installed runs should still launch the overlay.
        pass
