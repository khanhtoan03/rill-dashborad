# Organic Signal — MKT Growth Dashboard · Dev Handoff

**Owner:** MKT (requester) → **Build:** Dev team
**Stack:** Rill Developer (DuckDB + SQL models + metrics views + Canvas dashboards)
**Status:** Spec + interactive mockup approved. Ready to scaffold.
**Mockup (visual target):** https://claude.ai/code/artifact/9b518853-cb64-43e1-91f8-44bc99e09fcd
> The mockup uses **illustrative sample data** — it defines layout, metrics, and interactions, not real numbers.

---

## 1. What we're building & why

A daily-use console for the marketing team that replaces the manual GA4 + Ahrefs report pull and answers **"is organic growth moving?"**

**Two hard rules — preserve them, they are the point of the project:**

1. **Every tile shows change over time, not a snapshot.** Value + delta vs prior period + trend line. A number with no comparison is not allowed.
2. **100% auto-synced. ZERO manual MKT input.** Every number is pulled on a schedule from **GA4 / GSC / Ahrefs / product backend**. No human-entered fields — **no impact/urgency/effort scores, no hand-maintained "tactic" annotations, no SEOquake copy-paste.** If a metric can't be computed from a synced source, it does not go on the dashboard.

> Rule 2 is a change from the earlier draft. The old "action queue" used MKT-entered impact/urgency/effort scoring — **that logic is removed entirely.** See §6 for what replaces it.

---

## 2. Data sources (all auto-synced — no manual entry anywhere)

| Source | Provides | Ingestion | Latency* |
|---|---|---|---|
| **GSC** (Search Console) | clicks, impressions, CTR, position, query-by-country, index coverage | GSC → BigQuery **bulk export** (free, daily). **#1 setup task.** | ~2–3 days |
| **GA4** | sessions, engagement, conversions, Web Vitals (load/LCP), by landing page | GA4 → BigQuery export (native, free) | ~1–2 days |
| **Ahrefs** | backlinks, DR, organic keywords, rank tracker, site audit, Brand Radar (AI) | Ahrefs API v3 → daily cron → Parquet in object storage | daily crawl |
| **Product backend** | signups, trials, MRR by URL (auto from DB — not MKT-typed) | Direct Postgres/BQ connection | real-time |

*\*Latency matters for the "Yesterday" board (§6): "yesterday" = **most recent COMPLETE day available per source**, not literally D-1. GSC lags ~2–3 days — surface the data date on each tile so nobody thinks a metric is stale.*

**The join key:** everything keys on **page URL** (and separately **keyword**). Joining `position (GSC) + traffic (GA4) + signups/MRR (backend)` onto one row is what makes this better than staring at Ahrefs alone.

---

## 3. Rill project structure

```
/
├─ rill.yaml
├─ connectors/           # bigquery, postgres, local parquet
├─ sources/              # raw: ga4, gsc, ahrefs_*, backend
├─ models/
│   ├─ stg_*.sql         # clean/normalize each source
│   ├─ fct_page.sql      # grain: url × date   ← core join
│   └─ fct_keyword.sql   # grain: keyword × url × date
├─ metrics/              # one metrics_view per section (§5)
└─ dashboards/
    ├─ site_audit_explore.yaml
    ├─ seo_health_explore.yaml
    ├─ backlink_explore.yaml
    ├─ keyword_explore.yaml
    ├─ ai_visibility_explore.yaml
    └─ yesterday_canvas.yaml   # the daily board (§6)
```
> ⚠️ Rill YAML field names change between versions — validate snippets against the version pinned in `rill.yaml`. Treat them as structure, not final copy-paste.

---

## 4. The two fact tables (build first)

**`models/fct_page.sql`** — one row per URL per day; the join everything sits on.
```sql
WITH gsc AS (
  SELECT date, page_url, country,
         SUM(clicks) clicks, SUM(impressions) impressions,
         SAFE_DIVIDE(SUM(clicks), SUM(impressions)) ctr, AVG(position) avg_position
  FROM {{ ref('stg_gsc_pages') }} GROUP BY 1,2,3
),
ga4 AS (
  SELECT date, landing_page AS page_url, SUM(sessions) sessions,
         SUM(engaged_sessions) engaged_sessions,
         APPROX_QUANTILES(lcp_ms,100)[OFFSET(75)] lcp_p75, device_category device
  FROM {{ ref('stg_ga4_landing') }} GROUP BY 1,2,6
),
backend AS (
  SELECT date, first_touch_url AS page_url, COUNT(*) signups, SUM(mrr_cents)/100 mrr
  FROM {{ ref('stg_backend_signups') }} GROUP BY 1,2
),
audit AS (  -- latest crawl state per page
  SELECT page_url, crawl_status, crawl_depth, incoming_internal_links,
         is_indexed, issue_count
  FROM {{ ref('stg_ahrefs_audit') }}
)
SELECT COALESCE(gsc.date,ga4.date,backend.date) date,
       COALESCE(gsc.page_url,ga4.page_url,backend.page_url) page_url,
       gsc.country, gsc.clicks, gsc.impressions, gsc.ctr, gsc.avg_position,
       ga4.sessions, ga4.engaged_sessions, ga4.lcp_p75, ga4.device,
       backend.signups, backend.mrr,
       audit.crawl_status, audit.crawl_depth, audit.incoming_internal_links,
       audit.is_indexed, audit.issue_count
FROM gsc
FULL JOIN ga4 USING (date, page_url)
FULL JOIN backend USING (date, page_url)
LEFT JOIN audit USING (page_url);
```

**`models/fct_keyword.sql`** — grain: keyword × ranking URL × date. Derived fields the dashboard needs:
- `position_bucket` — CASE on position → `Top 3 / 4-10 / 11-20 / 21-50 / 51-100`
- `is_striking_distance` — `position BETWEEN 11 AND 20`
- `position_delta` — `position - LAG(position) OVER (PARTITION BY keyword ORDER BY date)`
- `keyword_value` — `clicks × ranking-page conversion rate` (join to `fct_page`)

---

## 5. METRICS PER SECTION  ← the core spec

Every metric below is **computed from a synced source** (tagged). None require MKT input.
Shared dimensions available to all: `date`, `domain`, `section` (subfolder), `country`, `device`.

### Section 1 — Site Audit
*Crawl state + indexation + load speed + search performance.*

| Metric | Source | Definition |
|---|---|---|
| Indexed pages | GSC / Ahrefs | `COUNT(page) WHERE is_indexed` |
| Non-indexed pages | GSC | `COUNT(page) WHERE indexable AND NOT indexed` |
| Index ratio | GSC | `indexed / (indexed + indexable_excluded)` |
| Pages crawled | Ahrefs Audit | `COUNT(page)` in latest crawl |
| Pages by status | Ahrefs Audit | count grouped: `2xx successful / 3xx redirected / 4xx-5xx broken / blocked` (robots/noindex) |
| Broken pages | Ahrefs Audit | `COUNT(page) WHERE status IN (4xx,5xx)` |
| LCP p75 (mobile / desktop) | GA4 Web Vitals | 75th pct largest-contentful-paint, split by `device` |
| INP p75 / CLS p75 | GA4 Web Vitals | 75th pct interaction / layout-shift |
| Avg load time | GA4 | mean page load |
| Clicks / Impressions | GSC | `SUM(clicks)`, `SUM(impressions)` |
| CTR | GSC | `SUM(clicks)/SUM(impressions)` |
| Avg position | GSC | `AVG(position)` (lower = better) |
| Clicks/position by country | GSC | above, dimension = `country` |
| Position tracking | Ahrefs Rank Tracker | tracked-keyword position over time |

**Filters:** `domain`, `section`, `device`, `country`, `status_category`, `date`.

### Section 2 — SEO Health
*On-page/technical issues, grouped by fix type.*

| Metric | Source | Definition |
|---|---|---|
| Health score (0–100) | Ahrefs Audit | Ahrefs site health |
| Errors / Warnings / Notices | Ahrefs Audit | `COUNT(issue)` by severity |
| Issues by category | Ahrefs Audit | grouped: crawlability · hreflang · canonical · markup/schema · internal-links · content |
| New vs recurring issues | Ahrefs Audit | flag `first_seen = latest_crawl` |
| Pages by crawl depth | Ahrefs Audit | distribution of `crawl_depth` → buckets `1 / 2 / 3 / 4+` |
| Incoming internal links | Ahrefs Audit | avg + distribution of `incoming_internal_links` |
| Orphan pages | Ahrefs Audit | `COUNT(page) WHERE incoming_internal_links = 0` |
| Hreflang errors | Ahrefs Audit | `COUNT WHERE issue_category = 'hreflang'` |
| Canonical issues | Ahrefs Audit | `COUNT WHERE issue_category = 'canonical'` |
| Markup/schema errors | Ahrefs Audit | `COUNT WHERE issue_category = 'markup'` |

**Filters:** `severity`, `issue_category`, `section`, `crawl_depth_bucket`, `is_new`, `date`.
*AMP: excluded (deprecated). SEOquake: excluded (manual, not a synced stream).*

### Section 3 — Backlink
*All from Ahrefs.*

| Metric | Source | Definition |
|---|---|---|
| Domain Rating (DR) | Ahrefs | current DR + trend |
| Referring domains | Ahrefs | `COUNT(DISTINCT ref_domain)` |
| New referring domains | Ahrefs | ref domains first seen in period |
| Lost referring domains | Ahrefs | ref domains dropped in period |
| Net referring domains | Ahrefs | `new − lost` |
| Total backlinks | Ahrefs | `COUNT(backlink)` |
| Dofollow / nofollow split | Ahrefs | count by `rel` |
| Broken backlinks | Ahrefs | live links pointing to your `4xx` URLs |
| Anchor distribution | Ahrefs | share by `anchor_type` (branded / exact-match / generic) |
| Ref-domain DR distribution | Ahrefs | count of ref domains by DR bucket (link quality) |

**Filters:** `dofollow\|nofollow`, `DR_bucket`, `new\|lost`, `target_page`, `anchor_type`, `date`.

### Section 4 — Keyword  *(highest-ROI section)*

| Metric | Source | Definition |
|---|---|---|
| Organic keywords (total) | Ahrefs | `COUNT(DISTINCT keyword)` |
| Keywords by position bucket | Ahrefs / GSC | count in `1-3 / 4-10 / 11-20 / 21-50 / 51-100` |
| Keywords in Top 3 / Top 10 | Ahrefs / GSC | `COUNT WHERE position <= 3` / `<= 10` |
| Improved keywords | Ahrefs / GSC | `COUNT WHERE position_delta < 0` (moved up) |
| Declined keywords | Ahrefs / GSC | `COUNT WHERE position_delta > 0` |
| Striking-distance keywords | Ahrefs / GSC | `COUNT WHERE position BETWEEN 11 AND 20` |
| Estimated organic traffic | Ahrefs | `SUM(est_traffic)` |
| Traffic value ($) | Ahrefs | `SUM(traffic_value)` |
| Keyword → ranking page | Ahrefs / GSC | map keyword to its ranking `page_url` |
| Cannibalization | GSC | queries with `COUNT(DISTINCT ranking_url) > 1` |
| Share of Voice | Ahrefs Rank Tracker | your visibility vs tracked competitors |
| Competitor keyword overlap | Ahrefs | keywords competitors rank for that you don't |

**Filters:** `position_bucket`, `country`, `branded\|non-branded`, `intent`, `page_url`, `competitor`, `trend_direction`, `date`.

### Section 5 — AI Search Visibility
*All from Ahrefs Brand Radar.*

| Metric | Source | Definition |
|---|---|---|
| AI mentions | Brand Radar | times brand appears in AI answers |
| AI Share of Voice | Brand Radar | your mentions vs competitors, per topic |
| AI impressions | Brand Radar | Brand Radar impressions |
| Cited pages | Brand Radar | your URLs cited by AI |
| Cited domains (competitive) | Brand Radar | domains winning citations you want |
| Mentions by AI platform | Brand Radar | split: ChatGPT / Perplexity / Gemini / AI Overviews |

**Filters:** `ai_platform`, `prompt/topic`, `brand\|competitor`, `cited_page`, `date`.

**Bonus — Conversion from organic** (backend join, auto-synced): `signups/week`, `org→signup rate = signups / sessions`, `MRR from organic`. This is the "did it pay off" panel.

**Example metrics_view — `metrics/keyword.yaml`:**
```yaml
type: metrics_view
model: fct_keyword
timeseries: date
dimensions:
  - name: position_bucket
  - name: country
  - name: page_url
measures:
  - name: keyword_count
    expression: COUNT(DISTINCT keyword)
  - name: top10_count
    expression: COUNT(DISTINCT keyword) FILTER (WHERE position <= 10)
  - name: striking_distance
    expression: COUNT(DISTINCT keyword) FILTER (WHERE position BETWEEN 11 AND 20)
  - name: improved
    expression: COUNT(DISTINCT keyword) FILTER (WHERE position_delta < 0)
```

---

## 6. The daily board — "Yesterday" (replaces the old kanban)

**Not** a priority/action board. It is a **daily analytics snapshot**: for every headline metric in §5, show the **latest complete day's value** and its **movement vs the day before** (and vs the 7-day average). 100% computed from synced data — no MKT input.

- **Layout:** a Canvas dashboard, one column per section (Site Audit · SEO Health · Backlink · Keyword · AI). Each cell = one metric card: `value · Δ vs prior day · Δ vs 7-day avg · mini sparkline`.
- **Direction-aware coloring:** up is good for clicks/keywords/DR; **down is good** for avg-position, broken-pages, errors. Encode `good_direction` per metric so the color is correct.
- **Data-date stamp on every card** (because of source latency — §2). "Yesterday" = most recent complete day for that source.
- **Reading the board:** green cells = tactics working, red cells = where to look today. That's the whole daily ritual — no scoring, no manual triage.

**Implementation:** a `metrics/yesterday.sql` model that, per metric, computes `value_latest`, `value_prior_day`, `value_7d_avg`, `data_date`, `good_direction`, then the Canvas renders it. Optional: Rill **alerts** can ping Slack when a red cell crosses a threshold — but the thresholds are numeric (e.g. broken pages > 0), still no human scoring.

---

## 7. Build sequence — ship in slices

1. **Week 1 — `fct_keyword` + Section 4 (Keyword) Explore.** Highest ROI; proves the project. **Start here.**
2. **Week 2 — Sections 1 + 2** (Site Audit + SEO Health).
3. **Week 3 — Section 3 (Backlink) + the "Yesterday" Canvas** across all live sections.
4. **Week 4 — Section 5 (AI visibility)** once Brand Radar ingestion is wired.

---

## 8. Open decisions — need answers from MKT

1. **Scope:** how many domains/sites; multi-country? (drives `domain` / `country` dims + hreflang).
2. **Backend value:** conversion = signups, trials, MRR, or qualified leads? Backend on **BigQuery or Postgres**?
3. **Ahrefs ingestion:** API-on-cron → Parquet (preferred) or manual export for v1?
4. **Competitor set:** which competitor domains to track for SoV / keyword overlap / AI SoV?
5. **Alerts:** Slack channel for threshold pings (optional, numeric-only)?

---

## 9. First tasks for dev

- [ ] Stand up **GSC → BigQuery bulk export** (blocks Section 1 + Keyword)
- [ ] Confirm GA4 → BigQuery export is live (adds Web Vitals + sessions)
- [ ] Pick Ahrefs ingestion path (§8.3); land `stg_ahrefs_*` as Parquet
- [ ] Build `fct_keyword` + `metrics/keyword.yaml` + Keyword Explore → **Week-1 deliverable**
- [ ] Build `metrics/yesterday.sql` + `yesterday_canvas.yaml` (direction-aware, data-date stamped)
- [ ] Get answers to §8 from MKT
