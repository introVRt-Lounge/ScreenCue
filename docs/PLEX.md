# Plex (optional)

Optional house-library integration for **Tonight**. Plex is a **library / session** source. It is **not** Bigscreen: ScreenCue may be shown on a Bigscreen surface, but that does not imply anything about Plex, and Plex does not imply Bigscreen. First-night flow: [OPERATOR.md](OPERATOR.md).

Leave Config URL/token blank to disable.

## What it does

| Place | Action |
|-------|--------|
| Config → Server URL + Token | How ScreenCue reaches PMS. **Test Plex** hits the authenticated server root. |
| Tonight → **Plex** | Search movie hubs; fill title / year / **file duration** (better for announce-before-end than TMDB guesses). |
| Tonight → **Plex now** | Operator click: import a movie that is currently playing on that PMS into the lineup. Does not Start the clock by itself. |
| Tonight → **Start house clock when Plex movie plays** | Opt-in fallback. While the house clock is **stopped**, a **new** movie session (5s poll) or a Plex Pass webhook Starts ScreenCue when the session is **not** a Tonight lineup match. |
| Tonight → **Show logo during Plex end credits** | Opt-in (default on). When PMS has credit markers for the playing movie, hold the house logo for the **final** end-titles window (`viewOffset` inside that marker). During the hold, the house URL ripples every 30s. Quiet during the film body; no-op if markers are missing. |
| Tonight lineup match (automatic) | When an active Plex movie session matches a lineup row (`plex_rating_key`, else title+year), **Plex drives ScreenCue fully**: auto-Start, `elapsed` follows `viewOffset`, pause follows `Player.state` (manual Pause still overrides until Resume), UP NEXT / announce-before-end target that slot, credits markers only for that film. |

## Reachability (LAN / Tailscale)

ScreenCue must open the URL you configure **from the PC running ScreenCue**.

1. Prefer an address you can load in a browser from that PC (`http://HOST:32400/web`).
2. Use **LAN** (`http://192.168.x.x:32400`) or a **Tailscale** MagicDNS / `100.x` URL that actually routes to PMS.
3. PMS must accept connections on that interface (Docker **host** network is fine; container-only `127.0.0.1` publish is not).
4. Different Tailscales between ScreenCue and PMS will not talk over `100.x` - use LAN or put both on the same tailnet.

`ALLOWED_NETWORKS` / claim settings on PMS affect *auth shortcuts*, not whether TCP reaches `:32400`. ScreenCue always sends `X-Plex-Token`.

## Token

Need an account token for the signed-in PMS owner (Plex Pass for webhooks).

Common approaches:

- [Finding an authentication token / X-Plex-Token](https://support.plex.tv/articles/204059436-finding-an-authentication-token-x-plex-token/) (temporary token from Plex Web XML).
- Or read `PlexOnlineToken` from the server `Preferences.xml` on the machine that hosts PMS (ops only; never commit it).

Paste into Config → **Token** (stored under `%LOCALAPPDATA%\ScreenCue` only).

## Settings keys

```ini
[integrations]
plex_base_url=http://192.168.86.73:32400
plex_token=YOUR_TOKEN
plex_start_enabled=true
plex_credits_logo_enabled=true

[api]
lineup_enabled=true
lineup_host=0.0.0.0
lineup_port=8765
```

`plex_start_enabled` and `plex_credits_logo_enabled` mirror the Tonight checkboxes. Credits logo uses `/library/metadata/{id}?includeMarkers=1` and prefers a `final` credits marker.

## Webhook (Plex Pass)

Push Start without waiting for the poll:

1. Lineup API must listen on an address **the PMS host can reach** - not `127.0.0.1` only. Use `0.0.0.0` or a LAN/Tailscale bind on the ScreenCue PC.
2. Account → [Webhooks](https://support.plex.tv/articles/115002267687-webhooks/) (or plex.tv API `POST /api/v2/user/webhooks` with `urls[]=`).
3. URL: `http://<screencue-host>:<port>/v1/plex/webhook`

ScreenCue accepts JSON or Plex multipart (`payload` part). It Starts only for `media.play` / `playback.started` when `Metadata.type` is `movie`, and only if the house clock is stopped.

Details: [LINEUP_API.md](LINEUP_API.md).

### Smoke test

From the PMS host:

```bash
curl -sS -X POST http://SCREENCUE_HOST:8765/v1/plex/webhook \
  -H "Content-Type: application/json" \
  -d '{"event":"media.play","Metadata":{"type":"movie","title":"probe"}}'
```

Expect `{"ok": true, "event": "media.play", "start": true}` when Start-from-Plex is enabled.

## House reference (introVRt / Teemo)

Typical lounge layout (change if your IPs move):

| Role | Where |
|------|--------|
| PMS | Docker `plex` on Proxmox, host network, e.g. `http://192.168.86.73:32400` |
| ScreenCue | Windows Teemo, API `0.0.0.0:8765`, webhook `http://192.168.86.101:8765/v1/plex/webhook` |

Friendly name on that PMS may also say "Teemo" - that is the **Plex server** nickname, not the Windows hostname.

## Related

- Design notes: [plans/2026-11-21-optional-plex.md](plans/2026-11-21-optional-plex.md)
- TMDB catalogue search: [TMDB.md](TMDB.md)
- Lineup HTTP API: [LINEUP_API.md](LINEUP_API.md)
