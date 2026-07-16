# Organic Signal — Project Overview

A dashboard that automatically tracks organic growth for the Marketing team, replacing manual data pulls from GA4/GSC/Ahrefs every reporting cycle. Every number syncs automatically on a schedule — no manual entry required.

Five sections in total (shipped one at a time):

| Section | Data source | Status |
|---|---|---|
| 1. Site Audit | Ahrefs | Not built yet |
| 2. SEO Health | GSC | Not built yet |
| 3. Backlink | Ahrefs | Not built yet |
| 4. Keyword | Ahrefs + GSC | ✅ Built |
| 5. AI Search Visibility | Ahrefs Brand Radar | Not built yet |

---

## 4. Keyword

### What it tracks

Tracks organic keyword performance across 2 domains: **eximagent.ai** (company site) and **eximgpt.com** (AI product), automatically synced from Ahrefs + Google Search Console.

- **Footprint & rankings**: total keywords ranking, distribution across position buckets (Top 3 / 4-10 / 11-20 / 21-50 / 51-100).
- **Movement**: keywords improving vs. declining in rank, keywords in "striking distance" (position 11-20, close to page 1).
- **Business value**: estimated organic traffic, and **Keyword Value** — real dollar value derived from actual clicks × the ranking page's conversion rate, showing which keywords actually drive signups/revenue.
- **SEO health**: **Cannibalization** — detects when multiple pages on the same site compete against each other for the same keyword.

Filterable/viewable by: country, ranking page, domain, and time range (7/28/90 days, compared against the prior period).

### Dashboard features

![Keyword Explore dashboard](screenshots/keyword-explore-dashboard-enriched.png)

- **Time range** ("Last 28 Days") — choose the window: 7, 28, or 90 days. The `<` `>` arrows shift the whole window backward/forward. Click "UTC" to change the displayed timezone.
- **"as of latest day end"** — the "current" anchor point is the most recent day with complete data.
- **Comparing** — toggles comparison against the prior period. When on, **"Previous period"** shows which window is used as the baseline (defaults to the immediately preceding period, same length). This is what drives the change figures (absolute and percentage) shown in every measure tile.
- **Filter** (+ icon) — narrows the view to a specific condition (e.g. USA only, Top 3 only).
- **"All Measures"** — choose which measures display (9 by default: Organic Keywords, Top 3, Top 10, Striking-Distance, Improved, Declined, Estimated Traffic, Keyword Value, Cannibalized Keywords).
- **"by day"** — changes the trend chart's time grain: daily, weekly, or monthly.
- Each measure tile shows the current value plus a mini trend chart. Hovering shows a day-by-day comparison tooltip, with an **"Explain"** link — an AI feature that explains why the number moved at that point.
- **"Dimensions"** (top right) — choose which breakdown table to view (position bucket, country, ranking page, keyword, domain). Each table is a leaderboard with its own change vs. the prior period. In the "Ranking Page" table, clicking a URL opens that page directly.
- **Explore / Pivot** (two tabs, top right) — "Explore" is the default view (charts + breakdown tables); "Pivot" switches to a fully customizable table, dragging dimensions/measures into Rows/Columns.
- **"Model Data X of Y rows"** (bottom of page) — shows how many underlying data rows are in use, expandable into the raw table.
- **Export** — downloads the current view's data as a file.

### Drilling into individual keywords

![Keyword drill-down table](screenshots/keyword-drilldown-by-keyword-dimension.png)

Click **"Dimensions"** → enable the **"Keyword"** dimension (hidden by default) → a table listing every individual keyword with its own metrics appears immediately. For a fuller view with multiple measures per keyword side by side, use **Pivot**: drag "Keyword" into Rows and the measures you want into Columns.

---

## 1, 2, 3, 5. Remaining sections

Not built yet — this document will be updated as each section ships, following the build sequence in `dev/rill-dashboard-handoff-v2.md` (Site Audit + SEO Health → Backlink → AI Search Visibility).
