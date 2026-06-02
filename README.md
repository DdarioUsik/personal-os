# Personal OS Starter

A public starter kit for building a personal operating system with:

- track-based folders
- one source of truth in `_system/`
- generated runtime adapters for Codex and Claude Code
- lightweight agent specs in `_agents/*.agent.yaml`
- a clean separation between source files and generated runtime files

This repo is meant to be copied, renamed, and reshaped.

## What Is Special About This System

Most personal systems fail for one of two reasons:

- they are too loose, so everything turns into scattered notes
- they are too technical, so only the original builder can maintain them

This starter is designed to sit in the middle.

Its defining traits:

- clear track-based structure instead of one giant knowledge dump
- one visible source of truth in `_system/`
- generated runtime files, so tool-specific prompts are not maintained by hand
- bounded agents with explicit read/write scopes
- a filesystem layout that stays understandable even before deep customization

The point is not to give people a perfect system.
The point is to give them a usable architecture they can start with immediately and then gradually adapt.

## Who This Is For

This starter is useful if you want:

- one structured place for personal, work, finance, and thinking notes
- an AI-friendly filesystem instead of scattered docs and chats
- explicit source-of-truth rules
- reusable local agent prompts without hardcoding your whole life into one file

This starter is especially aimed at:

- people who are just beginning to build their own system
- specialists who are not deep infrastructure engineers
- founders, operators, consultants, and knowledge workers who want structure without building everything from zero
- people who want to understand the architecture by opening folders, not by reading a long technical manual

If someone is highly technical, they can extend or rebuild it later.
But the starter is intentionally optimized for people who need a strong starting point, not for people who want to invent a framework from scratch.

It is not a full app. It is a filesystem-first operating skeleton.

## Visual Overview

![Architecture logic](./assets/architecture-logic.svg)

A more explicit breakdown is in [ARCHITECTURE.md](./ARCHITECTURE.md).

## Architecture

The core rule is simple:

- edit source files
- generate runtime files
- keep durable context in the filesystem

### Source Files

- `_system/manifest.json`
- `_system/rules/*.md`
- `_agents/*.agent.yaml`
- your track files under `Personal/`, `Work/`, `Finance/`, and so on

### Generated Files

- `AGENTS.md`
- `CLAUDE.md`
- `_runtime/*`
- `.claude/agents/*`

Do not edit generated files by hand.

## Folder Model

- `Personal/` — goals, health, habits, private operating notes
- `Family/` — shared plans and logistics
- `Finance/` — budget, expenses, reports, decisions
- `Work/` — projects, clients, experiments
- `Second-Brain/` — decisions, context, thinking
- `Analytics/` — reviews and metrics
- `Systems/` — process and automation notes
- `_system/` — the kernel: manifest, rules, scripts, templates
- `_agents/` — canonical runtime agent specs
- `_runtime/` — generated runtime outputs

## Quick Start

1. Download or clone this folder.
2. Rename the owner and system metadata in `_system/manifest.json`.
3. Replace the example profile in `Second-Brain/context/who-i-am.md`.
4. Rewrite `_system/rules/*.md` to match your operating style.
5. Generate runtime files:

```bash
python3 _system/scripts/pc.py sync
python3 _system/scripts/pc.py validate
```

6. Inspect:
   - `AGENTS.md`
   - `CLAUDE.md`
   - `_runtime/codex/prompts/`

## How It Works

### 1. `_system/manifest.json`

This defines:

- the track structure
- source-of-truth paths
- output files
- agent registry paths
- project template settings

### 2. `_system/rules/*.md`

These are the behavior rules that get assembled into `AGENTS.md` and `CLAUDE.md`.

### 3. `_system/scripts/pc.py`

This is the main control CLI. It handles:

- `sync`
- `validate`
- `memory-index`
- `agent list`
- `agent run`

### 4. `_agents/*.agent.yaml`

These are the canonical runtime specs. Each agent defines:

- what it reads
- what it writes
- which runtimes it supports
- what instructions it follows

## Example Commands

Generate runtime files:

```bash
python3 _system/scripts/pc.py sync
```

Validate the setup:

```bash
python3 _system/scripts/pc.py validate
```

List available agents:

```bash
python3 _system/scripts/pc.py agent list
```

Run one agent:

```bash
python3 _system/scripts/pc.py agent run weekly-review "Review the system and surface open loops" --tool codex
```

## New Projects

For dev or client workspaces:

```bash
python3 _system/scripts/new_project.py "project-name" --track Work
```

This copies `_template-container-dev/` into `Work/project-name/` and prepares a dedicated dev container skeleton.

## Design Principles

- filesystem first
- source of truth over duplication
- scripts over agent magic for repeatable work
- narrow reads, explicit writes
- generated runtime outputs instead of hand-maintained prompt sprawl

## Suggested Customization Path

1. Keep the structure.
2. Rewrite the rules.
3. Replace the example profile.
4. Remove tracks you do not need.
5. Add only a few useful agents first.
6. Expand after real use reveals the gaps.
