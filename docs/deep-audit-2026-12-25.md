# WhyVisa Deep Audit, 25 December 2026

Scope: all 332 generated HTML files (331 pages + 404), templates, content
duplication (8-word shingle similarity within templates), UX, forms, search,
trust/legal, conversion, technical weight, accessibility, external official
links, internal link depth and anchors, sitemap/canonical consistency,
content and business gaps. Live site: https://whyvisa-com.vercel.app/

## Numbers first

- Issues found: 28 (critical 1, major 10, minor 17)
- Fixed in this pass: 13 fully, 1 partly (issue 5)
- Remaining: 14, of which owner-only: domain, Search Console, GA4, social
  profiles, contact inbox decision, newsletter backend decision
- QA after fixes: broken links 0, broken anchors 0, orphans 0, thin pages 0
  by the SEO gate, internal SEO score 330/330 at 100, emojis 0, em/en dash 0,
  public email 0

## Evidence snapshot

- Template median main-content words: home 2185, country 1069 (47 pages),
  category 1183 (10), visa page 1219 (28), named route 639 (73), combo 387
  (49), guide 489 after fix (13, was 415), article 583 (13), immigration 386
  after fix (11, was 322), country visas index 484 (47), resource 532 (8)
- Duplication median similarity: country 0.55, country visas index 0.70,
  named route 0.49 (max pair 0.88, Canada IEC vs PGWP), combo 0.45 (max
  0.76), visa page 0.50 (max 0.74 Hajj vs Umrah), guide 0.51 after fix (was
  0.70), category 0.21
- Internal link depth from home: depth 1 = 123 pages, depth 2 = 194,
  depth 3 = 13 articles, unreached = 404 only. Sitemap 330 = indexable 330,
  exact match. Canonicals self-referencing except the 404 defect fixed below
- Weight: homepage HTML 91 KB, largest other page 62 KB, CSS 34 KB, JS 16 KB
  deferred, search index 92 KB, all assets 2.03 MB in 102 files, largest
  image 62 KB, 758 img tags all with alt, dimensions and loading strategy
- External links: only 12 unique, all official authorities. Curl check:
  7 returned 200, 5 returned 403/400 bot protection (US State, Saudi eVisa,
  France-Visas, Germany, Japan MOFA), which is not proof of a broken link;
  verify in a browser before changing any official URL

## Issues list

### Critical

1. [FIXED] Reflected XSS in search. The search page and header autocomplete
   injected the raw query and index titles into innerHTML, so a crafted
   /search/?q= link could run script in a visitor browser. All query, title,
   type and URL output is now HTML-escaped in script.js.

### Major

2. [FIXED] Hero search wasted a redirect hop and ignored two of its three
   inputs. It sent visitors to short-code URLs that 301 to canonical, and
   purpose/nationality had no effect unless a combo existed. It now goes
   directly to the canonical combo, or to the country page purpose section
   anchor, and nationality is carried through with an explanation note on
   the destination page.
3. [FIXED] Search was exact-phrase substring only. Multi-word queries in the
   wrong order, and natural queries like "uk tourist", returned zero.
   Search now tokenises, ranks title matches, expands uk/usa/uae/america/
   britain synonyms, and falls back to best partial matches instead of a
   dead end. Verified: "canada student" returns the Canada student combo
   first; "uk tourist" returns Tourist Visa and UK pages instead of zero.
4. [FIXED, REMOVED] Newsletter form on all 332 pages collected an email and
   then told the visitor nothing was sent or stored. That is a conversion
   dead end and a trust cost on every page. Removed sitewide and replaced
   with honest links to Latest Articles, Visa News and Immigration Updates.
   Email inputs sitewide fell from 334 to the 2 contact forms. Re-add only
   with a real backend and consent handling.
5. [PARTLY FIXED] Template duplication. Guide hubs were 0.70 median
   similarity at 415 median words and immigration topics were near-identical
   322-word pages. Added unique topic-specific content to all 13 guides and
   all 10 immigration topics: guide similarity fell to 0.51, immigration
   median rose to 386 words. Remaining: country pages 0.55, country visas
   indexes 0.70, named routes max pair 0.88. These need country/route
   specific verified facts, not more boilerplate.
6. [REMAINING] Article depth is thin: 13 articles total, and 22 of 28 visa
   pages have zero articles (business, family, spouse, umrah, hajj, golden,
   digital nomad and 15 more). Category and guide archives look complete
   structurally but are under-populated. This is the single biggest content
   gap. Fix by publishing real articles, starting with umrah, spouse,
   family, business and digital nomad.
7. [REMAINING] 35 of 47 countries have no named routes, no combo pages and
   no verified official link. Their pages are honest but generic. Priority
   additions by likely demand: Pakistan, India, Turkey, Malaysia, Thailand,
   Qatar, Kuwait, Oman, Ireland, Netherlands, Spain, Italy. Each needs
   verified official authority URL and real named routes before combos.
8. [REMAINING] News is zero. /visa-news/ and /immigration-updates/ are honest
   empty hubs. They should not be promoted in navigation weight until a
   verified-news routine exists, or they read as unfinished.
9. [REMAINING, OWNER] Business infrastructure absent: domain whyvisa.com
   not bought/attached, no Search Console, no GA4, no social profiles, live
   backlinks 0, no admin panel (static publishing by design). Canonicals
   already point to whyvisa.com, so indexing value cannot accrue until the
   domain is attached and the sitemap submitted.
10. [REMAINING] No verified fee or processing-time figure exists anywhere
    on the site. The honesty rule is correct, but it caps usefulness and
    search intent satisfaction for the highest-demand queries. Fix route by
    route from official fee schedules with last-verified dates, starting
    with UK, USA, Canada, Australia, UAE and Saudi routes.
11. [REMAINING] Intent overlap / cannibalisation risk by design: tourist
    intent exists at category, visa page, combo, guide and article layers.
    Titles are differentiated, but once Search Console data exists, check
    which layer Google picks per query and strengthen that layer instead of
    adding more near-duplicate pages.

### Minor

12. [FIXED] Closed mobile drawer was only translated off-screen, so its
    links stayed keyboard-focusable. Now visibility hidden when closed.
13. [FIXED] No skip link. Added "Skip to main content" on every page.
14. [FIXED] Gold .com logo text on white was 2.42:1 contrast. Darkened to
    #8A6D14 at 4.91:1; gold on navy footer unchanged at 6.83:1.
15. [FIXED] 404 page canonicalised to non-existent https://whyvisa.com/404/.
    Canonical tag removed from 404; QA gates updated to enforce this.
16. [FIXED] aria-expanded on native summary elements is invalid; removed,
    native details semantics now announce state.
17. [FIXED] 32 table header cells had no scope. All now scope="col".
18. [FIXED, REMOVED] 141 invisible zero-width joiner characters, remnants of
    removed emojis in two category icons, rendered as stray spacing. Removed
    from data.py; count now 0.
19. [FIXED] Country visas index pages had exactly 1 inbound link each.
    Country purpose sections now link "All <country> visa options"; minimum
    inbound sitewide is now 2.
20. [FIXED] No Content-Security-Policy or Cross-Origin-Opener-Policy.
    Added a strict self-only CSP (inline styles allowed, no inline script
    execution) and COOP same-origin. HSTS, nosniff, frame, referrer and
    permissions headers were already present.
21. [REMAINING] Anchor repetition: nav/footer boilerplate produces anchors
    like "Document Checklists" 1337 times and country names about 1000 times
    each. Contextual in-content anchors are far fewer, so internal linking
    weight is diluted. Add contextual links inside article and route body
    text as content grows; do not add more nav links.
22. [REMAINING] Combo pages are the thinnest real content at 387 median
    words, and article country/category archives sit at 341 to 389 words.
    Acceptable now, first to enrich when route facts are verified.
23. [REMAINING, OWNER] Contact path is copy-only with no inbox, by the
    no-public-email rule. It is honest, but some enquiries will be lost.
    Decision needed: a form backend or a monitored brand inbox.
24. [REMAINING] Author trust is a generic "WhyVisa Team" with no named
    editor, credentials or photo. Honest, but weak for YMYL. Add a real
    named editor profile when the owner provides one; never invent one.
25. [REMAINING] Search index has 701 entries including about 370 catalogue
    entries pointing at category anchors. Useful for discovery, but results
    mix pages and catalogue entries. Consider labelling or ranking page
    results above catalogue entries once usage data exists.
26. [REMAINING] Homepage HTML at 91 KB is the heaviest page, driven by the
    47-country directory and mega menus repeated on every page. Acceptable
    for static hosting; revisit only if field Core Web Vitals data shows a
    problem. No field data exists yet because GA4/Search Console are absent.
27. [REMAINING] Country images are single-size WebP without srcset variants
    (section images have them). Largest image is only 62 KB, so impact is
    small; add responsive variants if image weight grows.
28. [REMAINING] Last-reviewed date is a single global date (25 December
    2026) rather than per-route verification dates. Move to per-route dates
    as official verification work in issue 10 is done.

## Weaknesses summary

- Structure and technical SEO are stronger than content depth. The site is a
  complete, honest skeleton: 331 pages, perfect internal checklist scores,
  zero broken links, but only 13 articles, 12 countries with real routes,
  zero news, zero verified fees/times and zero backlinks.
- Trust signals are honest but minimal: no named author, no contact inbox,
  no social proof, no domain yet. Nothing is faked, which is right, but
  YMYL ranking will need real signals over time.
- Conversion has no working capture mechanism after the newsletter removal:
  contact is copy-only. That is preferable to a fake form, but a real
  backend is the eventual fix.

## Gaps to add, prioritised

1. Attach whyvisa.com, verify Search Console, submit sitemap index, add GA4
   (owner spend/DNS, then 30 minutes of setup).
2. Publish articles for the 22 zero-article visa pages, umrah/spouse/family/
   business/digital nomad first; then country articles for UK tourist,
   UK student and UK family, which currently have no combo page at all.
3. Verified official links and named routes for the next 12 countries
   (issue 7 list), unlocking their combo pages honestly.
4. Verified fees and processing times per route from official schedules,
   with per-route last-verified dates.
5. A verified-news routine (weekly official-source check) or demote news
   hubs in navigation until it exists.
6. Real contact backend or brand inbox; newsletter only with real storage
   and consent.
7. Named editor/author profile from owner facts.
8. Off-page: claim social profiles, then quality directory/resource links
   per docs/off-page-seo-plan.md. Live backlinks currently 0.

## Remove list

- Removed this pass: newsletter dead-end form (332 pages), zero-width joiner
  emoji remnants (141), invalid summary aria-expanded, 404 canonical.
- Remove or demote if unchanged in 60 days: news hubs in primary navigation
  weight while empty; catalogue-entry search results if they crowd out page
  results in real usage.
- Nothing else found that is harmful enough to remove. No placeholder text,
  dummy buttons, fake reviews, invented facts or broken links exist.

## Owner-only items

Domain purchase/attachment and DNS, Search Console verification, GA4 ID,
social profile creation, contact inbox or form backend decision, named
editor facts, any spend. Everything else above can be executed without
owner input under standing access.
