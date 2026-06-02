# Memory Isolation Fix for Dev Containers

## Problem

All devcontainers share a single Claude Code config volume (`claude-code-config`) mounted at `/home/node/.claude`. When containers use `"workspaceFolder": "/workspace"`, Claude Code derives the **same memory path** for all projects:

```
/home/node/.claude/projects/-workspace/memory/MEMORY.md
```

This causes **cross-contamination**: memories from all projects leak into each other.

## Root Cause

Claude Code generates the memory path from `workspaceFolder`. Same folder = same path. The shared Docker volume makes it visible to every container.

## Fix (Option A — Unique workspace paths)

In each project's `devcontainer.json`, change **two fields**:

```jsonc
{
  // BEFORE (all projects share /workspace)
  "workspaceMount": "source=${localWorkspaceFolder},target=/workspace,type=bind,consistency=delegated",
  "workspaceFolder": "/workspace",

  // AFTER (each project gets unique path)
  "workspaceMount": "source=${localWorkspaceFolder},target=/workspace/PROJECT_NAME,type=bind,consistency=delegated",
  "workspaceFolder": "/workspace/PROJECT_NAME"
}
```

Replace `PROJECT_NAME` with the actual project slug (e.g., `dai`, `digital-presence`, `stickervibe`, `gamerthor`).

This gives each project a unique memory path:
```
/home/node/.claude/projects/-workspace-dai/memory/
/home/node/.claude/projects/-workspace-digital-presence/memory/
/home/node/.claude/projects/-workspace-stickervibe/memory/
/home/node/.claude/projects/-workspace-gamerthor/memory/
```

### Also update any bind mounts that reference /workspace

If your `mounts` array has bind mounts targeting `/workspace/...`, update them too:

```jsonc
// BEFORE
"source=${localEnv:HOME}/telegram-downloads,target=/workspace/telegram-downloads,type=bind"

// AFTER
"source=${localEnv:HOME}/telegram-downloads,target=/workspace/dai/telegram-downloads,type=bind"
```

### Hardcoded paths in code

After changing `workspaceFolder`, grep your codebase for hardcoded `/workspace/` paths that may break:

```bash
grep -r '/workspace/' --include='*.py' --include='*.ts' --include='*.json' --include='*.sh' | grep -v node_modules | grep -v .git
```

## After Rebuild: Transfer MCP Servers

Memory isolation also **isolates MCP servers**. Claude Code stores per-project MCPs in `.claude.json` keyed by the project's `workspaceFolder` path. When you change from `/workspace` to `/workspace/PROJECT_NAME`, the new path has **zero MCPs** — even though the old `/workspace` path still has all of them on the same shared Docker volume.

### Why this happens

```
# Old path (shared by all projects):
.claude.json → projects["/workspace"].mcpServers = { context7, brave-search, telegram-mcp, ... }

# New isolated path (empty):
.claude.json → projects["/workspace/PROJECT_NAME"].mcpServers = {}
```

The MCPs are NOT deleted — they're still under the old `/workspace` key. The new project path simply has none configured yet.

### Step-by-step: Transfer MCPs to the isolated project

1. **List MCPs from the old shared config:**
   ```bash
   python3 -c "
   import json
   with open('/home/node/.claude/.claude.json') as f:
       d = json.load(f)
   mcps = d.get('projects', {}).get('/workspace', {}).get('mcpServers', {})
   for name, cfg in mcps.items():
       mtype = cfg.get('type', 'stdio')
       print(f'  {name} ({mtype})')
   "
   ```

2. **Give Claude this prompt** (or run manually for each MCP):
   ```
   Read the MCP servers configured for the old "/workspace" project in /home/node/.claude/.claude.json
   (under projects["/workspace"].mcpServers).

   List all MCPs found and ask me which ones to transfer to this project.
   For each selected MCP, run `claude mcp add-json <name> '<json>'` to add it
   to the current project path.

   Skip MCPs that reference paths specific to other projects (e.g., /workspace/bkg-postgress-mcp/).
   ```

3. **Verify:**
   ```bash
   claude mcp list
   ```

### Alternative: Add MCPs manually

If you know exactly which MCPs you need:
```bash
# HTTP-type MCP
claude mcp add-json context7 '{"type":"http","url":"https://mcp.context7.com/mcp","headers":{"CONTEXT7_API_KEY":"your-key"}}'

# stdio-type MCP
claude mcp add-json brave-search '{"type":"stdio","command":"npx","args":["-y","@modelcontextprotocol/server-brave-search"],"env":{"BRAVE_API_KEY":"your-key"}}'
```

## After Rebuild: Clean Up Existing Memory

The old shared `-workspace` memory directory contains cross-contaminated data from all projects. After rebuilding each container, run this **once** to migrate relevant memories.

### Step-by-step (run in each rebuilt container)

1. **Verify the new memory path is active:**
   ```bash
   # Claude Code should show /workspace/PROJECT_NAME as cwd
   # Memory goes to: /home/node/.claude/projects/-workspace-PROJECT_NAME/memory/
   ```

2. **List old shared memories:**
   ```bash
   ls /home/node/.claude/projects/-workspace/memory/
   ```

3. **Give Claude this prompt:**

```
Read /home/node/.claude/projects/-workspace/memory/MEMORY.md and all .md files in that directory.

This memory was shared across multiple projects and contains cross-contaminated data.

Your task:
1. Identify which memories are relevant to THIS project (check CLAUDE.md for project context)
2. Create a new clean MEMORY.md in the correct isolated memory path for this workspace
3. Copy ONLY the relevant memory files (user preferences, feedback rules, and project-specific memories)
4. Discard memories from other projects (they will be cleaned up in their own containers)

Keep these UNIVERSAL memories (apply to all projects):
- User profile (name, preferences, communication style)
- Feedback rules (general patterns like "never overwrite DB with seed scripts")
- 1Password patterns and rate limits
- Dev environment patterns (no sudo, ~/bin, op token in ~/.zshrc)
- Telegram MCP usage patterns
- Google Sheets patterns

Discard PROJECT-SPECIFIC memories that don't belong here:
- Other project configs (Linear prefixes, service IDs, vault names)
- Other project state (redemption counts, deployment URLs)
- Other project env vars, API keys references

After migration, create a project memory file for THIS project based on CLAUDE.md
and what you learn from exploring the codebase.
```

## Verification

After migration, verify isolation:

```bash
# Should show separate dirs per project
ls /home/node/.claude/projects/

# Each dir should have its own MEMORY.md with only relevant content
cat /home/node/.claude/projects/-workspace-PROJECT_NAME/memory/MEMORY.md
```

## Checklist (per project)

- [ ] Update `devcontainer.json` — change `workspaceMount` target and `workspaceFolder`
- [ ] Update any bind mounts referencing old `/workspace/` paths
- [ ] Check for hardcoded `/workspace/` paths in code
- [ ] Rebuild container
- [ ] Verify Claude Code cwd shows `/workspace/PROJECT_NAME`
- [ ] **Transfer MCP servers** from old `/workspace` config (see "Transfer MCP Servers" above)
- [ ] Verify MCPs are connected: `claude mcp list`
- [ ] Run cleanup prompt to migrate relevant memories
- [ ] Verify new memory path has clean, project-only content

## After ALL projects are migrated

- [ ] Delete old shared memory: `rm -rf /home/node/.claude/projects/-workspace/memory/`
- [ ] Verify no container still uses `/workspace` as workspaceFolder

## Completed

| Project | Slug | Date | Status |
|---------|------|------|--------|
| DAI | `dai` | 2026-03-29 | Done |
| winauth-cli | `winauth-cli` | 2026-04-05 | Done (memory + MCPs) |
| Digital Presence | `digital-presence` | — | Pending |
| StickerVibe | `stickervibe` | — | Pending |
| GamerThor | `gamerthor` | — | Pending |
