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
