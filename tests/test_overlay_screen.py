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

    def test_empty_serial_identity_ignores_desktop_origin(self):
        panel = _screen(
            name="27MQ95FSHDRU (2)",
            manufacturer="WAN",
            model="27MQ95FSHDRU",
            width=960,
            height=1707,
            x=-2080,
            y=-2152,
        )
        ident = screen_identity(panel)
        self.assertNotIn("-2080", ident)
        self.assertNotIn("-2152", ident)
        self.assertIn("27MQ95FSHDRU (2)", ident)

    def test_empty_serial_pin_survives_primary_origin_remap(self):
        landscape = _screen(
            name="27MQ95FSHDRU (1)",
            manufacturer="WAN",
            model="27MQ95FSHDRU",
            width=1707,
            height=960,
            x=-640,
            y=-1440,
            primary=False,
        )
        portrait = _screen(
            name="27MQ95FSHDRU (2)",
            manufacturer="WAN",
            model="27MQ95FSHDRU",
            width=960,
            height=1707,
            x=-2080,
            y=-2152,
            primary=True,
        )
        vissles = _screen(
            name="Vissles-M",
            serial="18250023",
            manufacturer="gn A/S",
            model="Vissles-M",
            width=1280,
            height=720,
            x=0,
            y=0,
            primary=False,
        )
        choice = screen_identity(portrait)
        remapped = [
            _screen(
                name="27MQ95FSHDRU (1)",
                manufacturer="WAN",
                model="27MQ95FSHDRU",
                width=1707,
                height=960,
                x=0,
                y=0,
                primary=True,
            ),
            _screen(
                name="27MQ95FSHDRU (2)",
                manufacturer="WAN",
                model="27MQ95FSHDRU",
                width=960,
                height=1707,
                x=-960,
                y=-747,
                primary=False,
            ),
            _screen(
                name="Vissles-M",
                serial="18250023",
                manufacturer="gn A/S",
                model="Vissles-M",
                width=1280,
                height=720,
                x=1707,
                y=0,
                primary=False,
            ),
        ]
        chosen = resolve_screen(choice, remapped)
        self.assertEqual(chosen.name, "27MQ95FSHDRU (2)")
        self.assertEqual(chosen.orientation, "portrait")
        self.assertFalse(chosen.primary)

    def test_legacy_origin_key_still_finds_panel_after_remap(self):
        remapped = [
            _screen(
                name="27MQ95FSHDRU (1)",
                manufacturer="WAN",
                model="27MQ95FSHDRU",
                width=1707,
                height=960,
                x=0,
                y=0,
                primary=True,
            ),
            _screen(
                name="27MQ95FSHDRU (2)",
                manufacturer="WAN",
                model="27MQ95FSHDRU",
                width=960,
                height=1707,
                x=-960,
                y=-747,
                primary=False,
            ),
        ]
        chosen = resolve_screen("panel:WAN|27MQ95FSHDRU|portrait|-2080,-2152", remapped)
        self.assertEqual(chosen.name, "27MQ95FSHDRU (2)")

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
