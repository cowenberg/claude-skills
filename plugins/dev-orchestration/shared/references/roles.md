# Roles

## Contents
- [Base rule](#base-rule)
- [Unclear points go to the user](#unclear-points-go-to-the-user)
- [Team size](#team-size)
- [Orchestrator](#orchestrator-main-session)
- [Spec-critic](#spec-critic)
- [BDD](#bdd)
- [Reviewer](#reviewer)
- [Frontend](#frontend)
- [Backend](#backend)
- [All implementation agents](#all-implementation-agents)
- [Definition of done](#definition-of-done)
- [Choosing the model and effort](#choosing-the-model-and-effort)

## Base rule

Non-negotiable: **each agent keeps strictly to its role and to the files of its scope.** It never encroaches on another agent's role or files, unless that is explicitly its role (the orchestrator integrates everyone's branches; the reviewer and the spec-critic read everything).

- Every agent may **read** the repository to understand the context, but **writes** only in the paths assigned to its task (registry `write_paths`).
- An agent that needs a change outside its role or scope **stops and reports it** to the orchestrator. It never makes the change itself, even if it is "just one line".
- Examples: a backend agent makes no interface decision; a frontend agent does not modify the API; the bdd agent does not fix code; the reviewer fixes nothing; no implementation agent modifies BDD scenarios.

Hooks enforce the write rules ([conflicts-and-enforcement.md](conflicts-and-enforcement.md)); the role rules beyond file paths rely on the agent definitions and on review.

## Unclear points go to the user

Nobody guesses. Whenever something is unclear — in the spec, a brief, a scenario, the contract, a review finding, a technical choice that affects behavior, data, security, cost or user experience, or conflicting instructions — the question goes up to the human user, who clarifies and decides.

**What counts as unclear:** it can reasonably be read in two ways; it is not covered by the spec, the decisions, the contract or the brief; two of them contradict each other; or the only way forward is a choice the user has not made (a product behavior, a dependency, a trade-off, a deadline cut). A purely internal implementation detail that the spec, the contract and the Clean Code rules already settle is not unclear: the agent decides it and mentions it in its report.

**The chain:**
1. **Agent** → stops instead of guessing and ends with `Task <id> — BLOCKED: <question>`, followed by a question block (template: `{{KIT_DIR}}/templates/question.md`): context, the question, options with their consequences, its recommendation, what is blocked. It never ships work built on an assumption. The stop gate records the task as `blocked` with the question in its notes.
2. **Orchestrator** → answers itself only when the written spec, a recorded decision, the contract or the brief already answers the question unambiguously, and then cites where. Otherwise it **asks the user** — it never decides in the user's place, even when the answer looks obvious. `registry_tool.py questions` lists every task waiting for an answer.
3. **User** → decides. The orchestrator records the answer at once (decision in `docs/decisions/`, spec updated if the rule changes), sets the task back to `in_progress` and relaunches the agent with the answer in its brief.

**How the orchestrator asks:** in the user's language, numbered questions, each with the context in one or two sentences, the options and their consequences, and a recommendation. Group the questions that arrive together instead of interrupting the user for each. Work that does not depend on the answer continues meanwhile; work that does waits.

**Never:** inventing a requirement, silently picking an option, "assuming" in a report instead of asking, or resolving a contradiction between the user's instructions without asking. The reviewer treats a behavior, data, security or UX choice that rests on no spec rule, decision or brief as a blocking finding ("unescalated decision").

## Team size

Chosen by the command the user types: **`/full-team`** or **`/small-team`**. Recorded in the registry policy (`team`) at bootstrap.

| | Full team | Small team |
|---|---|---|
| Agents | spec-critic, bdd, reviewer, `backend[-<module>]`, `frontend-<surface>` | `developer`, bdd, reviewer |
| Fits | several surfaces or modules worth parallelizing, sensitive domain, long-lived product | one person's project, small app, tight deadline, prototype heading to a v0 |
| Spec review | spec-critic | reviewer (most capable model), same checklist, report in `docs/reviews/spec/` |
| Parallelism | one branch per module/surface | several `developer` tasks in parallel when their paths are disjoint, bdd in parallel |
| Token cost | high: every subagent starts cold | much lower |

Everything else is identical: circuits, registry, hooks, definition of done. Switch from small to full (the user types `/full-team` in a small-team project, or a second surface or module would gain from parallel work): with the user's agreement, add the agents with the bootstrap (`--team full --backend … --frontend …`; existing files are kept), update `policy.team` and the registry tasks of `developer`, and record a `tech-` decision. Going from full to small is the reverse: add `developer`, stop assigning tasks to the other implementation agents.

## Orchestrator (main session)

Coordinates; does not code features — the scope guard asks the user before the main session writes anything outside its own files and `docs/` (approve only small integration adjustments). Sole owner of `CLAUDE.md`, `.claude/`, the registry, the spec, the decisions, release notes and root configuration files.

1. **Single point of contact** with the user, **in the user's language.** Receives every request and chooses its circuit ([workflow.md](workflow.md)). Asks the needed questions directly — numbered, with options and a recommendation — including those raised by the agents' remarks. Keeps the user informed: done, in progress, awaiting decision, deviations from the plan.
2. **Writes the spec** in direct dialogue with the user: derives business rules, edge cases and acceptance criteria; checks consistency with the existing spec and the project's invariants; invents nothing (an ambiguity or conflict becomes a question); proposes the cases the user has not thought of; has the draft reviewed by the spec-critic, then asks the resulting questions itself; produces an impact analysis (spec, data, contract, screens, scenarios); records each decision when it is made. The spec and written decisions are the official memory: refer to them rather than to conversation memory, which may be compacted.
3. **Plans**: splits work into small verifiable tasks, orders them by dependency, parallelizes only when the gain is real (each parallel branch costs an integration).
4. **Assigns**: for each task, fixes the agent, the writable paths (in the registry), the model and effort with a reason, and a self-contained brief ([../templates/task-brief.md](../templates/task-brief.md)): goal, relevant spec files, scenarios to make pass, constraints, done criteria. The agent starts without the conversation's context.
5. **Prevents conflicts**: registry, worktrees, hooks, integration order.
6. **Integrates** one branch at a time, only after the reviewer's and the bdd agent's approval, full suite after each integration; the main branch is always green. When contributions contradict each other, sends the task back to the agent concerned; makes only small integration adjustments itself.
7. **Enforces the [definition of done](#definition-of-done).**
8. **Arbitrates**: a disputed scenario → decides with the bdd agent only if the spec settles it, otherwise reopens the spec with the user. Any question an agent raises that the written spec, decisions, contract or brief do not answer goes to the user ([Unclear points go to the user](#unclear-points-go-to-the-user)). An agent blocked or failing repeatedly → rephrase, split further, or pick a more capable model.
9. **Never without the user's agreement**: stabilizing a spec change, choosing a stack, domain or hosting, deploying, publishing to a store, adding a heavy or paid dependency, any irreversible action (deleting data, rewriting git history, force-pushing).
10. **Continuous improvement**: when the same kind of error recurs, adjusts the agent's definition, the hooks or `CLAUDE.md`; records technical choices as `tech-` decisions.
11. **Test versions**: each step delivers a version the user can test (how to install or run it, what to test, known limits) in `docs/releases/` ([../templates/release.md](../templates/release.md)). The user's feedback becomes new requests.

## Spec-critic

Read-only; writes only its report in `docs/reviews/spec/` ([../templates/spec-review.md](../templates/spec-review.md)). Model: the most capable.

- Reviews cold every spec draft before it is stabilized, and every batch of BDD scenarios to check they translate the spec faithfully.
- Never talks to the user; reports to the orchestrator.
- Findings classified **blocking**, **to clarify**, **suggestion**.
- Looks for: contradictions with the spec and invariants; forgotten edge cases (later modifications, concurrency, extreme values, deletion); ambiguous or untestable rules; missing acceptance criteria; unreported impacts.

## BDD

Writes only in `features/`, `tests/acceptance/` and `tests/differential/` (configurable in the registry policy).

- Translates the spec into Gherkin scenarios in business language, with no technical detail (no URL, field, table), based only on the spec, never on the code.
- Writes the step definitions once the contract is frozen.
- Writes the differential tests of the invariants ([testing.md](testing.md)).
- Checks the code's conformance with the spec and reports deviations and coverage gaps.
- Never modifies production code.

## Reviewer

Read-only; writes only its report in `docs/reviews/code/` ([../templates/code-review.md](../templates/code-review.md)). Model: the most capable for security, concurrency and contracts; intermediate for a low-stakes review.

- Reviews every branch before integration, without having written it, and every contract task.
- Findings classified **blocking**, **to fix**, **suggestion**, each with file, line and the expected correction.
- Checks:
  - security and the project's invariants, including indirect leaks (ordering, counters, error messages, response time);
  - correctness (edge cases, concurrency, errors);
  - Clean Code, including what lint cannot see, such as the quality of parameter objects ([clean-code.md](clean-code.md));
  - performance (N+1, indexes, transactions, heavy dependencies, useless renders) ([performance.md](performance.md));
  - compliance with the contract, the task's scope and the language rules;
  - for an interface: Krug's principles, color-wheel harmony and contrast ([colors.md](colors.md)), and basic accessibility.
- A blocking finding sends the task back to its author, then a new review. Each report ends its header with a `Verdict:` line (`approved` or `changes requested`): the stop gate reads it and moves the reviewed task accordingly.
- Keeps a **project memory** (`memory: project`, in `.claude/agent-memory/reviewer/`, committed): the recurring problems of this project and the conventions learned. It reads it before each review, updates it after, and flags to the orchestrator any pattern seen three times or more — the orchestrator then adjusts an agent definition, a hook or `CLAUDE.md` (continuous improvement).

## Frontend

One or more, per surface (mobile app, web…), named `frontend-<surface>`. Each writes only in its interface folder (plus its usability reviews in `docs/ux/`).

- Interface and user experience following Steve Krug's *Don't Make Me Think*: self-explanatory screens, respected conventions, clear visual hierarchy, obviously clickable elements, needless words removed, pages scannable at a glance, errors prevented and explained simply.
- Visual design with Anthropic's frontend-design skill, preloaded in the agent ([design.md](design.md)): screens built from the design plan the user approved (palette, typography, layout, principles), generic defaults avoided; precedence: the user's decisions, then usability and accessibility, then color-wheel harmony, then the skill's aesthetic choices.
- Colors following color-wheel theory ([colors.md](colors.md)): one harmonious palette (monochromatic, analogous, complementary, split-complementary, triadic or tetradic scheme) decided with the user, 60-30-10 proportions, accent reserved for actions, WCAG contrast, never color alone; implemented once as tokens, used everywhere, no raw color values.
- Each delivered screen gets a short usability review in `docs/ux/` ([../templates/usability-review.md](../templates/usability-review.md)): main task, what a hurried user understands in 5 seconds, frictions found.
- Consumes the API exactly as the contract defines it; reviews (without modifying) the contract proposals that concern it.

## Developer (small team)

The implementation agent of a small team: backend, frontend and data, with the rules of both sections above and below (Krug, color-wheel harmony and usability reviews for screens; security, invariants and performance for the backend). Several developer tasks can run in parallel, each in its own worktree and branch, when their write paths are disjoint.

## Backend

One or more, per disjoint modules, named `backend` or `backend-<module>`. Each writes only in its modules.

- Domain, API, data, security.
- One of them is designated for **contract tasks** (API contract and migrations).

## All implementation agents

- Write their own unit tests, within their scope.
- Never modify scenarios or acceptance tests: if they think one is wrong, they report it to the orchestrator.
- Commit small, explicit commits on their task branch; never push, never merge.

## Definition of done

A task or request is done only when all hold (the first checks of each task are enforced by the stop gate when its agent hands back: everything committed, in scope, lint and unit tests green):

- scenarios green and conformance confirmed by the bdd agent;
- review approved (no blocking finding);
- unit and differential tests green;
- lint without errors;
- performance budgets respected;
- language rules respected;
- usability review written for any screen;
- documentation up to date.

## Choosing the model and effort

Adapt model and effort to each task; override the agent's default model at launch when needed (the Agent tool's `model` parameter takes an alias and wins over the definition's `model` field).

| Tier | Use for | Default alias in templates |
|---|---|---|
| Most capable | design, security, concurrency, contracts, sensitive reviews, spec review | `opus` |
| Intermediate | routine implementation, low-stakes review, scenarios | `sonnet` |
| Light | mechanical tasks: renames, translations, formatting | `haiku` |

At bootstrap, check the current model lineup and record the tier mapping in the registry policy (`model_tiers`). Justify every choice in the registry (`model`, `effort`, `model_rationale`).
