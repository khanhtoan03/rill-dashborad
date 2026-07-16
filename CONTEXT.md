# Organic Signal

A daily-use marketing analytics dashboard (Rill Developer) that answers "is organic growth moving?" from auto-synced GA4, GSC, Ahrefs, and product-backend data. No metric may require manual/recurring human input.

## Language

**Keyword universe**:
The full set of keywords a domain ranks for, as estimated by Ahrefs' own crawl — broader than what GSC reports, since GSC only surfaces queries that already produced an impression on the site. This is about which keywords *exist* in the set, not which source governs a keyword's *position* value — GSC is canonical for position (see ADR-0004), Ahrefs still defines the universe's membership.
_Avoid_: "tracked keywords" (that's Rank Tracker's narrower, manually-configured list — a different thing)

**Keyword value**:
An estimated dollar contribution for a single keyword: its real click volume (from GSC, at keyword grain) multiplied by its ranking page's conversion rate (signups ÷ sessions, from `fct_page`). Distinct from Ahrefs' own "Traffic value," which is Ahrefs' independent traffic-value estimate, not tied to this project's actual signup/MRR data.
_Avoid_: "traffic value" as a synonym — that's the separate Ahrefs-native metric

**Striking distance**:
A keyword ranking at position 11-20 — close enough to page 1 that it's a near-term opportunity, not yet a win.

**Good direction**:
Whether an increase or a decrease in a metric counts as improvement. Most metrics are "up is good" (clicks, keywords, referring domains), but several are "down is good" (avg position, broken pages, errors). Every metric card's color must be driven by this, never by raw sign.

**Data date**:
The actual date a metric's underlying data reflects — which, because of source latency (GSC lags ~2-3 days, GA4 ~1-2 days), is often not "yesterday" in the literal D-1 sense. Every tile shows its data date so staleness is never mistaken for a flat trend.

**Cannibalization**:
A single query/keyword being served by more than one distinct ranking URL from the same site across the dashboard's comparison window (e.g. the same 28-day window used for all deltas) — not merely appearing under multiple URLs within a single day (which is normal cross-country/cross-device variation, not a problem).

**Page section**:
A page's site subfolder (e.g. `/blog/`, `/pricing/`), used as a filter/group-by dimension. Named `page_section` in models/dimensions specifically to avoid collision with "Section" as this dashboard's own term for its five tabs (Site Audit, SEO Health, Backlink, Keyword, AI Search Visibility) — the original handoff doc (`dev/rill-dashboard-handoff-v2.md` §6) calls both concepts "section," which is unusable as a real column/dimension name once code needs to refer to either one unambiguously.
_Avoid_: bare "section" in code/dimension names — reserve capitalized "Section" (Section 1, Section 2, ...) for the dashboard tabs in prose only.

**Crawl status** (`crawl_status` on `fct_page`):
A page's status bucket for the Site Audit "Pages by status" split: `blocked` (robots/noindex-excluded — checked first, regardless of HTTP code) → else `2xx`/`3xx`/`4xx`/`5xx` from `http_code // 100`. `blocked` takes priority over its own HTTP bucket, since a robots/noindex-blocked page returns a normal HTTP code (usually `200`) but isn't going to rank regardless — the more actionable fact is that it's blocked, not that it responded successfully. Week 1's `crawl_status` (pure `http_code // 100`, no `blocked` category) predates this decision and needs updating when Week 2 (Site Audit) is built, not treated as already correct.

**Crawlable pages / Non-crawlable pages / Crawlable ratio**:
The Site Audit stand-ins for the originally-specified "Indexed pages" / "Non-indexed pages" / "Index ratio" metrics — all three relabeled together, not just the first, since they're mathematically tied (a count, its complement, and their ratio; relabeling only one would leave the other two still implying real Google index status). Sourced from **Ahrefs'** crawl on `fct_page`'s `is_indexed` field (`compliant AND NOT page_is_noindex`), confirmed with the project lead 2026-07-16 (`dev/questions-for-lead.md` #5):
- **Crawlable pages** = `COUNT(page) WHERE is_indexed`
- **Non-crawlable pages** = `COUNT(page) WHERE NOT is_indexed`
- **Crawlable ratio** = crawlable ÷ (crawlable + non-crawlable)

This is *not* Google's actual index status — GSC's bulk export has no indexation field at all (confirmed against Google's own docs, not guessed; real indexation data only exists via the rate-limited URL Inspection API or the manual-only Index Coverage UI report, neither fits this project's auto-synced/bulk-pull pattern). These measure whether a page *looks* indexable to Ahrefs' crawler, not whether Google actually indexed it.
_Avoid_: "Indexed pages" / "Non-indexed pages" / "Index ratio" as labels anywhere these are displayed — those names claim a fact (Google indexed this) the underlying data doesn't support.
