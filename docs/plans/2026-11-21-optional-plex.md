# Optional Plex integration (#48) + Start (#50)

**Status:** Shipped through 0.3.1. Keep as design notes; operator truth is [../PLEX.md](../PLEX.md).

**Goal (as built):** Optional Plex library + session helpers for Tonight metadata, plus **opt-in** house-clock Start from Plex play (poll and/or webhook). No Bigscreen coupling.

**Why it helps:** Plex file `duration` is the real reel length (good for announce-before-end). TMDB runtimes are catalogue guesses. Operator may already have tonight's film queued on the house Plex server.

**Non-goals (still true):** Bigscreen sniffing; assuming ScreenCue-in-Bigscreen implies Plex; Start without the operator enabling **Start house clock when Plex movie plays**.

## Slice (#48)

| Piece | Behavior |
|-------|----------|
| Config | Base URL + token (LocalAppData). Empty = off. |
| Tonight Plex search | `/hubs/search` movies → fill selected row (source=`plex`). |
| Tonight Plex now | `/status/sessions` movie sessions → pick/import (operator click). |

## Follow-up (#50) - done

- Opt-in Start house clock from Plex play: poll `/status/sessions` + `POST /v1/plex/webhook`.
- Config tip: Plex URL must be reachable from ScreenCue (LAN or Tailscale). Webhook needs API host reachable from PMS.
