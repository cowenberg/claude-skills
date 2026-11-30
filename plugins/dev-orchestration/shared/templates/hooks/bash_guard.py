#!/usr/bin/env python3
"""PreToolUse hook for Bash and PowerShell.

- History-destroying git commands (force push, reset --hard, clean -f,
  filter-branch, remote branch deletion): the main session is asked for
  confirmation; subagents are blocked.
- Commands that change things outside the project (global installs, user or system
  configuration, environment variables, registry, package managers): the main session is
  asked for confirmation; subagents are blocked. Development stays inside the project.
- Subagents never push: the orchestrator integrates.
- Read-only agents (reviewer, spec-critic) may only run commands from the
  policy's readonly_bash_allow list, without redirection or substitution.

Exit 0 allows (or prints a JSON "ask" decision). Exit 2 blocks; stderr is
shown to the agent.
"""

from __future__ import annotations

import json
import re
import sys

import registry as reg

DESTRUCTIVE_PATTERNS = (
    (r"\bgit\s+push\b.*(\s--force\b|\s--force-with-lease\b|\s-f\b|\s\+\S)", "force push rewrites shared history"),
    (r"\bgit\s+push\b.*\s(--delete\b|-d\b|:\S)", "deletes a remote branch"),
    (r"\bgit\s+(filter-branch|filter-repo)\b", "rewrites history"),
    (r"\bgit\s+reset\b.*\s--hard\b", "discards commits and uncommitted work"),
    (r"\bgit\s+clean\s+-\w*f", "deletes untracked files"),
)
OUTSIDE_PROJECT_PATTERNS = (
    (r"\bnpm\s+(install|i|add|uninstall|update|link)\b.*\s(-g|--global)\b", "global npm package"),
    (r"\b(pnpm|yarn)\s+(global\b|add\b.*\s(-g|--global)\b)", "global package"),
    (r"\bpip3?\s+install\b.*\s--user\b", "pip install --user writes in the user account"),
    (r"\b(pipx|uv\s+tool)\s+install\b", "installs a tool for the whole user account"),
    (r"\b(npm|pip3?|yarn|pnpm)\s+config\s+set\b", "changes tool configuration for the user account"),
    (r"\bgit\s+config\s+.*(--global|--system)\b", "changes git configuration outside the project"),
    (r"\bsetx\b|SetEnvironmentVariable", "changes persistent environment variables"),
    (r"\b(winget|choco|scoop)\s+(install|upgrade|uninstall)\b", "installs software on the machine"),
    (r"\b(brew|apt|apt-get|dnf|yum|pacman|snap)\s+(install|upgrade|remove)\b|\bsudo\b", "changes the system"),
    (r"\b(Set|New|Remove)-ItemProperty\b.*\bHK(CU|LM)|\breg\s+(add|delete)\b", "changes the Windows registry"),
)
AGENT_ONLY_PATTERNS = ((r"\bgit\s+push\b", "only the orchestrator pushes; commit on your task branch and report"),)
SEGMENT_SEPARATORS = re.compile(r"&&|\|\||;|\||\n")


def first_match(command: str, patterns) -> str | None:
    return next((reason for pattern, reason in patterns if re.search(pattern, command)), None)


def readonly_violation(command: str, allowed: list[str]) -> str | None:
    if re.search(r"`|\$\(", command):
        return "command substitution is not allowed for read-only agents"
    if ">" in command.replace("2>&1", ""):
        return "output redirection is not allowed for read-only agents"
    for segment in (s.strip() for s in SEGMENT_SEPARATORS.split(command)):
        if segment and not any(segment == p or segment.startswith(p + " ") for p in allowed):
            return f"'{segment}' is not in the read-only allow list (policy.readonly_bash_allow)"
    return None


def ask(reason: str) -> int:
    output = {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "ask",
            "permissionDecisionReason": f"{reason}: needs the user's explicit approval.",
        }
    }
    print(json.dumps(output))
    return 0


def block(agent: str, reason: str) -> int:
    print(f"[bash-guard] Command blocked for agent '{agent}': {reason}. Report to the orchestrator.", file=sys.stderr)
    return 2


def evaluate_agent(command: str, agent: str, policy: dict) -> int:
    reason = (
        first_match(command, DESTRUCTIVE_PATTERNS)
        or first_match(command, OUTSIDE_PROJECT_PATTERNS)
        or first_match(command, AGENT_ONLY_PATTERNS)
    )
    if reason is None and agent in policy["readonly_agents"]:
        reason = readonly_violation(command, policy["readonly_bash_allow"])
    return block(agent, reason) if reason else 0


def main() -> int:
    try:
        event = json.load(sys.stdin)
    except json.JSONDecodeError as error:
        print(f"[bash-guard] invalid hook input: {error}", file=sys.stderr)
        return 2
    command = (event.get("tool_input") or {}).get("command") or ""
    agent = event.get("agent_type") or None
    if agent is None:
        destructive = first_match(command, DESTRUCTIVE_PATTERNS)
        outside = first_match(command, OUTSIDE_PROJECT_PATTERNS)
        if destructive:
            return ask(f"Irreversible git action ({destructive})")
        return ask(f"Change outside the project ({outside})") if outside else 0
    try:
        registry = reg.load_registry(reg.project_dir())
    except reg.RegistryError:
        registry = None
    return evaluate_agent(command, agent, reg.policy_of(registry))


if __name__ == "__main__":
    sys.exit(main())
