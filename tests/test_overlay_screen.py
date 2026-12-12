"""Overlay target-screen identity and fallback contracts."""
from __future__ import annotations

import unittest

from screencue.overlay_screen import (
    PRIMARY_CHOICE,
    ScreenInfo,
    resolve_screen,
    screen_identity,
    screen_label,
)


def _screen(**kwargs) -> ScreenInfo:
    defaults = dict(
        name="Display",
        serial="",
        manufacturer="",
        model="",
        x=0,
        y=0,
        width=1920,
        height=1080,
        primary=False,
    )
    defaults.update(kwargs)
    return ScreenInfo(**defaults)


class OverlayScreenTests(unittest.TestCase):
    def test_serial_identity_wins(self):
        screen = _screen(name="Vissles-M", serial="18250023", manufacturer="gn A/S", model="Vissles-M")
        self.assertEqual(screen_identity(screen), "serial:18250023")

    def test_identical_panels_use_orientation_when_serial_missing(self):
        landscape = _screen(
            name="27MQ95FSHDRU (1)",
            manufacturer="WAN",
            model="27MQ95FSHDRU",
            width=1707,
            height=960,
        )
        portrait = _screen(
            name="27MQ95FSHDRU (2)",
            manufacturer="WAN",
            model="27MQ95FSHDRU",
            width=960,
            height=1707,
        )
        self.assertNotEqual(screen_identity(landscape), screen_identity(portrait))
        self.assertIn("landscape", screen_identity(landscape))
        self.assertIn("portrait", screen_identity(portrait))

    def test_primary_choice_follows_current_primary(self):
        screens = [
            _screen(name="A", serial="aaa", primary=False),
            _screen(name="B", serial="bbb", primary=True, x=1920),
        ]
        chosen = resolve_screen(PRIMARY_CHOICE, screens)
        self.assertEqual(chosen.serial, "bbb")

    def test_chosen_serial_stays_put_when_primary_changes(self):
        movie = _screen(name="Vissles-M", serial="18250023", primary=False)
        other = _screen(name="Other", serial="zzz", primary=True)
        chosen = resolve_screen("serial:18250023", [movie, other])
        self.assertEqual(chosen.name, "Vissles-M")

    def test_missing_choice_falls_back_to_primary(self):
        screens = [
            _screen(name="A", serial="aaa", primary=True),
            _screen(name="B", serial="bbb", primary=False),
        ]
        chosen = resolve_screen("serial:gone", screens)
        self.assertEqual(chosen.serial, "aaa")

    def test_label_includes_physical_ish_size(self):
        screen = _screen(name="Vissles-M", width=1280, height=720, primary=True)
        label = screen_label(screen, device_pixel_ratio=1.5)
        self.assertIn("Vissles-M", label)
        self.assertIn("1920x1080", label)
        self.assertIn("primary", label.lower())


if __name__ == "__main__":
    unittest.main()
