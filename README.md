# WhyVisa.com

Worldwide visa information platform — country-specific visa information,
immigration guides, eligibility guidance, document checklists and official
government resources.

- **GitHub:** https://github.com/infothetahirabbas-gith/whyvisa.com
- **Hosting:** Vercel (project: `whyvisa-com`) — https://whyvisa-com.vercel.app/
- **Domain (intended):** https://whyvisa.com/

## Architecture

The governing Master Website Development Prompt was written for WordPress;
this is adapted to a **scalable data-driven static build for GitHub + Vercel**
(no WordPress). See `docs/master-prompt.md`.

- `data.py` — the three catalogue databases: 20 purpose categories A–T
  (325 entries), 73 country-specific named routes (12 countries), 20 visa
  formats + 25 permits/services (370 catalogue entries total), 47 countries.
- `build.py` — renders all pages (homepage, country directory + 47 country
  pages, named-route pages, visa-types index + 20 category archives,
  guides/immigration/resources, company pages, search, 404, sitemap).
- `styles.css` / `script.js` — premium responsive design, mega menus,
  mobile drawer, hero search, region filters, client-side search.
- `scripts/check.py` — QA gate (counts, unique titles, broken links/anchors,
  no fabricated fee/time patterns).
- `scripts/deploy_vercel.py` — deploy generated site files to Vercel production.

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
