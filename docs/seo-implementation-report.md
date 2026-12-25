# WhyVisa A-Z SEO Implementation Report

Date: 25 December 2026. Method: full crawl of generated HTML with
scripts/seo_audit.py before and after fixes, implementation in the
static generator (build.py), then a second crawl, QA gate, production
deploy and live cross-check. Internal checklist scores are computed by
the script; they are not Google or AIOSEO scores, and no ranking or AI
Overview placement is promised.

## Numbers first
| Measure | Before | After |
|---|---|---|
| URLs audited | 332 | 332 |
| Indexable URLs | 330 | 330 |
| Broken internal links | 0 | 0 |
| Orphan indexable pages | 1 | 0 |
| Thin indexable pages (under 300 words) | 82 | 0 |
| Duplicate titles / metas | 0 / 0 | 0 / 0 |
| Titles 50-60 chars | 72/330 | 330/330 |
| Meta descriptions 140-160 chars | 173/330 | 330/330 |
| Pages below 98 internal checklist | 330 | 0 |
| Minimum indexable score | 73.5 | 100 |
| Score distribution | 180 below 90, 145 at 90-94.9, 5 at 95-97.9 | 330 at 100 |

The two noindex pages (search and 404) are excluded from the indexable
score distribution. Their remaining checklist notes are content depth,
inbound links and generic OG image, which do not apply to noindex
utility pages.

## Issues found and fixed by type
- Heading hierarchy failed on all 332 pages: mega-menu, drawer and
  footer labels were h4 elements before the H1. They are now styled
  paragraphs, so every page starts at H1 with no skipped levels.
  Archive, guide, immigration, country-directory and country-visa
  card grids gained proper H2 section headings before their H3 cards.
- Titles: central normalisation in the page template shortens
  descriptive suffixes or adds a meaningful descriptor so every title
  lands at 50-60 characters, still unique (332 unique titles).
- Meta descriptions: trimmed at word boundaries or extended with
  accurate fragments so every meta lands at 140-160 characters, still
  unique.
- OG image was the generic hero on 209 pages. It now derives from the
  page hero image or a URL-mapped relevant image (country photo for
  country and route pages, category, guide or destination imagery
  elsewhere). Twitter card upgraded to summary_large_image.
- Thin content: 47 country visa indexes, 13 guide hubs, 14 article
  archives, 5 trust pages, 2 news hubs and the immigration hub gained
  genuine AEO content: direct-answer introductions, how-to-choose
  steps, verification guidance, related-hub links and real FAQs with
  matching FAQPage schema. Thin pages after: 0.
- Internal linking: combo pages and contact gained related-guide link
  grids; a template safety net adds related-hub links to any page with
  fewer than five unique body links. The author page is linked from
  article bylines and the footer. Orphans after: 0.
- Schema: typed per page (AboutPage, ContactPage, ProfilePage,
  CollectionPage with ItemList for hubs and directories, WebPage
  elsewhere, BlogPosting for articles), stable @id values for the
  organization, website and each webpage, FAQPage only where FAQs are
  visible. All JSON-LD parses in the audit.
- Image SEO: duplicate alt text removed by deduping featured, latest,
  popular and country-specific article sections, distinct flag-badge
  alt text in directories, and resource-card alt text naming the
  resource. All images keep dimensions, lazy loading below the fold
  and fetchpriority on heroes.
- E-E-A-T: editorial policy now covers research method, source
  selection, AI-assisted drafting disclosure, update frequency and
  corrections. Privacy, terms, disclaimer and corrections pages were
  expanded. Author remains WhyVisa Team with no invented credentials.
  Not-a-government and not-legal-advice clarity is sitewide.

## Technical SEO
- Sitemap index at /sitemap.xml with seven split sitemaps (pages 9,
  countries 47, categories 39, routes 170, guides 14, articles 29,
  resources 22; total 330). Redirects, noindex and search URLs are
  excluded. Article lastmod uses the article updated date.
- robots.txt points to the sitemap index; search stays crawlable so
  its noindex is seen, plus X-Robots-Tag noindex headers for /search/
  and /404.html.
- Canonicals are self-referencing on https://whyvisa.com, trailing
  slash consistent, 326 explicit 301 redirects preserved.
- Cache headers: versioned CSS/JS one hour, /assets/ one day with
  stale-while-revalidate, security headers unchanged.
- No hreflang: English only, no genuine language equivalents exist,
  so hreflang would be incorrect.
- Pagination is client-side load-more over statically rendered cards,
  so article content is crawlable without JavaScript. Filter and
  search states create no indexable parameter URLs.

## Performance lab checks (measured locally, not field data)
- Homepage HTML 93,772 bytes (15,907 gzipped), CSS 34,875, JS 16,925
  deferred, hero image about 64 KB, 126 images mostly lazy.
- Country page HTML 45,765 bytes (9,183 gzipped), first image 28,720.
- Category page HTML 46,325 bytes (8,137 gzipped).
- Article page HTML 38,230 bytes (7,660 gzipped).
- Search index 94,930 bytes, loaded only for search features.
- No Core Web Vitals field scores are claimed. LCP, INP and CLS must
  be measured in Search Console or PageSpeed Insights after the
  production domain is attached and real traffic exists.

## AEO, GEO and entity readiness
Direct-answer introductions, question-based FAQ headings, step lists,
comparison and checklist resources, consistent entity naming for
WhyVisa, countries, categories, routes and the 12 verified official
authorities, last-reviewed dates on changeable information, and
transparent editorial and corrections policies. No AI score is claimed
and AI Overview inclusion is not guaranteed.

## Deliverables
- docs/seo-audit.md: URL inventory summary, issues, orphans, thin pages.
- docs/seo-metadata-sheet.csv: every URL with type, primary and
  secondary keywords, title, meta, H1, canonical, indexability,
  schema types, inbound links, words and score.
- docs/seo-scorecard.md and docs/seo-scorecard.csv: checklist
  definition, distribution and per-page failed checks.
- docs/seo-gsc-readiness.md: Search Console and GA4 manual steps.
- scripts/seo_audit.py runs inside `make check` as a permanent gate.

## Outstanding manual items
- Attach whyvisa.com domain (owner spend and DNS decision).
- Search Console DNS verification and sitemap submission.
- GA4 measurement ID if wanted, with privacy policy updated first.
- Editorial growth: real articles for the 22 visa pages with none yet,
  and verified news items for the news hubs. No dummy content was
  created to fill them.
