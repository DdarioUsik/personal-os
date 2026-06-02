# Dev Container Template

Reusable template for secure, isolated dev environments on macOS (Docker Desktop) with Claude Code pre-installed.

## What's Included

| Component | Details |
|---|---|
| **Base image** | Node.js 20 (Debian), optional Python |
| **Shell** | Zsh + Powerlevel10k + fzf |
| **AI tooling** | Claude Code CLI, configurable MCP servers |
| **Editor** | VS Code extensions: ESLint, Prettier, GitLens |
| **Git tools** | git, gh CLI, git-delta for diffs |
| **Network** | Default-deny firewall with whitelist-only outbound |
| **DB access** | PostgreSQL on host machine (port 5432) |
| **SSH** | Host SSH keys forwarded into container |

## Quick Start

```bash
# 1. Copy and init
cp -r template-container-dev my-new-project
cd my-new-project
git init

# 2. Run setup wizard
claude   # or open in VS Code with Claude Code
```

Then run:
```
/setup-dev-container
```

The setup wizard will ask about your task, tech stack, services, MCP servers, and skills — then generate everything: CLAUDE.md, project structure, firewall rules, container config, and install skills from skills.sh.

## What the Setup Wizard Does

1. **Understands your task** — project type (operational/mini/medium/exploration), description, tech stack
2. **Configures services** — asks what APIs/services you'll use, configures firewall whitelist
3. **Sets up MCP servers** — Playwright, Atlassian, Slack, custom MCPs
4. **Installs skills** — searches skills.sh for relevant skills, offers to copy from your other projects
5. **Configures container** — name, SSH key, unique Docker volumes
6. **Generates CLAUDE.md** — comprehensive project context for Claude Code
7. **Creates project structure** — appropriate dirs and template files based on project type
8. **Sets up git remote** — optional

## Required Agent Routing Step

Before adding agents, skills, slash commands, or sub-agent specs to a new project, query the central registry:

```bash
python3 ../../_system/scripts/pc.py agent list
python3 ../../_system/scripts/pc.py agent run <agent-id> "<project task>" --tool codex
```

Use this decision rule:

- If an existing core agent or skill fits, reuse it.
- If local context is needed, create a thin wrapper that points to the core asset.
- If no existing asset fits, create a new one with metadata and run the registry update afterward.
- Do not duplicate agents just because the new project has its own folder.

## Manual Setup

If you prefer manual configuration, see the sections below.

### Container name & volumes

Edit `.devcontainer/devcontainer.json` — replace ALL occurrences of `TEMPLATE-RENAME-ME` with your project name:

```jsonc
{
  "name": "my-project",
  "mounts": [
    "source=my-project-bashhistory,...",      // per-project
    "source=claude-code-config,...",           // shared (MCPs carry over)
  ]
}
```

### SSH key

```jsonc
"GIT_SSH_COMMAND": "ssh -i /home/node/.ssh/your_key -F /dev/null"
```

### Firewall domains

Edit `.devcontainer/init-firewall.sh` — add domains to the `for domain in ...` block.

### MCP servers

Add to `mcp.servers` in `.devcontainer/devcontainer.json` under `customizations.vscode.settings`.

### Skills

This template ships with the [skill-creator](https://github.com/anthropics/skills/tree/main/skills/skill-creator) skill pre-installed at `.claude/skills/skill-creator/`. It helps you create and iterate on new skills for your project — use it by saying "help me build a skill for [your use case]".

For a comprehensive guide on building skills (structure, frontmatter, testing, distribution), see [docs/SKILLS-GUIDE.md](docs/SKILLS-GUIDE.md). The setup wizard also uses this guide (via `.claude/reference/skills-guide.md`) to audit installed skills.

```bash
# Search available skills
npx skills find <query>

# Install for Claude Code
npx skills add <source> --skill <name> -a claude-code -y
```

## Memory Isolation

All devcontainers share a single `claude-code-config` Docker volume mounted at `/home/node/.claude`. By default, every container uses `"workspaceFolder": "/workspace"`, which means Claude Code derives the **same memory path** for all projects — causing cross-contamination between projects.

**Fix:** give each project a unique workspace path in `devcontainer.json`:

```jsonc
{
  "workspaceMount": "source=${localWorkspaceFolder},target=/workspace/my-project,type=bind,consistency=delegated",
  "workspaceFolder": "/workspace/my-project"
}
```

This makes Claude Code store memories at `/home/node/.claude/projects/-workspace-my-project/memory/` instead of the shared `-workspace` path.

For the full migration guide (cleanup prompt, checklist, bind mount updates), see [docs/MEMORY-ISOLATION-FIX.md](docs/MEMORY-ISOLATION-FIX.md).

### MCP Servers in Isolated Environments

Memory isolation also **isolates MCP servers**. Claude Code stores per-project MCPs in `.claude.json` keyed by the `workspaceFolder` path. When you change from `/workspace` to `/workspace/my-project`, the new path starts with **zero local MCPs** — even though the old `/workspace` path still has all of them on the same shared Docker volume.

**This is the #1 gotcha after enabling memory isolation.** The `/mcp` dialog will only show cloud MCPs (claude.ai). All local MCPs (context7, brave-search, telegram-mcp, etc.) must be explicitly transferred.

#### How to transfer MCPs after isolation

1. **Discover existing MCPs** from the old shared config:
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

2. **Ask Claude to transfer them** (recommended — handles JSON escaping):
   ```
   Read the MCP servers configured for "/workspace" in /home/node/.claude/.claude.json
   (under projects["/workspace"].mcpServers). List them all, ask me which to transfer,
   then run `claude mcp add-json <name> '<config>'` for each selected one.
   Skip MCPs with paths specific to other projects.
   ```

3. **Or transfer manually** with `claude mcp add-json`:
   ```bash
   claude mcp add-json context7 '{"type":"http","url":"https://mcp.context7.com/mcp","headers":{"CONTEXT7_API_KEY":"your-key"}}'
   claude mcp add-json brave-search '{"type":"stdio","command":"npx","args":["-y","@modelcontextprotocol/server-brave-search"],"env":{"BRAVE_API_KEY":"your-key"}}'
   ```

4. **Verify:** `claude mcp list`

#### Where MCP configs live

| Location | Scope | When to use |
|---|---|---|
| `.claude.json` on shared volume (per project path) | Per-project, via `claude mcp add` | **Most MCPs go here** — this is what `claude mcp add` writes to |
| `.devcontainer/devcontainer.json` → `mcp.servers` | Per-project, via VS Code | VS Code MCP support (e.g., Playwright) |
| Shared volume `/home/node/.claude/settings.json` | All containers | MCPs you want everywhere (rare — most should be per-project) |
| `.claude/settings.json` in project root | Per-project, travels with repo | MCPs that should be in version control |

> **Tip:** The setup wizard (`/setup-dev-container`) handles MCP transfer automatically — it reads the old `/workspace` config and asks which MCPs to bring over. If you're setting up manually, use the steps above.

## Architecture

```
.devcontainer/
  devcontainer.json   # Container config, VS Code settings, mounts, MCPs
  Dockerfile          # Image: Node 20, zsh, Claude Code, dev tools
  init-firewall.sh    # Network whitelist (runs on container start)
.claude/
  commands/           # Slash commands (/setup-dev-container)
  skills/             # Claude Code skills (skill-creator pre-installed)
  reference/          # Skills guide (used by setup wizard for auditing)
docs/
  SKILLS-GUIDE.md           # Complete guide to building skills for Claude
  MEMORY-ISOLATION-FIX.md   # Memory isolation migration guide
  CLAUDE-philosophy-*.md    # Claude Code philosophy & CLAUDE.md best practices
CLAUDE.md             # Project context (generated by setup wizard)
SETUP.md              # This file
```

### Network Security

Default-deny firewall. Base whitelist:

| Destination | Purpose |
|---|---|
| GitHub (web, api, git IPs) | Code hosting, `gh` CLI |
| registry.npmjs.org | npm packages |
| api.anthropic.com | Claude Code API |
| sentry.io | Error tracking |
| statsig.anthropic.com, statsig.com | Feature flags |
| Host local network | PostgreSQL, local services |
| DNS (port 53) | Domain resolution |
| SSH (port 22) | Git over SSH |

Setup wizard adds more domains based on your services.

### Volumes

| Volume | Target | Scope | Purpose |
|---|---|---|---|
| `<name>-bashhistory` | `/commandhistory` | Per-project | Shell history |
| `claude-code-config` | `/home/node/.claude` | **Shared** | Claude Code config + MCP servers (shared across all containers) |
| Host `~/.ssh` | `/home/node/.ssh` | Host bind | SSH keys |

## Troubleshooting

### `/setup-dev-container` shows "Unknown skill"

Run `git init` first. Claude Code only discovers skills in git repositories.

### Container build fails at firewall step

Retry — the firewall init is idempotent. Fails if GitHub API or DNS is temporarily down.

### Can't reach a service

Add the domain to `init-firewall.sh` and rebuild.

### PostgreSQL connection refused

On macOS Docker Desktop, use `host.docker.internal` instead of `localhost`.
