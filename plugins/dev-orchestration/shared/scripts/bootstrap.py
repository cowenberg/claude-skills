#!/usr/bin/env python3
"""Install the dev-orchestration organization in a project (Procedure A of /full-team and /small-team).

Usage (run it with the Python 3.10+ that works on this machine: python, py -3 or python3):
  python bootstrap.py PROJECT_DIR [--team full|small] [--backend NAME ...] [--frontend SURFACE ...]
                      [--stack [COMPONENT=]PRESET ...] [--lint python|typescript|kotlin|swift|go|dart ...]
                      [--git-init] [--force] [--skip-tests]
  python bootstrap.py PROJECT_DIR --check-version   compare the project's kit with this plugin
  python bootstrap.py PROJECT_DIR --upgrade         bring an installed project up to this plugin version

What it does, without ever overwriting an existing file (unless --force):
- copies the agent definitions for the chosen team, CLAUDE.md, the spec index, the task
  registry, review/decision templates' folders, the hooks and their tests, the CI workflow,
  the performance budgets and the chosen lint configs;
- wires the hooks for this machine with .claude/hooks/ensure_hooks.py, run by the same
  interpreter as this script: they go to .claude/settings.local.json (never committed) with
  that interpreter's absolute path; .claude/settings.json only gets shared permissions;
- copies the references and report templates the agents read into .claude/dev-orchestration/
  (the "kit"), so the project never depends on the installed plugin version, and records
  the plugin version in .claude/dev-orchestration/VERSION;
- merges .gitignore, fills {{KIT_DIR}}, renders the registry view;
- runs the hook tests in the project.
With --stack (see presets.py: python, node-ts, java-spring, vue, react, flutter), each component
gets its lint config in its folder, its checks and suites in quality.json (run in that folder),
its CI setup steps, its .gitignore lines and, in a full team, its own backend or frontend agent.
Other {{PLACEHOLDERS}} are listed at the end: the orchestrator fills them with the user.

--upgrade refreshes what the plugin owns — the kit, the hook scripts and their tests — writes the
new VERSION, re-wires the hooks and runs their tests. It never touches what the project owns:
agent definitions, CLAUDE.md, spec, registry, quality.json, CI, lint configs.
Exit code 0 = installed and hook tests green; 1 = something needs attention (see the report).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

import presets

SOURCE_DIR = Path(__file__).resolve().parent.parent
TEMPLATES = SOURCE_DIR / "templates"
KIT_DIR = ".claude/dev-orchestration"
VERSION_FILE = f"{KIT_DIR}/VERSION"
PROJECT_OWNED_HOOK_FILES = frozenset({"quality.json"})  # adapted to the stack: never refreshed
KIT_FILES = (
    "references/roles.md",
    "references/workflow.md",
    "references/conflicts-and-enforcement.md",
    "references/clean-code.md",
    "references/testing.md",
    "references/performance.md",
    "references/colors.md",
    "references/design.md",
    "references/documentation.md",
    "templates/task-brief.md",
    "templates/question.md",
    "templates/code-review.md",
    "templates/spec-review.md",
    "templates/usability-review.md",
    "templates/decision.md",
    "templates/release.md",
    "templates/spec/domain.md",
    "templates/agents/spec-critic.md",
)
MINIMUM_PYTHON = (3, 10)
HOOK_FILES = (
    "registry.py",
    "ensure_hooks.py",
    "hooks.json",
    "scope_guard.py",
    "bash_guard.py",
    "post_write_check.py",
    "post_bash_scope.py",
    "subagent_stop_gate.py",
    "session_banner.py",
    "registry_tool.py",
    "run_suite.py",
    "check_budgets.py",
    "spec_coverage.py",
    "quality.json",
    "tests/test_hooks.py",
)
LINT_FILES = {
    "python": ("lint/ruff.toml", "ruff.toml"),
    "typescript": ("lint/eslint.config.mjs", "eslint.config.mjs"),
    "kotlin": ("lint/detekt.yml", "config/detekt.yml"),
    "swift": ("lint/.swiftlint.yml", ".swiftlint.yml"),
    "go": ("lint/.golangci.yml", ".golangci.yml"),
    "dart": ("lint/analysis_options.yaml", "analysis_options.yaml"),
}
KEPT_FOLDERS = ("docs/decisions", "docs/reviews/spec", "docs/reviews/code", "docs/ux", "docs/releases", "spikes")
PLACEHOLDER = re.compile(r"\{\{[A-Za-z_ ]+\}\}")


@dataclass(frozen=True)
class Copy:
    """One file to install: source under shared/, destination in the project, text replacements."""

    source: str
    destination: str
    replacements: tuple[tuple[str, str], ...] = ()
    refreshable: bool = False  # overwritten by --update-kit


@dataclass
class Report:
    created: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Install:
    """Everything an installation step needs."""

    target: Path
    options: argparse.Namespace
    report: Report


# ---------- plan ----------


def agent(name: str, replacements: tuple[tuple[str, str], ...] = ()) -> Copy:
    return Copy(f"templates/agents/{name}.md", f".claude/agents/{name}.md", replacements)


def component_agent(part: presets.Component) -> Copy:
    label, where = part.preset["label"], presets.where(part)
    if part.preset["kind"] == "frontend":
        replacements = (("{{SURFACE}}", part.name), ("{{FRONTEND_PATHS}}", where), ("{{FRONTEND_STACK}}", label))
        return Copy("templates/agents/frontend.md", f".claude/agents/frontend-{part.name}.md", replacements)
    name = f"backend-{part.name}"
    replacements = (
        ("name: backend", f"name: {name}"),
        ("{{BACKEND_MODULES}}", f"the {part.name} component"),
        ("{{BACKEND_PATHS}}", where),
        ("{{BACKEND_STACK}}", label),
    )
    return Copy("templates/agents/backend.md", f".claude/agents/{name}.md", replacements)


def agent_copies(options: argparse.Namespace) -> list[Copy]:
    if options.team == "small":
        developer = agent("developer", (("{{STACK}}", presets.stack_summary(options.components)),))
        return [agent("bdd"), agent("reviewer"), developer if options.components else agent("developer")]
    copies = [agent(name) for name in ("spec-critic", "bdd", "reviewer")]
    if options.components and not (options.backend or options.frontend):
        return copies + [component_agent(part) for part in options.components]
    for name in options.backend or ["backend"]:
        renamed = (("name: backend", f"name: {name}"),)
        copies.append(Copy("templates/agents/backend.md", f".claude/agents/{name}.md", renamed))
    for surface in options.frontend or []:
        destination = f".claude/agents/frontend-{surface}.md"
        copies.append(Copy("templates/agents/frontend.md", destination, (("{{SURFACE}}", surface),)))
    return copies


def plan(options: argparse.Namespace) -> list[Copy]:
    copies = agent_copies(options)
    copies += [
        Copy("templates/CLAUDE.md", "CLAUDE.md"),
        Copy("templates/spec/README.md", "docs/spec/README.md"),
        Copy("templates/ci/ci.yml", ".github/workflows/ci.yml", ci_replacements(options)),
        Copy("templates/perf/budgets.json", "perf/budgets.json"),
    ]
    copies += [
        Copy(f"templates/hooks/{name}", f".claude/hooks/{name}", refreshable=name not in PROJECT_OWNED_HOOK_FILES)
        for name in HOOK_FILES
        if not (name == "quality.json" and options.components)  # generated from the presets instead
    ]
    copies += [Copy(source, destination) for source, destination in lint_copies(options)]
    copies += [Copy(source, f"{KIT_DIR}/{source}", refreshable=True) for source in KIT_FILES]
    return copies


def lint_copies(options: argparse.Namespace) -> list[tuple[str, str]]:
    explicit = [(f"templates/{LINT_FILES[stack][0]}", LINT_FILES[stack][1]) for stack in options.lint or []]
    return explicit + presets.lint_copies(options.components)


def ci_replacements(options: argparse.Namespace) -> tuple[tuple[str, str], ...]:
    steps = presets.ci_steps(options.components)
    return ((presets.CI_MARKER, f"{presets.CI_MARKER}\n{steps}"),) if steps else ()


def quality_content(options: argparse.Namespace) -> str:
    template = json.loads((TEMPLATES / "hooks/quality.json").read_text(encoding="utf-8"))
    return json.dumps(presets.quality_config(template, options.components), indent=2, ensure_ascii=False) + "\n"


# ---------- writing ----------


def common_replacements(install: Install) -> tuple[tuple[str, str], ...]:
    return (("{{KIT_DIR}}", KIT_DIR),)


def write_new(install: Install, copy: Copy, content: str) -> None:
    path = install.target / copy.destination
    overwrite = install.options.force or (copy.refreshable and install.options.upgrade)
    if path.exists() and not overwrite:
        install.report.skipped.append(copy.destination)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")
    install.report.created.append(copy.destination)


def plugin_version() -> str:
    manifest = SOURCE_DIR.parent / ".claude-plugin" / "plugin.json"
    return json.loads(manifest.read_text(encoding="utf-8"))["version"] if manifest.exists() else "unknown"


def project_version(target: Path) -> str | None:
    path = target / VERSION_FILE
    return path.read_text(encoding="utf-8").strip() if path.exists() else None


def version_status(target: Path) -> str:
    installed, current = project_version(target), plugin_version()
    if installed is None:
        return f"no version recorded in {VERSION_FILE}: run --upgrade to bring the project to {current}"
    if installed == current:
        return f"up to date ({current})"
    return f"project kit {installed}, plugin {current}: upgrade available (run --upgrade)"


def install_copy(install: Install, copy: Copy) -> None:
    content = (SOURCE_DIR / copy.source).read_text(encoding="utf-8")
    for old, new in copy.replacements + common_replacements(install):
        content = content.replace(old, new)
    write_new(install, copy, content)


def registry_content(options: argparse.Namespace) -> str:
    registry = json.loads((TEMPLATES / "assignments.json").read_text(encoding="utf-8"))
    policy = registry.setdefault("policy", {})
    policy["team"] = options.team
    if options.team == "small":
        policy["readonly_agents"] = ["reviewer"]
        policy["role_write_roots"] = {"reviewer": ["docs/reviews/code/**", "docs/reviews/spec/**"]}
    return json.dumps(registry, indent=2, ensure_ascii=False) + "\n"


def merge_settings(existing: dict, ours: dict) -> dict:
    """Add our shared permissions to an existing .claude/settings.json; keep everything else."""
    existing.setdefault("$schema", ours["$schema"])
    deny = existing.setdefault("permissions", {}).setdefault("deny", [])
    deny.extend(rule for rule in ours["permissions"]["deny"] if rule not in deny)
    return existing


def install_settings(install: Install) -> None:
    path = install.target / ".claude/settings.json"
    ours = json.loads((TEMPLATES / "hooks/settings.json").read_text(encoding="utf-8"))
    if path.exists():
        merged = merge_settings(json.loads(path.read_text(encoding="utf-8")), ours)
        install.report.notes.append(".claude/settings.json existed: shared permissions merged into it")
    else:
        merged = ours
        install.report.created.append(".claude/settings.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(merged, indent=2) + "\n", encoding="utf-8", newline="\n")


def wire_hooks(install: Install) -> None:
    wired = run_in_project(install, ".claude/hooks/ensure_hooks.py")
    if wired.returncode != 0:
        install.report.problems.append(f"hook wiring failed: {wired.stderr.strip()}")
        return
    install.report.notes.append(wired.stdout.strip())


def install_gitignore(install: Install) -> None:
    path = install.target / ".gitignore"
    current = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    template = (TEMPLATES / "gitignore").read_text(encoding="utf-8").splitlines()
    template += presets.gitignore_lines(install.options.components)
    missing = [line for line in template if line and not line.startswith("#") and line not in current]
    if not missing:
        return
    header = ["", "# dev-orchestration"] if current else []
    path.write_text("\n".join([*current, *header, *missing]) + "\n", encoding="utf-8", newline="\n")
    install.report.created.append(".gitignore (merged)" if current else ".gitignore")


def install_folders(install: Install) -> None:
    for folder in KEPT_FOLDERS:
        keep = install.target / folder / ".gitkeep"
        if not any(keep.parent.glob("*")):
            keep.parent.mkdir(parents=True, exist_ok=True)
            keep.write_text("", encoding="utf-8")
            install.report.created.append(f"{folder}/")


# ---------- checks ----------


def run_in_project(install: Install, *args: str) -> subprocess.CompletedProcess:
    env = dict(os.environ, CLAUDE_PROJECT_DIR=str(install.target))
    return subprocess.run(
        [sys.executable, *args], cwd=install.target, env=env, capture_output=True, text=True, check=False
    )


def ensure_git(install: Install) -> bool:
    inside = subprocess.run(["git", "-C", str(install.target), "rev-parse"], capture_output=True, check=False)
    if inside.returncode == 0:
        return True
    if not install.options.git_init:
        install.report.problems.append("not a git repository: run with --git-init, or `git init -b main` first")
        return False
    subprocess.run(["git", "init", "-q", "-b", "main", str(install.target)], check=True)
    install.report.notes.append("git repository initialized on branch main")
    return True


def finish(install: Install) -> None:
    render = run_in_project(install, ".claude/hooks/registry_tool.py", "render")
    if render.returncode != 0:
        install.report.problems.append(f"registry render failed: {render.stderr.strip()}")
    if install.options.skip_tests:
        install.report.notes.append("hook tests skipped (--skip-tests)")
        return
    tests = run_in_project(install, "-m", "unittest", "discover", "-s", ".claude/hooks/tests")
    if tests.returncode != 0:
        install.report.problems.append(f"hook tests failed:\n{tests.stderr[-3000:]}")
        return
    install.report.notes.append("hook tests: all green")


def remaining_placeholders(install: Install) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    for destination in (d for d in install.report.created if not d.startswith(KIT_DIR)):  # kit templates stay generic
        path = install.target / destination
        if path.is_file() and path.suffix in {".md", ".json", ".yml", ".yaml"}:
            names = sorted(set(PLACEHOLDER.findall(path.read_text(encoding="utf-8"))))
            if names:
                found[destination] = names
    return found


def print_report(install: Install) -> None:
    report = install.report
    print(f"[bootstrap] project: {install.target}")
    print(f"[bootstrap] plugin version {plugin_version()}; team: {install.options.team}")
    print(f"[bootstrap] hook interpreter: {sys.executable}")
    print(f"[bootstrap] created ({len(report.created)}): " + ", ".join(report.created))
    if report.skipped:
        print(f"[bootstrap] kept existing ({len(report.skipped)}): " + ", ".join(report.skipped))
    for note in report.notes:
        print(f"[bootstrap] {note}")
    for destination, names in remaining_placeholders(install).items():
        print(f"[bootstrap] to fill in {destination}: {' '.join(names)}")
    for problem in report.problems:
        print(f"[bootstrap] PROBLEM: {problem}", file=sys.stderr)


# ---------- main ----------


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("target", type=Path)
    parser.add_argument("--team", choices=("full", "small"), default="full")
    parser.add_argument("--backend", action="append", help="backend agent name (full team; default: backend)")
    parser.add_argument("--frontend", action="append", help="frontend surface, e.g. web or mobile (full team)")
    parser.add_argument("--stack", action="append", help="component stack, e.g. web=vue or api=java-spring")
    parser.add_argument("--lint", action="append", choices=sorted(LINT_FILES))
    parser.add_argument("--git-init", action="store_true", help="initialize a git repository if needed")
    parser.add_argument("--force", action="store_true", help="overwrite existing files")
    parser.add_argument("--upgrade", action="store_true", help="refresh the kit and hook scripts to this version")
    parser.add_argument("--check-version", action="store_true", help="only compare versions, change nothing")
    parser.add_argument("--skip-tests", action="store_true")
    return parser.parse_args(argv)


def install_all(install: Install) -> None:
    for copy in plan(install.options):
        install_copy(install, copy)
    if install.options.components:
        quality = Copy("templates/hooks/quality.json", ".claude/hooks/quality.json")
        write_new(install, quality, quality_content(install.options))
        install.report.notes += presets.notes(install.options.components)
    registry = Copy("templates/assignments.json", "docs/agents/assignments.json")
    write_new(install, registry, registry_content(install.options))
    install_settings(install)
    wire_hooks(install)
    install_gitignore(install)
    install_folders(install)
    write_new(install, Copy("", VERSION_FILE, refreshable=True), plugin_version() + "\n")
    if install.options.upgrade:
        install.report.notes.append(
            "upgrade: kit and hook scripts refreshed; agent definitions, CLAUDE.md, spec, registry, "
            "quality.json, CI and lint configs were not changed: compare them with the new templates "
            "when the plugin's release notes mention them"
        )
    finish(install)


def main(argv: list[str]) -> int:
    options = parse_args(argv)
    if sys.version_info < MINIMUM_PYTHON:
        print("[bootstrap] Python 3.10+ is needed: run this script with python, py -3 or python3", file=sys.stderr)
        return 1
    try:
        options.components = presets.components(options.stack or [])
    except ValueError as error:
        print(f"[bootstrap] {error}", file=sys.stderr)
        return 2
    if options.check_version:
        print(f"[bootstrap] {version_status(options.target.resolve())}")
        return 0
    options.target.mkdir(parents=True, exist_ok=True)
    install = Install(options.target.resolve(), options, Report())
    if ensure_git(install):
        install_all(install)
    print_report(install)
    return 1 if install.report.problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
