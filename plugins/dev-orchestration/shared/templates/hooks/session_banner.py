#!/usr/bin/env python3
"""SessionStart hook: tells the orchestrator that the hooks are really active.

It adds one line to Claude's context at the start of every session:
    [dev-orchestration] hooks active (kit 0.7.0, Python 3.12.1 at C:\\...\\python.exe)
The skills check for that line at step 0. If it is missing, the hooks are not running —
Claude Code not restarted since they were wired, folder not trusted, or the recorded Python
no longer works — and no agent may be launched. This hook is declared in the same settings
file and run by the same interpreter as the guards, so its line proves they are loaded too.
It writes nothing and never blocks.
"""

from __future__ import annotations

import contextlib
import json
import sys

import registry as reg

MARKER = "[dev-orchestration] hooks active"
VERSION_FILE = ".claude/dev-orchestration/VERSION"


def banner() -> str:
    version_path = reg.project_dir() / VERSION_FILE
    version = version_path.read_text(encoding="utf-8").strip() if version_path.exists() else "unknown"
    python = sys.version.split()[0]
    return f"{MARKER} (kit {version}, Python {python} at {sys.executable})"


def main() -> int:
    with contextlib.suppress(ValueError):
        reg.read_event()  # consume the input; its content is not needed
    output = {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": banner()}}
    print(json.dumps(output))
    return 0


if __name__ == "__main__":
    sys.exit(main())
