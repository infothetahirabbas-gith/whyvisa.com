# WhyVisa.com — Governing Prompt & Catalogue Summary

Saved 2026-12-24 from the user's pasted **Worldwide Visa Master Catalogue** +
**Master Website Development Prompt — Worldwide Visa Information Platform**.

## Adaptation (important)

The prompt was written for WordPress. This project is **not WordPress**: it is a
scalable, data-driven **static build for GitHub + Vercel** (same pattern as
fly-aviation-agency). `data.py` holds the three catalogue databases (the
equivalent of the prompt's custom post types/taxonomies), `build.py` renders
every page from reusable templates, `scripts/check.py` is the QA gate, and
`scripts/deploy_vercel.py` deploys production. Adding a country/route/category
= one data entry + rebuild.

- GitHub: https://github.com/infothetahirabbas-gith/whyvisa.com
- Vercel project: `whyvisa-com` → https://whyvisa-com.vercel.app/
- Intended domain: whyvisa.com (not purchased/attached by this build)

## Core truth from the catalogue

There is **no single official worldwide list of every visa**. Each country has
its own immigration laws, subclasses and named routes; categories vary between
states (IOM). Do not treat the 370 entries as 370 universally available visas:
some overlap, some are permits/routes, some exist only in particular countries.

## Three databases

1. **Visa purpose categories** — 20 categories A–T, 325 entries (`data.CATEGORIES`)
2. **Country-specific named routes** — 73 routes, 12 countries (`data.NAMED_ROUTES`)
3. **Formats & permits/services** — 20 formats (Part 5) + 25 permits (Part 6)

370 = 325 + 20 + 25.

## Categories A–T

A Travel & Visitor (20) · B Business & Commercial (20) · C Religious &
Pilgrimage (10) · D Employment & Work (45) · E Freelance & Remote Work (10) ·
F Student & Education (27) · G Family & Relationship (20) · H Medical (13) ·
I Transit (10) · J Investment & Entrepreneurship (20) · K Permanent Residence
& Settlement (20) · L Diplomatic & Government (12) · M Media, Arts &
Entertainment (20) · N Research & Academic (13) · O Training & Exchange (12) ·
P Volunteer & Humanitarian (10) · Q Maritime & Aviation (10) · R Protection &
Exceptional Circumstances (12) · S Retirement & Long-Stay (10) · T Special
Professional & Household (11). Every entry is in `data.py` verbatim.

Part 5 formats: eVisa, Visa on Arrival, ETA, eTA, Embassy/Consular/Sticker
Visa, Electronic Travel Permit, Visa Waiver, Visa-Free Entry, Border Crossing
Card, Residence Visa, National Long-Stay, Schengen Short-Stay, Regional Visa,
Single/Double/Multiple-Entry, Re-Entry Visa/Permit.

Part 6 permits/services: residence/work/study permits, renewals, extensions,
status changes, citizenship routes, etc. (full list in `data.PERMITS`).

Part 7 named routes: USA (H-1B…E-2, 12), UK (Skilled Worker…High Potential
Individual, 7), Canada (Express Entry…PGWP, 6), Australia (Subclasses
189/190/482/485/491/500/600/820), New Zealand (4), Germany (EU Blue Card,
Opportunity Card, Skilled Immigration, Student Residence), UAE (Employment
Residence, Green/Golden Visa, Job Exploration), Saudi Arabia (Work, Family/
Business Visit, Tourist eVisa, Umrah, Hajj), Japan (4), Singapore (5),
Portugal (D1–D9 listed), France (Talent Passport, Student, Visitor, Seasonal
Worker, Working Holiday). Examples only — verify every route officially.

## Site structure (prompt §§2–19, as built)

- Header: logo, Home, Countries (mega, by region), Visa Types (mega, by
  group), Visa Guides, Immigration, Resources, About, Contact; search toggle;
  "Explore Visa Options" CTA. Dropdowns: hover + click, arrow rotation,
  Esc/outside close, keyboard-focusable buttons. Mobile drawer with nested
  `<details>` toggles.
- Countries: 47 by region — North America 3, Europe 15, Middle East 8,
  Asia 11, Oceania 3, Africa 7 — directory with region filter + country pages.
- Homepage: hero (nationality/destination/purpose search → country page),
  popular countries, category cards, how it works, latest-updates section
  (verification policy, **not** fabricated news), popular guides, searchable
  country directory, why-use, FAQ accordion, final CTA.
- Country template: intro, flag, purpose-category links, named routes where
  catalogued, requirements/documents/process, fees/times (honest verify
  wording), official links only where verified, FAQs, related guides.
- Named-route template: overview, who can apply, eligibility/qualification/
  financial/sponsorship checks, documents, process, fees, processing time,
  validity/extension/dependants, rejection reasons, FAQs, official reference,
  last-verified status.
- Visa Types index + 20 category archives (every entry anchored + explained);
  Guides index + 13; Immigration index + 10; Resources index + 8; About,
  Contact, Editorial Policy, Privacy, Terms, Disclaimer, Corrections; search
  (client-side index); 404; sitemap; robots; schema (WebSite/Organization/
  Breadcrumb/FAQ); breadcrumbs; canonical https://whyvisa.com/…
- Footer: 5 columns + bottom bar + back-to-top.
- Design: premium navy/teal/gold, one `styles.css` + `script.js`, no external
  images (gradients/flags/emoji), responsive, no horizontal overflow.

## Accuracy rules (prompt §17 — non-negotiable)

- Never invent visa categories, fees, processing times or eligibility rules.
- Never assume every visa type exists in every country; only display routes
  actually catalogued for that country.
- Verify country-specific routes through official government immigration sites;
  official links only where well-known/verified — never guessed URLs.
- Distinguish visas, residence/work permits, travel authorisations, citizenship.
- Display last-verified status; include official source links.
- Never guarantee approval; never present general information as legal advice.

Official references named in the prompt: US Department of State (all visa
categories), GOV.UK visas & immigration, Canada immigration & citizenship,
Australia visa listing, IOM.

## Build / QA / deploy

```bash
python3 build.py            # regenerate all pages
python3 scripts/check.py    # QA gate: counts, titles, links, anchors, no fabricated fees/times
python3 scripts/deploy_vercel.py   # Vercel production (whyvisa-com)
```
