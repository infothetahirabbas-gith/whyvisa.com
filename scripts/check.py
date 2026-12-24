#!/usr/bin/env python3
"""QA gate for WhyVisa.com: page count, unique titles, broken internal links,
catalogue counts, and no fabricated fee/time patterns. Exit 1 on any failure."""
import pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import data

fail = []
html_files = sorted(p for p in ROOT.rglob("*.html")
                    if "docs" not in p.parts and "scripts" not in p.parts)
titles = {}
broken = []
fab_patterns = [
    (r"[$£€]\s?\d", "currency amount"),
    (r"\b\d+\s*(USD|GBP|EUR|PKR|AED|SAR)\b", "currency amount"),
    (r"processing (time )?(is|takes|:)\s*(about\s*)?\d", "specific processing time"),
    (r"\b\d+\s*[-–]\s*\d+\s*(working\s*)?days\b", "specific day range"),
    (r"approval (is )?guaranteed|guaranteed approval", "approval guarantee"),
]
fab_hits = []
for p in html_files:
    text = p.read_text(encoding="utf-8")
    m = re.search(r"<title>(.*?)</title>", text, re.S)
    title = m.group(1).strip() if m else ""
    if not title:
        fail.append(f"missing title: {p.relative_to(ROOT)}")
    elif title in titles:
        fail.append(f"duplicate title '{title}': {p.relative_to(ROOT)} & {titles[title]}")
    titles[title] = str(p.relative_to(ROOT))
    for href in re.findall(r'href="(/[^"#?]*)', text):
        if href.startswith("//"):
            continue
        target = ROOT / href.strip("/")
        ok = (target.is_file() or (target / "index.html").is_file()
              or (ROOT / (href.strip("/") + ".html")).is_file())
        if not ok:
            broken.append(f"{p.relative_to(ROOT)} -> {href}")
    for pat, label in fab_patterns:
        for hit in re.finditer(pat, text, re.I):
            # the honest negations are allowed
            ctx = text[max(0, hit.start() - 60):hit.end() + 30].lower()
            if "never" in ctx or "no one" in ctx or "not " in ctx or "cannot" in ctx:
                continue
            fab_hits.append(f"{p.relative_to(ROOT)}: {label}: {hit.group(0)!r}")

entries = sum(len(c[5]) for c in data.CATEGORIES)
countries = sum(len(r[1]) for r in data.REGIONS)
routes = sum(len(v) for v in data.NAMED_ROUTES.values())
checks = [
    ("categories == 20", len(data.CATEGORIES) == 20),
    ("purpose entries == 325", entries == 325),
    ("formats == 20", len(data.FORMATS) == 20),
    ("permits == 25", len(data.PERMITS) == 25),
    ("catalogue total == 370", entries + len(data.FORMATS) + len(data.PERMITS) == 370),
    ("countries == 47", countries == 47),
    ("named routes == 73", routes == 73),
    ("guides == 13", len(data.GUIDES) == 13),
    ("immigration == 10", len(data.IMMIGRATION) == 10),
    ("resources == 8", len(data.RESOURCES) == 8),
]
for name, ok in checks:
    if not ok:
        fail.append(f"count check failed: {name}")

print(f"HTML files: {len(html_files)}  Unique titles: {len(titles)}")
print(f"Countries: {countries}  Categories: {len(data.CATEGORIES)}  Entries: {entries}  "
      f"Formats: {len(data.FORMATS)}  Permits: {len(data.PERMITS)}  Named routes: {routes}")
# anchor targets
ids = {}
for p in html_files:
    rel = p.parent.relative_to(ROOT)
    url = "/" if str(rel) == "." else f"/{rel}/"
    ids[url] = set(re.findall(r'id="([^"]+)"', p.read_text(encoding="utf-8")))
bad_anchors = set()
for p in html_files:
    for href in re.findall(r'href="(/[^"]*#[^"]+)"', p.read_text(encoding="utf-8")):
        path, anchor = href.split("#", 1)
        if path in ids and anchor not in ids[path]:
            bad_anchors.add(href)
print(f"Broken anchors: {len(bad_anchors)}")
for b in sorted(bad_anchors)[:20]:
    print("  BAD ANCHOR", b)
if bad_anchors:
    fail.append("broken anchors present")
print(f"Broken internal links: {len(broken)}")
for b in broken[:20]:
    print("  BROKEN", b)
print(f"Fabricated fee/time pattern hits: {len(fab_hits)}")
for f in fab_hits[:20]:
    print("  FABRICATED?", f)
if broken or fab_hits:
    fail.append("broken links / fabricated patterns present")
if fail:
    print("QA FAILED:")
    for f in fail:
        print(" -", f)
    sys.exit(1)
print("QA PASSED")
