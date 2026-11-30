#!/usr/bin/env python3
"""SubagentStop hook: a team agent may only hand back when its task is really finished.

The agent's final report must start with `Task <id> — DONE` or `Task <id> — BLOCKED: <reason>`.

- BLOCKED: the agent may stop (it needs a decision or a change outside its scope).
- DONE, task with a branch (developer, backend, frontend, bdd): the branch has at least one
  commit since the main branch, nothing is left uncommitted in its worktree, every changed file
  is inside the task's scope, and the fast checks pass: the "on_write" checks of quality.json on
  each changed file (lint) and the "on_stop" checks (unit tests of the touched modules).
  Success → the task goes to `in_review` in the registry.
- DONE, task without a branch (reviewer, spec-critic): each report file of the task exists and
  states a verdict. Success → the task goes to `done`.

When a check fails, the agent is kept running with the list of problems as its next instruction
(JSON decision "block"). After MAX_RETRIES refusals for the same agent run, it is let go, the
task is set to `blocked` with the reasons in its notes, and the orchestrator decides.
Agents that have no task in the registry (built-in agents such as Explore) are not checked.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import post_write_check
import registry as reg
import registry_tool

MAX_RETRIES = 3
STATE_DIR = ".claude/hooks/.state"
MAX_OUTPUT = 3000
DASHES = chr(0x2013) + chr(0x2014)  # en dash, em dash
HEADER = re.compile(rf"Task\s+([A-Za-z]+-?\d+)\s*(?:[{DASHES}]|-{{1,2}}|:)\s*(DONE|BLOCKED)\b", re.IGNORECASE)
VERDICT = re.compile(r"approved|changes requested|ready to stabilize|not ready", re.IGNORECASE)
HEADER_HELP = (
    "Start your final report with exactly one of these lines: `Task <id> — DONE` (work finished, committed, "
    "checks green) or `Task <id> — BLOCKED: <reason>` (you need a decision or a change outside your scope)."
)


@dataclass(frozen=True)
class Stop:
    """One stop request of a team agent."""

    agent: str
    agent_id: str
    message: str


@dataclass(frozen=True)
class Gate:
    """Where the checks run: the project root, the policy and the task's checkout."""

    root: Path
    policy: dict
    checkout: Path | None


def parse_header(message: str) -> tuple[str, str] | None:
    first_lines = "\n".join(message.strip().splitlines()[:3])
    match = HEADER.search(first_lines)
    return (match.group(1), match.group(2).upper()) if match else None


def is_team_agent(registry: dict, agent: str) -> bool:
    return any(task.get("agent") == agent for task in registry.get("tasks", []))


def worktree_of(root: Path, branch: str) -> Path | None:
    listing = reg.run_git(root, "worktree", "list", "--porcelain") or ""
    current: Path | None = None
    for line in listing.splitlines():
        if line.startswith("worktree "):
            current = Path(line[len("worktree ") :])
        elif line == f"branch refs/heads/{branch}":
            return current
    return None


# ---------- checks for tasks with a branch ----------


def branch_problems(gate: Gate, task: dict) -> list[str]:
    base, branch = gate.policy["main_branch"], task["branch"]
    if reg.run_git(gate.root, "rev-parse", "--verify", "--quiet", branch) is None:
        return [f"branch '{branch}' does not exist: create it with `git switch -c {branch}` and commit your work"]
    ahead = reg.run_git(gate.root, "rev-list", "--count", f"{base}..{branch}") or "0"
    problems = [] if int(ahead) > 0 else [f"branch '{branch}' has no commit since '{base}': commit your work"]
    if gate.checkout is not None:
        pending = reg.run_git(gate.checkout, "status", "--porcelain") or ""
        if pending.strip():
            problems.append("uncommitted changes left in your worktree:\n" + pending.strip())
    return problems


def changed_files(gate: Gate, task: dict) -> list[str]:
    diff = reg.run_git(gate.root, "diff", "--name-only", f"{gate.policy['main_branch']}...{task['branch']}") or ""
    return [path for path in diff.splitlines() if path]


def scope_problems(gate: Gate, task: dict, changed: list[str]) -> list[str]:
    violations = ((path, reg.scope_violation(path, task, gate.policy)) for path in changed)
    return [f"{path}: {why}" for path, why in violations if why]


def lint_problems(gate: Gate, changed: list[str]) -> list[str]:
    checks = post_write_check.load_checks(gate.root)
    problems = []
    for path in (p for p in changed if (gate.checkout / p).is_file()):
        target = post_write_check.Target(gate.checkout, path)
        matching = (c for c in checks if reg.matches_any(path, c.get("paths")))
        outcomes = (post_write_check.run_check(check, target) for check in matching)
        problems += [f"{o.name} on {path}:\n{o.output.strip()}" for o in outcomes if o.status == "failed"]
    return problems


def expand(command: list[str], files: list[str]) -> list[str]:
    expanded: list[str] = []
    for part in command:
        expanded += files if part == "{files}" else [part]
    return expanded


def run_stop_check(check: dict, gate: Gate, files: list[str]) -> str | None:
    resolved = reg.resolve_command(expand(check["command"], files))
    if resolved is None:
        return None
    timeout = check.get("timeout", 300)
    try:
        result = subprocess.run(
            resolved, cwd=gate.checkout, capture_output=True, text=True, timeout=timeout, check=False
        )
    except subprocess.TimeoutExpired:
        return f"{check['name']}: timed out after {timeout} s"
    if result.returncode == 0:
        return None
    return f"{check['name']}:\n{(result.stdout + result.stderr)[-MAX_OUTPUT:].strip()}"


def test_problems(gate: Gate, changed: list[str]) -> list[str]:
    config_path = gate.root / post_write_check.QUALITY_CONFIG
    config = json.loads(config_path.read_text(encoding="utf-8")) if config_path.exists() else {}
    problems = []
    for check in config.get("on_stop", []):
        files = [path for path in changed if reg.matches_any(path, check.get("paths"))]
        failure = run_stop_check(check, gate, files) if files else None
        problems += [failure] if failure else []
    return problems


def implementation_problems(gate: Gate, task: dict) -> list[str]:
    problems = branch_problems(gate, task)
    if problems or gate.checkout is None:
        return problems or [f"no worktree has branch '{task['branch']}' checked out"]
    changed = changed_files(gate, task)
    return scope_problems(gate, task, changed) or lint_problems(gate, changed) + test_problems(gate, changed)


# ---------- checks for read-only tasks ----------


def report_problems(gate: Gate, task: dict) -> list[str]:
    reports = [path for path in task.get("write_paths") or [] if "*" not in path and "?" not in path]
    problems = []
    for rel_path in reports:
        path = gate.root / rel_path
        if not path.is_file():
            problems.append(f"report {rel_path} is missing")
        elif not VERDICT.search(path.read_text(encoding="utf-8")):
            problems.append(f"report {rel_path} states no verdict (approved / changes requested)")
    return problems


# ---------- retries and registry ----------


def state_file(root: Path, stop: Stop) -> Path:
    safe = re.sub(r"[^A-Za-z0-9_-]", "_", stop.agent_id or stop.agent)
    return root / STATE_DIR / f"stop-{safe}.json"


def count_refusal(root: Path, stop: Stop) -> int:
    path = state_file(root, stop)
    count = json.loads(path.read_text(encoding="utf-8"))["refusals"] + 1 if path.exists() else 1
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"refusals": count}), encoding="utf-8")
    return count


def update_task(root: Path, task_id: str, changes: dict) -> None:
    with reg.registry_lock(root):
        registry = reg.load_registry(root)
        task = next(t for t in registry["tasks"] if t.get("id") == task_id)
        note = changes.pop("note", None)
        task.update(changes)
        if note:
            task["notes"] = f"{task.get('notes', '')}\n{note}".strip()
        reg.save_registry(root, registry)
        registry_tool.render(registry, check_only=False)


# ---------- decision ----------


def problems_for(stop: Stop, registry: dict, root: Path) -> tuple[dict | None, list[str]]:
    header = parse_header(stop.message)
    if header is None:
        return None, [HEADER_HELP]
    task = next((t for t in registry["tasks"] if t.get("id") == header[0]), None)
    if task is None or task.get("agent") != stop.agent:
        return None, [f"task {header[0]} is not assigned to agent '{stop.agent}' in the registry. {HEADER_HELP}"]
    if header[1] == "BLOCKED":
        return task, []
    policy = reg.policy_of(registry)
    if not task.get("branch"):
        return task, report_problems(Gate(root, policy, None), task)
    return task, implementation_problems(Gate(root, policy, worktree_of(root, task["branch"])), task)


def finish(stop: Stop, task: dict, root: Path) -> None:
    state_file(root, stop).unlink(missing_ok=True)
    if parse_header(stop.message)[1] == "BLOCKED":
        return
    update_task(root, task["id"], {"status": "in_review" if task.get("branch") else "done"})


def give_up(stop: Stop, task: dict | None, problems: list[str]) -> int:
    root = reg.project_dir()
    state_file(root, stop).unlink(missing_ok=True)
    if task is not None:
        note = f"stop gate: let go after {MAX_RETRIES} refusals: " + " | ".join(p.splitlines()[0] for p in problems)
        update_task(root, task["id"], {"status": "blocked", "note": note})
    return 0


def refuse(problems: list[str]) -> int:
    reason = "You cannot hand back yet. Fix this, then report again:\n- " + "\n- ".join(problems)
    print(json.dumps({"decision": "block", "reason": reason}))
    return 0


def decide(stop: Stop, registry: dict) -> int:
    root = reg.project_dir()
    task, problems = problems_for(stop, registry, root)
    if not problems:
        finish(stop, task, root)
        return 0
    if count_refusal(root, stop) > MAX_RETRIES:
        return give_up(stop, task, problems)
    return refuse(problems)


def main() -> int:
    try:
        event = reg.read_event()
        registry = reg.load_registry(reg.project_dir())
    except (ValueError, reg.RegistryError):
        return 0
    agent = event.get("agent_type")
    if not agent or not is_team_agent(registry, agent) or shutil.which("git") is None:
        return 0
    stop = Stop(agent, str(event.get("agent_id") or ""), str(event.get("last_assistant_message") or ""))
    return decide(stop, registry)


if __name__ == "__main__":
    sys.exit(main())
