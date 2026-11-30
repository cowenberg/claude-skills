#!/usr/bin/env python3
"""Run a quality suite defined in .claude/hooks/quality.json ("suites").

Usage: python .claude/hooks/run_suite.py <suite>|all

Suites: lint, unit, acceptance, coverage (spec rules covered by scenarios), differential, perf,
hooks (and any the project adds).
"all" runs every suite in the order of SUITE_ORDER, then the others.
Each suite is a list of commands run from the project root: a list of strings, or
{"cwd": "web", "command": [...]} to run in a component folder.
"{python}" in a command is the interpreter running this script.
A suite with no command fails: an unconfigured check is a gap, not a pass.
The same entry point is used locally, by the orchestrator after each
integration, and by CI.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import registry as reg

QUALITY_CONFIG = ".claude/hooks/quality.json"
SUITE_ORDER = ("lint", "unit", "acceptance", "coverage", "differential", "perf")


def load_suites(root: Path) -> dict[str, list[list[str]]]:
    config = json.loads((root / QUALITY_CONFIG).read_text(encoding="utf-8"))
    return config.get("suites", {})


def run_command(entry: list[str] | dict, root: Path) -> bool:
    command = entry["command"] if isinstance(entry, dict) else entry
    cwd = root / reg.component_dir(entry) if isinstance(entry, dict) else root
    resolved = reg.resolve_command(command, cwd)
    if resolved is None:
        print(f"[suite] '{command[0]}' is not installed or not on PATH", file=sys.stderr)
        return False
    print(f"[suite] $ {' '.join(command)}", flush=True)
    return subprocess.run(resolved, cwd=cwd, check=False).returncode == 0


def run_suite(name: str, suites: dict, root: Path) -> bool:
    commands = suites.get(name)
    if not commands:
        print(f"[suite] '{name}' has no command configured in {QUALITY_CONFIG}", file=sys.stderr)
        return False
    return all(run_command(command, root) for command in commands)


def ordered_names(suites: dict) -> list[str]:
    known = [name for name in SUITE_ORDER if name in suites]
    return known + sorted(name for name in suites if name not in SUITE_ORDER and not name.startswith("_"))


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    root = reg.project_dir()
    suites = load_suites(root)
    names = ordered_names(suites) if argv[0] == "all" else argv
    results = {name: run_suite(name, suites, root) for name in names}
    for name, passed in results.items():
        print(f"[suite] {name}: {'PASS' if passed else 'FAIL'}")
    return 0 if all(results.values()) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
