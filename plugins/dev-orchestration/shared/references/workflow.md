# Workflow

## Contents
- [Circuits](#circuits)
- [Contract and schema](#contract-and-schema)
- [Splitting a feature into tasks](#splitting-a-feature-into-tasks)
- [Launching an agent](#launching-an-agent)
- [Integration](#integration)
- [Risks first](#risks-first)
- [Deadline](#deadline)
- [Reporting to the user](#reporting-to-the-user)
- [Miscellaneous](#miscellaneous)

## Circuits

The orchestrator chooses the circuit by the size and risk of the change and records it in the registry (`circuit`). **When in doubt, take the more complete one.**

### Full

Mandatory for a new feature, a significant behavior change, and anything touching a project invariant or security.

1. **Spec.** The orchestrator drafts it with the user; the spec-critic reviews it; the orchestrator asks the remaining questions, then stabilizes the spec (with the user's agreement) and records the decisions. Nothing downstream starts before.
2. **In parallel:**
   - the bdd agent writes the Gherkin scenarios (reviewed by the spec-critic);
   - if the impact analysis requires it, a **contract task** (designated backend agent; API contract and migrations; reviewed by the frontend agents concerned and approved by the reviewer); then the contract is frozen.
3. **In parallel, once the contract is frozen:** the bdd agent writes the step definitions; the implementation agents code until the scenarios pass.
4. **In parallel, review:** reviewer, and conformance check by the bdd agent. Blocking finding → back to step 3 for that task. Spec gap → back to step 1.
5. **Integration** by the orchestrator, branch by branch, full suite after each; then a test version.

### Light

Small behavior change with no impact on the contract, the schema or the invariants.

Spec update by the orchestrator (no spec-critic) → scenario update (bdd) → implementation → review (intermediate model) and bdd check → integration.

### Express

No behavior change: label fix, rename, mechanical refactoring, tooling update.

One agent, light model → quick review → lint and full suite. **Never without review and tests.**

## Contract and schema

- The API contract and the data schema change **only in a contract task, one at a time.**
- An agent that discovers mid-task that the contract must change **stops and reports it**. The orchestrator opens a new contract task and warns the agents concerned.
- A frozen contract is committed on the main branch before the tasks that depend on it start.

## Splitting a feature into tasks

Every feature is cut into **small, easy tasks**, run **in parallel whenever possible**. Small tasks are easier to brief, cheaper to run, faster to review, and fail less often.

**A good task:**
- one agent, one clear outcome, finishable in one agent run (a few files, roughly what a person would do in an hour or two);
- verifiable on its own: named scenarios turning green, or unit tests, plus lint;
- a narrow, explicit set of write paths (a module, a screen, a feature file), never a whole layer;
- a self-contained brief: the agent needs nothing from the conversation.

**How to cut:**
1. **Contract first.** When front and back meet, a small contract task comes first (API, schema, messages). Once it is frozen, each side can work in parallel against it.
2. **Vertical slices.** Split by user-visible behavior (one scenario or a few related ones), not by technical layer, so each task delivers something testable.
3. **Disjoint paths.** Give parallel tasks write paths that do not overlap (different modules, screens, feature files). Shared files (routing tables, dependency manifests, translation files) are a separate small task, or handled by the orchestrator at integration.
4. **Explicit dependencies.** Record them in `depends_on`. Tasks without pending dependencies and with disjoint paths form a **wave** that runs at the same time.
5. **bdd in parallel.** Scenarios for the next slice can be written while the current slice is implemented.

**Running the waves:** `registry_tool.py ready` lists the planned tasks that can start now together (dependencies done, no overlap with running tasks or with each other). Start them all (`start <id>` for each, one commit), launch the agents in parallel (several Agent calls in one message, each in its own worktree), then integrate them one by one as they are approved, and run `ready` again.

**When not to parallelize:** tasks that touch the same files, a slice whose design is still uncertain (do a spike first), or when integration would cost more than it saves. Several tasks for the same agent type run in parallel without problem: each has its own branch and worktree.

## Launching an agent

1. Write the brief from [../templates/task-brief.md](../templates/task-brief.md): self-contained, citing only the useful spec files and scenarios.
2. Register it — never edit the JSON by hand (`<python>` is the interpreter recorded in `CLAUDE.md`):
   `<python> .claude/hooks/registry_tool.py add --title "…" --agent <name> --model <alias> --effort <level> --rationale "…" --circuit full --kind implementation --path "src/api/**" --spec docs/spec/<domain>.md --scenario features/<file>.feature`
   (branch `task/<id>-<slug>` by default; `--no-branch` for reviews run in the main checkout).
3. `<python> .claude/hooks/registry_tool.py start <id>` — refuses any overlap with reserving tasks, sets `in_progress`, re-renders the view.
4. **Commit the registry, spec and contract on the main branch**: worktrees created by `isolation: worktree` branch from the default branch, and CI reads the registry from it.
5. Launch the subagent by its type. Do not pass a `name` on the Agent call for isolated agents (with agent teams enabled, a named call becomes a teammate running in the main checkout). Override `model` when the task needs a different tier.
6. The agent's first action in its worktree is `git switch -c <branch>` (or `git switch <branch>` for rework; first make sure no other worktree holds that branch: `git worktree list`).
7. When the agent stops with `Task <id> — DONE`, the stop gate has already checked the task (committed, in scope, lint and unit tests green) and set it to `in_review`: launch the reviewer (and the bdd check) with their own registry tasks, created with `--reviews <id>`. The reviewer never spends a review on unfinished work. When a review stops, its verdict moves the reviewed task by itself: "changes requested" → `changes_requested` (always wins), "approved" → `approved` (only while it is still `in_review`, so one approval cannot cancel another review's request). If it stops with `BLOCKED: <question>`, the gate has set the task to `blocked` with the question in its notes (`registry_tool.py questions` lists them all): answer it yourself only if the spec, a decision, the contract or the brief already settles it; otherwise ask the user ([roles.md](roles.md#unclear-points-go-to-the-user)). Record the answer, `registry_tool.py status <id> in_progress`, and relaunch the agent with the answer in its brief. If the gate let it go after 3 refusals, the task is `blocked` with the reasons in its notes: split it, rephrase it or choose a more capable model.
8. `changes_requested` → relaunch the author with the review report as input (the report is linked in the task's `reports`). The author's next DONE puts the task back to `in_review`, and the review starts again.

## Integration

One `approved` task at a time (reviewer approval and bdd conformance):

1. `<python> .claude/hooks/registry_tool.py check-branch --task <id> --branch <branch> --base main`
2. Merge into the main branch (`git merge --no-ff <branch>`); resolve only small integration conflicts yourself, otherwise send the task back.
3. `<python> .claude/hooks/run_suite.py all` — must be green. If not, revert the merge and send the task back.
4. `registry_tool.py status <id> done`, commit, remove the worktree (`git worktree remove`) once the branch is merged.
5. After the last task of a step, write the test version note in `docs/releases/`.

## Risks first

At project start and for each risky feature, validate technical unknowns with a **throwaway prototype** before building on them:

- in `spikes/<topic>/`, never integrated into production code;
- conclusion recorded as a `tech-` decision (what was tested, result, consequence);
- a failed spike reopens the choice concerned **with the user**.

## Deadline

If a date matters to the user, the orchestrator proposes a split — a minimal usable v0, then the rest — and gets it validated.

## Reporting to the user

In the user's language, short: done, in progress, awaiting their decision (numbered questions with options and a recommendation), deviations from the plan and why. Every open question of the agents (`registry_tool.py questions`) appears in this report until the user has answered it; never close it with an assumption.

## Miscellaneous

- Small, explicit commits.
- Report any heavy dependency before adding it.
- Check the current documentation of tools and platforms rather than relying on memory.
