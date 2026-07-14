# Ahrefs / GA4 metric API-availability check

Background research referenced by the Keyword-section PRD and Issue 03 (`.scratch/keyword-section/issues/03-keyword-value-traffic-economics.md`).
Checked against `docs.ahrefs.com/en/api/reference/site-explorer` (2026-07-14) per CLAUDE.md's
"verify real schema before building fixtures" rule — not guessed from the field names used
in `dev/rill-dashboard-handoff-v2.md` §6, which turned out to be placeholders rather than
real API field names.

## Organic Keywords endpoint (`site-explorer/organic-keywords`)

Full response schema checked directly (not just a docs excerpt). Traffic/cost-related fields
actually returned at keyword grain:

- `sum_traffic` (integer or null, 10 units): "An estimation of the number of monthly visitors
  that your target gets from organic search for a keyword." — this is the real field behind
  the handoff doc's placeholder `est_traffic` name. **Available, not gated.**
- `cpc` (integer or null): advertiser cost-per-click in USD cents — not a traffic-value figure.
- No field named `traffic_value`, `sum_traffic_value`, `cost`, or any other dollar-denominated
  estimate of organic traffic value exists anywhere in this endpoint's schema.

## Domain-level Metrics endpoint (`site-explorer/metrics`)

This endpoint does expose a dollar-valued field, `org_cost` ("the estimated value of your
target's monthly organic search traffic, in USD cents") — this is Ahrefs' actual "Traffic
value" metric shown in their UI. But it is a **domain-level total**, not a per-keyword figure,
and this endpoint doesn't carry a `keyword` dimension at all. It cannot be joined into
`fct_keyword`'s keyword × page_url × country × date grain without inventing an allocation
method Ahrefs doesn't itself expose (e.g. splitting the domain total across keywords by some
weight) — that would be guessing at a shape the API doesn't provide, which is exactly what
CLAUDE.md's "verify real schema" rule says not to do.

## Conclusion

- `est_traffic`: build it — real field, maps to `sum_traffic` on the Organic Keywords endpoint.
- `traffic_value`: **SKIPPED** for this slice — not a real per-keyword field on the endpoint
  `fct_keyword` is built from (only a domain-level total exists, wrong grain to join in without
  guessing). Marked with a `# SKIPPED:` comment in `metrics/keyword.yaml` pointing here, per
  Issue 03's agreed convention. Revisit if/when Ahrefs exposes a keyword-grain traffic-value
  field, or if the team decides an explicit allocation methodology for `org_cost` is acceptable
  (that would need a lead decision, not an implementation-time guess).
