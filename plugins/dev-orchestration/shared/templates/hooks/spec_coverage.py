#!/usr/bin/env python3
"""Check that every rule and invariant of the spec is covered by at least one scenario.

Usage: python .claude/hooks/spec_coverage.py [--report]

Rules:      docs/spec/<domain>.md, lines like "- **R3** — …"  → expected tag @spec-<domain>-R3
Invariants: docs/spec/README.md, table rows like "| INV-2 | …" → expected tag @inv-2
Tags are read from the Gherkin files under features/ (on any tag line).

Fails (exit 1) when a rule or invariant has no scenario, or when a scenario tags a rule or
invariant that does not exist (renamed or deleted in the spec). --report also lists what is
covered. Run in the "coverage" suite (locally, after integration, in CI).
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

import registry as reg

SPEC_DIR = "docs/spec"
FEATURES_DIR = "features"
RULE = re.compile(r"^\s*[-*]\s+\*\*R(\d+)\*\*", re.MULTILINE)
INVARIANT = re.compile(r"^\|\s*INV-(\d+)\s*\|", re.MULTILINE)
TAG = re.compile(r"@(spec-[a-z0-9-]+-R\d+|inv-\d+)\b", re.IGNORECASE)


@dataclass
class Coverage:
    expected: set[str] = field(default_factory=set)
    tagged: dict[str, list[str]] = field(default_factory=dict)

    def missing(self) -> list[str]:
        return sorted(self.expected - set(self.tagged))

    def unknown(self) -> list[str]:
        return sorted(set(self.tagged) - self.expected)


def expected_tags(root: Path) -> set[str]:
    spec = root / SPEC_DIR
    tags = set()
    for path in sorted(spec.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        if path.name.lower() == "readme.md":
            tags |= {f"inv-{number}" for number in INVARIANT.findall(text)}
        else:
            tags |= {f"spec-{path.stem.lower()}-R{number}" for number in RULE.findall(text)}
    return tags


def scenario_tags(root: Path) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    for path in sorted((root / FEATURES_DIR).rglob("*.feature")):
        rel = path.relative_to(root).as_posix()
        for tag in TAG.findall(path.read_text(encoding="utf-8")):
            normalized = tag.lower() if tag.lower().startswith("inv-") else normalize_rule(tag)
            found.setdefault(normalized, []).append(rel)
    return found


def normalize_rule(tag: str) -> str:
    domain, number = re.fullmatch(r"(spec-[a-z0-9-]+)-r(\d+)", tag, re.IGNORECASE).groups()
    return f"{domain.lower()}-R{number}"


def measure(root: Path) -> Coverage:
    return Coverage(expected_tags(root), scenario_tags(root))


def main(argv: list[str]) -> int:
    coverage = measure(reg.project_dir())
    if "--report" in argv:
        for tag in sorted(coverage.tagged):
            print(f"[coverage] @{tag}: {', '.join(sorted(set(coverage.tagged[tag])))}")
    for tag in coverage.missing():
        print(f"[coverage] MISSING no scenario tagged @{tag}", file=sys.stderr)
    for tag in coverage.unknown():
        files = ", ".join(sorted(set(coverage.tagged[tag])))
        print(f"[coverage] UNKNOWN @{tag} in {files}: no such rule or invariant in the spec", file=sys.stderr)
    covered = len(coverage.expected) - len(coverage.missing())
    print(f"[coverage] {covered}/{len(coverage.expected)} rules and invariants covered by scenarios")
    return 1 if coverage.missing() or coverage.unknown() else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
