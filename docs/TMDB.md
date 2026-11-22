# TMDB (The Movie Database)

Optional catalogue helper for **Tonight** lineup metadata. Leave the Config key blank to ignore it. First-night flow: [OPERATOR.md](OPERATOR.md).

## What it does

| Place | Action |
|-------|--------|
| Config → TMDB API key | Stores the v3 key under `%LOCALAPPDATA%\ScreenCue` (never commit live keys). |
| Tonight → **TMDB** | Search TMDB; pick a hit; fills title, year, and catalogue runtime on the selected (or new) film. |

Runtime from TMDB is a **catalogue** estimate. Prefer **Plex** search when you want the actual file length for announce-before-end. See [PLEX.md](PLEX.md).

Source on the lineup row shows as `TMDB`. Runtime is locked until you clear the source / edit as manual.

## Get a key

1. Create or sign in at [themoviedb.org](https://www.themoviedb.org/).
2. Account → **Settings** → **API** ([settings/api](https://www.themoviedb.org/settings/api)).
3. Request a **Developer** API key if you do not have one yet.
4. Copy **API Key (v3 auth)** - that is the string ScreenCue wants (not the v4 Bearer token alone).

ScreenCue calls TMDB v3 with `api_key=` (see `tmdb.py`).

## Settings keys

In `%LOCALAPPDATA%\ScreenCue\settings.ini`:

```ini
[integrations]
tmdb_api_key=YOUR_V3_KEY
```

Or paste the key on **Config** and leave the field; it syncs on edit finished.

## Attribution

TMDB terms require attribution for apps that use their API/data. ScreenCue shows the required notice in About: "This product uses the TMDB API but is not endorsed or certified by TMDB." See [TMDB FAQ attribution](https://developer.themoviedb.org/docs/faq) and [logos](https://www.themoviedb.org/about/logos-attribution).

## Related

- Design notes: [plans/2026-11-21-tonight-lineup-tmdb-api.md](plans/2026-11-21-tonight-lineup-tmdb-api.md)
- Local lineup HTTP API: [LINEUP_API.md](LINEUP_API.md)
