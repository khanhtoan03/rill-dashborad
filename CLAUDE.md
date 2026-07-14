# CLAUDE.md

## Agent skills

### Issue tracker

Issues live as local markdown files under `.scratch/<feature-slug>/` — no GitHub/GitLab remote needed. See `docs/agents/issue-tracker.md`.

### Triage labels

Default label vocabulary (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`). See `docs/agents/triage-labels.md`.

### Domain docs

Single-context — one `CONTEXT.md` + `docs/adr/` at the repo root. See `docs/agents/domain.md`.

## Running Rill

The `rill` CLI (pinned v0.87.8, see `rill.yaml`) is installed inside **WSL/Ubuntu**, not on native Windows — it is not on the Windows or Git Bash `PATH`. From a Windows shell (PowerShell or Git Bash), prefix every Rill command with `wsl`:

```
wsl rill start
wsl rill --version
```

Run these from this repo's directory on the `D:` drive — `wsl` auto-resolves the Windows cwd to `/mnt/d/Projects/exim/rill-dashboard`, so no manual `cd`/path translation is needed.
