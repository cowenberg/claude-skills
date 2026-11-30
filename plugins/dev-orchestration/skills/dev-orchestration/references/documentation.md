# Documentation and language

## Language

| What | Language |
|---|---|
| Code, identifiers, comments, commits, branch names | English |
| Scenarios, tests, documentation, spec, decisions, reviews, release notes | English |
| Agent definitions, CLAUDE.md, registry | English |
| Text visible to the product's users | the product's language, in translation files with English keys |
| Conversation with the user | the user's language |

## CLAUDE.md

Short (a few dozen lines; template [../templates/CLAUDE.md](../templates/CLAUDE.md)): product summary, non-negotiable invariants, stack, pointers to the spec and the organization. It is loaded in every session and every subagent: nothing that does not serve everyone.

## Tree

```
CLAUDE.md
docs/
  spec/
    README.md            index, invariants, glossary, budgets summary
    <domain>.md          one file per domain
  decisions/
    YYYY-MM-DD-<slug>.md         product decisions
    YYYY-MM-DD-tech-<slug>.md    technical decisions
  reviews/
    spec/<task-id>.md    spec-critic reports
    code/<task-id>.md    reviewer reports
  ux/<screen>.md         usability reviews
  releases/<version>.md  test version notes
  agents/
    assignments.json     task registry (source)
    assignments.md       generated view
features/                Gherkin scenarios
spikes/                  throwaway prototypes (never imported by production code)
perf/                    budgets and measurement scripts
```

## Spec by domain

- `docs/spec/README.md` ([../templates/spec/README.md](../templates/spec/README.md)) holds the index of domains, the project invariants (numbered `INV-n`), the glossary and the performance budgets summary.
- One file per domain ([../templates/spec/domain.md](../templates/spec/domain.md)) with numbered rules (`R1`, `R2`…) and acceptance criteria. Scenarios tag the rule they cover (`@spec-<domain>-R<n>`).
- Each task brief cites only the useful files; two changes in different domains do not touch the same file.

## Decisions

`docs/decisions/` ([../templates/decision.md](../templates/decision.md)): date, originating request, decision, alternatives rejected and why, consequences. Technical decisions use the `tech-` prefix. Record a decision when it is made, not later.

## Agent definitions

Each agent definition points only to the sections of this skill and of the spec useful to its role (for example the reviewer → clean-code, performance, the spec invariants; the bdd agent → testing).
