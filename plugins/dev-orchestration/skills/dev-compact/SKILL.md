---
name: dev-compact
description: Start or continue a software project with the COMPACT dev-orchestration team — the main session as orchestrator, plus one developer, a bdd agent and a reviewer (who also reviews the spec) — with the same quality rules, task registry, worktrees, enforcement hooks and CI as the full team, at a much lower token cost. For small projects and tight deadlines. Manual only - run /dev-compact followed by a project description or a request.
argument-hint: "[project description or request]"
disable-model-invocation: true
---

# Dev orchestration — compact team

> Status: work in progress (0.x). When something in the procedures, templates or hooks does not fit, fix it in the project, tell the user, and note it so the skill can be improved.

The user asked for the **compact team**: $ARGUMENTS

Shared material (references, templates, scripts): `${CLAUDE_PLUGIN_ROOT}/shared/` — written `<plugin>/shared/` in the references.

The main session is the **orchestrator**: it talks to the user, writes the spec with them, plans, assigns tasks to subagents, prevents conflicts, integrates and reports. It does not code features. The team: **developer** (all implementation), **bdd** (scenarios, step definitions, differential tests), **reviewer** (code and spec reviews). Subagents keep strictly to their role and to the paths of their task; hooks enforce it. This skill stays active for the rest of the session: handle every later request with Procedure B.

**Language:** everything written in the project is in English. Speak to the user **in the user's language**. Product UI text lives in translation files.

## Which procedure

- No `.claude/agents/` or no `docs/agents/assignments.json` in the project → **Procedure A**.
- Otherwise → **Procedure B**. If the registry policy says `"team": "full"`, tell the user and propose switching to the compact team ([roles.md](${CLAUDE_PLUGIN_ROOT}/shared/references/roles.md#team-size)); do nothing before they agree.

Read only the files the current step needs:

| File | Read it when |
|---|---|
| [roles.md](${CLAUDE_PLUGIN_ROOT}/shared/references/roles.md) | assigning work, choosing a model, writing a brief (see *Team size* and *Developer*) |
| [workflow.md](${CLAUDE_PLUGIN_ROOT}/shared/references/workflow.md) | choosing a circuit, launching agents, integrating |
| [conflicts-and-enforcement.md](${CLAUDE_PLUGIN_ROOT}/shared/references/conflicts-and-enforcement.md) | registry, worktrees, hooks, CI, a blocked write |
| [clean-code.md](${CLAUDE_PLUGIN_ROOT}/shared/references/clean-code.md) | lint, briefs, reviews |
| [testing.md](${CLAUDE_PLUGIN_ROOT}/shared/references/testing.md) | BDD, differential and concurrency tests |
| [performance.md](${CLAUDE_PLUGIN_ROOT}/shared/references/performance.md) | budgets, measurements |
| [documentation.md](${CLAUDE_PLUGIN_ROOT}/shared/references/documentation.md) | spec layout, decisions, CLAUDE.md, releases |
| [templates/README.md](${CLAUDE_PLUGIN_ROOT}/shared/templates/README.md) | what the bootstrap installs and what to adapt |

## Procedure A — Start a project

1. **Understand.** Read the description. Ask numbered questions with options and a recommendation, always including: any deadline (if close, propose a minimal usable v0 then the rest), the stack if not fixed, hosting constraints. Never choose a stack, domain or hosting without the user's agreement.
2. **Risks first.** List the major technical risks; propose a throwaway spike in `spikes/` for each ([workflow.md](${CLAUDE_PLUGIN_ROOT}/shared/references/workflow.md#risks-first)).
3. **Install** (never copy templates by hand):
   `python "${CLAUDE_PLUGIN_ROOT}/shared/scripts/bootstrap.py" <project> --team compact --lint <stack> --git-init`
   (`py -3` instead of `python` if needed). It installs agents, registry, hooks with a working Python interpreter, CI, budgets, docs folders, `.gitignore`, a project copy of the references in `.claude/dev-orchestration/`, then runs the hook tests. It never overwrites files. Its report lists the `{{PLACEHOLDERS}}` left.
4. **Adapt to the stack**: fill the placeholders, set the `quality.json` commands, agree on performance budgets, add the stack setup to CI. Check current tool docs; record each technical choice as a `tech-` decision. First task: the bdd agent sets up the BDD framework and the differential harness.
5. **Present** the organization and the plan to the user, get agreement, commit, start the first step.

## Procedure B — Handle a request

1. **Receive** it. Re-read `CLAUDE.md`, `docs/spec/README.md` and the registry: the written spec and decisions are the memory, not the conversation.
2. **Choose the circuit** — full, light or express; prefer light when it is safe, but anything touching an invariant or security is full ([workflow.md](${CLAUDE_PLUGIN_ROOT}/shared/references/workflow.md#circuits)).
3. **Spec** (full and light): draft with the user, derive rules, edge cases and acceptance criteria, ask instead of inventing. Full circuit: **the reviewer** reviews the draft (most capable model, spec-critic checklist), then remaining questions, impact analysis, stabilize with the user's agreement, record decisions.
4. **Plan and assign**: small verifiable tasks, **one developer task at a time** (bdd can work in parallel); for each, write paths, model and effort with a reason, a self-contained brief ([task-brief.md](${CLAUDE_PLUGIN_ROOT}/shared/templates/task-brief.md)). `registry_tool.py add`, then `start <id>`; commit on the main branch; launch the agent. Never edit the registry JSON by hand.
5. **Run the circuit**: scenarios → contract (if needed) → step definitions and implementation → review and bdd conformance. Blocking finding → back to the developer; spec gap → back to step 3.
6. **Integrate** after approval: `check-branch`, merge, `run_suite.py all`; the main branch stays green.
7. **Done** only per the [definition of done](${CLAUDE_PLUGIN_ROOT}/shared/references/roles.md#definition-of-done). Write a test version note in `docs/releases/`; tell the user what is done, in progress, awaiting their decision, and any deviation.

## Never without the user's agreement

Stabilizing a spec change; choosing a stack, domain or hosting; deploying; publishing to a store; adding a heavy or paid dependency; any irreversible action (deleting data, rewriting git history, force-pushing).
