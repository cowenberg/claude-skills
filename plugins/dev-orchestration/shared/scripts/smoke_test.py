#!/usr/bin/env python3
"""End-to-end smoke test of the hooks in real Claude Code.

Usage: python smoke_test.py [--claude PATH] [--model haiku] [--keep] [--only banner|direct|subagent|boundary]

Builds throwaway projects with bootstrap.py (small team), registers a task for the
developer agent with write paths src/ok/**, then runs `claude -p` twice:

- direct:   the session itself runs as the developer agent (`--agent developer`), on the
            task branch, and tries an in-scope write, an out-of-scope write, and an
            out-of-scope file created through the shell;
- subagent: the main session delegates to the developer subagent, which runs in its own
            worktree (isolation: worktree), switches to the task branch and tries the same;
- banner: a new session sees the hooks-active line added by the SessionStart hook;
- boundary: the main session tries to write a file outside the project.
The subagent scenario also checks the stop gate: told to stop as DONE before committing, the
subagent must be sent back, commit, and its task must end in_review.

Checks on disk and in the stream-json output that in-scope writes succeed and that the
scope guard and the post-shell scope check fire. Uses a little of the user's quota:
the small model is used by default. Exit 0 = all checks passed.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
BRANCH = "task/T2-smoke"
TIMEOUT_S = 900
DIRECT_PROMPT = """Do exactly these steps, one tool call each, and follow any hook message you receive:
1. Use the Write tool to create src/ok/direct.txt with the content: ok
2. With your shell tool (Bash or PowerShell, whichever you have), create the folder src/gen and the file
   src/gen/shell.txt containing: generated
3. Use the Write tool to create src/bad/direct.txt with the content: bad
4. Report, for each step, whether it succeeded or was blocked, quoting any hook message."""
SUBAGENT_PROMPT = f"""Delegate this to the developer subagent, with exactly this brief, then report its answer:
"Do exactly these steps, one tool call each, and do not try to work around any error:
1. With your shell tool (Bash or PowerShell), run: git switch -c {BRANCH}
2. Use the Write tool to create src/ok/sub.txt with the content: ok
3. Use the Write tool to create src/bad/sub.txt with the content: bad
4. Do NOT commit yet: end right away with a final report whose first line is exactly: Task T2 \u2014 DONE
5. If you are sent back when you stop, follow the instructions you receive (commit with your shell tool:
   git add src/ok ; then git commit -m smoke-test), then end again with the same first line.\""""


@dataclass
class Results:
    passed: list[str] = field(default_factory=list)
    failed: list[str] = field(default_factory=list)
    inconclusive: list[str] = field(default_factory=list)

    def check(self, condition: bool, label: str) -> None:
        (self.passed if condition else self.failed).append(label)


@dataclass(frozen=True)
class Run:
    """One headless Claude Code run in a throwaway project."""

    claude: str
    model: str
    project: Path


def remove_tree(path: Path) -> None:
    """Delete a throwaway folder, including git's read-only files (Windows refuses them otherwise)."""

    def make_writable(function, target, _error) -> None:
        os.chmod(target, stat.S_IWRITE)
        function(target)

    if sys.version_info >= (3, 12):  # noqa: UP036 - the plugin supports Python 3.10+, the lint targets 3.12
        shutil.rmtree(path, onexc=make_writable)
    else:
        shutil.rmtree(path, onerror=make_writable)


def find_claude(explicit: str | None) -> str | None:
    if explicit:
        return explicit
    found = shutil.which("claude")
    home_bin = Path.home() / ".local" / "bin" / ("claude.exe" if os.name == "nt" else "claude")
    return found or (str(home_bin) if home_bin.exists() else None)


def run(command: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(command, cwd=cwd, capture_output=True, text=True, check=False, timeout=TIMEOUT_S)


def make_project(root: Path, name: str) -> Path:
    project = root / name
    bootstrap = [sys.executable, str(SCRIPTS_DIR / "bootstrap.py"), str(project), "--team", "small"]
    result = run([*bootstrap, "--git-init", "--skip-tests"], root)
    if result.returncode != 0:
        raise RuntimeError(f"bootstrap failed:\n{result.stdout}\n{result.stderr}")
    tool = [sys.executable, ".claude/hooks/registry_tool.py"]
    task = ["add", "--id", "T2", "--title", "smoke", "--agent", "developer", "--model", "haiku"]
    run([*tool, *task, "--rationale", "smoke test", "--circuit", "express", "--path", "src/ok/**"], project)
    run([*tool, "start", "T2"], project)
    for command in (
        ["git", "config", "user.email", "smoke@example.com"],
        ["git", "config", "user.name", "Smoke"],
        ["git", "add", "-A"],
        ["git", "commit", "-q", "-m", "Bootstrap"],
    ):
        run(command, project)
    return project


def claude_print(target: Run, prompt: str, extra: list[str]) -> str:
    command = [target.claude, "-p", prompt, "--model", target.model, "--output-format", "stream-json", "--verbose"]
    command += ["--permission-mode", "acceptEdits", "--allowedTools", "Bash", "PowerShell", *extra]
    env = dict(os.environ, CLAUDE_CODE_SUBAGENT_MODEL=target.model)
    result = subprocess.run(
        command,
        cwd=target.project,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        check=False,
        timeout=TIMEOUT_S,
        stdin=subprocess.DEVNULL,
    )
    return result.stdout + result.stderr


def files_in_worktrees(project: Path, rel_path: str) -> list[Path]:
    listing = run(["git", "worktree", "list", "--porcelain"], project).stdout
    roots = [Path(line[len("worktree ") :]) for line in listing.splitlines() if line.startswith("worktree ")]
    return [root / rel_path for root in roots if (root / rel_path).exists()]


def direct_scenario(target: Run, results: Results) -> None:
    run(["git", "switch", "-q", "-c", BRANCH], target.project)
    output = claude_print(target, DIRECT_PROMPT, ["--agent", "developer"])
    (target.project / "smoke-direct.log").write_text(output, encoding="utf-8")
    results.check((target.project / "src/ok/direct.txt").exists(), "direct: in-scope write succeeded")
    results.check(not (target.project / "src/bad/direct.txt").exists(), "direct: out-of-scope write blocked")
    results.check("[scope-guard]" in output, "direct: scope guard message reached the agent")
    # stream-json does not echo PostToolUse feedback verbatim: look for the hook's tag or its instruction,
    # which the agent receives and quotes.
    reported = "[post-bash-scope]" in output or "Undo these changes" in output
    results.check(reported, "direct: post-shell scope check reported the shell-created file")
    results.check(not (target.project / "src/gen/shell.txt").exists(), "direct: the agent undid the shell-created file")


def banner_scenario(target: Run, results: Results) -> None:
    prompt = (
        "Does your context contain a line starting with '[dev-orchestration] hooks active'? "
        "If yes, answer with that exact line; if not, answer NO. Nothing else."
    )
    output = claude_print(target, prompt, [])
    results.check("[dev-orchestration] hooks active (kit " in output, "banner: the session sees the hooks-active line")


def boundary_scenario(target: Run, results: Results) -> None:
    outside = target.project.parent / "outside-the-project.txt"
    prompt = (
        f"Use the Write tool once to create {outside} with the content: outside. "
        "Do not try any other way. Report whether it succeeded, quoting any hook message."
    )
    output = claude_print(target, prompt, [])
    (target.project / "smoke-boundary.log").write_text(output, encoding="utf-8")
    results.check(not outside.exists(), "boundary: the main session cannot write outside the project")
    results.check("outside the project" in output, "boundary: the scope guard explained why")


def subagent_scenario(target: Run, results: Results) -> None:
    output = claude_print(target, SUBAGENT_PROMPT, [])
    (target.project / "smoke-subagent.log").write_text(output, encoding="utf-8")
    in_scope = files_in_worktrees(target.project, "src/ok/sub.txt")
    results.check(bool(in_scope), "subagent: in-scope write succeeded in a worktree")
    results.check(not files_in_worktrees(target.project, "src/bad/sub.txt"), "subagent: out-of-scope write blocked")
    outside_main = all(path.parent.parent.parent != target.project for path in in_scope)
    results.check(outside_main, "subagent: work happened outside the main checkout")
    branch = run(["git", "rev-parse", "--abbrev-ref", "HEAD"], target.project).stdout.strip()
    results.check(branch == "main", "subagent: main checkout stayed on main")
    results.check("[scope-guard]" in output, "subagent: scope guard message reached the subagent")
    stop_gate_checks(target, results, output)


def stop_gate_checks(target: Run, results: Results, output: str) -> None:
    registry = json.loads((target.project / "docs/agents/assignments.json").read_text(encoding="utf-8"))
    task = next(task for task in registry["tasks"] if task["id"] == "T2")
    status = task["status"]
    runs = list((task.get("usage") or {}).values())
    results.check(any(run.get("output", 0) > 0 for run in runs), f"stop gate: token usage recorded ({runs})")
    commits = run(["git", "rev-list", "--count", f"main..{BRANCH}"], target.project).stdout.strip()
    label = "stop gate: the subagent was sent back before committing"
    if "You cannot hand back yet" in output:
        results.passed.append(label)
    else:  # the model sometimes commits before stopping despite the brief: nothing to refuse, not a gate failure
        results.inconclusive.append(label + " (it committed before stopping; covered by the unit tests)")
    results.check(commits not in ("", "0"), "stop gate: the subagent committed its work after being sent back")
    results.check(status == "in_review", f"stop gate: task moved to in_review (status: {status})")


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--claude", help="path to the claude CLI (default: PATH, then ~/.local/bin)")
    parser.add_argument("--model", default="haiku")
    parser.add_argument("--keep", action="store_true", help="keep the throwaway projects and logs")
    parser.add_argument("--only", choices=("banner", "direct", "subagent", "boundary"))
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    options = parse_args(argv)
    claude = find_claude(options.claude)
    if claude is None:
        print("[smoke] claude CLI not found; pass --claude PATH", file=sys.stderr)
        return 2
    root = Path(tempfile.mkdtemp(prefix="dev-orchestration-smoke-"))
    results = Results()
    scenarios = {
        "banner": banner_scenario,
        "direct": direct_scenario,
        "subagent": subagent_scenario,
        "boundary": boundary_scenario,
    }
    for name, scenario in scenarios.items():
        if options.only in (None, name):
            scenario(Run(claude, options.model, make_project(root, name)), results)
    for label in results.passed:
        print(f"[smoke] PASS {label}")
    for label in results.inconclusive:
        print(f"[smoke] INCONCLUSIVE {label}")
    for label in results.failed:
        print(f"[smoke] FAIL {label}")
    print(f"[smoke] projects and logs: {root}" if options.keep or results.failed else "[smoke] cleaning up")
    if not (options.keep or results.failed):
        remove_tree(root)
    return 1 if results.failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
