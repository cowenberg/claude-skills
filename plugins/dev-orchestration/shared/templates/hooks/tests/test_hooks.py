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
            input=json.dumps(event, ensure_ascii=False),
            capture_output=True,
            text=True,
            encoding="utf-8",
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

    def test_non_ascii_paths_arrive_intact(self) -> None:
        self.assert_allowed("src/api/données_été.py", "backend")
        self.assert_blocked("src/web/café.ts", "backend", "café.ts")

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
        self.assert_allowed("CLAUDE.md", None)
        self.assert_blocked("tests/acceptance/steps.py", None, "bdd agent")

    def test_orchestrator_is_asked_before_writing_code(self) -> None:
        result = self.run_script("scope_guard.py", self.write_event("src/api/list.py", None))
        self.assertEqual(result.code, 0)
        output = json.loads(result.stdout)["hookSpecificOutput"]
        self.assertEqual(output["permissionDecision"], "ask")
        self.assertIn("does not code features", output["permissionDecisionReason"])

    def test_missing_registry_blocks_agents_only(self) -> None:
        (self.root / reg.REGISTRY_PATH).unlink()
        self.assert_blocked("src/api/list.py", "backend", "cannot be read")
        self.assert_allowed("docs/spec/lists.md", None)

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

    def test_changes_outside_the_project_are_asked_or_blocked(self) -> None:
        commands = (
            "npm install -g typescript",
            "pip install --user requests",
            "git config --global user.name X",
            "setx PATH C:\\tools",
            "winget install Python.Python.3.12",
            "sudo apt install nodejs",
            "reg add HKCU\\Software\\X",
        )
        for command in commands:
            main = self.bash(command, None)
            self.assertEqual(json.loads(main.stdout)["hookSpecificOutput"]["permissionDecision"], "ask", command)
            self.assertEqual(self.bash(command, "backend").code, 2, command)

    def test_project_local_installs_pass(self) -> None:
        for command in ("npm install --save-dev vitest", "pip install -r requirements.txt", "git config user.name X"):
            self.assertEqual(self.bash(command, "backend").code, 0, command)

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


class RegistryWriteCommandsTest(ProjectTestCase):
    def tool(self, *args: str) -> HookResult:
        return self.run_script("registry_tool.py", {}, *args)

    def registry(self) -> dict:
        return reg.load_registry(self.root)

    def add(self, *extra: str) -> HookResult:
        base = ("add", "--title", "Web list screen", "--agent", "frontend-web", "--model", "sonnet")
        return self.tool(*base, "--rationale", "routine UI", "--circuit", "full", *extra)

    def test_add_creates_a_planned_task_with_a_branch(self) -> None:
        result = self.add("--path", "src/web/**")
        self.assertEqual(result.code, 0, result.stderr)
        task = self.registry()["tasks"][-1]
        self.assertEqual((task["id"], task["status"], task["branch"]), ("T2", "planned", "task/T2-web-list-screen"))
        self.assertIn("| T2 |", (self.root / "docs/agents/assignments.md").read_text(encoding="utf-8"))

    def test_read_only_agent_tasks_have_no_branch(self) -> None:
        result = self.tool(
            "add", "--title", "Review T2", "--agent", "reviewer", "--model", "opus",
            "--rationale", "sensitive", "--circuit", "full", "--path", "docs/reviews/code/T2.md",
        )  # fmt: skip
        self.assertEqual(result.code, 0, result.stderr)
        self.assertNotIn("branch", self.registry()["tasks"][-1])

    def test_start_refuses_an_overlap(self) -> None:
        self.add("--path", "src/api/web/**")
        result = self.tool("start", "T2")
        self.assertEqual(result.code, 1)
        self.assertIn("overlaps T1", result.stderr)
        self.assertEqual(self.registry()["tasks"][-1]["status"], "planned")

    def test_start_then_status_with_report(self) -> None:
        self.add("--path", "src/web/**")
        self.assertEqual(self.tool("start", "T2").code, 0)
        result = self.tool("status", "T2", "in_review", "--report", "docs/reviews/code/T2.md")
        self.assertEqual(result.code, 0, result.stderr)
        task = self.registry()["tasks"][-1]
        self.assertEqual((task["status"], task["reports"]), ("in_review", ["docs/reviews/code/T2.md"]))

    def test_unknown_status_is_refused(self) -> None:
        self.assertEqual(self.tool("status", "T1", "finished").code, 1)

    def test_registry_ref_is_read_only(self) -> None:
        self.assertEqual(self.tool("--registry-ref", "main", "start", "T1").code, 2)


class AgentMemoryTest(ScopeGuardTest):
    def test_agent_may_write_its_own_memory_only(self) -> None:
        self.assert_allowed(".claude/agent-memory/reviewer/recurring.md", "reviewer")
        self.assert_blocked(".claude/agent-memory/backend/notes.md", "reviewer", "belongs to the orchestrator")


class PostBashScopeTest(ProjectTestCase):
    def after_bash(self, agent: str | None) -> HookResult:
        event = {"hook_event_name": "PostToolUse", "tool_name": "Bash", "cwd": str(self.root)}
        if agent:
            event["agent_type"] = agent
        return self.run_script("post_bash_scope.py", event)

    def create(self, rel_path: str) -> None:
        path = self.root / rel_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x\n", encoding="utf-8")

    def test_in_scope_changes_pass(self) -> None:
        self.create("src/api/list.py")
        self.assertEqual(self.after_bash("backend").code, 0)

    def test_out_of_scope_file_created_by_the_shell_is_reported(self) -> None:
        self.create("src/api/list.py")
        self.create("src/web/generated.ts")
        result = self.after_bash("backend")
        self.assertEqual(result.code, 2)
        self.assertIn("src/web/generated.ts", result.stderr)
        self.assertNotIn("src/api/list.py", result.stderr)

    def test_committed_out_of_scope_change_is_reported(self) -> None:
        (self.root / "README.md").write_text("changed\n", encoding="utf-8")
        git(self.root, "commit", "-q", "-am", "touch readme")
        self.assertIn("README.md", self.after_bash("backend").stderr)

    def test_gitignored_files_are_ignored(self) -> None:
        (self.root / ".gitignore").write_text("cache/\n", encoding="utf-8")
        git(self.root, "add", ".gitignore")
        git(self.root, "commit", "-q", "-m", "ignore", "--no-verify")
        git(self.root, "switch", "-q", "main")
        git(self.root, "merge", "-q", "task/T1")
        git(self.root, "switch", "-q", "task/T1")
        self.create("cache/blob.bin")
        self.assertEqual(self.after_bash("backend").code, 0)

    def test_main_session_is_not_checked(self) -> None:
        self.create("src/web/generated.ts")
        self.assertEqual(self.after_bash(None).code, 0)


class PythonPlaceholderTest(unittest.TestCase):
    def test_placeholder_becomes_the_running_interpreter(self) -> None:
        resolved = reg.resolve_command(["{python}", "-c", "pass"])
        self.assertIsNotNone(resolved)
        self.assertEqual(Path(resolved[0]).resolve(), Path(sys.executable).resolve())

    def test_missing_executable(self) -> None:
        self.assertIsNone(reg.resolve_command(["definitely-not-an-installed-tool"]))

    def test_project_wrapper_is_found_in_the_component_folder(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            wrapper = Path(folder) / ("mvnw.cmd" if os.name == "nt" else "mvnw")
            wrapper.write_text("", encoding="utf-8")
            resolved = reg.resolve_command(["./mvnw", "test"], Path(folder))
            self.assertEqual((Path(resolved[0]), resolved[1:]), (wrapper, ["test"]))
            self.assertIsNone(reg.resolve_command(["./gradlew", "test"], Path(folder)))

    def test_paths_relative_to_a_component(self) -> None:
        self.assertEqual(reg.relative_to_component("web/src/App.vue", "web"), "src/App.vue")
        self.assertEqual(reg.relative_to_component("src/app.py", "."), "src/app.py")
        self.assertEqual(reg.component_dir({"cwd": "./api/"}), "api/")
        self.assertEqual(reg.component_dir({}), ".")


class ComponentChecksTest(ProjectTestCase):
    def test_on_write_check_runs_in_its_component_folder(self) -> None:
        probe = "import os, sys; sys.exit(0 if os.path.isfile(sys.argv[1]) and os.getcwd().endswith('web') else 1)"
        config = {
            "on_write": [
                {"name": "probe", "cwd": "web", "paths": ["web/**"], "command": [sys.executable, "-c", probe, "{file}"]}
            ]
        }
        target = self.root / ".claude/hooks/quality.json"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(config), encoding="utf-8")
        page = self.root / "web/src/App.vue"
        page.parent.mkdir(parents=True)
        page.write_text("<template/>\n", encoding="utf-8")
        event = dict(self.write_event("web/src/App.vue", "frontend-web"), hook_event_name="PostToolUse")
        self.assertEqual(self.run_script("post_write_check.py", event).code, 0)


class ProjectBoundaryTest(ScopeGuardTest):
    def outside_event(self, path: Path, agent: str | None, extra: dict | None = None) -> dict:
        event = {"tool_name": "Write", "cwd": str(self.root), "tool_input": {"file_path": str(path), "content": "x"}}
        if agent:
            event["agent_type"] = agent
        event.update(extra or {})
        return event

    def test_nobody_writes_outside_the_project(self) -> None:
        with tempfile.TemporaryDirectory() as other:
            target = Path(other) / "notes.txt"
            for agent in (None, "backend"):
                result = self.run_script("scope_guard.py", self.outside_event(target, agent))
                self.assertEqual(result.code, 2, agent)
                self.assertIn("outside the project", result.stderr)

    def test_session_folders_are_allowed_to_the_main_session(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            event = self.outside_event(Path(scratch) / "draft.md", None, {"scratchpad_dir": scratch})
            self.assertEqual(self.run_script("scope_guard.py", event).code, 0)

    def test_worktrees_of_the_project_are_inside(self) -> None:
        with tempfile.TemporaryDirectory() as parent:
            worktree = Path(parent) / "wt"
            git(self.root, "worktree", "add", "-q", "-b", "task/T9", str(worktree))
            self.write_registry([dict(BACKEND_TASK, branch="task/T9")])
            event = self.outside_event(worktree / "src/api/x.py", "backend")
            result = self.run_script("scope_guard.py", event)
            git(self.root, "worktree", "remove", "--force", str(worktree))
            self.assertEqual(result.code, 0, result.stderr)


class EnsureHooksTest(ProjectTestCase):
    def setUp(self) -> None:
        super().setUp()
        hooks_dir = self.root / ".claude/hooks"
        hooks_dir.mkdir(parents=True, exist_ok=True)
        for name in ("ensure_hooks.py", "hooks.json"):
            (hooks_dir / name).write_text((HOOKS_DIR / name).read_text(encoding="utf-8"), encoding="utf-8")
        self.local = self.root / ".claude/settings.local.json"

    def ensure(self) -> HookResult:
        result = subprocess.run(
            [sys.executable, str(self.root / ".claude/hooks/ensure_hooks.py")],
            capture_output=True,
            text=True,
            check=False,
        )
        return HookResult(result.returncode, result.stdout, result.stderr)

    def test_hooks_use_this_machines_interpreter(self) -> None:
        self.assertEqual(self.ensure().code, 0)
        settings = json.loads(self.local.read_text(encoding="utf-8"))
        handlers = [h for groups in settings["hooks"].values() for g in groups for h in g["hooks"]]
        self.assertEqual(len(handlers), 6)
        self.assertTrue(all(h["command"] == sys.executable for h in handlers))
        self.assertTrue(all(h["args"][0].startswith("${CLAUDE_PROJECT_DIR}/.claude/hooks/") for h in handlers))

    def test_idempotent_and_keeps_other_settings(self) -> None:
        own = {"permissions": {"allow": ["Bash(npm test)"]}, "hooks": {"Stop": [{"hooks": [{"command": "x"}]}]}}
        self.local.write_text(json.dumps(own), encoding="utf-8")
        self.ensure()
        first = self.local.read_text(encoding="utf-8")
        self.assertIn("already wired", self.ensure().stdout)
        self.assertEqual(self.local.read_text(encoding="utf-8"), first)
        settings = json.loads(first)
        self.assertEqual(settings["permissions"]["allow"], ["Bash(npm test)"])
        self.assertEqual(len(settings["hooks"]["PreToolUse"]), 2)
        self.assertIn("Stop", settings["hooks"])


class ReadyTest(ProjectTestCase):
    def test_ready_lists_a_parallel_batch(self) -> None:
        tasks = [
            dict(BACKEND_TASK, status="done"),
            dict(BACKEND_TASK, id="T2", status="planned", depends_on=["T1"], write_paths=["src/web/**"]),
            dict(BACKEND_TASK, id="T3", status="planned", write_paths=["src/mobile/**"]),
            dict(BACKEND_TASK, id="T4", status="planned", write_paths=["src/web/list/**"]),
            dict(BACKEND_TASK, id="T5", status="planned", depends_on=["T3"], write_paths=["docs/x.md"]),
        ]
        self.write_registry(tasks)
        result = self.run_script("registry_tool.py", {}, "ready")
        self.assertEqual(result.code, 0, result.stderr)
        self.assertIn("ready: T2", result.stdout)
        self.assertIn("ready: T3", result.stdout)
        self.assertIn("not yet: T4 (paths overlap", result.stdout)
        self.assertIn("not yet: T5 (waits for T3)", result.stdout)


class StopGateTest(ProjectTestCase):
    """The task branch lives in a separate worktree, as with isolation: worktree."""

    def setUp(self) -> None:
        super().setUp()
        git(self.root, "switch", "-q", "main")
        self._wt_parent = tempfile.TemporaryDirectory()
        self.worktree = Path(self._wt_parent.name).resolve() / "wt"
        git(self.root, "worktree", "add", "-q", str(self.worktree), "task/T1")
        self.quality(on_stop=[])

    def tearDown(self) -> None:
        git(self.root, "worktree", "remove", "--force", str(self.worktree))
        self._wt_parent.cleanup()
        super().tearDown()

    def quality(self, on_stop: list[dict]) -> None:
        path = self.root / ".claude/hooks/quality.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"on_write": [], "on_stop": on_stop}), encoding="utf-8")

    def commit(self, rel_path: str) -> None:
        target = self.worktree / rel_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("x = 1\n", encoding="utf-8")
        git(self.worktree, "add", rel_path)
        git(self.worktree, "commit", "-q", "-m", f"Add {rel_path}")

    def stop(self, message: str, agent: str = "backend", transcript: Path | None = None) -> HookResult:
        event = {"hook_event_name": "SubagentStop", "agent_type": agent, "agent_id": f"id-{agent}"}
        event["last_assistant_message"] = message
        if transcript:
            event["agent_transcript_path"] = str(transcript)
        return self.run_script("subagent_stop_gate.py", event)

    def refusal(self, result: HookResult) -> str | None:
        self.assertEqual(result.code, 0, result.stderr)
        return json.loads(result.stdout)["reason"] if result.stdout.strip() else None

    def status(self, task_id: str) -> str:
        return next(t for t in reg.load_registry(self.root)["tasks"] if t["id"] == task_id)["status"]

    def test_agents_outside_the_team_are_not_checked(self) -> None:
        self.assertIsNone(self.refusal(self.stop("whatever", agent="Explore")))

    def test_report_header_is_required(self) -> None:
        self.assertIn("Start your final report", self.refusal(self.stop("All done!")))

    def test_blocked_agent_may_stop_and_its_question_is_kept(self) -> None:
        report = (
            "Task T1 — BLOCKED: may an order be cancelled after it has shipped?\n\n"
            "**Context:** R4 covers cancellation but not shipped orders.\n"
            "**Options:** 1. refuse 2. cancel and start a return\n**Recommendation:** 1"
        )
        self.assertIsNone(self.refusal(self.stop(report)))
        task = next(t for t in reg.load_registry(self.root)["tasks"] if t["id"] == "T1")
        self.assertEqual(task["status"], "blocked")
        self.assertTrue(task["question"].startswith("may an order be cancelled after it has shipped?"))
        self.assertIn("**Recommendation:** 1", task["question"])
        self.assertIn("question: may an order be cancelled", task["notes"])
        listing = self.run_script("registry_tool.py", {}, "questions")
        self.assertIn("T1 (backend)", listing.stdout)
        self.assertIn("**Context:** R4 covers cancellation", listing.stdout)
        self.assertIn("1 task(s) waiting for an answer", listing.stdout)

    def test_blocked_without_a_question_is_sent_back(self) -> None:
        self.assertIn("states no question", self.refusal(self.stop("Task T1 — BLOCKED")))
        self.assertEqual(self.status("T1"), "in_progress")

    def test_done_after_an_answer_clears_the_question(self) -> None:
        self.stop("Task T1 — BLOCKED: which currency?")
        reg_tool = self.run_script("registry_tool.py", {}, "status", "T1", "in_progress")
        self.assertEqual(reg_tool.code, 0, reg_tool.stderr)
        self.commit("src/api/list.py")
        self.assertIsNone(self.refusal(self.stop("Task T1 — DONE")))
        task = next(t for t in reg.load_registry(self.root)["tasks"] if t["id"] == "T1")
        self.assertEqual((task["status"], task.get("question")), ("in_review", None))

    def test_no_commit_is_refused(self) -> None:
        self.assertIn("no commit", self.refusal(self.stop("Task T1 — DONE")))

    def test_uncommitted_work_is_refused(self) -> None:
        self.commit("src/api/list.py")
        (self.worktree / "src/api/draft.py").write_text("y = 2\n", encoding="utf-8")
        self.assertIn("uncommitted changes", self.refusal(self.stop("Task T1 — DONE")))

    def test_out_of_scope_commit_is_refused(self) -> None:
        self.commit("src/web/app.ts")
        self.assertIn("outside the write paths", self.refusal(self.stop("Task T1 — DONE")))

    def test_failing_unit_tests_are_refused(self) -> None:
        failing = [sys.executable, "-c", "import sys; print('1 failed'); sys.exit(1)", "{files}"]
        self.quality(on_stop=[{"name": "unit tests", "paths": ["src/**"], "command": failing}])
        self.commit("src/api/list.py")
        reason = self.refusal(self.stop("Task T1 — DONE"))
        self.assertIn("unit tests", reason)
        self.assertIn("1 failed", reason)

    def test_success_moves_the_task_to_review(self) -> None:
        check = "import sys; sys.exit(0 if sys.argv[1:] == ['src/api/list.py'] else 1)"
        self.quality(
            on_stop=[{"name": "unit tests", "paths": ["src/**"], "command": [sys.executable, "-c", check, "{files}"]}]
        )
        self.commit("src/api/list.py")
        self.assertIsNone(self.refusal(self.stop("Task T1 — DONE\n\nAdded the list endpoint.")))
        self.assertEqual(self.status("T1"), "in_review")
        self.assertIn("in_review", (self.root / "docs/agents/assignments.md").read_text(encoding="utf-8"))

    def test_let_go_after_three_refusals(self) -> None:
        for _ in range(3):
            self.assertIsNotNone(self.refusal(self.stop("Task T1 — DONE")))
        self.assertIsNone(self.refusal(self.stop("Task T1 — DONE")))
        task = next(t for t in reg.load_registry(self.root)["tasks"] if t["id"] == "T1")
        self.assertEqual(task["status"], "blocked")
        self.assertIn("stop gate: let go after 3 refusals", task["notes"])

    def test_review_needs_a_report_with_a_verdict(self) -> None:
        self.assertIn("is missing", self.refusal(self.stop("Task R1 — DONE", agent="reviewer")))
        report = self.root / "docs/reviews/code/T1.md"
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text("# Code review\n\nLooks fine.\n", encoding="utf-8")
        self.assertIn("no 'Verdict:' line", self.refusal(self.stop("Task R1 — DONE", agent="reviewer")))
        report.write_text("**Verdict:** {{approved | changes requested}}\n", encoding="utf-8")
        self.assertIn("no 'Verdict:' line", self.refusal(self.stop("Task R1 — DONE", agent="reviewer")))
        report.write_text("# Code review\n\n**Verdict:** approved\n", encoding="utf-8")
        self.assertIsNone(self.refusal(self.stop("Task R1 — DONE", agent="reviewer")))
        self.assertEqual(self.status("R1"), "done")

    def review_round(self, verdict: str, reviewed_status: str) -> None:
        tasks = [dict(BACKEND_TASK, status=reviewed_status), dict(REVIEW_TASK, reviews="T1")]
        self.write_registry(tasks)
        report = self.root / "docs/reviews/code/T1.md"
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text(f"# Code review\n\n**Verdict:** {verdict}\n", encoding="utf-8")
        self.assertIsNone(self.refusal(self.stop("Task R1 — DONE", agent="reviewer")))

    def test_changes_requested_sends_the_task_back(self) -> None:
        self.review_round("changes requested", "in_review")
        self.assertEqual(self.status("T1"), "changes_requested")
        task = next(t for t in reg.load_registry(self.root)["tasks"] if t["id"] == "T1")
        self.assertIn("docs/reviews/code/T1.md", task["reports"])

    def test_approval_marks_the_task_ready_to_integrate(self) -> None:
        self.review_round("approved", "in_review")
        self.assertEqual(self.status("T1"), "approved")

    def test_an_approval_does_not_cancel_a_change_request(self) -> None:
        self.review_round("approved", "changes_requested")
        self.assertEqual(self.status("T1"), "changes_requested")

    def test_token_usage_is_recorded_per_run(self) -> None:
        def assistant(message_id: str, seconds: int, usage: dict) -> str:
            message = {"id": message_id, "model": "claude-sonnet-5-5", "usage": usage}
            entry = {"type": "assistant", "timestamp": f"2026-01-01T10:00:{seconds:02d}Z", "message": message}
            return json.dumps(entry)

        lines = [
            assistant("m1", 0, {"input_tokens": 100, "output_tokens": 10, "cache_read_input_tokens": 1000}),
            assistant("m1", 1, {"input_tokens": 100, "output_tokens": 20, "cache_read_input_tokens": 1000}),
            assistant("m2", 42, {"input_tokens": 50, "output_tokens": 30, "cache_creation_input_tokens": 500}),
        ]
        transcript = Path(self._wt_parent.name) / "agent.jsonl"
        transcript.write_text("\n".join(lines) + "\n", encoding="utf-8")
        self.stop("Task T1 — BLOCKED: waiting for a decision", transcript=transcript)
        task = next(t for t in reg.load_registry(self.root)["tasks"] if t["id"] == "T1")
        expected = {"input": 150, "output": 50, "cache_read": 1000, "cache_write": 500, "seconds": 42}
        self.assertEqual({k: task["usage"]["id-backend"][k] for k in expected}, expected)
        report = self.run_script("registry_tool.py", {}, "usage")
        self.assertIn("T1 (backend, claude-sonnet-5-5): 1.6k in / 50 out, 42 s", report.stdout)


class SpecCoverageTest(ProjectTestCase):
    def write(self, rel_path: str, content: str) -> None:
        path = self.root / rel_path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def test_missing_and_unknown_tags(self) -> None:
        self.write("docs/spec/README.md", "| Id | Invariant |\n|---|---|\n| INV-1 | Hidden data stays hidden |\n")
        self.write("docs/spec/lists.md", "## Rules\n\n- **R1** — Create a list.\n- **R2** — Delete a list.\n")
        self.write(
            "features/lists.feature", "@spec-lists-R1 @inv-1\nScenario: create\n\n@spec-lists-R9\nScenario: old\n"
        )
        result = self.run_script("spec_coverage.py", {})
        self.assertEqual(result.code, 1)
        self.assertIn("MISSING no scenario tagged @spec-lists-R2", result.stderr)
        self.assertIn("UNKNOWN @spec-lists-R9", result.stderr)
        self.assertIn("2/3", result.stdout)

    def test_full_coverage_passes(self) -> None:
        self.write("docs/spec/lists.md", "- **R1** — Create a list.\n")
        self.write("features/lists.feature", "@spec-lists-r1\nScenario: create\n")
        self.assertEqual(self.run_script("spec_coverage.py", {}).code, 0)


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
