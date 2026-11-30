# Conflicts and enforcement

## Contents
- [Principles](#principles)
- [The task registry](#the-task-registry)
- [Worktrees and branches](#worktrees-and-branches)
- [Hooks](#hooks)
- [How a hook knows who is writing](#how-a-hook-knows-who-is-writing)
- [Project boundary](#project-boundary)
- [What the hooks do not cover](#what-the-hooks-do-not-cover)
- [Continuous integration](#continuous-integration)
- [Installing and testing](#installing-and-testing)
- [Troubleshooting](#troubleshooting)

## Principles

- Two tasks in progress **never reserve the same paths.** The orchestrator refuses a task that overlaps a task in progress.
- Every agent working in parallel has **its own git worktree and its own branch** (`isolation: worktree` in its definition).
- Rules are applied by **hooks, not by trust**, and CI is the last line of defense before any merge into the main branch.

## The task registry

`docs/agents/assignments.json` (template: [../templates/assignments.json](../templates/assignments.json)) is owned by the orchestrator, who changes it **only through `registry_tool.py add / start / status`** (validated, overlap-checked, view re-rendered). `docs/agents/assignments.md` is generated from it; never edit either by hand.

Each task:

| Field | Meaning |
|---|---|
| `id` | short unique id (`T12`, `R12` for its review, `S3` for a spec review) |
| `title` | one line |
| `agent` | subagent `name` exactly as in `.claude/agents/` (the hooks compare it to `agent_type`) |
| `model`, `effort`, `model_rationale` | chosen model alias, effort, and why |
| `circuit` | `full`, `light` or `express` |
| `kind` | `spec-review`, `scenarios`, `contract`, `implementation`, `steps`, `differential`, `review`, `conformance`, `spike`, `tooling`, `docs` |
| `branch` | `task/<id>-<slug>`; omit for read-only tasks run in the main checkout (reviews) |
| `worktree` | optional: absolute path, or relative to the project root, when known |
| `write_paths` | glob patterns the task may write (syntax in `registry.py`) |
| `status` | `planned`, `in_progress`, `in_review`, `changes_requested`, `approved`, `blocked`, `done`, `cancelled` |
| `reviews` | for a review task: the id of the task it reviews (its verdict moves that task) |
| `usage` | recorded by the stop gate: tokens and seconds per agent run |
| `depends_on` | task ids |
| `spec`, `scenarios`, `reports` | links to the spec files, feature files and review reports |
| `notes` | free text |

- **Writing statuses** (the hook lets the agent write): `in_progress`, `changes_requested`.
- **Reserving statuses** (paths are taken, overlap refused): `in_progress`, `in_review`, `changes_requested`, `approved`, `blocked`.
- Overlap detection is conservative: two patterns overlap when one's literal prefix contains the other's (`src/**` overlaps `src/api/**`). Split paths more finely rather than ignoring a warning.

The `policy` object overrides defaults from `registry.py` (`DEFAULT_POLICY`):

| Key | Default |
|---|---|
| `main_branch` | `main` |
| `orchestrator_free_paths` | `docs/**`: also written by the main session without asking |
| `orchestrator_paths` | `*` (every root file), `.claude/**`, `.github/**`, `docs/agents/**`, `docs/spec/**`, `docs/decisions/**`, `docs/releases/**`, `perf/budgets.json` |
| `acceptance_paths` | `features/**`, `tests/acceptance/**`, `tests/differential/**` |
| `acceptance_agents` | `bdd` (add `bdd-<surface>` names if there are several) |
| `role_write_roots` | `reviewer` → `docs/reviews/code/**`; `spec-critic` → `docs/reviews/spec/**` |
| `readonly_agents` | `reviewer`, `spec-critic` |
| `agent_memory_paths` | `.claude/agent-memory/{agent}/**`, `.claude/agent-memory-local/{agent}/**`: always writable by that agent (subagent `memory`) |
| `team` | `full` or `small`, set by the bootstrap (small: the reviewer also writes `docs/reviews/spec/**`) |
| `readonly_bash_allow` | read-only git commands, `grep`, `head`, `tail`, `wc`, `sort`, `ls`, `cat`, `run_suite.py`, `registry_tool.py` |
| `model_tiers` | not used by the hooks; documents the tier → alias mapping |

## Worktrees and branches

- Implementation and bdd agents declare `isolation: worktree`: Claude Code creates a temporary worktree **branched from the default branch** (not from the session's HEAD). Hence: commit the registry, spec and frozen contract on the main branch before launching.
- The agent's first command: `git switch -c task/<id>-<slug>`. The hook matches the task by branch name, so writes before that switch are blocked with an explicit message.
- Worktrees with commits are kept; the orchestrator removes them after integration (`git worktree remove <path>`).
- Reviewer and spec-critic run in the main checkout without a worktree: they read branches with `git diff`/`git show` and write only their report.
- `$CLAUDE_PROJECT_DIR` stays at the main checkout inside worktrees, so every hook reads the **live registry of the main checkout**, never a stale copy in the worktree.

## Hooks

Defined in `.claude/hooks/hooks.json`, wired per machine into `.claude/settings.local.json` by `ensure_hooks.py` (see *Python interpreter* below); settings hooks also run inside subagents. Scripts in `.claude/hooks/`, Python 3.10+ standard library only.

| Event / matcher | Script | Behavior |
|---|---|---|
| `SessionStart` | `session_banner.py` | Adds `[dev-orchestration] hooks active (kit …, Python …)` to Claude's context. The skills check this line at step 0: if it is missing, the hooks are not running (no restart since wiring, folder not trusted, broken Python) and no agent is launched. Declared in the same settings file and run by the same interpreter as the guards, so its line proves they are loaded; it writes nothing. |
| `PreToolUse` `Write\|Edit\|MultiEdit\|NotebookEdit` | `scope_guard.py` | Finds the current task and blocks (exit 2, reason on stderr) any write outside its `write_paths`, in the orchestrator's files, in acceptance paths for non-bdd agents, or outside a read-only role's report folder. Main session: its own files and `docs/` are allowed, acceptance paths are blocked, anything else is asked to the user (the orchestrator does not code features). |
| `PreToolUse` `Bash\|PowerShell` | `bash_guard.py` | Subagents: no push, no history-destroying git command; read-only agents limited to `readonly_bash_allow`, no redirection or substitution. Main session: an `ask` decision before force push, `reset --hard`, `clean -f`, history rewrite, remote branch deletion. |
| `PostToolUse` `Write\|Edit\|MultiEdit\|NotebookEdit` | `post_write_check.py` | Runs the `on_write` checks of `quality.json` matching the file (lint, fast tests of the module). Failure → exit 2: the output reaches the agent immediately. |
| `SubagentStop` | `subagent_stop_gate.py` | A team agent may only hand back when its task is really finished. Its final report must start with `Task <id> — DONE` or `Task <id> — BLOCKED: <reason>`. BLOCKED: allowed to stop. DONE with a branch: at least one commit since the main branch, nothing uncommitted in its worktree, every changed file in scope, `on_write` checks (lint) on each changed file and `on_stop` checks (unit tests of the touched modules) green → task set to `in_review`. DONE without a branch (reviews): each report exists and states a verdict → task set to `done`. Otherwise the agent keeps running with the problems as its next instruction; after 3 refusals it is let go and the task is set to `blocked` with the reasons in its notes. Agents without any task in the registry (built-in ones) are not checked. |
| `PostToolUse` `Bash\|PowerShell` | `post_bash_scope.py` | Subagents with an active task: lists every file changed in the checkout (committed since the main branch, staged, unstaged, untracked; `.gitignore` respected) and reports any out-of-scope one (exit 2) so the agent undoes it at once. |

Guards use `"onFailure": "block"` so a crashing or missing interpreter blocks instead of silently allowing (requires a recent Claude Code; remove the key on older versions and rely on exit 2). The scope guard fails closed for subagents (unreadable registry, internal error → blocked).

Tools (not hooks), same folder:

- `registry_tool.py` — `add`, `start <id>`, `status <id> <status>`, `ready`, `validate`, `can-start <id>`, `render [--check]`, `check-branch`. Write commands and the stop gate take a lock (`docs/agents/assignments.json.lock`) so parallel agents finishing at the same time cannot lose an update.
- `run_suite.py <suite>|all` — runs `quality.json` suites; one entry point for local runs, integration and CI.

**Python interpreter, per machine.** The hook definitions live in `.claude/hooks/hooks.json`. `ensure_hooks.py`, run with whatever Python 3.10+ works on the machine (`python`, `py -3` or `python3`), writes them into `.claude/settings.local.json` — never committed — with the **absolute path of that interpreter**. Each machine therefore gets an interpreter that works there, with no dependency on PATH names (`python3` is a Microsoft Store stub on many Windows machines; with `onFailure: block` a wrong name would block every write). The orchestrator finds a working Python and runs `ensure_hooks.py` at the start of every `/full-team` or `/small-team` session; if it reports a change, Claude Code must be restarted for the hooks to apply. Commands in `quality.json` use the `{python}` placeholder, replaced by the interpreter running the hook.
- `check_budgets.py` — compares measurements with performance budgets.
- `spec_coverage.py` — fails when a spec rule (`**R<n>**` in `docs/spec/<domain>.md`) or invariant (`INV-<n>` in `docs/spec/README.md`) has no scenario tagged `@spec-<domain>-R<n>` / `@inv-<n>`, or when a scenario tags one that no longer exists. Run in the `coverage` suite.
- `registry_tool.py usage [--task ID]` — tokens (input, cache, output) and time per task, from the subagent transcripts read by the stop gate; for the orchestrator's report to the user.

**Upgrading a project.** The kit records the plugin version in `.claude/dev-orchestration/VERSION`. At the start of every session the skill runs `bootstrap.py . --check-version`; when the plugin is newer, `bootstrap.py . --upgrade` (with the user's agreement) refreshes what the plugin owns — the kit and the hook scripts and their tests — re-wires the hooks and runs their tests. It never changes what the project owns: agent definitions, `CLAUDE.md`, spec, registry, `quality.json`, CI, lint configs.

## How a hook knows who is writing

From the documented hook input:

- `agent_type` — present only inside a subagent (its `name`); absent in the main session. This identifies the **role**: the orchestrator is the session without `agent_type`.
- `tool_input.file_path` (or `notebook_path`) — always absolute. The hook runs `git rev-parse --show-toplevel` and `git symbolic-ref --short HEAD` **from the file's directory**, which gives the worktree and branch the file belongs to, even if `cwd` differs.
- The task is the active task of that agent whose `worktree` is this checkout, else whose `branch` is checked out, else (branchless tasks such as reviews) the only one whose `write_paths` contain the file.

This is more reliable than `cwd` alone (which changes when the agent `cd`s) and than session ids (unknown when the registry is written).

## Project boundary

All development stays **inside the project**. Nothing outside it is created or modified: no global or user-level installs, no user or system configuration, no environment variables, no other folders or projects.

- `scope_guard.py` blocks any file write outside the project's main checkout and its worktrees, for everyone, the main session included. The only exceptions are the folders Claude Code itself uses for the session (its scratchpad, its project memory).
- `bash_guard.py` recognizes commands that change things outside the project — global installs (`npm -g`, `pip --user`, `pipx`, `uv tool`), tool configuration for the user account, `git config --global`, `setx` and persistent environment variables, system package managers (`winget`, `choco`, `scoop`, `brew`, `apt`…), `sudo`, the Windows registry. Subagents are blocked; the main session must get the user's explicit approval.
- Dependencies go in the project: a virtual environment in `.venv/` for Python, local `node_modules/`, project-level configuration files.
- A missing tool on the machine (a runtime, an SDK) is reported to the user, who installs it; the orchestrator never installs it itself.

## What the hooks do not cover

- **Writes through the shell** (`echo > file`, scripts, code generators) are not blocked *before* they happen. They are caught right after: `post_bash_scope.py` reports out-of-scope changes to the agent after each shell command; read-only agents get a restricted shell; and every branch passes `registry_tool.py check-branch` before integration and in CI. Files written outside the project by a shell command that the bash guard does not recognize are only caught by review.
- Role rules that are not about paths (a backend agent making a UX decision) rely on the agent definitions and on review.
- Project-level hooks run only after the workspace trust dialog is accepted.

## Continuous integration

[../templates/ci/ci.yml](../templates/ci/ci.yml), the last line of defense before merging into the main branch:

- **scope** (pull requests): registry validation and `check-branch` with the registry read from the **base branch** (`--registry-ref`), so a branch cannot widen its own scope; generated view up to date.
- **hooks**: the hook test suite.
- **lint**, **unit**, **acceptance**, **differential**, **perf**: `run_suite.py <suite>`.

Protect the main branch on GitHub (required checks, no direct push) once CI exists — with the user's agreement, as it changes repository settings.

## Installing and testing

1. `python <plugin>/shared/scripts/bootstrap.py <project> …` (`<plugin>` = the plugin folder given by the skill; started by `/full-team` or `/small-team`) installs everything, wires the hooks for this machine and runs the hook tests.
2. Adapt `quality.json` (`on_write` and `suites`) to the stack; use `{python}` for Python commands.
3. `<python> .claude/hooks/run_suite.py hooks` after any change to the hooks — all tests must pass.
4. **Smoke test in real Claude Code** (after installing or updating Claude Code, or when in doubt): `python <plugin>/shared/scripts/smoke_test.py`. It builds a throwaway project, runs `claude -p` with a subagent, and checks that in-scope writes succeed and out-of-scope writes are blocked by the hooks. It needs the `claude` CLI and uses a little of the user's quota (small model, a few cents): ask first. Verified with Claude Code 2.1.332 on Windows: subagent `agent_type`, worktree isolation, branch matching, write blocking and post-shell feedback all work as described here.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| "no task … is assigned to agent X" | Task missing, wrong `agent` name, or status not `in_progress`/`changes_requested`. Fix the registry (main checkout). |
| "matches none of the active tasks … Switch to the task branch" | The agent has not created/switched to the task branch, or two branchless tasks are ambiguous. |
| "belongs to the orchestrator" | Expected: the agent must report the needed change. |
| Writes go through unchecked | Hook not loaded (trust dialog, invalid JSON in settings, wrong interpreter). Run `/hooks` in a terminal session or check the debug log. |
| Post-write check nags about a missing tool | Install it or remove the check from `quality.json`. |
| Every write is blocked with a hook error | The interpreter recorded in `.claude/settings.local.json` no longer runs (Python uninstalled or moved, deleted virtual environment, another machine). Run `ensure_hooks.py` again with a Python that works (`python`, `py -3` or `python3`), then restart Claude Code. |
| An agent keeps being sent back when it stops | The stop gate lists what is missing: commit, uncommitted files, out-of-scope files, lint or unit tests. If the report header is missing, the agent must start with `Task <id> — DONE` or `— BLOCKED: <reason>`. After 3 refusals the task is `blocked`: read its notes, then split it, rephrase it or pick a more capable model. |
| "registry locked" | A process died while holding the lock: delete `docs/agents/assignments.json.lock`. |
| A command outside the project is asked or blocked | Expected (global install, user configuration, environment variable, system package): do it inside the project instead (`.venv`, local `node_modules`, project config), or let the user decide. |
| An agent has no shell tool (Windows) | On native Windows the shell tool may be `PowerShell` instead of `Bash`: agent `tools` must list both (the templates do). The hooks cover both. |
| An agent is told to undo files it did not mean to create | Tool output not ignored: add it to `.gitignore`. |
