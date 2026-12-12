"""Resolve which display house overlays should sit on.

Windows / Bigscreen / VR can reshuffle primary and geometry. Persist a choice
and re-resolve against the live screen list instead of a stale QScreen pointer.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Sequence

PRIMARY_CHOICE = "primary"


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


def screen_identity(screen: ScreenInfo) -> str:
    serial = (screen.serial or "").strip()
    if serial:
        return f"serial:{serial}"
    mfr = (screen.manufacturer or "").strip()
    model = (screen.model or "").strip() or (screen.name or "").strip()
    return f"panel:{mfr}|{model}|{screen.orientation}|{screen.x},{screen.y}"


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


def resolve_screen(choice: str | None, screens: Sequence[ScreenInfo]) -> ScreenInfo:
    if not screens:
        raise ValueError("no screens")
    primary = next((s for s in screens if s.primary), screens[0])
    key = (choice or PRIMARY_CHOICE).strip() or PRIMARY_CHOICE
    if key == PRIMARY_CHOICE:
        return primary
    for screen in screens:
        if screen_identity(screen) == key:
            return screen
    # Name match as a second chance when serials are empty and names stayed stable.
    for screen in screens:
        if screen.name == key:
            return screen
    return primary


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
