# Performance

## Principle

Performance aims for the optimum, but it is **measured**: each project sets numeric budgets and scripts or tests that check them, locally and in CI.

## Budgets

Set at bootstrap with the user, recorded in `perf/budgets.json` ([../templates/perf/budgets.json](../templates/perf/budgets.json)) and summarized in `docs/spec/README.md`. Typical metrics:

- API response time (p50/p95 per main route, on a seeded dataset of realistic size);
- queries per call (constant, not growing with the number of items);
- web page weight (JS/CSS transferred) and load metrics (LCP, INP, CLS);
- mobile app start time and binary size;
- memory for long lists.

The project's measurement scripts write `perf/measurements.json` (`{"metric": value}`); `check_budgets.py` compares it with the budgets and fails on any violation or missing measurement. Both run in the `perf` suite of `quality.json`.

## Generic means

- **No N+1**: a test counts the queries per call and fails when it grows with the data.
- Indexes on search and join columns; check query plans for the main queries.
- Short transactions; no network call inside a transaction.
- Compact responses: only the fields needed, pagination.
- HTTP caching and ETags, compression.
- No heavy client-side dependency without a measured reason (report it to the orchestrator first).
- Virtualized lists for long collections; optimistic updates where it is safe (and rolled back on error).

## Measure before optimizing

An optimization that hurts readability must be justified by a measurement (before/after in the review or a `tech-` decision). Without a measurement, readability wins.
