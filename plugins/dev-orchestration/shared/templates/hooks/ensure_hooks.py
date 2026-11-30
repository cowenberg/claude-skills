#!/usr/bin/env python3
"""Wire the orchestration hooks for THIS machine.

Run it with whatever Python 3.10+ works here (`python`, `py -3` or `python3`):
    python .claude/hooks/ensure_hooks.py

It writes the hooks of .claude/hooks/hooks.json into .claude/settings.local.json — a
per-machine file that is never committed — using the absolute path of the interpreter
running this script. Every machine therefore gets an interpreter that works there, with
no dependency on PATH names (python3 is a Microsoft Store stub on many Windows machines).
Idempotent: previous entries for these scripts are replaced; other settings are kept.
The orchestrator runs it at the start of every session. Restart Claude Code (or open
/hooks) for a change to take effect in a running session.

Exit 0 = hooks wired (the interpreter is printed); 1 = this Python is too old.
"""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

HOOKS_DIR = Path(__file__).resolve().parent
LOCAL_SETTINGS = HOOKS_DIR.parent / "settings.local.json"
SCRIPT_ARG = "${CLAUDE_PROJECT_DIR}/.claude/hooks/"
MINIMUM = (3, 10)


def handler(definition: dict) -> dict:
    entry = {key: value for key, value in definition.items() if key != "script"}
    entry.update(type="command", command=sys.executable, args=[SCRIPT_ARG + definition["script"]])
    return entry


def wired_group(group: dict) -> dict:
    wired = {"matcher": group["matcher"]} if "matcher" in group else {}
    wired["hooks"] = [handler(h) for h in group["hooks"]]
    return wired


def wired_hooks() -> dict[str, list[dict]]:
    definitions = json.loads((HOOKS_DIR / "hooks.json").read_text(encoding="utf-8"))
    return {
        event: [wired_group(group) for group in groups]
        for event, groups in definitions.items()
        if not event.startswith("_")
    }


def is_ours(group: dict) -> bool:
    return any(SCRIPT_ARG in arg for h in group.get("hooks", []) for arg in h.get("args", []))


def merge(settings: dict, ours: dict[str, list[dict]]) -> dict:
    hooks = settings.setdefault("hooks", {})
    for event in set(hooks) | set(ours):
        kept = [group for group in hooks.get(event, []) if not is_ours(group)]
        hooks[event] = kept + ours.get(event, [])
    settings["hooks"] = {event: groups for event, groups in hooks.items() if groups}
    return settings


def main() -> int:
    if sys.version_info < MINIMUM:
        needed = ".".join(map(str, MINIMUM))
        print(f"[hooks] Python {needed}+ needed, this is {sys.version.split()[0]}", file=sys.stderr)
        return 1
    current = json.loads(LOCAL_SETTINGS.read_text(encoding="utf-8")) if LOCAL_SETTINGS.exists() else {}
    updated = merge(copy.deepcopy(current), wired_hooks())
    if updated == current and LOCAL_SETTINGS.exists():
        print(f"[hooks] already wired with {sys.executable}")
        return 0
    LOCAL_SETTINGS.write_text(json.dumps(updated, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"[hooks] wired in {LOCAL_SETTINGS.name} with {sys.executable} (restart Claude Code to apply)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
