#!/usr/bin/env python3
"""Build crawlable country pages, sitemap.xml and robots.txt from assets/id_specs.json."""
import json
import re
from datetime import date
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE = "https://scualimail.github.io"
STORE = "https://play.google.com/store/apps/details?id=com.scualimail.bgremover"
CSS = ("body{font-family:system-ui,sans-serif;max-width:760px;margin:auto;padding:20px;"
       "line-height:1.6;color:#0f172a;background:#f8fafc}a{color:#0284c7}"
       "table{border-collapse:collapse;width:100%}th,td{border:1px solid #e2e8f0;"
       "padding:8px;text-align:left;vertical-align:top;background:#fff}")


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def page(title, desc, path, body):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)}</title>
<meta name="description" content="{escape(desc)}">
<link rel="canonical" href="{BASE}/{path}">
<link rel="icon" href="/assets/app_icon.webp">
<style>{CSS}</style>
</head>
<body>
<p><a href="/">BG Remover home</a> · <a href="/specs/">All countries</a></p>
{body}
<p><a href="{STORE}">Make this photo with BG Remover on Google Play</a></p>
<p><small>For information only; check the official source before applying.
<a href="/disclaimer.html">Disclaimer</a></small></p>
</body>
</html>
"""


def rows(e):
    """Only values present in the JSON are shown; nothing is filled in by default."""
    d = e.get("digitalSpecs") or {}
    out = []
    if e.get("width") and e.get("height"):
        out.append(("Photo size", f"{e['width']:g} × {e['height']:g} {e.get('unit') or 'mm'}"))
    if d.get("width_px") and d.get("height_px"):
        out.append(("Digital size", f"{d['width_px']} × {d['height_px']} px"))
    elif d.get("min_width_px") and d.get("min_height_px"):
        out.append(("Minimum digital size", f"{d['min_width_px']} × {d['min_height_px']} px"))
    if d.get("max_file_size_kb"):
        out.append(("Maximum file size", f"{d['max_file_size_kb']} KB"))
    lo, hi = e.get("min_head_height_mm"), e.get("max_head_height_mm")
    if lo and hi:
        out.append(("Head height (chin to crown)", f"{lo:g} – {hi:g} mm"))
    if e.get("bgColorName"):
        out.append(("Background", e["bgColorName"]))
    glasses = {"forbidden": "Not allowed", "allowed_if_clear": "Allowed if clear, without glare"}
    if e.get("glassesRule") in glasses:
        out.append(("Glasses", glasses[e["glassesRule"]]))
    if e.get("verifiedDate"):
        out.append(("Last checked", e["verifiedDate"]))
    return out


def main():
    specs = json.loads((ROOT / "assets/id_specs.json").read_text(encoding="utf-8"))
    countries = {}
    for e in specs:
        countries.setdefault((e["countryCode"].upper(), e["country"]), []).append(e)

    out = ROOT / "specs"
    out.mkdir(exist_ok=True)
    links, urls = [], [f"{BASE}/", f"{BASE}/specs/"]

    for (cc, name), entries in sorted(countries.items(), key=lambda kv: kv[0][1]):
        path = f"specs/{cc.lower()}-{slugify(name)}.html"
        docs, body = [], ""
        for e in entries:
            names = e.get("supportedDocuments") or [e.get("document") or "Passport"]
            docs += [n for n in names if n not in docs]
            body += f"<h2>{escape(', '.join(names))}</h2>\n<table>"
            body += "".join(f"<tr><th>{escape(k)}</th><td>{escape(str(v))}</td></tr>" for k, v in rows(e))
            body += "</table>\n"
            if str(e.get("sourceUrl", "")).startswith("http"):
                body += f'<p><a href="{escape(e["sourceUrl"])}" rel="nofollow">Reference source</a></p>\n'
        title = f"{name} Passport Photo Size and Requirements"
        desc = f"{name} photo requirements for {', '.join(docs)}: size, head height, background and glasses rules."
        (ROOT / path).write_text(page(title, desc, path, f"<h1>{escape(title)}</h1>\n{body}"), encoding="utf-8")
        links.append(f'<li><a href="/{path}">{escape(name)} passport photo requirements</a></li>')
        urls.append(f"{BASE}/{path}")

    listing = "<h1>Passport Photo Requirements by Country</h1>\n<ul>\n" + "\n".join(links) + "\n</ul>"
    (out / "index.html").write_text(
        page("Passport Photo Requirements by Country", "Passport and ID photo sizes and rules by country.",
             "specs/", listing), encoding="utf-8")

    today = date.today().isoformat()
    (ROOT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{u}</loc><lastmod>{today}</lastmod></url>\n" for u in urls)
        + "</urlset>\n", encoding="utf-8")
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n", encoding="utf-8")

    # Add one footer link to the deployed home page so crawlers can reach the country pages.
    home = ROOT / "index.html"
    html = home.read_text(encoding="utf-8")
    marker = "Google Play Listing</a>"
    if 'href="/specs/"' not in html:
        if marker not in html:
            raise SystemExit("Footer marker not found in index.html")
        html = html.replace(marker, marker + '\n                <a href="/specs/" class="hover:text-brand-400 transition">Photo specs by country</a>', 1)
        home.write_text(html, encoding="utf-8")

    print(f"Built {len(links)} country pages, {len(urls)} sitemap URLs")


if __name__ == "__main__":
    main()
