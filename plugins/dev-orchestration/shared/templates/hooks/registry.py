"""Shared helpers for the orchestration hooks and tools.

Loads the task registry (docs/agents/assignments.json), merges its policy
with the defaults, matches repository paths against glob patterns, locates
the git checkout a file belongs to and decides whether a path is inside a
task's write scope.

Glob syntax (paths are relative to the repository root, with "/"):
  *    any characters except "/"        ("*" alone = any file at the root)
  **   any characters, "/" included     ("src/api/**" = everything below src/api)
  ?    one character except "/"
  a trailing "/" means "everything below this directory".
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

REGISTRY_PATH = "docs/agents/assignments.json"
LOCK_PATH = REGISTRY_PATH + ".lock"
LOCK_TIMEOUT_S = 20.0

WRITING_STATUSES = frozenset({"in_progress", "changes_requested"})
RESERVING_STATUSES = frozenset({"in_progress", "in_review", "changes_requested", "approved", "blocked"})
ALL_STATUSES = RESERVING_STATUSES | {"planned", "done", "cancelled"}
CIRCUITS = frozenset({"full", "light", "express"})

DEFAULT_POLICY = {
    "main_branch": "main",
    "orchestrator_paths": [
        "*",
        ".claude/**",
        ".github/**",
        "docs/agents/**",
        "docs/spec/**",
        "docs/decisions/**",
        "docs/releases/**",
        "perf/budgets.json",
    ],
    "orchestrator_free_paths": ["docs/**"],
    "acceptance_paths": ["features/**", "tests/acceptance/**", "tests/differential/**"],
    "acceptance_agents": ["bdd"],
    "role_write_roots": {
        "reviewer": ["docs/reviews/code/**"],
        "spec-critic": ["docs/reviews/spec/**"],
    },
    "readonly_agents": ["reviewer", "spec-critic"],
    "agent_memory_paths": [".claude/agent-memory/{agent}/**", ".claude/agent-memory-local/{agent}/**"],
    "readonly_bash_allow": [
        "git diff",
        "git log",
        "git show",
        "git status",
        "git rev-parse",
        "git merge-base",
        "git ls-files",
        "git branch --list",
        "git worktree list",
        "grep",
        "head",
        "tail",
        "wc",
        "sort",
        "ls",
        "cat",
        "python .claude/hooks/run_suite.py",
        "python3 .claude/hooks/run_suite.py",
        "py -3 .claude/hooks/run_suite.py",
        "python .claude/hooks/registry_tool.py",
        "python3 .claude/hooks/registry_tool.py",
        "py -3 .claude/hooks/registry_tool.py",
    ],
}

_GLOB_TOKENS = (("**/", "(?:.*/)?"), ("**", ".*"), ("*", "[^/]*"), ("?", "[^/]"))


class RegistryError(Exception):
    """The task registry is missing or malformed."""


@dataclass(frozen=True)
class Checkout:
    """A git working tree (main checkout or linked worktree) and its current branch."""

    root: Path
    branch: str | None


def read_event() -> dict:
    """Hook input: JSON on stdin, always UTF-8. Without this, Python on Windows decodes it with the
    console code page and garbles every non-ASCII character (dashes, accented paths). Output streams
    are switched to UTF-8 too, so messages reach Claude Code intact. Raises ValueError on bad input."""
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    return json.loads(sys.stdin.buffer.read().decode("utf-8"))


def project_dir() -> Path:
    """Root of the main checkout: Claude Code sets CLAUDE_PROJECT_DIR for hooks."""
    return Path(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()).resolve()


def parse_registry(text: str, source: str) -> dict:
    try:
        data = json.loads(text)
    except json.JSONDecodeError as error:
        raise RegistryError(f"{source} is not valid JSON: {error}") from error
    if not isinstance(data, dict) or not isinstance(data.get("tasks"), list):
        raise RegistryError(f"{source} must be a JSON object with a 'tasks' list")
    return data


def load_registry(root: Path) -> dict:
    path = root / REGISTRY_PATH
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as error:
        raise RegistryError(f"cannot read the task registry {path}: {error}") from error
    return parse_registry(text, str(path))


@contextmanager
def registry_lock(root: Path) -> Iterator[None]:
    """Serialize read-modify-write of the registry (orchestrator and stop hooks of parallel agents)."""
    lock = root / LOCK_PATH
    deadline = time.monotonic() + LOCK_TIMEOUT_S
    while True:
        try:
            handle = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            break
        except FileExistsError:
            if time.monotonic() > deadline:
                raise RegistryError(f"registry locked for {LOCK_TIMEOUT_S:.0f} s; delete {lock} if stale") from None
            time.sleep(0.1)
    try:
        yield
    finally:
        os.close(handle)
        lock.unlink(missing_ok=True)


def save_registry(root: Path, registry: dict) -> None:
    """Write the registry JSON (call inside registry_lock)."""
    text = json.dumps(registry, indent=2, ensure_ascii=False) + "\n"
    (root / REGISTRY_PATH).write_text(text, encoding="utf-8", newline="\n")


USAGE_KEYS = ("input", "output", "cache_read", "cache_write", "seconds")


def usage_totals(task: dict) -> dict[str, int]:
    """Sum of the token usage recorded for every agent run of a task."""
    runs = (task.get("usage") or {}).values()
    return {key: sum(run.get(key, 0) for run in runs) for key in USAGE_KEYS}


def policy_of(registry: dict | None) -> dict:
    merged = dict(DEFAULT_POLICY)
    merged.update((registry or {}).get("policy") or {})
    return merged


@lru_cache(maxsize=512)
def _glob_regex(pattern: str) -> re.Pattern[str]:
    pattern = pattern.strip().lstrip("/")
    if pattern.endswith("/"):
        pattern += "**"
    parts: list[str] = []
    index = 0
    while index < len(pattern):
        token = next((t for t in _GLOB_TOKENS if pattern.startswith(t[0], index)), None)
        if token is None:
            parts.append(re.escape(pattern[index]))
            index += 1
            continue
        parts.append(token[1])
        index += len(token[0])
    return re.compile("".join(parts) + r"\Z")


def normalize(rel_path: str) -> str:
    rel_path = rel_path.replace("\\", "/")
    while rel_path.startswith("./"):
        rel_path = rel_path[2:]
    return rel_path.lstrip("/")


def matches_any(rel_path: str, patterns) -> bool:
    rel_path = normalize(rel_path)
    return any(_glob_regex(pattern).match(rel_path) for pattern in patterns or [])


def static_prefix(pattern: str) -> tuple[str, bool]:
    """Literal part of a pattern before its first wildcard, and whether it has one."""
    pattern = normalize(pattern.strip())
    if pattern.endswith("/"):
        pattern += "**"
    cut = min((pattern.find(c) for c in "*?" if c in pattern), default=-1)
    if cut < 0:
        return pattern, False
    return pattern[:cut], True


def patterns_overlap(first: str, second: str) -> bool:
    """Conservative test: True when both patterns may match a common path."""
    prefix_a, wild_a = static_prefix(first)
    prefix_b, wild_b = static_prefix(second)
    if not wild_a and not wild_b:
        return prefix_a == prefix_b
    if not wild_a:
        return matches_any(prefix_a, [second])
    if not wild_b:
        return matches_any(prefix_b, [first])
    return prefix_a.startswith(prefix_b) or prefix_b.startswith(prefix_a)


def tasks_overlap(first: dict, second: dict) -> list[tuple[str, str]]:
    return [
        (a, b)
        for a in first.get("write_paths") or []
        for b in second.get("write_paths") or []
        if patterns_overlap(a, b)
    ]


def _local_executable(name: str, cwd: Path) -> str | None:
    """A project wrapper such as ./mvnw or ./gradlew (mvnw.cmd / gradlew.bat on Windows)."""
    base = cwd / name[2:]
    candidates = [base.with_name(base.name + suffix) for suffix in (".cmd", ".bat")] if os.name == "nt" else []
    return next((str(path) for path in [*candidates, base] if path.is_file()), None)


def _venv_python(cwd: Path) -> str:
    """The project's own interpreter (.venv in the component folder or above), else this one:
    project dependencies live in the project's virtual environment, never in the system."""
    for folder in (cwd, *cwd.parents):
        for candidate in (folder / ".venv" / "Scripts" / "python.exe", folder / ".venv" / "bin" / "python"):
            if candidate.is_file():
                return str(candidate)
    return sys.executable


def resolve_command(command: list[str], cwd: Path | None = None) -> list[str] | None:
    """Command ready for subprocess: "{python}" becomes the running interpreter
    (so configs never depend on python/python3/py naming); "{venv_python}" the project's
    .venv interpreter (falls back to the running one); "./wrapper" is looked up in cwd
    (Maven/Gradle wrappers, with their Windows .cmd/.bat); anything else is resolved on PATH
    (needed on Windows for .cmd shims such as npx). None if missing."""
    parts = [sys.executable if part == "{python}" else part for part in command]
    if parts[0] == "{venv_python}":
        parts[0] = _venv_python(cwd or Path.cwd())
    local = parts[0].startswith("./")
    executable = _local_executable(parts[0], cwd or Path.cwd()) if local else shutil.which(parts[0])
    return [executable, *parts[1:]] if executable else None


def component_dir(check: dict) -> str:
    """Folder a quality.json command runs in, relative to the checkout root ("." by default)."""
    return normalize(check.get("cwd") or ".") or "."


def relative_to_component(rel_path: str, component: str) -> str:
    """Path of a checkout-relative file as seen from a component folder."""
    prefix = "" if component == "." else component.rstrip("/") + "/"
    return rel_path[len(prefix) :] if prefix and rel_path.startswith(prefix) else rel_path


def run_git(directory: Path, *args: str) -> str | None:
    try:
        result = subprocess.run(
            ["git", "-C", str(directory), *args],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0:
        return None
    return result.stdout.strip()


def _existing_directory(path: Path) -> Path:
    candidate = path if path.is_dir() else path.parent
    while not candidate.exists() and candidate != candidate.parent:
        candidate = candidate.parent
    return candidate


def locate_checkout(file_path: Path) -> Checkout | None:
    directory = _existing_directory(file_path)
    top = run_git(directory, "rev-parse", "--show-toplevel")
    if not top:
        return None
    branch = run_git(directory, "symbolic-ref", "--quiet", "--short", "HEAD")
    return Checkout(Path(top).resolve(), branch or None)


def relative_posix(path: Path, root: Path) -> str | None:
    try:
        return Path(path).resolve().relative_to(Path(root).resolve()).as_posix()
    except ValueError:
        return None


def same_path(first: Path, second: Path) -> bool:
    return os.path.normcase(str(Path(first).resolve())) == os.path.normcase(str(Path(second).resolve()))


def same_repository(first: Path, second: Path) -> bool:
    """True when both checkouts share one git repository (main checkout and its worktrees)."""
    common = [run_git(path, "rev-parse", "--path-format=absolute", "--git-common-dir") for path in (first, second)]
    return all(common) and same_path(Path(common[0]), Path(common[1]))


def inside_project(path: Path, extra_roots: tuple[Path, ...] = ()) -> bool:
    """True when path is in the project's main checkout, one of its worktrees, or an extra allowed root
    (the session scratchpad, Claude Code's memory folder for this project)."""
    if any(relative_posix(path, root) is not None for root in (project_dir(), *extra_roots)):
        return True
    checkout = locate_checkout(path)
    return checkout is not None and same_repository(checkout.root, project_dir())


def session_roots(event: dict) -> tuple[Path, ...]:
    """Folders outside the project that Claude Code itself uses for this session."""
    roots = []
    if event.get("scratchpad_dir"):
        roots.append(Path(event["scratchpad_dir"]))
    if event.get("transcript_path"):
        roots.append(Path(event["transcript_path"]).parent / "memory")
    return tuple(roots)


def _worktree_matches(task: dict, checkout: Checkout) -> bool:
    worktree = task.get("worktree")
    if not worktree:
        return False
    candidate = Path(worktree)
    if not candidate.is_absolute():
        candidate = project_dir() / candidate
    return same_path(candidate, checkout.root)


@dataclass(frozen=True)
class WriteContext:
    """Who writes, in which checkout, which file (relative to the checkout root)."""

    agent: str
    checkout: Checkout
    rel_path: str


def _single(tasks: list[dict]) -> dict | None:
    return tasks[0] if len(tasks) == 1 else None


def find_writing_task(registry: dict, context: WriteContext) -> tuple[dict | None, str]:
    """Task the agent is working on for this write, or None with the reason.

    Lookup order: task whose worktree is this checkout, then task whose branch
    is checked out, then (tasks without a branch, such as reviews in the main
    checkout) the only one whose write paths contain the file, or the only one.
    """
    candidates = [
        task
        for task in registry.get("tasks", [])
        if task.get("agent") == context.agent and task.get("status") in WRITING_STATUSES
    ]
    if not candidates:
        return None, (
            f"no task with status in_progress or changes_requested is assigned to agent "
            f"'{context.agent}' in {REGISTRY_PATH}"
        )
    branch = context.checkout.branch
    branchless = [task for task in candidates if not task.get("branch")]
    task = (
        _single([t for t in candidates if _worktree_matches(t, context.checkout)])
        or _single([t for t in candidates if branch and t.get("branch") == branch])
        or _single([t for t in branchless if matches_any(context.rel_path, t.get("write_paths"))])
        or _single(branchless if len(candidates) == 1 else [])
    )
    if task is not None:
        return task, ""
    expected = ", ".join(f"{t.get('id')} on branch '{t.get('branch')}'" for t in candidates)
    return None, (
        f"this checkout is on branch '{branch}', which matches none of the active tasks of agent "
        f"'{context.agent}' ({expected}). Switch to the task branch first (git switch -c <branch>)"
    )


def is_agent_memory(rel_path: str, agent: str, policy: dict) -> bool:
    """Subagents with `memory` enabled may always write their own memory folder."""
    patterns = [pattern.replace("{agent}", agent) for pattern in policy["agent_memory_paths"]]
    return matches_any(rel_path, patterns)


def _porcelain_paths(output: str) -> list[str]:
    """Paths from `git status --porcelain=v1 -z` output (rename sources skipped)."""
    entries = output.split("\0")
    paths, index = [], 0
    while index < len(entries):
        entry = entries[index]
        index += 1
        if len(entry) < 4:
            continue
        paths.append(entry[3:])
        index += 1 if entry[0] in "RC" else 0
    return paths


def changed_paths(checkout: Checkout, base: str) -> list[str] | None:
    """Files changed on this checkout: committed since `base`, staged, unstaged and untracked."""
    status = run_git(checkout.root, "status", "--porcelain=v1", "-z", "-uall")
    if status is None:
        return None
    committed = run_git(checkout.root, "diff", "--name-only", f"{base}...HEAD") or ""
    return sorted(set(_porcelain_paths(status)) | {line for line in committed.splitlines() if line})


def scope_violation(rel_path: str, task: dict, policy: dict) -> str | None:
    """Why the task may not write rel_path, or None when the write is in scope."""
    agent = task.get("agent", "")
    role_roots = policy["role_write_roots"].get(agent)
    write_paths = task.get("write_paths") or []
    rules = (
        (
            matches_any(rel_path, policy["orchestrator_paths"]),
            "it belongs to the orchestrator (CLAUDE.md, .claude/, root files, registry, spec, decisions, releases)",
        ),
        (
            matches_any(rel_path, policy["acceptance_paths"]) and agent not in policy["acceptance_agents"],
            "scenarios, acceptance and differential tests are written only by the bdd agent",
        ),
        (
            role_roots is not None and not matches_any(rel_path, role_roots),
            f"agent '{agent}' may only write in {', '.join(role_roots or [])}",
        ),
        (
            not matches_any(rel_path, write_paths),
            f"it is outside the write paths of task {task.get('id')} ({', '.join(write_paths) or 'none'})",
        ),
    )
    return next((message for violated, message in rules if violated), None)
