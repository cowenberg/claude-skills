# {{PRODUCT_NAME}}

{{ONE_PARAGRAPH_PRODUCT_SUMMARY}}

## Invariants (non-negotiable)

Full list and rationale: `docs/spec/README.md#invariants`.

- INV-1: {{INVARIANT}}
- INV-2: {{INVARIANT}}

## Stack

- {{SURFACE}}: {{TECHNOLOGY}} — `{{PATH}}/`
- Backend: {{TECHNOLOGY}} — `{{PATH}}/`
- Data: {{TECHNOLOGY}}
- Hosting: {{HOSTING}}

## Organization

This project uses the dev-orchestration skill: the main session is the orchestrator; subagents in `.claude/agents/` each write only in the paths of their task.

- Spec: `docs/spec/README.md` (index) — the written spec and `docs/decisions/` are the memory of the project.
- Tasks: `docs/agents/assignments.json` (view: `assignments.md`).
- Checks: `{{PYTHON}} .claude/hooks/run_suite.py all` must be green on the main branch.

## Language

Code, comments, commits, tests, docs: English. User-facing text: {{PRODUCT_LANGUAGE}}, in translation files. Talk to the user in their language.
