#!/usr/bin/env python3
import argparse
import json
import re
import sys
from pathlib import Path
from urllib.request import urlopen, Request


def fetch_json_from_url(url: str):
    req = Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def load_specs(path: Path, raw_url: str | None = None):
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    if raw_url:
        data = fetch_json_from_url(raw_url)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return data
    raise FileNotFoundError(f"Specs file not found: {path}")


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def build_seo_pages(specs: list[dict], out_dir: Path, base_url: str):
    out_dir.mkdir(parents=True, exist_ok=True)
    by_country: dict[str, list[dict]] = {}
    for entry in specs:
        cc = (entry.get("countryCode") or entry.get("code") or "").upper()
        if not cc:
            continue
        by_country.setdefault(cc, []).append(entry)

    index_items = []
    for cc, entries in sorted(by_country.items(), key=lambda kv: kv[1][0].get("country", kv[0])):
        country_name = entries[0].get("country", cc)
        slug = f"{cc.lower()}-{slugify(country_name)}"
        canonical = f"{base_url.rstrip('/')}/specs/{slug}.html"
        rows = []
        for e in entries:
            doc = e.get("document", "Passport")
            w = e.get("width", 35)
            h = e.get("height", 45)
            unit = e.get("unit", "mm")
            bg = e.get("bgColorName", "White")
            rows.append(
                f"<tr><td>{doc}</td><td>{w} x {h} {unit}</td><td>{bg}</td></tr>"
            )
        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>{country_name} Passport &amp; ID Photo Specs</title>
  <link rel="canonical" href="{canonical}">
</head>
<body>
  <h1>{country_name} ({cc}) Photo Specifications</h1>
  <table>
    <thead><tr><th>Document</th><th>Size</th><th>Background</th></tr></thead>
    <tbody>{"".join(rows)}</tbody>
  </table>
</body>
</html>
"""
        (out_dir / f"{slug}.html").write_text(html, encoding="utf-8")
        index_items.append((country_name, cc, f"specs/{slug}.html"))

    index_html = "<ul>\n" + "\n".join(
        f'<li><a href="{href}">{name} ({cc})</a></li>' for name, cc, href in index_items
    ) + "\n</ul>\n"
    (out_dir / "index.html").write_text(index_html, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="Build SEO pages from assets/id_specs.json")
    parser.add_argument(
        "--specs",
        default=None,
        help="Path to specs JSON (defaults to <repo_root>/assets/id_specs.json)",
    )
    parser.add_argument(
        "--raw-url",
        default="https://raw.githubusercontent.com/scualimail/scualimail.github.io/main/assets/id_specs.json",
        help="Fallback raw JSON URL if local file is missing",
    )
    parser.add_argument("--out-dir", default="specs", help="Output directory for generated HTML")
    parser.add_argument("--base-url", default="https://scualimail.github.io/", help="Site base URL")
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parent
    candidates = []
    if args.specs:
        candidates.append(Path(args.specs))
    else:
        candidates.extend([
            repo_root / "assets" / "id_specs.json",
            Path("assets/id_specs.json"),
            repo_root / "specs.json",
        ])

    specs_path = next((p for p in candidates if p.exists()), candidates[0])
    specs = load_specs(specs_path, raw_url=args.raw_url)
    if not isinstance(specs, list):
        raise ValueError("Expected top-level JSON array in id_specs.json")

    build_seo_pages(specs, repo_root / args.out_dir, args.base_url)
    print(f"Built SEO pages from {specs_path} ({len(specs)} entries)")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
