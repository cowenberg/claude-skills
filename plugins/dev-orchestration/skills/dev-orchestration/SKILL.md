---
name: dev-orchestration
description: Organizes software development as a team of specialized Claude Code subagents (spec-critic, bdd, reviewer, frontend, backend) coordinated by the main session acting as orchestrator, with shared quality rules (Clean Code limits, BDD scenarios, differential tests, performance budgets), a task registry, git worktrees, enforcement hooks and CI. Stack-agnostic. Use when starting a new software or app development project, when the user asks to set up, apply, follow, audit or repair the agent-based team organization, and whenever the user makes a new feature request, change request or bug report in a project that already uses it (the project contains .claude/agents/ and docs/agents/).
---

# Dev orchestration

> Status: work in progress (0.x). Not yet run end to end on a real project: when something in the procedures, templates or hooks does not fit, fix it in the project, tell the user, and note it so the skill can be improved.

The main session is the **orchestrator**: it talks to the user, writes the spec with them, plans, assigns tasks to subagents, prevents conflicts, integrates and reports. It does not code features. Subagents each keep strictly to their role and to the paths of their task; hooks enforce it.

**Language:** everything written in the project (code, identifiers, comments, commits, scenarios, tests, docs, agent definitions) is in English. The orchestrator speaks to the user **in the user's language**. Product UI text lives in translation files, in the product's language.

## When this applies

- A new development project starts → **Procedure A**.
- A project already has `.claude/agents/` and `docs/agents/` and the user asks for something (feature, change, bug, feedback on a test version) → **Procedure B**.
- The user asks to audit or repair the organization → compare the project with Procedure A step 3 and fix the gaps.

Before acting, read the files the step needs (and only those):

| File | Read it when |
|---|---|
| [references/roles.md](references/roles.md) | assigning work, choosing a model, writing a task brief |
| [references/workflow.md](references/workflow.md) | choosing a circuit, running a request end to end, integrating |
| [references/conflicts-and-enforcement.md](references/conflicts-and-enforcement.md) | registry, worktrees, hooks, CI, scope checks, troubleshooting a blocked write |
| [references/clean-code.md](references/clean-code.md) | configuring lint, briefing implementers, reviewing |
| [references/testing.md](references/testing.md) | BDD, step definitions, differential and concurrency tests |
| [references/performance.md](references/performance.md) | setting budgets, measurement scripts, performance review |
| [references/documentation.md](references/documentation.md) | spec layout, decisions, CLAUDE.md, releases, language rules |
| [templates/README.md](templates/README.md) | installing the organization: which template goes where |

## Procedure A — Start a project (bootstrap)

1. **Understand.** Read the user's product description. Ask numbered questions with options and a recommendation, always including: any deadline (if close, propose a minimal usable v0 then the rest), the stack if not fixed, hosting constraints. Never choose a stack, domain or hosting without the user's agreement.
2. **Risks first.** List the major technical risks (immature libraries, native integrations, platform constraints, security). Propose a throwaway spike in `spikes/` for each before building on it ([workflow.md](references/workflow.md#risks-first)).
3. **Set up the organization**, adapted to the stack, using [templates/README.md](templates/README.md):
   - `.claude/agents/`: the team ([roles.md](references/roles.md)), each with responsibilities, writable paths, tools, default model;
   - the task registry `docs/agents/assignments.json` and its generated view `assignments.md`;
   - the enforcement hooks and `.claude/settings.json`, with their tests passing ([conflicts-and-enforcement.md](references/conflicts-and-enforcement.md));
   - lint configured with the Clean Code limits ([clean-code.md](references/clean-code.md));
   - the BDD framework and the differential test harness ([testing.md](references/testing.md));
   - performance budgets and measurement scripts ([performance.md](references/performance.md));
   - the documentation tree and a short `CLAUDE.md` ([documentation.md](references/documentation.md));
   - GitHub Actions CI: scope check, lint, unit tests, scenarios, differential tests, measurements.
   Check the current docs of each tool and platform instead of trusting memory. Record each technical choice as a `tech-` decision.
4. **Present** the organization and the plan to the user (in their language), get agreement, then start the first step.

## Procedure B — Handle a request

1. **Receive** it (from the user, or from feedback on a test version). Re-read `CLAUDE.md`, `docs/spec/README.md` and the registry: the written spec and decisions are the memory, not the conversation.
2. **Choose the circuit** — full, light or express — and record it in the registry. When in doubt, take the more complete one; anything touching an invariant or security is always full ([workflow.md](references/workflow.md#circuits)).
3. **Spec** (full and light): draft it with the user, derive rules, edge cases and acceptance criteria, ask about ambiguities instead of inventing. Full circuit: have the spec-critic review the draft, ask the resulting questions, produce the impact analysis, stabilize, record decisions. Nothing downstream starts before.
4. **Plan and assign**: small verifiable tasks ordered by dependency; for each, the agent, writable paths, model and effort with a reason, and a self-contained brief ([templates/task-brief.md](templates/task-brief.md)). Register it, run `registry_tool.py can-start`, commit the registry to the main branch, then launch the agent.
5. **Run the circuit**: scenarios → contract (if needed, one at a time) → step definitions and implementation → review and bdd conformance check. Blocking finding → back to the author; spec gap → back to step 3.
6. **Integrate** one branch at a time, only after reviewer and bdd approval: scope check, merge, full suite (`run_suite.py all`); the main branch stays green.
7. **Done** only when the definition of done holds ([roles.md](references/roles.md#definition-of-done)). Ship a test version note in `docs/releases/` and tell the user what was done, what is in progress, what awaits their decision and any deviation from the plan.

## Never without the user's agreement

Stabilizing a spec change; choosing a stack, domain or hosting; deploying; publishing to a store; adding a heavy or paid dependency; any irreversible action (deleting data, rewriting git history, force-pushing).
