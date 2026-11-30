# Spec review — {{TASK_ID}}

- **Reviewed:** {{spec draft files | features/… scenario batch}} at commit {{sha}}
- **Against:** `docs/spec/README.md` (invariants, glossary), {{other domain files}}
- **Verdict:** {{ready to stabilize | not ready}}

## Blocking

| # | Location | Finding | Why it matters |
|---|---|---|---|
| B1 | {{file#R3 / scenario}} | {{contradiction, missing rule…}} | {{consequence}} |

## To clarify (questions for the user)

| # | Location | Question | Options | Recommendation |
|---|---|---|---|---|
| C1 | | | a) … b) … | |

## Suggestions

| # | Location | Suggestion |
|---|---|---|
| S1 | | |

## Checklist

- [ ] No contradiction with invariants and other domains
- [ ] Edge cases: later modification, concurrency, extreme values, deletion, permissions, time
- [ ] Every rule testable; every rule has acceptance criteria
- [ ] Impact analysis complete (spec, data, contract, screens, scenarios)
- [ ] Scenarios (if reviewed): faithful, complete, business language, tagged with their rule
