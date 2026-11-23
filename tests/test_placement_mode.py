"""Placement corner rotate contracts."""
from __future__ import annotations

import random
import unittest

import screencue.placement_mode as pm


class PlacementModeTests(unittest.TestCase):
    def test_sequence_rotates(self):
        policy = pm.PlacementPolicy(
            corners=["top left", "top right"],
            mode="sequence",
        )
        self.assertEqual(policy.next_anchor(), "top left")
        self.assertEqual(policy.next_anchor(), "top right")
        self.assertEqual(policy.next_anchor(), "top left")

    def test_random_stays_in_pool(self):
        policy = pm.PlacementPolicy(
            corners=["bottom left", "bottom right"],
            mode="random",
        )
        rng = random.Random(0)
        for _ in range(20):
            self.assertIn(policy.next_anchor(rng), {"bottom left", "bottom right"})

    def test_fixed_ignores_extra_mode(self):
        policy = pm.PlacementPolicy(corners=["top left"], mode="random")
        self.assertEqual(policy.next_anchor(), "top left")


if __name__ == "__main__":
    unittest.main()
