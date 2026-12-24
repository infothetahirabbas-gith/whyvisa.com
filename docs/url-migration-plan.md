# WhyVisa.com URL Audit and Migration Plan

Audit date: 25 December 2026. Existing URLs were inventoried from the
generator (`build.py`), sitemap and internal links before migration.

## Canonical hub and spoke architecture

| Level | Canonical URL |
| --- | --- |
| Hubs | `/countries/` `/visa-types/` `/guides/` `/articles/` `/visa-news/` `/immigration-updates/` `/about/` `/contact/` |
| Country | `/countries/<code>/` for all 47 countries, centralized map `data.COUNTRY_CODES` (uk, usa, uae, sa, ca, au, de, fr, pk, in, and ISO-style codes for the rest) |
| Country visas index | `/countries/<code>/visas/` |
| Country plus visa | `/countries/<code>/visas/<visa-slug>/`, only where catalogued named routes support it (49 pages) |
| Named route | `/countries/<code>/<route-slug>/` (73 routes, 12 countries) |
| Explore category | Existing `/visa-types/<slug>/` for the 10 Explore categories A to J, names, descriptions and counts unchanged |
| Dedicated visa type | `/visas/<visa-slug>/` (28 pages) |
| Guide | Existing `/guides/<slug>/` (13 guides) |
| Article | One canonical by primary parent: guide-led `/guides/<guide>/<article>/`, category-led `/visa-types/<category>/articles/<article>/`, news `/visa-news/<article>/`, country-led `/countries/<code>/articles/<article>/` |
| Author | `/about/whyvisa-team/` (honest team bio, no invented credentials) |

## Redirect plan (301, generated into vercel.json)

- `/<code>/` to `/countries/<code>/` (47), so the short style also works.
- `/<code>/<visa-slug>/` to `/countries/<code>/visas/<visa-slug>/` (49 combos).
- `/<code>/<route-slug>/` and legacy `/countries/<long-slug>/<route>/` to
  `/countries/<code>/<route-slug>/` (73 each style).
- Legacy `/countries/<long-slug>/` to `/countries/<code>/` (47).
- `/visas/` hub to `/visa-types/`; legacy `/visa-types/<slug>/` for
  categories K to T to their `/visas/<visa-slug>/` pages (10). Explore
  categories A to J keep their URLs and are not redirected.
- `/articles/<slug>/` and `/<code>/<visa-slug>/<article-slug>/` to the
  article canonical URL for every published article.
- Guide URLs are unchanged and are not redirected.

## Internal linking

Breadcrumbs on every generated page, parent and child links between hubs,
countries, visas, combos, routes, guides and articles, related categories
and countries, and article cards linking to the one canonical article URL.
QA fails on broken internal links, broken anchors, old-style internal
links, missing essentials on published articles, em or en dashes, emojis,
public email, missing assets and fabricated fee or time patterns.

## Acceptance criteria

Country, category, guide, article, news and immigration-updates hubs exist;
canonicals are self-referencing; sitemap contains canonical URLs only;
search and archive filters work; news hubs show an honest empty state until
genuine verified news exists; no fake articles or news; last-reviewed date
and official source on changeable information.
