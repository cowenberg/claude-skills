#!/usr/bin/env python3
"""PreToolUse hook for Write, Edit, MultiEdit and NotebookEdit.

Keeps every write inside the scope of whoever makes it:
- anyone: never outside the project (main checkout, its worktrees, and the folders
  Claude Code uses for the session: scratchpad and project memory) → blocked;
- main session (no agent_type in the hook input) = the orchestrator:
  - its own files (CLAUDE.md, .claude/, root files, registry, spec, decisions, releases,
    budgets, CI) and docs/ → allowed;
  - scenarios and acceptance/differential tests → blocked (the bdd agent writes them);
  - anything else (production code, unit tests, assets…) → the user is asked: the
    orchestrator does not code features, so such a write is an exception the user approves
    (a small integration adjustment, for example);
- subagent (agent_type present): needs an active task in the registry for this agent and
  checkout; the file must be inside the task's write paths, outside the orchestrator's
  files, and inside the role's own roots if it has any → otherwise blocked.

Exit 0 allows the write (or prints a JSON "ask" decision). Exit 2 blocks it; stderr is
shown to the agent.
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


@dataclass(frozen=True)
class Decision:
    kind: str  # "allow", "ask" or "block"
    reason: str = ""


ALLOW = Decision("allow")


def parse_request(event: dict) -> WriteRequest | None:
    tool_input = event.get("tool_input") or {}
    raw = tool_input.get("file_path") or tool_input.get("notebook_path")
    if not raw:
        return None
    path = Path(raw)
    if not path.is_absolute():
        path = Path(event.get("cwd") or ".") / path
    return WriteRequest(event.get("agent_type") or None, path, reg.session_roots(event))


def evaluate_orchestrator(request: WriteRequest, registry: dict | None) -> Decision:
    policy = reg.policy_of(registry)
    checkout = reg.locate_checkout(request.file_path)
    root = checkout.root if checkout else reg.project_dir()
    rel = reg.relative_posix(request.file_path, root)
    if rel is None or reg.matches_any(rel, [*policy["orchestrator_paths"], *policy["orchestrator_free_paths"]]):
        return ALLOW
    if reg.matches_any(rel, policy["acceptance_paths"]):
        return Decision(
            "block",
            f"'{rel}' is a scenario or acceptance/differential test. The orchestrator does not write them: "
            "assign a task to the bdd agent.",
        )
    return Decision(
        "ask",
        f"The orchestrator is about to write '{rel}' itself. It coordinates and does not code features: "
        "approve only a small integration adjustment; otherwise refuse and let it assign a task to an agent.",
    )


def evaluate_agent(request: WriteRequest, registry: dict | None) -> Decision:
    if registry is None:
        return Decision(
            "block",
            f"the task registry {reg.REGISTRY_PATH} cannot be read; every subagent write needs a registered task.",
        )
    checkout = reg.locate_checkout(request.file_path)
    if checkout is None:
        return Decision("block", "the file is not inside a git repository.")
    rel = reg.relative_posix(request.file_path, checkout.root)
    if rel is None:
        return Decision("block", "the file is outside the current checkout.")
    if reg.is_agent_memory(rel, request.agent, reg.policy_of(registry)):
        return ALLOW
    task, reason = reg.find_writing_task(registry, reg.WriteContext(request.agent, checkout, rel))
    if task is None:
        return Decision("block", reason + ".")
    violation = reg.scope_violation(rel, task, reg.policy_of(registry))
    return Decision("block", f"'{rel}': {violation}.") if violation else ALLOW


def evaluate(request: WriteRequest, registry: dict | None) -> Decision:
    if not reg.inside_project(request.file_path, request.session_roots):
        return Decision(
            "block",
            f"'{request.file_path}' is outside the project ({reg.project_dir()}). Development stays inside the "
            "project: nothing outside it is created or modified (user folders, global configuration, other projects).",
        )
    if request.agent is None:
        return evaluate_orchestrator(request, registry)
    return evaluate_agent(request, registry)


def safe_evaluate(request: WriteRequest, registry: dict | None) -> Decision:
    try:
        return evaluate(request, registry)
    except Exception as error:  # a guard must fail closed for subagents, whatever the error
        if request.agent is None:
            return Decision("ask", f"The scope guard failed ({error}); confirm this write yourself.")
        return Decision("block", f"internal error in the scope guard ({error}).")


def emit(decision: Decision, request: WriteRequest) -> int:
    if decision.kind == "allow":
        return 0
    if decision.kind == "ask":
        output = {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "ask",
                "permissionDecisionReason": decision.reason,
            }
        }
        print(json.dumps(output))
        return 0
    role = f"agent '{request.agent}'" if request.agent else "main session"
    print(f"[scope-guard] Write blocked for {role}: {decision.reason} {STOP_HINT}", file=sys.stderr)
    return 2


def main() -> int:
    try:
        event = reg.read_event()
    except ValueError as error:
        print(f"[scope-guard] invalid hook input: {error}", file=sys.stderr)
        return 2
    request = parse_request(event)
    if request is None:
        return 0
    try:
        registry = reg.load_registry(reg.project_dir())
    except reg.RegistryError:
        registry = None
    return emit(safe_evaluate(request, registry), request)


if __name__ == "__main__":
    sys.exit(main())
