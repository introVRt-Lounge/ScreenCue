"""Ordered evening movie lineup + schedule helpers driven by runtime metadata."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Sequence


SOURCES = frozenset({"manual", "tmdb", "api", "plex"})


@dataclass
class MovieEntry:
    title: str
    year: int | None = None
    runtime_minutes: int | None = None
    tmdb_id: int | None = None
    plex_rating_key: int | None = None
    source: str = "manual"

    def __post_init__(self):
        self.title = (self.title or "").strip()
        source = (self.source or "manual").strip().lower()
        self.source = source if source in SOURCES else "manual"
        if self.year is not None:
            self.year = int(self.year)
        if self.runtime_minutes is not None:
            self.runtime_minutes = max(0, int(self.runtime_minutes))
        if self.tmdb_id is not None:
            self.tmdb_id = int(self.tmdb_id)
        if self.plex_rating_key is not None:
            self.plex_rating_key = int(self.plex_rating_key)

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": "movie",
            "title": self.title,
            "year": self.year,
            "runtime_minutes": self.runtime_minutes,
            "tmdb_id": self.tmdb_id,
            "plex_rating_key": self.plex_rating_key,
            "source": self.source,
        }

    @classmethod
    def from_dict(cls, raw: dict[str, Any] | None) -> MovieEntry:
        data = raw or {}
        return cls(
            title=str(data.get("title") or ""),
            year=_optional_int(data.get("year")),
            runtime_minutes=_optional_int(data.get("runtime_minutes")),
            tmdb_id=_optional_int(data.get("tmdb_id")),
            plex_rating_key=_optional_int(data.get("plex_rating_key")),
            source=str(data.get("source") or "manual"),
        )


ACTIVITY_SOURCES = frozenset({"manual", "api"})


@dataclass
class ActivityEntry:
    """A non-movie lineup slot (games, Q&A, etc.) - advertised via UP NEXT but never Plex-driven."""

    title: str
    runtime_minutes: int | None = None
    source: str = "manual"

    def __post_init__(self):
        self.title = (self.title or "").strip()
        source = (self.source or "manual").strip().lower()
        self.source = source if source in ACTIVITY_SOURCES else "manual"
        if self.runtime_minutes is not None:
            self.runtime_minutes = max(0, int(self.runtime_minutes))

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": "activity",
            "title": self.title,
            "runtime_minutes": self.runtime_minutes,
            "source": self.source,
        }

    @classmethod
    def from_dict(cls, raw: dict[str, Any] | None) -> ActivityEntry:
        data = raw or {}
        return cls(
            title=str(data.get("title") or ""),
            runtime_minutes=_optional_int(data.get("runtime_minutes")),
            source=str(data.get("source") or "manual"),
        )


LineupEntry = MovieEntry | ActivityEntry


def _entry_from_dict(raw: dict[str, Any] | None) -> LineupEntry:
    data = raw or {}
    kind = str(data.get("kind") or "movie").strip().lower()
    if kind == "activity":
        return ActivityEntry.from_dict(data)
    return MovieEntry.from_dict(data)


@dataclass
class TonightLineup:
    movies: list[LineupEntry] = field(default_factory=list)
    announce_before_end_minutes: int | None = None
    heading: str = "UP NEXT"

    def announcement_title(self) -> str:
        """Title used for UP NEXT: next film if present, else the only film."""
        if len(self.movies) >= 2:
            return self.movies[1].title
        if self.movies:
            return self.movies[0].title
        return ""

    def first_runtime_minutes(self) -> int | None:
        if not self.movies:
            return None
        runtime = self.movies[0].runtime_minutes
        return runtime if runtime and runtime > 0 else None

    def add(self, movie: LineupEntry) -> None:
        if movie.title:
            self.movies.append(movie)

    def remove(self, index: int) -> None:
        if 0 <= index < len(self.movies):
            del self.movies[index]

    def move(self, from_index: int, to_index: int) -> None:
        if from_index == to_index:
            return
        if not (0 <= from_index < len(self.movies) and 0 <= to_index < len(self.movies)):
            return
        movie = self.movies.pop(from_index)
        self.movies.insert(to_index, movie)

    def replace(self, movies: Sequence[LineupEntry]) -> None:
        self.movies = [m for m in movies if m.title]

    def to_dict(self) -> dict[str, Any]:
        return {
            "movies": [m.to_dict() for m in self.movies],
            "announce_before_end_minutes": self.announce_before_end_minutes,
            "heading": self.heading,
        }

    @classmethod
    def from_dict(cls, raw: dict[str, Any] | None) -> TonightLineup:
        data = raw or {}
        movies = [_entry_from_dict(item) for item in (data.get("movies") or [])]
        movies = [m for m in movies if m.title]
        return cls(
            movies=movies,
            announce_before_end_minutes=_optional_int(data.get("announce_before_end_minutes")),
            heading=str(data.get("heading") or "UP NEXT"),
        )

    @classmethod
    def from_movies(cls, movies: Iterable[LineupEntry]) -> TonightLineup:
        return cls(movies=[m for m in movies if m.title])

    @classmethod
    def migrate_legacy_title(cls, title: str) -> TonightLineup:
        title = (title or "").strip()
        if not title:
            return cls()
        return cls(movies=[MovieEntry(title=title, source="manual")])

    def save(self, path: Path) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.to_dict(), indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> TonightLineup:
        path = Path(path)
        if not path.exists():
            return cls()
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return cls()
        if not isinstance(raw, dict):
            return cls()
        return cls.from_dict(raw)


def estimate_logo_appearances(runtime_minutes: int | None, interval_minutes: int) -> int | None:
    if not runtime_minutes or runtime_minutes <= 0 or interval_minutes <= 0:
        return None
    return runtime_minutes // interval_minutes


def announce_at_elapsed_minutes(runtime_minutes: int | None, before_end: int | None) -> int | None:
    if not runtime_minutes or runtime_minutes <= 0:
        return None
    if before_end is None or before_end < 0:
        return None
    at = runtime_minutes - before_end
    return at if at > 0 else None


def minutes_to_hm(total_minutes: int) -> tuple[int, int]:
    total = max(0, int(total_minutes))
    return divmod(total, 60)


def hm_to_minutes(hours: int, minutes: int) -> int:
    return max(0, int(hours)) * 60 + max(0, int(minutes))


def format_runtime(runtime_minutes: int | None) -> str:
    if runtime_minutes is None:
        return ""
    hours, minutes = minutes_to_hm(runtime_minutes)
    return f"{hours}:{minutes:02d}"


def _optional_int(value: Any) -> int | None:
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None
