"""Coverage badge endpoint writer."""
from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


def _load_module():
    path = Path(__file__).resolve().parents[1] / "scripts" / "update-coverage-badge.py"
    spec = importlib.util.spec_from_file_location("update_coverage_badge", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class CoverageBadgeTests(unittest.TestCase):
    def test_color_thresholds(self):
        mod = _load_module()
        self.assertEqual(mod._color(85), "brightgreen")
        self.assertEqual(mod._color(65), "yellow")
        self.assertEqual(mod._color(45), "orange")
        self.assertEqual(mod._color(10), "red")

    def test_writes_endpoint_json_from_cobertura(self):
        mod = _load_module()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "coverage.xml").write_text(
                '<?xml version="1.0" ?><coverage line-rate="0.75"></coverage>\n',
                encoding="utf-8",
            )
            script = root / "scripts" / "update-coverage-badge.py"
            script.parent.mkdir(parents=True, exist_ok=True)
            # Point module Path(__file__) at the temp script copy so parents[1] == root.
            original = Path(__file__).resolve().parents[1] / "scripts" / "update-coverage-badge.py"
            script.write_text(original.read_text(encoding="utf-8"), encoding="utf-8")
            spec = importlib.util.spec_from_file_location("update_coverage_badge_tmp", script)
            module = importlib.util.module_from_spec(spec)
            assert spec.loader is not None
            spec.loader.exec_module(module)
            self.assertEqual(module.main(), 0)
            data = json.loads((root / ".github" / "badges" / "coverage.json").read_text(encoding="utf-8"))
            self.assertEqual(data["schemaVersion"], 1)
            self.assertEqual(data["message"], "75%")
            self.assertEqual(data["color"], "yellow")


if __name__ == "__main__":
    unittest.main()
