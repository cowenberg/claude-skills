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
- Checks: `python .claude/hooks/run_suite.py all` must be green on the main branch (`python`, `py -3` or `python3`: whichever works on the machine; hooks are wired per machine by `.claude/hooks/ensure_hooks.py`).
- Unclear points: nobody guesses. Agents stop with `BLOCKED: <question>`; the orchestrator answers only from the written spec, decisions, contract or brief, otherwise it asks the user, who decides.
- Boundary: all work stays inside this project. Nothing outside it is created or changed: no global installs, no user or system configuration, no other folders.

## Language

Code, comments, commits, tests, docs: English. User-facing text: {{PRODUCT_LANGUAGE}}, in translation files. Talk to the user in their language.
