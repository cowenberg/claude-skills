#!/usr/bin/env python3
"""Generate the two skills from one source.

Usage: python build_skills.py [--check]

skills/full-team/SKILL.md and skills/small-team/SKILL.md are built from
shared/skill-source/SKILL.md.template, where <<KEY>> is replaced with the team's value from
shared/skill-source/teams.json. Edit the template (or teams.json), never the generated files.
--check writes nothing and fails when a generated file is out of date (used by the tests).
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parents[2]
SOURCE = PLUGIN_ROOT / "shared" / "skill-source"
MARKER = re.compile(r"<<([A-Z_]+)>>")


def render(template: str, values: dict[str, str]) -> str:
    missing = sorted(set(MARKER.findall(template)) - set(values))
    if missing:
        raise KeyError(f"no value for {', '.join(missing)}")
    return MARKER.sub(lambda match: values[match.group(1)], template)


def outputs() -> dict[Path, str]:
    template = (SOURCE / "SKILL.md.template").read_text(encoding="utf-8")
    teams = json.loads((SOURCE / "teams.json").read_text(encoding="utf-8"))
    return {
        PLUGIN_ROOT / "skills" / values["NAME"] / "SKILL.md": render(template, values)
        for team, values in teams.items()
        if not team.startswith("_")
    }


def main(argv: list[str]) -> int:
    stale = []
    for path, content in outputs().items():
        current = path.read_text(encoding="utf-8") if path.exists() else None
        if current == content:
            continue
        stale.append(path.relative_to(PLUGIN_ROOT).as_posix())
        if "--check" not in argv:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8", newline="\n")
    verb = "out of date" if "--check" in argv else "written"
    for name in stale:
        print(f"[skills] {verb}: {name}", file=sys.stderr if "--check" in argv else sys.stdout)
    if not stale:
        print("[skills] up to date")
    return 1 if stale and "--check" in argv else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
