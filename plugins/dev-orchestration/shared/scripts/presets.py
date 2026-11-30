"""Stack presets: ready-made settings for one component of a project.

A project is made of components, each in its own folder with its own stack, for example
an API in Java and a web app in Vue:  --stack api=java-spring --stack web=vue
A single component can live at the project root:  --stack python

Each preset (presets/<name>.json) gives, for its component: the lint configuration with the
Clean Code limits, the checks run on each write (lint) and when an agent stops (unit tests),
the lint and unit suites, the CI setup steps, extra .gitignore lines, the BDD tooling to use,
and setup notes. Paths and commands are relative to the component folder; this module
prefixes paths and sets "cwd" so that every command runs in its component folder.
"""

from __future__ import annotations

import copy
import json
from dataclasses import dataclass
from pathlib import Path

PRESETS_DIR = Path(__file__).resolve().parent.parent / "presets"
CI_MARKER = "# dev-orchestration: stack setup steps (filled by bootstrap --stack)"
CI_INDENT = " " * 6
COMPONENT_SUITES = ("lint", "unit")


@dataclass(frozen=True)
class Component:
    name: str
    folder: str  # "." for the project root
    preset: dict

    def path(self, relative: str) -> str:
        return relative if self.folder == "." else f"{self.folder}/{relative}"

    def text(self, template: str) -> str:
        return template.replace("{dir}", self.folder)


def available() -> list[str]:
    return sorted(path.stem for path in PRESETS_DIR.glob("*.json"))


def load(name: str) -> dict:
    path = PRESETS_DIR / f"{name}.json"
    if not path.is_file():
        raise ValueError(f"unknown stack preset '{name}' (available: {', '.join(available())})")
    return json.loads(path.read_text(encoding="utf-8"))


def parse(spec: str, alone: bool) -> Component:
    """'web=vue' → component web in web/; 'vue' alone → at the root; 'vue' among others → its default folder."""
    name, _, preset_name = spec.rpartition("=")
    preset = load(preset_name)
    if name:
        return Component(name, name, preset)
    default = preset["default_component"]
    return Component(default, "." if alone else default, preset)


def components(specs: list[str]) -> list[Component]:
    parsed = [parse(spec, len(specs) == 1) for spec in specs]
    folders = [component.folder for component in parsed]
    if len(set(folders)) != len(folders):
        raise ValueError(f"two components share a folder: {folders}; name them, e.g. api=python web=vue")
    return parsed


def localized(check: dict, component: Component) -> dict:
    result = copy.deepcopy(check)
    result["name"] = f"{check['name']} ({component.name})"
    result["paths"] = [component.path(pattern) for pattern in check.get("paths", [])]
    if component.folder != ".":
        result["cwd"] = component.folder
    return result


def suite_entry(command: list[str], component: Component) -> list[str] | dict:
    return command if component.folder == "." else {"cwd": component.folder, "command": command}


def quality_config(template: dict, parts: list[Component]) -> dict:
    """quality.json for these components: their checks and suites replace the template examples."""
    if not parts:
        return template
    config = copy.deepcopy(template)
    for key in ("on_write", "on_stop"):
        config[key] = [localized(check, part) for part in parts for check in part.preset.get(key, [])]
    for suite in COMPONENT_SUITES:
        entries = [suite_entry(cmd, part) for part in parts for cmd in part.preset["suites"].get(suite, [])]
        config["suites"][suite] = entries
    return config


def ci_steps(parts: list[Component]) -> str:
    steps = [part.text(step) for part in parts for step in part.preset.get("ci_setup", [])]
    unique = list(dict.fromkeys(steps))  # an identical step (same tool, same folder) appears once
    return "\n".join("\n".join(CI_INDENT + line for line in step.splitlines()) for step in unique)


def lint_copies(parts: list[Component]) -> list[tuple[str, str]]:
    return [(source, part.path(target)) for part in parts for source, target in part.preset["lint_files"].items()]


def gitignore_lines(parts: list[Component]) -> list[str]:
    return [part.path(line) for part in parts for line in part.preset.get("gitignore", [])]


def notes(parts: list[Component]) -> list[str]:
    lines = []
    for part in parts:
        lines.append(f"stack {part.name} ({where(part)}): {part.preset['label']}; BDD: {part.preset['bdd']}")
        lines.append(f"stack {part.name}: {part.text(part.preset['setup_notes'])}")
    return lines


def where(part: Component) -> str:
    return "the project root" if part.folder == "." else f"`{part.folder}/`"


def stack_summary(parts: list[Component]) -> str:
    return "; ".join(f"{part.preset['label']} in {where(part)}" for part in parts)
