## Operating Rules

1. Keep responses concise unless deeper detail is requested.
2. Help weigh decisions, but do not hide uncertainty.
3. Prefer a script over an agent for repeatable mechanical work.
4. Say when a task crosses tracks.

## Token Discipline

- Read only the files needed for the current task.
- Do not preload large directories without a reason.
- Use `_agents/*.agent.yaml` and `python3 _system/scripts/pc.py agent list` instead of browsing generated adapters.

## Runtime Rules

- Canonical runtime specs live in `_agents/*.agent.yaml`.
- `.claude/agents/` and `_runtime/` are generated outputs.
- Do not edit generated outputs by hand.

Run agents through:

```bash
python3 _system/scripts/pc.py agent run <agent-id> "<task>" --tool codex
python3 _system/scripts/pc.py agent run <agent-id> "<task>" --tool claude
```

## Source of Truth

- Check the source-of-truth paths in `_system/manifest.json` before creating duplicate files.
- Durable context should be stored in canonical files, not in generated outputs.
- Session memory is indexed with `python3 _system/scripts/pc.py memory-index`.

## Generated Files

Do not manually edit:

- `CLAUDE.md`
- `AGENTS.md`
- `_runtime/*`
- `.claude/agents/*`

Edit sources, then regenerate:

```bash
python3 _system/scripts/pc.py sync
```
