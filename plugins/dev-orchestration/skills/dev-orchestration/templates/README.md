# Templates — install map

Copy each template to its destination during bootstrap (Procedure A, step 3), then replace every `{{PLACEHOLDER}}`. Templates are stack-agnostic: adapt paths, commands and tools to the project's stack, and delete what does not apply.

`{{SKILL_DIR}}` = the absolute directory of this skill (the folder holding `SKILL.md`), so agent definitions can point to the references.

| Template | Destination | Notes |
|---|---|---|
| `agents/spec-critic.md` | `.claude/agents/spec-critic.md` | |
| `agents/bdd.md` | `.claude/agents/bdd.md` | one per surface if needed (`bdd-<surface>`, add to `policy.acceptance_agents`) |
| `agents/reviewer.md` | `.claude/agents/reviewer.md` | |
| `agents/backend.md` | `.claude/agents/backend[-<module>].md` | one per disjoint module set; mark the one that owns contract tasks |
| `agents/frontend.md` | `.claude/agents/frontend-<surface>.md` | one per surface (web, mobile…) |
| `CLAUDE.md` | `CLAUDE.md` | keep it short |
| `spec/README.md` | `docs/spec/README.md` | index, invariants, glossary |
| `spec/domain.md` | `docs/spec/<domain>.md` | one per domain |
| `assignments.json` | `docs/agents/assignments.json` | then `registry_tool.py render` → `assignments.md` |
| `task-brief.md` | used in each Agent launch prompt | not copied |
| `decision.md` | `docs/decisions/YYYY-MM-DD-[tech-]<slug>.md` | per decision |
| `spec-review.md` | `docs/reviews/spec/<task-id>.md` | written by the spec-critic |
| `code-review.md` | `docs/reviews/code/<task-id>.md` | written by the reviewer |
| `usability-review.md` | `docs/ux/<screen>.md` | written by frontend agents |
| `release.md` | `docs/releases/<version>.md` | per test version |
| `hooks/settings.json` | `.claude/settings.json` | merge with an existing file; adjust the interpreter (`python3` / `python` / `py`) |
| `hooks/*.py`, `hooks/quality.json` | `.claude/hooks/` | adapt `quality.json` to the stack |
| `hooks/tests/` | `.claude/hooks/tests/` | must pass: `python .claude/hooks/run_suite.py hooks` |
| `ci/ci.yml` | `.github/workflows/ci.yml` | add the stack setup steps |
| `perf/budgets.json` | `perf/budgets.json` | numbers agreed with the user |
| `lint/ruff.toml` | merge into `pyproject.toml` (`[tool.ruff]`) or `ruff.toml` | Python |
| `lint/eslint.config.mjs` | `eslint.config.mjs` | JavaScript / TypeScript |
| `lint/detekt.yml` | `config/detekt.yml` | Kotlin |
| `lint/.swiftlint.yml` | `.swiftlint.yml` | Swift |
| `lint/.golangci.yml` | `.golangci.yml` | Go |
| `lint/analysis_options.yaml` | `analysis_options.yaml` | Dart / Flutter |

Also create `docs/decisions/`, `docs/reviews/spec/`, `docs/reviews/code/`, `docs/ux/`, `docs/releases/`, `spikes/` (each with a `.gitkeep` or README).

`features/`, `tests/acceptance/` and `tests/differential/` (BDD framework, differential harness) are set up by the **bdd agent** in a first `tooling` task: the scope guard blocks the orchestrator there on purpose. Install the hooks last, after the files the orchestrator writes itself, then run their tests.
