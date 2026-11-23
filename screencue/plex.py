"""Optional Plex Media Server helpers for ScreenCue Tonight lineup + Start sync.

Plex is a library/session source for house scheduling. It does not imply Bigscreen.
Opt-in Start-from-Plex lives in Settings; this module only parses sessions/webhooks.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from email import policy
from email.parser import BytesParser
from typing import Any

from .lineup import MovieEntry

USER_AGENT = "ScreenCue/0.3 (+https://github.com/introVRt-Lounge/ScreenCue)"
START_EVENTS = frozenset({"media.play", "playback.started"})


class PlexError(RuntimeError):
    pass


def normalize_base_url(url: str) -> str:
    text = (url or "").strip().rstrip("/")
    if not text:
        return ""
    if "://" not in text:
        text = "http://" + text
    return text


def configured(base_url: str, token: str) -> bool:
    return bool(normalize_base_url(base_url) and (token or "").strip())


def ms_to_minutes(duration_ms: Any) -> int | None:
    try:
        ms = int(duration_ms)
    except (TypeError, ValueError):
        return None
    if ms <= 0:
        return None
    return max(1, int(round(ms / 60_000)))


def search_movies(base_url: str, token: str, query: str, *, limit: int = 12) -> list[dict[str, Any]]:
    query = (query or "").strip()
    if not query or not configured(base_url, token):
        return []
    raw = _get_json(
        base_url,
        token,
        "/hubs/search",
        {"query": query, "limit": str(max(1, min(50, int(limit))))},
    )
    hits: list[dict[str, Any]] = []
    for hub in (raw.get("MediaContainer") or {}).get("Hub") or []:
        if str(hub.get("type") or "").lower() not in ("movie", "movies"):
            # Some servers label the hub "Movies" with type movie; also accept Metadata type.
            pass
        for item in hub.get("Metadata") or []:
            if str(item.get("type") or "").lower() != "movie":
                continue
            rating_key = item.get("ratingKey")
            title = str(item.get("title") or "").strip()
            if not title or rating_key is None:
                continue
            year = item.get("year")
            try:
                year_i = int(year) if year is not None else None
            except (TypeError, ValueError):
                year_i = None
            hits.append(
                {
                    "rating_key": str(rating_key),
                    "title": title,
                    "year": year_i,
                    "runtime_minutes": ms_to_minutes(item.get("duration")),
                    "summary": str(item.get("summary") or "").strip(),
                }
            )
    # Dedupe by rating key, keep order.
    seen: set[str] = set()
    unique = []
    for hit in hits:
        key = hit["rating_key"]
        if key in seen:
            continue
        seen.add(key)
        unique.append(hit)
    return unique


def movie_to_entry(base_url: str, token: str, rating_key: str | int) -> MovieEntry:
    raw = _get_json(base_url, token, f"/library/metadata/{urllib.parse.quote(str(rating_key), safe='')}")
    items = (raw.get("MediaContainer") or {}).get("Metadata") or []
    if not items:
        raise PlexError(f"Plex movie {rating_key} not found")
    return _metadata_to_entry(items[0])


def now_playing(base_url: str, token: str) -> list[MovieEntry]:
    """Active Plex sessions that look like movies (operator may import into Tonight)."""
    return [row["entry"] for row in active_movie_sessions(base_url, token)]


def active_movie_sessions(base_url: str, token: str) -> list[dict[str, Any]]:
    """Movie sessions with stable keys for edge-detecting a new play."""
    if not configured(base_url, token):
        return []
    raw = _get_json(base_url, token, "/status/sessions")
    rows: list[dict[str, Any]] = []
    for item in (raw.get("MediaContainer") or {}).get("Metadata") or []:
        kind = str(item.get("type") or "").lower()
        if kind != "movie":
            continue
        entry = _metadata_to_entry(item)
        session_key = str(item.get("sessionKey") or item.get("ratingKey") or entry.title)
        rows.append(
            {
                "session_key": session_key,
                "entry": entry,
                "title": entry.title,
            }
        )
    return rows


def webhook_requests_start(payload: dict[str, Any] | None) -> bool:
    """True when a Plex webhook means a movie just started playing."""
    data = payload or {}
    event = str(data.get("event") or "").strip().lower()
    if event not in START_EVENTS:
        return False
    meta = data.get("Metadata") or {}
    kind = str(meta.get("type") or "").lower()
    return kind == "movie"


def parse_webhook_body(content_type: str | None, body: bytes) -> dict[str, Any]:
    """Parse Plex webhook POST (JSON or multipart with a payload part)."""
    ctype = (content_type or "").split(";")[0].strip().lower()
    if ctype in ("application/json", "text/json"):
        try:
            data = json.loads(body.decode("utf-8") or "{}")
        except (UnicodeDecodeError, json.JSONDecodeError) as err:
            raise PlexError("invalid webhook JSON") from err
        if not isinstance(data, dict):
            raise PlexError("webhook JSON object required")
        return data

    if "multipart/" in (content_type or "").lower():
        header = f"Content-Type: {content_type}\r\nMIME-Version: 1.0\r\n\r\n".encode("utf-8")
        message = BytesParser(policy=policy.default).parsebytes(header + body)
        for part in message.iter_parts():
            name = part.get_param("name", header="content-disposition") or ""
            if name != "payload":
                continue
            raw = part.get_content()
            if isinstance(raw, bytes):
                text = raw.decode("utf-8", errors="replace")
            else:
                text = str(raw)
            try:
                data = json.loads(text or "{}")
            except json.JSONDecodeError as err:
                raise PlexError("invalid webhook payload JSON") from err
            if not isinstance(data, dict):
                raise PlexError("webhook payload must be a JSON object")
            return data
        raise PlexError("multipart webhook missing payload part")

    # Some relays send raw JSON without a useful content-type.
    try:
        data = json.loads(body.decode("utf-8") or "{}")
    except (UnicodeDecodeError, json.JSONDecodeError) as err:
        raise PlexError(f"unsupported webhook content-type: {content_type!r}") from err
    if not isinstance(data, dict):
        raise PlexError("webhook JSON object required")
    return data


def ping(base_url: str, token: str) -> str:
    """Return server friendly name (root /) or machine id, or raise PlexError."""
    # /identity has no friendlyName; authenticated root does.
    raw = _get_json(base_url, token, "/")
    container = raw.get("MediaContainer") or raw
    name = str(
        container.get("friendlyName")
        or container.get("machineIdentifier")
        or "Plex"
    ).strip()
    return name or "Plex"


def _metadata_to_entry(item: dict[str, Any]) -> MovieEntry:
    title = str(item.get("title") or "").strip()
    year = item.get("year")
    try:
        year_i = int(year) if year is not None else None
    except (TypeError, ValueError):
        year_i = None
    rating_key = item.get("ratingKey")
    try:
        plex_id = int(rating_key) if rating_key is not None else None
    except (TypeError, ValueError):
        plex_id = None
    return MovieEntry(
        title=title,
        year=year_i,
        runtime_minutes=ms_to_minutes(item.get("duration")),
        plex_rating_key=plex_id,
        source="plex",
    )


def _get_json(
    base_url: str,
    token: str,
    path: str,
    params: dict[str, str] | None = None,
) -> dict[str, Any]:
    root = normalize_base_url(base_url)
    token = (token or "").strip()
    if not root or not token:
        raise PlexError("Plex URL and token are required")
    if not path.startswith("/"):
        path = "/" + path
    query = dict(params or {})
    url = f"{root}{path}"
    if query:
        url = f"{url}?{urllib.parse.urlencode(query)}"
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json",
            "X-Plex-Token": token,
            "X-Plex-Product": "ScreenCue",
            "X-Plex-Client-Identifier": "screencue-tonight",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=12) as response:
            body = response.read().decode("utf-8")
    except urllib.error.HTTPError as err:
        detail = err.read().decode("utf-8", errors="replace")
        raise PlexError(f"Plex HTTP {err.code}: {detail[:200]}") from err
    except urllib.error.URLError as err:
        raise PlexError(f"Plex unreachable: {err.reason}") from err
    try:
        data = json.loads(body)
    except json.JSONDecodeError as err:
        raise PlexError("Plex returned invalid JSON") from err
    if not isinstance(data, dict):
        raise PlexError("Plex returned unexpected payload")
    return data
