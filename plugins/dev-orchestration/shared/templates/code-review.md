# Code review — {{TASK_ID}}

- **Branch:** `{{branch}}` · **Base:** `{{main}}` · **Commits:** {{first sha}}..{{last sha}}
- **Author agent:** {{agent}} · **Reviewer model:** {{model}} ({{why}})
- **Scope check:** {{registry_tool.py check-branch: OK | violations listed below}}
- **Verdict:** {{approved | changes requested}}

## Blocking

| # | File:line | Finding | Expected correction |
|---|---|---|---|
| B1 | `{{path}}:{{line}}` | | |

## To fix

| # | File:line | Finding | Expected correction |
|---|---|---|---|
| F1 | | | |

## Suggestions

| # | File:line | Suggestion |
|---|---|---|
| S1 | | |

## Checklist

- [ ] Security and invariants, including indirect leaks (ordering, counts, error messages, timing)
- [ ] Correctness: edge cases, concurrency, errors
- [ ] Clean Code: ≤ 3 parameters (real domain/value objects), ≤ 3 nesting levels, names, duplication, layers
- [ ] Performance: N+1, indexes, transactions, heavy dependencies, useless renders
- [ ] Contract respected exactly; task scope respected; language rules respected
- [ ] Unit tests meaningful
- [ ] Interface: approved design plan followed (frontend-design), Krug's principles, color-wheel harmony (palette tokens only, accent for actions, contrast ≥ 4.5:1, never color alone), basic accessibility, usability review present
