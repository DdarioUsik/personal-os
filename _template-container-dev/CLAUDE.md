# Dev Container Template

This is a fresh copy from the dev container template. Run `/setup-dev-container` to configure this project.

## Quick Reference

- `.devcontainer/` — Container config (Dockerfile, firewall, devcontainer.json)
- `.claude/commands/` — Slash commands (setup wizard)
- `.claude/reference/skills-guide.md` — Skills building guide (used for auditing installed skills)
- `SETUP.md` — Manual setup instructions

## Agent Registry Rule

Before creating any new project-specific agent, skill, command, or sub-agent, route the request through:

```bash
python3 ../../_system/scripts/pc.py agent list
python3 ../../_system/scripts/pc.py agent run <agent-id> "<task>" --tool codex
```

Use the returned existing agents and skills first. Create a new local agent only when the registry shows a real capability gap; prefer thin wrappers around core agents when local project context is the only difference.
