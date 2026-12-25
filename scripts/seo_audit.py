#!/usr/bin/env python3
"""WhyVisa A-Z SEO audit + scorecard over generated HTML.

Crawls every generated page, checks on-page/technical/schema/internal-link
elements, computes an actual per-page checklist score (points earned /
points applicable, scaled to 100) and writes:
  docs/seo-audit.md, docs/seo-metadata-sheet.csv,
  docs/seo-scorecard.md, docs/seo-scorecard.csv
No score is asserted without this calculation. Exit 1 if any indexable
page scores below 98 or a hard failure (broken link, duplicate title/meta,
missing canonical/H1) exists.
"""
import csv, html, json, pathlib, re, sys
from collections import Counter, defaultdict

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = "https://whyvisa.com"
sys.path.insert(0, str(ROOT))
import data

CODES = set(data.COUNTRY_CODES.values())
OFFICIAL_COUNTRIES = set(data.OFFICIAL_LINKS)

def url_of(p):
    rel = p.parent.relative_to(ROOT)
    return "/" if str(rel) == "." else f"/{rel}/"

def page_type(u):
    parts = [s for s in u.split("/") if s]
    if u == "/": return "Homepage"
    if u == "/404/": return "404"
    if parts == ["search"]: return "Search"
    if parts == ["countries"]: return "Country directory"
    if len(parts) == 2 and parts[0] == "countries" and parts[1] in CODES: return "Country page"
    if len(parts) == 3 and parts[0] == "countries" and parts[2] == "visas": return "Country visa index"
    if len(parts) == 4 and parts[0] == "countries" and parts[2] == "visas": return "Country visa combo"
    if len(parts) == 3 and parts[0] == "countries": return "Named route"
    if parts == ["visa-types"]: return "Category directory"
    if len(parts) == 2 and parts[0] == "visa-types": return "Visa category"
    if parts == ["visas"]: return "Visa directory"
    if len(parts) == 2 and parts[0] == "visas": return "Visa type"
    if parts == ["guides"]: return "Guides hub"
    if len(parts) == 2 and parts[0] == "guides": return "Guide hub"
    if len(parts) == 3 and parts[0] == "guides": return "Article"
    if parts == ["articles"]: return "Articles hub"
    if parts in (["visa-news"], ["immigration-updates"]): return "News hub"
    if len(parts) == 2 and parts[0] == "visa-news": return "News article"
    if parts == ["about"]: return "About"
    if len(parts) == 2 and parts[0] == "about": return "Author"
    if parts == ["contact"]: return "Contact"
    if parts[0] == "resources" and len(parts) == 1: return "Resources hub"
    if parts[0] == "resources": return "Resource page"
    if parts[0] == "immigration" and len(parts) == 1: return "Immigration hub"
    if parts[0] == "immigration": return "Immigration page"
    if parts[0] in ("editorial-policy", "privacy-policy", "terms", "disclaimer", "corrections"):
        return "Trust page"
    return "Page"

def strip_tags(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s)).strip()

def primary_keyword(u, title, h1):
    t = re.sub(r"\s*\|\s*WhyVisa\.com\s*$", "", title)
    t = re.split(r"[:]", t)[0].strip()
    return t.lower() if t else h1.lower()

def main():
    files = sorted(p for p in ROOT.rglob("*.html")
                   if "docs" not in p.parts and "scripts" not in p.parts)
    # 404.html lives at root; treat its URL as /404/
    pages = {}
    for p in files:
        u = "/404/" if p.name == "404.html" else url_of(p)
        pages[u] = p.read_text(encoding="utf-8")

    titles, metas = Counter(), Counter()
    parsed = {}
    for u, text in pages.items():
        title = html.unescape((re.search(r"<title>(.*?)</title>", text, re.S) or [None, ""])[1].strip())
        meta = html.unescape((re.search(r'name="description" content="(.*?)"', text) or [None, ""])[1])
        titles[title] += 1; metas[meta] += 1
        main_html = (re.search(r"<main[^>]*>(.*?)</main>", text, re.S) or [None, ""])[1]
        h1s = re.findall(r"<h1[^>]*>(.*?)</h1>", text, re.S)
        headings = [(int(l), strip_tags(t)) for l, t in
                    re.findall(r"<h([1-6])[^>]*>(.*?)</h\1>", text, re.S)]
        schemas, schema_ok = [], True
        for raw in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S):
            try:
                s = json.loads(raw); schemas.append(s.get("@type", "?"))
            except Exception:
                schema_ok = False
        imgs = re.findall(r"<img\b[^>]*>", text)
        alts = [ (re.search(r'alt="([^"]*)"', i) or [None, None])[1] for i in imgs ]
        links = re.findall(r'href="(/[^"#?]*)', text)
        main_links = re.findall(r'href="(/[^"#?]*)', main_html)
        ext_links = re.findall(r'href="(https?://[^"]+)"', text)
        parsed[u] = dict(
            title=title, meta=meta, h1s=[strip_tags(h) for h in h1s],
            headings=headings, schemas=schemas, schema_ok=schema_ok,
            canonical=(re.search(r'rel="canonical" href="([^"]+)"', text) or [None, ""])[1],
            robots=(re.search(r'name="robots" content="([^"]+)"', text) or [None, ""])[1],
            og_image=(re.search(r'property="og:image" content="([^"]+)"', text) or [None, ""])[1],
            words=len(strip_tags(main_html).split()),
            imgs=imgs, alts=alts, links=links, main_links=main_links,
            ext_links=ext_links, text=text, main=main_html,
            indexable="noindex" not in (re.search(r'name="robots" content="([^"]+)"', text) or [None, ""])[1],
        )

    # inbound internal links from <main> only (nav/footer excluded: orphan test)
    inbound = Counter()
    for u, d in parsed.items():
        for href in set(d["main_links"]):
            if href != u:
                inbound[href] += 1
    broken = []
    for u, d in parsed.items():
        for href in set(d["links"]):
            if href.startswith("//"): continue
            target = ROOT / href.strip("/")
            if not (target.is_file() or (target / "index.html").is_file()
                    or (ROOT / (href.strip("/") + ".html")).is_file()):
                broken.append(f"{u} -> {href}")

    rows, issues = [], defaultdict(list)
    for u in sorted(parsed):
        d = parsed[u]; ptype = page_type(u)
        checks = []  # (name, points, passed or None=inapplicable)
        def chk(name, pts, ok): checks.append((name, pts, ok))
        chk("title present", 4, bool(d["title"]))
        chk("title unique", 4, titles[d["title"]] == 1)
        chk("title 50-60 chars", 4, 50 <= len(d["title"]) <= 60)
        chk("meta present", 4, bool(d["meta"]))
        chk("meta unique", 4, metas[d["meta"]] == 1)
        chk("meta 140-160 chars", 4, 140 <= len(d["meta"]) <= 160)
        chk("canonical self-referencing", 5, None if u == "/404/" else d["canonical"] == BASE + u)
        chk("indexability correct", 3,
            d["indexable"] == (u not in ("/search/", "/404/")))
        chk("one H1", 5, len(d["h1s"]) == 1)
        levels = [l for l, _ in d["headings"]]
        skip = any(b > a + 1 for a, b in zip(levels, levels[1:]))
        chk("heading hierarchy no skips", 4, not skip and (not levels or levels[0] == 1))
        chk("breadcrumbs", 4, None if u == "/" else 'aria-label="Breadcrumb"' in d["text"])
        chk("schema present and valid JSON-LD", 5, bool(d["schemas"]) and d["schema_ok"])
        chk("breadcrumb schema", 3, None if u == "/" else "BreadcrumbList" in d["schemas"])
        expected = {"Homepage": "WebSite", "About": "AboutPage", "Contact": "ContactPage",
                    "Country directory": "CollectionPage", "Category directory": "CollectionPage",
                    "Visa category": "CollectionPage", "Article": "Article",
                    "News article": "NewsArticle", "Author": "ProfilePage",
                    "Articles hub": "CollectionPage", "Guides hub": "CollectionPage",
                    "Guide hub": "CollectionPage", "News hub": "CollectionPage",
                    "Resources hub": "CollectionPage", "Immigration hub": "CollectionPage",
                    "Resource page": "CollectionPage", "Immigration page": "CollectionPage"}
        exp = expected.get(ptype)
        if ptype == "Article":
            chk("type schema", 4, any(s in d["schemas"] for s in ("Article", "BlogPosting")))
        elif exp:
            chk("type schema", 4, exp in d["schemas"])
        else:
            chk("type schema", 4, "WebPage" in d["schemas"])
        chk("OG complete", 4, all(f'property="og:{k}"' in d["text"]
                                  for k in ("title", "description", "url", "type", "image")))
        chk("Twitter card", 2, 'name="twitter:card"' in d["text"])
        chk("OG image page-relevant", 3,
            bool(d["og_image"]) and (u == "/" or not d["og_image"].endswith("/assets/images/hero.webp")))
        chk("lang and viewport", 3, '<html lang="en">' in d["text"] and 'name="viewport"' in d["text"])
        chk("favicon and manifest", 2, 'rel="icon"' in d["text"] and 'rel="manifest"' in d["text"])
        chk("internal links in main >=5 unique", 5, len(set(d["main_links"])) >= 5)
        chk("not orphan (inbound main link)", 4, None if u == "/" else inbound[u] >= 1)
        chk("image alt text all present", 5, all(a for a in d["alts"]) if d["imgs"] else None)
        chk("image alt not generic-duplicated", 3,
            len([a for a in d["alts"] if a]) == len(set(a for a in d["alts"] if a))
            if len(d["imgs"]) > 3 else None)
        chk("image dimensions", 3,
            all('width="' in i and 'height="' in i for i in d["imgs"]) if d["imgs"] else None)
        chk("image loading strategy", 3,
            all(("loading=\"lazy\"" in i or "fetchpriority=\"high\"" in i) for i in d["imgs"])
            if d["imgs"] else None)
        chk("content depth >=300 words", 6, d["words"] >= 300)
        chk("direct-answer intro", 4, bool(re.search(r"<p[^>]*>.{80,}</p>", d["main"], re.S)))
        chk("clean URL trailing slash", 2, u.endswith("/"))
        chk("no em/en dash, emoji, public email", 4,
            "\u2014" not in d["text"] and "\u2013" not in d["text"]
            and "info.thetahirabbas" not in d["text"] and "mailto:" not in d["text"]
            and not [c for c in re.findall(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F]", d["text"])
                     if c not in ("\u2630", "\u2715")])
        needs_verified = ptype in ("Country page", "Country visa combo", "Named route",
                                   "Visa type", "Article")
        chk("last-verified/reviewed shown", 3,
            ("Last reviewed" in d["text"] or "Last verified" in d["text"] or "last verified" in d["text"])
            if needs_verified else None)
        country_name = None
        parts = [s for s in u.split("/") if s]
        if len(parts) >= 2 and parts[0] == "countries":
            country_name = next((n for n, c in data.COUNTRY_CODES.items() if c == parts[1]), None)
        chk("official authority link where verified", 3,
            any(data.OFFICIAL_LINKS[country_name][1] in d["text"] for _ in [0])
            if country_name in OFFICIAL_COUNTRIES else None)
        chk("FAQ schema matches visible FAQ", 2,
            ("FAQPage" in d["schemas"]) == ("faq-item" in d["text"]
                                            or "Frequently asked questions" in d["text"]))

        applicable = [(n, p, ok) for n, p, ok in checks if ok is not None]
        earned = sum(p for _, p, ok in applicable if ok)
        total = sum(p for _, p, _ in applicable)
        score = round(100 * earned / total, 1) if total else 0
        failed = [n for n, _, ok in applicable if not ok]
        for f in failed:
            issues[f].append(u)
        secondary = "; ".join(t for l, t in d["headings"] if l == 2)[:160]
        rows.append(dict(url=u, type=ptype, keyword=primary_keyword(u, d["title"],
                         d["h1s"][0] if d["h1s"] else ""), secondary=secondary,
                         title=d["title"], title_len=len(d["title"]), meta=d["meta"],
                         meta_len=len(d["meta"]), h1=d["h1s"][0] if d["h1s"] else "",
                         canonical=d["canonical"],
                         indexability="index" if d["indexable"] else "noindex",
                         schema=";".join(sorted(set(d["schemas"]))),
                         inbound=inbound[u], words=d["words"], score=score,
                         failed="; ".join(failed)))

    indexable = [r for r in rows if r["indexability"] == "index"]
    below = [r for r in indexable if r["score"] < 98]
    orphans = [r["url"] for r in indexable if r["url"] != "/" and r["inbound"] == 0]
    thin = [r for r in indexable if r["words"] < 300]
    title_ok = sum(1 for r in indexable if 50 <= r["title_len"] <= 60)
    meta_ok = sum(1 for r in indexable if 140 <= r["meta_len"] <= 160)
    dist = Counter()
    for r in indexable:
        dist["100" if r["score"] == 100 else "98-99.9" if r["score"] >= 98
             else "95-97.9" if r["score"] >= 95 else "90-94.9" if r["score"] >= 90
             else "below 90"] += 1

    docs = ROOT / "docs"; docs.mkdir(exist_ok=True)
    with open(docs / "seo-metadata-sheet.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["url", "type", "primary_keyword", "secondary_keywords", "seo_title",
                    "title_chars", "meta_description", "meta_chars", "h1", "canonical",
                    "indexability", "schema_types", "inbound_main_links", "words", "score"])
        for r in rows:
            w.writerow([r["url"], r["type"], r["keyword"], r["secondary"], r["title"],
                        r["title_len"], r["meta"], r["meta_len"], r["h1"], r["canonical"],
                        r["indexability"], r["schema"], r["inbound"], r["words"], r["score"]])
    with open(docs / "seo-scorecard.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["url", "type", "score", "failed_checks"])
        for r in sorted(rows, key=lambda x: x["score"]):
            w.writerow([r["url"], r["type"], r["score"], r["failed"]])

    issue_lines = "\n".join(f"| {k} | {len(v)} | {', '.join(v[:5])} |"
                            for k, v in sorted(issues.items(), key=lambda kv: -len(kv[1])))
    type_counts = Counter(r["type"] for r in rows)
    audit = f"""# WhyVisa SEO Audit (generated by scripts/seo_audit.py)

Generated from the built HTML in this repository. Scores are computed by
scripts/seo_audit.py from the checklist in docs/seo-scorecard.md; they are
internal checklist scores, not Google or AIOSEO scores, and no ranking or
AI Overview placement is promised.

## Numbers
- URLs audited: {len(rows)} ({len(indexable)} indexable, {len(rows)-len(indexable)} noindex)
- Broken internal links: {len(broken)}
- Orphan indexable pages (no inbound link from page body): {len(orphans)}
- Thin indexable pages (under 300 words in main): {len(thin)}
- Duplicate titles: {sum(1 for t, c in titles.items() if c > 1)}
- Duplicate meta descriptions: {sum(1 for m, c in metas.items() if c > 1)}
- Titles 50-60 chars: {title_ok}/{len(indexable)}
- Meta descriptions 140-160 chars: {meta_ok}/{len(indexable)}
- Score distribution: {dict(dist)}
- Indexable pages below 98: {len(below)}
- Minimum indexable score: {min((r['score'] for r in indexable), default=0)}

## Page types
{chr(10).join(f'- {k}: {v}' for k, v in sorted(type_counts.items()))}

## Issues by check (failed pages)
| Check | Pages | Examples |
|---|---|---|
{issue_lines if issue_lines else '| none | 0 | |'}

## Orphans
{chr(10).join('- ' + u for u in orphans) if orphans else 'None.'}

## Thin pages
{chr(10).join(f"- {r['url']} ({r['words']} words)" for r in thin) if thin else 'None.'}

## Broken internal links
{chr(10).join('- ' + b for b in broken[:50]) if broken else 'None.'}

## Notes
- Canonical domain is https://whyvisa.com (domain not yet attached; the
  Vercel URL serves the same build). See docs/seo-gsc-readiness.md.
- No hreflang: the site is English only with no genuine language or
  regional equivalents, so hreflang would be incorrect.
- Fees and processing times are never invented; pages direct readers to
  the official authority (12 verified authority links) with last-reviewed
  dates.
- Author is WhyVisa Team (editorial team). No individual credentials,
  licences, ratings or reviews are claimed.
"""
    (docs / "seo-audit.md").write_text(audit, encoding="utf-8")

    below_lines = "\n".join(f"| {r['url']} | {r['type']} | {r['score']} | {r['failed']} |"
                            for r in sorted(below, key=lambda x: x["score"]))
    scorecard = f"""# WhyVisa Internal SEO Scorecard (generated by scripts/seo_audit.py)

Checklist (points, inapplicable checks excluded per page): title present 4,
title unique 4, title 50-60 chars 4, meta present 4, meta unique 4, meta
140-160 chars 4, canonical self-referencing 5, indexability correct 3,
one H1 5, heading hierarchy 4, breadcrumbs 4, schema valid 5, breadcrumb
schema 3, type schema 4, OG complete 4, Twitter card 2, OG image
page-relevant 3, lang/viewport 3, favicon/manifest 2, internal links in
main 5, not orphan 4, image alt present 5, alt not duplicated 3, image
dimensions 3, image loading strategy 3, content depth 300+ words 6,
direct-answer intro 4, clean URL 2, no em/en dash/emoji/public email 4,
last-verified shown where applicable 3, official link where verified 3,
FAQ schema matches visible FAQ 2. Score = points earned / points
applicable x 100. This is an internal checklist, not an AIOSEO or Google
score.

## Distribution (indexable pages: {len(indexable)})
{chr(10).join(f'- {k}: {v}' for k, v in sorted(dist.items()))}
- Minimum: {min((r['score'] for r in indexable), default=0)}
- Below 98: {len(below)}

## Pages below 98 and exact failed checks
| URL | Type | Score | Failed checks |
|---|---|---|---|
{below_lines if below_lines else '| none | | | |'}
"""
    (docs / "seo-scorecard.md").write_text(scorecard, encoding="utf-8")

    print(f"URLs audited: {len(rows)} indexable {len(indexable)} noindex {len(rows)-len(indexable)}")
    print(f"Broken links: {len(broken)}  Orphans: {len(orphans)}  Thin: {len(thin)}")
    print(f"Duplicate titles: {sum(1 for t, c in titles.items() if c > 1)}  "
          f"Duplicate metas: {sum(1 for m, c in metas.items() if c > 1)}")
    print(f"Titles 50-60: {title_ok}/{len(indexable)}  Metas 140-160: {meta_ok}/{len(indexable)}")
    print(f"Score distribution: {dict(dist)}  Below 98: {len(below)}  "
          f"Min: {min((r['score'] for r in indexable), default=0)}")
    for k, v in sorted(issues.items(), key=lambda kv: -len(kv[1])):
        print(f"  ISSUE {k}: {len(v)} e.g. {v[:3]}")
    hard = broken or below
    return 1 if hard else 0

if __name__ == "__main__":
    sys.exit(main())
