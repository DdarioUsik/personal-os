#!/usr/bin/env python3
"""Bring an EXISTING dev/client project up to full container-template compliance.

Overlays the _template-container-dev scaffolding (.devcontainer, SETUP.md,
skills-lock.json, claude-docs, setup-dev-container wizard) into a target folder
WITHOUT clobbering existing files (project CLAUDE.md / content stays intact).
Renames the TEMPLATE-RENAME-ME placeholder. Idempotent.

Run /setup-dev-container inside the project afterwards to finalize config
(firewall domains, MCPs, stack) — this script only places missing scaffolding.

Usage:
    python3 _system/scripts/apply_template.py "Work/clients/drhead"
    python3 _system/scripts/apply_template.py "Work/clients/drhead" --name drhead
"""
from __future__ import annotations
import argparse, json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = json.loads((ROOT / "_system/manifest.json").read_text(encoding="utf-8"))
TPL = ROOT / MANIFEST["new_project"]["template_dir"]
PLACEHOLDER = MANIFEST["new_project"]["rename_placeholder"]
SKIP = {".git", ".DS_Store"}
TEXT_EXT = {".json", ".jsonc", ".md", ".sh", ".txt", ".example"}


def slug(value: str) -> str:
    clean = re.sub(r"[^A-Za-z0-9._-]+", "-", value).strip("-").lower()
    return clean or "project"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("target", help="path relative to repo root")
    ap.add_argument("--name", default=None, help="container name (default: folder name)")
    args = ap.parse_args()

    dest = ROOT / args.target
    if not dest.exists():
        raise SystemExit(f"target missing: {args.target}")
    name = slug(args.name or dest.name)

    added, kept = [], 0
    for src in TPL.rglob("*"):
        if any(part in SKIP for part in src.parts):
            continue
        rel = src.relative_to(TPL)
        out = dest / rel
        if src.is_dir():
            out.mkdir(parents=True, exist_ok=True)
            continue
        if out.exists():          # never clobber existing project files
            kept += 1
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        if src.suffix in TEXT_EXT:
            txt = src.read_text(encoding="utf-8", errors="ignore").replace(PLACEHOLDER, name)
            out.write_text(txt, encoding="utf-8")
        else:
            out.write_bytes(src.read_bytes())
        added.append(str(out.relative_to(ROOT)))

    print(f"[apply-template] {args.target}: added {len(added)}, kept(existing) {kept}")
    for a in added:
        print(f"  + {a}")
    print(f"  next: cd \"{dest}\" && claude  → /setup-dev-container")


if __name__ == "__main__":
    main()
