#!/usr/bin/env python3
"""PreToolUse hook for Write, Edit, MultiEdit and NotebookEdit.

Blocks any file write outside the scope of the current task:
- anyone: never outside the project (main checkout, its worktrees, and the folders
  Claude Code uses for the session: scratchpad and project memory);
- main session (no agent_type in the hook input) = the orchestrator: may write
  anywhere in the project except scenarios and acceptance/differential tests;
- subagent (agent_type present): needs an active task in the registry for this
  agent and checkout; the file must be inside the task's write paths, outside
  the orchestrator's files, and inside the role's own roots if it has any.

Exit 0 allows the write. Exit 2 blocks it; stderr is shown to the agent.
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path

import registry as reg

STOP_HINT = "Stop and report the needed change to the orchestrator; do not work around this rule."


@dataclass(frozen=True)
class WriteRequest:
    agent: str | None
    file_path: Path
    session_roots: tuple[Path, ...] = ()


def parse_request(event: dict) -> WriteRequest | None:
    tool_input = event.get("tool_input") or {}
    raw = tool_input.get("file_path") or tool_input.get("notebook_path")
    if not raw:
        return None
    path = Path(raw)
    if not path.is_absolute():
        path = Path(event.get("cwd") or ".") / path
    return WriteRequest(event.get("agent_type") or None, path, reg.session_roots(event))


def evaluate_orchestrator(request: WriteRequest, registry: dict | None) -> str | None:
    policy = reg.policy_of(registry)
    checkout = reg.locate_checkout(request.file_path)
    root = checkout.root if checkout else reg.project_dir()
    rel = reg.relative_posix(request.file_path, root)
    if rel is None or not reg.matches_any(rel, policy["acceptance_paths"]):
        return None
    return (
        f"'{rel}' is a scenario or acceptance/differential test. The orchestrator does not write them: "
        "assign a task to the bdd agent."
    )


def evaluate_agent(request: WriteRequest, registry: dict | None) -> str | None:
    if registry is None:
        return f"the task registry {reg.REGISTRY_PATH} cannot be read; every subagent write needs a registered task."
    checkout = reg.locate_checkout(request.file_path)
    if checkout is None:
        return "the file is not inside a git repository."
    rel = reg.relative_posix(request.file_path, checkout.root)
    if rel is None:
        return "the file is outside the current checkout."
    if reg.is_agent_memory(rel, request.agent, reg.policy_of(registry)):
        return None
    task, reason = reg.find_writing_task(registry, reg.WriteContext(request.agent, checkout, rel))
    if task is None:
        return reason + "."
    violation = reg.scope_violation(rel, task, reg.policy_of(registry))
    return f"'{rel}': {violation}." if violation else None


def evaluate(request: WriteRequest, registry: dict | None) -> str | None:
    """Reason to block the write, or None to allow it."""
    if not reg.inside_project(request.file_path, request.session_roots):
        return (
            f"'{request.file_path}' is outside the project ({reg.project_dir()}). Development stays inside the "
            "project: nothing outside it is created or modified (user folders, global configuration, other projects)."
        )
    if request.agent is None:
        return evaluate_orchestrator(request, registry)
    return evaluate_agent(request, registry)


def main() -> int:
    try:
        event = json.load(sys.stdin)
    except json.JSONDecodeError as error:
        print(f"[scope-guard] invalid hook input: {error}", file=sys.stderr)
        return 2
    request = parse_request(event)
    if request is None:
        return 0
    try:
        registry = reg.load_registry(reg.project_dir())
    except reg.RegistryError:
        registry = None
    try:
        reason = evaluate(request, registry)
    except Exception as error:  # a guard must fail closed for subagents, whatever the error
        if request.agent is None:
            print(f"[scope-guard] internal error, write allowed for the main session: {error}", file=sys.stderr)
            return 1
        reason = f"internal error in the scope guard ({error})."
    if reason is None:
        return 0
    role = f"agent '{request.agent}'" if request.agent else "main session"
    print(f"[scope-guard] Write blocked for {role}: {reason} {STOP_HINT}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
