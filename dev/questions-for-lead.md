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
