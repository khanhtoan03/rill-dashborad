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

## `intent` / `branded` fields (Organic Keywords endpoint)

Checked live (2026-07-15) — not just the docs excerpt, but a real API call to
`site-explorer/organic-keywords` (see `dev/samples/ahrefs_samples.json` for a raw response,
and Comments below for how the field list itself was confirmed).

- No field literally named `intent` exists. An invalid-`select` 400 error response enumerated
  every valid column on this endpoint, which is how the real field names below were confirmed
  rather than guessed.
- **`is_branded`** (boolean): Ahrefs' own branded/non-branded classification, computed by
  Ahrefs itself. **Available, not gated.**
- **Intent is exposed as four separate booleans**, not one field:
  `is_navigational`, `is_transactional`, `is_commercial`, `is_informational`. **Available, not
  gated.** A single "intent" value (if the dashboard ever wants one) would need to be derived
  from these four — e.g. picking whichever is true, with a defined tie-break for keywords
  where more than one is true simultaneously (seen in the sample data: several rows have both
  `is_commercial` and `is_informational` true).

## Conclusion

- `est_traffic`: build it — real field, maps to `sum_traffic` on the Organic Keywords endpoint.
- `traffic_value`: **SKIPPED** for this slice — not a real per-keyword field on the endpoint
  `fct_keyword` is built from (only a domain-level total exists, wrong grain to join in without
  guessing). Marked with a `# SKIPPED:` comment in `metrics/keyword.yaml` pointing here, per
  Issue 03's agreed convention. Revisit if/when Ahrefs exposes a keyword-grain traffic-value
  field, or if the team decides an explicit allocation methodology for `org_cost` is acceptable
  (that would need a lead decision, not an implementation-time guess).
- `branded`/`non-branded` filter: **build it against `is_branded`** whenever it's picked up —
  real field, no need for the engineering-supplied brand-term regex placeholder in
  `dev/questions-for-lead.md` #2. Not built yet (still out of scope per the PRD); this just
  removes the "does the API support it" blocker for whoever picks it up next.
- `intent` filter: **build it against the four intent booleans**, not a single field — real
  data, no allocation/guessing problem like `traffic_value`. Needs a decision on how to
  collapse four booleans into one filterable value (tie-break rule for multi-true rows) before
  implementation — a small design question, not an API-availability one.
