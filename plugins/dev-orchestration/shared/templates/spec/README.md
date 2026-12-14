# Specification — index

Owner: orchestrator. Stabilized changes only; drafts live in the task until the user agrees.

## Domains

| Domain | File | Summary |
|---|---|---|
| {{domain}} | [{{domain}}.md]({{domain}}.md) | {{one line}} |

## Invariants

Non-negotiable rules that hold across all domains. Each one is covered by scenarios and, when it is about information hidden from an actor, by differential tests (`tests/differential/`).

| Id | Invariant | Why | Covered by |
|---|---|---|---|
| INV-1 | {{e.g. "Information X is never observable by actor A, directly or indirectly (ordering, counts, errors, timing)."}} | {{reason}} | `@inv-1` scenarios, differential harness |

## Actors

| Actor | Description | Can | Cannot |
|---|---|---|---|
| {{actor}} | | | |

## Glossary

| Term | Meaning | Not to be confused with |
|---|---|---|
| {{term}} | | |

## Visual identity

For a product with a user interface: the design plan approved by the user ({{link to docs/decisions/…-design-plan.md}}) — palette and harmony scheme, typefaces and their roles, layout concept, principles. Implemented as design tokens in {{path}}.

## Performance budgets

Summary; the numbers live in `perf/budgets.json`.

| Metric | Budget |
|---|---|
| {{metric}} | {{value}} |

## Scope of the current version

- In: {{…}}
- Out (later): {{…}}
