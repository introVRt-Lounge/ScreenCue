"""Write Shields endpoint JSON from coverage.xml (Cobertura)."""
from __future__ import annotations

import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def _color(percent: float) -> str:
    if percent >= 80:
        return "brightgreen"
    if percent >= 60:
        return "yellow"
    if percent >= 40:
        return "orange"
    return "red"


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    coverage_xml = root / "coverage.xml"
    out = root / ".github" / "badges" / "coverage.json"
    if not coverage_xml.is_file():
        print(f"missing {coverage_xml}", file=sys.stderr)
        return 1
    tree = ET.parse(coverage_xml)
    line_rate = tree.getroot().attrib.get("line-rate")
    if line_rate is None:
        print("coverage.xml missing line-rate", file=sys.stderr)
        return 1
    percent = round(float(line_rate) * 100)
    payload = {
        "schemaVersion": 1,
        "label": "coverage",
        "message": f"{percent}%",
        "color": _color(percent),
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, indent=2) + "\n"
    if out.is_file() and out.read_text(encoding="utf-8") == text:
        print(f"coverage badge unchanged ({percent}%)")
        return 0
    out.write_text(text, encoding="utf-8")
    print(f"wrote {out} ({percent}%)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
