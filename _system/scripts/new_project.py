#!/usr/bin/env python3
"""Scaffold a new project from the canonical dev-container template.

Copies `_template-container-dev/` verbatim, renames the container placeholders,
and git-inits so Claude Code can discover skills. The actual configuration
(stack, services, MCPs, skills, CLAUDE.md) is done by the `/setup-dev-container`
wizard inside the new project — this script only places the template.

Usage:
    python3 _system/scripts/new_project.py "project-acme" --track Work
"""
from __future__ import annotations
import argparse, json, re, shutil, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = json.loads((ROOT / "_system/manifest.json").read_text(encoding="utf-8"))
TEMPLATE = ROOT / MANIFEST["new_project"]["template_dir"]
PLACEHOLDER = MANIFEST["new_project"]["rename_placeholder"]
VALID_TRACKS = {t["dir"] for t in MANIFEST["tracks"]}


def slug(value: str) -> str:
    clean = re.sub(r"[^A-Za-z0-9._-]+", "-", value).strip("-").lower()
    return clean or "project"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("--track", default="Work")
    ap.add_argument("--no-git", action="store_true")
    args = ap.parse_args()

    if args.track not in VALID_TRACKS:
        raise SystemExit(f"track must be one of: {', '.join(sorted(VALID_TRACKS))}")
    if not TEMPLATE.exists():
        raise SystemExit(f"template missing: {TEMPLATE}")

    dest = ROOT / args.track / args.name
    if dest.exists():
        raise SystemExit(f"already exists: {dest.relative_to(ROOT)}")

    project_slug = slug(args.name)
    shutil.copytree(TEMPLATE, dest, ignore=shutil.ignore_patterns(".git", ".DS_Store"))

    # rename container placeholder (TEMPLATE-RENAME-ME -> project name)
    for f in dest.rglob("*"):
        if f.is_file() and f.suffix in (".json", ".jsonc", ".md", ".sh"):
            txt = f.read_text(encoding="utf-8", errors="ignore")
            if PLACEHOLDER in txt:
                f.write_text(txt.replace(PLACEHOLDER, project_slug), encoding="utf-8")

    if not args.no_git:
        subprocess.run(["git", "init", "-q", str(dest)], check=False)

    print(f"[new-project] created {dest.relative_to(ROOT)} from _template-container-dev")
    print("  next steps:")
    print(f"    cd \"{dest}\"")
    print("    claude   # then run: /setup-dev-container")
    print("  before adding a new agent, inspect existing specs first:")
    print("    python3 _system/scripts/pc.py agent list")
    print("  reuse shared agents from _agents/ when possible.")


if __name__ == "__main__":
    main()
