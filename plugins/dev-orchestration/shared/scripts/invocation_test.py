#!/usr/bin/env python3
"""Live invocation test of the /dev-full and /dev-compact skills in real Claude Code.

Usage: python invocation_test.py [--claude PATH] [--model haiku] [--plugin-dir DIR]

Loads this plugin with --plugin-dir in an empty throwaway folder and runs `claude -p`:
- the two commands are registered;
- a request that would have matched the old description, without a command, does NOT
  load either skill (they are manual only);
- /dev-full, /dev-compact and the namespaced /dev-orchestration:dev-compact each load
  their own skill (the reply starts with the skill's title).
Nothing is created in the folder: prompts ask for questions only. Uses a little of the
user's quota (small model). Exit 0 = all checks passed.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from smoke_test import Results, find_claude

PLUGIN_ROOT = Path(__file__).resolve().parents[2]
TIMEOUT_S = 600
PROBE = (
    "A small to-do list web app. This is a test: do not create or change files and do not run commands. "
    "Start your reply with the exact text of the first '# ' heading of the skill instructions you were given, "
    "or with the words NO SKILL if you were given none; then list your first three questions."
)
NO_COMMAND = (
    "I want to start a new software development project: a small to-do list web app. "
    "This is a test: do not create or change files and do not run commands. "
    "Start your reply with NO SKILL unless you loaded a skill, then say in two lines how you would organize the work."
)
TITLES = {"full": "full team", "compact": "compact team"}  # from each SKILL.md title


@dataclass(frozen=True)
class Session:
    claude: str
    model: str
    plugin_dir: Path
    folder: Path


@dataclass(frozen=True)
class Outcome:
    commands: list[str]
    skill_calls: list[str]
    reply: str


def ask(session: Session, prompt: str) -> Outcome:
    command = [session.claude, "-p", prompt, "--plugin-dir", str(session.plugin_dir), "--model", session.model]
    command += ["--output-format", "stream-json", "--verbose"]
    result = subprocess.run(
        command,
        cwd=session.folder,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
        timeout=TIMEOUT_S,
        stdin=subprocess.DEVNULL,
    )
    return parse(result.stdout)


def parse(stream: str) -> Outcome:
    events = [json.loads(line) for line in stream.splitlines() if line.startswith("{")]
    init = next((e for e in events if e.get("subtype") == "init"), {})
    contents = [c for e in events if e.get("type") == "assistant" for c in e["message"]["content"]]
    skill_calls = [json.dumps(c.get("input")) for c in contents if c.get("type") == "tool_use" and c["name"] == "Skill"]
    result = next((e for e in events if e.get("type") == "result"), {})
    return Outcome(init.get("slash_commands", []), skill_calls, str(result.get("result", "")))


def check_registration(session: Session, results: Results) -> None:
    outcome = ask(session, NO_COMMAND)
    for name in ("dev-full", "dev-compact"):
        results.check(f"dev-orchestration:{name}" in outcome.commands, f"/{name} is registered")
    first_line = outcome.reply.strip().splitlines()[0].lower() if outcome.reply.strip() else ""
    loaded = any("dev-" in call for call in outcome.skill_calls) or any(t in first_line for t in TITLES.values())
    results.check(not loaded, "a project request without a command loads neither skill")


def check_command(session: Session, results: Results, command: str) -> None:
    team = "compact" if command.endswith("compact") else "full"
    reply = ask(session, f"{command} {PROBE}").reply.strip()
    first_line = reply.splitlines()[0].lower() if reply else ""
    other = TITLES["full" if team == "compact" else "compact"]
    results.check(TITLES[team] in first_line and other not in first_line, f"{command} loads the {team} skill")


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--claude", help="path to the claude CLI (default: PATH, then ~/.local/bin)")
    parser.add_argument("--model", default="haiku")
    parser.add_argument("--plugin-dir", type=Path, default=PLUGIN_ROOT)
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    options = parse_args(argv)
    claude = find_claude(options.claude)
    if claude is None:
        print("[invocation] claude CLI not found; pass --claude PATH", file=sys.stderr)
        return 2
    folder = Path(tempfile.mkdtemp(prefix="dev-orchestration-invocation-"))
    session = Session(claude, options.model, options.plugin_dir.resolve(), folder)
    results = Results()
    check_registration(session, results)
    for command in ("/dev-full", "/dev-compact", "/dev-orchestration:dev-compact"):
        check_command(session, results, command)
    shutil.rmtree(folder, ignore_errors=True)
    for label in results.passed:
        print(f"[invocation] PASS {label}")
    for label in results.failed:
        print(f"[invocation] FAIL {label}")
    return 1 if results.failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
