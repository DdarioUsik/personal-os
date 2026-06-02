#!/usr/bin/env python3
"""Apply the LIGHT track standard to content tracks: ensure each has a
CLAUDE.md + project-context.md generated from _system/templates/track.

No Docker. No clobber — existing files are never overwritten. Idempotent.
Run again any time; only missing files are created.
"""
from __future__ import annotations
import json, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = json.loads((ROOT / "_system/manifest.json").read_text(encoding="utf-8"))
TPL = ROOT / MANIFEST["track_standard"]["template_dir"]
KIND = MANIFEST["track_standard"]["applies_to_kind"]
TODAY = datetime.date.today().isoformat()


def render(tmpl_text: str, track: dict) -> str:
    return (tmpl_text
            .replace("{{TRACK}}", track["dir"])
            .replace("{{TITLE}}", track["title"])
            .replace("{{DESC}}", track["desc"])
            .replace("{{DATE}}", TODAY))


def main():
    created, skipped = [], []
    for t in MANIFEST["tracks"]:
        if t.get("kind") != KIND:
            continue
        dest = ROOT / t["dir"]
        if not dest.exists():
            continue
        for tmpl in sorted(TPL.glob("*.tmpl")):
            out = dest / tmpl.name[:-5]  # strip .tmpl
            if out.exists():
                skipped.append(str(out.relative_to(ROOT)))
                continue
            out.write_text(render(tmpl.read_text(encoding="utf-8"), t), encoding="utf-8")
            created.append(str(out.relative_to(ROOT)))
    print(f"[track-standard] created {len(created)}, skipped(existing) {len(skipped)}")
    for c in created:
        print(f"  + {c}")
    for s in skipped:
        print(f"  = {s} (kept)")


if __name__ == "__main__":
    main()
