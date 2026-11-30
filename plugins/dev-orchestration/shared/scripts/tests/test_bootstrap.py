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
        self.assertIn("to fill in CLAUDE.md", result.stdout)


class DetailsTest(BootstrapTestCase):
    def test_hooks_are_wired_for_this_machine_only(self) -> None:
        self.assertEqual(self.bootstrap("--skip-tests").returncode, 0)
        local = json.loads(self.read(".claude/settings.local.json"))
        handlers = [h for groups in local["hooks"].values() for g in groups for h in g["hooks"]]
        self.assertEqual(len(handlers), 6)
        self.assertTrue(all(h["command"] == sys.executable for h in handlers))
        self.assertNotIn("hooks", json.loads(self.read(".claude/settings.json")))
        self.assertIn(".claude/settings.local.json", self.read(".gitignore"))

    def test_small_team(self) -> None:
        self.assertEqual(self.bootstrap("--skip-tests", "--team", "small").returncode, 0)
        agents = sorted(p.name for p in (self.target / ".claude/agents").iterdir())
        self.assertEqual(agents, ["bdd.md", "developer.md", "reviewer.md"])
        policy = json.loads(self.read("docs/agents/assignments.json"))["policy"]
        self.assertEqual(policy["team"], "small")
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
        self.assertIn("Read(./.env)", settings["permissions"]["deny"])
        gitignore = self.read(".gitignore")
        self.assertTrue(gitignore.startswith("secret.txt\n"))
        self.assertIn("node_modules/", gitignore)

    def test_second_run_changes_nothing(self) -> None:
        self.bootstrap("--skip-tests")
        before = (self.read(".claude/settings.json"), self.read(".claude/settings.local.json"))
        result = self.bootstrap("--skip-tests")
        self.assertEqual(result.returncode, 0)
        self.assertIn("kept existing", result.stdout)
        self.assertIn("already wired", result.stdout)
        self.assertEqual((self.read(".claude/settings.json"), self.read(".claude/settings.local.json")), before)

    def test_refuses_a_non_repository_without_git_init(self) -> None:
        self.target.mkdir(parents=True)
        command = [sys.executable, str(SCRIPTS_DIR / "bootstrap.py"), str(self.target), "--skip-tests"]
        result = subprocess.run(command, capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 1)
        self.assertIn("not a git repository", result.stderr)


class UpgradeTest(BootstrapTestCase):
    def plugin_version(self) -> str:
        manifest = SCRIPTS_DIR.parents[1] / ".claude-plugin" / "plugin.json"
        return json.loads(manifest.read_text(encoding="utf-8"))["version"]

    def test_version_is_recorded_and_checked(self) -> None:
        self.bootstrap("--skip-tests")
        self.assertEqual(self.read(".claude/dev-orchestration/VERSION").strip(), self.plugin_version())
        self.assertIn("up to date", self.bootstrap("--check-version").stdout)

    def test_upgrade_refreshes_plugin_files_only(self) -> None:
        self.bootstrap("--skip-tests")
        old_files = {
            ".claude/hooks/scope_guard.py": "# old hook\n",
            ".claude/dev-orchestration/references/roles.md": "old roles\n",
            ".claude/dev-orchestration/VERSION": "0.0.1\n",
        }
        project_files = {
            ".claude/hooks/quality.json": '{"on_write": [], "on_stop": [], "suites": {"lint": [["x"]]}}\n',
            ".claude/agents/reviewer.md": "my adapted reviewer\n",
            "CLAUDE.md": "my product\n",
        }
        for rel_path, content in {**old_files, **project_files}.items():
            (self.target / rel_path).write_text(content, encoding="utf-8")
        self.assertIn("upgrade available", self.bootstrap("--check-version").stdout)
        result = self.bootstrap("--upgrade")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("hook tests: all green", result.stdout)
        for rel_path, content in old_files.items():
            self.assertNotEqual(self.read(rel_path), content, rel_path)
        for rel_path, content in project_files.items():
            self.assertEqual(self.read(rel_path), content, rel_path)
        self.assertIn("up to date", self.bootstrap("--check-version").stdout)


if __name__ == "__main__":
    unittest.main()
