"""Tests for the orchestration hooks and tools.

Run: python -m unittest discover -s .claude/hooks/tests
Each test builds a throwaway git repository with its own registry and runs
the hook scripts as Claude Code would: JSON on stdin, CLAUDE_PROJECT_DIR set.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from dataclasses import dataclass
from pathlib import Path

HOOKS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HOOKS_DIR))

import check_budgets  # noqa: E402
import registry as reg  # noqa: E402

BACKEND_TASK = {
    "id": "T1",
    "title": "List endpoint",
    "agent": "backend",
    "model": "sonnet",
    "model_rationale": "routine implementation",
    "circuit": "full",
    "status": "in_progress",
    "branch": "task/T1",
    "write_paths": ["src/api/**"],
}
REVIEW_TASK = {
    "id": "R1",
    "title": "Review T1",
    "agent": "reviewer",
    "model": "opus",
    "model_rationale": "security-sensitive review",
    "circuit": "full",
    "status": "in_progress",
    "write_paths": ["docs/reviews/code/T1.md"],
}


@dataclass(frozen=True)
class HookResult:
    code: int
    stdout: str
    stderr: str


def git(root: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)


class ProjectTestCase(unittest.TestCase):
    """A temporary git repository with a registry, on branch task/T1."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name).resolve()
        git(self.root, "init", "-q", "-b", "main")
        git(self.root, "config", "user.email", "test@example.com")
        git(self.root, "config", "user.name", "Test")
        self.write_registry([BACKEND_TASK, REVIEW_TASK])
        (self.root / "README.md").write_text("x\n", encoding="utf-8")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "init")
        git(self.root, "switch", "-q", "-c", "task/T1")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def write_registry(self, tasks: list[dict], policy: dict | None = None) -> None:
        path = self.root / reg.REGISTRY_PATH
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"version": 1, "policy": policy or {}, "tasks": tasks}), encoding="utf-8")

    def run_script(self, script: str, event: dict, *args: str) -> HookResult:
        env = dict(os.environ, CLAUDE_PROJECT_DIR=str(self.root))
        result = subprocess.run(
            [sys.executable, str(HOOKS_DIR / script), *args],
            input=json.dumps(event),
            capture_output=True,
            text=True,
            env=env,
            cwd=self.root,
            check=False,
        )
        return HookResult(result.returncode, result.stdout, result.stderr)

    def write_event(self, rel_path: str, agent: str | None) -> dict:
        event = {
            "hook_event_name": "PreToolUse",
            "tool_name": "Write",
            "cwd": str(self.root),
            "tool_input": {"file_path": str(self.root / rel_path), "content": "x"},
        }
        if agent:
            event["agent_type"] = agent
        return event


class GlobTest(unittest.TestCase):
    def test_double_star_matches_nested_files(self) -> None:
        self.assertTrue(reg.matches_any("src/api/users/list.py", ["src/api/**"]))

    def test_single_star_stays_in_one_directory(self) -> None:
        self.assertTrue(reg.matches_any("pyproject.toml", ["*"]))
        self.assertFalse(reg.matches_any("src/main.py", ["*"]))

    def test_trailing_slash_means_directory(self) -> None:
        self.assertTrue(reg.matches_any("features/list.feature", ["features/"]))

    def test_leading_double_star(self) -> None:
        self.assertTrue(reg.matches_any("a/b/c.py", ["**/*.py"]))
        self.assertTrue(reg.matches_any("c.py", ["**/*.py"]))

    def test_overlap_detection(self) -> None:
        self.assertTrue(reg.patterns_overlap("src/api/**", "src/api/users.py"))
        self.assertTrue(reg.patterns_overlap("src/**", "src/api/**"))
        self.assertFalse(reg.patterns_overlap("src/api/**", "src/web/**"))
        self.assertFalse(reg.patterns_overlap("a.py", "b.py"))


class ScopeGuardTest(ProjectTestCase):
    def assert_allowed(self, rel_path: str, agent: str | None) -> None:
        result = self.run_script("scope_guard.py", self.write_event(rel_path, agent))
        self.assertEqual(result.code, 0, result.stderr)

    def assert_blocked(self, rel_path: str, agent: str | None, fragment: str) -> None:
        result = self.run_script("scope_guard.py", self.write_event(rel_path, agent))
        self.assertEqual(result.code, 2)
        self.assertIn(fragment, result.stderr)

    def test_agent_writes_inside_its_paths(self) -> None:
        self.assert_allowed("src/api/list.py", "backend")

    def test_agent_blocked_outside_its_paths(self) -> None:
        self.assert_blocked("src/web/app.ts", "backend", "outside the write paths of task T1")

    def test_agent_blocked_on_scenarios(self) -> None:
        self.write_registry([dict(BACKEND_TASK, write_paths=["src/**", "features/**"])])
        self.assert_blocked("features/list.feature", "backend", "only by the bdd agent")

    def test_agent_blocked_on_orchestrator_files(self) -> None:
        self.write_registry([dict(BACKEND_TASK, write_paths=["**"])])
        self.assert_blocked("CLAUDE.md", "backend", "belongs to the orchestrator")
        self.assert_blocked("docs/spec/lists.md", "backend", "belongs to the orchestrator")

    def test_agent_without_task_is_blocked(self) -> None:
        self.assert_blocked("src/web/app.ts", "frontend-web", "no task")

    def test_agent_on_wrong_branch_is_blocked(self) -> None:
        git(self.root, "switch", "-q", "main")
        self.assert_blocked("src/api/list.py", "backend", "Switch to the task branch")

    def test_reviewer_writes_only_its_report(self) -> None:
        self.assert_allowed("docs/reviews/code/T1.md", "reviewer")
        self.assert_blocked("src/api/list.py", "reviewer", "may only write in docs/reviews/code/")

    def test_parallel_reviews_are_told_apart_by_report_path(self) -> None:
        second_review = dict(REVIEW_TASK, id="R2", write_paths=["docs/reviews/code/T2.md"])
        self.write_registry([BACKEND_TASK, REVIEW_TASK, second_review])
        self.assert_allowed("docs/reviews/code/T2.md", "reviewer")
        self.assert_blocked("docs/reviews/code/T3.md", "reviewer", "matches none of the active tasks")

    def test_orchestrator_writes_spec_but_not_scenarios(self) -> None:
        self.assert_allowed("docs/spec/lists.md", None)
        self.assert_allowed("src/api/list.py", None)
        self.assert_blocked("tests/acceptance/steps.py", None, "bdd agent")

    def test_missing_registry_blocks_agents_only(self) -> None:
        (self.root / reg.REGISTRY_PATH).unlink()
        self.assert_blocked("src/api/list.py", "backend", "cannot be read")
        self.assert_allowed("src/api/list.py", None)

    def test_policy_can_add_an_acceptance_agent(self) -> None:
        bdd_task = dict(BACKEND_TASK, agent="bdd-mobile", write_paths=["features/**"])
        self.write_registry([bdd_task], policy={"acceptance_agents": ["bdd", "bdd-mobile"]})
        self.assert_allowed("features/list.feature", "bdd-mobile")


class BashGuardTest(ProjectTestCase):
    def bash(self, command: str, agent: str | None) -> HookResult:
        event = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": command}}
        if agent:
            event["agent_type"] = agent
        return self.run_script("bash_guard.py", event)

    def test_main_session_is_asked_before_force_push(self) -> None:
        result = self.bash("git push --force origin main", None)
        self.assertEqual(result.code, 0)
        self.assertEqual(json.loads(result.stdout)["hookSpecificOutput"]["permissionDecision"], "ask")

    def test_main_session_plain_push_passes(self) -> None:
        result = self.bash("git push origin main", None)
        self.assertEqual((result.code, result.stdout.strip()), (0, ""))

    def test_agent_cannot_push(self) -> None:
        self.assertEqual(self.bash("git push origin task/T1", "backend").code, 2)

    def test_agent_cannot_reset_hard(self) -> None:
        self.assertEqual(self.bash("git reset --hard HEAD~1", "backend").code, 2)

    def test_agent_can_commit(self) -> None:
        self.assertEqual(self.bash("git add -A && git commit -m 'Add list endpoint'", "backend").code, 0)

    def test_reviewer_read_only_commands(self) -> None:
        self.assertEqual(self.bash("git diff main...task/T1 | head -n 50", "reviewer").code, 0)
        self.assertEqual(self.bash("rm -rf src", "reviewer").code, 2)
        self.assertEqual(self.bash("git show HEAD > out.txt", "reviewer").code, 2)
        self.assertEqual(self.bash("cat $(echo x)", "reviewer").code, 2)


class PostWriteCheckTest(ProjectTestCase):
    def configure(self, command: list[str]) -> None:
        config = {"on_write": [{"name": "probe", "paths": ["src/**/*.py"], "command": command}]}
        target = self.root / ".claude/hooks/quality.json"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(config), encoding="utf-8")

    def written(self, rel_path: str) -> HookResult:
        path = self.root / rel_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x = 1\n", encoding="utf-8")
        event = self.write_event(rel_path, "backend")
        event["hook_event_name"] = "PostToolUse"
        return self.run_script("post_write_check.py", event)

    def test_failing_check_is_reported_to_the_agent(self) -> None:
        self.configure([sys.executable, "-c", "import sys; print('E501 line too long'); sys.exit(1)"])
        result = self.written("src/api/list.py")
        self.assertEqual(result.code, 2)
        self.assertIn("E501", result.stderr)

    def test_passing_check_is_silent(self) -> None:
        self.configure([sys.executable, "-c", "import sys; sys.exit(0)", "{file}"])
        self.assertEqual(self.written("src/api/list.py").code, 0)

    def test_unmatched_file_is_not_checked(self) -> None:
        self.configure([sys.executable, "-c", "import sys; sys.exit(1)"])
        self.assertEqual(self.written("docs/notes.md").code, 0)

    def test_missing_tool_is_a_warning(self) -> None:
        self.configure(["definitely-not-an-installed-tool", "{file}"])
        result = self.written("src/api/list.py")
        self.assertEqual(result.code, 0)
        self.assertIn("could not run", result.stdout)


class RegistryToolTest(ProjectTestCase):
    def tool(self, *args: str) -> HookResult:
        return self.run_script("registry_tool.py", {}, *args)

    def test_valid_registry(self) -> None:
        self.assertEqual(self.tool("validate").code, 0)

    def test_overlapping_active_tasks_are_rejected(self) -> None:
        other = dict(BACKEND_TASK, id="T2", agent="backend-auth", write_paths=["src/api/auth/**"])
        self.write_registry([BACKEND_TASK, other])
        result = self.tool("validate")
        self.assertEqual(result.code, 1)
        self.assertIn("T1 overlaps T2", result.stderr)

    def test_can_start_ignores_finished_tasks(self) -> None:
        done = dict(BACKEND_TASK, status="done")
        planned = dict(BACKEND_TASK, id="T2", status="planned")
        self.write_registry([done, planned])
        self.assertEqual(self.tool("can-start", "T2").code, 0)

    def test_render_then_check(self) -> None:
        self.assertEqual(self.tool("render").code, 0)
        self.assertIn("| T1 |", (self.root / "docs/agents/assignments.md").read_text(encoding="utf-8"))
        self.assertEqual(self.tool("render", "--check").code, 0)

    def test_check_branch_flags_out_of_scope_files(self) -> None:
        for rel_path in ("src/api/list.py", "src/web/app.ts"):
            target = self.root / rel_path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("x\n", encoding="utf-8")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "work")
        result = self.tool("check-branch", "--base", "main")
        self.assertEqual(result.code, 1)
        self.assertIn("src/web/app.ts", result.stderr)
        self.assertNotIn("src/api/list.py", result.stderr)


class BudgetTest(unittest.TestCase):
    def test_budgets(self) -> None:
        budgets = [
            {"metric": "p95_ms", "max": 200},
            {"metric": "rps", "min": 50},
            {"metric": "cold_start_ms", "max": 900},
        ]
        problems = check_budgets.check(budgets, {"p95_ms": 250, "rps": 80})
        self.assertEqual(problems, ["p95_ms: 250 > max 200", "cold_start_ms: no measurement"])


if __name__ == "__main__":
    unittest.main()
