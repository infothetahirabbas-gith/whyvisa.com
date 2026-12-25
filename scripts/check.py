#!/usr/bin/env python3
"""QA gate for WhyVisa.com: page count, unique titles, broken internal links,
catalogue counts, and no fabricated fee/time patterns. Exit 1 on any failure."""
import json, pathlib, re, sys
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
    (r"\b\d+\s*[-\u2013]\s*\d+\s*(working\s*)?days\b", "specific day range"),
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

# On-page/technical SEO + no-emoji gate (owner order: no emojis, only UI glyphs)
emoji_re = re.compile(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F]")
seo_fail = []
for p in html_files:
    text = p.read_text(encoding="utf-8")
    rel = p.relative_to(ROOT)
    bad = [ch for ch in emoji_re.findall(text) if ch not in ("\u2630", "\u2715")]
    dashes = text.count("\u2014") + text.count("\u2013")
    if dashes:
        seo_fail.append(f"em/en dash count {dashes}: {rel}")
    if bad:
        seo_fail.append(f"emoji in {rel}: {bad[:5]}")
    if len(re.findall(r"<h1[ >]", text)) != 1:
        seo_fail.append(f"H1 count != 1: {rel}")
    d = re.search(r'name="description" content="(.*?)"', text)
    if not d or not (60 <= len(d.group(1)) <= 165):
        seo_fail.append(f"meta description length {len(d.group(1)) if d else 0}: {rel}")
    needles = ['rel="icon" href="/favicon.svg"',
               'rel="manifest" href="/site.webmanifest"', 'name="theme-color"', 'name="twitter:card"',
               'property="og:title"', 'name="robots"']
    if str(rel) != "404.html":  # 404 must not canonicalise to a non-existent /404/
        needles.append('rel="canonical"')
    for needle in needles:
        if needle not in text:
            seo_fail.append(f"missing {needle}: {rel}")
for asset in ("favicon.svg", "favicon.ico", "favicon-16x16.png", "favicon-32x32.png",
                   "apple-touch-icon.png", "android-chrome-192x192.png",
                   "android-chrome-512x512.png", "site.webmanifest",
                   "sitemap.xml", "robots.txt"):
    if not (ROOT / asset).is_file():
        seo_fail.append(f"missing asset: {asset}")
sitemap_files = sorted(ROOT.glob("sitemap*.xml"))
sitemap = "".join(f.read_text(encoding="utf-8") for f in sitemap_files)
for split in ("sitemap-pages.xml", "sitemap-countries.xml", "sitemap-categories.xml",
              "sitemap-routes.xml", "sitemap-guides.xml", "sitemap-articles.xml",
              "sitemap-resources.xml"):
    if not (ROOT / split).is_file():
        seo_fail.append(f"missing split sitemap: {split}")
if "<sitemapindex" not in sitemap:
    seo_fail.append("sitemap.xml is not a sitemap index")
if "/search/" in sitemap:
    seo_fail.append("noindex /search/ present in sitemap")
print(f"SEO/emoji checks: {len(seo_fail)} failures")
for f in seo_fail[:20]:
    print("  SEO", f)
if seo_fail:
    fail.append("seo/emoji checks failed")

# 25 Dec upgrade gates: short URLs, combos, articles, redirects, assets, no email
upgrade_fail=[]
for p in html_files:
    text=p.read_text(encoding="utf-8"); rel=p.relative_to(ROOT)
    for old in re.findall(r'href="/visa-types/([a-z-]+)/', text):
        if old not in [c[1] for c in data.CATEGORIES[:10]]:
            upgrade_fail.append(f"old visa-types link {old}: {rel}")
    for slug in re.findall(r'href="/countries/([a-z-]+)/', text):
        if slug not in data.COUNTRY_CODES.values() and slug not in ("visas",):
            upgrade_fail.append(f"old country link {slug}: {rel}")
    if "info.thetahirabbas" in text or "mailto:" in text: upgrade_fail.append(f"public email: {rel}")
    for src in re.findall(r'src="(/assets/[^"]+)"', text):
        if not (ROOT/src.strip("/")).is_file(): upgrade_fail.append(f"missing asset {src}: {rel}")
codes=list(data.COUNTRY_CODES.values())
if len(codes)!=47 or len(set(codes))!=47: upgrade_fail.append("country codes not 47 unique")
for code in codes:
    if not (ROOT/"countries"/code/"index.html").is_file(): upgrade_fail.append(f"missing country page /countries/{code}/")
for v in data.VISA_PAGES:
    if not (ROOT/"visas"/v[0]/"index.html").is_file(): upgrade_fail.append(f"missing visa page {v[0]}")
combos={(data.COUNTRY_CODES[c],vs) for c,routes in data.ROUTE_VISA_SLUGS.items() for vs in routes.values()}
for code,vs in combos:
    if not (ROOT/"countries"/code/"visas"/vs/"index.html").is_file(): upgrade_fail.append(f"missing combo /countries/{code}/visas/{vs}/")
arts=[f for f in (ROOT/"content"/"articles").glob("*.md") if not f.name.startswith("_")]
vc=json.loads((ROOT/"vercel.json").read_text()) if (ROOT/"vercel.json").is_file() else {}
redirects=vc.get("redirects",[])
for cat in data.CATEGORIES[:10]:
    if not (ROOT/"visa-types"/cat[1]/"index.html").is_file(): upgrade_fail.append(f"missing explore {cat[1]}")
for g in data.GUIDES:
    import unicodedata as _u
    gs=re.sub(r"[^a-z0-9]+","-",_u.normalize("NFKD",g).encode("ascii","ignore").decode().lower()).strip("-")
    if not (ROOT/"guides"/gs/"index.html").is_file(): upgrade_fail.append(f"missing guide {gs}")

# Content completeness: published articles must carry every essential field
for f in sorted((ROOT/"content"/"articles").glob("*.md")):
    if f.name.startswith("_"): continue
    txt=f.read_text(encoding="utf-8")
    if "status: published" not in txt: continue
    for field in ("title:","slug:","image:","excerpt:","countries:","category:",
                  "related_visa:","author:","published:","updated:","seo_title:",
                  "meta_description:","focus_keyword:","alt:","sources:","tags:",
                  "subcategory:","article_type:","guide_category:","parent_type:"):
        if field not in txt: upgrade_fail.append(f"article {f.name} missing {field}")
    if "## " not in txt: upgrade_fail.append(f"article {f.name} missing content headings")
for hub in ("countries","visa-types","guides","articles","visa-news","immigration-updates","about","contact"):
    if not (ROOT/hub/"index.html").is_file(): upgrade_fail.append(f"missing hub /{hub}/")
for code in codes:
    if not (ROOT/"countries"/code/"index.html").is_file(): upgrade_fail.append(f"missing canonical country {code}")
    if not (ROOT/"countries"/code/"visas"/"index.html").is_file(): upgrade_fail.append(f"missing country visas index {code}")
print(f"Upgrade: country codes {len(codes)} visa pages {len(data.VISA_PAGES)} combos {len(combos)} article files {len(arts)} redirects {len(redirects)} failures {len(upgrade_fail)}")
for f in upgrade_fail[:20]: print("  UPGRADE",f)
if upgrade_fail: fail.append("upgrade checks failed")
for needle in ("/countries/uk/","/countries/usa/","/countries/uae/","/countries/pk/","/visas/tourist-visa/","/articles/","/visa-news/","/immigration-updates/"):
    if needle not in sitemap: fail.append(f"sitemap missing {needle}")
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
