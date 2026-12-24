import json
import os
import re
from pathlib import Path
from datetime import date

SITE_URL = "https://scualimail.github.io"
JSON_PATH = Path("assets/id_specs.json")
OUT_DIR = Path("specs")
PLAY_URL = "https://play.google.com/store/apps/details?id=com.scualimail.bgremover"
ICON_URL = f"{SITE_URL}/assets/app_icon.webp"
DISCLAIMER_URL = f"{SITE_URL}/disclaimer.html"
PRIVACY_URL = f"{SITE_URL}/BG-Remover-Privacy-Policy/privacy-policy.html"

COLOR_NAME_MAP = {
    "#FFFFFF": "White",
    "#E5E5E5": "Light Grey",
    "#D0E0FF": "Light Blue",
    "#F5F5DC": "Beige",
    "#E2E8F0": "Light Grey",
    "#F8FAFC": "Off-White",
    "#F1F5F9": "Light Cream",
    "#000000": "Black",
}


def slugify(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return re.sub(r"-+", "-", text).strip("-")


def format_entry(entry: dict) -> dict | None:
    cc = (entry.get("countryCode") or entry.get("code") or "").upper().strip()
    country = (entry.get("country") or "").strip()
    if not cc or not country:
        return None

    doc = (entry.get("document") or "Passport").strip()
    unit = entry.get("unit", "mm")
    width = entry.get("width", 35.0)
    height = entry.get("height", 45.0)
    printed_size = f"{width} × {height} mm"
    if unit == "in":
        printed_size += f" ({width}×{height} in)"

    dspecs = entry.get("digitalSpecs") or {}
    aspect = dspecs.get("aspect_ratio") or f"{width}:{height}"

    if dspecs.get("width_px") and dspecs.get("height_px"):
        digital_pixels = f"{dspecs['width_px']} × {dspecs['height_px']} px"
    elif dspecs.get("min_width_px") and dspecs.get("min_height_px"):
        digital_pixels = f"Min {dspecs['min_width_px']} × {dspecs['min_height_px']} px"
        if dspecs.get("max_width_px") and dspecs.get("max_height_px"):
            digital_pixels += f" (Max {dspecs['max_width_px']}×{dspecs['max_height_px']} px)"
    else:
        digital_pixels = "Auto-Scaled HD"

    kb = dspecs.get("max_file_size_kb")
    if kb:
        file_size = f"{kb / 1024:.0f} MB ({kb:,} KB)" if kb >= 1024 else f"{kb} KB"
    else:
        file_size = "Standard HD"

    if entry.get("supportedRoutes"):
        routes = " & ".join(str(r).replace("_", " ").title() for r in entry["supportedRoutes"])
    else:
        routes = "Printed Physical Photo"

    min_h = entry.get("min_head_height_mm", 32.0)
    max_h = entry.get("max_head_height_mm", 36.0)
    head_height = f"{min_h} – {max_h} mm"
    if entry.get("min_head_percent"):
        min_pct = round(entry["min_head_percent"] * 100)
        max_pct = round(entry.get("max_head_percent", 0.8) * 100)
        head_height += f" ({min_pct}% – {max_pct}% of photo height)"

    bg_name = entry.get("bgColorName") or "Plain Light"
    bg_hex = (entry.get("bgColorHex") or "#FFFFFF").upper()
    swatches = [s.upper() for s in (entry.get("bgAllowedColors") or [bg_hex])]

    if entry.get("bgRule") == "not_white":
        bg_warning = (
            f"⚠️ Requirement: Pure white background (#FFFFFF) is EXPLICITLY FORBIDDEN "
            f"by {country} authorities."
        )
    else:
        bg_warning = entry.get("bgColorDescription") or f"Plain {bg_name} background mandatory."

    if entry.get("glassesRule") == "forbidden":
        glasses = "FORBIDDEN: Glasses are strictly not allowed in official photos."
    else:
        glasses = "Allowed if lenses are clear with zero flash glare or reflections."

    gov_link = entry.get("sourceUrl") or dspecs.get("source_url_digital") or ""

    return {
        "cc": cc,
        "country": country,
        "doc": doc,
        "slug": f"{slugify(country)}-{slugify(doc)}",
        "flag_url": f"https://flagcdn.com/48x36/{cc.lower()}.png",
        "printed_size": printed_size,
        "digital_pixels": digital_pixels,
        "file_size": file_size,
        "aspect_ratio": aspect,
        "routes": routes,
        "head_height": head_height,
        "bg_name": bg_name,
        "swatches": swatches,
        "bg_warning": bg_warning,
        "glasses": glasses,
        "gov_link": gov_link,
    }


def render_page(spec: dict) -> str:
    canonical = f"{SITE_URL}/specs/{spec['slug']}.html"
    title = f"{spec['country']} {spec['doc']} Photo Size & Requirements ({spec['printed_size']})"
    desc = (
        f"Official {spec['country']} {spec['doc']} photo specifications: "
        f"{spec['printed_size']}, {spec['digital_pixels']}, head height {spec['head_height']}, "
        f"background {spec['bg_name']}. Create it 100% offline with BG Remover."
    )

    swatch_html = " ".join(
        f'<span class="inline-flex items-center gap-2 px-3 py-1.5 rounded-xl bg-white border border-slate-300 text-xs font-bold text-slate-800 shadow-sm">'
        f'<span class="w-4 h-4 rounded-full border border-slate-400 inline-block flex-shrink-0" style="background-color:{hx};"></span>'
        f'<span>{COLOR_NAME_MAP.get(hx, spec["bg_name"])} <span class="text-slate-500 font-mono font-medium">({hx})</span></span>'
        f'</span>'
        for hx in spec["swatches"]
    )

    gov_button = (
        f'<a href="{spec["gov_link"]}" target="_blank" rel="noopener" '
        f'class="bg-emerald-600 hover:bg-emerald-700 text-white px-4 py-2 rounded-xl font-bold text-xs transition inline-flex items-center gap-1.5">'
        f'🔗 Official Reference Source</a>'
        if spec["gov_link"]
        else ""
    )

    return f"""<!DOCTYPE html>
<html lang="en" class="scroll-smooth">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title} | BG Remover: Private AI Studio</title>
    <meta name="description" content="{desc}">
    <link rel="canonical" href="{canonical}">
    <meta name="robots" content="index, follow">
    <link rel="icon" type="image/png" href="{ICON_URL}">
    <meta property="og:type" content="article">
    <meta property="og:title" content="{title}">
    <meta property="og:description" content="{desc}">
    <meta property="og:image" content="{ICON_URL}">
    <meta property="og:url" content="{canonical}">
    <script src="https://cdn.tailwindcss.com"></script>
    <script>
        tailwind.config = {{
            theme: {{
                extend: {{
                    colors: {{
                        brand: {{ 50:'#f0f9ff', 100:'#e0f2fe', 500:'#0ea5e9', 600:'#0284c7', 900:'#0c4a6e' }}
                    }}
                }}
            }}
        }}
    </script>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap" rel="stylesheet">
    <style>body {{ font-family: 'Inter', sans-serif; background-color: #f8fafc; color: #0f172a; }}</style>
</head>
<body class="min-h-screen flex flex-col justify-between antialiased">
    <header class="sticky top-0 z-50 px-4 sm:px-8 py-3 bg-white/90 backdrop-blur-md border-b border-slate-200">
        <div class="max-w-5xl mx-auto flex items-center justify-between gap-4">
            <a href="{SITE_URL}/" class="flex items-center gap-3">
                <img src="{ICON_URL}" alt="BG Remover Icon" class="w-10 h-10 rounded-xl shadow-md">
                <span class="font-extrabold text-slate-900 text-base sm:text-lg tracking-tight">BG REMOVER: <span class="text-brand-500">PRIVATE AI STUDIO</span></span>
            </a>
            <a href="{PLAY_URL}" target="_blank" rel="noopener" class="bg-brand-500 hover:bg-brand-600 text-white px-4 py-2 rounded-xl font-bold text-xs sm:text-sm shadow-md transition whitespace-nowrap">
                📲 Get on Google Play
            </a>
        </div>
    </header>

    <main class="max-w-4xl w-full mx-auto px-4 sm:px-8 py-10 space-y-6">
        <nav class="text-xs font-semibold text-slate-500 flex items-center gap-2">
            <a href="{SITE_URL}/" class="hover:text-brand-500 transition">Home</a>
            <span>/</span>
            <a href="{SITE_URL}/#passport-studio" class="hover:text-brand-500 transition">Passport Specs</a>
            <span>/</span>
            <span class="text-slate-800">{spec['country']} — {spec['doc']}</span>
        </nav>

        <div class="bg-white rounded-3xl p-6 sm:p-8 shadow-xl border border-slate-200 space-y-6">
            <div class="flex flex-wrap items-start justify-between gap-4 border-b border-slate-200 pb-5">
                <div class="space-y-1">
                    <h1 class="text-2xl sm:text-3xl font-black text-slate-900 flex items-center gap-3">
                        <img src="{spec['flag_url']}" alt="{spec['country']} Flag" class="w-9 h-6 rounded shadow-sm object-cover">
                        <span>{spec['country']} ({spec['cc']}) — {spec['doc']}</span>
                    </h1>
                    <p class="text-xs sm:text-sm font-semibold text-brand-600">Official Photo Size, Digital Pixels &amp; Compliance Rules</p>
                </div>
                {gov_button}
            </div>

            <div class="p-5 rounded-2xl bg-sky-50/80 border border-sky-200 space-y-2 text-sm">
                <h2 class="font-black text-brand-600">📐 Photo Dimensions &amp; Digital Specs</h2>
                <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5 text-slate-700">
                    <div>• Printed Photo Size: <strong class="text-slate-900 font-black">{spec['printed_size']}</strong></div>
                    <div>• Digital Pixel Specs: <strong class="text-slate-900 font-black">{spec['digital_pixels']}</strong></div>
                    <div>• Max File Size Limit: <strong class="text-slate-900 font-black">{spec['file_size']}</strong></div>
                    <div>• Digital Aspect Ratio: <strong class="text-slate-900 font-black">{spec['aspect_ratio']}</strong></div>
                    <div class="sm:col-span-2">• Application Routes: <strong class="text-emerald-600 font-black">{spec['routes']}</strong></div>
                </div>
            </div>

            <div class="p-5 rounded-2xl bg-slate-50 border border-slate-200 space-y-2 text-sm">
                <h2 class="font-black text-brand-600">👤 Head Size &amp; Margin Requirements</h2>
                <div class="space-y-1.5 text-slate-700">
                    <div>• Head Height (Chin to Crown): <strong class="text-slate-900 font-black">{spec['head_height']}</strong></div>
                    <div>• Alignment: <strong class="text-slate-900 font-black">Centered, straight head alignment with zero tilt</strong></div>
                    <div>• Facial Expression: <strong class="text-slate-900 font-black">Neutral expression, mouth closed, eyes open and clearly visible</strong></div>
                </div>
            </div>

            <div class="p-5 rounded-2xl bg-amber-50/80 border border-amber-200 space-y-2 text-sm">
                <h2 class="font-black text-amber-800">🎨 Background Color Rules &amp; Allowed Swatches</h2>
                <div class="space-y-2 text-amber-950">
                    <div>• Allowed Colors: <strong class="text-slate-900 font-black">{spec['bg_name']}</strong></div>
                    <div class="flex flex-wrap gap-2 pt-1">{swatch_html}</div>
                    <div class="text-red-600 font-black pt-1">{spec['bg_warning']}</div>
                </div>
            </div>

            <div class="p-5 rounded-2xl bg-slate-50 border border-slate-200 space-y-2 text-sm">
                <h2 class="font-black text-brand-600">👓 Eyewear &amp; Glasses Regulations</h2>
                <div class="space-y-1.5 text-slate-700">
                    <div>• Clear Glasses: <strong class="text-emerald-600 font-black">{spec['glasses']}</strong></div>
                    <div>• Forbidden: <strong class="text-red-600 font-black">Tinted lenses, heavy dark frames hiding eyes, or flash glare on glass</strong></div>
                </div>
            </div>

            <div class="p-6 rounded-2xl bg-slate-900 text-white flex flex-col sm:flex-row items-center justify-between gap-4">
                <div class="space-y-1 text-center sm:text-left">
                    <div class="font-black text-base">Make your {spec['country']} {spec['doc']} photo 100% offline</div>
                    <p class="text-xs text-slate-300">Automatic background removal, head sizing, and print-sheet PDF. Zero cloud uploads.</p>
                </div>
                <div class="flex flex-wrap gap-2 justify-center">
                    <a href="{PLAY_URL}" target="_blank" rel="noopener" class="bg-brand-500 hover:bg-brand-600 text-white px-5 py-2.5 rounded-xl font-bold text-xs transition whitespace-nowrap">📲 Get on Google Play</a>
                    <a href="{SITE_URL}/#passport-studio" class="bg-slate-700 hover:bg-slate-600 text-white px-4 py-2.5 rounded-xl font-bold text-xs transition whitespace-nowrap">All 50+ Countries</a>
                </div>
            </div>
        </div>
    </main>

    <footer class="bg-slate-950 text-slate-400 text-xs py-6 border-t border-slate-800">
        <div class="max-w-5xl mx-auto px-4 sm:px-8 flex flex-wrap items-center justify-between gap-4">
            <span>© 2026 BG Remover: Private AI Studio</span>
            <div class="flex items-center gap-4 font-semibold">
                <a href="{PRIVACY_URL}" target="_blank" rel="noopener" class="hover:text-white transition">Privacy Policy</a>
                <a href="{DISCLAIMER_URL}" target="_blank" rel="noopener" class="hover:text-white transition">Legal Disclaimer</a>
            </div>
        </div>
    </footer>
</body>
</html>
"""


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    raw = json.loads(JSON_PATH.read_text(encoding="utf-8"))

    today = date.today().isoformat()
    urls = [f"{SITE_URL}/"]

    seen_slugs = set()
    generated = 0

    for entry in raw:
        spec = format_entry(entry)
        if not spec:
            continue
        if spec["slug"] in seen_slugs:
            continue
        seen_slugs.add(spec["slug"])

        out_file = OUT_DIR / f"{spec['slug']}.html"
        out_file.write_text(render_page(spec), encoding="utf-8")
        urls.append(f"{SITE_URL}/specs/{spec['slug']}.html")
        generated += 1

    sitemap_lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for u in urls:
        sitemap_lines.append("  <url>")
        sitemap_lines.append(f"    <loc>{u}</loc>")
        sitemap_lines.append(f"    <lastmod>{today}</lastmod>")
        sitemap_lines.append("  </url>")
    sitemap_lines.append("</urlset>")

    Path("sitemap.xml").write_text("\n".join(sitemap_lines) + "\n", encoding="utf-8")
    Path("robots.txt").write_text(
        f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n",
        encoding="utf-8",
    )

    print(f"Generated {generated} static spec pages in {OUT_DIR}/, plus sitemap.xml and robots.txt.")


if __name__ == "__main__":
    main()
