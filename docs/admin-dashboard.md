# WhyVisa.com Publishing Dashboard (Local, Honest Equivalent)

There is **no login admin panel** on WhyVisa.com. The site is a static,
data-driven generator hosted on Vercel, so the honest equivalent of an
admin dashboard is this local publishing workflow. Nothing here claims a
server dashboard exists.

## Dashboard at a glance

| Area | Where it lives | How to change it |
| --- | --- | --- |
| Articles | `content/articles/*.md` | Add or edit a Markdown file, then `make all` |
| Article template | `content/articles/_template.md` | Copy it for every new article |
| Countries and short codes | `data.py` (`REGIONS`, `COUNTRY_CODES`) | Add data rows, then `make all` |
| Visa categories and types | `data.py` (`CATEGORIES`, `VISA_PAGES`) | Add data rows, then `make all` |
| Named routes and combos | `data.py` (`NAMED_ROUTES`, `ROUTE_VISA_SLUGS`) | Add data rows, then `make all` |
| Official sources | `data.py` (`OFFICIAL_LINKS`) | Only verified official URLs |
| Authors and tags | `data.py` (`AUTHORS`, `TAGS`) | Add registry entries |
| Redirects | Generated into `vercel.json` by `build.py` | Automatic from data |
| QA gate | `scripts/check.py` | Runs inside `make all` |
| Deploy | `scripts/deploy_vercel.py` | Runs inside `make all` |

## Article status handling

- `status: draft`: excluded from the build, archives, search and sitemap.
- `status: published` with a past or today `published` date: live after
  the next `make all`.
- Scheduled: `status: published` with a future `published` date. Excluded
  until a build runs on or after that date, so run `make all` on the
  publish day. Scheduling works at build time, not by a server clock.
- Files starting with `_` are templates and are always ignored.

## Canonical article URL

Every article canonical URL is `/articles/<slug>/`. Country pages, visa
category pages and country plus visa combo pages link to that canonical
URL. Global articles use `countries: [global]`; country-specific articles
list short country codes. Both appear automatically on their category
page, latest sections and archives; country-specific articles also appear
on their country and combo pages.

## Daily publishing workflow

1. Copy `content/articles/_template.md` to `content/articles/<slug>.md`.
2. Fill in all frontmatter fields and write the article. No invented fees,
   processing times, eligibility, news or sources. Official links only.
3. Run `make all` (build, QA, deploy).
4. Live-check the article at `https://whyvisa-com.vercel.app/articles/<slug>/`.
5. Commit and push to GitHub.

Full field-by-field instructions are in `docs/publishing-guide.md`.
