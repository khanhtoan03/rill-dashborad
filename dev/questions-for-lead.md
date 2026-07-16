# Questions for lead

Open decisions surfaced while grilling section implementations (starting with Keyword,
`dev/rill-dashboard-handoff-v2.md` §6) that need lead/architecture sign-off — distinct
from the Ahrefs/GA4 API-availability gaps tracked in
`dev/research/ahrefs-ga4-metric-availability.md`.

1. **RESOLVED** — ~~How Ahrefs + GSC reconcile in `fct_keyword` — not just "which is canonical."~~ Confirmed with the project lead: GSC is canonical for position-based metrics (`Keywords by position bucket`, `Top3/Top10`, `Improved/Declined`, `Striking-distance`), Ahrefs supplements where GSC has no data. See ADR-0004 (`docs/adr/0004-gsc-canonical-for-position-metrics.md`). Ahrefs-only metrics (`Organic keywords (total)`, `Estimated organic traffic`, `Traffic value ($)`) are unaffected. Original spec-gap framing (re-read of §6 Section 4: most position-based metrics tagged "Ahrefs / GSC" with no reconciliation logic specified) preserved below for context:
   > Most position-based metrics are tagged **"Ahrefs / GSC"** (both), while `Organic keywords (total)`, `Estimated organic traffic`, `Traffic value ($)` are **Ahrefs-only** (Ahrefs-proprietary fields — GSC has no equivalent), and `Cannibalization` is **GSC-only**. The example `metrics/keyword.yaml` in the doc also uses a `country` dimension, which per the source table (§3) only GSC provides — so GSC can't just be "joined in for cannibalization only," the two sources have to blend for the dual-tagged metrics.

2. **TENTATIVE — engineering-supplied placeholder, not yet confirmed by Marketing.**
   `branded` / `non-branded` filter (§6 Section 4 filters list) needs a brand-name
   definition. Not manual MKT input (doesn't violate the zero-manual-input rule — it's a
   one-time engineering config, not a recurring data entry), but someone has to supply
   the brand term(s)/regex to classify a keyword as branded. Excluded from Week-1 scope
   along with `intent` (see research file for whether Ahrefs API v3 even exposes an
   `intent` field — pending the background research agent's check).

   The project lead originally directed this specific question to Marketing rather than
   answering it directly. Marketing hasn't replied yet, but since nothing is currently
   blocked on it (the filter isn't in scope for any of Issues 01-04), engineering
   supplied a placeholder to unblock later work rather than waiting indefinitely:

   - **Eximagent** (`eximagent.ai`): `eximagent`, `exim agent`
   - **EximGPT** (`eximgpt.com`): `eximgpt`, `exim gpt`

   **`exim` alone was deliberately dropped from both lists.** The company name derives
   from "export-import," a generic industry term (confirmed with the user) — the
   Marketing-provided keyword-feature spreadsheet from this same session already shows
   real, high-volume non-branded queries like "export and import" / "export vs import".
   Matching bare `exim` as a branded indicator would misclassify generic industry
   searches as branded, silently corrupting the branded/non-branded split. This
   specific risk should be raised with Marketing when re-asking, not just the original
   "what's the brand name" question.

   **This is still a placeholder, not a confirmed answer** — swap for Marketing's real
   answer once they reply (may include additional variants/misspellings engineering
   wouldn't know to include). Whoever implements the `branded`/`non-branded` filter
   should treat these terms as provisional and flag the swap-in as a follow-up, not
   silently ship them as final.

   **UPDATE — `intent` API-availability half of this question is now resolved.** A live
   test call to Ahrefs' Organic Keywords endpoint (`site-explorer/organic-keywords`,
   2026-07-15) confirms the API has **no literal `intent` field**, but does expose
   `is_branded` (a native branded/non-branded boolean, computed by Ahrefs itself) plus
   four intent booleans: `is_navigational`, `is_transactional`, `is_commercial`,
   `is_informational` (see `dev/samples/ahrefs_samples.json` for a raw example response,
   and the 400 error listing every valid `select` column, captured the same session).
   This means once `fct_keyword` is extended to pull these fields, the
   `branded`/`non-branded` split may not need the engineering-supplied brand-term regex
   above at all — Ahrefs' own `is_branded` classification could be used directly instead,
   and `intent` as a single filter would map onto the four booleans (e.g. a `CASE`
   picking whichever is true) rather than one Ahrefs-native field. Not implemented yet —
   `is_branded`/intent columns aren't in `stg_ahrefs_keywords.yaml` or `fct_keyword.sql`
   today — but this removes the "does the API even support this" uncertainty for whoever
   picks up the `branded`/`intent` filters next.

3. **RESOLVED — engineering decision, not escalated to the lead.**
   Issue 04 (Cannibalization detection, `fct_keyword.sql`'s `is_cannibalized` field)
   implements two decisions that go beyond ADR-0002's literal text. Both were checked
   against `dev/rill-dashboard-handoff.md` / `dev/rill-dashboard-handoff-v2.md` (the full
   original spec, not just the ADR) and then decided directly rather than queued as an
   open question, on the grounds that neither is genuinely ambiguous once thought through:

   - **Per-country partitioning — kept.** ADR-0002 and Issue 04's acceptance criteria both
     define Cannibalization as `COUNT(DISTINCT ranking_url) > 1` **per query**, with no
     country grain. Implemented instead as `COUNT(DISTINCT ranking_url) > 1` **per
     (query, country)** — see `fct_keyword.sql`'s `is_cannibalized` header comment for the
     full rationale. The handoff doc's only related text is §10.1's original open question
     — "Scope: how many domains/sites; **multi-country**? (drives `domain`/`country`
     dims)" — which ADR-0003 only half-resolved (confirmed 2 domains; never addressed
     per-country URLs). No spec text settles this either way, but country-specific ranking
     URLs for the same query (hreflang / geo-targeted landing pages) are a standard,
     intentional SEO pattern — a country-blind count would misflag any site using it as
     self-competition, which is a worse failure mode than staying closer to ADR-0002's
     literal wording. Kept as implemented; revisit only if the lead has a specific reason
     this project's URL structure will never vary by country.
   - **Fixed trailing-28-day window vs. Explore's selected time range — kept.** ADR-0002
     measures Cannibalization "across the dashboard's global comparison window" ("e.g. the
     same rolling 28 days"), which read in isolation sounds like it should track whatever
     range a user has picked. `keyword_explore.yaml` lets users pick P7D/P28D/P90D, but
     `is_cannibalized` is a fixed trailing-28-day window baked into the model, not a live
     binding to the selected range — Rill's metrics-layer measures can't parametrize a
     model-layer window off the query-time filter, so this isn't even a real tradeoff to
     weigh. Re-reading the *original* handoff spec (`dev/rill-dashboard-handoff-v2.md` §2)
     also shows the comparison window was never meant to be per-tile-adjustable at all: the
     header mockup shows one fixed, global chip — `[Window: Last 28d vs prior 28]` — with
     the text "*the comparison window is global — it drives every delta on the page*." The
     P7D/P28D/P90D picker is an artifact of choosing Rill's Explore dashboard type
     (Issue 02), not something the original spec asked for — so the fixed window is, if
     anything, closer to spec intent than a dynamic one would be. The one real risk (this
     measure silently behaving differently from its siblings when a user changes the time
     range) is closed by making the mismatch explicit in
     `metrics/keyword.yaml`'s `cannibalization_count` description rather than leaving it
     silent.

4. **RESOLVED.** Build a second fact table at `(domain, issue_category, crawl_date)` grain
   rather than deferring these metrics — confirmed with the project lead 2026-07-16.
   Original open-question framing preserved below for context:

   Week 2 (Site Audit + SEO Health, `dev/rill-dashboard-handoff-v2.md`
   §9) planning surfaced a grain mismatch the original spec doesn't address. Section 2's
   metrics table (§6) lists `Health score (0-100)`, `Errors / Warnings / Notices`,
   `Issues by category` (crawlability/hreflang/canonical/markup/internal-links/content),
   and `New vs recurring issues`. A live call to Ahrefs' real `/site-audit/issues`
   endpoint (2026-07-16, same session as Issue 05's live-credentials work) confirms this
   data exists and is reachable, but at **project-wide grain — one row per issue
   category, with a `crawled` affected-URL count and `added`/`removed`/`new`/`change`
   deltas** — not per-page. `fct_page` (this project's existing page×date fact table,
   built in Issue 01) has no way to carry this; it would need either a second fact table
   at `(domain × issue_category × crawl_date)` grain, or these metrics get deferred/marked
   `SKIPPED` like `traffic_value` (Keyword section) was.

   This is a different situation from `traffic_value` or `issue_count` (both genuinely
   absent from Ahrefs' API at any grain, correctly `SKIPPED`) — the issues data is real
   and available, just shaped differently than the page-grain fact table the rest of the
   project uses. Engineering recommendation (not yet acted on, pending this sign-off):
   build the second fact table rather than defer, since these metrics are close to the
   entire reason Section 2 exists. Routed to the lead rather than decided directly,
   since it's a real architecture fork (new fact-table grain) rather than a
   spec-interpretation call like items 3's two sub-decisions above.

5. **RESOLVED.** Use Ahrefs' `is_indexed` as a stand-in for this metric, relabeled to be
   honest about what it measures (e.g. "Crawlable pages," not "Indexed pages") — confirmed
   with the project lead 2026-07-16, rather than dropping the metric entirely. Original
   open-question framing preserved below for context:

   Section 1's metrics table (§6) lists `Indexed pages`,
   `Non-indexed pages`, and `Index ratio`, tagged **GSC**. Confirmed against Google's own
   docs (`support.google.com/webmasters/answer/12917991`, checked 2026-07-16, not
   guessed): the GSC bulk export only produces `searchdata_site_impression` /
   `searchdata_url_impression` / `ExportLog` — none carry indexation status. Real
   indexation data only exists via the URL Inspection API (per-URL, rate-limited, no bulk
   endpoint — doesn't scale to a whole site and breaks the "one bulk pull" pattern every
   other source in this project follows) or the Index Coverage UI report (no API at all,
   would violate the zero-manual-input rule outright).

   `fct_page` already has an `is_indexed` field, but it's sourced from **Ahrefs'** crawl
   (`compliant AND NOT page_is_noindex`), not from GSC or from Google actually indexing the
   page — it's a proxy for "this page looks crawlable/indexable to Ahrefs' crawler," not
   confirmation Google indexed it. Using it to answer "Indexed pages" as originally
   specified (a GSC-tagged metric) would silently misrepresent what the number means.

   Two questions bundled here, both needing the lead's call rather than an engineering
   default: (a) is Ahrefs' `is_indexed` an acceptable stand-in for this metric at all, if
   relabeled to be honest about what it actually measures (e.g. "Crawlable pages" instead
   of "Indexed pages")? (b) if not, should `Indexed pages`/`Non-indexed pages`/`Index
   ratio` be dropped entirely for this project (same `SKIPPED` treatment as
   `traffic_value`), rather than displaying a number that looks like real Google index
   status but isn't?

6. **RESOLVED.** Section 1's metrics table (§6) specs `LCP p75 (mobile/desktop)`, `INP p75`/`CLS p75`, and `Avg load time`,
   all tagged **GA4 Web Vitals** — and Section 1's own one-line description explicitly
   names "load speed" as one of its four pillars (crawl state, indexation, load speed,
   search performance), so this isn't a minor line item. `fct_page` (built Week 1)
   already has an `lcp_p75` column for exactly this, currently unpopulated.

   **`Avg load time` — RESOLVED, no lead input needed.** Confirmed 2026-07-16 via a live
   call to Ahrefs' page-explorer endpoint (project 10086531, 20 real content pages, not
   guessed): `loading_time` and `time_to_first_byte` are real, consistently-populated
   fields (e.g. 260ms/149ms, 205ms/142ms, ...), measured directly by Ahrefs' own crawler,
   independent of GA4. `Avg load time` will be sourced from Ahrefs' `loading_time` instead
   of GA4 — needs adding to `stg_ahrefs_audit`'s `SELECT` (not yet mapped), but the data
   itself is confirmed available right now.

   **`LCP p75`/`INP p75`/`CLS p75` — confirmed unavailable.** Confirmed 2026-07-16 for both domains,
   checked directly in GA4's own UI (Admin → Data display → Events → Recent events), not
   guessed or assumed from BigQuery latency: both `eximagent.ai` and `eximgpt.com`'s GA4
   properties have real, active tracking, but only default GA4 "Enhanced Measurement"
   events (`page_view`, `session_start`, `click`, `scroll`, `user_engagement`,
   `first_visit`, `form_start`, `form_submit` on the eximagent.ai side). **None are Web
   Vitals** — no `web_vitals`, `LCP`, `CLS`, `INP`, or similar event exists on either
   property. This means this data isn't merely delayed by BigQuery export latency (unlike
   the rest of GA4, which just needs time) — it doesn't exist at all, because nothing on
   either site is currently generating it.

   A same-session follow-up check ruled out Ahrefs as a workaround here too: Ahrefs' own
   page-explorer response does carry CrUX-sourced Web Vitals fields
   (`psi_crux_lcp_category`/`psi_crux_inp_category`/`psi_crux_cls_category`), but they
   came back `null` on all 20 real pages checked, including the site's highest-traffic
   content — Google's CrUX only publishes data once a page clears a real-world Chrome
   traffic threshold, which this site doesn't appear to meet yet. So unlike `loading_time`,
   there's no available substitute for LCP/INP/CLS right now; fixing this requires adding
   a Web Vitals tracking script (e.g. Google's `web-vitals` JS library wired to send GA4
   events) to the live sites themselves — a code change to `eximagent.ai`/`eximgpt.com`,
   outside this dashboard project's scope entirely, not something fixable in Rill, the
   data pipeline, or by swapping data sources.

   **Lead's decision (2026-07-16): drop them.** `LCP p75`/`INP p75`/`CLS p75` are
   `SKIPPED` from Section 1 for now (same treatment as `traffic_value`), reflecting the
   site as it's actually instrumented today, rather than holding Site Audit's build on
   Web Vitals tracking being added to the live sites. Revisit if/when that tracking gets
   added.
