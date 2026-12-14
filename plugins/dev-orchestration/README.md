# dev-orchestration

> **Work in progress (0.x). Windows only for now:** tested on Windows with Claude Code 2.1.332; **not tested on Linux or macOS** (a CI workflow running the unit tests on the three systems is prepared but not active yet). The hooks are unit-tested and verified end to end in real Claude Code (subagents in worktrees, write blocking, post-shell checks, stop gate, project boundary), but the organization has not yet been used on a real project. Expect changes before 1.0.

Claude Code plugin: organizes any software project, on any stack, as a **team of specialized subagents coordinated by the main session** (the orchestrator), with common quality rules enforced by hooks and CI.

## Usage

The plugin never starts on its own. Type one of its two commands, followed by a project description or a request:

| Command | Team |
|---|---|
| `/full-team …` | orchestrator + spec-critic, bdd, reviewer, backend agents per module, frontend agents per surface |
| `/small-team …` | orchestrator + developer, bdd, reviewer (the reviewer also reviews the spec): same rules, much lower token cost, for small projects and tight deadlines |

In a new folder, the command sets the project up (one script installs everything); in a project that already uses it, it handles the request. Once typed, it stays active for the rest of the session. The namespaced forms `/dev-orchestration:full-team` and `/dev-orchestration:small-team` also work.

Setting a project up takes one command, with ready-made settings per component stack (`--stack api=java-spring --stack web=vue`; presets for Python, Node/TypeScript, Java/Spring, Vue, React and Flutter): lint with the Clean Code limits, checks, test suites, CI and one agent per component.

At the start of every session the orchestrator finds the Python that works on the machine (`python`, `py -3` or `python3`), wires the hooks for that machine, and checks that they are really active (a hook announces itself in the session's context; without it, no agent is launched). All development stays **inside the project folder**: nothing outside it is installed or modified, and the hooks enforce it.

Features are split into small, easy tasks with disjoint files, started in parallel waves (`registry_tool.py ready`).

## What it sets up

- **Roles** (`.claude/agents/`): spec-critic, bdd, reviewer, one or more frontend agents (per surface) and backend agents (per module). Each agent writes only in the paths of its current task.
- **Orchestrator** (the main session): talks to you in your language, writes the spec with you, plans, assigns tasks with a model chosen per task, integrates one branch at a time, and delivers a test version at each step.
- **Three circuits**: full (spec → spec review → scenarios and contract → implementation → review → integration), light and express, chosen by size and risk.
- **Task registry** (`docs/agents/assignments.json`), edited only through commands (`add`, `start`, `status`): who works on what, on which branch, with which write paths; overlapping tasks are refused.
- **Enforcement hooks** (Python, standard library only, with tests):
  - `scope_guard.py` blocks any write outside the current task's paths, in the orchestrator's files, or in scenarios for non-bdd agents;
  - `bash_guard.py` asks before destructive git commands in the main session, forbids push and history rewrites to subagents, and keeps read-only agents read-only;
  - `post_write_check.py` runs lint and fast tests on each written file and feeds failures back to the agent;
  - `post_bash_scope.py` catches files changed through the shell outside the task's scope and has the agent undo them;
  - `subagent_stop_gate.py` lets an agent hand back only when its task is really finished: committed, in scope, lint and unit tests green (or explicitly BLOCKED). It then moves the task to `in_review`, so the reviewer never spends a review on unfinished work. After 3 refusals the task is marked blocked for the orchestrator.
- **Unclear points go to you**: nobody guesses. An agent that meets an ambiguity or an undecided choice stops with its question (context, options, recommendation); the task is marked blocked; the orchestrator answers only from the written spec or a recorded decision, otherwise it asks you, records your answer and relaunches the agent.
- **Review loop**: the review verdict moves the reviewed task by itself (`changes_requested` or `approved`); only approved tasks are integrated.
- **Role discipline**: the orchestrator does not code features: writing outside its own files needs your approval.
- **Spec coverage**: a check fails when a spec rule or invariant has no scenario.
- **Cost tracking**: tokens and time per task, recorded when each agent stops (`registry_tool.py usage`).
- **Upgrades**: each project records the plugin version; when the plugin is newer, the skill proposes an upgrade that refreshes only the plugin's own files.
- **Reviewer memory**: the reviewer keeps a project memory of recurring problems, which feeds continuous improvement.
- **Interfaces**: Anthropic's frontend-design skill (installed automatically as a dependency) for a distinctive design plan you approve, Steve Krug's *Don't Make Me Think* and color-wheel harmony — one palette (monochromatic, analogous, complementary, split-complementary, triadic or tetradic) decided with you, 60-30-10 proportions, accent reserved for actions, WCAG contrast, colors through tokens only; checked in each usability review and by the reviewer.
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

Then type `/full-team` or `/small-team` followed by your project description or request.

The plugin relies on Claude Code (subagents, hooks, worktrees, `${CLAUDE_PLUGIN_ROOT}`): it is not meant for claude.ai skill uploads.

## Requirements

- Claude Code with subagents, `isolation: worktree` and hooks (a recent version for `"onFailure": "block"` in hook settings).
- Windows (Linux and macOS untested).
- Python 3.10+ (any of `python`, `py -3`, `python3`), git.
- The `frontend-design` plugin from Anthropic's official marketplace (`claude-plugins-official`): declared as a dependency, installed with this plugin.

## License

MIT, see [LICENSE](../../LICENSE).
