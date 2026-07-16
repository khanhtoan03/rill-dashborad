# Questions for lead

Open decisions surfaced while grilling the Keyword-section implementation (dev/rill-dashboard-handoff-v2.md §6, Section 4) that need lead/architecture sign-off — distinct from the Ahrefs/GA4 API-availability gaps tracked in `dev/research/ahrefs-ga4-metric-availability.md`.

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
