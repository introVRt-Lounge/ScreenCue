"""Corner eligibility + rotate modes for overlay placement."""
from __future__ import annotations

import random
from dataclasses import dataclass, field

CORNERS = ("top left", "top right", "bottom left", "bottom right")
MODES = ("fixed", "sequence", "random")


@dataclass
class PlacementPolicy:
    """Which corners may be used and how they advance per appearance."""

    corners: list[str] = field(default_factory=lambda: ["bottom left"])
    mode: str = "fixed"  # fixed | sequence | random
    _sequence_index: int = 0

    def __post_init__(self):
        cleaned = []
        for corner in self.corners:
            name = (corner or "").strip().lower()
            if name in CORNERS and name not in cleaned:
                cleaned.append(name)
        self.corners = cleaned or ["bottom left"]
        mode = (self.mode or "fixed").strip().lower()
        self.mode = mode if mode in MODES else "fixed"

    def to_dict(self) -> dict:
        return {"corners": list(self.corners), "mode": self.mode}

    @classmethod
    def from_dict(cls, raw: dict | None) -> PlacementPolicy:
        data = raw or {}
        return cls(corners=list(data.get("corners") or ["bottom left"]), mode=str(data.get("mode") or "fixed"))

    def reset(self) -> None:
        self._sequence_index = 0

    def next_anchor(self, rng: random.Random | None = None) -> str:
        pool = self.corners
        if self.mode == "fixed" or len(pool) == 1:
            return pool[0]
        if self.mode == "random":
            pick = rng.choice(pool) if rng is not None else random.choice(pool)
            return pick
        # sequence
        anchor = pool[self._sequence_index % len(pool)]
        self._sequence_index += 1
        return anchor
