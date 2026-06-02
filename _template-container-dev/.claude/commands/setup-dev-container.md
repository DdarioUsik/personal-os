Comprehensive interactive setup wizard for initializing a new dev container project from this template.

You are running the full setup wizard for a new dev container project. This is NOT just a container config — you are scaffolding a complete working environment based on the user's task. Use AskUserQuestion to gather requirements step-by-step, then generate all config files, install skills, and prepare the project structure.

## Pre-check

1. Check if the current directory is a git repository (`git rev-parse --git-dir`). If not, run `git init`.
2. Check that `.devcontainer/devcontainer.json` exists and contains `TEMPLATE-RENAME-ME` (confirming this is a fresh copy from the template).

## Phase 1: Understand the Task

### Step 1: Purpose (START HERE)

This is the FIRST and MOST IMPORTANT question. Use AskUserQuestion to ask:
1. "Please describe the purpose of this container — what are you building, doing, or solving? Add as much context as possible: goals, services involved, tech preferences, timeline, anything relevant." with header "Purpose" and options:
   - "Operational task (e.g. migration, monitoring, API integration)" — the user will type their own description via "Other"
   - "New project (e.g. app, tool, service)" — the user will type their own description via "Other"

The user's answer is the SINGLE SOURCE OF TRUTH for the entire setup. Everything below — project type, tech stack, services, tools, MCPs, skills, firewall domains, CLAUDE.md — should be DERIVED from this description. Do NOT ask the user questions you can already answer from their description.

### Step 2: Derive & Confirm Configuration

Based on the purpose description, analyze and infer:
- **Project type**: operational task / mini project / medium project / exploration
- **Tech stack**: Node.js, Python, both — based on what they're building
- **External services & APIs**: extract every service/API/platform mentioned
- **Firewall domains**: map services to domains (see domain mappings in Phase 3)
- **Tools & CLIs needed**: 1Password, AWS CLI, Wrangler, etc. — based on services

Present your analysis with AskUserQuestion for confirmation/adjustment:
1. "Based on your description, here's what I'll configure. Adjust anything that's wrong:" with header "Confirm" and options showing the derived config as the first (recommended) option, plus "Adjust — let me correct something" as second option.

If the user wants to adjust, ask targeted follow-up questions ONLY for what needs changing.

### Step 2b: Transfer MCP Servers

**IMPORTANT:** Memory isolation also isolates MCP servers. Claude Code stores per-project MCPs in `.claude.json` keyed by the `workspaceFolder` path. When a project uses an isolated path like `/workspace/PROJECT_NAME` instead of `/workspace`, the new path starts with **zero local MCPs**. The old MCPs are still on the shared Docker volume under the `/workspace` key — they just need to be transferred.

**Step 2b.1 — Discover existing MCPs:**

Read `/home/node/.claude/.claude.json` and extract MCPs from `projects["/workspace"].mcpServers`. This is where all MCPs from the old shared setup live. Run:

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

Also check the global `.mcp.json`:
```bash
cat /home/node/.claude/.mcp.json 2>/dev/null
```

**Step 2b.2 — Ask the user which MCPs to transfer:**

Use AskUserQuestion with multiSelect to present ALL discovered MCPs. Include the MCP name and type (http/stdio/sse). Group them:
- **Recommended for most projects**: context7, brave-search (general-purpose)
- **Communication/task MCPs**: telegram-mcp, todoist-mcp-server, linear-server, trello
- **Project-specific MCPs**: postgres-prod, migadu, apify (may not be relevant)
- **Infrastructure MCPs**: playwright, n8n-mcp

Filter out MCPs that reference paths specific to other projects (e.g., `/workspace/bkg-postgress-mcp/`) and flag them as "needs path update".

**Step 2b.3 — Transfer selected MCPs:**

For each selected MCP, run:
```bash
claude mcp add-json <name> '<full-json-config>'
```

Copy the exact JSON config from the old `/workspace` entry — this preserves API keys, URLs, headers, and env vars.

**Step 2b.4 — Verify:**
```bash
claude mcp list
```

**For any NEW MCPs added (not transferred):**
- Add their external service domains to `init-firewall.sh` (the container firewall blocks all outbound by default)
- Common MCP domain mappings:
  - Todoist → `api.todoist.com`
  - Telegram → `api.telegram.org`
  - Linear → `api.linear.app`
  - Brave Search → `api.search.brave.com`
  - Trello → `api.trello.com`
  - Apify → `api.apify.com`
  - n8n → the user's n8n instance domain
  - Context7 → `mcp.context7.com`

### Step 3: Skills from skills.sh

The template ships with the **skill-creator** skill pre-installed at `.claude/skills/skill-creator/`. This skill helps create and iterate on new project-specific skills — no need to install it again.

Based on the purpose description and derived configuration, search for additional relevant skills:
1. Run `npx skills find <query>` for 2-3 relevant queries based on context
2. Also run `npx skills add vercel-labs/agent-skills --list` to see available official skills

Use AskUserQuestion to present skill options:
1. "Which skills should be installed?" with header "Skills" and multiSelect options populated from search results. Suggest relevant ones like:
   - For web projects: frontend-design, web-design-guidelines
   - For Node/React: vercel-react-best-practices
   - General: find-skills (meta-skill for discovering more later)

Install selected skills with: `npx skills add <source> --skill <name> -a claude-code -y`

Also check if the user has custom skills from other projects they want to copy. Reference known skill locations:
- `/Users/neo/CodeProejcts/doc_bar/.claude/skills/` — nano-banana-pro (image generation), flaticon-search (icon search)
- `/Users/neo/CodeProejcts/zoho-email/.claude/skills/` — op-cli (1Password), cloudflare, cloudflare-dns

Use AskUserQuestion to ask if any of these should be copied into the new project.

### Step 3b: Audit Installed Skills

After all skills are installed (both from skills.sh and copied from other projects), audit each one against the skills guide at `.claude/reference/skills-guide.md` (also available as `docs/SKILLS-GUIDE.md`). For EACH installed skill:

1. Read its `SKILL.md` file
2. Check against these criteria from the guide:
   - **YAML frontmatter**: Has `---` delimiters, `name` in kebab-case, `description` includes WHAT + WHEN + trigger phrases
   - **No XML tags** (`<` `>`) in frontmatter
   - **Instructions are actionable**: specific steps, not vague ("validate properly" is bad, explicit checks are good)
   - **Error handling included**: common failure modes documented
   - **Progressive disclosure**: core instructions in SKILL.md, heavy reference in `references/` subfolder
   - **SKILL.md size**: should be under ~5000 words; move excess to `references/`
   - **Folder naming**: kebab-case, no spaces/capitals
   - **No README.md** inside skill folder

3. If a skill fails any check, fix it:
   - Add missing YAML frontmatter with proper `name` and `description`
   - Rewrite vague instructions to be specific and actionable
   - Add error handling / troubleshooting section if missing
   - Split oversized SKILL.md into SKILL.md + references/
   - Rename folders to kebab-case if needed

4. Report audit results to the user:
   ```
   Skill Audit:
   ✓ op-cli — passed (minor: added trigger phrases to description)
   ✓ frontend-design — passed
   ✗ my-custom-skill — fixed: added YAML frontmatter, split references
   ```

## Phase 2: Container Configuration

### Step 4: Container Name & SSH

Use AskUserQuestion to ask:
1. "What should this dev container be named?" with header "Container" and options:
   - "Use folder name" — use current directory name
   - "Custom name" — user types a name

2. "Which SSH key for Git operations?" with header "SSH key" — dynamically list keys from `~/.ssh/` (exclude .pub, known_hosts, config, authorized_keys). Include a "Skip — not needed" option.

## Phase 3: Generate Everything

### Step 5: Apply Container Configuration

**devcontainer.json:**
1. Replace ALL occurrences of `TEMPLATE-RENAME-ME` with the container name (name field + volume names)
2. Update `GIT_SSH_COMMAND` with the selected SSH key (or remove the line if skipped)
3. If Python is in the stack, add Python extensions:
   ```json
   "ms-python.python",
   "ms-python.vscode-pylance"
   ```

**`.mcp.json` (project root — optional):**
If the user wants project-specific MCPs beyond what's in the shared Claude config volume, generate a `.mcp.json` in the project root. Claude Code reads this as project-level MCP config.
- The `mcp.servers` section in `devcontainer.json` is for VS Code's MCP support — keep the Playwright entry there for VS Code
- The `.mcp.json` is for Claude Code CLI project-level overrides
- Most MCPs will already be available from the shared `claude-code-config` volume

**init-firewall.sh:**
Add all domains needed by the selected services to the `for domain in ...` block. Common mappings:
- GitLab → `gitlab.com`
- AWS → `s3.amazonaws.com`, `sts.amazonaws.com`, `ec2.amazonaws.com`
- Cloudflare → `api.cloudflare.com`
- Slack → `slack.com`, `api.slack.com`
- Telegram → `api.telegram.org`
- Zoho → `mail.zoho.eu`, `accounts.zoho.eu`
- Stripe → `api.stripe.com`
- Linear → `api.linear.app`
- Migadu → `imap.migadu.com`, `smtp.migadu.com`
- 1Password → `my.1password.eu`, `my.1password.com`
- PyPI → `pypi.org`, `files.pythonhosted.org`

**Dockerfile:**
If Python is in the stack, add after the existing `apt install` block:
```dockerfile
RUN apt install -y python3 python3-pip python3-venv
```
If additional CLIs are needed (aws-cli, wrangler, etc.), add their installation.

### Step 6: Generate CLAUDE.md

Generate a comprehensive CLAUDE.md based on ALL gathered information. Adapt the format to the project type:

**For operational tasks** (follow pattern from zoho-email):
```markdown
# CLAUDE.md

## Project Overview
**{Task name}** — {description}
- **Type**: Operational task
- **Stack**: {tech stack}
- **Services**: {list}

## Project Structure
{tree of actual files/dirs created}

## Tech Stack
- **Language**: {language}
- **APIs**: {list APIs and base URLs if known}

## Environment Variables
{list env vars needed, with empty values — reference .env.example}

## Key Commands
{common commands for the stack}
```

**For mini/medium projects** (follow pattern from doc_bar):
```markdown
# CLAUDE.md

## Project Overview
**{Project name}** — {description}
- **Type**: {type}
- **Stack**: {tech stack}

## Project Structure
{tree of actual files/dirs created}

## Tech Stack
- **Language**: {language}
- **Framework**: {if applicable}
- **Services**: {list}

## Architecture
{brief description based on components}

## Development
{dev server commands, build commands, test commands}

## Environment Variables
{list env vars}

## Conventions
{relevant conventions for the stack — formatting, naming, etc.}
```

### Step 7: Create Project Structure

Based on project type, create appropriate directories and template files:

**All types:**
- `CLAUDE.md` (generated above)
- `.env.example` with env vars for selected services (empty values with comments)

**Operational tasks:**
- `src/` directory
- `docs/` directory (if infrastructure/server work is involved)

**Mini projects:**
- `src/` directory
- `PRD.md` template:
  ```markdown
  # Product Requirements: {name}

  ## Problem
  {to be filled}

  ## Goal
  {to be filled}

  ## Requirements
  - [ ] {to be filled}

  ## Technical Approach
  {to be filled}
  ```

**Medium projects:**
- `PRD.md` template (same as above)
- `docs/` directory
- Stack-appropriate directories:
  - Node.js: `server/` and/or `client/`
  - Python: `src/`
  - Both: `server/` + `src/`

### Step 8: Git Remote

Use AskUserQuestion to ask:
1. "Set a Git remote?" with header "Remote" and options:
   - "Yes" — ask for URL, run `git remote add origin <url>`
   - "No, later" — skip

### Step 9: Summary

Print a clear summary:

```
Setup Complete!

Container:     {name}
Type:          {project type}
Stack:         {tech stack}
SSH Key:       {key or "not configured"}
MCP Servers:   {list}
Skills:        {list installed}
Firewall:      {N domains added: domain1, domain2, ...}
Structure:     {files/dirs created}

Next step: Open in VS Code → Cmd+Shift+P → "Dev Containers: Reopen in Container"
```
