# Design tokens — Organic Signal

Extracted from `dev/rill-dashboard-handoff-v2.md` §8 (Visual/design spec) so dashboard-styling work doesn't need to re-read the full handoff doc. This is the approved look; if Rill's Explore/Canvas theming can't reproduce a rule below, note the gap rather than silently dropping it (see `dev/questions-for-lead.md` convention).

## Theme

- **Light**: ground `#eaedf1`, surface `#ffffff`, ink `#111722`
- **Dark**: ground `#0d1015`, surface `#161a21`, ink `#e9edf3`
- Cool blue-biased neutrals; user-toggleable light/dark.

## Accent

- Light `#345eeb` / Dark `#5b7bff` — primary trend line, interactive emphasis.

## Status colors (reserved — never reuse as a series color)

- Good `#1f9d63`
- Warning `#c98a1b`
- Critical `#d2483f`

## Typography

- Labels: humanist sans — `system-ui, "Segoe UI", Roboto`
- **All numbers**: monospace with tabular figures — `ui-monospace, "Cascadia Code", "SF Mono"` (so digit columns align — the "instrument console" feel)
- No web-font downloads (portable / CSP-safe)

> **Known gap**: Rill Explore/Canvas dashboards don't expose arbitrary font-family control the way a custom web frontend does — this rule was written for the HTML mockup. Confirm what Rill's theming actually supports before assuming this renders as specified; if it can't, note it rather than dropping silently.

## Chart series palette (colorblind-validated, deutan/tritan safe)

- Light: `#345eeb, #12a594, #8250df, #c98a1b`
- Dark: `#5b7bff, #1e9e8f, #a06bff, #b87e24`
- Ordinal position buckets: single-hue blue ramp (dark = Top 3 → light = 51-100), not the categorical set above.

## Chart rules

- Thin 2px lines; subtle area fills
- One Y-axis only — never dual-axis (two charts instead, if scales differ)
- Recessive gridlines
- Legend whenever ≥2 series
- Hover crosshair + tooltip on every time-series chart
- Direction-aware delta colors everywhere (see `CONTEXT.md`, "Good direction")

> **Known gap**: fine-grained chart rules (line weight, gridline style, dual-axis prohibition) may not be independently controllable in Rill's native chart rendering — verify against what the pinned Rill version (`v0.87.8`) actually exposes before treating this section as guaranteed, rather than assuming full parity with the HTML mockup.

## Delta pills

Every value ships with its change vs. the comparison window, colored by `good_direction` (never by raw sign).
