"""
apply_seo_titles_and_schema.py
Run once to:
  1. Update <title> tags on all pages to match the SEO-optimised titles in PAGE_SEO
  2. Insert BlogPosting JSON-LD schema into each blog post page
"""

import os
import re
import json

ROOT = r"c:\Users\Hudson\git\border-barrels"
BASE_URL = "https://borderbarrels.com"

# ---------------------------------------------------------------------------
# SEO titles (must match apply_seo.py PAGE_SEO)
# ---------------------------------------------------------------------------
PAGE_SEO_TITLES = {
    "index.html":                              "Border Barrels | Australia's Craft Beer Podcast",
    "beerandbrew.html":                        "Beers & Breweries Hub | Border Barrels",
    "beers.html":                              "Browse Craft Beers | Border Barrels",
    "beerstable.html":                         "Full Craft Beer Scores Table | Border Barrels",
    "breweries/index.html":                    "Independent Australian Breweries | Border Barrels",
    "breweries/brewery.html":                  "Brewery Profile & Beers | Border Barrels",
    "episodes.html":                           "Podcast Episodes | Border Barrels",
    "leaderboard.html":                        "Top Beers & Breweries Leaderboards | Border Barrels",
    "about.html":                              "About Us & BBBRS | Border Barrels",
    "ratingaggregate.html":                    "BBBRS Rating Calculator | Border Barrels",
    "blog/index.html":                         "Craft Beer Blog & Adventures | Border Barrels",
    "blog/akasha-tap-takeover/index.html":     "Akasha Tap Takeover | Border Barrels Blog",
    "blog/beer-cartel-advent-2025/index.html": "Beer Cartel Advent Calendar 2025 Review | Border Barrels",
    "blog/carwyn-canvent-2025/index.html":     "Carwyn Cellars Canvent 2025 Review | Border Barrels",
    "blog/murray-towns-interview/index.html":  "Murray Towns Interview | Border Barrels Blog",
    "blog/zach-northern-trip/index.html":      "Zach's Northern Brewery Road Trip | Border Barrels",
}

# ---------------------------------------------------------------------------
# BlogPosting JSON-LD data per blog post
# ---------------------------------------------------------------------------
BLOG_POSTS = {
    "blog/akasha-tap-takeover/index.html": {
        "headline":      "Akasha Tap Takeover at The Goods Shed Wodonga",
        "description":   "Border Barrels recap of the Akasha Brewing tap takeover, tasting notes, and highlights.",
        "url":           f"{BASE_URL}/blog/akasha-tap-takeover/index.html",
        "image":         f"{BASE_URL}/logo.png",
        "datePublished": "2024-10-01",
        "author":        "Border Barrels",
    },
    "blog/beer-cartel-advent-2025/index.html": {
        "headline":      "Beer Cartel Advent Calendar 2025 Review",
        "description":   "Border Barrels takes on the Beer Cartel Craft Beer Advent Calendar 2025 with daily tasting notes and standout pours.",
        "url":           f"{BASE_URL}/blog/beer-cartel-advent-2025/index.html",
        "image":         f"{BASE_URL}/logo.png",
        "datePublished": "2025-12-01",
        "author":        "Border Barrels",
    },
    "blog/carwyn-canvent-2025/index.html": {
        "headline":      "Carwyn Cellars Canvent 2025 Review",
        "description":   "Daily reviews and highlights from the Carwyn Cellars Canvent 2025 craft beer advent calendar by Border Barrels.",
        "url":           f"{BASE_URL}/blog/carwyn-canvent-2025/index.html",
        "image":         f"{BASE_URL}/logo.png",
        "datePublished": "2025-12-01",
        "author":        "Border Barrels",
    },
    "blog/murray-towns-interview/index.html": {
        "headline":      "Murray Towns Brewing Co. Interview at The Woolhouse, Albury",
        "description":   "Border Barrels sits down with Murray Towns to talk brewing, Australian independent beer, and craft beer culture.",
        "url":           f"{BASE_URL}/blog/murray-towns-interview/index.html",
        "image":         f"{BASE_URL}/logo.png",
        "datePublished": "2024-09-01",
        "author":        "Border Barrels",
    },
    "blog/zach-northern-trip/index.html": {
        "headline":      "Zach's Northern Brewery Road Trip",
        "description":   "Follow Zach's northern brewery trip across independent craft breweries, taprooms, and standout beers.",
        "url":           f"{BASE_URL}/blog/zach-northern-trip/index.html",
        "image":         f"{BASE_URL}/logo.png",
        "datePublished": "2024-08-01",
        "author":        "Border Barrels",
    },
}

PUBLISHER = {
    "@type":  "Organization",
    "name":   "Border Barrels",
    "url":    BASE_URL,
    "logo": {
        "@type": "ImageObject",
        "url":   f"{BASE_URL}/logo.png",
    },
}

def build_blog_schema(post):
    return {
        "@context":         "https://schema.org",
        "@type":            "BlogPosting",
        "headline":         post["headline"],
        "description":      post["description"],
        "url":              post["url"],
        "image":            post["image"],
        "datePublished":    post["datePublished"],
        "dateModified":     post["datePublished"],
        "author": {
            "@type": "Organization",
            "name":  post["author"],
            "url":   BASE_URL,
        },
        "publisher": PUBLISHER,
        "mainEntityOfPage": {
            "@type": "WebPage",
            "@id":   post["url"],
        },
    }

def script_tag(schema_dict):
    return (
        '  <script type="application/ld+json">\n'
        + json.dumps(schema_dict, indent=2, ensure_ascii=False)
        + '\n  </script>'
    )

BLOG_SCHEMA_PATTERN = re.compile(
    r'\s*<script type="application/ld\+json">.*?BlogPosting.*?</script>',
    re.DOTALL | re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Step 1 — update <title> tags
# ---------------------------------------------------------------------------
print("=== Step 1: Updating <title> tags ===")
TITLE_PATTERN = re.compile(r'<title>[^<]*</title>', re.IGNORECASE)

for rel_path, new_title in PAGE_SEO_TITLES.items():
    full_path = os.path.join(ROOT, rel_path.replace("/", os.sep))
    if not os.path.exists(full_path):
        print(f"  SKIP (missing): {rel_path}")
        continue

    with open(full_path, "r", encoding="utf-8") as f:
        content = f.read()

    if TITLE_PATTERN.search(content):
        new_content = TITLE_PATTERN.sub(f"<title>{new_title}</title>", content, count=1)
        if new_content != content:
            with open(full_path, "w", encoding="utf-8") as f:
                f.write(new_content)
            print(f"  OK (title updated): {rel_path}")
        else:
            print(f"  SKIP (already matches): {rel_path}")
    else:
        print(f"  SKIP (no <title> found): {rel_path}")

# ---------------------------------------------------------------------------
# Step 2 — add BlogPosting JSON-LD to blog posts
# ---------------------------------------------------------------------------
print("\n=== Step 2: Adding BlogPosting JSON-LD schemas ===")

for rel_path, post_data in BLOG_POSTS.items():
    full_path = os.path.join(ROOT, rel_path.replace("/", os.sep))
    if not os.path.exists(full_path):
        print(f"  SKIP (missing): {rel_path}")
        continue

    with open(full_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Remove any existing BlogPosting JSON-LD block first
    content = BLOG_SCHEMA_PATTERN.sub("", content)

    # Find </head> and insert schema just before it
    head_end = content.find("</head>")
    if head_end == -1:
        print(f"  SKIP (no </head>): {rel_path}")
        continue

    schema = script_tag(build_blog_schema(post_data))
    new_content = content[:head_end].rstrip() + "\n" + schema + "\n" + content[head_end:]

    with open(full_path, "w", encoding="utf-8") as f:
        f.write(new_content)
    print(f"  OK (schema added): {rel_path}")

print("\nDone.")
