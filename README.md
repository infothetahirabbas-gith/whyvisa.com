# WhyVisa.com

Worldwide visa information platform, country-specific visa information,
immigration guides, eligibility guidance, document checklists and official
government resources.

- **GitHub:** https://github.com/infothetahirabbas-gith/whyvisa.com
- **Hosting:** Vercel (project: `whyvisa-com`), https://whyvisa-com.vercel.app/
- **Domain (intended):** https://whyvisa.com/

## Architecture

The governing Master Website Development Prompt was written for WordPress;
this is adapted to a **scalable data-driven static build for GitHub + Vercel**
(no WordPress). See `docs/master-prompt.md`.

- `data.py`, centralized data architecture: the three catalogue databases
  (20 purpose categories A-T, 325 entries; 73 country-specific named routes
  across 12 countries; 20 visa formats + 25 permits/services; 370 catalogue
  entries total; 47 countries) plus relationship maps: `COUNTRY_CODES`
  (short URLs like `/uk/`, `/usa/`, `/uae/`), `CATEGORY_VISA_SLUGS` and
  `VISA_PAGES` (`/visas/<slug>/` category and type pages),
  `ROUTE_VISA_SLUGS` (combo pages `/<code>/<visa-slug>/` only where
  catalogued named routes support them), `OFFICIAL_LINKS` (12 verified
  authorities), `AUTHORS` and `TAGS`.
- `content/articles/*.md`, the article publishing system: Markdown files
  with frontmatter (title, slug, image, excerpt, countries, category,
  related visa, author, dates, SEO fields, alt, sources, status, featured,
  tags). Drafts are excluded; future-dated articles publish at build time.
  See `docs/publishing-guide.md` for the exact daily workflow. This is a
  static data-driven CMS: publishing means adding an article file and
  running `make all`. There is no admin login panel.
- `build.py`, renders all pages (homepage, country directory + 47 short-code
  country pages, named-route pages, visas hub + 28 visa pages, 49 combo
  pages, article pages and archives, guides/immigration/resources, company
  pages, search, 404, sitemap, and 301 redirects in `vercel.json` from the
  old `/countries/<slug>/`, `/visa-types/...` and converted guide URLs).
  Adding a country, category, route or article needs data or content edits
  only, never template edits.
- `styles.css` / `script.js`, premium responsive design, mega menus,
  mobile drawer, hero search, region filters, client-side search.
- `scripts/check.py`, QA gate (counts, unique titles, broken links/anchors,
  no fabricated fee/time patterns, no emojis, meta/canonical/favicon/schema tags).
- `favicon.svg` / `manifest.webmanifest`, generated logo mark + web manifest.
- `docs/off-page-seo-plan.md`, off-page assets, templates and tracker
  (live backlinks: 0 until a brand contact email exists; no spam/fake links).

## Brand

Logo: navy-to-teal rounded mark with a white W over globe arcs and a gold
accent dot (inline SVG in header/footer, `favicon.svg` for icons).
Palette: deep navy `#0B1F3A`, teal `#0B7A75`, gold `#C9A227`.
**No emojis anywhere on the site** (owner order); icons are inline SVG.
Header labels: Visas / Guide / About / Contact. Responsive: desktop nav
above 1024px, drawer navigation on tablet/mobile, no horizontal overflow.
- `scripts/deploy_vercel.py`, deploy generated site files to Vercel production.

## Accuracy rules

Never invent categories, fees, processing times or eligibility. A route is
only named for a country when the catalogue lists it. Official links only
where verified. No approval guarantees; general information, not legal advice.

## Build & deploy

```bash
python3 build.py
python3 scripts/check.py
python3 scripts/deploy_vercel.py
```

Created 2026-12-24.
