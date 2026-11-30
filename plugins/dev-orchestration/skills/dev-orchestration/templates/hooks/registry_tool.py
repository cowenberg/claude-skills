#!/usr/bin/env python3
"""Orchestrator tool for the task registry (docs/agents/assignments.json).

Commands:
  validate                       check fields, statuses and path overlaps between reserving tasks
  can-start TASK_ID              check TASK_ID overlaps no reserving task (run before starting it)
  render [--check]               write docs/agents/assignments.md from the JSON (--check: fail if stale)
  check-branch [--task ID]       check every file changed on a branch is inside its task's scope
               [--branch REF] [--base REF]

--registry-ref REF reads the registry from a git ref (for example origin/main
in CI) instead of the working tree, so a branch cannot widen its own scope.
Exit code 0 = OK, 1 = problems found (listed on stderr).
"""

from __future__ import annotations

import argparse
import sys

import registry as reg

MARKDOWN_PATH = "docs/agents/assignments.md"
REQUIRED_FIELDS = ("id", "title", "agent", "model", "model_rationale", "circuit", "status", "write_paths")
COLUMNS = ("ID", "Title", "Agent", "Model (why)", "Circuit", "Status", "Branch", "Write paths", "Links")


def load(args: argparse.Namespace) -> dict:
    root = reg.project_dir()
    if not args.registry_ref:
        return reg.load_registry(root)
    text = reg.run_git(root, "show", f"{args.registry_ref}:{reg.REGISTRY_PATH}")
    if text is None:
        raise reg.RegistryError(f"cannot read {reg.REGISTRY_PATH} at {args.registry_ref}")
    return reg.parse_registry(text, f"{args.registry_ref}:{reg.REGISTRY_PATH}")


def field_problems(task: dict) -> list[str]:
    label = task.get("id", "<no id>")
    problems = [f"{label}: missing field '{name}'" for name in REQUIRED_FIELDS if name not in task]
    if task.get("status") not in reg.ALL_STATUSES:
        problems.append(f"{label}: unknown status '{task.get('status')}'")
    if task.get("circuit") not in reg.CIRCUITS:
        problems.append(f"{label}: unknown circuit '{task.get('circuit')}'")
    if not isinstance(task.get("write_paths"), list):
        problems.append(f"{label}: write_paths must be a list")
    return problems


def overlap_problems(task: dict, others: list[dict]) -> list[str]:
    problems = []
    for other in others:
        pairs = reg.tasks_overlap(task, other)
        if pairs:
            shown = ", ".join(f"{a} / {b}" for a, b in pairs)
            problems.append(f"{task.get('id')} overlaps {other.get('id')} ({other.get('status')}): {shown}")
    return problems


def reserving(tasks: list[dict]) -> list[dict]:
    return [task for task in tasks if task.get("status") in reg.RESERVING_STATUSES]


def validate(registry: dict) -> list[str]:
    tasks = registry["tasks"]
    problems = [problem for task in tasks for problem in field_problems(task)]
    ids = [task.get("id") for task in tasks]
    problems += [f"duplicate task id '{i}'" for i in sorted({i for i in ids if ids.count(i) > 1})]
    active = reserving(tasks)
    for index, task in enumerate(active):
        problems += overlap_problems(task, active[index + 1 :])
    return problems


def can_start(registry: dict, task_id: str) -> list[str]:
    task = next((t for t in registry["tasks"] if t.get("id") == task_id), None)
    if task is None:
        return [f"unknown task '{task_id}'"]
    others = [t for t in reserving(registry["tasks"]) if t.get("id") != task_id]
    return field_problems(task) + overlap_problems(task, others)


def cell(value) -> str:
    if isinstance(value, list):
        value = "<br>".join(f"`{v}`" if "/" in str(v) or "*" in str(v) else str(v) for v in value)
    return str(value or "").replace("|", "\\|").replace("\n", " ")


def row(task: dict) -> str:
    links = (task.get("spec") or []) + (task.get("reports") or [])
    values = (
        task.get("id"),
        task.get("title"),
        task.get("agent"),
        f"{task.get('model')} ({task.get('model_rationale', '')})",
        task.get("circuit"),
        task.get("status"),
        task.get("branch"),
        task.get("write_paths"),
        links,
    )
    return "| " + " | ".join(cell(v) for v in values) + " |"


def render_markdown(registry: dict) -> str:
    lines = [
        "# Task registry",
        "",
        "Generated from `assignments.json` by `python .claude/hooks/registry_tool.py render`. Do not edit by hand.",
        "",
        "| " + " | ".join(COLUMNS) + " |",
        "|" + "---|" * len(COLUMNS),
    ]
    lines += [row(task) for task in registry["tasks"]]
    return "\n".join(lines) + "\n"


def render(registry: dict, check_only: bool) -> list[str]:
    path = reg.project_dir() / MARKDOWN_PATH
    content = render_markdown(registry)
    if check_only:
        current = path.read_text(encoding="utf-8") if path.exists() else ""
        return [] if current == content else [f"{MARKDOWN_PATH} is stale: run registry_tool.py render"]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")
    return []


def branch_task(registry: dict, args: argparse.Namespace) -> dict | None:
    if args.task:
        return next((t for t in registry["tasks"] if t.get("id") == args.task), None)
    branch = args.branch_name or reg.run_git(reg.project_dir(), "rev-parse", "--abbrev-ref", args.branch)
    matches = [t for t in registry["tasks"] if branch and t.get("branch") == branch]
    return matches[0] if len(matches) == 1 else None


def check_branch(registry: dict, args: argparse.Namespace) -> list[str]:
    task = branch_task(registry, args)
    if task is None:
        print("[registry] no registered task for this branch: scope not checked", file=sys.stderr)
        return []
    diff = reg.run_git(reg.project_dir(), "diff", "--name-only", f"{args.base}...{args.branch}")
    if diff is None:
        return [f"git diff {args.base}...{args.branch} failed"]
    policy = reg.policy_of(registry)
    violations = ((path, reg.scope_violation(path, task, policy)) for path in diff.splitlines() if path)
    return [f"{task.get('id')}: '{path}': {why}" for path, why in violations if why]


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--registry-ref", help="read the registry from this git ref")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("validate")
    start = commands.add_parser("can-start")
    start.add_argument("task_id")
    render_parser = commands.add_parser("render")
    render_parser.add_argument("--check", action="store_true")
    branch = commands.add_parser("check-branch")
    branch.add_argument("--task")
    branch.add_argument("--branch", default="HEAD", help="ref to check (default HEAD)")
    branch.add_argument("--branch-name", help="branch name used to find the task (CI: the PR head ref)")
    branch.add_argument("--base", default="main")
    return parser.parse_args(argv)


def dispatch(registry: dict, args: argparse.Namespace) -> list[str]:
    handlers = {
        "validate": lambda: validate(registry),
        "can-start": lambda: can_start(registry, args.task_id),
        "render": lambda: render(registry, args.check),
        "check-branch": lambda: check_branch(registry, args),
    }
    return handlers[args.command]()


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    try:
        problems = dispatch(load(args), args)
    except reg.RegistryError as error:
        problems = [str(error)]
    for problem in problems:
        print(f"[registry] {problem}", file=sys.stderr)
    if not problems:
        print(f"[registry] {args.command}: OK")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
