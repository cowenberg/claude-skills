# dev-orchestration

> **Work in progress (0.x).** The hooks are unit-tested and verified end to end in real Claude Code (smoke test: subagents in worktrees, write blocking, post-shell checks), but the organization has not yet been used on a real project. Expect changes before 1.0.

Claude Code plugin: organizes any software project, on any stack, as a **team of specialized subagents coordinated by the main session** (the orchestrator), with common quality rules enforced by hooks and CI.

## What it sets up

One command installs it in a project (`scripts/bootstrap.py`), with a **full** team or a **compact** one (developer, bdd, reviewer) for small projects.

- **Roles** (`.claude/agents/`): spec-critic, bdd, reviewer, one or more frontend agents (per surface) and backend agents (per module). Each agent writes only in the paths of its current task.
- **Orchestrator** (the main session): talks to you in your language, writes the spec with you, plans, assigns tasks with a model chosen per task, integrates one branch at a time, and delivers a test version at each step.
- **Three circuits**: full (spec → spec review → scenarios and contract → implementation → review → integration), light and express, chosen by size and risk.
- **Task registry** (`docs/agents/assignments.json`), edited only through commands (`add`, `start`, `status`): who works on what, on which branch, with which write paths; overlapping tasks are refused.
- **Enforcement hooks** (Python, standard library only, with tests):
  - `scope_guard.py` blocks any write outside the current task's paths, in the orchestrator's files, or in scenarios for non-bdd agents;
  - `bash_guard.py` asks before destructive git commands in the main session, forbids push and history rewrites to subagents, and keeps read-only agents read-only;
  - `post_write_check.py` runs lint and fast tests on each written file and feeds failures back to the agent;
  - `post_bash_scope.py` catches files changed through the shell outside the task's scope and has the agent undo them.
- **Reviewer memory**: the reviewer keeps a project memory of recurring problems, which feeds continuous improvement.
- **Quality rules**: Clean Code with at most 3 parameters and 3 nesting levels (lint configs for Python, JS/TS, Kotlin, Swift, Go, Dart), BDD in two stages, differential tests of "never observable" invariants, concurrency tests, measured performance budgets.
- **CI** (GitHub Actions): task scope check against the base branch's registry, hook tests, lint, unit, acceptance, differential and performance suites.
- **Documentation**: short `CLAUDE.md`, spec split by domain, decisions, review reports, usability reviews, test version notes.

Everything the skill writes in a project is in English; the orchestrator speaks to you in your language.

## Install

**Claude Code**

```
/plugin marketplace add cowenberg/claude-skills
/plugin install dev-orchestration@claude-skills
```

Then start a project ("new project: …") or, in a project that already uses it, simply make a request.

**claude.ai / Claude desktop**: zip the [`skills/dev-orchestration`](skills/dev-orchestration) folder and upload it under *Settings → Capabilities → Skills*. The hooks and subagents only work in Claude Code.

## Requirements

- Claude Code with subagents, `isolation: worktree` and hooks (a recent version for `"onFailure": "block"` in hook settings).
- Python 3.10+ for the hooks, git.

## License

MIT, see [LICENSE](../../LICENSE).
