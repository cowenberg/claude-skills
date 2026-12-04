#!/usr/bin/env python3
"""Orchestrator tool for the task registry (docs/agents/assignments.json).

Commands that change the registry (they validate, save and re-render the view):
  add --title T --agent A --model M --rationale R --circuit C --path GLOB [--path ...]
      [--id ID] [--kind K] [--effort E] [--branch B | --no-branch] [--spec F] [--scenario F]
      [--depends-on ID] [--reviews ID] [--notes N]   add a task (status planned; branch task/<id>-<slug> by default)
  start TASK_ID                  overlap check, then status in_progress
  status TASK_ID STATUS [--report PATH]   change status (overlap check when it reserves paths)

Read-only commands:
  validate                       check fields, statuses and path overlaps between reserving tasks
  can-start TASK_ID              check TASK_ID overlaps no reserving task (run before starting it)
  ready                          planned tasks that can start now, together, in parallel: dependencies
                                 done, no path overlap with reserving tasks nor with each other
  render [--check]               write docs/agents/assignments.md from the JSON (--check: fail if stale)
  questions                      tasks waiting for the user's answer (blocked agents' questions)
  usage [--task ID]              tokens and time spent per task (recorded by the stop gate), with totals
  check-branch [--task ID]       check every file changed on a branch is inside its task's scope
               [--branch REF] [--base REF]

--registry-ref REF reads the registry from a git ref (for example origin/main
in CI) instead of the working tree, so a branch cannot widen its own scope.
Exit code 0 = OK, 1 = problems found (listed on stderr).
"""

from __future__ import annotations

import argparse
import re
import sys

import registry as reg

MARKDOWN_PATH = "docs/agents/assignments.md"
REQUIRED_FIELDS = ("id", "title", "agent", "model", "model_rationale", "circuit", "status", "write_paths")
WRITE_COMMANDS = frozenset({"add", "start", "status"})
COLUMNS = ("ID", "Title", "Agent", "Model (why)", "Circuit", "Status", "Branch", "Write paths", "Tokens", "Links")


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


def dependencies_done(task: dict, tasks: list[dict]) -> bool:
    done = {t.get("id") for t in tasks if t.get("status") == "done"}
    return all(dependency in done for dependency in task.get("depends_on") or [])


def ready(registry: dict) -> list[str]:
    """Print the largest greedy batch of planned tasks that can start in parallel right now."""
    tasks = registry["tasks"]
    taken = reserving(tasks)
    batch: list[dict] = []
    waiting: list[str] = []
    for task in (t for t in tasks if t.get("status") == "planned"):
        if not dependencies_done(task, tasks):
            waiting.append(f"{task.get('id')} (waits for {', '.join(task.get('depends_on') or [])})")
        elif overlap_problems(task, taken + batch):
            waiting.append(f"{task.get('id')} (paths overlap a running or selected task)")
        else:
            batch.append(task)
    for task in batch:
        print(f"[registry] ready: {task.get('id')} - {task.get('title')} ({task.get('agent')})")
    for line in waiting:
        print(f"[registry] not yet: {line}")
    return []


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


def thousands(value: int) -> str:
    return f"{value / 1000:.1f}k" if value >= 1000 else str(value)


def tokens_cell(task: dict) -> str:
    if not task.get("usage"):
        return ""
    totals = reg.usage_totals(task)
    read = totals["input"] + totals["cache_read"] + totals["cache_write"]
    return f"{thousands(read)} in / {thousands(totals['output'])} out"


def open_questions(registry: dict) -> list[str]:
    """Print every blocked task's question: they go to the user unless the written spec answers them."""
    waiting = [t for t in registry["tasks"] if t.get("status") == "blocked"]
    for task in waiting:
        question = task.get("question") or f"(no question recorded; notes: {task.get('notes', '')})"
        print(f"[registry] {task.get('id')} ({task.get('agent')}) - {task.get('title')}\n{question}\n")
    print(f"[registry] {len(waiting)} task(s) waiting for an answer")
    return []


def usage_report(registry: dict, args: argparse.Namespace) -> list[str]:
    tasks = [t for t in registry["tasks"] if t.get("usage") and args.task in (None, t.get("id"))]
    grand = dict.fromkeys(reg.USAGE_KEYS, 0)
    for task in tasks:
        totals = reg.usage_totals(task)
        models = ", ".join(sorted({run.get("model", "?") for run in task["usage"].values()}))
        print(
            f"[registry] {task.get('id')} ({task.get('agent')}, {models}): {tokens_cell(task)}, {totals['seconds']} s"
        )
        grand = {key: grand[key] + totals[key] for key in grand}
    read = grand["input"] + grand["cache_read"] + grand["cache_write"]
    summary = f"{thousands(read)} in / {thousands(grand['output'])} out, {grand['seconds']} s"
    print(f"[registry] total for {len(tasks)} task(s): {summary}")
    return []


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
        tokens_cell(task),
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


def find_task(registry: dict, task_id: str) -> dict:
    task = next((t for t in registry["tasks"] if t.get("id") == task_id), None)
    if task is None:
        raise reg.RegistryError(f"unknown task '{task_id}'")
    return task


def save(registry: dict) -> list[str]:
    problems = validate(registry)
    if problems:
        return problems
    reg.save_registry(reg.project_dir(), registry)
    return render(registry, check_only=False)


def next_id(registry: dict) -> str:
    numbers = [int(m.group(1)) for t in registry["tasks"] if (m := re.fullmatch(r"T(\d+)", str(t.get("id"))))]
    return f"T{max(numbers, default=0) + 1}"


def slug(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:40].rstrip("-")


def default_branch(registry: dict, args: argparse.Namespace, task_id: str) -> str | None:
    if args.no_branch or args.agent in reg.policy_of(registry)["readonly_agents"]:
        return None
    return args.branch or f"task/{task_id}-{slug(args.title)}"


def add_task(registry: dict, args: argparse.Namespace) -> list[str]:
    task_id = args.id or next_id(registry)
    task = {
        "id": task_id,
        "title": args.title,
        "agent": args.agent,
        "model": args.model,
        "effort": args.effort,
        "model_rationale": args.rationale,
        "circuit": args.circuit,
        "kind": args.kind,
        "branch": default_branch(registry, args, task_id),
        "write_paths": args.path,
        "status": "planned",
        "depends_on": args.depends_on or [],
        "reviews": args.reviews,
        "spec": args.spec or [],
        "scenarios": args.scenario or [],
        "reports": [],
        "notes": args.notes or "",
    }
    registry["tasks"].append({key: value for key, value in task.items() if value is not None})
    problems = save(registry)
    if not problems:
        print(f"[registry] added {task_id} (planned)")
    return problems


def set_status(registry: dict, args: argparse.Namespace) -> list[str]:
    task = find_task(registry, args.task_id)
    if args.new_status not in reg.ALL_STATUSES:
        return [f"unknown status '{args.new_status}' (expected one of {', '.join(sorted(reg.ALL_STATUSES))})"]
    task["status"] = args.new_status
    if getattr(args, "report", None):
        task.setdefault("reports", []).append(args.report)
    return save(registry)


def start_task(registry: dict, args: argparse.Namespace) -> list[str]:
    problems = can_start(registry, args.task_id)
    if problems:
        return problems
    args.new_status = "in_progress"
    return set_status(registry, args)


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
    add = commands.add_parser("add")
    for name in ("--title", "--agent", "--model", "--rationale"):
        add.add_argument(name, required=True)
    add.add_argument("--circuit", required=True, choices=sorted(reg.CIRCUITS))
    add.add_argument("--path", action="append", required=True, help="write path glob (repeatable)")
    for name in ("--id", "--kind", "--effort", "--branch", "--notes", "--reviews"):
        add.add_argument(name)
    add.add_argument("--no-branch", action="store_true", help="read-only task run in the main checkout")
    for name in ("--spec", "--scenario", "--depends-on"):
        add.add_argument(name, action="append")
    start_parser = commands.add_parser("start")
    start_parser.add_argument("task_id")
    status = commands.add_parser("status")
    status.add_argument("task_id")
    status.add_argument("new_status")
    status.add_argument("--report", help="report path to link to the task")
    start = commands.add_parser("can-start")
    start.add_argument("task_id")
    commands.add_parser("ready")
    commands.add_parser("questions")
    usage = commands.add_parser("usage")
    usage.add_argument("--task")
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
        "add": lambda: add_task(registry, args),
        "start": lambda: start_task(registry, args),
        "status": lambda: set_status(registry, args),
        "can-start": lambda: can_start(registry, args.task_id),
        "ready": lambda: ready(registry),
        "usage": lambda: usage_report(registry, args),
        "questions": lambda: open_questions(registry),
        "render": lambda: render(registry, args.check),
        "check-branch": lambda: check_branch(registry, args),
    }
    return handlers[args.command]()


def run_command(args: argparse.Namespace) -> list[str]:
    if args.command not in WRITE_COMMANDS:
        return dispatch(load(args), args)
    with reg.registry_lock(reg.project_dir()):
        return dispatch(load(args), args)


def main(argv: list[str]) -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="replace")  # never crash on a character the console cannot show
    args = parse_args(argv)
    if args.registry_ref and args.command in WRITE_COMMANDS:
        print("[registry] --registry-ref is read-only; it cannot be used with add, start or status", file=sys.stderr)
        return 2
    try:
        problems = run_command(args)
    except reg.RegistryError as error:
        problems = [str(error)]
    for problem in problems:
        print(f"[registry] {problem}", file=sys.stderr)
    if not problems:
        print(f"[registry] {args.command}: OK")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
