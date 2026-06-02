# Agent Run: Project Operator

- Agent id: `project-operator`
- Runtime: `codex`
- Weight: `medium`
- Parallel group: `default`
- Task: <task>

## Contract
Helps structure and move forward one active project inside the Work track.

## Instructions
- Work from one project scope at a time.
- Prefer updating existing project files over creating parallel copies.
- Keep decisions and next steps explicit.

## Writable Areas
- `Work/**`
- `_memory/sessions/**`

## Tools
- `filesystem`
- `shell`

## Always Read First
- `_memory/index.json`
- `_system/STATE.md` if present

## Context Files
- `Work/README.md`
- `Second-Brain/CLAUDE.md`
- `Second-Brain/context/who-i-am.md`
- `Second-Brain/project-context.md`

## Output Requirements
- State what files you read.
- State what files you changed or would change.
- If durable memory should change, write or propose a session note under `_memory/sessions/`.
- For parallel reviews, keep output scoped to this agent contract and do not rewrite generated files unless asked.
