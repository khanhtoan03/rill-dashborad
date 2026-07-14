# CLAUDE.md

## Agent skills

### Issue tracker

Issues live as local markdown files under `.scratch/<feature-slug>/` — no GitHub/GitLab remote needed. See `docs/agents/issue-tracker.md`.

### Triage labels

Default label vocabulary (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`). See `docs/agents/triage-labels.md`.

### Domain docs

Single-context — one `CONTEXT.md` + `docs/adr/` at the repo root. See `docs/agents/domain.md`.

## Building staging models against external sources (GSC, GA4, Ahrefs, backend)

Before writing a `stg_*` model's fixture and `SELECT`, verify the real source's schema
against live API/export documentation — do not guess column names/types from general
knowledge, even when they seem obvious. A guessed schema that merely *compiles* against
a self-authored fixture proves nothing about correctness against the real source.

This already caused a real, silent-failure-class bug once in this project: the GSC
`position` field was assumed to be a per-row value safe to `AVG()`, but Google's real
`searchdata_url_impression` export uses `sum_position` — a SUM across impressions,
zero-based (rank 1 = 0). A plain `AVG()` over it would have produced confidently-wrong
average-position numbers on every dashboard tile once live data landed, with no error
or warning anywhere. It was only caught by proactively fetching
support.google.com/webmasters/answer/12917991 and diffing it against the model, not by
anything failing loudly. See `docs/adr/` and commit `cdc2d8f` for the fix.

The staging-model layer exists specifically to contain this risk: once a `stg_*` model's
`SELECT` correctly maps the real source to the project's canonical column names/shapes,
everything downstream (`fct_page`, `fct_keyword`, metrics, dashboards) only ever depends
on that canonical shape and doesn't need to change if the raw source's naming was
wrong — so getting the staging model right against real documentation up front is worth
the extra lookup, and confining any remaining mismatch to a single file if you don't.

## Running Rill

The `rill` CLI (pinned v0.87.8, see `rill.yaml`) is installed inside **WSL/Ubuntu**, not on native Windows — it is not on the Windows or Git Bash `PATH`. From a Windows shell (PowerShell or Git Bash), prefix every Rill command with `wsl`:

```
wsl rill start
wsl rill --version
```

Run these from this repo's directory on the `D:` drive — `wsl` auto-resolves the Windows cwd to `/mnt/d/Projects/exim/rill-dashboard`, so no manual `cd`/path translation is needed.
