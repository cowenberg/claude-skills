# Testing

## Contents
- [BDD in two stages](#bdd-in-two-stages)
- [Differential tests of invariants](#differential-tests-of-invariants)
- [Concurrency tests](#concurrency-tests)
- [Unit tests](#unit-tests)
- [Layout and suites](#layout-and-suites)

## BDD in two stages

1. **Scenarios** — Gherkin in business language, written by the bdd agent as soon as the spec is stabilized, independent of the contract. No URL, field name, table or widget: only what the user and the business see.
2. **Step definitions** — written once the contract is frozen, binding the scenarios to the API or UI.

- The scenarios are the **source of truth for behavior**. Implementation agents make them pass and never edit them; if one looks wrong, they report it.
- Each scenario cites the spec rule it covers (tag `@spec-<domain>-R<n>`, invariants `@inv-<n>`). `spec_coverage.py` (suite `coverage`, in CI) fails when a rule or invariant has no scenario, or when a tag points to a rule that no longer exists.
- The spec-critic reviews each batch of scenarios against the spec.
- Choose tooling by stack and check its current docs: for example pytest-bdd (Python), Cucumber/`@cucumber/cucumber` or playwright-bdd (JS/TS), Playwright for web end-to-end, the end-to-end tool suited to the mobile stack (for example Flutter `integration_test`, Maestro, Detox). Link each end-to-end journey explicitly to the scenario it implements.

```gherkin
@spec-tickets-R4
Scenario: A customer does not see internal notes on their ticket
  Given a customer has opened a ticket
  And a support agent has added an internal note to it
  When the customer views their ticket
  Then they see the ticket's public messages only
```

## Differential tests of invariants

For every invariant of the form **"information X must never be observable by actor A"**:

1. Build two (or more) states that differ **only** by X.
2. Run **the same calls** as actor A on each state.
3. Require **identical responses**: fields, ordering, counts, status codes, error codes and messages, pagination. Only explicitly variable elements (timestamps, generated ids, signatures) are neutralized, through a declared normalization list.
4. Optionally compare response times statistically when timing could leak X.

Rules:

- Every new route, query, event or tool exposed to actor A is **added to the harness by default**; the harness fails when an exposed endpoint is not covered (compare the route table with the harness's list).
- The harness lives in `tests/differential/`, owned by the bdd agent.

Sketch (adapt to the stack):

```python
def assert_invisible_to(actor, calls, states, normalize):
    """Same calls by `actor` on states differing only by the hidden information."""
    observations = [[normalize(call(actor, state)) for call in calls] for state in states]
    first = observations[0]
    for other in observations[1:]:
        assert other == first, diff(first, other)
```

## Concurrency tests

Every rule that must be **atomic** (unique claims such as one seat or one username, counters, stock, idempotent operations) gets a concurrency test: N parallel clients attempt the conflicting action; exactly the allowed number succeed, the others get the specified error, and the final state is consistent. Run with real parallelism against the real storage engine, not mocks.

## Unit tests

Written by each implementation agent within its scope: domain rules, edge cases, error paths. Fast, no network; run by the post-write hook for the module touched.

## Layout and suites

| Folder | Owner | Suite in `quality.json` |
|---|---|---|
| `features/` | bdd | `acceptance` |
| `tests/acceptance/` (step definitions, end-to-end) | bdd | `acceptance` |
| `tests/differential/` | bdd | `differential` |
| module test folders (`tests/unit/`, `src/**/__tests__`, `test/`…) | the module's implementation agent | `unit` |
| `.claude/hooks/tests/` | orchestrator | `hooks` |

All suites run after every integration (`run_suite.py all`) and in CI.
