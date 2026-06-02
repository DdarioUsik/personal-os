#!/usr/bin/env python3
"""Personal Corp control CLI.

This is the small, runtime-neutral entrypoint. Canonical knowledge stays in
the filesystem; Claude Code and Codex get generated adapters.
"""
from __future__ import annotations

import argparse
import atexit
import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
AGENTS_DIR = ROOT / "_agents"
MEMORY_DIR = ROOT / "_memory"
RUNTIME_DIR = ROOT / "_runtime"
STATE_DIR = ROOT / "_system" / ".state"
RUNS_DIR = STATE_DIR / "runs"
LOCK_FILE = STATE_DIR / "pc.lock"
TEXT_SUFFIXES = {".md", ".txt", ".json", ".yaml", ".yml", ".py", ".sh", ".toml"}
REQUIRED_AGENT_KEYS = {"id", "title", "description", "runtimes", "reads", "writes", "tools", "instructions"}
PROFILE_LIMITS = {
    "safe": {"max_runs": 2, "max_heavy": 1},
    "balanced": {"max_runs": 3, "max_heavy": 1},
    "aggressive": {"max_runs": 5, "max_heavy": 2},
}
WEIGHT_SCORE = {"light": 1, "medium": 2, "heavy": 3}


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def run(command: list[str], timeout: int = 5) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(command, capture_output=True, text=True, timeout=timeout)
    except Exception as exc:
        return subprocess.CompletedProcess(command, 1, "", str(exc))


def memory_pressure() -> dict:
    result = run(["/usr/bin/memory_pressure"], timeout=5)
    output = result.stdout + result.stderr
    match = re.search(r"System-wide memory free percentage:\s+(\d+)%", output)
    free_percent = int(match.group(1)) if match else -1
    status = "unknown"
    if free_percent >= 45:
        status = "green"
    elif free_percent >= 25:
        status = "yellow"
    elif free_percent >= 0:
        status = "red"
    return {"free_percent": free_percent, "status": status, "raw": output}


def cpu_snapshot() -> float:
    result = run(["/usr/bin/top", "-l", "1", "-n", "0"], timeout=5)
    match = re.search(r"CPU usage:\s+.*?([\d.]+)% idle", result.stdout)
    if not match:
        return -1.0
    return max(0.0, min(100.0, 100.0 - float(match.group(1))))


def acquire_lock(reason: str) -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(str(LOCK_FILE), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        raise SystemExit(f"pc lock exists: {LOCK_FILE.relative_to(ROOT)}. Another pc operation may be running.")
    os.write(fd, f"{os.getpid()} {reason} {dt.datetime.now().isoformat(timespec='seconds')}\n".encode())
    os.close(fd)
    atexit.register(lambda: LOCK_FILE.exists() and LOCK_FILE.unlink())


def active_runs() -> list[dict]:
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    runs = []
    for path in sorted(RUNS_DIR.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        pid = int(data.get("pid", 0) or 0)
        alive = False
        if pid:
            try:
                os.kill(pid, 0)
                alive = True
            except OSError:
                alive = False
        if alive:
            data["_path"] = str(path)
            runs.append(data)
        else:
            path.unlink(missing_ok=True)
    return runs


def register_run(spec: dict, tool: str, profile: str) -> Path:
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    path = RUNS_DIR / f"{os.getpid()}.json"
    path.write_text(
        json.dumps(
            {
                "pid": os.getpid(),
                "agent": spec["id"],
                "tool": tool,
                "weight": spec.get("weight", "medium"),
                "parallel_group": spec.get("parallel_group", "default"),
                "profile": profile,
                "started_at": dt.datetime.now().isoformat(timespec="seconds"),
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    atexit.register(lambda: path.exists() and path.unlink())
    return path


def enforce_budget(spec: dict, profile: str, force: bool = False) -> list[str]:
    limits = PROFILE_LIMITS[profile]
    runs = active_runs()
    weight = spec.get("weight", "medium")
    warnings = []
    if len(runs) >= limits["max_runs"] and not force:
        raise SystemExit(f"parallel budget exceeded for {profile}: {len(runs)} active runs, max {limits['max_runs']}")
    heavy_runs = [r for r in runs if r.get("weight") == "heavy"]
    if weight == "heavy" and len(heavy_runs) >= limits["max_heavy"] and not force:
        raise SystemExit(f"heavy-agent budget exceeded for {profile}: {len(heavy_runs)} active heavy runs, max {limits['max_heavy']}")
    groups = {r.get("parallel_group") for r in runs}
    if spec.get("parallel_group") in groups:
        warnings.append(f"another run in parallel_group={spec.get('parallel_group')} is active")
    pressure = memory_pressure()
    if pressure["status"] == "red" and not force:
        raise SystemExit(f"memory pressure is red ({pressure['free_percent']}% free); use --force only if this is intentional")
    if pressure["status"] == "yellow":
        warnings.append(f"memory pressure is yellow ({pressure['free_percent']}% free)")
    return warnings


def parse_scalar(value: str):
    value = value.strip().strip('"').strip("'")
    if value.lower() == "true":
        return True
    if value.lower() == "false":
        return False
    return value


def parse_agent_spec(path: Path) -> dict:
    """Parse the intentionally tiny YAML subset used by *.agent.yaml."""
    data: dict = {}
    current_key: str | None = None
    current_map: str | None = None
    for raw in path.read_text(encoding="utf-8").splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        if not raw.startswith(" ") and ":" in raw:
            key, value = raw.split(":", 1)
            key = key.strip()
            value = value.strip()
            current_key = key
            current_map = None
            if value:
                data[key] = parse_scalar(value)
            elif key == "runtimes":
                data[key] = {}
                current_map = key
            else:
                data[key] = []
            continue
        stripped = raw.strip()
        if current_map and ":" in stripped:
            key, value = stripped.split(":", 1)
            data[current_map][key.strip()] = parse_scalar(value)
            continue
        if current_key and stripped.startswith("- "):
            data.setdefault(current_key, []).append(parse_scalar(stripped[2:]))
    data["_path"] = str(path.relative_to(ROOT))
    return data


def agent_specs() -> list[dict]:
    specs = [parse_agent_spec(path) for path in sorted(AGENTS_DIR.glob("*.agent.yaml"))]
    return sorted(specs, key=lambda item: item["id"])


def match_paths(pattern: str, limit: int = 80) -> list[Path]:
    pattern = pattern.strip()
    if not pattern:
        return []
    if any(ch in pattern for ch in "*?[]"):
        matches = sorted(ROOT.glob(pattern))
    else:
        path = ROOT / pattern
        if path.is_dir():
            matches = sorted(p for p in path.rglob("*") if p.is_file())
        elif path.exists():
            matches = [path]
        else:
            matches = []
    files = [p for p in matches if p.is_file() and p.suffix.lower() in TEXT_SUFFIXES]
    return files[:limit]


def memory_index() -> Path:
    MEMORY_DIR.mkdir(parents=True, exist_ok=True)
    entries = []
    for path in sorted(MEMORY_DIR.rglob("*")):
        if not path.is_file() or path.name == "index.json":
            continue
        if path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        stat = path.stat()
        entries.append(
            {
                "path": str(path.relative_to(ROOT)),
                "bytes": stat.st_size,
                "modified": dt.datetime.fromtimestamp(stat.st_mtime).isoformat(timespec="seconds"),
                "bucket": path.relative_to(MEMORY_DIR).parts[0] if len(path.relative_to(MEMORY_DIR).parts) > 1 else "root",
            }
        )
    out = MEMORY_DIR / "index.json"
    out.write_text(json.dumps({"generated_at": dt.datetime.now().isoformat(timespec="seconds"), "files": entries}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return out


def render_agent_prompt(spec: dict, task: str, tool: str) -> str:
    context_files: list[Path] = []
    for pattern in spec.get("reads", []):
        context_files.extend(match_paths(pattern))
    seen = set()
    unique_files = []
    for path in context_files:
        rel = str(path.relative_to(ROOT))
        if rel not in seen:
            seen.add(rel)
            unique_files.append(path)

    lines = [
        f"# Agent Run: {spec['title']}",
        "",
        f"- Agent id: `{spec['id']}`",
        f"- Runtime: `{tool}`",
        f"- Weight: `{spec.get('weight', 'medium')}`",
        f"- Parallel group: `{spec.get('parallel_group', 'default')}`",
        f"- Task: {task}",
        "",
        "## Contract",
        spec.get("description", ""),
        "",
        "## Instructions",
    ]
    lines += [f"- {item}" for item in spec.get("instructions", [])]
    lines += [
        "",
        "## Writable Areas",
    ]
    lines += [f"- `{item}`" for item in spec.get("writes", [])]
    lines += [
        "",
        "## Tools",
    ]
    lines += [f"- `{item}`" for item in spec.get("tools", [])] or ["- none"]
    lines += [
        "",
        "## Always Read First",
        "- `_memory/index.json`",
        "- `_system/STATE.md` if present",
        "",
        "## Context Files",
    ]
    if not unique_files:
        lines.append("- No files matched the agent `reads` patterns. Stop and report the gap.")
    else:
        lines += [f"- `{path.relative_to(ROOT)}`" for path in unique_files]
    lines += [
        "",
        "## Output Requirements",
        "- State what files you read.",
        "- State what files you changed or would change.",
        "- If durable memory should change, write or propose a session note under `_memory/sessions/`.",
        "- For parallel reviews, keep output scoped to this agent contract and do not rewrite generated files unless asked.",
    ]
    return "\n".join(lines) + "\n"


def write_agent_adapters() -> list[str]:
    specs = agent_specs()
    written = []
    (RUNTIME_DIR / "codex/prompts").mkdir(parents=True, exist_ok=True)
    (RUNTIME_DIR / "claude/agents").mkdir(parents=True, exist_ok=True)
    (ROOT / ".claude/agents").mkdir(parents=True, exist_ok=True)
    for spec in specs:
        prompt = render_agent_prompt(spec, "<task>", "codex")
        codex_path = RUNTIME_DIR / "codex/prompts" / f"{spec['id']}.md"
        codex_path.write_text(prompt, encoding="utf-8")
        written.append(str(codex_path.relative_to(ROOT)))

        claude_agent = [
            "---",
            f"name: {spec['id']}",
            f"description: {spec['description']}",
            "---",
            "",
            f"# {spec['title']}",
            "",
            "You are a generated Claude Code adapter. The canonical agent spec is:",
            f"`{spec['_path']}`",
            "",
            "Before answering, read the canonical spec and only the context files listed in it.",
            "Do not edit outside the spec's writable areas unless the user explicitly approves it.",
            "",
        ]
        text = "\n".join(claude_agent)
        for base in (RUNTIME_DIR / "claude/agents", ROOT / ".claude/agents"):
            path = base / f"{spec['id']}.md"
            path.write_text(text, encoding="utf-8")
            written.append(str(path.relative_to(ROOT)))
    return written


def cmd_sync(_: argparse.Namespace) -> int:
    acquire_lock("sync")
    memory_index()
    subprocess.run([sys.executable, str(ROOT / "_system/scripts/sync.py")], cwd=ROOT, check=True)
    written = write_agent_adapters()
    print("[pc] synced memory index, tool files, and runtime adapters")
    for path in written:
        print(f"  + {path}")
    return 0


def cmd_memory_index(_: argparse.Namespace) -> int:
    out = memory_index()
    print(f"[pc] wrote {out.relative_to(ROOT)}")
    return 0


def cmd_agent_list(_: argparse.Namespace) -> int:
    for spec in agent_specs():
        runtimes = ", ".join(k for k, enabled in spec.get("runtimes", {}).items() if enabled)
        print(f"{spec['id']}\t{spec.get('weight', 'medium')}\t{spec.get('parallel_group', 'default')}\t{runtimes}\t{spec['description']}")
    return 0


def cmd_agent_run(args: argparse.Namespace) -> int:
    specs = {spec["id"]: spec for spec in agent_specs()}
    if args.agent not in specs:
        raise SystemExit(f"unknown agent: {args.agent}")
    spec = specs[args.agent]
    if not spec.get("runtimes", {}).get(args.tool):
        raise SystemExit(f"agent {args.agent} is not enabled for {args.tool}")
    for warning in enforce_budget(spec, args.profile, args.force):
        print(f"WARN: {warning}")
    register_run(spec, args.tool, args.profile)
    memory_index()
    prompt = render_agent_prompt(spec, args.task, args.tool)
    out_dir = RUNTIME_DIR / "runs"
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    prompt_path = out_dir / f"{stamp}-{args.tool}-{args.agent}.md"
    prompt_path.write_text(prompt, encoding="utf-8")
    print(f"[pc] wrote {prompt_path.relative_to(ROOT)}")
    if args.execute:
        if args.tool == "codex":
            subprocess.run(["codex", "exec", prompt], cwd=ROOT, check=True)
        else:
            print("[pc] Claude Code execution is interactive; open Claude Code and invoke the generated adapter.")
    return 0


def text_files() -> list[Path]:
    ignored_parts = {".git", "__pycache__", "node_modules", ".venv", "venv"}
    files = []
    for path in ROOT.rglob("*"):
        if not path.is_file() or any(part in ignored_parts for part in path.parts):
            continue
        if path.suffix.lower() in TEXT_SUFFIXES or path.name in {"AGENTS.md", "CLAUDE.md"}:
            files.append(path)
    return files


def cmd_validate(_: argparse.Namespace) -> int:
    errors: list[str] = []
    warnings: list[str] = []
    manifest = read_json(ROOT / "_system/manifest.json")
    output_paths = {item["path"] for item in manifest.get("outputs", [])}
    if output_paths - {"CLAUDE.md", "AGENTS.md"}:
        errors.append(f"manifest outputs unsupported adapters: {sorted(output_paths - {'CLAUDE.md', 'AGENTS.md'})}")

    for path in ROOT.glob("**/.devcontainer/devcontainer.json"):
        text = path.read_text(encoding="utf-8", errors="ignore")
        if '"workspaceFolder": "/workspace"' in text:
            errors.append(f"shared devcontainer workspaceFolder: {path.relative_to(ROOT)}")

    for path in text_files():
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue

    for spec in agent_specs():
        missing = REQUIRED_AGENT_KEYS - set(spec)
        if missing:
            errors.append(f"{spec['_path']} missing keys: {sorted(missing)}")
        if not any(match_paths(pattern, limit=1) for pattern in spec.get("reads", [])):
            warnings.append(f"{spec['_path']} has no matching read paths")

    tracked_agents = subprocess.run(["git", "-C", str(ROOT), "ls-files", ".claude/agents"], capture_output=True, text=True).stdout.splitlines()
    if tracked_agents:
        warnings.append(f".claude/agents has {len(tracked_agents)} tracked generated files; make this ignored after cleanup")

    for item in errors:
        print(f"ERROR: {item}")
    for item in warnings[:80]:
        print(f"WARN: {item}")
    if len(warnings) > 80:
        print(f"WARN: ... {len(warnings) - 80} more warnings")
    print(f"[pc] validation: {len(errors)} errors, {len(warnings)} warnings")
    return 1 if errors else 0


def cmd_system_pressure(_: argparse.Namespace) -> int:
    pressure = memory_pressure()
    cpu = cpu_snapshot()
    runs = active_runs()
    print(f"memory={pressure['status']} free={pressure['free_percent']}% cpu={cpu:.1f}% active_agent_runs={len(runs)}")
    for run_item in runs:
        print(
            f"- pid={run_item.get('pid')} agent={run_item.get('agent')} "
            f"weight={run_item.get('weight')} group={run_item.get('parallel_group')} "
            f"started={run_item.get('started_at')}"
        )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="pc")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("sync")
    p.set_defaults(func=cmd_sync)

    p = sub.add_parser("validate")
    p.set_defaults(func=cmd_validate)

    p = sub.add_parser("memory-index")
    p.set_defaults(func=cmd_memory_index)

    system = sub.add_parser("system")
    system_sub = system.add_subparsers(dest="system_command", required=True)
    p = system_sub.add_parser("pressure")
    p.set_defaults(func=cmd_system_pressure)

    agent = sub.add_parser("agent")
    agent_sub = agent.add_subparsers(dest="agent_command", required=True)
    p = agent_sub.add_parser("list")
    p.set_defaults(func=cmd_agent_list)
    p = agent_sub.add_parser("run")
    p.add_argument("agent")
    p.add_argument("task")
    p.add_argument("--tool", choices=("codex", "claude"), default="codex")
    p.add_argument("--profile", choices=tuple(PROFILE_LIMITS), default="safe")
    p.add_argument("--force", action="store_true")
    p.add_argument("--execute", action="store_true")
    p.set_defaults(func=cmd_agent_run)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
