#!/usr/bin/env python3
"""Record what changed this session into _system/STATE.md — pure git, no LLM.

Run by the SessionEnd hook. Keeps a rolling log of the last N entries so
"what is the current state" is always fresh without spending any tokens.
"""
from __future__ import annotations
import json, subprocess, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = json.loads((ROOT / "_system/manifest.json").read_text(encoding="utf-8"))
STATE = ROOT / MANIFEST["state"]["file"]
KEEP = MANIFEST["state"]["keep_entries"]


def git(*args) -> str:
    try:
        return subprocess.run(["git", "-C", str(ROOT), *args],
                              capture_output=True, text=True, timeout=20).stdout.strip()
    except Exception:
        return ""


def entry() -> str:
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    changed = git("status", "--short")
    last = git("log", "-1", "--oneline")
    n = len([l for l in changed.splitlines() if l.strip()])
    lines = [f"### {ts}", f"- last commit: `{last or '—'}`", f"- uncommitted changes: {n} файлов"]
    if changed:
        top = changed.splitlines()[:12]
        lines.append("```")
        lines += top
        if n > 12:
            lines.append(f"... +{n - 12} ещё")
        lines.append("```")
    return "\n".join(lines)


def main():
    new = entry()
    header = "# STATE — журнал сессий (auto, git-based)\n\n> Обновляется хуком SessionEnd. Без LLM.\n"
    existing = ""
    if STATE.exists():
        txt = STATE.read_text(encoding="utf-8")
        # split off old entries (everything after first "### ")
        idx = txt.find("### ")
        existing = txt[idx:] if idx != -1 else ""
    blocks = ([new] + [b for b in existing.split("\n### ") if b.strip()])
    # re-stitch, keep N
    stitched = []
    for i, b in enumerate(blocks[:KEEP]):
        stitched.append(b if b.startswith("###") or i == 0 else "### " + b)
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(header + "\n" + "\n\n".join(stitched) + "\n", encoding="utf-8")
    print(f"[state] recorded session @ {datetime.datetime.now():%H:%M}")


if __name__ == "__main__":
    main()
