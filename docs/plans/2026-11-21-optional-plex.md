# Optional Plex integration (#48)

**Goal:** Optional Plex library + session helpers for Tonight lineup metadata. No Bigscreen coupling. No automatic Start / playback detection.

**Why it helps:** Plex file `duration` is the real reel length (good for announce-before-end). TMDB runtimes are catalogue guesses. Operator may already have tonight's film queued on the house Plex server.

**Non-goals:** Bigscreen sniffing; assuming ScreenCue-in-Bigscreen implies Plex; auto house-clock Start on `media.play`.

## Slice

| Piece | Behavior |
|-------|----------|
| Config | Base URL + token (LocalAppData). Empty = off. |
| Tonight Plex search | `/hubs/search` movies → fill selected row (source=`plex`). |
| Tonight Plex now | `/status/sessions` movie sessions → pick/import (operator click). |

## Follow-ups (not this PR)

- Arm Start on next matching Plex session (opt-in poll).
- Webhook receiver (needs Plex Pass + inbound URL).
