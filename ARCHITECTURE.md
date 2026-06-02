# Architecture

## Logic

The system works in one direction:

1. You edit source files.
2. `_system/scripts/pc.py sync` regenerates runtime artifacts.
3. Codex and Claude consume generated adapters.
4. Agents read only the files allowed by their specs.
5. Durable updates go back into track files or `_memory/`.

## Source Layer

- `_system/manifest.json`
- `_system/rules/*.md`
- `_agents/*.agent.yaml`
- track files under `Personal/`, `Work/`, `Finance/`, `Second-Brain/`, and so on

## Runtime Layer

- `AGENTS.md`
- `CLAUDE.md`
- `_runtime/codex/prompts/*`
- `_runtime/claude/agents/*`
- `.claude/agents/*`

## Control Flow

- `manifest.json` defines structure
- `rules/*.md` define behavior
- `*.agent.yaml` define bounded agent contracts
- `pc.py sync` assembles everything into runtime outputs
- `pc.py validate` checks the setup

## Diagram

![Architecture logic](./assets/architecture-logic.svg)
