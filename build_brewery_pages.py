"""
build_brewery_pages.py
Generates one static HTML page per brewery at /breweries/<slug>.html
Includes:
  - Unique <title>, meta description, canonical URL
  - LocalBusiness / Brewery JSON-LD schema
  - Brewery logo, description, links
  - Filtered beer list (cards that open the same modal as brewery.html)
  - Full sitewide header + footer (copied from brewery.html)
  - Sitemap.xml update with all new URLs

Run from the repo root:
  python build_brewery_pages.py
"""

import os
import re
import json

ROOT = r"c:\Users\Hudson\git\border-barrels"
BASE_URL = "https://borderbarrels.com"
OUT_DIR = os.path.join(ROOT, "breweries")

# ---------------------------------------------------------------------------
# 1. Parse breweries.js  (JS object literal -> Python dicts via regex)
# ---------------------------------------------------------------------------
def parse_js_array(js_text, array_name):
    """Very targeted regex parser for simple JS array-of-objects files."""
    # Find the array content between 'const <name> = [' ... '];'
    m = re.search(
        rf'const\s+{re.escape(array_name)}\s*=\s*\[(.+?)\];',
        js_text, re.DOTALL
    )
    if not m:
        raise ValueError(f"Could not find 'const {array_name} = [...]'")

    raw = m.group(1)

    # Split on top-level '{' ... '}' objects
    objects = []
    depth = 0
    start = None
    for i, ch in enumerate(raw):
        if ch == '{':
            if depth == 0:
                start = i
            depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0 and start is not None:
                objects.append(raw[start:i+1])
                start = None
    return objects

def extract_string(obj, key):
    """Return string value for key, or None."""
    m = re.search(rf'\b{re.escape(key)}:\s*"([^"]*)"', obj)
    if m:
        return m.group(1)
    m = re.search(rf"\b{re.escape(key)}:\s*'([^']*)'", obj)
    if m:
        return m.group(1)
    return None

def extract_bool(obj, key):
    m = re.search(rf'\b{re.escape(key)}:\s*(true|false)', obj)
    return m and m.group(1) == 'true' if m else None

def parse_taprooms(obj_text):
    taprooms_m = re.search(r'taprooms:\s*\[(.+?)\]', obj_text, re.DOTALL)
    if not taprooms_m:
        return []
    taprooms_raw = taprooms_m.group(1)
    # Find all nested {} objects
    rooms = []
    depth = 0
    start = None
    for i, ch in enumerate(taprooms_raw):
        if ch == '{':
            if depth == 0:
                start = i
            depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0 and start is not None:
                rooms.append(taprooms_raw[start:i+1])
                start = None
    parsed = []
    for r in rooms:
        parsed.append({
            'name':    extract_string(r, 'name'),
            'address': extract_string(r, 'address'),
            'map':     extract_string(r, 'map'),
            'photo':   extract_string(r, 'photo'),
        })
    return parsed

def slugify(name):
    s = name.lower()
    s = re.sub(r"[^\w\s-]", "", s)
    s = re.sub(r"[\s_]+", "-", s)
    s = re.sub(r"-+", "-", s)
    return s.strip("-")

# Load files
with open(os.path.join(ROOT, "breweries.js"), encoding="utf-8") as f:
    breweries_js = f.read()
with open(os.path.join(ROOT, "beers.js"), encoding="utf-8") as f:
    beers_js = f.read()

# Parse all brewery objects (keep only the first occurrence per name —
# the taproom entries share the same name as the brewery but are nested)
raw_brewery_objects = parse_js_array(breweries_js, "breweries")

breweries = []
seen = set()
for obj in raw_brewery_objects:
    name = extract_string(obj, 'name')
    if not name or name in seen:
        continue
    # Only keep top-level brewery objects (they have 'taprooms:')
    if 'taprooms:' not in obj:
        continue
    seen.add(name)
    breweries.append({
        'name':        name,
        'city':        extract_string(obj, 'city'),
        'state':       extract_string(obj, 'state'),
        'logo':        extract_string(obj, 'logo'),
        'website':     extract_string(obj, 'website'),
        'instagram':   extract_string(obj, 'instagram'),
        'description': extract_string(obj, 'description'),
        'closed':      extract_bool(obj, 'closed'),
        'independent': extract_bool(obj, 'independent'),
        'taprooms':    parse_taprooms(obj),
    })

print(f"Parsed {len(breweries)} breweries")

# ---------------------------------------------------------------------------
# 2. Parse beers.js — build a dict: brewery_name -> list of beer names
# ---------------------------------------------------------------------------
beer_objects_raw = parse_js_array(beers_js, "beers")

beers_by_brewery = {}
for obj in beer_objects_raw:
    b_name = extract_string(obj, 'brewery')
    if not b_name:
        continue
    if b_name not in beers_by_brewery:
        beers_by_brewery[b_name] = []
    beers_by_brewery[b_name].append(extract_string(obj, 'name') or '?')

# ---------------------------------------------------------------------------
# 3. Read shared header + footer from brewery.html template
# ---------------------------------------------------------------------------
with open(os.path.join(OUT_DIR, "brewery.html"), encoding="utf-8") as f:
    template = f.read()

# Extract the sitewide header
header_m = re.search(r'(<header class="site-header">.*?</header>)', template, re.DOTALL)
HEADER_HTML = header_m.group(1) if header_m else "<!-- header not found -->"

# Extract the sitewide footer
footer_m = re.search(r'(<footer class="site-footer">.*?</footer>)', template, re.DOTALL)
FOOTER_HTML = footer_m.group(1) if footer_m else "<!-- footer not found -->"

# Extract the beer modal overlay HTML
modal_m = re.search(r'(<!-- Beer detail modal -->.*?<!-- end modal -->)', template, re.DOTALL)
if not modal_m:
    modal_m = re.search(r'(<div id="modal-overlay".*?</div>\s*<!-- end modal)', template, re.DOTALL)
# Fallback: grab the modal-overlay div
modal_m2 = re.search(r'(<div id="modal-overlay".*?(?=<script))', template, re.DOTALL)
MODAL_HTML = modal_m2.group(1).strip() if modal_m2 else ""

# Extract the JS section (everything from <script src="/breweries.js" to </body>)
# We want to reuse the full brewery/beer-loading, flip-card, + modal JS from the template
script_m = re.search(r'(<script src="/breweries\.js".*?)(?=</body>)', template, re.DOTALL)
JS_BLOCK = script_m.group(1).strip() if script_m else ""

# Extract inline styles from the template <style> block
style_m = re.search(r'(<style>.*?</style>)', template, re.DOTALL)
STYLE_BLOCK = style_m.group(1) if style_m else ""

# ---------------------------------------------------------------------------
# 4. Build HTML for each brewery
# ---------------------------------------------------------------------------
SITEMAP_ENTRIES = []

def render_brewery_page(b):
    slug = slugify(b['name'])
    name = b['name']
    city = b['city'] or ''
    state = b['state'] or ''
    location = ', '.join(filter(None, [city, state]))
    desc = b['description'] or f"Independent Australian craft brewery from {location}."
    logo = b['logo'] or ''
    website = b['website'] or ''
    instagram = b['instagram'] or ''
    is_closed = b['closed']
    is_independent = b['independent']
    taprooms = b['taprooms']

    beer_count = len(beers_by_brewery.get(name, []))
    page_url = f"{BASE_URL}/breweries/{slug}.html"

    seo_description = (
        f"{'(Closed) ' if is_closed else ''}{name} – "
        f"{'independent ' if is_independent else ''}Australian craft brewery"
        f"{' from ' + location if location else ''}. "
        f"{beer_count} beer{'s' if beer_count != 1 else ''} reviewed on Border Barrels."
    )[:160]

    # LocalBusiness JSON-LD
    schema = {
        "@context": "https://schema.org",
        "@type": ["LocalBusiness", "Brewery"],
        "name": name,
        "url": page_url,
        "description": desc[:200],
        "image": f"{BASE_URL}{logo}" if logo else f"{BASE_URL}/logo.png",
    }
    if website:
        schema["sameAs"] = [website]
    if instagram:
        schema.setdefault("sameAs", []).append(instagram)
    if location:
        schema["address"] = {
            "@type": "PostalAddress",
            "addressLocality": city,
            "addressRegion": state,
            "addressCountry": "AU",
        }
    if taprooms:
        schema["hasMap"] = taprooms[0].get('map') or ''

    schema_tag = (
        '  <script type="application/ld+json">\n'
        + json.dumps(schema, indent=2, ensure_ascii=False)
        + '\n  </script>'
    )

    # Brewery status badge
    badges = []
    if is_independent:
        badges.append('<span class="brew-badge badge-indep">Independent</span>')
    if is_closed:
        badges.append('<span class="brew-badge badge-closed">Closed</span>')

    # Links row
    links_html = ""
    if website:
        links_html += f'<a href="{website}" target="_blank" rel="noopener">🌐 Website</a>'
    if instagram:
        links_html += f'<a href="{instagram}" target="_blank" rel="noopener">📷 Instagram</a>'

    # Taproom cards (simplified - no flip on static page, just address + map link)
    taproom_html = ""
    if taprooms:
        taproom_html = '<h2 class="section-heading">Taprooms</h2><div class="taprooms-grid">'
        for t in taprooms:
            t_name = t.get('name') or name
            t_addr = t.get('address') or ''
            t_map  = t.get('map') or ''
            t_photo= t.get('photo') or ''
            img_part = f'<img src="{t_photo}" alt="{t_name}" loading="lazy" class="taproom-img">' if t_photo else ''
            map_btn = f'<a href="{t_map}" target="_blank" rel="noopener" class="map-btn">📍 View Map</a>' if t_map else ''
            taproom_html += f'''
  <div class="taproom-card">
    {img_part}
    <div class="taproom-info">
      <strong>{t_name}</strong>
      {f"<p>{t_addr}</p>" if t_addr else ""}
      {map_btn}
    </div>
  </div>'''
        taproom_html += '</div>'

    # Beer count section heading
    beer_heading = ""
    if beer_count > 0:
        beer_heading = f'<h2 class="section-heading">{beer_count} Beer{"s" if beer_count != 1 else ""} Reviewed</h2>'

    # Build a JS shim that overrides getQueryParam to return the hardcoded name
    # We inject this BEFORE the closing </script> in the JS block
    name_escaped = name.replace("'", "\\'").replace("\\", "\\\\")
    shim = f"\n\n  // Static page: override query param with hardcoded brewery name\n  function getQueryParam(p) {{ return '{name_escaped}'; }}\n"

    # Insert shim before the DOMContentLoaded listener line
    js_block_for_page = JS_BLOCK.replace(
        'document.addEventListener(\'DOMContentLoaded\', renderBreweryPage);',
        shim + '  document.addEventListener(\'DOMContentLoaded\', renderBreweryPage);'
    )

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{name} | Border Barrels</title>
  <script src="/nav.js" defer></script>
  <link rel="stylesheet" href="/style.css">
  <link rel="icon" href="/favicon.ico" sizes="any">
  <link rel="apple-touch-icon" href="/logo.png">
  <link rel="canonical" href="{page_url}">
  <meta name="description" content="{seo_description}">
  <meta name="keywords" content="{name}, Australian craft brewery, craft beer, Border Barrels, BBBRS">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{name} | Border Barrels">
  <meta property="og:description" content="{seo_description}">
  <meta property="og:image" content="{BASE_URL}/logo.png">
  <meta property="og:url" content="{page_url}">
  <meta name="twitter:card" content="summary_large_image">
{schema_tag}
{STYLE_BLOCK}
  <style>
    /* Static brewery page extras */
    .brew-hero {{
      text-align: center;
      padding: 3rem 1rem 2rem;
      max-width: 900px;
      margin: 0 auto;
    }}
    .brew-logo {{
      max-width: 180px;
      max-height: 180px;
      object-fit: contain;
      margin: 0 auto 1.5rem;
      display: block;
    }}
    .brew-name {{
      font-size: 2.2rem;
      font-weight: 800;
      color: #002157;
      margin-bottom: 0.25rem;
    }}
    .brew-location {{
      color: #777;
      font-size: 1rem;
      margin-bottom: 0.75rem;
    }}
    .brew-badges {{
      display: flex;
      justify-content: center;
      gap: 0.5rem;
      flex-wrap: wrap;
      margin-bottom: 1rem;
    }}
    .brew-badge {{
      display: inline-block;
      padding: 3px 10px;
      border-radius: 20px;
      font-size: 0.75rem;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.05em;
    }}
    .badge-indep {{ background: #e8f5e9; color: #2e7d32; }}
    .badge-closed {{ background: #fbe9e7; color: #bf360c; }}
    .brew-description {{
      color: #444;
      font-size: 0.95rem;
      line-height: 1.7;
      max-width: 700px;
      margin: 0 auto 1.25rem;
    }}
    .brew-links {{
      display: flex;
      justify-content: center;
      gap: 1.5rem;
      flex-wrap: wrap;
      margin-bottom: 2rem;
    }}
    .brew-links a {{
      font-weight: 700;
      font-size: 0.95rem;
      color: #002157;
      text-decoration: none;
      border-bottom: 2px solid #f0a830;
      padding-bottom: 2px;
    }}
    .brew-links a:hover {{ color: #f0a830; }}
    .section-heading {{
      text-align: center;
      font-size: 1.4rem;
      font-weight: 800;
      color: #002157;
      margin: 2.5rem 0 1.25rem;
    }}
    .taprooms-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
      gap: 20px;
      max-width: 1000px;
      margin: 0 auto 2rem;
      padding: 0 1rem;
    }}
    .taproom-card {{
      border: 1px solid #e5e5e5;
      border-radius: 12px;
      overflow: hidden;
      background: #fff;
      box-shadow: 0 2px 8px rgba(0,0,0,0.06);
    }}
    .taproom-img {{
      width: 100%;
      height: 160px;
      object-fit: cover;
      display: block;
    }}
    .taproom-info {{
      padding: 1rem;
      font-size: 0.9rem;
      color: #333;
    }}
    .taproom-info strong {{ display: block; font-size: 1rem; color: #002157; margin-bottom: 0.4rem; }}
    .taproom-info p {{ margin: 0 0 0.5rem; color: #666; }}
    .map-btn {{
      display: inline-block;
      margin-top: 0.5rem;
      padding: 5px 12px;
      background: #002157;
      color: #fff;
      border-radius: 6px;
      font-size: 0.85rem;
      font-weight: 600;
      text-decoration: none;
    }}
    .map-btn:hover {{ background: #f0a830; color: #002157; }}
    .back-link {{
      display: inline-block;
      margin: 2rem auto 0;
      padding: 8px 18px;
      background: #f5f5f5;
      color: #002157;
      border-radius: 8px;
      font-weight: 700;
      font-size: 0.9rem;
      text-decoration: none;
    }}
    .back-link:hover {{ background: #002157; color: #fff; }}
    .brew-page-wrap {{
      padding-bottom: 3rem;
    }}
  </style>
</head>
<body>

{HEADER_HTML}

<main class="brew-page-wrap">
  <div class="container" id="brewery-container">
    <div class="brew-hero">
      <a href="/breweries/index.html" class="back-link">← All Breweries</a>

      {f'<img src="{logo}" alt="{name} logo" class="brew-logo" loading="lazy">' if logo else ''}

      <h1 class="brew-name">{name}</h1>
      {f'<p class="brew-location">{location}</p>' if location else ''}

      <div class="brew-badges">
        {''.join(badges)}
      </div>

      {f'<p class="brew-description">{desc}</p>' if desc else ''}

      {f'<div class="brew-links">{links_html}</div>' if links_html else ''}
    </div>

    {taproom_html}

    {beer_heading}

    <div id="beers-grid"></div>
  </div>
</main>

{MODAL_HTML}

{FOOTER_HTML}

{js_block_for_page}
</body>
</html>
"""
    return slug, html

# ---------------------------------------------------------------------------
# 5. Write files
# ---------------------------------------------------------------------------
generated = []
for b in breweries:
    slug, html = render_brewery_page(b)
    out_path = os.path.join(OUT_DIR, f"{slug}.html")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)
    page_url = f"{BASE_URL}/breweries/{slug}.html"
    SITEMAP_ENTRIES.append(page_url)
    generated.append((slug, b['name']))
    print(f"  OK: breweries/{slug}.html")

print(f"\nGenerated {len(generated)} brewery pages.")

# ---------------------------------------------------------------------------
# 6. Update sitemap.xml
# ---------------------------------------------------------------------------
sitemap_path = os.path.join(ROOT, "sitemap.xml")
with open(sitemap_path, encoding="utf-8") as f:
    sitemap = f.read()

# Remove old brewery static entries if any
sitemap = re.sub(
    r'\s*<url>\s*<loc>https://borderbarrels\.com/breweries/[^<]+\.html</loc>.*?</url>',
    '', sitemap, flags=re.DOTALL
)

# Remove the closing tag, append new entries, re-close
new_entries = "\n".join(
    f"  <url>\n"
    f"    <loc>{url}</loc>\n"
    f"    <changefreq>monthly</changefreq>\n"
    f"    <priority>0.7</priority>\n"
    f"  </url>"
    for url in SITEMAP_ENTRIES
)

sitemap = sitemap.replace("</urlset>", f"\n{new_entries}\n</urlset>")

with open(sitemap_path, "w", encoding="utf-8") as f:
    f.write(sitemap)

print(f"Updated sitemap.xml with {len(SITEMAP_ENTRIES)} brewery URLs.")
print("\nDone.")
