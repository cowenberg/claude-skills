"""Static checks of the plugin's skills (invocation rules and links).

Run from the shared folder: python -m unittest discover -s scripts/tests
The live counterpart, in real Claude Code, is scripts/invocation_test.py.
"""

from __future__ import annotations

import re
import subprocess
import sys
import unittest
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parents[3]
SKILLS_DIR = PLUGIN_ROOT / "skills"
EXPECTED_SKILLS = {"full-team", "small-team"}
DESCRIPTION_LIMIT = 1536
PLUGIN_LINK = re.compile(r"\$\{CLAUDE_PLUGIN_ROOT\}/([^)`\"\s#]+)(?:#([a-z0-9-]+))?")


def frontmatter(text: str) -> dict[str, str]:
    block = text.split("---", 2)[1]
    pairs = (line.split(":", 1) for line in block.strip().splitlines() if ":" in line)
    return {key.strip(): value.strip().strip('"') for key, value in pairs}


def anchors(markdown: str) -> set[str]:
    headings = re.findall(r"^#+\s+(.+)$", markdown, flags=re.MULTILINE)
    return {re.sub(r"[^a-z0-9 -]", "", heading.lower()).strip().replace(" ", "-") for heading in headings}


class SkillFilesTest(unittest.TestCase):
    def skills(self) -> dict[str, str]:
        return {path.parent.name: path.read_text(encoding="utf-8") for path in SKILLS_DIR.glob("*/SKILL.md")}

    def test_exactly_the_two_commands(self) -> None:
        self.assertEqual(set(self.skills()), EXPECTED_SKILLS)

    def test_manual_invocation_only(self) -> None:
        for name, text in self.skills().items():
            meta = frontmatter(text)
            self.assertEqual(meta.get("name"), name)
            self.assertEqual(meta.get("disable-model-invocation"), "true", name)
            self.assertLessEqual(len(meta.get("description", "")), DESCRIPTION_LIMIT, name)
            self.assertIn(f"/{name}", meta.get("description", ""), name)

    def test_each_skill_installs_its_own_team(self) -> None:
        team = {"full-team": "--team full", "small-team": "--team small"}
        for name, text in self.skills().items():
            self.assertIn(team[name], text, name)
            self.assertIn("$ARGUMENTS", text, name)

    def test_plugin_links_resolve(self) -> None:
        for name, text in self.skills().items():
            for rel_path, anchor in PLUGIN_LINK.findall(text):
                target = PLUGIN_ROOT / rel_path
                self.assertTrue(target.exists(), f"{name}: {rel_path}")
                if anchor:
                    self.assertIn(anchor, anchors(target.read_text(encoding="utf-8")), f"{name}: {rel_path}#{anchor}")

    def test_windows_only_notice_and_boundary(self) -> None:
        for name, text in self.skills().items():
            self.assertIn("Windows only", text, name)
            self.assertIn("Project boundary", text, name)
            self.assertIn("ensure_hooks.py", text, name)
            self.assertIn("[dev-orchestration] hooks active", text, name)
            self.assertIn("Unclear points go to the user", text, name)
            self.assertIn("registry_tool.py questions", text, name)

    def test_generated_from_the_common_source(self) -> None:
        build = PLUGIN_ROOT / "shared" / "scripts" / "build_skills.py"
        result = subprocess.run([sys.executable, str(build), "--check"], capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, "run shared/scripts/build_skills.py: " + result.stderr)
        for text in self.skills().values():
            self.assertNotIn("<<", text)

    def test_skills_stay_short(self) -> None:
        for name, text in self.skills().items():
            self.assertLess(text.count("\n"), 100, name)


if __name__ == "__main__":
    unittest.main()
