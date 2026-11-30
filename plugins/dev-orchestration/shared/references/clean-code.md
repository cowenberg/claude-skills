# Clean Code

Robert C. Martin's principles, with two strengthened rules. Lint enforces what it can; the reviewer checks the rest.

## Rule 1 — At most three parameters

At most **three parameters** per function, method or constructor (`self`, `cls` and `this` do not count).

- Beyond that, pass an object — preferably a **domain object or a reusable value object**, never a structure created on the spot just to get around the rule.
- Data structures (dataclasses, validation models, value objects, records) are built with named fields; their constructor is exempt.
- Framework-imposed entry points (route handlers, DI constructors, callbacks) group their dependencies in injected objects. An unavoidable exception is commented with the reason.

## Rule 2 — At most three nesting levels

At most **three nesting levels** in a function body: conditions, loops, context managers, error handling, pattern matching, nested functions.

- Beyond that: guard clauses, early return, extraction into well-named functions.
- For an interface, the rule applies to the logic; markup depth is controlled by splitting into small components.

## The rest of Clean Code

- Names that reveal intent; no abbreviations a newcomer would not understand.
- Short functions with a single responsibility; one level of abstraction per function.
- No duplication.
- No comment that compensates for obscure code; comments explain *why*, not *what*.
- Separated layers: domain, application, infrastructure; the domain does not depend on frameworks or I/O.
- Explicit errors: no silent failure, no error code mixed with data, no catch-all without a reason.
- Readable tests: one behavior per test, arrange/act/assert, explicit names.

## Tool mapping

Verify each rule name and option against the installed tool version at bootstrap, and test it on a sample that should fail. Templates: [../templates/lint/](../templates/lint/).

| Stack | Parameters | Nesting | Notes |
|---|---|---|---|
| Python — ruff | `PLR0913` with `lint.pylint.max-args = 3`; `PLR0917` with `max-positional-args = 3` (preview) | `PLR1702` with `max-nested-blocks = 3` (preview) | Preview rules need `preview = true` and `explicit-preview-rules = true`. Checked with ruff 0.17.6: 4 parameters flagged, `self` not counted, a 4th nested block flagged. Also `C901` (complexity). |
| Java — Checkstyle | `ParameterNumber` `max = 3` (`ignoreOverriddenMethods`) | `NestedIfDepth`, `NestedForDepth`, `NestedTryDepth` with `max = 2` (levels allowed inside the outermost one) | No single check for mixed nesting (an `if` in a `for` in a `try`): the reviewer checks it. Records are exempt by construction. Template: `checkstyle.xml`. |
| JavaScript / TypeScript — ESLint (Vue, React) | `max-params: ["error", 3]` (TS: `@typescript-eslint/max-params` with `countVoidThis: false`) | `max-depth: ["error", 3]`, `max-nested-callbacks: ["error", 3]` | `complexity` as a complement. |
| Kotlin — detekt | `LongParameterList` (`functionThreshold: 4`, `constructorThreshold: 4`, `ignoreDataClasses: true`) | `NestedBlockDepth` (`threshold: 4`) | detekt thresholds trigger at "≥ threshold", hence 4 for a maximum of 3. |
| Swift — SwiftLint | `function_parameter_count` (`warning: 3`, `error: 3`) | no control-flow nesting rule (`nesting` is about types) | `cyclomatic_complexity`; nesting checked by the reviewer. |
| Go — golangci-lint (v2) | `revive` `argument-limit` `[3]` | `revive` `max-control-nesting` `[3]`, `nestif` | |
| Dart / Flutter | no built-in rule in `package:lints` | no built-in rule | DCM (`number-of-parameters`, `maximum-nesting-level`) is a paid tool: ask the user; otherwise the reviewer checks both rules. |

Whatever the tool does not cover is checked by the reviewer, who also judges what lint cannot: whether a parameter object is a real domain concept or a bag made to pass the rule.
