#!/usr/bin/env python3
"""Compare performance measurements with the project's budgets.

Usage: python .claude/hooks/check_budgets.py BUDGETS_JSON MEASUREMENTS_JSON

BUDGETS_JSON:      {"budgets": [{"metric": "api.list.p95_ms", "max": 200, "description": "..."}]}
                   ("min" is also accepted, for throughput-like metrics)
MEASUREMENTS_JSON: {"api.list.p95_ms": 143.2, ...}   written by the project's measurement scripts

A budget with no measurement fails: an unmeasured budget is not respected.
Exit 0 = all budgets respected, 1 = at least one violation.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path


def violation(budget: dict, measurements: dict) -> str | None:
    metric = budget["metric"]
    value = measurements.get(metric)
    if value is None:
        return f"{metric}: no measurement"
    if "max" in budget and value > budget["max"]:
        return f"{metric}: {value} > max {budget['max']}"
    if "min" in budget and value < budget["min"]:
        return f"{metric}: {value} < min {budget['min']}"
    return None


def check(budgets: list[dict], measurements: dict) -> list[str]:
    return [problem for problem in (violation(b, measurements) for b in budgets) if problem]


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    budgets = json.loads(Path(argv[0]).read_text(encoding="utf-8"))["budgets"]
    measurements = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
    problems = check(budgets, measurements)
    for problem in problems:
        print(f"[budgets] FAIL {problem}", file=sys.stderr)
    print(f"[budgets] {len(budgets) - len(problems)}/{len(budgets)} budgets respected")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
