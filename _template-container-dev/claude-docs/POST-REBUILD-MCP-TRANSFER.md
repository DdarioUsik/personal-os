# Post-Rebuild Prompt: Transfer MCP Servers

> **Run this prompt in Claude Code immediately after the dev container has been rebuilt with the new isolated workspace path (`/workspace/weekof-life`).**
>
> Until this is done, `claude mcp list` will return an empty list — the MCPs configured under the old `/workspace` key in `.claude.json` are NOT visible to this isolated project path.

---

## Prompt to paste

```
I just rebuilt the dev container as part of the memory-isolation migration documented in
`/workspace/weekof-life/MEMORY-ISOLATION-FIX.md`. The workspaceFolder is now
`/workspace/weekof-life`, but Claude Code stores MCP server configs in
`/home/node/.claude/.claude.json` keyed by workspaceFolder path. That means the new
isolated path has zero MCPs, while the old `/workspace` key still has all of them.

Your job: transfer the relevant MCPs from the old key to the new key.

## Step 1 — Read the existing config

Read the MCP servers configured for the OLD `/workspace` project in
`/home/node/.claude/.claude.json` (under `projects["/workspace"].mcpServers`).

List every MCP found, with its `type` (stdio / http / sse) and a one-line summary
of what it connects to.

## Step 2 — Decide what to transfer

For each MCP, classify it as:

- **TRANSFER**: general-purpose tooling that this project will use
  (e.g. `context7`, `linear-server`, `telegram-mcp`, `playwright`, `brave-search`,
   `1password-cli`-related, `claude_ai_Atlassian`, `claude_ai_Gmail`,
   `claude_ai_Google_Calendar`, `todoist-mcp-server`)
- **SKIP**: project-specific MCPs whose paths reference OTHER projects
  (e.g. anything pointing at `/workspace/bkg-postgress-mcp/`,
   `/workspace/dai/...`, `/workspace/hippo/...`, etc.)
- **ASK**: borderline cases where you're not sure if weekof.life needs it

For weekof.life specifically, the project context is in
`/workspace/weekof-life/CLAUDE.md`. The active integrations are:

- **Telegram OIDC + Telegram MCP** — auth and reading the castle group
- **Turso** — DB (no MCP, uses CLI)
- **Linear** — project management (`WOL-XXX` tickets)
- **Vercel + Cloudflare** — hosting + DNS (CLI only)
- **1Password** — secrets in `castle-40` vault (CLI only)
- **Airtable** — data source for migration (no MCP)

Present the classification to me using `AskUserQuestion` (`multiSelect: true`)
so I can confirm or override before any writes happen.

## Step 3 — Transfer the approved MCPs

For each approved MCP, run:

    claude mcp add-json <name> '<json-config>'

Use the EXACT config from the old `/workspace` key, but make sure that:

- File paths in `args` or `env` that reference `/workspace/...` are rewritten
  to `/workspace/weekof-life/...` if they belong to this project
- API keys / tokens in `env` blocks are preserved verbatim
- The `type` field (`stdio` / `http` / `sse`) is preserved

Run them sequentially, not in parallel — `add-json` writes to `.claude.json`
and parallel writes can corrupt the file.

## Step 4 — Verify

Run `claude mcp list` and confirm every transferred MCP shows as connected.

For any MCP that fails to connect:

1. Check if the binary or npx package is actually installed in this container
   (containers vary — see `~/bin/` and `which <command>`)
2. Check if the firewall (`init-firewall.sh`) allows the MCP's outbound domain
3. Check the MCP server logs / error output

Report a final table:

| MCP | Status | Notes |
|-----|--------|-------|
| context7 | ✓ connected | http to mcp.context7.com |
| ...     | ...           | ...                      |

## Step 5 — Update the migration log

In `/workspace/weekof-life/MEMORY-ISOLATION-FIX.md`, find the "Completed" table
near the bottom and update the weekof-life row's Status column to:
`Done (memory + MCPs)`.

## Rules

- NEVER print secret values from `env` blocks to the conversation. If a config
  contains a token, transfer it but redact it in any summary you show me.
- NEVER delete the old `/workspace` key from `.claude.json` — other projects
  still need it until they migrate.
- If `.claude.json` is missing the old `/workspace` key entirely, STOP and tell me —
  it may have been already cleaned up, in which case I'll point you at a backup.
```

---

## Why this exists as a separate file

The current Claude session created the isolated memory directory and updated `devcontainer.json`, but the MCP transfer can ONLY happen AFTER the rebuild — at that point Claude Code is looking at the new `/workspace/weekof-life` workspace key in `.claude.json`, which is empty. This file lets future-Claude pick up exactly where current-Claude had to stop.

## After completion

Once MCPs are transferred and verified, this file can be deleted (or kept as a reference for migrating other projects).
