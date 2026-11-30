# Templates — install map

**Do not copy these by hand:** `scripts/bootstrap.py` installs them (started by `/full-team` or `/small-team`), never overwriting existing files, and fills `{{KIT_DIR}}` (`.claude/dev-orchestration`, the project's copy of the references and report templates the agents read; refresh it after a plugin update with `--update-kit`). Hooks are wired per machine by `.claude/hooks/ensure_hooks.py` (into `.claude/settings.local.json`, never committed). Its report lists the other `{{PLACEHOLDERS}}`, which the orchestrator fills with the user. This table says where each template goes and what to adapt afterwards.

| Template | Destination | Installed | Adapt afterwards |
|---|---|---|---|
| `agents/spec-critic.md` | `.claude/agents/spec-critic.md` | full team | — |
| `agents/bdd.md` | `.claude/agents/bdd.md` | always | one per surface if needed (`bdd-<surface>`, add to `policy.acceptance_agents`) |
| `agents/reviewer.md` | `.claude/agents/reviewer.md` | always | — (project memory in `.claude/agent-memory/reviewer/`) |
| `agents/backend.md` | `.claude/agents/<name>.md` | full team, one per `--backend` | modules, paths, stack; mark the contract owner |
| `agents/frontend.md` | `.claude/agents/frontend-<surface>.md` | full team, one per `--frontend` | paths, stack |
| `agents/developer.md` | `.claude/agents/developer.md` | small team | stack |
| `CLAUDE.md` | `CLAUDE.md` | always | product, invariants, stack, product language — keep it short |
| `spec/README.md` | `docs/spec/README.md` | always | domains, invariants, actors, glossary, budgets |
| `spec/domain.md` | `docs/spec/<domain>.md` | by the orchestrator, per domain | — |
| `assignments.json` | `docs/agents/assignments.json` | always (with `policy.team`) | `model_tiers` after checking the current models |
| `hooks/settings.json` | `.claude/settings.json` | always (shared permissions, merged into an existing file) | — |
| `hooks/hooks.json` + `hooks/ensure_hooks.py` | `.claude/hooks/` → wired into `.claude/settings.local.json` | always, per machine | — (re-run `ensure_hooks.py` on each machine; the skills do it at every session) |
| `hooks/*.py`, `hooks/quality.json`, `hooks/tests/` | `.claude/hooks/` | always | `quality.json`: `on_write` checks (lint), `on_stop` checks (unit tests of the touched modules, used by the stop gate) and `suites` for the stack (`{python}` for Python commands, `{files}` for the changed files) |
| `gitignore` | `.gitignore` | always (lines merged) | add the stack's generated files |
| `ci/ci.yml` | `.github/workflows/ci.yml` | always | stack setup steps, services; check action versions |
| `perf/budgets.json` | `perf/budgets.json` | always | numbers agreed with the user |
| `lint/ruff.toml` | `ruff.toml` (or merge into `pyproject.toml` as `[tool.ruff]`) | `--lint python` | — |
| `lint/eslint.config.mjs` | `eslint.config.mjs` | `--lint typescript` | — |
| `lint/detekt.yml` | `config/detekt.yml` | `--lint kotlin` | — |
| `lint/.swiftlint.yml` | `.swiftlint.yml` | `--lint swift` | — |
| `lint/.golangci.yml` | `.golangci.yml` | `--lint go` | — |
| `lint/analysis_options.yaml` | `analysis_options.yaml` | `--lint dart` | DCM is paid: ask the user |
| `task-brief.md` | prompt of each Agent launch | not copied | — |
| `decision.md` | `docs/decisions/YYYY-MM-DD-[tech-]<slug>.md` | not copied (folder created) | per decision |
| `spec-review.md`, `code-review.md` | `docs/reviews/{spec,code}/<task-id>.md` | not copied (folders created) | written by the reviewing agents |
| `usability-review.md` | `docs/ux/<screen>.md` | not copied (folder created) | written by frontend agents / developer |
| `release.md` | `docs/releases/<version>.md` | not copied (folder created) | per test version |

`.claude/dev-orchestration/VERSION` records the plugin version; `bootstrap.py <project> --check-version` compares it with the installed plugin, and `--upgrade` refreshes the kit and the hook scripts without touching project files.

The bootstrap also creates `docs/decisions/`, `docs/reviews/spec/`, `docs/reviews/code/`, `docs/ux/`, `docs/releases/`, `spikes/` and renders `docs/agents/assignments.md`.

`features/`, `tests/acceptance/` and `tests/differential/` (BDD framework, differential harness) are set up by the **bdd agent** in a first `tooling` task (already in the registry as T1): the scope guard blocks the orchestrator there on purpose.
