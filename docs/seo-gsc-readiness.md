# WhyVisa Google Search Console and Analytics Readiness

Status on 25 December 2026: the site is technically ready, but the
production domain whyvisa.com is not yet bought or attached, and no
Google Search Console property, verification token or GA4 measurement ID
has been provided. Nothing has been fabricated: there is no fake
verification meta tag and no invented analytics ID in the code.

## Already implemented
- Canonical URLs on every page use https://whyvisa.com with trailing
  slash consistency across canonicals, sitemaps and internal links.
- Sitemap index at /sitemap.xml with split sitemaps: pages (9),
  countries (47), categories (39), routes (170), guides (14),
  articles (29), resources (22). Total 330 indexable URLs.
- robots.txt allows crawling and points to the sitemap index. The
  noindex search page stays crawlable so its noindex directive is seen,
  and it is excluded from every sitemap.
- 326 explicit 301 redirects from legacy and short URL styles to
  canonical URLs. No redirect chains were found in the audit crawl.
- Structured data: Organization and WebSite on the homepage, AboutPage,
  ContactPage, ProfilePage for WhyVisa Team, CollectionPage with
  ItemList for hubs and directories, WebPage for country, route and
  combo pages, BlogPosting for articles, FAQPage only where FAQs are
  visible, BreadcrumbList wherever breadcrumbs render.
- Internal SEO audit and scorecard: scripts/seo_audit.py, run by
  `make check`. Reports in docs/seo-audit.md, docs/seo-scorecard.md,
  docs/seo-metadata-sheet.csv and docs/seo-scorecard.csv.

## Manual steps once the domain is attached
1. Attach whyvisa.com to the Vercel project whyvisa-com and confirm
   HTTPS and the www to apex (or apex to www) redirect behaviour.
2. Create a Google Search Console domain property for whyvisa.com and
   verify by DNS TXT record at the registrar. DNS verification is
   preferred over a meta tag because it covers all subdomains.
3. Submit https://whyvisa.com/sitemap.xml in Search Console.
4. Inspect representative URLs: homepage, /countries/uk/,
   /visa-types/travel-visitor/, one combo page, one article.
5. Monitor Page Indexing, Core Web Vitals and Performance reports.
   Field Core Web Vitals data only exists after real traffic; no field
   scores are claimed before then.
6. If GA4 is wanted, provide the real measurement ID. It will be added
   with the privacy policy updated first, as the policy promises.
7. Re-run `make check` after any domain or template change and confirm
   canonicals still resolve to the production domain.

## Outstanding owner decisions
- Buy or attach whyvisa.com (spend and DNS are owner decisions).
- Provide GSC access or complete DNS verification.
- Decide on GA4 and provide the measurement ID if wanted.
- Editorial: 22 visa pages still have zero articles and the news hubs
  have zero verified news items. Sections stay hidden or honestly empty
  until real articles are published through content/articles/.
