"""The Movie Database (TMDB) v3 helpers for ScreenCue lineup search."""
from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from .lineup import MovieEntry

API_ROOT = "https://api.themoviedb.org/3"
USER_AGENT = "ScreenCue/0.2 (+https://github.com/introVRt-Lounge/ScreenCue)"


class TmdbError(RuntimeError):
    pass


def search_movies(api_key: str, query: str, *, language: str = "en-US") -> list[dict[str, Any]]:
    query = (query or "").strip()
    if not query or not (api_key or "").strip():
        return []
    raw = _get_json(
        "/search/movie",
        api_key,
        {"query": query, "include_adult": "false", "language": language},
    )
    hits = []
    for item in raw.get("results") or []:
        release = str(item.get("release_date") or "")
        year = int(release[:4]) if len(release) >= 4 and release[:4].isdigit() else None
        hits.append(
            {
                "id": int(item["id"]),
                "title": str(item.get("title") or item.get("original_title") or "").strip(),
                "year": year,
                "overview": str(item.get("overview") or "").strip(),
            }
        )
    return [h for h in hits if h["title"]]


def movie_to_entry(api_key: str, tmdb_id: int, *, language: str = "en-US") -> MovieEntry:
    raw = _get_json(f"/movie/{int(tmdb_id)}", api_key, {"language": language})
    release = str(raw.get("release_date") or "")
    year = int(release[:4]) if len(release) >= 4 and release[:4].isdigit() else None
    runtime = raw.get("runtime")
    return MovieEntry(
        title=str(raw.get("title") or raw.get("original_title") or "").strip(),
        year=year,
        runtime_minutes=int(runtime) if runtime else None,
        tmdb_id=int(raw.get("id") or tmdb_id),
        source="tmdb",
    )


def _get_json(path: str, api_key: str, params: dict[str, str] | None = None) -> dict[str, Any]:
    query = dict(params or {})
    query["api_key"] = api_key.strip()
    url = f"{API_ROOT}{path}?{urllib.parse.urlencode(query)}"
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=12) as response:
            body = response.read().decode("utf-8")
    except urllib.error.HTTPError as err:
        detail = err.read().decode("utf-8", errors="replace")
        raise TmdbError(f"TMDB HTTP {err.code}: {detail[:200]}") from err
    except urllib.error.URLError as err:
        raise TmdbError(f"TMDB unreachable: {err.reason}") from err
    try:
        data = json.loads(body)
    except json.JSONDecodeError as err:
        raise TmdbError("TMDB returned invalid JSON") from err
    if not isinstance(data, dict):
        raise TmdbError("TMDB returned unexpected payload")
    return data
