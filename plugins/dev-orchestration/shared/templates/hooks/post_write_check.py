#!/usr/bin/env python3
"""PostToolUse hook for Write, Edit, MultiEdit and NotebookEdit.

Runs the fast checks configured in .claude/hooks/quality.json ("on_write")
whose path patterns match the file just written. A check runs in its "cwd"
(a component folder such as web/ or api/, relative to the checkout root; the
root by default). Placeholders in commands: {file} (path relative to that
folder), {dir} (its directory) and {python} (the interpreter running this hook).

Failures: exit 2, the output goes to the agent on stderr so it fixes them now.
Missing tools: reported as additional context, the write is not flagged.
"""

from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

import registry as reg

QUALITY_CONFIG = ".claude/hooks/quality.json"
MAX_OUTPUT = 4000


@dataclass(frozen=True)
class Target:
    root: Path
    rel_path: str


@dataclass(frozen=True)
class Outcome:
    name: str
    status: str  # "ok", "failed" or "missing"
    output: str = ""


def load_checks(project_root: Path) -> list[dict]:
    path = project_root / QUALITY_CONFIG
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8")).get("on_write", [])


def build_command(check: dict, target: Target) -> list[str]:
    directory = str(PurePosixPath(target.rel_path).parent)
    return [part.replace("{file}", target.rel_path).replace("{dir}", directory) for part in check["command"]]


def in_component(check: dict, target: Target) -> Target:
    component = reg.component_dir(check)
    return Target(target.root / component, reg.relative_to_component(target.rel_path, component))


def run_check(check: dict, target: Target) -> Outcome:
    target = in_component(check, target)
    command = build_command(check, target)
    resolved = reg.resolve_command(command, target.root)
    if resolved is None:
        return Outcome(check["name"], "missing", f"'{command[0]}' is not installed or not on PATH")
    try:
        result = subprocess.run(
            resolved,
            cwd=target.root,
            capture_output=True,
            text=True,
            timeout=check.get("timeout", 60),
            check=False,
        )
    except subprocess.TimeoutExpired:
        return Outcome(check["name"], "failed", f"timed out after {check.get('timeout', 60)} s")
    if result.returncode == 0:
        return Outcome(check["name"], "ok")
    return Outcome(check["name"], "failed", (result.stdout + result.stderr)[-MAX_OUTPUT:])


def resolve_target(event: dict) -> Target | None:
    tool_input = event.get("tool_input") or {}
    raw = tool_input.get("file_path") or tool_input.get("notebook_path")
    if not raw or not Path(raw).is_file():
        return None
    checkout = reg.locate_checkout(Path(raw))
    root = checkout.root if checkout else reg.project_dir()
    rel = reg.relative_posix(Path(raw), root)
    return Target(root, rel) if rel else None


def report(outcomes: list[Outcome]) -> int:
    failed = [o for o in outcomes if o.status == "failed"]
    missing = [o for o in outcomes if o.status == "missing"]
    if failed:
        details = "\n\n".join(f"--- {o.name} ---\n{o.output.strip()}" for o in failed)
        print(f"[post-write-check] Checks failed; fix them before going on:\n{details}", file=sys.stderr)
        return 2
    if missing:
        notes = "; ".join(f"{o.name}: {o.output}" for o in missing)
        context = f"[post-write-check] Some checks could not run ({notes}). Tell the orchestrator."
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": context}}))
    return 0


def main() -> int:
    try:
        event = reg.read_event()
    except ValueError:
        return 0
    target = resolve_target(event)
    if target is None:
        return 0
    checks = [c for c in load_checks(reg.project_dir()) if reg.matches_any(target.rel_path, c.get("paths"))]
    return report([run_check(check, target) for check in checks])


if __name__ == "__main__":
    sys.exit(main())
