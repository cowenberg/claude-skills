"""Tests for scripts/bootstrap.py.

Run from the skill folder: python -m unittest discover -s scripts/tests
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SCRIPTS_DIR))

import bootstrap  # noqa: E402


class BootstrapTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.target = Path(self._tmp.name).resolve() / "project"

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def bootstrap(self, *args: str) -> subprocess.CompletedProcess:
        command = [sys.executable, str(SCRIPTS_DIR / "bootstrap.py"), str(self.target), "--git-init", *args]
        return subprocess.run(command, capture_output=True, text=True, check=False)

    def read(self, rel_path: str) -> str:
        return (self.target / rel_path).read_text(encoding="utf-8")


class FullTeamTest(BootstrapTestCase):
    def test_full_team_installs_and_hook_tests_pass(self) -> None:
        result = self.bootstrap("--backend", "backend", "--frontend", "web", "--lint", "python")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("hook tests: all green", result.stdout)
        agents = sorted(p.name for p in (self.target / ".claude/agents").iterdir())
        self.assertEqual(agents, ["backend.md", "bdd.md", "frontend-web.md", "reviewer.md", "spec-critic.md"])
        self.assertIn("name: frontend-web", self.read(".claude/agents/frontend-web.md"))
        for rel_path in ("ruff.toml", ".github/workflows/ci.yml", "docs/agents/assignments.md", "docs/ux/.gitkeep"):
            self.assertTrue((self.target / rel_path).exists(), rel_path)
        self.assertNotIn("{{KIT_DIR}}", self.read(".claude/agents/reviewer.md"))
        self.assertTrue((self.target / ".claude/dev-orchestration/references/clean-code.md").exists())
        self.assertNotIn("{{PYTHON}}", self.read("CLAUDE.md"))
        self.assertIn("to fill in CLAUDE.md", result.stdout)


class DetailsTest(BootstrapTestCase):
    def test_hook_commands_use_a_working_interpreter(self) -> None:
        self.assertEqual(self.bootstrap("--skip-tests").returncode, 0)
        settings = json.loads(self.read(".claude/settings.json"))
        handlers = [h for groups in settings["hooks"].values() for g in groups for h in g["hooks"]]
        self.assertEqual(len(handlers), 4)
        for handler in handlers:
            command = (handler["command"], *handler["args"][:-1])
            self.assertTrue(bootstrap.works(command), command)

    def test_python_can_be_forced(self) -> None:
        result = self.bootstrap("--skip-tests", "--python", "definitely-not-python")
        self.assertEqual(result.returncode, 1)
        self.assertIn("no working Python", result.stderr)

    def test_compact_team(self) -> None:
        self.assertEqual(self.bootstrap("--skip-tests", "--team", "compact").returncode, 0)
        agents = sorted(p.name for p in (self.target / ".claude/agents").iterdir())
        self.assertEqual(agents, ["bdd.md", "developer.md", "reviewer.md"])
        policy = json.loads(self.read("docs/agents/assignments.json"))["policy"]
        self.assertEqual(policy["team"], "compact")
        self.assertIn("docs/reviews/spec/**", policy["role_write_roots"]["reviewer"])

    def test_existing_files_are_kept_and_settings_merged(self) -> None:
        (self.target / ".claude").mkdir(parents=True)
        (self.target / "CLAUDE.md").write_text("mine\n", encoding="utf-8")
        own = {"permissions": {"allow": ["Bash(npm test)"]}, "hooks": {"Stop": [{"hooks": []}]}}
        (self.target / ".claude/settings.json").write_text(json.dumps(own), encoding="utf-8")
        (self.target / ".gitignore").write_text("secret.txt\n", encoding="utf-8")
        result = self.bootstrap("--skip-tests")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.read("CLAUDE.md"), "mine\n")
        settings = json.loads(self.read(".claude/settings.json"))
        self.assertEqual(settings["permissions"]["allow"], ["Bash(npm test)"])
        self.assertIn("Stop", settings["hooks"])
        self.assertEqual(len(settings["hooks"]["PreToolUse"]), 2)
        gitignore = self.read(".gitignore")
        self.assertTrue(gitignore.startswith("secret.txt\n"))
        self.assertIn("node_modules/", gitignore)

    def test_second_run_changes_nothing(self) -> None:
        self.bootstrap("--skip-tests")
        before = self.read(".claude/settings.json")
        result = self.bootstrap("--skip-tests")
        self.assertEqual(result.returncode, 0)
        self.assertIn("kept existing", result.stdout)
        self.assertEqual(self.read(".claude/settings.json"), before)

    def test_refuses_a_non_repository_without_git_init(self) -> None:
        self.target.mkdir(parents=True)
        command = [sys.executable, str(SCRIPTS_DIR / "bootstrap.py"), str(self.target), "--skip-tests"]
        result = subprocess.run(command, capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 1)
        self.assertIn("not a git repository", result.stderr)


if __name__ == "__main__":
    unittest.main()
