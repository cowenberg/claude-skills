# Task brief — {{TASK_ID}}: {{title}}

<!-- Prompt for the Agent launch. The agent starts with no knowledge of the conversation:
     everything it needs is here or in the files cited. Keep it in English. -->

**Agent:** {{agent}} · **Model / effort:** {{model}} / {{effort}} ({{why}}) · **Circuit:** {{full | light | express}}
**Branch:** `{{task/<id>-<slug>}}` — first command in your worktree: `git switch -c {{branch}}`
**You may write only:** {{write_paths}}

## Goal

{{One or two sentences: the outcome, in business terms.}}

## Read first

- Spec: {{docs/spec/<domain>.md#R…}} (only these rules), invariants in `docs/spec/README.md`
- Contract: {{path, frozen at commit …}} {{or "not involved"}}
- Scenarios to make pass: {{features/<file>.feature — scenarios or tags}}
- Related decisions: {{docs/decisions/…}}

## Constraints

- {{technical or product constraints, things not to do}}
- Anything outside your write paths, the contract or the spec that must change: stop and report it.
- Anything unclear, ambiguous or undecided: do not guess — stop with `Task {{TASK_ID}} — BLOCKED: <question>` and the question block (`{{KIT_DIR}}/templates/question.md`); the user decides.

## Done when

- [ ] {{scenarios listed above green}}
- [ ] unit tests for {{…}} written and green
- [ ] lint clean; budgets respected ({{metrics concerned}})
- [ ] {{usability review docs/ux/<screen>.md — frontend only}}
- [ ] everything committed on the task branch, nothing left uncommitted (not pushed)

## Report back

First line, exactly: `Task {{TASK_ID}} — DONE` or `Task {{TASK_ID}} — BLOCKED: <reason>` (a hook checks DONE: committed, in scope, lint and unit tests green). Then: files changed, test status, open questions or spec gaps, anything needed outside your scope.
