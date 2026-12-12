"""Resolve which display house overlays should sit on.

Windows / Bigscreen / VR can reshuffle primary and geometry. Persist a choice
and re-resolve against the live screen list instead of a stale QScreen pointer.
Empty-serial panels must not bake virtual-desktop origin into the identity:
Windows makes the new primary the origin, which rewrites every monitor x,y.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable, Sequence

PRIMARY_CHOICE = "primary"
_ORIGIN_RE = re.compile(r"^-?\d+,-?\d+$")


@dataclass(frozen=True)
class ScreenInfo:
    name: str
    serial: str
    manufacturer: str
    model: str
    x: int
    y: int
    width: int
    height: int
    primary: bool = False

    @property
    def orientation(self) -> str:
        return "portrait" if self.height > self.width else "landscape"


def _panel_fields(screen: ScreenInfo) -> tuple[str, str, str, str]:
    mfr = (screen.manufacturer or "").strip()
    model = (screen.model or "").strip() or (screen.name or "").strip()
    name = (screen.name or model).strip()
    return mfr, model, screen.orientation, name


def screen_identity(screen: ScreenInfo) -> str:
    serial = (screen.serial or "").strip()
    if serial:
        return f"serial:{serial}"
    mfr, model, orientation, name = _panel_fields(screen)
    return f"panel:{mfr}|{model}|{orientation}|{name}"


def screen_label(screen: ScreenInfo, *, device_pixel_ratio: float = 1.0) -> str:
    dpr = device_pixel_ratio if device_pixel_ratio and device_pixel_ratio > 0 else 1.0
    phys_w = max(1, int(round(screen.width * dpr)))
    phys_h = max(1, int(round(screen.height * dpr)))
    name = (screen.name or screen.model or "Display").strip()
    bits = [name, f"{phys_w}x{phys_h}"]
    if screen.primary:
        bits.append("primary")
    return " - ".join(bits)


def snapshot_qscreen(screen, *, primary: bool = False) -> ScreenInfo:
    geo = screen.geometry()
    return ScreenInfo(
        name=str(screen.name() or ""),
        serial=str(screen.serialNumber() or ""),
        manufacturer=str(screen.manufacturer() or ""),
        model=str(screen.model() or ""),
        x=int(geo.x()),
        y=int(geo.y()),
        width=int(geo.width()),
        height=int(geo.height()),
        primary=primary,
    )


def live_screens(app) -> list[tuple[object, ScreenInfo]]:
    primary = app.primaryScreen()
    rows = []
    for screen in app.screens():
        rows.append((screen, snapshot_qscreen(screen, primary=screen is primary)))
    return rows


def _parse_panel_key(key: str) -> tuple[str, str, str, str] | None:
    if not key.startswith("panel:"):
        return None
    parts = key[6:].split("|")
    if len(parts) < 3:
        return None
    mfr, model, orientation = parts[0], parts[1], parts[2]
    extra = parts[3] if len(parts) > 3 else ""
    return mfr, model, orientation, extra


def _unique(matches: Sequence[ScreenInfo]) -> ScreenInfo | None:
    if len(matches) == 1:
        return matches[0]
    return None


def find_screen(choice: str | None, screens: Sequence[ScreenInfo]) -> ScreenInfo | None:
    """Return the pinned screen, or None if the pin is missing."""
    if not screens:
        return None
    key = (choice or PRIMARY_CHOICE).strip() or PRIMARY_CHOICE
    if key == PRIMARY_CHOICE:
        return next((s for s in screens if s.primary), screens[0])
    if key.startswith("serial:"):
        serial = key[7:]
        found = _unique([s for s in screens if (s.serial or "").strip() == serial])
        if found is not None:
            return found
    for screen in screens:
        if screen_identity(screen) == key:
            return screen
    parsed = _parse_panel_key(key)
    if parsed is not None:
        mfr, model, orientation, extra = parsed
        same_panel = [
            s for s in screens
            if _panel_fields(s)[:3] == (mfr, model, orientation)
        ]
        if extra and not _ORIGIN_RE.match(extra):
            named = [s for s in same_panel if (s.name or "").strip() == extra]
            found = _unique(named) or _unique(same_panel)
            if found is not None:
                return found
        found = _unique(same_panel)
        if found is not None:
            return found
        if extra and _ORIGIN_RE.match(extra) and same_panel:
            try:
                ox, oy = (int(part) for part in extra.split(",", 1))
            except ValueError:
                ox = oy = 0
            return min(same_panel, key=lambda s: (s.x - ox) ** 2 + (s.y - oy) ** 2)
    for screen in screens:
        if screen.name == key:
            return screen
    return None


def resolve_screen(choice: str | None, screens: Sequence[ScreenInfo]) -> ScreenInfo:
    if not screens:
        raise ValueError("no screens")
    primary = next((s for s in screens if s.primary), screens[0])
    found = find_screen(choice, screens)
    return found if found is not None else primary


def resolve_qscreen(app, choice: str | None):
    rows = live_screens(app)
    infos = [info for _, info in rows]
    wanted = resolve_screen(choice, infos)
    for screen, info in rows:
        if info == wanted:
            return screen
    return app.primaryScreen()


def combo_choices(app) -> list[tuple[str, str]]:
    """Return (choice_key, label) including the Windows-primary sentinel."""
    rows = live_screens(app)
    items = [(PRIMARY_CHOICE, "Windows primary")]
    for screen, info in rows:
        items.append(
            (
                screen_identity(info),
                screen_label(info, device_pixel_ratio=float(screen.devicePixelRatio() or 1.0)),
            )
        )
    return items


def identities(screens: Iterable[ScreenInfo]) -> list[str]:
    return [screen_identity(s) for s in screens]
