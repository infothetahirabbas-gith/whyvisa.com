# WhyVisa.com Publishing Guide

WhyVisa.com uses an honest static, data-driven CMS. There is no admin login
panel and no database server. Articles are Markdown files in
`content/articles/`, and the build generates every article page, archive,
card section, search entry and sitemap URL automatically.

## Publish an article (daily workflow)

1. Copy `content/articles/_template.md` to a new file named after the slug,
   for example `content/articles/uk-tourist-visa-documents.md`.
2. Fill in every frontmatter field:
   - `title`, `slug` (unique, lowercase, hyphens)
   - `image` (existing path under `/assets/images/...`) and `alt`
   - `excerpt` (shown on cards)
   - `countries` (short codes from `data.COUNTRY_CODES`, for example `[uk]`;
     the first code decides the article URL). For a global article with no
     single country use `countries: [global]` (or empty) and optionally
     `scope: global`; it appears on the
     category page, latest sections and archives, not on one country or
     combo page. Country-specific articles appear on their country page,
     category page, combo page and latest sections automatically.
   - `category` and `related_visa` (visa slugs from `data.VISA_PAGES`,
     for example `tourist-visa`); the canonical article URL is always
     `/articles/<slug>/`, and country, category and combo pages link to it
   - `author` (registry key in `data.AUTHORS`, currently `whyvisa-team`)
   - `published` and `updated` dates (`YYYY-MM-DD`)
   - `seo_title`, `meta_description` (60 to 160 characters),
     `focus_keyword`, `keywords`
   - `sources` (official authority only, format `Name|https://official-url/`)
   - `status`: `draft`, `published`, or a future `published` date for
     scheduled publishing
   - `featured`: `true` or `false`
   - `tags` (from `data.TAGS` where possible)
3. Write the body in Markdown: `##` and `###` headings (they become the
   table of contents), `-` lists, `**bold**`, `[text](/uk/tourist-visa/)`
   links. Add a `## Frequently asked questions` section with `###` questions
   only when the questions and answers are real and accurate.
4. Accuracy rules: never invent fees, processing times, eligibility rules,
   articles or sources. Fees and times sections must tell readers to check
   the official authority, with the official link in `sources` and a
   last-reviewed date in the text. No emojis. No em or en dashes. No public
   email address.
5. Build, QA and deploy:

```bash
make all
```

That runs `build.py`, `scripts/check.py` and the Vercel deploy. Then commit
and push to GitHub.

## Draft and scheduled articles

- `status: draft` articles are excluded from the build completely.
- Scheduled articles use `status: published` with a future `published`
  date. They are excluded until a build runs on or after that date, so
  scheduling works at build time: run `make all` on the publish day.
- Files starting with `_` (like `_template.md`) are always ignored.

## Where the article appears automatically

- Its own canonical page at `/articles/<slug>/` with breadcrumb, featured
  image, author, dates, reading time, table of contents, official sources,
  share links, related articles and Article schema.
- Latest articles on the homepage.
- The country page, visa category page and country plus visa combo page
  when the country and category match (empty sections are hidden).
- Every visa category page is a dynamic blog listing from one reusable
  template: breadcrumbs, hero, featured articles (`featured: true`), latest
  articles in 4-column cards (2 tablet, 1 mobile), popular articles
  (featured first, then newest, excluding the featured row), related
  categories and FAQ. Categories with no articles yet hide the article
  sections instead of showing dummy content.
- `/articles/` plus `/articles/country/<code>/` and
  `/articles/category/<visa-slug>/` archives with search and filters.
- Site search index and `sitemap.xml`.

## Adding a country, category or route

- Country: add it to `data.REGIONS`, give it a unique code in
  `data.COUNTRY_CODES`, add a country image and flag, and an official link
  in `data.OFFICIAL_LINKS` only when verified. The short URL page, cards,
  dropdowns, search and redirects are generated automatically.
- Visa category or type: add a row to `data.VISA_PAGES` (and a category to
  `data.CATEGORIES` plus `data.CATEGORY_VISA_SLUGS` for a new category).
- Named route: add it to `data.NAMED_ROUTES`, and map it in
  `data.ROUTE_VISA_SLUGS` to create or join a combo page. Combo pages are
  generated only where catalogued named routes support them.
- No template edits are needed for any of the above.
