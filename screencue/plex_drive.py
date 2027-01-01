"""Match Plex sessions to Tonight lineup and derive full house-clock drive."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Sequence

from .lineup import LineupEntry, MovieEntry

_TITLE_NOISE = re.compile(r"[^a-z0-9]+")


@dataclass(frozen=True)
class DriveDecision:
    film_index: int
    elapsed_seconds: float
    desired_state: str  # running | paused
    should_autostart: bool
    announcement_title: str
    rating_key: str | None
    view_offset_ms: int | None
    duration_ms: int | None
    player_state: str


def normalize_title(title: str | None) -> str:
    text = (title or "").strip().lower()
    text = _TITLE_NOISE.sub(" ", text)
    return " ".join(text.split())


def match_lineup_session(
    lineup: Sequence[LineupEntry],
    sessions: Sequence[dict],
) -> int | None:
    """Return lineup index for the best matching active movie session, or None."""
    if not lineup or not sessions:
        return None
    candidates: list[tuple[int, int, int]] = []  # (priority, lineup_index, session_ord)
    for s_ord, row in enumerate(sessions):
        state = str(row.get("player_state") or "").strip().lower()
        if state in ("stopped",):
            continue
        playing_boost = 0 if state == "playing" else 1
        idx = _match_one(lineup, row)
        if idx is None:
            continue
        candidates.append((playing_boost, idx, s_ord))
    if not candidates:
        return None
    candidates.sort()
    return candidates[0][1]


def _match_one(lineup: Sequence[LineupEntry], row: dict) -> int | None:
    rating_key = row.get("rating_key")
    if rating_key is not None and str(rating_key).strip():
        key = str(rating_key).strip()
        for index, movie in enumerate(lineup):
            if not isinstance(movie, MovieEntry):
                continue
            if movie.plex_rating_key is not None and str(movie.plex_rating_key) == key:
                return index
    title = normalize_title(row.get("title") or getattr(row.get("entry"), "title", ""))
    year = row.get("year")
    if year is None:
        entry = row.get("entry")
        year = getattr(entry, "year", None) if entry is not None else None
    try:
        year_i = int(year) if year is not None else None
    except (TypeError, ValueError):
        year_i = None
    if not title:
        return None
    for index, movie in enumerate(lineup):
        if not isinstance(movie, MovieEntry):
            continue
        if normalize_title(movie.title) != title:
            continue
        if year_i is not None and movie.year is not None and int(movie.year) != year_i:
            continue
        return index
    return None


def apply_drive_to_state(
    lineup: Sequence[LineupEntry],
    sessions: Sequence[dict],
    *,
    clock_state: str,
    manual_pause_override: bool,
) -> DriveDecision | None:
    """If a lineup film is in Plex, return how the house clock should follow it."""
    index = match_lineup_session(lineup, sessions)
    if index is None:
        return None
    row = _session_for_index(lineup, sessions, index)
    if row is None:
        return None
    view_offset = row.get("view_offset_ms")
    try:
        elapsed = max(0.0, float(view_offset) / 1000.0) if view_offset is not None else 0.0
    except (TypeError, ValueError):
        elapsed = 0.0
    player_state = str(row.get("player_state") or "playing").strip().lower() or "playing"
    if manual_pause_override:
        desired = "paused"
    elif player_state == "paused":
        desired = "paused"
    else:
        desired = "running"
    if index + 1 < len(lineup):
        announcement = lineup[index + 1].title
    else:
        announcement = lineup[index].title if lineup else ""
    return DriveDecision(
        film_index=index,
        elapsed_seconds=elapsed,
        desired_state=desired,
        should_autostart=(clock_state == "stopped"),
        announcement_title=announcement,
        rating_key=str(row.get("rating_key")) if row.get("rating_key") is not None else None,
        view_offset_ms=int(view_offset) if view_offset is not None else None,
        duration_ms=row.get("duration_ms"),
        player_state=player_state,
    )


def _session_for_index(lineup: Sequence[LineupEntry], sessions: Sequence[dict], index: int) -> dict | None:
    movie = lineup[index]
    # Prefer the session that matched this index (rating key first).
    if movie.plex_rating_key is not None:
        key = str(movie.plex_rating_key)
        for row in sessions:
            if str(row.get("rating_key") or "") == key:
                return row
    title = normalize_title(movie.title)
    for row in sessions:
        row_title = normalize_title(row.get("title") or getattr(row.get("entry"), "title", ""))
        if row_title == title:
            return row
    return None
