# ScreenCue local lineup API

No authentication. Default bind: `127.0.0.1:8765` (Config page can change host/port).

Operator guides: [OPERATOR.md](OPERATOR.md), [TMDB.md](TMDB.md), [PLEX.md](PLEX.md).

## Endpoints

### `GET /v1/health`

```json
{ "ok": true, "version": "0.4.0" }
```

`version` matches `APP_VERSION` in `screencue/app_version.py` (whatever is currently shipping).

### `GET /v1/lineup`

Returns the current Tonight lineup (`movies`, `announce_before_end_minutes`, `heading`).

Each entry in `movies` carries a `"kind"` field: `"movie"` (default when omitted,
for back-compat with older integrations) or `"activity"` for a non-movie slot
(games, Q&A, etc.) that's still advertised via UP NEXT but never Plex-driven.
Activity entries only have `title`, `runtime_minutes`, and `source` - no
`year`, `tmdb_id`, or `plex_rating_key`.

### `POST /v1/plex/webhook`

Optional Plex Pass webhook target. Accepts JSON or Plex multipart (`payload` part). When Tonight has **Start house clock when Plex movie plays** enabled and the event is `media.play` / `playback.started` for a movie, ScreenCue Starts the house clock (only if currently stopped).

Point Plex Account → Webhooks at `http://<host-reachable-from-PMS>:PORT/v1/plex/webhook`. Use API host `0.0.0.0` (or a Tailscale/LAN address) on ScreenCue - `127.0.0.1` is invisible to the Plex machine.

### `PUT /v1/lineup`

Replace the lineup. Example:

```json
{
  "movies": [
    {
      "title": "Freaky Friday",
      "year": 2003,
      "runtime_minutes": 97,
      "tmdb_id": 10330,
      "plex_rating_key": null,
      "source": "api"
    },
    {
      "title": "The Matrix",
      "year": 1999,
      "runtime_minutes": 136,
      "source": "plex",
      "plex_rating_key": 217346
    },
    {
      "kind": "activity",
      "title": "VRChat games",
      "runtime_minutes": 45,
      "source": "manual"
    }
  ],
  "announce_before_end_minutes": 10,
  "heading": "UP NEXT"
}
```

## OpenACP / movie-poll-agent

Point a config value such as `SCREENCUE_LINEUP_URL=http://<teemo-lan-or-tailscale>:8765` and `PUT /v1/lineup` when a poll settles. Prefer Tailscale or LAN over exposing `0.0.0.0` on the public internet.
