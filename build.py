#!/usr/bin/env python3
"""WhyVisa.com static site generator.

Adapts the Master Website Development Prompt (written for WordPress) to a
scalable data-driven static build for GitHub + Vercel: data.py holds the three
catalogue databases, this script renders every page. No WordPress is used.

Accuracy rules enforced here: no invented fees, processing times or eligibility
rules; a route is only named for a country when data.NAMED_ROUTES lists it;
official links only from data.OFFICIAL_LINKS.
"""
import datetime, hashlib, html, json, pathlib, re, shutil, sys, unicodedata
import data

ROOT = pathlib.Path(__file__).resolve().parent
BASE = "https://whyvisa.com"
GENERATED_DIRS = ["countries", "visa-types", "visas", "articles", "guides",
                  "immigration", "resources", "visa-news", "immigration-updates",
                  "about", "contact", "editorial-policy",
                  "privacy-policy", "terms", "disclaimer", "corrections", "search"]
pages = []          # (url_path, title)
search_index = []

def asset_version(name):
    """Short content hash for cache-busting static asset URLs.

    styles.css/script.js are served with Cache-Control max-age=3600, so a
    plain URL can leave visitors on stale CSS/JS for up to an hour after a
    deploy. Versioning the URL by content hash makes every change a new URL
    that browsers fetch fresh, while unchanged assets stay cached.
    """
    p = ROOT / name
    if not p.is_file():
        return "0"
    return hashlib.md5(p.read_bytes()).hexdigest()[:10]

CSS_V = asset_version("styles.css")
JS_V = asset_version("script.js")

def slugify(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")

def flag(iso):
    return ""  # no emojis/flags (owner order 2026-12-24); ISO code shown on cards

COUNTRIES = []  # dicts: name, iso, region, slug (legacy), code (short URL), url
for region, items in data.REGIONS:
    for name, iso in items:
        code = data.COUNTRY_CODES[name]
        COUNTRIES.append({"name": name, "iso": iso, "region": region,
                          "slug": slugify(name), "code": code,
                          "url": f"/countries/{code}/"})
BY_NAME = {c["name"]: c for c in COUNTRIES}
BY_CODE = {c["code"]: c for c in COUNTRIES}
CAT = {c[1]: c for c in data.CATEGORIES}
VISA_BY_SLUG = {v[0]: v for v in data.VISA_PAGES}
EXPLORE_SLUGS = [c[1] for c in data.CATEGORIES[:10]]  # A-J keep /visa-types/<slug>/
# Combo pages: only where a catalogued named route maps to the visa slug.
COMBOS = {}  # (code, visa_slug) -> {"country": c, "visa": v, "routes": [...]}
for _cname, _routes in data.ROUTE_VISA_SLUGS.items():
    for _route, _vslug in _routes.items():
        _c = BY_NAME[_cname]
        COMBOS.setdefault((_c["code"], _vslug),
                          {"country": _c, "visa": VISA_BY_SLUG[_vslug], "routes": []}
                          )["routes"].append(_route)

def country_url(name): return BY_NAME[name]["url"]
def visa_url(vslug): return f"/visas/{vslug}/"
def combo_url(code, vslug): return f"/countries/{code}/visas/{vslug}/"

# ---------- article publishing system (content/articles/*.md) ----------
def _parse_frontmatter(text):
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if not m: return {}, text
    meta = {}
    for line in m.group(1).splitlines():
        if ":" not in line: continue
        k, v = line.split(":", 1); k, v = k.strip(), v.strip()
        if v.startswith("[") and v.endswith("]"):
            meta[k] = [x.strip() for x in v[1:-1].split(",") if x.strip()]
        else:
            meta[k] = v
    return meta, m.group(2)

def load_articles():
    """Published articles only: draft excluded, scheduled (future date)
    excluded until a build runs on or after the published date."""
    today = datetime.date.today()
    arts = []
    adir = ROOT / "content" / "articles"
    for f in sorted(adir.glob("*.md")) if adir.is_dir() else []:
        if f.name.startswith("_"): continue
        meta, body_md = _parse_frontmatter(f.read_text(encoding="utf-8"))
        if meta.get("status", "draft") != "published": continue
        try:
            pub = datetime.date.fromisoformat(meta.get("published", ""))
        except ValueError:
            continue
        if pub > today: continue  # scheduled
        codes = meta.get("countries", [])
        if isinstance(codes, str): codes = [codes]
        codes = [c for c in codes if c and c != "global"]
        # Global articles: countries empty or [global], or scope: global.
        # URL /articles/<slug>/; shown on category, latest and archives,
        # not on a single country or combo page.
        meta["global"] = (not codes) or meta.get("scope") == "global"
        meta["countries"] = [] if meta["global"] else codes
        meta["body_md"] = body_md
        # ONE canonical by primary parent (hub and spoke architecture):
        # news -> /visa-news/<slug>/, category-led ->
        # /visa-types/<category>/articles/<slug>/, country-led ->
        # /countries/<code>/articles/<slug>/, guide-led (default for seeded
        # guide articles) -> /guides/<guide>/<slug>/.
        parent = meta.get("parent_type", "")
        if meta.get("article_type") in ("News", "Update") or parent == "news":
            meta["url"] = f"/visa-news/{meta['slug']}/"
        elif parent == "category":
            old = {v: k for k, v in data.CATEGORY_VISA_SLUGS.items()}.get(
                meta.get("category", ""), "travel-visitor")
            meta["url"] = f"/visa-types/{old}/articles/{meta['slug']}/"
        elif parent == "country" and codes:
            meta["url"] = f"/countries/{codes[0]}/articles/{meta['slug']}/"
        elif meta.get("guide_category"):
            meta["url"] = f"/guides/{meta['guide_category']}/{meta['slug']}/"
        else:
            meta["url"] = f"/articles/{meta['slug']}/"
        meta["words"] = len(re.findall(r"\S+", body_md))
        arts.append(meta)
    arts.sort(key=lambda a: a.get("published", ""), reverse=True)
    return arts

ARTICLES = load_articles()
GUIDE_ARTICLE_URL = {slugify(a["guide"]): a["url"] for a in ARTICLES if a.get("guide")}

def rewrite_urls(doc):
    """Central internal-link migration to the 25 Dec URL structure, so every
    template (header, footer, cards, prose) emits short country URLs,
    /visas/<slug>/ category URLs and article URLs for converted guides."""
    for c in COUNTRIES:  # legacy long slug -> canonical short code hub
        doc = re.sub(rf"/countries/{c['slug']}/([a-z0-9-]+)/",
                     rf"/countries/{c['code']}/\1/", doc)
        doc = doc.replace(f"/countries/{c['slug']}/", f"/countries/{c['code']}/")
    for (code, vslug) in COMBOS:  # combo canonical
        doc = doc.replace(f'href="/{code}/{vslug}/"',
                          f'href="/countries/{code}/visas/{vslug}/"')
    for c in COUNTRIES:  # short style -> canonical country hub / route
        doc = re.sub(rf'href="/{c["code"]}/([a-z0-9-]+)/"',
                     rf'href="/countries/{c["code"]}/\1/"', doc)
        doc = doc.replace(f'href="/{c["code"]}/"', f'href="/countries/{c["code"]}/"')
    for old, new in data.CATEGORY_VISA_SLUGS.items():
        if old in EXPLORE_SLUGS: continue  # 10 Explore categories keep URLs
        doc = doc.replace(f"/visa-types/{old}/", f"/visas/{new}/")
    doc = doc.replace('"/visa-types/"', '"/visas/"').replace("(/visa-types/)", "(/visas/)")
    doc = doc.replace('href="/visa-types/#', 'href="/visas/#')
    doc = doc.replace('href="/visas/"', 'href="/visa-types/"')
    return doc  # guide URLs unchanged (dynamic guide listings)

def official_link_html(name):
    official = data.OFFICIAL_LINKS.get(name)
    if official:
        return (f'<a href="{official[1]}" rel="noopener" target="_blank">'
                f'{html.escape(official[0])} ↗</a>')
    return f"{html.escape(name)}'s official immigration authority (no verified URL published)"

def fees_times_html(name):
    return (f'<div class="note"><p><strong>Fees and processing times: check the official '
            f'authority.</strong> WhyVisa.com does not publish an amount or timeline for '
            f'{html.escape(name)} until it has been verified against the official immigration '
            f'authority. Official source: {official_link_html(name)}. '
            f'Last reviewed by WhyVisa: {data.LAST_REVIEWED}. '
            f'Fee amount and processing time: not published here until officially verified, '
            f'confirm the current figure before applying or paying anyone.</p></div>')


def esc(s): return html.escape(str(s), quote=True)

# Brand palette (single source of truth, mirrored in styles.css :root):
# deep navy #0B1F3A, teal #0B7A75, gold accent #C9A227. No emojis anywhere.
def logo_mark(uid, cls="logo-mark"):
    """WhyVisa.com logo mark: navy-to-teal rounded square, white W over globe
    arcs, gold accent dot. Inline SVG only, no emoji, no external image."""
    return (
        f'<svg class="{cls}" viewBox="0 0 48 48" role="img" aria-label="WhyVisa.com logo" '
        f'xmlns="http://www.w3.org/2000/svg"><defs>'
        f'<linearGradient id="wvGrad{uid}" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0" stop-color="#0B1F3A"/><stop offset="0.55" stop-color="#0E3A5D"/>'
        f'<stop offset="1" stop-color="#0B7A75"/></linearGradient></defs>'
        f'<rect width="48" height="48" rx="12" fill="url(#wvGrad{uid})"/>'
        f'<circle cx="24" cy="24" r="14.5" fill="none" stroke="#FFFFFF" stroke-opacity="0.30" stroke-width="1.6"/>'
        f'<ellipse cx="24" cy="24" rx="6.5" ry="14.5" fill="none" stroke="#FFFFFF" stroke-opacity="0.22" stroke-width="1.4"/>'
        f'<path d="M11.5 16.5 L16.8 32 L22 21.5 L27.2 32 L32.5 16.5" fill="none" stroke="#FFFFFF" '
        f'stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<circle cx="36.5" cy="12.5" r="3" fill="#C9A227"/></svg>')

FAVICON_SVG = logo_mark("F", cls="").replace('class="" ', "") + "\n"
MANIFEST = {
    "name": "WhyVisa.com: Visa Guidance, Simplified",
    "short_name": "WhyVisa",
    "description": "Worldwide visa information: countries, visa categories, named routes and guides.",
    "start_url": "/", "scope": "/", "display": "standalone",
    "background_color": "#0B1F3A", "theme_color": "#0B1F3A",
    "icons": [
        {"src": "/favicon-16x16.png", "sizes": "16x16", "type": "image/png"},
        {"src": "/favicon-32x32.png", "sizes": "32x32", "type": "image/png"},
        {"src": "/apple-touch-icon.png", "sizes": "180x180", "type": "image/png"},
        {"src": "/android-chrome-192x192.png", "sizes": "192x192", "type": "image/png",
         "purpose": "any"},
        {"src": "/android-chrome-512x512.png", "sizes": "512x512", "type": "image/png",
         "purpose": "any"},
        {"src": "/favicon.svg", "sizes": "any", "type": "image/svg+xml",
         "purpose": "any"}],
}

def country_img(slug):
    """Country-specific image if fetched, else the regional destinations image."""
    if (ROOT / "assets" / "images" / "countries" / f"{slug}.webp").is_file():
        return f"/assets/images/countries/{slug}.webp"
    return "/assets/images/countries.webp"

TOPIC_IMG = {
 "travel-visitor": ("travel", "Travellers sightseeing in a historic coastal town"),
 "business-commercial": ("business", "Professionals seated around a business meeting table"),
 "religious-pilgrimage": ("religious", "Pilgrims at a holy site during religious travel"),
 "employment-work": ("work", "Workers in safety helmets at a work site"),
 "freelance-remote-work": ("remote", "Remote worker using a laptop in a cafe"),
 "student-education": ("student", "University students on campus"),
 "family-relationship": ("family", "A parent holding a baby, family visa guidance"),
 "medical": ("medical", "A modern hospital building for medical travel"),
 "transit": ("transit", "Passengers walking through an airport terminal"),
 "investment-entrepreneurship": ("investment", "Modern financial district skyline with office towers"),
}
def topic_img(cslug):
    name, alt = TOPIC_IMG.get(cslug, ("travel", "Travellers sightseeing in a historic coastal town"))
    return f"/assets/images/topics/{name}.webp", alt

# ---------- header / footer ----------
def header(current=""):
    mega_countries = "".join(
        f'<div><p class="nav-head">{esc(region)}</p>' +
        "".join(f'<a href="/countries/{slugify(n)}/">{esc(n)}</a>' for n, iso in items) +
        "</div>" for region, items in data.REGIONS)
    # mega-menu labels that differ from catalogue entry names -> real entry anchor
    alias = {"Visit Visa": "General Visitor Visa", "Multiple Entry Visa": "Multiple-Entry Visitor Visa",
             "Short Stay Visa": "Short-Stay Visitor Visa", "Long Stay Visa": "Long-Term Resident Visa",
             "Employer Sponsored Visa": "Employer-Sponsored Work Visa",
             "University Visa": "University Student Visa", "School Visa": "School Student Visa",
             "Research Visa": "Researcher Visa", "Scholarship Visa": "Scholarship Student Visa",
             "Religious Visit Visa": "Religious Pilgrimage Visa",
             "Humanitarian Visa": "Humanitarian Worker Visa",
             "Permanent Residence": "Permanent Residency"}
    mega_types = "".join(
        f'<div><p class="nav-head">{esc(group)}</p>' +
        "".join(f'<a href="/visa-types/{cslug}/#{slugify(alias.get(label, label))}">{esc(label)}</a>'
                for label, cslug in links) +
        "</div>" for group, links in data.MEGA_GROUPS)
    def drop(label, inner, mega=False, active=False, feat=None):
        cls = "drop mega" if mega else "drop"
        feat_html = ""
        if feat:
            img, alt, href, cap = feat
            feat_html = (f'<a class="mega-feat" href="{href}"><img src="{img}" width="560" height="315" '
                         f'alt="{alt}" loading="lazy" decoding="async"><span>{cap}</span></a>')
        body = f'<div class="mega-wrap">{feat_html}<div class="mega-grid">{inner}</div></div>' if mega else feat_html + inner
        return (f'<div class="has-drop"><button class="nav-link{" active" if active else ""}" aria-expanded="false" '
                f'aria-haspopup="true">{label} <span class="arrow">▾</span></button>'
                f'<div class="{cls}">{body}</div></div>')
    seg = current.strip("/").split("/")[0] if current.strip("/") else ""
    def act(*segs): return " active" if seg in segs else ""
    guides = "".join(f'<a href="/guides/{slugify(g)}/">{esc(g)}</a>' for g in data.GUIDES)
    imm = "".join(f'<a href="/immigration/{slugify(g)}/">{esc(g)}</a>' for g in data.IMMIGRATION)
    res = "".join(f'<a href="/resources/{slugify(g)}/">{esc(g)}</a>' for g in data.RESOURCES)
    drawer_countries = '<p class="nav-head">Popular</p>' + "".join(
        f'<a href="/countries/{slugify(n)}/">{esc(n)}</a>' for n in data.POPULAR_COUNTRIES)
    drawer_types = "".join(
        f'<p class="nav-head">{esc(group)}</p>' +
        "".join(f'<a href="/visa-types/{cslug}/">{esc(label)}</a>' for label, cslug in links)
        for group, links in data.MEGA_GROUPS)
    return f"""<div class="scroll-progress" id="scrollProgress" aria-hidden="true"></div>
<header class="site-header" id="siteHeader">
<div class="topbar"><div class="topbar-in">
<span>{len(COUNTRIES)} countries · {len(data.CATEGORIES)} visa categories · official-source checks, no invented fees</span>
<span class="topbar-links"><a href="/articles/">Latest Articles</a><a href="/visa-news/">Visa News</a><a href="/guides/">Guide</a></span>
</div></div>
<div class="header-in">
<button class="icon-btn burger" id="burger" aria-label="Open menu" aria-expanded="false"><svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" aria-hidden="true"><line x1="3" y1="6" x2="21" y2="6"></line><line x1="3" y1="12" x2="21" y2="12"></line><line x1="3" y1="18" x2="21" y2="18"></line></svg></button>
<a class="logo" href="/" aria-label="WhyVisa.com home">{logo_mark("H")}<span class="logo-text">Why<span>Visa</span><span class="logo-dot">.com</span><small>Visa guidance, simplified</small></span></a>
<nav class="main-nav" aria-label="Main">
<a class="nav-link{act() if current == "/" else ""}" href="/">Home</a>
{drop("Countries", mega_countries + '<div><p class="nav-head">Directory</p><a href="/countries/">View All Countries</a></div>', mega=True, active=seg == "countries", feat=("/assets/images/countries.webp", "Airport departure board showing international flights", "/countries/", "Explore all 47 countries"))}
{drop("Visas", mega_types + '<div><p class="nav-head">Catalogue</p><a href="/visa-types/">View All Visa Types</a></div>', mega=True, active=seg in ("visa-types", "visas"), feat=("/assets/images/categories.webp", "Assorted national passports ready for international travel", "/visa-types/", "Browse visa categories"))}
{drop("Guide", guides + '<a href="/guides/"><strong>All Visa Guides</strong></a>', active=seg == "guides", feat=("/assets/images/guides.webp", "Visa documents and checklist on a desk", "/guides/", "Popular visa guides"))}
{drop("Immigration", imm + '<a href="/immigration/"><strong>All Immigration</strong></a>', active=seg in ("immigration", "immigration-updates"))}
{drop("Resources", res + '<a href="/resources/"><strong>All Resources</strong></a>', active=seg in ("resources", "articles", "visa-news"))}
<a class="nav-link{act("about")}" href="/about/">About</a>
<a class="nav-link{act("contact")}" href="/contact/">Contact</a>
</nav>
<button class="icon-btn search-icon-btn" id="searchToggle" aria-label="Search" title="Search"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"></circle><line x1="16.5" y1="16.5" x2="21" y2="21"></line></svg></button>
<a class="btn primary header-cta" href="/visa-types/">Explore Visa Options</a>
</div>
<div class="header-search" id="headerSearch"><form action="/search/" method="get" role="search">
<input type="search" name="q" id="headerSearchInput" placeholder="Search countries, visa types, guides…" aria-label="Search WhyVisa.com" autocomplete="off" role="combobox" aria-expanded="false" aria-controls="searchSuggest"><button class="btn" type="button" id="searchClear" aria-label="Clear search">Clear</button><div id="searchSuggest" class="search-suggest" role="listbox" hidden></div>
<button class="btn primary" type="submit">Search</button></form></div>
</header>
<div class="scrim" id="scrim"></div>
<aside class="drawer" id="drawer" aria-label="Mobile menu">
<div class="drawer-top"><span class="drawer-brand">{logo_mark("D")}<b>WhyVisa<span>.com</span></b></span><button class="icon-btn" id="drawerClose" aria-label="Close menu">✕ Close</button></div>
<a href="/">Home</a>
<details><summary><span>Countries</span><span class="drawer-arrow" aria-hidden="true"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9l6 6 6-6"/></svg></span></summary>{drawer_countries}<a href="/countries/"><strong>View All Countries</strong></a></details>
<details><summary><span>Visas</span><span class="drawer-arrow" aria-hidden="true"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9l6 6 6-6"/></svg></span></summary>{drawer_types}<a href="/visa-types/"><strong>View All Visa Types</strong></a></details>
<details><summary><span>Guide</span><span class="drawer-arrow" aria-hidden="true"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9l6 6 6-6"/></svg></span></summary>{guides}</details>
<details><summary><span>Immigration</span><span class="drawer-arrow" aria-hidden="true"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9l6 6 6-6"/></svg></span></summary>{imm}</details>
<details><summary><span>Resources</span><span class="drawer-arrow" aria-hidden="true"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><path d="M6 9l6 6 6-6"/></svg></span></summary>{res}</details>
<a href="/about/">About</a><a href="/contact/">Contact</a>
<a href="/search/">Search</a>
</aside>"""

def footer():
    def col(title, links):
        return f'<div><p class="foot-head">{title}</p>' + "".join(
            f'<a href="{u}">{esc(t)}</a>' for t, u in links) + "</div>"
    countries = [(n, f"/countries/{slugify(n)}/") for n in
                 ["United States", "United Kingdom", "Canada", "Australia", "Germany",
                  "Saudi Arabia", "United Arab Emirates"]] + [("View All Countries", "/countries/")]
    cats = [(CAT[s][2] + " Visas" if not CAT[s][2].endswith("Visas") else CAT[s][2], f"/visa-types/{s}/")
            for s in ["travel-visitor", "employment-work", "business-commercial",
                      "student-education", "family-relationship", "investment-entrepreneurship",
                      "religious-pilgrimage"]] + [("View All Visa Types", "/visa-types/")]
    return f"""<footer class="site-footer"><div class="wrap">
<div class="footer-grid">
<div><div class="footer-logo">{logo_mark("Ftr")}<span class="logo-text">Why<span>Visa</span><span class="logo-dot">.com</span><small>Visa guidance, simplified</small></span></div>
<p>Country-specific visa information, immigration guides and official government resources, organised by destination and purpose, with accuracy rules that never invent fees, times or eligibility.</p>
<p>{len(COUNTRIES)} countries · {len(data.CATEGORIES)} visa categories · {sum(len(v) for v in data.NAMED_ROUTES.values())} named country routes</p></div>
{col("Explore Countries", countries)}
{col("Visa Categories", cats)}
{col("Resources", [("Guide", "/guides/"), ("Immigration News", "/resources/immigration-news/"),
  ("Visa Requirements", "/guides/visa-requirements/"), ("Visa FAQs", "/resources/frequently-asked-questions/"),
  ("Document Checklists", "/resources/document-checklists/"), ("Visa Glossary", "/resources/visa-glossary/")])}
{col("Company", [("About", "/about/"), ("WhyVisa Team", "/about/whyvisa-team/"), ("Contact", "/contact/"),
  ("Editorial Policy", "/editorial-policy/"), ("Privacy Policy", "/privacy-policy/"),
  ("Terms &amp; Conditions", "/terms/"), ("Disclaimer", "/disclaimer/"),
  ("Corrections Policy", "/corrections/")])}
</div>
<div class="newsletter"><p class="foot-head">Visa Updates</p>
<p>Follow verified changes through our published articles and news hubs.
This website does not collect email subscriptions.</p>
<p><a class="btn gold" href="/articles/">Latest Articles</a>
<a class="btn" href="/visa-news/">Visa News</a>
<a class="btn" href="/immigration-updates/">Immigration Updates</a></p></div>
<div class="bottom-bar"><span>© <span id="year"></span> WhyVisa.com: Visa guidance, simplified. General information only, not legal advice.</span>
<span><a href="/privacy-policy/">Privacy Policy</a> · <a href="/terms/">Terms &amp; Conditions</a> · <a href="/disclaimer/">Disclaimer</a></span></div>
</div></footer>
<button id="toTop" aria-label="Back to top">↑</button>"""

def seo_title(title):
    """Unique title kept in the 50-60 character SERP range without stuffing:
    shorten descriptive suffixes first, then add a meaningful descriptor."""
    title = " ".join(str(title).split())
    if title.endswith(" | WhyVisa"):
        title = title + ".com"
    if 50 <= len(title) <= 60:
        return title
    if len(title) > 60:
        for old, new in [
            (" Visa Information: Requirements and Routes | WhyVisa.com",
             " Visa Guide: Requirements, Routes | WhyVisa.com"),
            (": Requirements, Routes | WhyVisa.com", " | WhyVisa.com"),
            (": Requirements and Routes | WhyVisa.com", " Visa Guide | WhyVisa.com"),
            (": Guide and Official Source | WhyVisa.com", " Guide | WhyVisa.com"),
            (": Requirements, Process and Countries", ": Requirements and Process"),
            (": Routes and Requirements | WhyVisa.com", ": Routes, Requirements | WhyVisa.com"),
            (": Articles and Guide | WhyVisa.com", ": Articles, Guide | WhyVisa.com"),
            (" Information: ", ": "), (" Information |", " Guide |"),
            (" Visas: Articles and Guide | WhyVisa.com", " Visas Guide | WhyVisa.com"),
            (" Visa: Guide and Official Source | WhyVisa.com", " Visa Guide | WhyVisa.com"),
            (" and Official Source", ""), (" and Countries", ""),
        ]:
            if old in title:
                title = title.replace(old, new)
                if len(title) <= 60:
                    break
    if len(title) > 60:
        base = title.replace(" | WhyVisa.com", "")
        title = base if len(base) <= 60 else base[:57].rsplit(" ", 1)[0].rstrip(" ,:;")
    if 50 <= len(title) <= 60:
        return title
    if len(title) < 50:
        base = title.replace(" | WhyVisa.com", "").rstrip(" :")
        if len(base) > 42 and ":" in base:
            base = base.split(":")[0].rstrip()
        suffixes = ([" with Official Checks", " and Country Guides",
                     " Explained with Official Sources"]
                    if base.endswith(("Articles", "Guides")) else
                    [" and Official Checks", " Guide and Official Checks",
                     " Requirements and Official Checks",
                     " Explained with Official Sources",
                     " Guide, Requirements and Official Checks"])
        for suffix in suffixes + [" and Routes", " Explained", " and Official Checks",
                                  " Guide and Official Checks",
                       " Requirements and Official Checks",
                       " Explained with Official Sources",
                       " Guide, Requirements and Official Checks"]:
            if base.endswith("Guide") and "Guide" in suffix:
                continue
            cand = f"{base}{suffix} | WhyVisa.com"
            if 50 <= len(cand) <= 60:
                return cand
        cand = f"{base} | WhyVisa.com Visa Guidance"
        if 50 <= len(cand) <= 60:
            return cand
        trimmed = base[:44].rsplit(" ", 1)[0].rstrip(" ,:;")
        return f"{trimmed} | WhyVisa.com"
    return title

def seo_desc(desc):
    """Meta description in the 140-160 character range: trim long text at a
    word boundary, extend short text with accurate, relevant fragments."""
    desc = " ".join(str(desc).split())
    if len(desc) > 158:
        desc = desc[:157].rsplit(" ", 1)[0].rstrip(" ,;:") + "."
    fragments = [
        " Check eligibility, documents and official sources before you apply.",
        " Verify requirements on the official authority before applying.",
        " Eligibility, documents and process explained clearly.",
        " No invented fees or processing times.",
        " Official-source checks included.",
        " Last reviewed for accuracy.",
    ]
    for frag in fragments:
        if len(desc) >= 140:
            break
        if len(desc) + len(frag) <= 160:
            desc = desc.rstrip(".") + "." + frag if not desc.endswith(".") else desc + frag
    if len(desc) < 140:  # last resort: one short accurate clause
        desc = (desc.rstrip(".") + ". Visa guidance, simplified, on WhyVisa.com.")[:160]
    return desc

def page(url, title, desc, body, crumbs=None, schema=None, index_type=None, keywords="",
         noindex=False, og_type="website", og_image="/assets/images/hero.webp", canonical_tag=True):
    """url like /countries/canada/ ; writes <url>index.html"""
    canonical = BASE + url
    title = seo_title(title)
    desc = seo_desc(desc)
    if og_image == "/assets/images/hero.webp" and url != "/":
        m = re.search(r'<img[^>]+src="(/assets/images/[^"]+)"', body)
        if m and not m.group(1).endswith("/hero.webp"):
            og_image = m.group(1)
        else:
            seg = [x for x in url.split("/") if x]
            if len(seg) >= 2 and seg[0] == "countries" and seg[1] in BY_CODE:
                og_image = country_img(BY_CODE[seg[1]]["slug"])
            elif seg and seg[0] in ("visa-types", "visas"):
                og_image = "/assets/images/categories.webp"
            elif seg and seg[0] in ("guides", "resources", "articles", "contact"):
                og_image = "/assets/images/guides.webp"
            elif seg and seg[0] in ("countries", "immigration", "about",
                                    "visa-news", "immigration-updates"):
                og_image = "/assets/images/countries.webp"
    if len(set(re.findall(r'href="(/[^"#]+)"', body))) < 5:
        body += ('<section class="section"><div class="wrap"><h2>Related Visa Information</h2>'
                 '<div class="link-grid"><a href="/countries/">Countries</a>'
                 '<a href="/visa-types/">Visa Categories</a>'
                 '<a href="/guides/">Visa Guides</a>'
                 '<a href="/articles/">Latest Articles</a>'
                 '<a href="/resources/">Resources</a>'
                 '<a href="/contact/">Contact WhyVisa.com</a></div></div></section>')
    robots = "noindex,follow" if noindex else "index,follow,max-image-preview:large"
    parts = [x for x in url.split("/") if x]
    if url == "/about/":
        page_type = "AboutPage"
    elif url == "/contact/":
        page_type = "ContactPage"
    elif url == "/about/whyvisa-team/":
        page_type = "ProfilePage"
    elif url in ("/countries/", "/visa-types/", "/visas/", "/guides/", "/articles/",
                 "/visa-news/", "/immigration-updates/", "/resources/", "/immigration/") \
            or (len(parts) == 2 and parts[0] in ("visa-types", "guides", "resources",
                                                 "immigration", "articles")):
        page_type = "CollectionPage"
    else:
        page_type = "WebPage"
    webpage = {"@context": "https://schema.org", "@type": page_type,
               "@id": canonical + "#webpage", "name": title,
               "description": desc, "url": canonical, "inLanguage": "en",
               "isPartOf": {"@id": BASE + "/#website"},
               "publisher": {"@id": BASE + "/#organization"},
               "primaryImageOfPage": BASE + og_image}
    if page_type == "ProfilePage":
        webpage["mainEntity"] = {"@type": "Organization", "name": "WhyVisa Team",
                                 "description": "Editorial team behind WhyVisa.com. "
                                                "No individual credentials or licences claimed."}
    if page_type == "CollectionPage":
        seen, items = set(), []
        for href, label in re.findall(r'<a[^>]+href="(/[^"#]+)"[^>]*>(.*?)</a>', body, re.S):
            label = re.sub(r"<[^>]+>", "", label).strip()
            if href in seen or href == url or not label:
                continue
            seen.add(href)
            items.append({"@type": "ListItem", "position": len(items) + 1,
                          "name": label[:90], "item": BASE + href})
            if len(items) >= 24:
                break
        if items:
            webpage["mainEntity"] = {"@type": "ItemList", "itemListElement": items}
    schema = list(schema or []) + [webpage]
    if url in ("/", "/about/"):
        schema.append(
            {"@context": "https://schema.org", "@type": "Organization",
             "@id": BASE + "/#organization",
             "name": "WhyVisa.com", "url": BASE + "/",
             "logo": BASE + "/android-chrome-512x512.png",
             "description": "Worldwide visa information platform: country-specific visa "
                            "requirements, categories, named routes and official resources."})
    if url == "/":
        schema.append(
            {"@context": "https://schema.org", "@type": "WebSite",
             "@id": BASE + "/#website", "name": "WhyVisa.com", "url": BASE + "/",
             "publisher": {"@id": BASE + "/#organization"},
             "potentialAction": {"@type": "SearchAction",
                                 "target": BASE + "/search/?q={search_term_string}",
                                 "query-input": "required name=search_term_string"}})
    crumb_html = ""
    if crumbs:
        parts_html = ['<a href="/">Home</a>'] + [
            f'<a href="{u}">{esc(t)}</a>' if u else esc(t) for t, u in crumbs]
        crumb_html = f'<nav class="crumbs wrap" aria-label="Breadcrumb">{" \u203a ".join(parts_html)}</nav>'
        items = [{"@type": "ListItem", "position": 1, "name": "Home", "item": BASE + "/"}]
        for i, (t, u) in enumerate(crumbs, 2):
            items.append({"@type": "ListItem", "position": i, "name": t,
                          "item": BASE + u if u else canonical})
        schema.append({"@context": "https://schema.org", "@type": "BreadcrumbList",
                       "itemListElement": items})
    schema_html = "".join(
        f'<script type="application/ld+json">{json.dumps(s)}</script>' for s in schema)
    doc = f"""<!DOCTYPE html>
<html lang="en"><head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="{robots}">
{"<link rel=\"canonical\" href=\"" + canonical + "\">" if canonical_tag else ""}
<meta name="theme-color" content="#0B1F3A">
<link rel="icon" href="/favicon.ico" sizes="16x16 32x32 48x48">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/favicon-32x32.png" sizes="32x32" type="image/png">
<link rel="icon" href="/favicon-16x16.png" sizes="16x16" type="image/png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png" sizes="180x180">
<link rel="manifest" href="/site.webmanifest">
<meta property="og:site_name" content="WhyVisa.com">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canonical}"><meta property="og:type" content="{og_type}">
<meta property="og:image" content="{BASE}{og_image}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}"><meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{BASE}{og_image}">
<link rel="stylesheet" href="/styles.css?v={CSS_V}">{schema_html}
</head><body>
<a class="skip-link" href="#main">Skip to main content</a>
{header(url)}
{crumb_html}
<main id="main">{body}</main>
{footer()}
<script src="/script.js?v={JS_V}" defer></script>
</body></html>"""
    doc = rewrite_urls(doc)
    # Unique alt text per page: repeated images get a contextual suffix.
    _seen = {}
    def _uniq_alt(m):
        alt = m.group(1)
        _seen[alt] = _seen.get(alt, 0) + 1
        if _seen[alt] == 1:
            return m.group(0)
        suffix = ["detail view", "another view", "close view", "wide view"][
            min(_seen[alt] - 2, 3)]
        return f'alt="{alt}, {suffix}"'
    doc = re.sub(r'alt="([^"]+)"', _uniq_alt, doc)
    # Minify inter-tag whitespace: faster pages, stays under deploy upload limit.
    doc = re.sub(r">\s+<", "><", doc)
    doc = re.sub(r"\s+", " ", doc)  # collapse whitespace: deploy upload limit
    doc = doc.replace(' loading="lazy" decoding="async"', ' loading="lazy"')
    out = ROOT / url.strip("/") / "index.html" if url != "/" else ROOT / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc, encoding="utf-8")
    pages.append((url, title))
    if index_type:
        search_index.append({"title": title.split(" | ")[0], "url": url,
                             "type": index_type, "keywords": keywords})
    return doc

def faq_block(faqs, heading=True):
    items = "".join(
        f'<div class="faq-item"><button class="faq-q" type="button" aria-expanded="false">'
        f'<span>{esc(q)}</span><span class="faq-icon" aria-hidden="true">+</span></button>'
        f'<div class="faq-a"><p>{a}</p></div></div>'
        for q, a in faqs)
    schema = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q,
         "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"<[^>]+>", "", a)}}
        for q, a in faqs]}
    return (f"<h2>Frequently asked questions</h2>{items}" if heading else items), schema

VERIFY = ("Fees, processing times and eligibility change and differ by nationality and "
          "application centre. WhyVisa.com does not publish a figure until it has been "
          "verified against the official immigration authority, always confirm the current "
          "amount and timeline on the official source before applying or paying anyone.")

# ---------- article cards / sections ----------
def article_card(a):
    place = "Global" if a.get("global") else BY_CODE[a["countries"][0]]["name"]
    code = "global" if a.get("global") else a["countries"][0]
    return (f'<article class="card article-card" data-country="{code}" '
            f'data-category="{esc(a.get("category",""))}" data-visa="{esc(a.get("related_visa",""))}" '
            f'data-topic="{esc((a.get("tags") or [""])[0] if isinstance(a.get("tags"), list) else a.get("tags",""))}" '
            f'data-date="{esc(a.get("published",""))}" data-title="{esc(a["title"].lower())}">'
            f'<img class="card-img article-thumb" src="{esc(a["image"])}" width="720" height="450" '
            f'alt="{esc(a.get("alt", a["title"]))}" loading="lazy" decoding="async">'
            f'<p class="article-meta">{esc(place)} · {esc(a.get("published",""))}</p>'
            f'<h3>{esc(a["title"])}</h3><p>{esc(a.get("excerpt","")[:110])}</p>'
            f'<a class="more" href="{a["url"]}">Read More →</a></article>')

def articles_for(country_code=None, visa_slug=None, category=None, exclude=None, limit=8):
    out = []
    for a in ARTICLES:
        if exclude and a["slug"] == exclude: continue
        if country_code and country_code not in a["countries"]: continue
        if visa_slug and a.get("related_visa") != visa_slug and a.get("category") != visa_slug: continue
        if category and a.get("category") != category and a.get("related_visa") != category: continue
        out.append(a)
    return out[:limit]

def article_section(title, arts, view_all):
    if not arts: return ""  # hide empty sections
    cards = "".join(article_card(a) for a in arts)
    return (f'<h2>{esc(title)}</h2><div class="article-grid">{cards}</div>'
            f'<p><a class="btn" href="{view_all}">View All Articles</a></p>')

def md_to_html(md):
    """Small Markdown subset: ##/### headings (with ids), lists, paragraphs,
    **bold**, [text](url). Returns (html, [(level, text, id)])."""
    out, toc, para, items, table = [], [], [], [], []
    def inline(t):
        t = esc(t)
        t = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', t)
        return re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    def flush():
        if para: out.append(f"<p>{inline(' '.join(para))}</p>"); para.clear()
        if items:
            out.append("<ul>" + "".join(f"<li>{inline(i)}</li>" for i in items) + "</ul>")
            items.clear()
        if table:
            rows = [[c.strip() for c in r.strip().strip("|").split("|")] for r in table]
            head, body_rows = rows[0], [r for r in rows[1:]
                                        if not all(set(c) <= set("-: ") for c in r)]
            out.append('<div class="table-wrap"><table><thead><tr>'
                       + "".join(f'<th scope="col">{inline(c)}</th>' for c in head)
                       + "</tr></thead><tbody>"
                       + "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>"
                                 for r in body_rows)
                       + "</tbody></table></div>")
            table.clear()
    for line in md.splitlines():
        line = line.rstrip()
        m = re.match(r"^(#{2,3})\s+(.*)$", line)
        if m:
            flush(); level, text = len(m.group(1)), m.group(2).strip()
            hid = slugify(text); toc.append((level, text, hid))
            out.append(f'<h{level} id="{hid}">{inline(text)}</h{level}>')
        elif line.strip().startswith("|") and line.strip().endswith("|"):
            if para or items: flush()
            table.append(line.strip())
        elif line.startswith("- "):
            if para: flush()
            items.append(line[2:])
        elif line.strip():
            if items or table: flush()
            para.append(line.strip())
        else:
            flush()
    flush()
    return "\n".join(out), toc

# ---------- homepage ----------
def build_home():
    total_entries = sum(len(c[5]) for c in data.CATEGORIES)
    nat_opts = "".join(f'<option value="{c["code"]}">{esc(c["name"])}</option>'
                       for c in COUNTRIES)
    purpose_opts = "".join(
        f'<option value="{data.CATEGORY_VISA_SLUGS[c[1]]}">{esc(c[2])}</option>'
        for c in data.CATEGORIES)
    combo_keys = ",".join(f"{code}:{v}" for code, v in sorted(COMBOS))
    popular = "".join(
        f'<article class="card"><img class="card-img" src="{country_img(BY_NAME[n]["slug"])}" '
        f'width="720" height="450" alt="{esc(n)} landmark and cityscape" loading="lazy" decoding="async">'
        f'<div class="flag"><img src="/assets/images/flags/{BY_NAME[n]["iso"].lower()}.png" '
        f'width="112" height="112" alt="Flag of {esc(n)}" loading="lazy" decoding="async"></div>'
        f'<h3>{esc(n)}</h3><p>{esc(BY_NAME[n]["region"])}, visa categories'
        + (f' and {len(data.NAMED_ROUTES[n])} named routes in our catalogue.' if n in data.NAMED_ROUTES else '.')
        + f'</p><a class="more" href="/countries/{BY_NAME[n]["slug"]}/">Explore Visas →</a></article>'
        for n in data.POPULAR_COUNTRIES)
    cat_cards = "".join(
        f'<article class="card"><img class="card-img" src="{topic_img(c[1])[0]}" width="720" height="450" '
        f'alt="{esc(topic_img(c[1])[1])} for {esc(c[2].lower())} visas" loading="lazy" decoding="async">'
        f'<h3>{esc(c[2])}</h3>'
        f'<p>{esc(c[4])}</p><span class="pill">{len(c[5])} catalogue entries</span>'
        f'<p><a class="more" href="/visa-types/{c[1]}/">Explore category →</a></p></article>'
        for c in data.CATEGORIES[:10])
    directory = "".join(
        f'<article class="card" data-region="{esc(c["region"])}">'
        f'<img class="card-img" src="{country_img(c["slug"])}" width="720" height="450" '
        f'alt="{esc(c["name"])} destination photo for visa information" loading="lazy" decoding="async">'
        f'<div class="flag"><img src="/assets/images/flags/{c["iso"].lower()}.png" '
        f'width="112" height="112" alt="Flag of {esc(c["name"])}" loading="lazy"></div>'
        f'<h3>{esc(c["name"])}</h3><p>{esc(c["region"])}</p>'
        f'<a class="more" href="/countries/{c["slug"]}/">Visa information →</a></article>'
        for c in COUNTRIES)
    filters = '<button class="active" data-filter="All">All regions</button>' + "".join(
        f'<button data-filter="{esc(r)}">{esc(r)}</button>' for r, _ in data.REGIONS)
    guides = "".join(f'<a href="/guides/{slugify(g)}/">{esc(g)}</a>' for g in data.GUIDES[:8])
    marquee = "".join(
        f'<a class="marquee-item" href="/countries/{BY_NAME[n]["slug"]}/">'
        f'<img src="/assets/images/flags/{BY_NAME[n]["iso"].lower()}.png" width="56" height="56" '
        f'alt="Flag of {esc(n)}" loading="lazy" decoding="async">{esc(n)} visas</a>'
        for n in data.POPULAR_COUNTRIES)
    faqs = [
        ("Is there one worldwide list of every visa?",
         "No. Each country has its own immigration laws, visa subclasses and named routes, and "
         "categories vary between states. WhyVisa.com therefore keeps three databases: purpose "
         "categories, country-specific official routes, and visa formats/permits."),
        ("Does every visa type exist in every country?",
         "No, and we never claim it does. A purpose category (for example Work) may contain "
         "several different legal routes in one country and none with that name in another. "
         "Country pages only name routes catalogued for that country."),
        ("Where do fees and processing times come from?",
         "Only from official government immigration authorities, verified before publication. "
         "Until a figure is verified, the page says so and links you to the official source "
         "instead of guessing."),
        ("Can WhyVisa.com guarantee my visa will be approved?",
         "No one can guarantee approval. We provide general information to help you understand "
         "requirements and prepare; decisions are made solely by the destination country's "
         "immigration authority. This is not personalised legal advice."),
        ("What is the difference between a visa, an eVisa and an ETA?",
         "A visa is permission to travel for a stated purpose; an eVisa is that permission issued "
         "electronically; an ETA/eTA is a travel authorisation, usually for visa-exempt "
         "travellers. See <a href=\"/visa-types/\">Visa Types</a> for formats and permits."),
        ("What documents are generally needed for a visa application?",
         "Requirements differ by country and route, but applications commonly ask for a valid "
         "passport, a completed application form, photographs, evidence of the purpose of travel, "
         "and supporting documents such as finances, employment or study records where relevant. "
         "Always follow the exact document list on the official authority website for your route."),
        ("What can I do if my visa application is refused?",
         "Read the refusal notice carefully first, as it usually explains the reasons and whether "
         "an appeal, administrative review or fresh application is available. Options and deadlines "
         "vary by country, so check the official guidance in the notice before applying again, and "
         "address the stated reasons with evidence rather than resubmitting the same application."),
        ("What is the difference between visa validity and length of stay?",
         "Validity is the period during which you may enter the country, while length of stay is "
         "how long you may remain after each entry. A visa can be valid for entry over a long "
         "period yet allow only a shorter stay each time, so check both on your visa and entry "
         "stamp or official record."),
        ("Should I apply early, and how early is too early?",
         "Apply as early as the destination allows for your route, because appointment availability "
         "and processing can vary. Some countries only accept applications within a set window "
         "before travel, so confirm the earliest application date on the official source and avoid "
         "booking non-refundable travel before a decision where possible."),
        ("How do I check the official requirements for my nationality?",
         "Start from the destination country page here, then confirm on the official immigration "
         "authority website linked from it. Requirements depend on your nationality, residence, "
         "purpose and travel history, so use the official eligibility checker or guidance for your "
         "exact situation before applying."),
        ("Does holding a visa guarantee entry to the country?",
         "No. A visa generally allows you to travel to the border and request entry, but the final "
         "decision is made by the border or immigration officer on arrival. Carry the documents "
         "that support your purpose of travel and be ready to explain your plans honestly."),
    ]
    faq_html, faq_schema = faq_block(faqs, heading=False)
    body = f"""
<section class="hero">
<img class="hero-bg" src="/assets/images/hero.webp" srcset="/assets/images/hero-960.webp 960w, /assets/images/hero.webp 1400w" sizes="100vw" width="1400" height="788" alt="Travellers walking through a bright international airport departure terminal" fetchpriority="high" decoding="async">
<div class="hero-shade" aria-hidden="true"></div>
<svg class="route-lines" viewBox="0 0 1200 420" preserveAspectRatio="none" aria-hidden="true"><path d="M-20 340 C 260 120, 520 380, 780 170 S 1120 90, 1240 150"/><path d="M-20 390 C 320 220, 620 420, 900 240 S 1140 170, 1240 210"/></svg>
<div class="wrap">
<p class="eyebrow">Worldwide visa information platform</p>
<h1>Find the Right Visa for Your Next Destination</h1>
<p class="lead">Explore visa requirements, eligibility criteria, application processes, fees and
immigration information for countries worldwide, organised by destination and purpose, with
official government references.</p>
<div class="search-card"><form id="heroSearch" data-combos="{combo_keys}">
<div class="search-grid">
<div><label for="nationality">Select Your Nationality</label>
<select id="nationality"><option value="">Any nationality</option>{nat_opts}<option value="other">Other</option></select></div>
<div><label for="destCountry">Select Destination Country</label>
<select id="destCountry"><option value="">Choose a country…</option>{nat_opts}</select></div>
<div><label for="purpose">Select Visa Purpose</label>
<select id="purpose"><option value="">Any purpose</option>{purpose_opts}</select></div>
<button class="btn primary" type="submit">Find Visa Requirements</button>
</div></form></div>
<div class="hero-stats">
<div><b data-count="{len(COUNTRIES)}">{len(COUNTRIES)}</b><span>countries covered</span></div>
<div><b data-count="{len(data.CATEGORIES)}">{len(data.CATEGORIES)}</b><span>visa purpose categories</span></div>
<div><b data-count="{total_entries + len(data.FORMATS) + len(data.PERMITS)}">{total_entries + len(data.FORMATS) + len(data.PERMITS)}</b><span>catalogue entries</span></div>
<div><b data-count="{sum(len(v) for v in data.NAMED_ROUTES.values())}">{sum(len(v) for v in data.NAMED_ROUTES.values())}</b><span>named country routes</span></div>
</div></div></section>

<div class="marquee" aria-label="Popular destinations"><div class="marquee-track" id="marqueeTrack">{marquee}</div></div>
<section class="section"><div class="wrap">
<p class="eyebrow">Start with a destination</p><h2>Popular Countries</h2>
<figure class="section-media"><img src="/assets/images/countries.webp" srcset="/assets/images/countries-720.webp 720w, /assets/images/countries.webp 1200w" sizes="(max-width: 820px) 92vw, 1100px" width="1200" height="675" alt="Airport departure board listing international flights to visa destinations" loading="lazy" decoding="async"></figure>
<div class="cards">{popular}</div>
<p><a class="btn" href="/countries/">View all {len(COUNTRIES)} countries</a></p>
</div></section>

<section class="section alt"><div class="wrap">
<p class="eyebrow">Start with a purpose</p><h2>Explore Visa Categories</h2>
<figure class="section-media"><img src="/assets/images/categories.webp" srcset="/assets/images/categories-720.webp 720w, /assets/images/categories.webp 1200w" sizes="(max-width: 820px) 92vw, 1100px" width="1200" height="675" alt="Assorted national passports from different countries" loading="lazy" decoding="async"></figure>
<div class="cards">{cat_cards}</div>
<p><a class="btn" href="/visa-types/">View all {len(data.CATEGORIES)} categories (A-T)</a></p>
</div></section>

<section class="section"><div class="wrap">
<p class="eyebrow">Simple process</p><h2>How It Works</h2>
<div class="steps">
<div class="step"><h3>Select Your Destination</h3><p>Choose from {len(COUNTRIES)} country pages organised by region.</p></div>
<div class="step"><h3>Choose Your Visa Type</h3><p>Pick a purpose category, then the country's actual named route.</p></div>
<div class="step"><h3>Check Requirements</h3><p>Eligibility and conditions, verified against official sources.</p></div>
<div class="step"><h3>Prepare Your Documents</h3><p>Use the document checklists to assemble a complete application.</p></div>
<div class="step"><h3>Follow the Application Process</h3><p>Apply through the official channel for that country and route.</p></div>
</div></div></section>

<section class="section alt"><div class="wrap">
<p class="eyebrow">Accuracy first</p><h2>Latest Visa Updates: Our Verification Policy</h2>
<div class="note blue"><p><strong>We do not publish invented news.</strong> Visa rules change
often, so an update only appears here after it is checked against the destination country's
official immigration authority, with the country, visa category, publication date and
last-verified date shown. Until an update is verified, use the official links on each
<a href="/countries/">country page</a> and read our
<a href="/editorial-policy/">Editorial Policy</a>.</p></div>
<p><a class="btn" href="/resources/latest-visa-updates/">How updates are verified</a>
<a class="btn" href="/resources/immigration-news/">Immigration news policy</a></p>
</div></section>

<section class="section"><div class="wrap">
<p class="eyebrow">Learn before you apply</p><h2>Popular Visa Guides</h2>
<figure class="section-media"><img src="/assets/images/guides.webp" srcset="/assets/images/guides-720.webp 720w, /assets/images/guides.webp 1200w" sizes="(max-width: 820px) 92vw, 1100px" width="1200" height="675" alt="A real travel visa sticker inside a passport for application guidance" loading="lazy" decoding="async"></figure>
<div class="link-grid">{guides}</div>
<p><a class="btn" href="/guides/">All {len(data.GUIDES)} guides</a></p>
</div></section>

<section class="section alt"><div class="wrap">
<p class="eyebrow">Country directory</p><h2>Country-Wise Visa Information</h2>
<div class="filters">{filters}</div>
<div class="cards">{directory}</div>
</div></section>

<section class="section"><div class="wrap">
<p class="eyebrow">Why WhyVisa.com</p><h2>Why Use Our Platform?</h2>
<div class="cards">
<article class="card"><h3>Country-Specific Information</h3><p>Routes are named per country, never assumed to exist everywhere.</p></article>
<article class="card"><h3>Official Government References</h3><p>Primary sources are official immigration authorities, linked directly.</p></article>
<article class="card"><h3>Clearly Explained Requirements</h3><p>Eligibility, documents and process in plain language.</p></article>
<article class="card"><h3>Updated Immigration Information</h3><p>Last-verified dates and a corrections policy on every topic.</p></article>
<article class="card"><h3>Easy Visa Search</h3><p>Nationality, destination and purpose in one search.</p></article>
<article class="card"><h3>Comprehensive Visa Guides</h3><p>{total_entries} purpose entries across {len(data.CATEGORIES)} categories, plus formats and permits.</p></article>
</div></div></section>

<section class="section"><div class="wrap">
<p class="eyebrow">Latest articles</p>
{article_section("Latest Visa Articles", [a for a in ARTICLES if str(a.get("featured")).lower() != "true"][:4], "/articles/")}
</div></section>

<section class="section alt"><div class="wrap">
<p class="eyebrow">Editors picks</p>
{article_section("Featured Articles", [a for a in ARTICLES if str(a.get("featured")).lower() == "true"][:4], "/articles/")}
<h2>Country Guides and Resources</h2>
<div class="link-grid"><a href="/resources/country-guides/">Country Guides</a>
<a href="/resources/document-checklists/">Document Checklists</a>
<a href="/resources/visa-comparison/">Visa Comparison</a>
<a href="/resources/visa-glossary/">Visa Glossary</a>
<a href="/visa-news/">Visa News</a>
<a href="/immigration-updates/">Immigration Updates</a></div>
<div class="cta-band"><h2>Visa Updates, Verified First</h2>
<p>News and immigration updates appear only after checking official authorities.
No invented announcements, ever.</p>
<a class="btn gold" href="/visa-news/">Visa News</a>
<a class="btn" href="/articles/">Latest Articles</a></div>
</div></section>

<section class="section alt"><div class="wrap">
<p class="eyebrow">Questions and contact</p><h2>Frequently Asked Questions</h2>
<div class="faq-contact-grid">
<div class="contact-card">
<h3>Contact Us</h3>
<p>Prepare an enquiry, correction or partnership message. Submitting creates a
reference and a ready-to-copy message. Nothing is sent by this website.</p>
<form id="contactForm" novalidate>
<div><label for="cfName">Your name</label>
<input id="cfName" name="name" type="text" autocomplete="name" required></div>
<div><label for="cfEmail">Your email</label>
<input id="cfEmail" name="email" type="email" autocomplete="email" required></div>
<div><label for="cfSubject">Subject / topic</label>
<input id="cfSubject" name="subject" type="text" required></div>
<div><label for="cfMessage">Message</label>
<textarea id="cfMessage" name="message" rows="5" required></textarea></div>
<p class="form-error" id="cfError" role="alert" hidden></p>
<button class="btn primary" type="submit">Prepare My Enquiry</button>
<p class="form-note" id="cfNote">General information only, not legal advice.
Approval can never be guaranteed.</p>
<div class="form-success" id="cfSuccess" hidden>
<p><strong>Your enquiry is ready.</strong> Reference: <span id="cfRef"></span></p>
<p>This website does not send messages directly and does not publish a direct
email address. Copy your enquiry and paste it into your preferred channel to reach us.</p>
<button class="btn primary" type="button" id="cfCopy">Copy Enquiry</button>
<p class="form-note" id="cfCopyNote" role="status"></p>
</div>
</form></div>
<div class="faq-list">{faq_html}</div>
</div></div></section>

<section class="section"><div class="wrap"><div class="cta-band">
<h2>Planning Your Next International Journey?</h2>
<p>Explore visa information and understand the requirements before applying.</p>
<a class="btn gold" href="/visa-types/">Explore Visa Options</a>
<a class="btn" href="/countries/">Browse Countries</a>
</div></div></section>"""
    schema = [{"@context": "https://schema.org", "@type": "WebSite", "name": "WhyVisa.com",
               "url": BASE + "/",
               "potentialAction": {"@type": "SearchAction",
                                   "target": BASE + "/search/?q={query}",
                                   "query-input": "required name=query"}},
              faq_schema]
    page("/", "WhyVisa.com: Find the Right Visa for Your Next Destination",
         "Worldwide visa information: country-specific requirements, eligibility, application "
         "processes and official government resources for 47 countries and 20 visa categories.",
         body, schema=schema, index_type="Homepage", keywords="visa countries categories")

def country_purpose_html(c):
    """Tourist/student/work/business/family/immigration sections per country.
    Links to the combo page only where catalogued routes support it;
    otherwise to the visa category page with an official-check note."""
    name, code = c["name"], c["code"]
    purposes = [("Tourist and visitor", "tourist-visa",
                 "Holidays, sightseeing and short visits."),
                ("Student and education", "student-visa",
                 "School, college, university and exchange study."),
                ("Work and employment", "work-visa",
                 "Jobs, skilled work and employer sponsorship."),
                ("Business and investment", "business-visa",
                 "Meetings, trade, founders and investors."),
                ("Family and relationships", "family-visa",
                 "Spouses, partners, children, parents and reunion."),
                ("Immigration and settlement", "permanent-residence-visa",
                 "Long-term residence and settlement pathways.")]
    cards = ""
    for label, vslug, blurb in purposes:
        combo = COMBOS.get((code, vslug))
        if combo:
            routes = ", ".join(combo["routes"])
            cards += (f'<article class="card"><h3>{esc(name)} {esc(label)}</h3>'
                      f'<p>{esc(blurb)} Catalogued named routes: {esc(routes)}.</p>'
                      f'<a class="more" href="/{code}/{vslug}/">Explore →</a></article>')
        else:
            cards += (f'<article class="card"><h3>{esc(name)} {esc(label)}</h3>'
                      f'<p>{esc(blurb)} No named route is catalogued for {esc(name)} in this '
                      f'purpose yet, check the official authority before assuming a route '
                      f'exists.</p><a class="more" href="/visas/{vslug}/">'
                      f'{esc(VISA_BY_SLUG[vslug][1])} guide →</a></article>')
    return (f'<h2 id="visas-by-purpose">{esc(name)} visas by purpose</h2>'
            f"<p>Tourist, student, work, business, family and immigration information for "
            f"{esc(name)}, linked to a country-specific page only where catalogued named "
            f"routes support it.</p>"
            f'<div class="cards">{cards}</div>'
            f'<p><a class="btn" href="/countries/{code}/visas/">All {esc(name)} visa options</a></p>')

# ---------- countries ----------
def build_countries():
    cards = "".join(
        f'<article class="card" data-region="{esc(c["region"])}">'
        f'<img class="card-img" src="{country_img(c["slug"])}" width="720" height="450" '
        f'alt="{esc(c["name"])} landmark and cityscape" loading="lazy" decoding="async">'
        f'<div class="flag"><img src="/assets/images/flags/{c["iso"].lower()}.png" '
        f'width="112" height="112" alt="Flag of {esc(c["name"])}" loading="lazy" decoding="async"></div>'
        f'<h3>{esc(c["name"])}</h3><p>{esc(c["region"])}'
        + (f' · {len(data.NAMED_ROUTES[c["name"]])} named routes catalogued' if c["name"] in data.NAMED_ROUTES else "")
        + f'</p><a class="more" href="/countries/{c["slug"]}/">Explore Visas →</a></article>'
        for c in COUNTRIES)
    filters = '<button class="active" data-filter="All">All regions</button>' + "".join(
        f'<button data-filter="{esc(r)}">{esc(r)} ({len(items)})</button>' for r, items in data.REGIONS)
    body = f"""<section class="section"><div class="wrap">
<p class="eyebrow">Country directory</p><h1>Visa Information by Country</h1>
<p class="lead">{len(COUNTRIES)} countries organised by region. Each country page lists the visa
purpose categories to explore and, where catalogued, that country's actual named routes.
Availability is never assumed: only routes named for a country are presented as its routes.</p>
<div class="filters">{filters}</div><h2>All {len(COUNTRIES)} Countries</h2><div class="cards">{cards}</div>
</div></section>"""
    page("/countries/", "Countries: Visa Information by Destination | WhyVisa.com",
         f"Browse visa information for {len(COUNTRIES)} countries by region on WhyVisa.com.",
         body, crumbs=[("Countries", None)], index_type="Directory", keywords="countries directory")

    for c in COUNTRIES:
        name, slug = c["name"], c["slug"]
        routes = data.NAMED_ROUTES.get(name, [])
        official = data.OFFICIAL_LINKS.get(name)
        cat_links = "".join(
            f'<a href="/visa-types/{cat[1]}/">{cat[3]} {esc(cat[2])}</a>' for cat in data.CATEGORIES)
        if routes:
            route_cards = "".join(
                f'<article class="card"><h3>{esc(name)} {esc(r)}</h3>'
                f'<p>Named route catalogued for {esc(name)}. Eligibility, fees and processing '
                f'must be verified on the official authority before applying.</p>'
                f'<a class="more" href="/countries/{slug}/{slugify(r)}/">Route guide →</a></article>'
                for r in routes)
            routes_html = (f"<h2>Named visa routes catalogued for {esc(name)}</h2>"
                           f"<p>These are actual route names recorded for {esc(name)} in our "
                           f"country-specific database. The list is a catalogue, not a guarantee "
                           f"that a route is open today, verify current status officially.</p>"
                           f'<div class="cards">{route_cards}</div>')
        else:
            routes_html = (f"<h2>Named visa routes for {esc(name)}</h2>"
                           f'<div class="note"><p>No country-specific named routes are catalogued '
                           f"for {esc(name)} yet. Rather than invent route names, we point you to "
                           f"{esc(name)}'s official immigration authority / nearest embassy or "
                           f"consulate for the current official list. Purpose categories below "
                           f"help you frame what to ask for.</p></div>")
        official_html = (f'<p>Official source: <a href="{official[1]}" rel="noopener" '
                         f'target="_blank">{esc(official[0])} ↗</a></p>' if official else
                         f"<p>Official source: use {esc(name)}'s government immigration website "
                         f"or nearest embassy/consulate. We only publish official URLs we have "
                         f"verified, so no link is guessed here.</p>")
        faqs = [
            (f"Which visa do I need for {name}?",
             "It depends on your nationality and purpose (tourism, work, study, family, business "
             "and so on). Start with the purpose categories on this page, then confirm the exact "
             f"route and whether you need a visa at all with {esc(name)}'s official authority."),
            (f"How much is the {name} visa fee?",
             VERIFY),
            (f"How long does a {name} visa take?",
             "Processing times vary by route, nationality, season and application centre, and "
             "change without much notice. " + VERIFY),
            (f"Can WhyVisa.com apply for my {name} visa?",
             "WhyVisa.com is an information platform. Applications are submitted through the "
             "official channel for the route; we help you understand requirements first. "
             "General information only, not legal advice, and approval can never be guaranteed."),
        ]
        faq_html, faq_schema = faq_block(faqs)
        body = f"""<section class="section"><div class="wrap">
<div class="country-hero">
<img src="{country_img(slug)}" width="720" height="360" alt="{esc(name)} landmark and cityscape" fetchpriority="high" decoding="async">
<div class="country-hero-shade" aria-hidden="true"></div>
<div class="country-hero-text">
<p class="eyebrow">{esc(c["region"])}</p>
<h1>{esc(name)} Visa Information</h1>
<p class="lead">Visa categories, named routes, requirements and official resources for
travelling to, working, studying or settling in {esc(name)}.</p>
</div></div>
{official_html}
<h2>Explore visa purpose categories</h2>
<p>These are the {len(data.CATEGORIES)} worldwide purpose categories. A category existing in our
catalogue does <strong>not</strong> mean {esc(name)} offers a route with that name, check the
named routes below and the official authority.</p>
<div class="link-grid">{cat_links}</div>
{routes_html}
<h2>{esc(name)} visa requirements</h2>
<p>Requirements depend on the exact route and your nationality: purpose of travel, passport
validity, funds, ties to your home country, sponsorship or enrolment where relevant, and health
or character checks for longer stays. Route pages and our
<a href="/guides/visa-requirements/">Visa Requirements guide</a> explain how to check each item
against the official list for your route.</p>
<h2>Required documents</h2>
<p>Typical document groups include a valid passport, application form, photographs, proof of
funds, travel itinerary or invitation, and route-specific evidence (employment, enrolment,
relationship or investment documents). The authoritative checklist is the official one for your
route, see <a href="/resources/document-checklists/">Document Checklists</a> and
<a href="/guides/required-documents/">Required Documents</a>.</p>
<h2>Application process</h2>
<ol><li>Confirm whether your nationality needs a visa for your purpose.</li>
<li>Identify the exact named route on the official authority website.</li>
<li>Prepare documents against the official checklist.</li>
<li>Apply through the official channel (online portal, embassy/consulate or authorised centre).</li>
<li>Attend biometrics/interview if required, then track the decision officially.</li></ol>
<p>See the <a href="/guides/visa-application-process/">Visa Application Process guide</a>.</p>
<h2>Visa fees and processing times</h2>
{fees_times_html(name)}
{country_purpose_html(c)}
<h2>{esc(name)} eligibility overview</h2>
<p>Eligibility is route-specific: nationality, purpose, sponsorship, funds,
qualifications, health and character where they apply. Confirm the official
criteria for your exact route before applying.</p>
<h2>{esc(name)} visa validity and conditions</h2>
<p>Validity, entry type, work or study rights, extension and dependant rules are
set by the route. A visa does not guarantee entry; the border officer decides
admission. Verify conditions on the official source: {official_link_html(name)}.</p>
<h2>Common {esc(name)} rejection reasons</h2>
<p>Incomplete evidence, unclear purpose, insufficient funds or ties, and
inconsistencies are common themes. Refusal and review rights come from the
official authority.</p>
<h2>Tips for {esc(name)} applicants</h2>
<ul><li>Use only the official checklist for your exact route.</li>
<li>Confirm the official fee before paying any third party.</li>
<li>Keep dates and history consistent across documents.</li></ul>
<h2>Official {esc(name)} sources</h2>
<p>{official_link_html(name)}. Last reviewed by WhyVisa: {data.LAST_REVIEWED}.
Changeable information must be confirmed on the official source.</p>
<h2>Related countries</h2>
<div class="link-grid">{''.join(f'<a href="/countries/{o["code"]}/">{esc(o["name"])}</a>' for o in COUNTRIES if o["region"] == c["region"] and o["code"] != c["code"])}</div>
<p><a class="btn primary" href="/countries/{c['code']}/visas/">All {esc(name)} Visa Options</a>
<a class="btn" href="{f"/articles/country/{c['code']}/" if articles_for(country_code=c['code']) else '/articles/'}">{esc(name)} Articles</a></p>
<h2>Latest {esc(name)} updates</h2>
<p>Updates are published only after checking the official immigration authority, with
publication and last-reviewed dates shown. Official source: {official_link_html(name)}.
Last reviewed by WhyVisa: {data.LAST_REVIEWED}.</p>
{article_section(f"Latest {name} Articles", articles_for(country_code=c["code"]),
                 f"/articles/country/{c['code']}/")}
<h2>Related guides</h2>
<div class="link-grid">
<a href="/guides/visa-interview-preparation/">Visa Interview Preparation</a>
<a href="/guides/visa-rejection-reasons/">Visa Rejection Reasons</a>
<a href="/guides/visa-extension/">Visa Extension</a>
<a href="/guides/travel-insurance-guide/">Travel Insurance Guide</a>
</div>
{faq_html}
</div></section>"""
        page(f"/countries/{c['code']}/", f"{name} Visa Information: Requirements and Routes | WhyVisa.com",
             f"{name} visa information: purpose categories, named routes, requirements, documents, "
             f"application process and official government resources.",
             body, crumbs=[("Countries", "/countries/"), (name, None)], schema=[faq_schema],
             index_type="Country", keywords=f"{name} {c['region']} visa {c['code']}",
             og_image=country_img(slug))
        for r in routes:
            build_route(c, r)

def build_route(c, route):
    name, slug = c["name"], c["slug"]
    official = data.OFFICIAL_LINKS.get(name)
    official_html = (f'<a href="{official[1]}" rel="noopener" target="_blank">{esc(official[0])} ↗</a>'
                     if official else f"{esc(name)}'s official immigration authority")
    sections = [
        ("Visa overview",
         f"The {esc(route)} is a named route catalogued for {esc(name)} in our country-specific "
         f"database. Route names, subclasses and rules are set by {esc(name)}'s immigration "
         f"authority and can change; this page organises what to verify rather than restating "
         f"unverified rules."),
        ("Who can apply?",
         "Eligibility is defined by the official route rules (nationality, purpose, sponsorship, "
         "qualifications, funds and other criteria where they apply). Check the current criteria "
         f"on {official_html} before assuming you qualify."),
        ("Eligibility, qualification, financial & sponsorship requirements",
         "These requirements are route-specific and are not published here until verified against "
         f"the official source. Use {official_html} for the authoritative list, and our "
         '<a href="/guides/visa-requirements/">Visa Requirements guide</a> for how to work '
         "through it."),
        ("Required documents",
         "Prepare documents only against the official checklist for this route. General document "
         'groups are explained in <a href="/guides/required-documents/">Required Documents</a> '
         'and <a href="/resources/document-checklists/">Document Checklists</a>.'),
        ("Application process",
         'Follow the official channel for this route. The general sequence is explained in the '
         '<a href="/guides/visa-application-process/">Visa Application Process guide</a>.'),
        ("Application fees", VERIFY),
        ("Processing time", VERIFY),
        ("Visa validity, extension & dependants",
         "Validity period, extension options and dependant rules are set by the route rules and "
         f"must be confirmed on {official_html}. See also "
         '<a href="/guides/visa-extension/">Visa Extension</a> and '
         '<a href="/guides/visa-renewal/">Visa Renewal</a>.'),
        ("Common rejection reasons",
         'Incomplete evidence, unclear purpose, insufficient funds or ties, and inconsistencies '
         'are common themes worldwide, see <a href="/guides/visa-rejection-reasons/">Visa '
         'Rejection Reasons</a>. A refusal decision and any appeal/review rights come from the '
         "official authority."),
    ]
    body_sections = "".join(f"<h2>{esc(t)}</h2><p>{b}</p>" for t, b in sections)
    faqs = [
        (f"Is the {name} {route} route open now?",
         "Route status changes. Verify that the route is currently open, and who may apply, on "
         f"the official source: {official_html}."),
        (f"What does the {name} {route} cost and how long does it take?", VERIFY),
        ("Can approval be guaranteed?",
         "No. Decisions rest solely with the immigration authority. WhyVisa.com provides general "
         "information only, not personalised legal advice."),
    ]
    faq_html, faq_schema = faq_block(faqs)
    body = f"""<section class="section"><div class="wrap">
<p class="eyebrow">{esc(name)} · Named route</p>
<h1>{esc(name)} {esc(route)} Visa</h1>
<p class="lead">What the {esc(route)} route is, who it is for, and exactly what to verify on
{esc(name)}'s official immigration authority before applying.</p>
<div class="note blue"><p><strong>Last verified:</strong> catalogue entry, current rules, fees
and processing times pending official verification. Official source: {official_html}.</p></div>
{body_sections}
<p><a class="btn" href="/{c['code']}/">← All {esc(name)} visa information</a>
<a class="btn" href="/visas/">Browse visa categories</a></p>
{fees_times_html(name)}
{article_section(f"Latest {name} Articles", articles_for(country_code=c["code"]),
                 f"/articles/country/{c['code']}/")}
{faq_html}
</div></section>"""
    page(f"/countries/{c['code']}/{slugify(route)}/",
         f"{name} {route} Visa: Guide and Official Source | WhyVisa.com",
         f"{name} {route}: overview, eligibility checks, documents, process and official source. "
         f"Fees and times verified only against the official authority.",
         body, crumbs=[("Countries", "/countries/"), (name, f"/countries/{c['code']}/"), (route, None)],
         schema=[faq_schema], index_type="Named route", keywords=f"{name} {route} visa")

# ---------- visa types ----------
def entry_blurb(entry, cat):
    return (f"{esc(entry)} sits in the {esc(cat[2])} purpose category. The exact name, "
            f"availability and rules differ by country, some countries run several routes for "
            f"this purpose, others none with this name. Start from your destination's "
            f'<a href="/countries/">country page</a> and its official immigration authority.')

def build_visa_types():
    total = sum(len(c[5]) for c in data.CATEGORIES)
    cards = "".join(
        f'<article class="card">'
        f'<h3>{c[0]}. {esc(c[2])}</h3><p>{esc(c[4])}</p>'
        f'<span class="pill">{len(c[5])} entries</span>'
        f'<p><a class="more" href="/visa-types/{c[1]}/">View category →</a></p></article>'
        for c in data.CATEGORIES)
    formats = "".join(f'<article class="card entry" id="{slugify(f)}"><h3>{esc(f)}</h3>'
                      f"<p>A visa format or travel authorisation, how permission is issued or "
                      f"granted, not a travel purpose. Availability depends on destination and "
                      f"nationality.</p></article>" for f in data.FORMATS)
    permits = "".join(f'<article class="card entry" id="{slugify(f)}"><h3>{esc(f)}</h3>'
                      f"<p>An immigration permit or service connected to residence, work, study "
                      f"or status. Rules are set by each country's immigration authority.</p></article>"
                      for f in data.PERMITS)
    body = f"""<section class="section"><div class="wrap">
<p class="eyebrow">Master catalogue</p><h1>Visa Types: Complete Worldwide Catalogue</h1>
<p class="lead">There is no single official worldwide list of every visa: each country has its own
immigration laws, subclasses and named routes. This catalogue therefore has three databases:
{len(data.CATEGORIES)} purpose categories ({total} entries), country-specific named routes, and
visa formats/permits ({len(data.FORMATS) + len(data.PERMITS)} entries). Entries overlap and many
exist only in particular countries; never treat them as universally available.</p>
<h2>Database 1: Visa purpose categories (A-T)</h2>
<div class="cards">{cards}</div>
<h2>Database 2: Country-specific named routes</h2>
<p>{sum(len(v) for v in data.NAMED_ROUTES.values())} named routes are catalogued across
{len(data.NAMED_ROUTES)} countries. Browse them from each
<a href="/countries/">country page</a>, for example the
<a href="/countries/united-kingdom/">United Kingdom</a>,
<a href="/countries/united-states/">United States</a>,
<a href="/countries/canada/">Canada</a> and <a href="/countries/australia/">Australia</a>.</p>
<h2>Database 3a: Visa formats & travel authorisations</h2>
<div class="entry-list">{formats}</div>
<h2>Database 3b: Immigration permits & services</h2>
<div class="entry-list">{permits}</div>
</div></section>"""
    page("/visa-types/", "Visa Types: Complete Worldwide Visa Catalogue | WhyVisa.com",
         f"All {len(data.CATEGORIES)} visa purpose categories (A-T), {total} entries, plus visa "
         f"formats, travel authorisations, permits and country-specific named routes.",
         body, crumbs=[("Visa Types", None)], index_type="Catalogue",
         keywords="visa types catalogue categories formats permits")
    for f in data.FORMATS + data.PERMITS:
        search_index.append({"title": f, "url": f"/visa-types/#{slugify(f)}",
                             "type": "Format / permit", "keywords": f})

    for cat in data.CATEGORIES[:10]:
        build_explore_category(cat)
    for v in data.VISA_PAGES:
        build_visa_page(v)
        cat = CAT[v[2]]
        for e in cat[5]:
            if data.CATEGORY_VISA_SLUGS[cat[1]] == v[0]:
                search_index.append({"title": e, "url": f"/visas/{v[0]}/#{slugify(e)}",
                                     "type": f"Category {cat[0]}, {cat[2]}", "keywords": e})

# ---------- guides / immigration / resources ----------
TOPIC_INTRO = {
 "Visa Fees": "What visa fees usually cover, why amounts differ by nationality and centre, and "
              "how to find the current official figure without being overcharged.",
 "Visa Processing Times": "How processing times are measured, what makes them longer, and how "
                          "to check the current official estimate for your route.",
 "Latest Visa Updates": "How WhyVisa.com verifies visa updates against official immigration "
                        "authorities before publishing, country, category, publication date "
                        "and last-verified date on every update.",
 "Immigration News": "Our policy for immigration news: official sources first, no invented "
                     "announcements, and corrections when rules change.",
 "Visa Comparison": "How to compare visa routes fairly: purpose, eligibility, validity, "
                    "work/study rights, dependants, extension and settlement, using official "
                    "route pages, not marketing claims.",
 "Visa Glossary": "Plain-language definitions of common immigration terms: visa, eVisa, ETA, "
                  "residence permit, sponsorship, dependant, settlement and more.",
}
GUIDE_DETAIL = {
 "Visa Application Process": "The sequence matters more than speed. Most systems move through route selection, eligibility screening, form completion, fee payment, biometrics or document submission, decision, and only then travel planning. Skipping the route-selection step is the commonest cause of wasted fees, because a form submitted under the wrong category is usually assessed exactly as submitted. Keep a copy of every answer and upload, note reference numbers, and never book non-refundable travel on the assumption of approval.",
 "Visa Requirements": "Requirements are not a single list. They combine nationality rules, purpose rules and personal circumstances, so two applicants for the same destination can face different evidence. Read requirements in three layers: whether permission is needed at all, which route fits the purpose, and what evidence proves each criterion. Where a criterion is financial, the format and period of evidence usually matter as much as the amount, which is why official wording should be followed literally.",
 "Required Documents": "Document preparation is evidence matching, not volume. Each document should prove a stated criterion: identity, purpose, funds, ties, sponsorship or qualifications. Translations, name variations and date formats cause avoidable delays when they are inconsistent across documents. Build a checklist from the official route page, name files clearly, and keep originals available even when scans are uploaded, because authorities can ask to see them later.",
 "Visa Fees": "A visa fee is only one possible cost. Application centres, biometrics, translations, tests, courier return and optional priority services can each add separate charges, and some are paid to third parties rather than the government. Before paying anyone, separate the official government fee from service charges, confirm the currency and payment method on the official site, and treat any promise of approval for extra money as a warning sign.",
 "Visa Processing Times": "Processing estimates usually start when a complete application and biometrics are received, not when a form is first opened. Incomplete evidence, verification checks and peak seasons extend timelines, and some routes publish service standards rather than guarantees. Plan backwards from travel dates with a buffer, respond quickly to requests for further evidence, and avoid withdrawing and reapplying purely for speed without official advice, since that can restart the clock.",
 "Visa Interview Preparation": "An interview tests consistency between the form, the documents and your spoken answers. Prepare by reviewing exactly what you submitted: purpose, dates, funding, employment or study plans, and ties to home. Answer the question asked, briefly and truthfully, and do not memorise scripts or invent details. If you do not understand a question, ask for it to be repeated rather than guessing, and bring the documents the appointment notice specifies.",
 "Visa Rejection Reasons": "Refusals usually cite evidence gaps rather than personal judgement: purpose not established, funds not evidenced in the required format, weak ties, inconsistent history, or documents that do not prove the claimed job, course or relationship. Read the refusal notice line by line and map each reason to the evidence submitted before deciding next steps. Reapplying with the same evidence rarely changes the outcome; addressing each stated reason with stronger, verifiable evidence is the productive path.",
 "Visa Appeal Process": "Appeal, administrative review and reapplication are different remedies with different deadlines and grounds. Some decisions carry a right of appeal, some allow review of caseworking errors only, and some allow neither, leaving a fresh application. The refusal notice states which remedy applies and the time limit, and missing that limit can close the option. Because deadlines are short and rules are route-specific, verify the remedy on the official source immediately after a refusal.",
 "Visa Extension": "Extending stay is a new application, not an automatic continuation. Most systems require applying before current permission expires, meeting the route conditions again, and sometimes showing changed circumstances have not broken the original purpose. Overstaying while deciding can damage future applications, so diarise expiry dates early and check whether the route allows in-country extension at all, since some visitor routes do not.",
 "Visa Renewal": "Renewal usually means a fresh grant under current rules, which may have changed since the first approval. Evidence that satisfied an earlier application may no longer match updated criteria, fees or document formats. Treat renewal as a new application: re-read the current official criteria, refresh financial and employment evidence, and apply within the window the authority specifies so lawful status is not interrupted.",
 "Visa Status Tracking": "Tracking tools show stages, not outcomes, and wording differs by system: submitted, under review, decision made and passport dispatched do not mean approval. Use only the official tracker or application centre named in your submission receipt, keep reference numbers private, and be cautious of unofficial sites charging for status information that the authority provides free. A long silence usually means checks are ongoing rather than a hidden decision.",
 "Travel Insurance Guide": "Insurance requirements vary: some routes require specific medical cover as a condition, others only recommend it. Where cover is mandatory, the policy must match the stated minimum, territory and dates exactly, and a generic policy summary may not prove it. Even where optional, medical treatment abroad can cost far more than a policy, so compare cover for treatment, repatriation, cancellation and activities rather than price alone, and declare pre-existing conditions honestly.",
 "Immigration Guide": "Immigration is the long-term side of the system: residence, settlement and citizenship, each with separate criteria and timelines. Time spent on a temporary route counts toward settlement only where the rules say so, and absences, income thresholds and language or knowledge tests can each affect eligibility. Map the whole pathway before choosing a first route, because an early choice that cannot lead to settlement may not serve a long-term plan.",
}
IMMIGRATION_DETAIL = {
 "Permanent Residency": "Permanent residence is a settled status, not a long visa. It usually brings the right to live and work without route sponsorship, but it can lapse after long absences and can be revoked for serious criminality or deception. Most systems require a qualifying period on eligible routes, continuous lawful residence, and sometimes language, income or integration tests. Citizenship is a further, separate step with its own criteria.",
 "Skilled Immigration": "Skilled routes select on human capital: qualifications, occupation demand, language ability, age, experience and sometimes a job offer or points score. Occupation lists and points tables change, so a profile that qualifies today may score differently after an update. Credential assessment by the named body is often required before qualifications count, and claimed experience must be evidenced, not merely stated.",
 "Family Immigration": "Family routes balance the right to family life against sponsor income, accommodation, relationship genuineness and immigration history rules. Evidence of a genuine and subsisting relationship, sponsor status and adequate maintenance usually decides cases. Children, parents and adult dependants face stricter tests than partners in most systems, and switching from visitor status into family routes is restricted in many countries.",
 "Employment Immigration": "Employment routes are usually employer-led: a licensed or approved sponsor, a genuine vacancy, salary thresholds and sometimes labour-market testing. The permission is often tied to the employer and role, so changing jobs can require a new application before starting. Self-employment and business activity are normally outside worker routes and need their own categories.",
 "Investment Immigration": "Investment routes exchange significant, lawfully sourced capital for residence, but they are among the most scrutinised categories. Source-of-funds evidence, investment maintenance, job creation or fund rules and strict compliance reporting decide outcomes, and programmes open, close and reprice frequently. No investment guarantees citizenship unless the official programme states so, and due diligence on intermediaries is essential.",
 "Business Immigration": "Business routes cover founders, entrepreneurs and owners who will actively run a venture, distinct from passive investors and employees. Business plans, innovation or endorsement tests, available funds and genuine trading evidence are typical decision points. A registered company alone proves little; authorities look for real activity, premises, customers and the applicant's own role in running it.",
 "Citizenship & Naturalisation": "Naturalisation normally follows years of lawful residence and settled status, with absence limits, language and knowledge requirements, good-character rules and sometimes renunciation questions under the applicant's existing nationality law. Dual nationality is allowed by some countries and forbidden by others, so both legal systems must be checked before applying. Citizenship by descent, birth and marriage follow entirely separate rules.",
 "Residence Permits": "A residence permit is the document or status proving lawful residence for a defined purpose and period. Permits are renewed against current criteria, can carry work or study conditions, and must usually be updated after changes of address, employer or family status. Holding a permit is not permanent residence unless the permit type says so, and expiry without renewal can break lawful status.",
 "Work Permits": "Work permits authorise a specific job, employer or sector rather than work in general. Quotas, salary floors, shortage lists and employer compliance duties shape most systems, and working outside permit conditions can end both the job and the status. Seasonal, intra-company and highly skilled permits are separate instruments with different durations and family rights.",
 "Immigration Pathways": "A pathway is the sequence from first entry to settlement and possibly citizenship, and each step has its own gate. Choosing a first route without checking whether it leads anywhere is a common and expensive mistake. Map duration, renewals, dependant rights, settlement eligibility and absence rules for the whole sequence, then verify each gate on the official route pages before committing.",
}

def build_topics(section, items, label):
    if section == "guides":
        build_guides()
        return
    if section == "resources":
        build_resources(items, label)
        return
    cards = "".join(f'<article class="card"><h3>{esc(t)}</h3>'
                    f'<p>{esc(TOPIC_INTRO.get(t, "Practical, accuracy-first guidance on " + t.lower() + ", with official-source checks at every step."))}</p>'
                    f'<a class="more" href="/{section}/{slugify(t)}/">Read →</a></article>'
                    for t in items)
    body = f"""<section class="section"><div class="wrap">
<p class="eyebrow">{esc(label)}</p><h1>{esc(label)}</h1>
<p class="lead">{len(items)} topics, written to help you understand requirements and prepare:
without invented fees, times or rules.</p>
<h2>{esc(label)} Topics</h2>
<div class="cards">{cards}</div>
<h2>How Immigration Pathways Differ From Visas</h2>
<p>A visa usually allows travel or a defined stay for a purpose. Residence permits,
permanent residence and citizenship are separate legal statuses with their own
criteria, evidence and timelines, and holding one status never guarantees the next.
WhyVisa keeps those concepts separate on every page so a visit route is never
presented as settlement, and a work route is never presented as permanent residence
unless the official route says so.</p>
<p>Start from your destination <a href="/countries/">country page</a>, identify the
catalogued named routes, then confirm eligibility, documents, fees and processing on
the official immigration authority. Last reviewed by WhyVisa: {data.LAST_REVIEWED}.</p>
<h2>Related Hubs</h2>
<div class="link-grid"><a href="/countries/">Countries</a>
<a href="/visa-types/">Visa Categories</a>
<a href="/guides/">Visa Guides</a>
<a href="/articles/">Articles</a>
<a href="/immigration-updates/">Immigration Updates</a>
<a href="/resources/">Resources</a></div>
</div></section>"""
    page(f"/{section}/", f"{label} | WhyVisa.com",
         f"{label} on WhyVisa.com: {', '.join(items[:5])} and more.",
         body, crumbs=[(label, None)], index_type=label, keywords=label)
    for t in items:
        intro = TOPIC_INTRO.get(
            t, f"A practical guide to {t.lower()}: what it means, how it usually works across "
               f"countries, and exactly what to verify on the official immigration authority "
               f"for your destination and route.")
        related = "".join(f'<a href="/{section}/{slugify(o)}/">{esc(o)}</a>'
                          for o in items if o != t)
        faqs = [
            (f"Does {t} work the same in every country?",
             "No. Immigration law is national: names, criteria and procedures differ by country "
             "and route. Use this guide for the general picture, then confirm the specifics "
             "officially for your destination."),
            ("Where can I verify the current rules?",
             'On the destination country\'s official immigration authority, linked from our '
             '<a href="/countries/">country pages</a> where verified.'),
            ("Can WhyVisa.com guarantee an outcome?",
             "No. We provide general information only, not personalised legal advice, and "
             "decisions rest with the immigration authority."),
        ]
        faq_html, faq_schema = faq_block(faqs)
        body = f"""<section class="section"><div class="wrap">
<p class="eyebrow">{esc(label)}</p><h1>{esc(t)}</h1>
<p class="lead">{esc(intro)}</p>
<h2>How it generally works</h2>
<p>Across most immigration systems the pattern is similar: confirm whether you need permission
for your nationality and purpose, identify the exact named route, check eligibility against the
official criteria, prepare documents to the official checklist, apply through the official
channel, and comply with the conditions if granted. The details, names, thresholds, evidence and
timelines, are route-specific and change, which is why this guide never substitutes invented
figures for official ones.</p>
{('<h2>Key points on ' + esc(t.lower()) + '</h2><p>' + esc(IMMIGRATION_DETAIL[t]) + '</p>') if t in IMMIGRATION_DETAIL else ''}
<h2>What to verify officially</h2>
<ul><li>Whether the route exists for your destination and is currently open.</li>
<li>Eligibility criteria for your nationality and circumstances.</li>
<li>The authoritative document checklist and evidence standards.</li>
<li>Current fee, payment method and any additional charges.</li>
<li>Current processing estimate and how to track the application.</li>
<li>Validity, conditions, extension options and dependant rules.</li></ul>
<div class="note"><p>{VERIFY}</p></div>
<h2>Start with your destination</h2>
<p><a class="btn primary" href="/countries/">Browse country pages</a>
<a class="btn" href="/visa-types/">Browse visa categories</a></p>
<h2>Related {esc(label.lower())}</h2><div class="link-grid">{related}</div>
{faq_html}
</div></section>"""
        page(f"/{section}/{slugify(t)}/", f"{t}: Guide | WhyVisa.com",
             f"{t}: {intro}",
             body, crumbs=[(label, f"/{section}/"), (t, None)], schema=[faq_schema],
             index_type=label, keywords=t)


# ---------- about / contact / resources (owner perfection round 2026-12-24) ----------
def totals():
    entries = sum(len(c[5]) for c in data.CATEGORIES)
    return {
        "countries": len(COUNTRIES), "categories": len(data.CATEGORIES),
        "entries": entries, "formats": len(data.FORMATS), "permits": len(data.PERMITS),
        "catalogue": entries + len(data.FORMATS) + len(data.PERMITS),
        "routes": sum(len(v) for v in data.NAMED_ROUTES.values()),
        "route_countries": len(data.NAMED_ROUTES),
        "guides": len(data.GUIDES), "immigration": len(data.IMMIGRATION),
        "resources": len(data.RESOURCES), "official": len(data.OFFICIAL_LINKS),
    }

def stat_cards(items):
    return '<div class="stat-grid">' + "".join(
        f'<div class="stat-card"><b data-count="{n}">{n}</b><span>{esc(label)}</span>'
        f'<p>{esc(note)}</p></div>' for n, label, note in items) + "</div>"

def split_media(src, alt, srcset=""):
    ss = f' srcset="{srcset}" sizes="(max-width: 900px) 92vw, 560px"' if srcset else ""
    return (f'<figure class="split-media"><img src="{src}"{ss} width="1200" height="675" '
            f'alt="{esc(alt)}" loading="lazy" decoding="async"></figure>')

def country_cards(names):
    out = ""
    for n in names:
        c = BY_NAME[n]
        routes = (f' and {len(data.NAMED_ROUTES[n])} named routes catalogued.'
                  if n in data.NAMED_ROUTES else ".")
        out += (f'<article class="card"><img class="card-img" src="{country_img(c["slug"])}" '
                f'width="720" height="450" alt="{esc(n)} landmark and cityscape" '
                f'loading="lazy" decoding="async">'
                f'<div class="flag"><img src="/assets/images/flags/{c["iso"].lower()}.png" '
                f'width="112" height="112" alt="Round flag badge of {esc(n)}" loading="lazy" decoding="async"></div>'
                f'<h3>{esc(n)}</h3><p>{esc(c["region"])}, visa categories{routes}</p>'
                f'<a class="more" href="/countries/{c["slug"]}/">Explore visas →</a></article>')
    return f'<div class="cards">{out}</div>'

def contact_form_card(heading="Contact Us"):
    return f"""<div class="contact-card">
<h3>{esc(heading)}</h3>
<p>Prepare an enquiry, correction or partnership message. Submitting creates a
reference and a ready-to-copy message. Nothing is sent by this website.</p>
<form id="contactForm" novalidate>
<div><label for="cfName">Your name</label>
<input id="cfName" name="name" type="text" autocomplete="name" required></div>
<div><label for="cfEmail">Your email</label>
<input id="cfEmail" name="email" type="email" autocomplete="email" required></div>
<div><label for="cfSubject">Subject / topic</label>
<input id="cfSubject" name="subject" type="text" required></div>
<div><label for="cfMessage">Message</label>
<textarea id="cfMessage" name="message" rows="5" required></textarea></div>
<p class="form-error" id="cfError" role="alert" hidden></p>
<button class="btn primary" type="submit">Prepare My Enquiry</button>
<p class="form-note" id="cfNote">General information only, not legal advice.
Approval can never be guaranteed by anyone.</p>
<div class="form-success" id="cfSuccess" hidden>
<p><strong>Your enquiry is ready.</strong> Reference: <span id="cfRef"></span></p>
<p>This website does not send messages directly and does not publish a direct
email address. Copy your enquiry and paste it into your preferred channel to reach us.</p>
<button class="btn primary" type="button" id="cfCopy">Copy Enquiry</button>
<p class="form-note" id="cfCopyNote" role="status"></p>
</div>
</form></div>"""

def build_about():
    t = totals()
    regions = "".join(
        f'<article class="card"><h3>{esc(r)}</h3><p>{len(items)} country pages: '
        + ", ".join(esc(n) for n, _ in items[:5])
        + (", and more." if len(items) > 5 else ".")
        + f'</p><a class="more" href="/countries/">Browse countries →</a></article>'
        for r, items in data.REGIONS)
    cats = "".join(
        f'<a href="/visa-types/{c[1]}/">{c[0]}. {esc(c[2])} ({len(c[5])})</a>'
        for c in data.CATEGORIES)
    officials = "".join(
        f'<a href="{esc(u)}" rel="noopener" target="_blank">{esc(name)}: {esc(label)}</a>'
        for name, (label, u) in data.OFFICIAL_LINKS.items())
    route_countries = "".join(
        f'<a href="/countries/{slugify(n)}/">{esc(n)} ({len(v)} routes)</a>'
        for n, v in data.NAMED_ROUTES.items())
    who = [
        ("Travellers and visitors", "france",
         "Holiday, family visit and short-stay purposes, with the difference between a visa, "
         "an eVisa and a travel authorisation explained before you book.",
         "/visa-types/travel-visitor/"),
        ("Students", "canada",
         "Study purposes from school to university and research, plus what to verify about "
         "course, institution and post-study options on the official route page.",
         "/visa-types/student-education/"),
        ("Workers and professionals", "germany",
         "Employment, skilled work, freelance and remote-work purposes, and why the exact "
         "named route and sponsor rules are always country-specific.",
         "/visa-types/employment-work/"),
        ("Families and partners", "united-kingdom",
         "Family, partner and dependant purposes, settlement pathways, and the evidence "
         "official checklists usually ask for.",
         "/visa-types/family-relationship/"),
        ("Businesses and investors", "singapore",
         "Business visits, entrepreneurship and investment purposes, separated clearly from "
         "permission to work or settle, which are different routes.",
         "/visa-types/business-commercial/"),
        ("People planning to settle", "australia",
         "Permanent residence and settlement concepts, residence permits and citizenship "
         "pathways, with official-source checks at every step.",
         "/immigration/permanent-residency/"),
    ]
    who_cards = "".join(
        f'<article class="card"><img class="card-img" src="/assets/images/countries/{img}.webp" '
        f'width="720" height="450" alt="Destination cityscape for {esc(title.lower())}" '
        f'loading="lazy" decoding="async"><h3>{esc(title)}</h3><p>{esc(text)}</p>'
        f'<a class="more" href="{url}">Start here →</a></article>'
        for title, img, text, url in who)
    values = [
        ("Accuracy before speed",
         "A figure is published only after verification against the official immigration "
         "authority. Until then the page says so plainly instead of guessing."),
        ("Country-specific, always",
         "A purpose category is never presented as available in a country unless a real "
         "route for that country is catalogued."),
        ("Official sources first",
         "Primary references are government immigration authorities, linked directly from "
         "country pages where verified."),
        ("Plain language",
         "Eligibility, documents and process explained clearly, with a glossary for the "
         "terms immigration systems use."),
        ("Honest limits",
         "General information only. We never present guidance as personalised legal advice "
         "and never promise an outcome."),
        ("Corrections welcome",
         "Visa rules change. Verified corrections are applied to the page and to the "
         "catalogue data behind it."),
    ]
    value_cards = "".join(
        f'<article class="card"><h3>{esc(a)}</h3><p>{esc(b)}</p></article>' for a, b in values)
    body = f"""
<section class="hero page-hero about-section" data-section="1">
<img class="hero-bg" src="/assets/images/hero.webp" srcset="/assets/images/hero-960.webp 960w, /assets/images/hero.webp 1400w" sizes="100vw" width="1400" height="788" alt="International airport departure terminal with travellers and flight information" fetchpriority="high" decoding="async">
<div class="hero-shade" aria-hidden="true"></div>
<svg class="route-lines" viewBox="0 0 1200 420" preserveAspectRatio="none" aria-hidden="true"><path d="M-20 340 C 260 120, 520 380, 780 170 S 1120 90, 1240 150"/><path d="M-20 390 C 320 220, 620 420, 900 240 S 1140 170, 1240 210"/></svg>
<div class="wrap">
<p class="eyebrow">About WhyVisa.com</p>
<h1>Visa Guidance, Simplified. Accuracy First, Always.</h1>
<p class="lead">WhyVisa.com is a worldwide visa information platform that organises
country-specific visa categories, named routes, guides and official government resources
by destination and purpose, so you can understand your options before you apply.</p>
<p><a class="btn gold" href="/countries/">Browse {t['countries']} Countries</a>
<a class="btn" href="/visa-types/">Explore Visa Options</a></p>
<div class="hero-stats">
<div><b data-count="{t['countries']}">{t['countries']}</b><span>countries covered</span></div>
<div><b data-count="{t['categories']}">{t['categories']}</b><span>visa purpose categories</span></div>
<div><b data-count="{t['catalogue']}">{t['catalogue']}</b><span>catalogue entries</span></div>
<div><b data-count="{t['routes']}">{t['routes']}</b><span>named country routes</span></div>
</div></div></section>

<section class="section about-section" data-section="2"><div class="wrap"><div class="split">
<div class="split-text">
<p class="eyebrow">Who we are</p><h2>One Organised Starting Point for Visa Research</h2>
<p>Visa information is scattered across government websites, each with its own names,
subclasses and rules. There is no single official worldwide list of every visa, and a route
that exists in one country may not exist, or may work completely differently, in another.</p>
<p>WhyVisa.com brings that research into one organised platform: start with your destination
or your purpose, see the real categories and named routes, then confirm the current rules on
the official immigration authority before applying or paying anyone.</p>
<ul class="check-list">
<li>{t['countries']} country pages organised across {len(data.REGIONS)} world regions.</li>
<li>{t['categories']} purpose categories, from travel and work to family and settlement.</li>
<li>{t['guides']} practical guides, {t['immigration']} immigration topics and {t['resources']} resource pages.</li>
<li>Official authority links on country pages where verified, currently {t['official']} authorities.</li>
</ul></div>
{split_media("/assets/images/countries.webp", "Airport departure board listing international flights to visa destinations", "/assets/images/countries-720.webp 720w, /assets/images/countries.webp 1200w")}
</div></div></section>

<section class="section alt about-section" data-section="3"><div class="wrap"><div class="split reverse">
<div class="split-text">
<p class="eyebrow">Our mission</p><h2>Help You Understand Requirements Before You Apply</h2>
<p>Our mission is to help you find accurate, country-specific visa information: requirements,
eligibility concepts, application procedures, document checklists and official government
resources, through a website that is organised, honest about its limits, and easy to navigate
on any device.</p>
<p>That means no invented fees, no invented processing times, no invented eligibility rules,
and no claim that a visa type exists in a country when it does not. If a detail has not been
verified against the official source, the page says so and points you to that source.</p>
<p><a class="btn primary" href="/editorial-policy/">Read Our Editorial Policy</a>
<a class="btn" href="/corrections/">Corrections Policy</a></p>
</div>
{split_media("/assets/images/guides.webp", "A real travel visa sticker inside a passport for application guidance", "/assets/images/guides-720.webp 720w, /assets/images/guides.webp 1200w")}
</div></div></section>

<section class="section about-section" data-section="4"><div class="wrap">
<p class="eyebrow">What we cover</p><h2>The Platform in Numbers</h2>
<p class="lead">Every number below comes from the live catalogue data behind this website,
the same data that builds the country, category and route pages.</p>
{stat_cards([
    (t['countries'], "Countries covered", "Country pages across North America, Europe, the Middle East, Asia, Oceania and Africa."),
    (t['categories'], "Purpose categories A-T", "From travel and business to medical, religious, retirement and protection purposes."),
    (t['catalogue'], "Catalogue entries", f"{t['entries']} purpose entries plus {t['formats']} visa formats and {t['permits']} permits and services."),
    (t['routes'], "Named country routes", f"Real official route names catalogued across {t['route_countries']} countries."),
])}
{country_cards(data.POPULAR_COUNTRIES[:4])}
</div></section>

<section class="section alt about-section" data-section="5"><div class="wrap">
<p class="eyebrow">How the catalogue works</p><h2>Three Databases, Kept Separate on Purpose</h2>
<p class="lead">Mixing these up is how visa websites mislead people. We keep them apart so a
general purpose is never sold as a guaranteed route in your destination.</p>
<figure class="section-media"><img src="/assets/images/categories.webp" srcset="/assets/images/categories-720.webp 720w, /assets/images/categories.webp 1200w" sizes="(max-width: 820px) 92vw, 1100px" width="1200" height="675" alt="Assorted national passports from different countries" loading="lazy" decoding="async"></figure>
<div class="cards">
<article class="card"><h3>1. Visa Purpose Categories</h3>
<p>{t['categories']} broad categories (A-T) holding {t['entries']} entries: travel, business,
work, study, family, medical, investment, settlement and more. These describe purposes,
not permission in any specific country.</p>
<a class="more" href="/visa-types/">View all categories →</a></article>
<article class="card"><h3>2. Country-Specific Named Routes</h3>
<p>{t['routes']} actual official route names catalogued across {t['route_countries']} countries,
for example the United Kingdom Skilled Worker route and Australia Subclass 500. This is the
database that matters legally and commercially.</p>
<a class="more" href="/countries/">Browse country pages →</a></article>
<article class="card"><h3>3. Formats, Permits and Services</h3>
<p>{t['formats']} visa formats and travel authorisations (eVisa, ETA, visa on arrival) plus
{t['permits']} immigration permits and services such as residence permits and renewals,
explained as formats, not purposes.</p>
<a class="more" href="/visa-types/">Formats and permits →</a></article>
</div>
<h3 style="margin-top:34px">All {t['categories']} purpose categories</h3>
<div class="link-grid">{cats}</div>
<h3 style="margin-top:30px">Countries with catalogued named routes</h3>
<div class="link-grid">{route_countries}</div>
</div></section>

<section class="section about-section" data-section="6"><div class="wrap"><div class="split">
<div class="split-text">
<p class="eyebrow">How we verify</p><h2>Official Sources, or We Say So Plainly</h2>
<p>Primary references are official government immigration authorities. Country-specific
routes are only named where catalogued from official route names, and fees, processing
times and eligibility rules are published only after verification against the official
source, with last-verified status shown.</p>
<ul class="check-list">
<li>Never invent visa categories, fees, processing times or eligibility.</li>
<li>Never assume a route exists in every country.</li>
<li>Distinguish visas, residence permits, work permits, travel authorisations and citizenship routes.</li>
<li>Apply verified corrections to the page and the catalogue data behind it.</li>
</ul>
<p><a class="btn" href="/resources/latest-visa-updates/">How updates are verified</a></p>
</div>
{split_media("/assets/images/countries/united-kingdom.webp", "United Kingdom cityscape, one of the destinations with a verified official authority link")}
</div>
<h3 style="margin-top:34px">Verified official authorities linked from country pages ({t['official']})</h3>
<div class="link-grid">{officials}</div>
</div></section>

<section class="section alt about-section" data-section="7"><div class="wrap">
<p class="eyebrow">Who WhyVisa helps</p><h2>Built for Every Kind of Journey</h2>
<p class="lead">Whatever the purpose, the starting point is the same: your destination,
your purpose, and the exact named route, checked against the official source.</p>
<div class="cards">{who_cards}</div>
</div></section>

<section class="section about-section" data-section="8"><div class="wrap"><div class="split reverse">
<div class="split-text">
<p class="eyebrow">Honest limits</p><h2>What We Do Not Do</h2>
<p>Trust matters more than traffic, so our limits are stated on the record:</p>
<ul class="check-list">
<li>We are not a government body, embassy or immigration authority.</li>
<li>We do not decide applications, and approval can never be guaranteed by anyone.</li>
<li>We do not provide personalised legal advice or act as your immigration adviser.</li>
<li>We do not publish a fee, timeline or rule until it is verified officially.</li>
<li>We do not claim a route exists in a country without catalogue support.</li>
</ul>
<p>Official decisions rest solely with each country immigration authority. Read our
<a href="/disclaimer/">Disclaimer</a> and <a href="/terms/">Terms and Conditions</a>.</p>
</div>
{split_media("/assets/images/countries/japan.webp", "Japan cityscape representing destination-specific immigration rules")}
</div></div></section>

<section class="section alt about-section" data-section="9"><div class="wrap">
<p class="eyebrow">Our values</p><h2>Principles Behind Every Page</h2>
<div class="cards">{value_cards}</div>
<h3 style="margin-top:34px">Coverage by region</h3>
<div class="cards">{regions}</div>
</div></section>

<section class="section about-section" data-section="10"><div class="wrap">
<div class="cta-band">
<h2>Planning Your Next International Journey?</h2>
<p>Start with your destination or your purpose, then confirm the current requirements
on the official immigration authority. Questions, corrections or partnerships are
welcome through the contact form.</p>
<a class="btn gold" href="/visa-types/">Explore Visa Options</a>
<a class="btn" href="/countries/">Browse Countries</a>
<a class="btn" href="/contact/">Contact Us</a>
</div></div></section>"""
    schema = [
        {"@context": "https://schema.org", "@type": "AboutPage",
         "name": "About WhyVisa.com", "url": BASE + "/about/",
         "description": "About the WhyVisa.com worldwide visa information platform."},
        {"@context": "https://schema.org", "@type": "Organization",
         "name": "WhyVisa.com", "url": BASE + "/",
         "logo": BASE + "/android-chrome-512x512.png",
         "description": "Worldwide visa information platform: country-specific visa "
                        "requirements, categories, named routes and official resources.",
         "contactPoint": {"@type": "ContactPoint",
                          "url": BASE + "/contact/",
                          "contactType": "customer support"}}]
    page("/about/", "About WhyVisa.com: Worldwide Visa Information Platform",
         f"About WhyVisa.com: {t['countries']} countries, {t['categories']} visa purpose "
         f"categories, {t['catalogue']} catalogue entries and {t['routes']} named routes, "
         "verified against official immigration authorities.",
         body, crumbs=[("About", None)], schema=schema, index_type="Page",
         keywords="about whyvisa mission verification official sources")

def build_contact():
    t = totals()
    faqs = [
        ("How do I send a message?",
         "Complete the form on this page. Submitting creates an enquiry reference and a "
         "ready-to-copy message. This website does not send messages directly and does not "
         "publish a direct email address, so copy your enquiry and paste it into your "
         "preferred channel to reach us."),
        ("What should a correction message include?",
         "The page URL, the statement you believe is wrong, and the official source that "
         "shows the correct information. See our "
         '<a href="/corrections/">Corrections Policy</a> for how verified corrections are applied.'),
        ("Can you advise on my individual application?",
         "No. WhyVisa.com provides general information only, not personalised legal advice, "
         "and cannot guarantee any visa outcome. For your own case, use the destination "
         "country official immigration authority, or a qualified adviser in that jurisdiction."),
        ("Where do I apply for a visa?",
         'Through the official channel for your destination and route. Start from our '
         '<a href="/countries/">country pages</a>, which link to the verified official '
         "authority where available, and never pay a third party before checking the official fee."),
        ("Do you accept partnership enquiries?",
         "Yes, use the form with Partnership in the subject. Tell us who you are, what you "
         "propose, and how it helps travellers get accurate information."),
    ]
    faq_html, faq_schema = faq_block(faqs, heading=False)
    body = f"""
<section class="hero page-hero contact-section" data-section="1">
<img class="hero-bg" src="/assets/images/guides.webp" srcset="/assets/images/guides-720.webp 720w, /assets/images/guides.webp 1200w" sizes="100vw" width="1200" height="675" alt="A real travel visa sticker inside a passport for application guidance" fetchpriority="high" decoding="async">
<div class="hero-shade" aria-hidden="true"></div>
<div class="wrap">
<p class="eyebrow">Contact</p>
<h1>Contact WhyVisa.com</h1>
<p class="lead">General enquiries, corrections and updates, and partnership messages.
For your own application, always use the destination country official immigration
authority, linked from our country pages where verified.</p>
<p><a class="btn gold" href="#contactForm">Use the Contact Form</a>
<a class="btn" href="/countries/">Browse Countries</a></p>
</div></section>

<section class="section contact-section" data-section="2"><div class="wrap">
<p class="eyebrow">Send a message</p><h2>Enquiries, Corrections and Partnerships</h2>
<div class="faq-contact-grid">
{contact_form_card("Contact Form")}
<div class="detail-stack">
<div class="detail-card"><h3>Contact form</h3>
<p>We do not publish a direct email address, phone number or office address.
Use the form on this page to prepare your enquiry with a reference, then copy it
and paste it into your preferred channel to reach us. We never ask for payment
for general information.</p></div>
<div class="detail-card"><h3>Corrections and updates</h3>
<p>Send the page URL, what is wrong, and the official source showing the correct
information. Verified corrections are applied to the page and the catalogue data behind it.</p>
<p><a class="more" href="/corrections/">Read the Corrections Policy →</a></p></div>
<div class="detail-card"><h3>Partnerships</h3>
<p>Put Partnership in the subject and tell us who you are and what you propose.
We only consider arrangements that help travellers reach accurate, official information.</p></div>
<div class="detail-card"><h3>Before you write about a visa</h3>
<p>Check your <a href="/countries/">destination country page</a> and its official authority
link first. Requirements depend on nationality, purpose and route, and the official source
is always the final word.</p></div>
</div>
</div></div></section>

<section class="section alt contact-section" data-section="3"><div class="wrap"><div class="split">
<div class="split-text">
<p class="eyebrow">What to expect</p><h2>Honest Response Expectations</h2>
<ul class="check-list">
<li>Every enquiry shared with us through your chosen channel is read by the site team.</li>
<li>Corrections backed by an official source are prioritised, because accuracy comes first.</li>
<li>We do not promise a fixed reply time, and we would rather reply correctly than quickly.</li>
<li>We cannot advise on individual applications, check your documents, or influence any decision.</li>
<li>If your question needs an official answer, we will point you to the right authority.</li>
</ul>
<p>Never send passport copies, bank details or payment to anyone claiming to act for
WhyVisa.com. Official fees are paid only through official channels.</p>
</div>
{split_media("/assets/images/countries.webp", "International airport departure board with flights to destination countries", "/assets/images/countries-720.webp 720w, /assets/images/countries.webp 1200w")}
</div>
{stat_cards([
    (t['countries'], "Country pages", "Start research by destination, organised by region."),
    (t['categories'], "Purpose categories", "Start research by purpose, categories A to T."),
    (t['routes'], "Named routes", "Real official route names, country by country."),
    (t['official'], "Official authorities", "Verified government links from country pages."),
])}
</div></section>

<section class="section contact-section" data-section="4"><div class="wrap">
<p class="eyebrow">Quick answers</p><h2>Contact Questions</h2>
<div class="faq-list" style="max-width:860px">{faq_html}</div>
</div></section>

<section class="section alt contact-section" data-section="5"><div class="wrap">
<div class="cta-band">
<h2>Looking for Visa Information Instead?</h2>
<p>Explore {t['countries']} country pages and {t['categories']} visa purpose categories,
then confirm current requirements on the official immigration authority.</p>
<a class="btn gold" href="/visa-types/">Explore Visa Options</a>
<a class="btn" href="/countries/">Browse Countries</a>
<a class="btn" href="/about/">About WhyVisa.com</a>
</div></div></section>"""
    schema = [
        {"@context": "https://schema.org", "@type": "ContactPage",
         "name": "Contact WhyVisa.com", "url": BASE + "/contact/",
         "description": "Contact WhyVisa.com for enquiries, corrections and partnerships."},
        {"@context": "https://schema.org", "@type": "Organization",
         "name": "WhyVisa.com", "url": BASE + "/",
         "logo": BASE + "/android-chrome-512x512.png",
         "contactPoint": {"@type": "ContactPoint",
                          "url": BASE + "/contact/",
                          "contactType": "customer support"}},
        faq_schema]
    page("/contact/", "Contact WhyVisa.com: Enquiries, Corrections, Partnerships",
         "Contact WhyVisa.com for general enquiries, corrections backed by official "
         "sources, and partnerships through the contact form.",
         body, crumbs=[("Contact", None)], schema=schema, index_type="Page",
         keywords="contact whyvisa form corrections partnerships")

RESOURCE_PAGES = {
 "Latest Visa Updates": {
  "img": "/assets/images/guides.webp", "alt": "A real travel visa sticker inside a passport for application guidance",
  "intro": "How WhyVisa.com verifies visa updates against official immigration authorities before publishing, with the country, category, publication date and last-verified date shown on every update.",
  "points": [("Official source first", "An update is only published after it is checked against the destination country official immigration authority, never from rumour or social media."),
             ("Dated and labelled", "Every update carries its country, visa category, publication date and last-verified date, so stale news is easy to spot."),
             ("No invented news", "If a change has not been verified, we say so plainly and link you to the official source instead of guessing."),
             ("Corrections applied", "When rules change again, verified corrections update the page and the catalogue data behind it.")],
  "table": ("What to check on any visa update", ["Check", "Why it matters", "Where to confirm"],
    [["Country and route named", "Rules are national and route-specific", "Destination country page"],
     ["Official source linked", "Only the authority can confirm a change", "Government immigration website"],
     ["Publication and verified dates", "Old news may no longer apply", "Date shown on the update"],
     ["Who it applies to", "Nationality and residence change requirements", "Official eligibility guidance"]]),
  "steps": ["Find your destination country page.", "Open the verified official authority link.", "Check the route page for current rules and dates.", "Apply only through the official channel."],
  "faqs": [("Where are the latest updates listed?", "Verified updates are reflected on the relevant country and category pages with last-verified status. Until an update is verified, use the official links on each country page."),
           ("How often do visa rules change?", "Often, and without a fixed pattern. That is why every requirement, fee and timeline must be confirmed on the official source close to your application date.")]},
 "Immigration News": {
  "img": "/assets/images/countries.webp", "alt": "Airport departure board listing international flights to visa destinations",
  "intro": "Our policy for immigration news: official sources first, no invented announcements, and corrections when rules change.",
  "points": [("No invented announcements", "We never publish a policy change that has not been announced or confirmed by the responsible government authority."),
             ("News versus rules", "A headline is not a rule. What matters is the official route page, legislation or authority guidance behind it."),
             ("Country by country", "Immigration news in one country says nothing about another. Each system is national."),
             ("Corrections policy", "If reporting turns out to be wrong or outdated, verified corrections are applied openly.")],
  "table": ("Reading immigration news safely", ["Signal", "Safer interpretation", "Action"],
    [["Government announcement", "Likely real, details may follow", "Read the official release"],
     ["Media report only", "Unconfirmed until authority publishes", "Wait for official guidance"],
     ["Agent or social claim", "Treat as marketing until proven", "Check the authority website"],
     ["Old article recirculated", "May describe rules that changed", "Check dates and current route page"]]),
  "steps": ["Note the country and route in the story.", "Find the official authority announcement.", "Compare with the current route requirements.", "Do not pay anyone based on a headline."],
  "faqs": [("Do you publish daily immigration news?", "We publish verified information, not volume. Accuracy and official sourcing come before speed, so an unverified story is never presented as fact."),
           ("Can news change my existing application?", "Sometimes transitional rules apply. Only the deciding authority can confirm how a change affects an application already submitted.")]},
 "Country Guides": {
  "img": "/assets/images/countries/united-states.webp", "alt": "United States cityscape representing country visa guides",
  "intro": "Country-by-country visa guidance for 47 destinations: purpose categories, named routes where catalogued, and verified official authority links.",
  "points": [("Start with destination", "Requirements depend first on where you are going, then on nationality and purpose."),
             ("Named routes per country", "73 real official route names are catalogued across 12 countries, listed on their country pages."),
             ("Regions organised", "North America, Europe, the Middle East, Asia, Oceania and Africa, with a filterable directory."),
             ("Official links verified", "12 government immigration authorities are linked directly where verified. No guessed URLs.")],
  "table": ("What every country guide covers", ["Section", "What you learn", "Next step"],
    [["Purpose categories", "Which purposes exist as categories", "Open the category page"],
     ["Named routes", "Real route names for that country", "Check eligibility officially"],
     ["Official authority", "Where rules are published", "Confirm fees and timelines there"],
     ["Related guides", "Process, documents, interviews", "Prepare before applying"]]),
  "steps": ["Choose your destination country.", "Choose your purpose category.", "Identify the exact named route.", "Confirm current rules officially."],
  "faqs": [("My country is not listed. What now?", "The catalogue covers 47 countries and grows over time. For an unlisted destination, go directly to that country official immigration authority."),
           ("Does a country page list every route?", "It lists catalogued named routes and purpose categories. The official authority remains the complete and final source.")]},
 "Visa Comparison": {
  "img": "/assets/images/categories.webp", "alt": "Assorted passports for comparing visa routes by nationality",
  "intro": "How to compare visa routes fairly: purpose, eligibility, validity, work and study rights, dependants, extension and settlement, using official route pages, not marketing claims.",
  "points": [("Compare like with like", "A visitor visa and a work route solve different problems. Compare routes built for the same purpose."),
             ("Eligibility first", "The best route is the one you actually qualify for, evidenced the way the authority requires."),
             ("Rights and conditions", "Work, study, dependants, extension and settlement rights differ sharply between routes."),
             ("Total picture", "Official fees are only part of cost. Consider validity, conditions and what happens when the visa ends.")],
  "table": ("Route comparison checklist", ["Criterion", "Question to answer", "Official source"],
    [["Purpose", "Does this route match my real purpose?", "Route description page"],
     ["Eligibility", "Do I meet every criterion with evidence?", "Official eligibility list"],
     ["Validity and stay", "Entry window versus length of stay?", "Visa conditions guidance"],
     ["Work and study rights", "What is permitted, and for whom?", "Route conditions"],
     ["Dependants", "Can family join, under what rules?", "Dependant guidance"],
     ["Extension and settlement", "Can it be extended or lead to residence?", "Extension and settlement pages"]]),
  "steps": ["List routes for your purpose and destination.", "Score each against official eligibility.", "Compare rights, validity and dependants.", "Confirm current fees and timelines officially."],
  "faqs": [("Which visa is easiest to get?", "There is no universal answer. The right route is the one matching your purpose and evidence. Anyone promising an easy guaranteed route should be treated with caution."),
           ("Can I switch routes inside the country?", "Switching rules are route and country specific. Check the official guidance before travelling on a route that does not match your purpose.")]},
 "Document Checklists": {
  "img": "/assets/images/guides.webp", "alt": "Travel visa sticker in a passport, checked before applying",
  "intro": "General document preparation checklists for visa applications, with the official route checklist always controlling what you must submit.",
  "points": [("Official list controls", "General checklists help you prepare, but the destination authority document list is the only binding one."),
             ("Evidence quality matters", "Clear, consistent, verifiable documents beat large bundles of weak evidence."),
             ("Translations and formats", "Many authorities set language, translation and file format rules. Follow them exactly."),
             ("Keep copies", "Keep copies of everything submitted, plus receipts and reference numbers.")],
  "checklist": ["Valid passport with required validity and blank pages", "Completed application form for the exact route", "Photographs meeting official specifications", "Evidence of purpose: itinerary, invitation, enrolment or employment as relevant", "Financial evidence in the format the authority requires", "Employment, study or business records where relevant", "Family and relationship evidence where relevant", "Translations by an accepted translator where required", "Fee payment method accepted by the official channel", "Copies of every document submitted"],
  "steps": ["Open the official checklist for your route.", "Tick items off as you prepare them.", "Check names and dates match across documents.", "Submit exactly what is asked, in the required format."],
  "faqs": [("Are these checklists complete for my route?", "No general checklist can be. Use this to prepare, then follow the official document list for your destination, nationality and route."),
           ("Should I submit extra documents?", "Submit what the authority asks for, well organised. Extra irrelevant material rarely helps and can obscure the evidence that matters.")]},
 "Frequently Asked Questions": {
  "img": "/assets/images/hero.webp", "alt": "Travellers in a modern airport terminal with a world route map",
  "intro": "Clear answers to the visa questions people ask most: categories, eVisas, documents, refusals, validity, and how to verify requirements officially.",
  "points": [("No worldwide list", "Each country runs its own immigration system, names and subclasses."),
             ("Purpose is not permission", "A category describes a purpose. Permission comes from a named route in a country."),
             ("Official figures only", "Fees and timelines are confirmed on government sources, never guessed."),
             ("No guaranteed outcomes", "Decisions rest solely with the destination immigration authority.")],
  "table": ("Quick answers at a glance", ["Question", "Short answer", "Read more"],
    [["One worldwide visa list?", "No, systems are national", "Visa Types catalogue"],
     ["Visa versus eVisa versus ETA?", "Permission, electronic issue, travel authorisation", "Formats and permits"],
     ["Visa guarantees entry?", "No, border officer decides", "Country pages"],
     ["Where to verify fees?", "Official authority only", "Visa Fees guide"]]),
  "steps": ["Find your destination country page.", "Match your purpose to a category.", "Read the named route guidance.", "Confirm everything officially before applying."],
  "faqs": [("What documents are generally needed?", "A valid passport, completed form, photographs, purpose evidence and supporting records where relevant. The exact list is set by the official authority for your route."),
           ("What if my application is refused?", "Read the refusal notice first. It usually explains reasons and whether appeal, review or a fresh application is available, with deadlines set by that country."),
           ("Should I apply early?", "As early as the destination allows for your route, while respecting any earliest application window. Avoid non-refundable bookings before a decision where possible.")]},
 "Travel Resources": {
  "img": "/assets/images/countries/france.webp", "alt": "France cityscape representing travel preparation resources",
  "intro": "Practical travel preparation resources: documents, insurance guidance, official links and checklists to use alongside your visa research.",
  "points": [("Documents ready", "Passport validity, copies and digital backups prepared before you travel."),
             ("Insurance understood", "Know what travel insurance covers and what some routes require, from official guidance."),
             ("Official links saved", "Keep your destination authority and embassy information reachable offline."),
             ("Conditions respected", "Know your visa validity, length of stay and conditions before departure.")],
  "table": ("Before you travel", ["Area", "Prepare", "Why"],
    [["Passport and visa", "Validity, blank pages, entry conditions", "Boarding and border checks"],
     ["Documents", "Copies of key evidence and bookings", "Questions at the border"],
     ["Money and payment", "Accepted payment methods and proof of funds if required", "Entry requirements"],
     ["Insurance", "Cover matching trip and route requirements", "Medical and disruption risk"],
     ["Official contacts", "Authority and embassy details saved", "Help if plans change"]]),
  "steps": ["Confirm visa validity and length of stay.", "Prepare documents and copies.", "Check insurance and entry requirements.", "Save official contacts before departure."],
  "faqs": [("Does travel insurance replace a visa?", "No. Insurance and immigration permission are separate. Some routes require insurance evidence, but it never substitutes for the correct visa."),
           ("What should I carry at the border?", "Your passport and visa, plus documents supporting your purpose, stay and onward plans, ready to explain your trip honestly.")]},
 "Visa Glossary": {
  "img": "/assets/images/categories.webp", "alt": "National passports used to explain visa terminology",
  "intro": "Plain-language definitions of common immigration terms: visa, eVisa, ETA, residence permit, sponsorship, dependant, settlement and more.",
  "points": [("Visa", "Permission to travel to a country for a stated purpose, usually requested before travel."),
             ("eVisa", "A visa issued electronically and linked to your passport, instead of a sticker."),
             ("ETA / eTA", "Electronic travel authorisation, usually for visa-exempt travellers, not a visa."),
             ("Residence permit", "Permission to live in a country for a period, often after arrival on a long-stay route."),
             ("Sponsorship", "Support from an employer, institution or person that some routes require, with duties attached."),
             ("Dependant", "A partner or child who may join or accompany a main applicant under route rules."),
             ("Settlement", "Permission to live in a country permanently, often called permanent residence."),
             ("Validity versus stay", "Validity is the entry window. Length of stay is how long you may remain after entry.")],
  "table": ("More terms explained", ["Term", "Plain meaning", "Watch out for"],
    [["Visa on arrival", "Visa issued at the border for eligible nationalities", "Eligibility and payment rules vary"],
     ["Multiple entry", "Enter more than once during validity", "Each stay still has a limit"],
     ["Biometrics", "Fingerprints and photo taken for identity", "Appointment rules are official"],
     ["Administrative review", "Asking the authority to recheck a decision error", "Deadlines are strict"],
     ["Overstay", "Remaining beyond permitted stay", "Serious future consequences"],
     ["Naturalisation", "Becoming a citizen through application", "Separate from settlement"]]),
  "steps": ["Find the term in your route guidance.", "Read the plain meaning here.", "Check how your destination defines it.", "Follow the official definition if they differ."],
  "faqs": [("Are these definitions legally binding?", "No. They are plain-language explanations. The legal meaning is set by each country immigration law and official guidance."),
           ("What is the difference between a visa and a permit?", "A visa generally allows travel for a purpose. A permit usually authorises residence, work or study for a period, often inside the country.")]},
}

def resource_cards(items, filterable=False):
    out = ""
    for t in items:
        info = RESOURCE_PAGES[t]
        attr = ' data-res-card' if filterable else ""
        out += (f'<article class="card"{attr}><img class="card-img" src="{info["img"]}" '
                f'width="720" height="450" alt="{esc(info["alt"])} for the {esc(t)} resource" loading="lazy" decoding="async">'
                f'<h3>{esc(t)}</h3><p>{esc(info["intro"])}</p>'
                f'<a class="more" href="/resources/{slugify(t)}/">Open resource →</a></article>')
    return f'<div class="cards">{out}</div>'

def build_resources(items, label):
    t = totals()
    goals = [
        ("Visit and travel", "/visa-types/travel-visitor/", "Holidays, family visits and short stays."),
        ("Study abroad", "/visa-types/student-education/", "School, university and research purposes."),
        ("Work abroad", "/visa-types/employment-work/", "Employment and skilled work routes."),
        ("Join family", "/visa-types/family-relationship/", "Partner, family and dependant purposes."),
        ("Business and invest", "/visa-types/business-commercial/", "Business visits and entrepreneurship."),
        ("Settle permanently", "/immigration/permanent-residency/", "Residence and settlement pathways."),
    ]
    goal_cards = "".join(
        f'<article class="card"><h3>{esc(a)}</h3><p>{esc(c)}</p>'
        f'<a class="more" href="{u}">Explore →</a></article>' for a, u, c in goals)
    cats = "".join(f'<a href="/visa-types/{c[1]}/">{c[0]}. {esc(c[2])} ({len(c[5])})</a>'
                   for c in data.CATEGORIES)
    guides = "".join(f'<a href="/guides/{slugify(g)}/">{esc(g)}</a>' for g in data.GUIDES)
    imm = "".join(f'<article class="card"><h3>{esc(g)}</h3>'
                  f'<p>Practical, accuracy-first guidance on {esc(g.lower())}, with official-source checks.</p>'
                  f'<a class="more" href="/immigration/{slugify(g)}/">Read →</a></article>'
                  for g in data.IMMIGRATION[:6])
    officials = "".join(
        f'<a href="{esc(u)}" rel="noopener" target="_blank">{esc(n)}: {esc(l)}</a>'
        for n, (l, u) in data.OFFICIAL_LINKS.items())
    glossary = "".join(
        f'<article class="card"><h3>{esc(a)}</h3><p>{esc(b)}</p></article>'
        for a, b in RESOURCE_PAGES["Visa Glossary"]["points"][:4])
    hub_faqs = [
        ("Which resource should I start with?",
         'Start with your <a href="/countries/">destination country page</a>, then use '
         '<a href="/resources/document-checklists/">Document Checklists</a> to prepare and '
         '<a href="/resources/visa-glossary/">Visa Glossary</a> for unfamiliar terms.'),
        ("Are fees and processing times listed here?",
         "Only where verified against the official authority. Otherwise resources explain "
         "how to find the current official figure, because amounts differ by nationality, "
         "route and application centre."),
        ("How are updates verified?",
         'Against official immigration authorities before publishing, with country, category '
         'and dates shown. See <a href="/resources/latest-visa-updates/">Latest Visa Updates</a>.'),
        ("Can resources guarantee my visa?",
         "No. Resources are general information to help you prepare. Decisions rest solely "
         "with the destination immigration authority."),
    ]
    faq_html, faq_schema = faq_block(hub_faqs, heading=False)
    body = f"""
<section class="hero page-hero resources-section" data-section="1">
<img class="hero-bg" src="/assets/images/guides.webp" srcset="/assets/images/guides-720.webp 720w, /assets/images/guides.webp 1200w" sizes="100vw" width="1200" height="675" alt="A real travel visa sticker inside a passport for application guidance" fetchpriority="high" decoding="async">
<div class="hero-shade" aria-hidden="true"></div>
<svg class="route-lines" viewBox="0 0 1200 420" preserveAspectRatio="none" aria-hidden="true"><path d="M-20 340 C 260 120, 520 380, 780 170 S 1120 90, 1240 150"/><path d="M-20 390 C 320 220, 620 420, 900 240 S 1140 170, 1240 210"/></svg>
<div class="wrap">
<p class="eyebrow">Resources</p>
<h1>Visa Resources: Checklists, Comparisons, Glossary and Updates</h1>
<p class="lead">Everything you need to prepare with confidence: {len(items)} resource pages,
{t['guides']} guides, {t['countries']} country pages and {t['categories']} purpose categories,
all accuracy-first with official-source guidance.</p>
<p><a class="btn gold" href="/resources/document-checklists/">Document Checklists</a>
<a class="btn" href="/countries/">Browse Countries</a></p>
<div class="hero-stats">
<div><b data-count="{len(items)}">{len(items)}</b><span>resource pages</span></div>
<div><b data-count="{t['guides']}">{t['guides']}</b><span>practical guides</span></div>
<div><b data-count="{t['countries']}">{t['countries']}</b><span>country pages</span></div>
<div><b data-count="{t['routes']}">{t['routes']}</b><span>named routes</span></div>
</div></div></section>

<section class="section resources-section" data-section="2"><div class="wrap">
<p class="eyebrow">Find a resource</p><h2>All {len(items)} Resources</h2>
<div class="search-card" style="margin:0 0 26px"><label for="resFilter">Filter resources</label>
<input type="search" id="resFilter" placeholder="Type checklist, glossary, updates, comparison..." aria-label="Filter resources">
<p class="form-note" id="resCount" style="margin-top:10px">Showing {len(items)} of {len(items)} resources.</p></div>
{resource_cards(items, filterable=True)}
</div></section>

<section class="section alt resources-section" data-section="3"><div class="wrap">
<p class="eyebrow">Start by goal</p><h2>What Are You Trying to Do?</h2>
<div class="cards">{goal_cards}</div>
</div></section>

<section class="section resources-section" data-section="4"><div class="wrap">
<p class="eyebrow">Popular destinations</p><h2>Country Guides People Start With</h2>
{country_cards(data.POPULAR_COUNTRIES)}
<p><a class="btn" href="/countries/">View all {t['countries']} countries</a>
<a class="btn" href="/resources/country-guides/">Country Guides resource</a></p>
</div></section>

<section class="section alt resources-section" data-section="5"><div class="wrap">
<p class="eyebrow">Purpose categories</p><h2>All {t['categories']} Visa Categories (A-T)</h2>
<figure class="section-media"><img src="/assets/images/categories.webp" srcset="/assets/images/categories-720.webp 720w, /assets/images/categories.webp 1200w" sizes="(max-width: 820px) 92vw, 1100px" width="1200" height="675" alt="Assorted national passports from different countries" loading="lazy" decoding="async"></figure>
<div class="link-grid">{cats}</div>
</div></section>

<section class="section resources-section" data-section="6"><div class="wrap"><div class="split">
<div class="split-text">
<p class="eyebrow">Prepare documents</p><h2>Document Checklists</h2>
<p>General preparation checklists for passport, forms, photographs, purpose evidence and
supporting records, with an interactive tick-off list. The official route checklist always
controls what you must submit.</p>
<ul class="check-list"><li>Passport and form first.</li><li>Purpose evidence matched to the route.</li>
<li>Translations and formats exactly as required.</li><li>Copies of everything kept safely.</li></ul>
<p><a class="btn primary" href="/resources/document-checklists/">Open Checklists</a></p>
</div>
{split_media("/assets/images/guides.webp", "Travel visa sticker in a passport, checked before applying", "/assets/images/guides-720.webp 720w, /assets/images/guides.webp 1200w")}
</div></div></section>

<section class="section alt resources-section" data-section="7"><div class="wrap">
<p class="eyebrow">Choose well</p><h2>Compare Visa Routes Fairly</h2>
<div class="table-wrap"><table><thead><tr><th scope="col">Criterion</th><th scope="col">Question</th><th scope="col">Official source</th></tr></thead>
<tbody>
<tr><td>Purpose</td><td>Does the route match your real purpose?</td><td>Route description</td></tr>
<tr><td>Eligibility</td><td>Do you meet every criterion with evidence?</td><td>Official eligibility list</td></tr>
<tr><td>Rights</td><td>Work, study and dependant conditions?</td><td>Route conditions</td></tr>
<tr><td>Future</td><td>Extension or settlement pathway?</td><td>Extension guidance</td></tr>
</tbody></table></div>
<p style="margin-top:18px"><a class="btn" href="/resources/visa-comparison/">Full Comparison Resource</a></p>
</div></section>

<section class="section resources-section" data-section="8"><div class="wrap">
<p class="eyebrow">Plain language</p><h2>Visa Glossary Highlights</h2>
<div class="cards">{glossary}</div>
<p><a class="btn" href="/resources/visa-glossary/">Full Glossary</a></p>
</div></section>

<section class="section alt resources-section" data-section="9"><div class="wrap">
<p class="eyebrow">Learn before you apply</p><h2>All {t['guides']} Practical Guides</h2>
<figure class="section-media"><img src="/assets/images/countries.webp" srcset="/assets/images/countries-720.webp 720w, /assets/images/countries.webp 1200w" sizes="(max-width: 820px) 92vw, 1100px" width="1200" height="675" alt="Airport departure board listing international flights to visa destinations" loading="lazy" decoding="async"></figure>
<div class="link-grid">{guides}</div>
</div></section>

<section class="section resources-section" data-section="10"><div class="wrap">
<p class="eyebrow">Longer journeys</p><h2>Immigration Pathways</h2>
<div class="cards">{imm}</div>
<p><a class="btn" href="/immigration/">All {t['immigration']} immigration topics</a></p>
</div></section>

<section class="section alt resources-section" data-section="11"><div class="wrap">
<p class="eyebrow">Official sources</p><h2>Verified Government Authorities ({t['official']})</h2>
<p class="lead">Primary references are official immigration authorities. These are linked
directly from country pages where verified, with no guessed URLs.</p>
<div class="link-grid">{officials}</div>
</div></section>

<section class="section resources-section" data-section="12"><div class="wrap">
<p class="eyebrow">How it works</p><h2>From Research to Official Application</h2>
<div class="steps">
<div class="step"><h3>Choose Destination</h3><p>Start with the country page for where you want to go.</p></div>
<div class="step"><h3>Choose Purpose</h3><p>Match your goal to a purpose category A to T.</p></div>
<div class="step"><h3>Find Named Route</h3><p>Identify the exact official route for that country.</p></div>
<div class="step"><h3>Prepare Documents</h3><p>Use checklists, then follow the official list exactly.</p></div>
<div class="step"><h3>Apply Officially</h3><p>Apply and pay only through official channels.</p></div>
</div></div></section>

<section class="section alt resources-section" data-section="13"><div class="wrap"><div class="split reverse">
<div class="split-text">
<p class="eyebrow">Updates and news</p><h2>Verified Before Published</h2>
<p>Visa rules change often, so updates and immigration news are only published after
checking the official immigration authority, with country, category and dates shown.
No invented announcements, ever.</p>
<p><a class="btn primary" href="/resources/latest-visa-updates/">Latest Visa Updates</a>
<a class="btn" href="/resources/immigration-news/">Immigration News Policy</a></p>
</div>
{split_media("/assets/images/countries/canada.webp", "Canada cityscape representing verified immigration updates")}
</div></div></section>

<section class="section resources-section" data-section="14"><div class="wrap">
<p class="eyebrow">Accuracy first</p><h2>Our Verification Promise</h2>
<div class="note blue"><p><strong>No invented fees, times or rules.</strong> {VERIFY}</p></div>
<div class="cards" style="margin-top:22px">
<article class="card"><h3>Editorial Policy</h3><p>How information is researched and verified against official authorities.</p><a class="more" href="/editorial-policy/">Read policy →</a></article>
<article class="card"><h3>Corrections Policy</h3><p>How to report an error and how verified corrections are applied.</p><a class="more" href="/corrections/">Read policy →</a></article>
<article class="card"><h3>Disclaimer</h3><p>General information only, not legal advice, decisions rest with authorities.</p><a class="more" href="/disclaimer/">Read disclaimer →</a></article>
</div></div></section>

<section class="section alt resources-section" data-section="15"><div class="wrap">
<p class="eyebrow">Questions</p><h2>Resource Questions</h2>
<div class="faq-list" style="max-width:860px">{faq_html}</div>
</div></section>

<section class="section resources-section" data-section="16"><div class="wrap">
<div class="cta-band">
<h2>Planning Your Next International Journey?</h2>
<p>Explore visa information and understand the requirements before applying.
Questions or corrections are welcome through the contact form.</p>
<a class="btn gold" href="/visa-types/">Explore Visa Options</a>
<a class="btn" href="/countries/">Browse Countries</a>
<a class="btn" href="/contact/">Contact Us</a>
</div></div></section>"""
    page("/resources/", "Visa Resources: Checklists, Glossary, Updates | WhyVisa.com",
         f"Visa resources hub: {len(items)} resource pages, document checklists, route "
         f"comparison, glossary, verified updates, {t['guides']} guides and official links.",
         body, crumbs=[("Resources", None)], schema=[faq_schema],
         index_type="Resources", keywords="visa resources checklists glossary updates comparison")

    for name in items:
        info = RESOURCE_PAGES[name]
        points = "".join(
            f'<article class="card"><h3>{esc(a)}</h3><p>{esc(b)}</p></article>'
            for a, b in info["points"])
        if "checklist" in info:
            lis = "".join(
                f'<label class="check-item"><input type="checkbox" data-check> '
                f'<span>{esc(x)}</span></label>' for x in info["checklist"])
            detail = (f'<p class="form-note" id="checkProgress">0 of {len(info["checklist"])} prepared.</p>'
                      f'<div class="check-grid">{lis}</div>'
                      '<div class="note" style="margin-top:18px"><p>The official document list '
                      'for your destination, nationality and route always controls. This general '
                      'checklist is for preparation only.</p></div>')
        else:
            head, cols, rows = info["table"]
            trs = "".join("<tr>" + "".join(f"<td>{esc(c)}</td>" for c in r) + "</tr>" for r in rows)
            detail = (f'<h3>{esc(head)}</h3><div class="table-wrap"><table><thead><tr>'
                      + "".join(f"<th scope=\"col\">{esc(c)}</th>" for c in cols)
                      + f"</tr></thead><tbody>{trs}</tbody></table></div>")
        steps = "".join(
            f'<div class="step"><h3>Step {i}</h3><p>{esc(s)}</p></div>'
            for i, s in enumerate(info["steps"], 1))
        related = "".join(f'<a href="/resources/{slugify(o)}/">{esc(o)}</a>'
                          for o in items if o != name)
        guide_links = "".join(f'<a href="/guides/{slugify(g)}/">{esc(g)}</a>'
                              for g in data.GUIDES[:6])
        faqs = list(info["faqs"]) + [
            ("Does this work the same in every country?",
             "No. Immigration law is national: names, criteria and procedures differ by "
             "country and route. Use this resource for the general picture, then confirm "
             "specifics officially for your destination."),
            ("Where can I verify the current rules?",
             'On the destination country official immigration authority, linked from our '
             '<a href="/countries/">country pages</a> where verified.'),
            ("Can WhyVisa.com guarantee an outcome?",
             "No. We provide general information only, not personalised legal advice, and "
             "decisions rest with the immigration authority."),
        ]
        faq_html, faq_schema = faq_block(faqs, heading=False)
        body = f"""
<section class="hero page-hero resources-section" data-section="1">
<img class="hero-bg" src="{info['img']}" width="1200" height="675" alt="{esc(info['alt'])}" fetchpriority="high" decoding="async">
<div class="hero-shade" aria-hidden="true"></div>
<div class="wrap">
<p class="eyebrow">Resources</p><h1>{esc(name)}</h1>
<p class="lead">{esc(info['intro'])}</p>
<p><a class="btn gold" href="/countries/">Browse Countries</a>
<a class="btn" href="/resources/">All Resources</a></p>
</div></section>

<section class="section resources-section" data-section="2"><div class="wrap">
<p class="eyebrow">Overview</p><h2>What Matters Most</h2>
<div class="cards">{points}</div>
</div></section>

<section class="section alt resources-section" data-section="3"><div class="wrap">
<p class="eyebrow">Detail</p><h2>{esc(name)} in Detail</h2>
{detail}
<div class="note" style="margin-top:22px"><p>{VERIFY}</p></div>
</div></section>

<section class="section resources-section" data-section="4"><div class="wrap">
<p class="eyebrow">Process</p><h2>How to Use This Resource</h2>
<div class="steps">{steps}</div>
</div></section>

<section class="section alt resources-section" data-section="5"><div class="wrap">
<p class="eyebrow">Destinations</p><h2>Start With Your Country</h2>
{country_cards(data.POPULAR_COUNTRIES[:4])}
<p><a class="btn" href="/countries/">View all {t['countries']} countries</a>
<a class="btn" href="/visa-types/">Browse {t['categories']} visa categories</a></p>
</div></section>

<section class="section resources-section" data-section="6"><div class="wrap">
<p class="eyebrow">Guides</p><h2>Related Practical Guides</h2>
<div class="link-grid">{guide_links}</div>
<h3 style="margin-top:30px">Other resources</h3>
<div class="link-grid">{related}</div>
</div></section>

<section class="section alt resources-section" data-section="7"><div class="wrap">
<p class="eyebrow">Questions</p><h2>{esc(name)} Questions</h2>
<div class="faq-list" style="max-width:860px">{faq_html}</div>
</div></section>

<section class="section resources-section" data-section="8"><div class="wrap">
<div class="cta-band">
<h2>Planning Your Next International Journey?</h2>
<p>Explore visa information and understand the requirements before applying.</p>
<a class="btn gold" href="/visa-types/">Explore Visa Options</a>
<a class="btn" href="/countries/">Browse Countries</a>
<a class="btn" href="/contact/">Contact Us</a>
</div></div></section>"""
        page(f"/resources/{slugify(name)}/", f"{name}: Visa Resource Guide | WhyVisa.com",
             f"{name}: {info['intro']}",
             body, crumbs=[("Resources", "/resources/"), (name, None)],
             schema=[faq_schema], index_type="Resources", keywords=name)


# ---------- visa category/type pages, combos, articles (25 Dec upgrade) ----------
def build_visa_page(v):
    vslug, title, cslug, entry, blurb = v
    cat = CAT[cslug]
    letter, _, cat_name, _, cat_blurb, entries = cat
    is_primary = data.CATEGORY_VISA_SLUGS[cslug] == vslug
    entry_cards = "".join(
        f'<article class="card entry" id="{slugify(e)}"><h3>{esc(e)}</h3>'
        f"<p>{entry_blurb(e, cat)}</p></article>" for e in entries) if is_primary else ""
    cat_arts = articles_for(visa_slug=vslug, limit=100)
    featured = [a for a in cat_arts if str(a.get("featured")).lower() == "true"]
    featured_html = article_section(f"Featured {title} Articles", featured[:4],
                                    f"/articles/category/{vslug}/")
    latest_html = article_section(
        f"Latest {title} Articles",
        [a for a in cat_arts if a not in featured[:4]][:8],
        f"/articles/category/{vslug}/")
    popular_pool = [a for a in sorted(cat_arts, key=lambda x: (
        str(x.get("featured")).lower() == "true", x.get("published", "")), reverse=True)
        if a not in cat_arts[:8]]
    popular_html = article_section(f"Popular {title} Articles", popular_pool[:4],
                                   f"/articles/category/{vslug}/")
    related_cats = "".join(
        f'<a href="/visas/{o[0]}/">{esc(o[1])}</a>' for o in data.VISA_PAGES
        if o[0] != vslug and (o[2] == cslug or
        data.CATEGORY_VISA_SLUGS[o[2]] == o[0]))[:1200]
    combo_links = "".join(
        f'<a href="/{code}/{vslug}/">{esc(combo["country"]["name"])} {esc(title)}</a>'
        for (code, vs), combo in sorted(COMBOS.items()) if vs == vslug)
    others = "".join(f'<a href="/visas/{o[0]}/">{esc(o[1])}</a>'
                     for o in data.VISA_PAGES if o[0] != vslug)
    faqs = [
        (f"Does every country offer a {title}?",
         "No. Visa names and availability are set country by country. Country-specific pages "
         "on WhyVisa.com exist only where catalogued named routes support them; otherwise "
         "check the destination official immigration authority."),
        (f"How much does a {title} cost and how long does it take?", VERIFY),
        (f"Who can apply for a {title}?",
         "Eligibility depends on the destination route: nationality, purpose, sponsorship, "
         "funds, qualifications and other official criteria. Confirm on the official source "
         "for your destination before applying."),
    ]
    faq_html, faq_schema = faq_block(faqs)
    sections = f"""
<h2>What is a {esc(title)}?</h2>
<p>{esc(blurb)} A {esc(title.lower())} is a purpose description in the {esc(cat_name)}
category (Category {letter}) of our worldwide catalogue. {esc(cat_blurb)} The exact route
name, subclass and rules differ by country, and some countries run several routes for this
purpose while others have none with this name.</p>
<h2>Who can apply?</h2>
<p>Applicants whose nationality and purpose match a route the destination actually offers.
Start from your destination <a href="/countries/">country page</a>, check its catalogued
named routes, then confirm eligibility on the official immigration authority.</p>
<h2>Eligibility and requirements</h2>
<ul><li>A genuine purpose that matches the route conditions.</li>
<li>A valid passport and identity documents.</li>
<li>Funds, sponsorship, enrolment or employment evidence where the route requires it.</li>
<li>Health and character requirements for longer stays, where they apply.</li>
<li>An intention to comply with validity and conditions.</li></ul>
<p>These are general headings, not a substitute for the official criteria for your route.</p>
<h2>Required documents</h2>
<p>Prepare documents only against the official checklist for your destination route.
General document groups are explained in our
<a href="/resources/document-checklists/">Document Checklists</a> resource.</p>
<h2>Application process</h2>
<ol><li>Confirm whether your nationality needs a visa for this purpose.</li>
<li>Identify the exact named route on the official authority website.</li>
<li>Prepare documents against the official checklist.</li>
<li>Apply through the official channel and attend biometrics or interview if required.</li>
<li>Track the decision through the official service.</li></ol>
<h2>Fees and processing times</h2>
<div class="note"><p><strong>Check the official authority.</strong> Fees and processing
times differ by destination, nationality and centre, and WhyVisa.com publishes no amount
or timeline until verified against the official source. Last reviewed by WhyVisa:
{data.LAST_REVIEWED}.</p></div>
<h2>Validity and conditions</h2>
<p>Validity period, entry type, work or study rights, extension options and dependant
rules are set by the destination route. Confirm them officially before travel; a visa
also does not guarantee entry, the border officer decides admission.</p>
<h2>Common rejection reasons</h2>
<p>Incomplete evidence, unclear purpose, insufficient funds or ties, and inconsistencies
are common themes worldwide. A refusal and any appeal or review rights come from the
official authority.</p>
<h2>Tips before you apply</h2>
<ul><li>Use only the official checklist for your exact route.</li>
<li>Keep dates, employment history and travel plans consistent.</li>
<li>Confirm the official fee before paying any third party.</li>
<li>Apply in good time without booking non-refundable travel first.</li></ul>"""
    timg, talt = topic_img(cslug)
    body = f"""<section class="hero page-hero"><img class="hero-bg" src="{timg}"
width="1200" height="675" alt="{esc(talt)} for a {esc(title.lower())} application"
fetchpriority="high" decoding="async"><div class="hero-shade" aria-hidden="true"></div>
<div class="wrap"><p class="eyebrow">Visas · Category {letter} {esc(cat_name)}</p>
<h1>{esc(title)}</h1>
<p class="lead">{esc(blurb)} Country availability, eligibility, documents, process and
official-source checks, without invented fees or times.</p></div></section>
<section class="section"><div class="wrap">
{featured_html}
{latest_html}
{popular_html}
<h2>{esc(title)} Guides</h2>
{sections}
{('<h2>All ' + esc(cat_name) + ' catalogue entries</h2><div class="entry-list">' + entry_cards + '</div>') if entry_cards else ''}
<h2>{esc(title)} by Country</h2>
<p>Country-specific pages exist only where catalogued named routes support them.</p>
{('<div class="link-grid">' + combo_links + '</div>') if combo_links else '<p>No country-specific pages are catalogued for this category yet. Start from the <a href="/countries/">country directory</a> and check the official authority.</p>'}
<h2>Related guides</h2>
<div class="link-grid"><a href="/guides/">All Visa Guides</a>
<a href="/resources/document-checklists/">Document Checklists</a>
<a href="/resources/visa-glossary/">Visa Glossary</a>
<a href="/articles/">Latest Articles</a></div>
<h2>Related categories</h2><div class="link-grid">{related_cats}</div>
<h2>Other visa categories</h2><div class="link-grid">{others}</div>
{faq_html}
<div class="cta-band"><h2>Find Your {esc(title)} Route</h2>
<p>Choose your destination, check its catalogued named routes, then verify
requirements on the official immigration authority.</p>
<a class="btn gold" href="/countries/">Browse Countries</a>
<a class="btn" href="{f'/articles/category/{vslug}/' if cat_arts else '/articles/'}">All {esc(title)} Articles</a></div>
</div></section>"""
    page(f"/visas/{vslug}/", f"{title}: Requirements, Process and Countries | WhyVisa.com",
         f"{title} guide: {blurb} Eligibility, documents, process, validity and "
         f"country-specific pages where named routes are catalogued.",
         body, crumbs=[("Visas", "/visas/"), (title, None)], schema=[faq_schema],
         index_type="Visa category", keywords=f"{title} {cat_name} " + " ".join(entries[:5]))

def build_combos():
    for (code, vslug), combo in sorted(COMBOS.items()):
        c, v, routes = combo["country"], combo["visa"], combo["routes"]
        name, title = c["name"], v[1]
        route_cards = "".join(
            f'<article class="card"><h3>{esc(name)} {esc(r)}</h3>'
            f'<p>Catalogued named route for {esc(name)}. Verify current status, eligibility, '
            f'fees and processing on the official authority.</p>'
            f'<a class="more" href="/{code}/{slugify(r)}/">Route guide →</a></article>'
            for r in routes)
        faqs = [
            (f"Which {title} routes does {name} offer?",
             f"Catalogued named routes for this purpose: {esc(', '.join(routes))}. Route "
             f"status changes, verify each route is open on the official source: "
             f"{official_link_html(name)}."),
            (f"How much is the {name} {title} and how long does it take?", VERIFY),
            ("Can approval be guaranteed?",
             "No. Decisions rest solely with the immigration authority. General information "
             "only, not personalised legal advice."),
        ]
        faq_html, faq_schema = faq_block(faqs)
        body = f"""<section class="section"><div class="wrap">
<div class="country-hero">
<img src="{country_img(c['slug'])}" width="720" height="360" alt="{esc(name)} landmark and cityscape" fetchpriority="high" decoding="async">
<div class="country-hero-shade" aria-hidden="true"></div>
<div class="country-hero-text">
<p class="eyebrow">{esc(name)} · {esc(title)}</p>
<h1>{esc(name)} {esc(title)}</h1>
<p class="lead">{esc(v[4])} Country-specific routes, requirements and official checks
for {esc(name)}.</p>
</div></div>
<p>Official source: {official_link_html(name)}. Last reviewed by WhyVisa: {data.LAST_REVIEWED}.</p>
<h2>Catalogued {esc(name)} routes for this purpose</h2>
<p>This page exists because our country-specific database records named {esc(name)} routes
for this purpose. It is a catalogue, not a guarantee a route is open today.</p>
<div class="cards">{route_cards}</div>
<h2>Eligibility and documents</h2>
<p>Eligibility and the document checklist are route-specific and set by {esc(name)}. Use
the route guides above and the official checklist; general document groups are explained
in <a href="/resources/document-checklists/">Document Checklists</a>.</p>
<h2>Application process</h2>
<ol><li>Confirm the exact route is open for your nationality and purpose.</li>
<li>Check eligibility against the official criteria.</li>
<li>Prepare documents to the official checklist.</li>
<li>Apply through the official channel; attend biometrics or interview if required.</li>
<li>Track the decision officially and comply with conditions if granted.</li></ol>
<h2>Fees and processing times</h2>
{fees_times_html(name)}
{article_section(f"Latest {name} {title} Articles",
                 [a for a in ARTICLES if code in a["countries"]
                  and (a.get("related_visa") == vslug or a.get("category") == vslug)],
                 f"/articles/country/{code}/")}
<h2>Related guides and resources</h2>
<div class="link-grid"><a href="/guides/visa-requirements/">Visa Requirements</a>
<a href="/guides/required-documents/">Required Documents</a>
<a href="/guides/visa-fees/">Visa Fees</a>
<a href="/guides/visa-processing-times/">Visa Processing Times</a>
<a href="/resources/document-checklists/">Document Checklists</a>
<a href="/articles/">Latest Articles</a></div>
<p><a class="btn" href="/{code}/">All {esc(name)} visa information</a>
<a class="btn" href="/visas/{vslug}/">{esc(title)} worldwide</a></p>
{faq_html}
</div></section>"""
        page(f"/countries/{code}/visas/{vslug}/", f"{name} {title}: Routes and Requirements | WhyVisa.com",
             f"{name} {title}: catalogued named routes ({', '.join(routes)}), eligibility "
             f"checks, documents, process and official source.",
             body, crumbs=[("Countries", "/countries/"), (name, f"/countries/{code}/"),
                           ("Visas", f"/countries/{code}/visas/"), (title, None)],
             schema=[faq_schema], index_type="Country visa",
             keywords=f"{name} {title} {' '.join(routes)}", og_image=country_img(c["slug"]))

def archive_body(title, lead, arts, default_country="", default_category=""):
    country_opts = ('<option value="">All countries</option>'
                    '<option value="global">Global articles</option>') + "".join(
        f'<option value="{c["code"]}"{" selected" if c["code"] == default_country else ""}>'
        f'{esc(c["name"])}</option>' for c in COUNTRIES)
    cat_opts = '<option value="">All categories</option>' + "".join(
        f'<option value="{v[0]}"{" selected" if v[0] == default_category else ""}>'
        f'{esc(v[1])}</option>' for v in data.VISA_PAGES)
    topics = sorted({t for a in ARTICLES for t in
                     (a.get("tags") if isinstance(a.get("tags"), list) else [])})
    topic_opts = '<option value="">All topics</option>' + "".join(
        f'<option value="{esc(t)}">{esc(t)}</option>' for t in topics)
    cards = "".join(article_card(a) for a in arts)
    return f"""<section class="section"><div class="wrap">
<p class="eyebrow">Articles</p><h1>{esc(title)}</h1>
<p class="lead">{esc(lead)}</p>
<div class="archive-tools">
<input type="search" id="artSearch" placeholder="Search articles…" aria-label="Search articles">
<select id="artCountry" aria-label="Filter by country">{country_opts}</select>
<select id="artCategory" aria-label="Filter by category">{cat_opts}</select>
<select id="artTopic" aria-label="Filter by topic">{topic_opts}</select>
<select id="artSort" aria-label="Sort articles">
<option value="new">Newest first</option><option value="old">Oldest first</option>
<option value="title">Title A to Z</option></select>
</div>
<p id="artCount" role="status"></p>
<h2>Latest Articles</h2><div class="article-grid" id="articleGrid">{cards}</div>
<p><button class="btn primary" id="artMore" type="button">Load More Articles</button></p>
<h2>How Articles Are Selected and Verified</h2>
<p>Every article here is published once, under one canonical URL, and then distributed
by relationship to its country, visa category, combo and guide pages. That keeps one
authoritative version instead of duplicate copies. Changeable facts such as fees,
processing times and eligibility are published only after checking an official
immigration authority; where a figure is not verified, the article says so and links
to the official source. Last reviewed by WhyVisa: {data.LAST_REVIEWED}.</p>
<p>Use the filters above to narrow by country, category or topic, or start from a hub:
destination first if you know where you are going, purpose first if you know why you
are travelling. General information only, not personalised legal advice, and approval
can never be guaranteed by anyone.</p>
<h2>Browse the Hubs</h2>
<div class="link-grid"><a href="/countries/">Countries</a>
<a href="/visa-types/">Visa Categories</a>
<a href="/guides/">Visa Guides</a>
<a href="/visa-news/">Visa News</a>
<a href="/immigration-updates/">Immigration Updates</a>
<a href="/resources/">Resources</a></div>
</div></section>"""

def build_articles():
    for a in ARTICLES:
        c = None if a.get("global") else BY_CODE[a["countries"][0]]
        v = VISA_BY_SLUG[a["related_visa"]]
        author = data.AUTHORS.get(a.get("author", "whyvisa-team"), data.AUTHORS["whyvisa-team"])
        body_html, toc = md_to_html(a["body_md"])
        # FAQ accordion: question + icon, answer in HTML, native details/summary
        def _faq_acc(m):
            return (f'<details class="faq-item" id="{m.group(1)}"><summary class="faq-q">'
                    f'<span>{m.group(2)}</span><span class="faq-icon" aria-hidden="true">+</span></summary>'
                    f'<div class="faq-a"><p>{m.group(3)}</p></div></details>')
        _parts = body_html.split('<h2 id="frequently-asked-questions">', 1)
        if len(_parts) == 2:
            _head, _rest = _parts
            _faq, _sep, _tail = _rest.partition("<h2")
            _faq = re.sub(r'<h3 id="([^"]+)">(.*?)</h3>\s*<p>(.*?)</p>', _faq_acc, _faq, flags=re.S)
            body_html = _head + '<h2 id="frequently-asked-questions">' + _faq + (_sep + _tail if _sep else "")
        # split FAQs out of body for schema (real FAQs only)
        faqs = []
        faq_part = a["body_md"].split("## Frequently asked questions", 1)
        if len(faq_part) == 2:
            for q, ans in re.findall(r"###\s+(.+?)\n\n(.+?)(?=\n###|\n## |\Z)", faq_part[1], re.S):
                faqs.append((q.strip(), html.unescape(re.sub(r"<[^>]+>", "", ans)).strip()))
        toc_html = ""
        if toc:
            toc_html = ('<nav class="toc toc-dropdown" aria-label="Table of Contents">'
                        '<details open><summary aria-label="Toggle Table of Contents">'
                        '<span>Table of Contents</span><span class="toc-arrow" aria-hidden="true"></span></summary><ul>'
                        + "".join(f'<li class="toc-l{lv}"><a href="#{hid}">{esc(t)}</a></li>'
                                  for lv, t, hid in toc) + "</ul></details></nav>")
        sources = a.get("sources", [])
        if isinstance(sources, str): sources = [sources]
        src_html = ""
        if sources:
            links = ""
            for src in sources:
                if "|" in src:
                    nm, url = src.split("|", 1)
                    links += (f'<li><a href="{esc(url.strip())}" rel="noopener" '
                              f'target="_blank">{esc(nm.strip())} ↗</a></li>')
            src_html = f"<h2>Official sources</h2><ul>{links}</ul>"
        share_url = BASE + a["url"]
        from urllib.parse import quote
        su, st = quote(share_url, safe=""), quote(a["title"], safe="")
        share = (f'<div class="share"><span>Share:</span>'
                 f'<a href="https://twitter.com/intent/tweet?url={su}&text={st}" rel="noopener" target="_blank">X</a>'
                 f'<a href="https://www.facebook.com/sharer/sharer.php?u={su}" rel="noopener" target="_blank">Facebook</a>'
                 f'<a href="https://wa.me/?text={st}%20{su}" rel="noopener" target="_blank">WhatsApp</a>'
                 f'<a href="https://www.linkedin.com/sharing/share-offsite/?url={su}" rel="noopener" target="_blank">LinkedIn</a></div>')
        related = (articles_for(visa_slug=a["related_visa"], exclude=a["slug"], limit=4)
                   if a.get("global") else
                   articles_for(country_code=c["code"], exclude=a["slug"], limit=4) or
                   articles_for(visa_slug=a["related_visa"], exclude=a["slug"], limit=4))
        schema = [{"@context": "https://schema.org",
                   "@type": "NewsArticle" if a.get("article_type") == "News" else "BlogPosting",
                   "headline": a["title"], "description": a.get("meta_description", ""),
                   "image": BASE + a["image"], "datePublished": a.get("published", ""),
                   "dateModified": a.get("updated", a.get("published", "")),
                   "author": {"@type": "Organization", "name": author["name"]},
                   "publisher": {"@type": "Organization", "name": "WhyVisa.com",
                                 "logo": {"@type": "ImageObject",
                                          "url": BASE + "/android-chrome-512x512.png"}},
                   "mainEntityOfPage": share_url,
                   "keywords": ", ".join(a.get("keywords", [])) if isinstance(a.get("keywords"), list) else a.get("keywords", "")}]
        if faqs:
            schema.append({"@context": "https://schema.org", "@type": "FAQPage",
                           "mainEntity": [{"@type": "Question", "name": q,
                                            "acceptedAnswer": {"@type": "Answer", "text": ans}}
                                           for q, ans in faqs]})
        mins = max(1, round(a["words"] / 200))
        body = f"""<section class="section"><div class="wrap article-wrap">
<p class="eyebrow">{'<span>Global article</span>' if a.get("global") else f'<a href="/{c["code"]}/">{esc(c["name"])}</a>'} ·
<a href="/visas/{v[0]}/">{esc(v[1])}</a></p>
<h1>{esc(a['title'])}</h1>
<p class="lead">{esc(a.get('excerpt',''))}</p>
<p class="article-byline">By <a href="/about/whyvisa-team/">{esc(author['name'])}</a> · Published {esc(a.get('published',''))}
· Updated {esc(a.get('updated',''))} · {mins} min read</p>
<figure class="section-media"><img src="{esc(a['image'])}" width="1200" height="675"
alt="{esc(a.get('alt', a['title']))}" fetchpriority="high" decoding="async"></figure>
<div class="article-layout"><aside class="article-sidebar">{toc_html}
<div class="toc"><h2>Popular Articles</h2><ul>{''.join(f'<li><a href="{x["url"]}">{esc(x["title"])}</a></li>' for x in ARTICLES[:4] if x["slug"] != a["slug"])}</ul></div>
<div class="toc"><h2>Newsletter</h2><p>Verified visa updates only. Prepare a signup
enquiry in the footer; nothing is sent or stored by this website.</p></div></aside>
<div class="article-body">{body_html}</div></div>
{src_html}
{share}
<p>{'' if a.get("global") else f'<a class="btn" href="/{c["code"]}/">{esc(c["name"])} visa information</a>'}
<a class="btn" href="/visas/{v[0]}/">{esc(v[1])} worldwide</a>
<a class="btn" href="/articles/">All articles</a></p>
{article_section("Related Articles", related, "/articles/")}
</div></section>"""
        page(a["url"], a.get("seo_title") or f"{a['title']} | WhyVisa.com",
             a.get("meta_description") or a.get("excerpt", ""), body,
             crumbs=([("Articles", "/articles/"), (v[1], f"/visas/{v[0]}/"),
                      (a["title"], None)] if a.get("global") else
                     [("Articles", "/articles/"), (c["name"], f"/{c['code']}/"),
                      (v[1], f"/{c['code']}/{v[0]}/" if (c["code"], v[0]) in COMBOS else f"/visas/{v[0]}/"),
                      (a["title"], None)]),
             schema=schema, index_type="Article",
             keywords=f"{a.get('focus_keyword','')} {'Global' if a.get('global') else c['name']} {v[1]}",
             og_type="article", og_image=a["image"])
    # archives: all, by country (only countries with articles), by category
    page("/articles/", "Visa Articles and Guides | WhyVisa.com",
         "Latest WhyVisa.com visa articles by country and category, with official-source "
         "checks and no invented fees or times.",
         archive_body("Visa Articles", "Country and category articles, newest first. "
                      "Filter by country, category or topic.", ARTICLES),
         crumbs=[("Articles", None)], index_type="Articles", keywords="visa articles guides")
    for code in sorted({a["countries"][0] for a in ARTICLES if not a.get("global")}):
        c = BY_CODE[code]
        arts = [a for a in ARTICLES if code in a["countries"]]
        page(f"/articles/country/{code}/", f"{c['name']} Visa Articles | WhyVisa.com",
             f"Latest {c['name']} visa articles and guides on WhyVisa.com.",
             archive_body(f"{c['name']} Visa Articles",
                          f"Articles about {c['name']} visas, newest first.", arts,
                          default_country=code),
             crumbs=[("Articles", "/articles/"), (c["name"], None)],
             index_type="Articles", keywords=f"{c['name']} visa articles")
    for vslug in sorted({a.get("category", "") for a in ARTICLES} |
                        {a.get("related_visa", "") for a in ARTICLES}):
        if vslug not in VISA_BY_SLUG: continue
        v = VISA_BY_SLUG[vslug]
        arts = articles_for(visa_slug=vslug, limit=100)
        page(f"/articles/category/{vslug}/", f"{v[1]} Articles | WhyVisa.com",
             f"Latest {v[1].lower()} articles and guides on WhyVisa.com.",
             archive_body(f"{v[1]} Articles", f"Articles about {v[1].lower()}s, newest first.",
                          arts, default_category=vslug),
             crumbs=[("Articles", "/articles/"), (v[1], None)],
             index_type="Articles", keywords=f"{v[1]} articles")


def listing_search(placeholder):
    return (f'<div class="archive-tools" style="grid-template-columns:1fr">'
            f'<input type="search" class="listing-search" placeholder="{esc(placeholder)}" '
            f'aria-label="Search articles on this page"></div>')

def build_explore_category(cat):
    """10 Explore categories (A-J): original name, description, count and
    /visa-types/<slug>/ URL unchanged; 9-section blog archive layout."""
    letter, cslug, name, icon, blurb, entries = cat
    vslug = data.CATEGORY_VISA_SLUGS[cslug]
    arts = articles_for(visa_slug=vslug, limit=100)
    featured = [a for a in arts if str(a.get("featured")).lower() == "true"]
    news = [a for a in arts if a.get("article_type") in ("News", "Update")]
    country_arts = [a for a in arts if not a.get("global")]
    popular = [a for a in sorted(arts, key=lambda x: (
        str(x.get("featured")).lower() == "true", x.get("published", "")), reverse=True)
        if a not in arts[:8]][:4]
    topics = "".join(f'<span class="pill">{esc(e)}</span> ' for e in entries[:14])
    guide_links = "".join(
        f'<a href="/guides/{slugify(g)}/">{esc(g)} '
        f'({sum(1 for a in ARTICLES if a.get("guide") == g)} articles)</a>'
        for g in data.GUIDES[:6])
    related = "".join(f'<a href="/visa-types/{o[1]}/">{esc(o[2])}</a>'
                      for o in data.CATEGORIES[:10] if o[1] != cslug)
    related += f'<a href="/visas/{vslug}/">{esc(VISA_BY_SLUG[vslug][1])} dedicated page</a>'
    faqs = [
        (f"Does every country offer {name} visas?",
         "No. Purpose categories are worldwide descriptions; actual routes, names and "
         "eligibility are set country by country. Check your destination country page "
         "and official authority."),
        ("What will it cost and how long will it take?", VERIFY),
        (f"Where are the latest {name} articles?",
         "In the featured and latest sections on this page, published through our "
         "article system with official sources. Categories with no articles yet hide "
         "those sections rather than showing dummy content."),
    ]
    faq_html, faq_schema = faq_block(faqs)
    timg, talt = topic_img(cslug)
    body = f"""<section class="hero page-hero"><img class="hero-bg" src="{timg}"
width="1200" height="675" alt="{esc(talt)} for {esc(name.lower())} visas"
fetchpriority="high" decoding="async"><div class="hero-shade" aria-hidden="true"></div>
<div class="wrap"><p class="eyebrow">Explore Categories · Category {letter}</p>
<h1>{esc(name)}</h1><p class="lead">{esc(blurb)}</p>
<p class="lead">{len(entries)} catalogue entries · {len(arts)} published articles</p>
{listing_search(f"Search {name} articles…")}</div></section>
<section class="section"><div class="wrap">
{article_section(f"Featured {name} Articles", featured[:4], f"/articles/category/{vslug}/")}
{article_section(f"Latest {name} Articles", [a for a in arts if a not in featured[:4]][:8], f"/articles/category/{vslug}/")}
{article_section(f"Latest {name} News", news[:4], f"/articles/category/{vslug}/")}
{article_section(f"Popular {name} Articles", popular, f"/articles/category/{vslug}/")}
<h2>Popular Guides</h2><div class="link-grid">{guide_links}</div>
<h2>Topics in {esc(name)}</h2><p>{topics}</p>
<div class="entry-list">{''.join(f'<article class="card entry" id="{slugify(e)}"><h3>{esc(e)}</h3><p>{entry_blurb(e, cat)}</p></article>' for e in entries)}</div>
{article_section(f"Country-Specific {name} Articles", [a for a in country_arts if a not in arts[:8]][:8],
                 f"/articles/category/{vslug}/")}
<h2>{esc(name)} by Country</h2>
<div class="link-grid">{''.join(f'<a href="/countries/{code}/visas/{vslug}/">{esc(combo["country"]["name"])} {esc(VISA_BY_SLUG[vslug][1])}</a>' for (code, vs), combo in sorted(COMBOS.items()) if vs == vslug) or '<a href="/countries/">Browse Countries</a>'}</div>
<h2>Related Categories</h2><div class="link-grid">{related}</div>
{faq_html}
<div class="cta-band"><h2>Explore {esc(name)} by Destination</h2>
<p>Choose your country, check its catalogued routes, then verify officially.</p>
<a class="btn gold" href="/countries/">Browse Countries</a>
<a class="btn" href="{f'/articles/category/{vslug}/' if arts else '/articles/'}">All Articles</a></div>
</div></section>"""
    page(f"/visa-types/{cslug}/", f"{name} Visas: Articles and Guide | WhyVisa.com",
         f"{name}: {blurb} {len(entries)} catalogue entries, featured and latest "
         f"articles, popular guides and country-specific articles.",
         body, crumbs=[("Visas", "/visas/"), (name, None)], schema=[faq_schema],
         index_type="Explore category", keywords=f"{name} " + " ".join(entries[:5]))

def build_guides():
    """13 guide URLs unchanged; each guide is a dynamic blog listing and the
    /guides/ archive shows thumbnail, description, article count, Explore."""
    cards = ""
    for g in data.GUIDES:
        arts = [a for a in ARTICLES if a.get("guide") == g]
        img = arts[0]["image"] if arts else "/assets/images/guides.webp"
        alt = arts[0].get("alt", g) if arts else "Person reviewing visa documents and a checklist"
        desc = TOPIC_INTRO.get(g, f"Practical, accuracy-first guidance on {g.lower()}, "
                                  f"with official-source checks at every step.")
        cards += (f'<article class="card article-card">'
                  f'<img class="card-img article-thumb" src="{esc(img)}" width="720" height="450" '
                  f'alt="{esc(alt)}" loading="lazy" decoding="async">'
                  f'<h3>{esc(g)}</h3><p>{esc(desc)}</p>'
                  f'<p class="article-meta">{len(arts)} published articles</p>'
                  f'<a class="more" href="/guides/{slugify(g)}/">Explore Guide →</a></article>')
    body = f"""<section class="section"><div class="wrap">
<p class="eyebrow">Visa Guides</p><h1>Visa Guides</h1>
<p class="lead">{len(data.GUIDES)} guides, each a dynamic listing of real published
articles. No dummy articles, no invented fees, times or rules.</p>
<h2>All {len(data.GUIDES)} Visa Guides</h2>
<div class="article-grid">{cards}</div>
</div></section>"""
    page("/guides/", "Visa Guides | WhyVisa.com",
         "13 visa guides on WhyVisa.com: application process, requirements, documents, "
         "fees, processing times, interviews, refusals and more.",
         body, crumbs=[("Guide", None)], index_type="Visa Guides", keywords="visa guides")
    for g in data.GUIDES:
        arts = [a for a in ARTICLES if a.get("guide") == g]
        featured = [a for a in arts if str(a.get("featured")).lower() == "true"]
        updates = [a for a in arts if a.get("article_type") in ("News", "Update")]
        popular = [a for a in sorted(arts, key=lambda x: (
            str(x.get("featured")).lower() == "true", x.get("published", "")), reverse=True)
            if a not in arts[:8]][:4]
        intro = TOPIC_INTRO.get(g, f"A practical guide to {g.lower()}: what it means, how "
                                   f"it usually works, and what to verify officially.")
        img = arts[0]["image"] if arts else "/assets/images/guides.webp"
        alt = arts[0].get("alt", g) if arts else "Person reviewing visa documents and a checklist"
        related = "".join(f'<a href="/guides/{slugify(o)}/">{esc(o)}</a>'
                          for o in data.GUIDES if o != g)
        faqs = [
            (f"What does the {g} guide cover?",
             f"{intro} Articles published under this guide also appear on their country, "
             "visa category and combo pages, so the same verified guidance is reachable "
             "from every relevant hub without duplicate pages."),
            ("Are fees and processing times included?",
             "Only after verification against an official immigration authority. Until then "
             "articles say so plainly and link to the official source instead of publishing "
             "an amount or timeline that could mislead an application."),
            ("Is this legal advice?",
             "No. WhyVisa guides are general information. Eligibility, documents and "
             "decisions are set by each destination immigration authority for your "
             "nationality, purpose and route."),
        ]
        faq_html, faq_schema = faq_block(faqs)
        body = f"""<section class="hero page-hero"><img class="hero-bg" src="{esc(img)}"
width="1200" height="675" alt="{esc(alt)}" fetchpriority="high" decoding="async">
<div class="hero-shade" aria-hidden="true"></div>
<div class="wrap"><p class="eyebrow">Visa Guides</p><h1>{esc(g)}</h1>
<p class="lead">{esc(intro)}</p>
<p class="lead">{len(arts)} published articles</p>
{listing_search(f"Search {g} articles…")}</div></section>
<section class="section"><div class="wrap">
{article_section(f"Featured {g} Articles", featured[:4], "/articles/")}
{article_section(f"Latest {g} Articles", [a for a in arts if a not in featured[:4]][:8], "/articles/")}
{article_section(f"Latest {g} Updates", updates[:4], "/articles/")}
{article_section(f"Popular {g} Articles", popular, "/articles/")}
<h2>How to Use This Guide</h2>
<p>Articles here are published through our article system and also appear on their
country, visa category and combo pages. Fees, processing times and eligibility are
never invented: check the official immigration authority linked in each article.
Last reviewed by WhyVisa: {data.LAST_REVIEWED}.</p>
{('<h2>Guide focus: ' + esc(g) + '</h2><p>' + esc(GUIDE_DETAIL[g]) + '</p>') if g in GUIDE_DETAIL else ''}
<h2>What to Check Before You Apply</h2>
<p>{esc(intro)} Immigration rules are national, so a general guide can explain the
concepts, document groups and decision points, but the binding criteria always come
from the destination route. Your nationality, residence status, purpose and length of
stay can each change the route, the evidence required and the application centre.</p>
<ol><li>Identify the exact named route for your destination and purpose.</li>
<li>Read the official eligibility criteria before gathering documents.</li>
<li>Prepare evidence against the official checklist, not a generic list.</li>
<li>Confirm the official fee and processing estimate before paying anyone.</li>
<li>Keep dates, employment history and travel plans consistent across forms.</li></ol>
<h2>Browse by Country and Category</h2>
<div class="link-grid"><a href="/countries/">Countries</a>
<a href="/visa-types/">Visa Categories</a>
<a href="/articles/">All Articles</a>
<a href="/resources/document-checklists/">Document Checklists</a>
<a href="/resources/visa-glossary/">Visa Glossary</a>
<a href="/visa-news/">Visa News</a></div>
{faq_html}
<h2>Related Guides</h2><div class="link-grid">{related}</div>
</div></section>"""
        page(f"/guides/{slugify(g)}/", f"{g}: Articles and Guide | WhyVisa.com",
             f"{g}: {intro}",
             body, crumbs=[("Guide", "/guides/"), (g, None)],
             schema=[faq_schema], index_type="Visa Guides", keywords=g, og_image=img)


def build_country_visa_indexes():
    for c in COUNTRIES:
        name, code = c["name"], c["code"]
        combos = [(vs, combo) for (cd, vs), combo in sorted(COMBOS.items()) if cd == code]
        cards = "".join(
            f'<article class="card"><h3>{esc(name)} {esc(combo["visa"][1])}</h3>'
            f'<p>Catalogued routes: {esc(", ".join(combo["routes"]))}.</p>'
            f'<a class="more" href="/countries/{code}/visas/{vs}/">Explore →</a></article>'
            for vs, combo in combos)
        routes = data.NAMED_ROUTES.get(name, [])
        faqs = [
            (f"Which visa do I need for {name}?",
             "It depends on your nationality, purpose and length of stay. A tourist, student, "
             "worker and family member from the same country can each need a different route, "
             "and some nationalities need only a travel authorisation. Start with your purpose "
             "above, then confirm on the official authority."),
            (f"Does {name} offer every visa category?",
             "No country offers every category in a worldwide catalogue. This index lists only "
             "country-specific pages supported by catalogued named routes. Where no route is "
             "catalogued, the official authority is the only reliable source."),
            (f"How much does a {name} visa cost and how long does it take?", VERIFY),
        ]
        faq_html, faq_schema = faq_block(faqs)
        route_links = "".join(
            f'<a href="/countries/{code}/{slugify(r)}/">{esc(name)} {esc(r)}</a>' for r in routes)
        body = f"""<section class="section"><div class="wrap">
<p class="eyebrow">{esc(name)} · Visas</p><h1>{esc(name)} Visa Options</h1>
<p class="lead">Country-specific visa pages exist only where catalogued named routes
support them. Official source: {official_link_html(name)}.
Last reviewed by WhyVisa: {data.LAST_REVIEWED}.</p>
{('<h2>Country-Specific Visa Pages</h2><div class="cards">' + cards + '</div>') if cards else '<div class="note"><p>No named routes are catalogued for this country yet. Explore purpose categories and check the official authority.</p></div>'}
{('<h2>Named routes</h2><div class="link-grid">' + route_links + '</div>') if route_links else ''}
<h2>Visa categories</h2>
<div class="link-grid">{''.join(f'<a href="/visas/{v[0]}/">{esc(v[1])}</a>' for v in data.VISA_PAGES[:10])}</div>
<h2>How to choose the right {esc(name)} visa</h2>
<p>Destination and nationality are different questions. {esc(name)} sets the routes, but
whether you need a visa at all, which documents you must show and where you apply depend
on your passport, residence status, purpose and length of stay. Work through the steps in
order and do not pay any third party before the official route, fee and checklist are
confirmed.</p>
<ol><li>Fix your purpose: visit, study, work, business, family, medical, transit or settlement.</li>
<li>Check whether your nationality needs a visa, an eVisa or a travel authorisation for {esc(name)}.</li>
<li>Open the catalogued route or category above and read its eligibility headings.</li>
<li>Confirm the current criteria, documents, fee and processing estimate on the official authority.</li>
<li>Apply only through the official channel and keep copies of everything submitted.</li></ol>
<h2>Fees, processing times and validity</h2>
{fees_times_html(name)}
<p>Validity, entry type, work or study rights and extension options belong to the specific
route, not to the country in general. A visa also does not guarantee entry: the border
officer decides admission on arrival.</p>
<h2>Related guides</h2>
<div class="link-grid"><a href="/guides/visa-requirements/">Visa Requirements</a>
<a href="/guides/required-documents/">Required Documents</a>
<a href="/guides/visa-fees/">Visa Fees</a>
<a href="/guides/visa-processing-times/">Visa Processing Times</a>
<a href="/resources/document-checklists/">Document Checklists</a>
<a href="/articles/">Latest Articles</a></div>
{article_section(f"Latest {name} Articles", articles_for(country_code=code),
                 f"/articles/country/{code}/")}
{faq_html}
<p><a class="btn" href="/countries/{code}/">All {esc(name)} visa information</a></p>
</div></section>"""
        page(f"/countries/{code}/visas/", f"{name} Visa Options | WhyVisa.com",
             f"{name} visa options: catalogued named routes, country-specific visa "
             f"pages, categories and official source.",
             body, crumbs=[("Countries", "/countries/"), (name, f"/countries/{code}/"),
                           ("Visas", None)],
             schema=[faq_schema], index_type="Country visas",
             keywords=f"{name} visa options routes")

def build_news_hubs():
    news = [a for a in ARTICLES if a.get("article_type") in ("News", "Update")]
    for url, title, lead in [
        ("/visa-news/", "Visa News",
         "Verified visa news only. An item appears here only after checking the "
         "official immigration authority, with publication and last-verified dates."),
        ("/immigration-updates/", "Immigration Updates",
         "Verified immigration updates only, checked against official authorities. "
         "No invented announcements.")]:
        if news:
            inner = f'<div class="article-grid">{"".join(article_card(a) for a in news)}</div>'
        else:
            inner = ('<div class="note blue"><p><strong>No verified news items yet.</strong> '
                     'We do not publish invented news. When an update is verified against '
                     'an official immigration authority it will appear here with its '
                     'country, category, publication date and last-verified date. '
                     f'Last reviewed by WhyVisa: {data.LAST_REVIEWED}.</p></div>'
                     '<p><a class="btn primary" href="/articles/">Read Latest Articles</a> '
                     '<a class="btn" href="/countries/">Browse Countries</a></p>')
        faqs = [
            ("How does WhyVisa verify visa news?",
             "An item is published only after checking the official immigration authority "
             "or another primary government source. The country, category, publication "
             "date, last-verified date and source link travel with the article."),
            ("Why is this page sometimes empty?",
             "Because invented announcements would mislead applicants. An honest empty "
             "state is better than unverified news, and the hub fills as verified updates "
             "are published through the article system."),
            ("Does a news item change my application?",
             "Only the official authority can say. Always re-check the current route "
             "criteria, fee and checklist officially before applying, travelling or "
             "paying any third party."),
        ]
        faq_html, faq_schema = faq_block(faqs)
        body = f"""<section class="section"><div class="wrap">
<p class="eyebrow">WhyVisa.com</p><h1>{esc(title)}</h1>
<p class="lead">{esc(lead)}</p>{inner}
<h2>What Counts as Verified News</h2>
<p>Policy announcements, fee changes, processing changes, new routes and entry-rule
changes are published here only when a primary official source supports them. Each
item keeps one canonical URL, appears on its country and category pages by
relationship, and carries publication and last-verified dates so readers can judge
currency. General guides live in <a href="/articles/">Articles</a> and
<a href="/guides/">Visa Guides</a>; this hub is reserved for genuine updates, which
is why it can be empty rather than padded with invented announcements.</p>
<p>Readers who need an answer today should not wait for a news item. Open the
destination country page, check the catalogued named routes for the purpose, then
confirm the live criteria on the official authority. That sequence is faster and
safer than relying on summaries, because nationality, residence status, purpose and
length of stay can each change which route and evidence apply.</p>
<h2>Browse by Destination and Purpose</h2>
<div class="link-grid"><a href="/countries/">Countries</a>
<a href="/visa-types/">Visa Categories</a>
<a href="/articles/">Latest Articles</a>
<a href="/resources/latest-visa-updates/">Latest Visa Updates Resource</a>
<a href="/editorial-policy/">Editorial Policy</a>
<a href="/corrections/">Corrections Policy</a></div>
{faq_html}
</div></section>"""
        page(url, ("Verified Visa News, Official Immigration Updates Guide"
                       if title == "Visa News" else
                       "Immigration Updates Verified Against Official Sources"),
             lead, body,
             crumbs=[(title, None)], schema=[faq_schema],
             index_type=title, keywords=title.lower())

def build_author_page():
    author = data.AUTHORS["whyvisa-team"]
    body = f"""<section class="section"><div class="wrap">
<p class="eyebrow">About · Author</p><h1>{esc(author['name'])}</h1>
<p class="lead">{esc(author['bio'])}</p>
<div class="prose-card"><p>WhyVisa Team is the editorial team behind WhyVisa.com,
not an individual adviser. We do not claim personal credentials, licences or
government affiliation. Articles are general information, verified against
official immigration authorities where changeable facts are concerned, with
last-reviewed dates shown. Decisions rest solely with each immigration
authority.</p>
<p><a class="btn primary" href="/articles/">Read Our Articles</a>
<a class="btn" href="/about/">About WhyVisa.com</a>
<a class="btn" href="/editorial-policy/">Editorial Policy</a></p></div>
{article_section("Latest Articles by WhyVisa Team", ARTICLES[:8], "/articles/")}
</div></section>"""
    page("/about/whyvisa-team/", "Meet the WhyVisa Team: Editorial Author Profile Page",
         "WhyVisa Team is the editorial team behind WhyVisa.com. Honest bio, "
         "verification policy and latest articles.",
         body, crumbs=[("About", "/about/"), ("WhyVisa Team", None)],
         index_type="Author", keywords="WhyVisa Team author")

# ---------- static pages ----------
def build_static():
    def simple(url, title, desc, h1, paras, crumbs_label):
        related_pages = [("About", "/about/"), ("Contact", "/contact/"),
                         ("Editorial Policy", "/editorial-policy/"),
                         ("Privacy Policy", "/privacy-policy/"),
                         ("Terms & Conditions", "/terms/"),
                         ("Disclaimer", "/disclaimer/"),
                         ("Corrections Policy", "/corrections/"),
                         ("Resources", "/resources/")]
        related = "".join(f'<a href="{u}">{esc(t2)}</a>'
                          for t2, u in related_pages if u != url)
        imgs = {"/editorial-policy/": ("/assets/images/guides.webp", "A real travel visa sticker inside a passport for application guidance"),
                "/privacy-policy/": ("/assets/images/categories.webp", "Assorted national passports from different countries"),
                "/terms/": ("/assets/images/countries.webp", "Airport departure board listing international flights to visa destinations"),
                "/disclaimer/": ("/assets/images/countries/united-kingdom.webp", "United Kingdom cityscape representing official immigration decisions"),
                "/corrections/": ("/assets/images/countries/canada.webp", "Canada cityscape representing verified corrections")}
        img, alt = imgs.get(url, ("/assets/images/hero.webp", "Travellers in a modern airport terminal"))
        body = f"""
<section class="hero page-hero"><img class="hero-bg" src="{img}" width="1200" height="675"
 alt="{esc(alt)}" fetchpriority="high" decoding="async"><div class="hero-shade" aria-hidden="true"></div>
<div class="wrap"><p class="eyebrow">WhyVisa.com</p><h1>{esc(h1)}</h1>
<p class="lead">{esc(desc)}</p></div></section>
<section class="section"><div class="wrap">
<div class="prose-card">{''.join(f"<p>{x}</p>" for x in paras)}
<h2>How This Applies Across WhyVisa.com</h2>
<p>WhyVisa.com covers 47 countries, 20 visa purpose categories, 370 catalogue entries
and 73 named country routes. Every country, category, guide and article page follows
the same accuracy rules: destination and nationality are distinguished, routes are
named only where catalogued, official immigration authorities are the primary
reference, and fees, processing times and eligibility are published only after
verification with a last-reviewed date. Where information is unverified, the page
says so instead of guessing.</p>
<p>Pages are organised as a hub and spoke system: countries, visa categories,
guides, articles, news and resources each have a hub, and every detailed page links
back to its parent and across to genuinely related pages. That structure is part of
accuracy, because a route page, a category page and a general guide answer different
questions and must not be copied into one another.</p>
<p>WhyVisa Team is the editorial author. No individual credentials, immigration
licences, ratings, reviews or government affiliation are claimed, and nothing on
this website is personalised legal advice. Decisions rest solely with each
destination immigration authority, and a visa does not guarantee entry.</p>
<p><a class="btn primary" href="/countries/">Browse Countries</a>
<a class="btn" href="/contact/">Contact Us</a></p></div>
<h2 style="margin-top:38px">Related pages</h2>
<div class="link-grid">{related}</div>
</div></section>"""
        page(url, title, desc, body, crumbs=[(crumbs_label, None)],
             index_type="Page", keywords=h1)
    build_about()
    build_contact()
    simple("/editorial-policy/", "Editorial Policy: How WhyVisa Verifies Visa Information",
           "How WhyVisa.com researches and verifies visa information.",
           "Editorial & Verification Policy", [
            "Primary references are official government immigration authorities. Country-specific "
            "routes are only named where catalogued from official route names; purpose categories "
            "are never presented as available in a country without that support.",
            "Fees, processing times and eligibility rules are published only after verification "
            "against the official source, with last-verified status shown. Until then, pages say "
            "so plainly and link to the official source instead of guessing.",
            "Visas, residence permits, work permits, travel authorisations and citizenship routes "
            "are distinguished clearly. Outdated information is corrected under the "
            '<a href="/corrections/">Corrections Policy</a>.',
            "Research starts from the destination and purpose, then the exact named route. "
            "Purpose categories in our catalogue are never presented as available in a country "
            "unless country-specific route data supports them, and destination country is "
            "always distinguished from applicant nationality because both affect the answer.",
            "AI-assisted tools may help draft, structure and check pages, but they do not "
            "invent sources. Changeable facts require an official reference and a "
            "last-reviewed date, and anything unverified is labelled as such instead of "
            "being presented as fact. WhyVisa Team is the editorial author; no individual "
            "credentials, licences or government affiliation are claimed.",
            "Update frequency follows risk: fees, processing times, eligibility and news are "
            "treated as changeable and re-verified before republication, while stable "
            "explanations of concepts and document groups are reviewed when official "
            "terminology changes. Readers can report errors through the corrections process."],
           "Editorial Policy")
    simple("/privacy-policy/", "Privacy Policy: What WhyVisa Collects and Your Choices", "WhyVisa.com privacy policy: what this information website collects, search privacy, and how policy changes are announced.",
           "Privacy Policy", [
            "WhyVisa.com is an information website. We do not sell personal data. Search terms "
            "entered on this site are processed in your browser against a static index.",
            "If analytics or contact-form tools are added, this policy will be updated to name "
            "them, what they collect and how to opt out, before they go live.",
            "Contact and newsletter forms on this site prepare an enquiry in your browser "
            "for you to copy into your preferred channel. The website does not send those "
            "messages itself, does not publish a direct email address, and does not store "
            "form contents on a server.",
            "External links go to official immigration authorities and other primary "
            "sources. Those sites have their own privacy policies, and following a link "
            "shares the usual technical information your browser sends to any website.",
            "For privacy questions, see <a href=\"/contact/\">Contact</a>. If analytics, "
            "advertising or embedded third-party tools are ever added, this policy will be "
            "updated first to name the provider, the data involved and the choices "
            "available to visitors."],
           "Privacy Policy")
    simple("/terms/", "Terms and Conditions: General Information Only | WhyVisa.com", "WhyVisa.com terms and conditions: general information only, not legal advice, verify requirements with official authorities.",
           "Terms & Conditions", [
            "Content on WhyVisa.com is general information about visa categories, routes and "
            "procedures. It is not legal advice and does not create an adviser-client relationship.",
            "Immigration rules change frequently. Always confirm current requirements, fees and "
            "processing times with the official immigration authority before applying, travelling "
            "or paying any third party.",
            "WhyVisa.com does not guarantee visa approval, processing speed or the availability "
            "of any route.",
            "Country, category, guide and article pages each have one canonical URL. "
            "Redirects from earlier URL styles exist for convenience and do not create "
            "separate content. Official authority links are provided for verification; "
            "WhyVisa.com is not affiliated with those authorities.",
            "Do not rely on a page summary alone for a decision that affects travel, "
            "study, work or family life. Read the official route criteria, keep copies "
            "of what you submit, and take regulated advice from a qualified adviser in "
            "the relevant jurisdiction where your circumstances require it."],
           "Terms & Conditions")
    simple("/disclaimer/", "Disclaimer: General Visa Information, Not Legal Advice", "WhyVisa.com disclaimer: general visa information only, not a government body or adviser, official decisions rest with authorities.",
           "Disclaimer", [
            "WhyVisa.com provides general visa and immigration information only. It is not a "
            "government body, law firm or immigration adviser, and nothing here is personalised "
            "legal advice.",
            "Official decisions rest solely with each country's immigration authority. Verify "
            "every requirement, fee and timeline on the official source linked from the relevant "
            '<a href="/countries/">country page</a>.',
            "A visa, eVisa, travel authorisation, residence permit and citizenship are "
            "different legal concepts. Pages distinguish them deliberately, and a route "
            "being catalogued here is not a promise that it is open, that you are "
            "eligible, or that entry will be granted on arrival.",
            "Fees and processing times are the most changeable facts in immigration "
            "information. Where WhyVisa has not verified a current figure against the "
            "official source, pages say so and direct you to that source rather than "
            "publishing an amount that could cause loss."],
           "Disclaimer")
    simple("/corrections/", "Corrections Policy: Report a Visa Information Error",
           "How to report an error on WhyVisa.com and how corrections are handled.",
           "Corrections Policy", [
            "Visa rules change, and accuracy matters more than pride. If you find an error, send "
            "the page URL, the incorrect statement and the official source showing the correct "
            "information via <a href=\"/contact/\">Contact</a>.",
            "Verified corrections are applied to the page and, where relevant, to the catalogue "
            "data behind it, so the same error does not reappear on related pages.",
            "A useful correction report names the page, quotes the statement, and links "
            "the official source that shows the current position, including any effective "
            "date. Reports based only on third-party blogs or agent claims are checked "
            "against primary sources before any change is made.",
            "Where a correction affects changeable facts, the last-reviewed date is "
            "updated with the page. Where information cannot be verified either way, it "
            "is flagged as unverified or removed rather than left presented as fact."],
           "Corrections Policy")

    body = """<section class="section"><div class="wrap">
<p class="eyebrow">Search</p><h1>Search WhyVisa.com</h1>
<p class="lead">Search 47 countries, visa categories, named routes, guides and articles. Results come from the WhyVisa catalogue and article index, and every result links to a country, category, guide or article page with official-source checks and no invented fees or processing times.</p>
<form action="/search/" method="get" role="search"><div class="search-grid" style="grid-template-columns:1fr auto">
<input type="search" id="searchInput" name="q" placeholder="Country, visa type, route or guide…" aria-label="Search">
<button class="btn primary" type="submit">Search</button></div></form>
<div id="searchResults" style="margin-top:26px"></div>
</div></section>"""
    page("/search/", "Search Visa Countries, Categories and Guides | WhyVisa", "Search countries, visa types, named routes and guides on WhyVisa.com.",
         body, crumbs=[("Search", None)], index_type="Search", keywords="search", noindex=True)

    body = """<section class="section"><div class="wrap" style="text-align:center">
<p class="eyebrow">404</p><h1>Page not found</h1>
<p class="lead">This page does not exist, it may have moved as the catalogue grows.</p>
<p><a class="btn primary" href="/">Back to homepage</a>
<a class="btn" href="/countries/">Browse countries</a>
<a class="btn" href="/visa-types/">Browse visa types</a></p>
</div></section>"""
    doc = page("/404/", "Page Not Found | WhyVisa.com", "The page you requested was not found on WhyVisa.com.",
               body, crumbs=[("Page Not Found", None)], index_type=None, noindex=True, canonical_tag=False)
    (ROOT / "404.html").write_text(doc, encoding="utf-8")
    shutil.rmtree(ROOT / "404", ignore_errors=True)
    pages.pop()  # 404 is a file, not a sitemap page

# ---------- build all ----------
def main():
    for d in GENERATED_DIRS + [c["code"] for c in COUNTRIES]:
        shutil.rmtree(ROOT / d, ignore_errors=True)
    build_home()
    build_countries()
    build_visa_types()
    build_combos()
    build_country_visa_indexes()
    build_articles()
    build_news_hubs()
    build_author_page()
    build_topics("guides", data.GUIDES, "Visa Guides")
    build_topics("immigration", data.IMMIGRATION, "Immigration")
    build_topics("resources", data.RESOURCES, "Resources")
    build_static()
    # search index, sitemap, robots, vercel config
    # compact index: must stay well under the deploy upload argument limit
    for it in search_index:
        it["url"] = rewrite_urls(it["url"])
    compact = []
    for it in search_index:
        e = {"title": it["title"], "url": it["url"], "type": it["type"]}
        kw = it.get("keywords", "")
        if kw and kw.lower() not in it["title"].lower():
            pass  # keywords omitted: deploy upload limit, titles carry search
        compact.append(e)
    (ROOT / "search-index.json").write_text(
        json.dumps(compact, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    # Technical SEO: sitemap with lastmod/priority (search page is noindex, excluded),
    # robots, favicon, web manifest, security headers. Canonicals, sitemap URLs and
    # internal links all use the same trailing-slash form.
    import datetime
    today = datetime.date.today().isoformat()
    def prio(u):
        depth = len([x for x in u.split("/") if x])
        return "1.0" if u == "/" else "0.9" if depth == 1 else "0.8" if depth == 2 else "0.7"
    # Split sitemaps under a sitemap index; every indexable canonical URL in
    # exactly one split, noindex/search/redirects excluded. Article lastmod
    # uses the article updated date; other pages use the build date.
    article_lastmod = {a["url"]: a.get("updated", today) for a in ARTICLES}
    def sitemap_group(u):
        seg = [x for x in u.split("/") if x]
        if u in article_lastmod:
            return "articles"
        if seg and seg[0] == "countries" and len(seg) == 2:
            return "countries"
        if seg and seg[0] == "countries":
            return "routes"
        if seg and seg[0] in ("visa-types", "visas"):
            return "categories"
        if seg and seg[0] == "guides":
            return "guides"
        if seg and seg[0] == "articles":
            return "articles"
        if seg and seg[0] in ("resources", "immigration", "visa-news",
                              "immigration-updates"):
            return "resources"
        return "pages"
    groups = {}
    for u, _ in pages:
        if u == "/search/":
            continue
        groups.setdefault(sitemap_group(u), []).append(u)
    for group, group_urls in sorted(groups.items()):
        urls = "".join(
            f"  <url><loc>{BASE}{u}</loc>"
            + (f"<lastmod>{article_lastmod[u]}</lastmod>" if u in article_lastmod else "")
            + f"<changefreq>weekly</changefreq><priority>{prio(u)}</priority></url>\n"
            for u in group_urls)
        (ROOT / f"sitemap-{group}.xml").write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + urls + "</urlset>\n", encoding="utf-8")
    latest_article = max(article_lastmod.values()) if article_lastmod else today
    index_entries = "".join(
        f"  <sitemap><loc>{BASE}/sitemap-{g}.xml</loc>"
        f"<lastmod>{latest_article}</lastmod></sitemap>\n" for g in sorted(groups))
    (ROOT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + index_entries + "</sitemapindex>\n", encoding="utf-8")
    print("Sitemaps: " + ", ".join(f"{g}={len(v)}" for g, v in sorted(groups.items())))
    (ROOT / "robots.txt").write_text(
        # /search/ stays crawlable so its noindex meta is seen; it is out of sitemaps.
        f"User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n",
        encoding="utf-8")
    (ROOT / "favicon.svg").write_text(FAVICON_SVG, encoding="utf-8")
    (ROOT / "site.webmanifest").write_text(
        json.dumps(MANIFEST, indent=2) + "\n", encoding="utf-8")
    redirects = [{"source": "/visas/", "destination": "/visa-types/", "permanent": True}]
    for c in COUNTRIES:
        redirects.append({"source": f"/countries/{c['slug']}/",
                          "destination": f"/countries/{c['code']}/", "permanent": True})
        redirects.append({"source": f"/{c['code']}/",
                          "destination": f"/countries/{c['code']}/", "permanent": True})
        for r in data.NAMED_ROUTES.get(c["name"], []):
            redirects.append({"source": f"/countries/{c['slug']}/{slugify(r)}/",
                              "destination": f"/countries/{c['code']}/{slugify(r)}/",
                              "permanent": True})
            redirects.append({"source": f"/{c['code']}/{slugify(r)}/",
                              "destination": f"/countries/{c['code']}/{slugify(r)}/",
                              "permanent": True})
    for (code, vslug) in sorted(COMBOS):
        redirects.append({"source": f"/{code}/{vslug}/",
                          "destination": f"/countries/{code}/visas/{vslug}/",
                          "permanent": True})
    for old, new in data.CATEGORY_VISA_SLUGS.items():
        if old in EXPLORE_SLUGS: continue
        redirects.append({"source": f"/visa-types/{old}/",
                          "destination": f"/visas/{new}/", "permanent": True})
    for a in ARTICLES:  # every earlier article URL style 301s to canonical
        if a["url"] != f"/articles/{a['slug']}/":
            redirects.append({"source": f"/articles/{a['slug']}/",
                              "destination": a["url"], "permanent": True})
        if not a.get("global"):
            redirects.append({
                "source": f"/{a['countries'][0]}/{a['related_visa']}/{a['slug']}/",
                "destination": a["url"], "permanent": True})
    # Dedupe by source, last wins: a named route slug can equal a combo slug
    # (sa/work-visa, uae/golden-visa); the combo page is the canonical target.
    redirects = list({r["source"]: r for r in redirects}.values())
    for r in redirects:  # explicit 301 (Vercel permanent:true emits 308)
        r.pop("permanent", None); r["statusCode"] = 301
    (ROOT / "vercel.json").write_text(json.dumps({
        "$schema": "https://openapi.vercel.sh/vercel.json", "cleanUrls": True,
        "trailingSlash": True, "redirects": redirects,
        "headers": [
            {"source": "/(.*)", "headers": [
                {"key": "X-Content-Type-Options", "value": "nosniff"},
                {"key": "Referrer-Policy", "value": "strict-origin-when-cross-origin"},
                {"key": "X-Frame-Options", "value": "SAMEORIGIN"},
                {"key": "Permissions-Policy",
                 "value": "camera=(), microphone=(), geolocation=(), payment=()"},
                {"key": "Content-Security-Policy",
                 "value": "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; font-src 'self'; form-action 'self'; base-uri 'self'; frame-ancestors 'self'"},
                {"key": "Cross-Origin-Opener-Policy", "value": "same-origin"}]},
            {"source": "/(styles.css|script.js|favicon.svg|favicon.ico|favicon-16x16.png|favicon-32x32.png|apple-touch-icon.png|android-chrome-192x192.png|android-chrome-512x512.png|site.webmanifest)",
             "headers": [{"key": "Cache-Control",
                          "value": "public, max-age=3600, must-revalidate"}]},
            {"source": "/assets/(.*)",
             "headers": [{"key": "Cache-Control",
                          "value": "public, max-age=86400, stale-while-revalidate=604800"}]},
            {"source": "/search/(.*)",
             "headers": [{"key": "X-Robots-Tag", "value": "noindex, follow"}]},
            {"source": "/404.html",
             "headers": [{"key": "X-Robots-Tag", "value": "noindex, follow"}]}]},
        indent=2), encoding="utf-8")
    entries = sum(len(c[5]) for c in data.CATEGORIES)
    print(f"Pages generated: {len(pages)} (+404.html)")
    print(f"Countries: {len(COUNTRIES)}  Categories: {len(data.CATEGORIES)}  "
          f"Purpose entries: {entries}  Formats: {len(data.FORMATS)}  Permits: {len(data.PERMITS)}  "
          f"Catalogue total: {entries + len(data.FORMATS) + len(data.PERMITS)}")
    print(f"Named routes: {sum(len(v) for v in data.NAMED_ROUTES.values())} "
          f"across {len(data.NAMED_ROUTES)} countries")
    print(f"Search index entries: {len(search_index)}")
    print(f"Visa pages: {len(data.VISA_PAGES)}  Combo pages: {len(COMBOS)}  "
          f"Articles published: {len(ARTICLES)}  Redirects: {len(redirects)}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
