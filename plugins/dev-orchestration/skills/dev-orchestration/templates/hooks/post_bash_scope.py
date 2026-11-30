#!/usr/bin/env python3
"""PostToolUse hook for Bash and PowerShell, for subagents only.

The write hook cannot see files created or changed by shell commands
(redirections, scripts, generators, package managers). After each shell
command, this hook lists every file changed in the agent's checkout
(committed since the main branch, staged, unstaged, untracked; .gitignore is
respected) and checks each one against the task's scope.

Out-of-scope files: exit 2, the list goes to the agent, which must undo them
(git restore / git rm / delete) and report the need to the orchestrator.
The main session and agents without an active task are not checked here.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import registry as reg

MAX_LISTED = 20


def out_of_scope(event: dict, registry: dict) -> list[str]:
    agent = event.get("agent_type")
    checkout = reg.locate_checkout(Path(event.get("cwd") or "."))
    if not agent or checkout is None:
        return []
    task, _ = reg.find_writing_task(registry, reg.WriteContext(agent, checkout, ""))
    if task is None:
        return []
    policy = reg.policy_of(registry)
    changed = reg.changed_paths(checkout, policy["main_branch"]) or []
    allowed = (path for path in changed if not reg.is_agent_memory(path, agent, policy))
    return [f"{path}: {why}" for path in allowed if (why := reg.scope_violation(path, task, policy))]


def main() -> int:
    try:
        event = json.load(sys.stdin)
        registry = reg.load_registry(reg.project_dir())
    except (json.JSONDecodeError, reg.RegistryError):
        return 0
    violations = out_of_scope(event, registry)
    if not violations:
        return 0
    listed = "\n".join(f"- {line}" for line in violations[:MAX_LISTED])
    more = f"\n- … and {len(violations) - MAX_LISTED} more" if len(violations) > MAX_LISTED else ""
    print(
        "[post-bash-scope] Files outside your task's scope were changed in this checkout:\n"
        f"{listed}{more}\n"
        "Undo these changes now (git restore <file>, or delete new files), then report the need to the orchestrator.",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    sys.exit(main())
