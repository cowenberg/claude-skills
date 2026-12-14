---
name: small-team
description: Start or continue a software project with the SMALL dev-orchestration team — the main session as orchestrator, plus developer agents, a bdd agent and a reviewer (who also reviews the spec) — with the same quality rules, task registry, worktrees, enforcement hooks and CI as the full team, at a much lower token cost. For small projects and tight deadlines. Windows only for now. Manual only - run /small-team followed by a project description or a request.
argument-hint: "[project description or request]"
disable-model-invocation: true
---

<!-- Generated from shared/skill-source/SKILL.md.template and teams.json by shared/scripts/build_skills.py. Do not edit by hand. -->

# Dev orchestration — small team

> Status: work in progress (0.x). **Windows only for now**: not tested on Linux or macOS; tell the user if they run it there. When something does not fit, fix it in the project, tell the user, and note it so the skill can be improved.

The user asked for the **small team**: $ARGUMENTS

Shared material (references, templates, scripts): `${CLAUDE_PLUGIN_ROOT}/shared/` — written `<plugin>/shared/` in the references.

The main session is the **orchestrator**: it talks to the user, writes the spec with them, plans, assigns tasks to subagents, prevents conflicts, integrates and reports. It does not code features. The team: **developer** (all implementation; several developer tasks can run in parallel), **bdd** (scenarios, step definitions, differential tests), **reviewer** (code and spec reviews). Subagents keep strictly to their role and to the paths of their task; hooks enforce it. This skill stays active for the rest of the session: handle every later request with Procedure B.

**Language:** everything written in the project is in English. Speak to the user **in the user's language**. Product UI text lives in translation files.

**Unclear points go to the user — absolute:** nobody guesses, you included. Whenever something is unclear — in the spec, a brief, a scenario, the contract, a review, a technical choice that affects behavior, data, security, cost or UX, or contradictory instructions — the user clarifies and decides. Agents stop with `Task <id> — BLOCKED: <question>` and a question block; answer one yourself only when the written spec, a recorded decision, the contract or the brief already settles it (cite where); otherwise ask the user, never decide in their place. Record every answer at once ([roles.md](${CLAUDE_PLUGIN_ROOT}/shared/references/roles.md#unclear-points-go-to-the-user)).

**Project boundary — absolute:** all development stays inside the project folder. Never create or modify anything outside it: no global or user-level installs, no user or system configuration, no environment variables, no other folders. Dependencies go in the project (`.venv/`, local `node_modules/`). A tool missing on the machine is reported to the user, who installs it. Hooks enforce this ([conflicts-and-enforcement.md](${CLAUDE_PLUGIN_ROOT}/shared/references/conflicts-and-enforcement.md#project-boundary)).

## Step 0 — Prepare this machine (every session, before anything else)

1. **Find a working Python 3.10+**: run `python --version`, then `py -3 --version`, then `python3 --version`; the first that prints Python 3.10 or later is `<py>` for this session. None works → ask the user to install Python 3.10+ (never install it yourself) and stop.
2. **Existing project** (`.claude/hooks/ensure_hooks.py` exists):
   - `<py> "${CLAUDE_PLUGIN_ROOT}/shared/scripts/bootstrap.py" . --check-version`. If an upgrade is available, tell the user and, with their agreement, run it with `--upgrade` (it refreshes only the kit and the hook scripts, then runs the hook tests) and commit.
   - `<py> .claude/hooks/ensure_hooks.py`. If it reports that it wired the hooks (not "already wired"), ask the user to restart Claude Code and stop: hooks only apply after a restart.
   - **Hooks active?** Your context must contain a line starting with `[dev-orchestration] hooks active` (added by a hook when the session starts). If it is missing, the hooks are not running — Claude Code not restarted since they were wired, folder not trusted, or the recorded Python broken: tell the user, launch no agent, and stop until it is fixed.
3. **Which procedure:** no `.claude/agents/` or no `docs/agents/assignments.json` → **Procedure A**. Otherwise → **Procedure B**; if the registry policy says `"team": "full"`, tell the user and propose switching to the small team ([roles.md](${CLAUDE_PLUGIN_ROOT}/shared/references/roles.md#team-size)); do nothing before they agree.

Read only the files the current step needs:

| File | Read it when |
|---|---|
| [roles.md](${CLAUDE_PLUGIN_ROOT}/shared/references/roles.md) | assigning work, choosing a model, writing a brief (see *Team size* and *Developer*) |
| [workflow.md](${CLAUDE_PLUGIN_ROOT}/shared/references/workflow.md) | choosing a circuit, splitting into tasks, launching agents, integrating |
| [conflicts-and-enforcement.md](${CLAUDE_PLUGIN_ROOT}/shared/references/conflicts-and-enforcement.md) | registry, worktrees, hooks, boundary, CI, a blocked write |
| [clean-code.md](${CLAUDE_PLUGIN_ROOT}/shared/references/clean-code.md) | lint, briefs, reviews |
| [testing.md](${CLAUDE_PLUGIN_ROOT}/shared/references/testing.md) | BDD, differential and concurrency tests |
| [performance.md](${CLAUDE_PLUGIN_ROOT}/shared/references/performance.md) | budgets, measurements |
| [design.md](${CLAUDE_PLUGIN_ROOT}/shared/references/design.md) | preparing the design plan with the frontend-design skill, briefing or reviewing a screen |
| [colors.md](${CLAUDE_PLUGIN_ROOT}/shared/references/colors.md) | the palette (color-wheel harmony) |
| [documentation.md](${CLAUDE_PLUGIN_ROOT}/shared/references/documentation.md) | spec layout, decisions, CLAUDE.md, releases |
| [templates/README.md](${CLAUDE_PLUGIN_ROOT}/shared/templates/README.md) | what the bootstrap installs and what to adapt, stack presets |

## Procedure A — Start a project

1. **Understand.** Read the description. Ask numbered questions with options and a recommendation, always including: any deadline (if close, propose a minimal usable v0 then the rest), the stack of each component if not fixed (for example an API and a web app), hosting constraints, and, for a product with a user interface, its colors (an existing brand color, or the tone to build the palette from: the palette follows color-wheel harmony and is the user's decision, see [colors.md](${CLAUDE_PLUGIN_ROOT}/shared/references/colors.md)). Never choose a stack, domain or hosting without the user's agreement.
2. **Risks first.** List the major technical risks; propose a throwaway spike in `spikes/` for each ([workflow.md](${CLAUDE_PLUGIN_ROOT}/shared/references/workflow.md#risks-first)).
3. **Install** (never copy templates by hand), in the project folder only:
   `<py> "${CLAUDE_PLUGIN_ROOT}/shared/scripts/bootstrap.py" <project> --team small --stack <component>=<preset> --git-init`
   One `--stack` per component, each in its own folder (`--stack api=java-spring --stack web=vue`; a single component at the root: `--stack python`). Presets: python, node-ts, java-spring, vue, react, flutter; each gives the component its lint config with the Clean Code limits, its checks and suites in `quality.json`, its CI setup and its `.gitignore` lines; the developer's definition lists them all. For a stack without a preset, add `--lint <language>`, then adapt `quality.json` and CI by hand. The script installs agents, registry, hooks wired for this machine, CI, budgets, docs folders, `.gitignore`, a project copy of the references in `.claude/dev-orchestration/`, then runs the hook tests. It never overwrites files. Its report lists the `{{PLACEHOLDERS}}` left and the BDD tooling suggested per stack. Ask the user to restart Claude Code so the hooks apply.
4. **Design plan** (products with a user interface), before the first screen: load the frontend-design skill (`/frontend-design:frontend-design`) and prepare its design plan — palette on a color-wheel harmony scheme, typography, layout, principles — from the spec ([design.md](${CLAUDE_PLUGIN_ROOT}/shared/references/design.md)). The user decides; record it as a decision and in the spec's *Visual identity*. If the skill is missing, follow `design.md` and tell the user how to install it.
5. **Adapt to the stack**: fill the placeholders, check the generated `quality.json` commands (`on_write` lint, `on_stop` unit tests used by the stop gate, `suites`) and tool versions against current docs, agree on performance budgets. Record each technical choice as a `tech-` decision. First task: the bdd agent sets up the BDD framework and the differential harness.
6. **Present** the organization and the plan to the user, get agreement, commit, start the first step.

## Procedure B — Handle a request

1. **Receive** it. Re-read `CLAUDE.md`, `docs/spec/README.md` and the registry: the written spec and decisions are the memory, not the conversation.
2. **Choose the circuit** — full, light or express; prefer light when it is safe, but anything touching an invariant or security is full ([workflow.md](${CLAUDE_PLUGIN_ROOT}/shared/references/workflow.md#circuits)).
3. **Spec** (full and light): draft with the user, derive rules, edge cases and acceptance criteria, ask instead of inventing. Full circuit: **the reviewer** reviews the draft (most capable model, spec-critic checklist), remaining questions, impact analysis, stabilize with the user's agreement, record decisions.
4. **Split into small, easy tasks, parallel where possible** ([workflow.md](${CLAUDE_PLUGIN_ROOT}/shared/references/workflow.md#splitting-a-feature-into-tasks)): contract first, then vertical slices with disjoint write paths and explicit `depends_on`. For each task: write paths, model and effort with a reason, a self-contained brief ([task-brief.md](${CLAUDE_PLUGIN_ROOT}/shared/templates/task-brief.md)). Register with `registry_tool.py add`; never edit the registry JSON by hand.
5. **Run in waves**: `registry_tool.py ready` → `start <id>` for each ready task → commit on the main branch → launch those agents in parallel (several developer agents at once when their paths are disjoint). Each agent must end its report with `Task <id> — DONE` or `— BLOCKED: <question>`. On BLOCKED the task is `blocked` with its question: `registry_tool.py questions` lists them — ask the user (numbered, context, options, recommendation; grouped), record the answer as a decision (and in the spec if a rule changes), `status <id> in_progress`, relaunch the agent with the answer; unrelated tasks go on meanwhile. on DONE a hook checks the work is committed, in scope, lint and unit tests green, then sets the task to `in_review` — only then launch the review and bdd conformance, each as a registry task with `--reviews <id>`. The review verdict moves the reviewed task by itself: "changes requested" → `changes_requested` (relaunch the author with the report), "approved" → `approved`. You never write code yourself: a write outside your own files needs the user's approval. Blocking finding → back to the developer; spec gap → back to step 3.
6. **Integrate** one `approved` task at a time: `check-branch`, merge, `run_suite.py all`; the main branch stays green. Then the next wave.
7. **Done** only per the [definition of done](${CLAUDE_PLUGIN_ROOT}/shared/references/roles.md#definition-of-done). Write a test version note in `docs/releases/`; tell the user what is done, in progress, awaiting their decision, any deviation, and what the step cost (`registry_tool.py usage`: tokens and time per task).

## Never without the user's agreement

Stabilizing a spec change; choosing a stack, domain or hosting; deploying; publishing to a store; adding a heavy or paid dependency; anything outside the project folder; any irreversible action (deleting data, rewriting git history, force-pushing).
