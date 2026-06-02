# Agent Run: Weekly Review Agent

- Agent id: `weekly-review`
- Runtime: `codex`
- Weight: `medium`
- Parallel group: `default`
- Task: <task>

## Contract
Reviews the current system state and surfaces open loops, priorities, and stale areas.

## Instructions
- Start from the most recent review and current priorities.
- Prefer concise summaries and next actions.
- Do not rewrite generated files.

## Writable Areas
- `Analytics/**`
- `_memory/sessions/**`

## Tools
- `filesystem`
- `shell`

## Always Read First
- `_memory/index.json`
- `_system/STATE.md` if present

## Context Files
- `Analytics/CLAUDE.md`
- `Analytics/README.md`
- `Analytics/project-context.md`
- `Personal/CLAUDE.md`
- `Personal/README.md`
- `Personal/project-context.md`
- `Work/README.md`
- `Finance/CLAUDE.md`
- `Finance/README.md`
- `Finance/project-context.md`
- `Second-Brain/CLAUDE.md`
- `Second-Brain/context/who-i-am.md`
- `Second-Brain/project-context.md`

## Output Requirements
- State what files you read.
- State what files you changed or would change.
- If durable memory should change, write or propose a session note under `_memory/sessions/`.
- For parallel reviews, keep output scoped to this agent contract and do not rewrite generated files unless asked.
