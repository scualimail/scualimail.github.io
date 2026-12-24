"""SEO build script for generating specs/ pages, sitemap.xml, and robots.txt."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def _coalesce_float(entry: dict[str, Any], key: str, default: float) -> float:
    raw = entry.get(key)
    if raw is None:
        return default
    try:
        return float(raw)
    except (TypeError, ValueError):
        return default


def format_entry(entry: dict[str, Any]) -> dict[str, Any]:
    """Normalize a single spec entry for SEO rendering."""
    min_head = _coalesce_float(entry, "min_head_percent", 0.5)
    max_head = _coalesce_float(entry, "max_head_percent", 0.8)

    min_pct = round(min_head * 100)
    max_pct = round(max_head * 100)

    return {
        "country": entry.get("country", ""),
        "code": entry.get("code", ""),
        "min_head_percent": min_head,
        "max_head_percent": max_head,
        "min_head_pct": min_pct,
        "max_head_pct": max_pct,
    }


def main(input_path: str = "specs.json", output_path: str = "specs_formatted.json") -> None:
    src = Path(input_path)
    entries = json.loads(src.read_text(encoding="utf-8"))
    formatted = [format_entry(entry) for entry in entries]
    Path(output_path).write_text(json.dumps(formatted, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
