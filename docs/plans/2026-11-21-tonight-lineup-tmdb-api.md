# Tonight lineup + TMDB + local API Implementation Plan

> **For Claude:** Implement task-by-task with TDD. Issues #30-#35.

**Goal:** Make Tonight an ordered evening movie lineup with TMDB-assisted metadata, schedule features driven by runtime, smarter corner placement, and a localhost HTTP API for OpenACP / external callers.

**Architecture:** Pure `lineup` + `tmdb` + `lineup_api` modules own data and HTTP. `Settings` / `Timeline` consume them. No Bigscreen detection - Start begins a house clock; announce-before-end and logo counts use declared runtimes.

**Tech Stack:** PySide6, stdlib `http.server` or `ThreadingHTTPServer`, TMDB v3 (`/search/movie`, `/movie/{id}`), QSettings / JSON under `%LOCALAPPDATA%\ScreenCue`.

---

## Issues → PR grouping

| PR | Issues | Scope |
|----|--------|--------|
| **A** | #30 (+ #33 time widgets foundation) | Lineup model, persist, Tonight UI (add/reorder/remove), QTimeEdit for movie runtime + overlay intervals/durations |
| **B** | #31 #32 #33 | TMDB key + search, grey runtime when from API, announce-before-end, subtle logo appearance count |
| **C** | #34 | Eligible corners + sequence / random rotate (incl. "random" placement) |
| **D** | #35 | Local HTTP API (`127.0.0.1` default), Settings bind host/port, ping OpenACP |

---

## API contract (for OpenACP / #35)

Base: `http://127.0.0.1:8765` (configurable). **No auth.**

| Method | Path | Body / notes |
|--------|------|----------------|
| GET | `/v1/health` | `{ "ok": true, "version": "0.x.y" }` |
| GET | `/v1/lineup` | Current lineup JSON |
| PUT | `/v1/lineup` | Replace lineup (see schema) |

```json
{
  "movies": [
    {
      "title": "Freaky Friday",
      "year": 2003,
      "runtime_minutes": 97,
      "tmdb_id": 10330,
      "source": "tmdb"
    }
  ],
  "announce_before_end_minutes": 10,
  "heading": "UP NEXT"
}
```

OpenACP (movie-poll-agent) should POST/PUT when a poll settles; configure `SCREENCUE_LINEUP_URL` (or similar) to Teemo's ScreenCue listener. Peer session: [/sessions/c88c8925-1276-4ba3-9ba4-eb72fcacc7c8](/sessions/c88c8925-1276-4ba3-9ba4-eb72fcacc7c8) (archived at plan time - wake when API ships).

---

### Task 1: Lineup model + tests (#30)

**Files:** Create `lineup.py`, `test_lineup.py`

### Task 2: Persist + migrate legacy `content/movie`

### Task 3: Tonight UI for ordered movies + QTimeEdit runtimes

### Task 4: Overlay interval/duration → time editors (#30/#33 widgets)

### Task 5: TMDB client + Settings key (#31)

### Task 6: Announce-before-end + logo count (#32 #33)

### Task 7: Corner eligibility + rotate modes (#34)

### Task 8: HTTP API + OpenACP ping (#35)

---

## Friction / kill criteria

- **No auth on API:** bind `127.0.0.1` by default. Kill if anyone asks to expose on `0.0.0.0` without Tailscale/LAN awareness.
- **TMDB key in LocalAppData only** - never commit.
- **Announce-before-end** assumes Start = first-movie start. Kill if operators need wall-clock sync with Plex - that is a follow-up issue, not Bigscreen sniffing.
- OpenACP is archived; wake only when `/v1/lineup` is live with a concrete Teemo URL.
