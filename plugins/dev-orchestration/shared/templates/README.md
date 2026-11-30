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
| `lint/analysis_options.yaml` | `analysis_options.yaml` | `--lint dart` or `--stack flutter` | DCM is paid: ask the user |
| `lint/eslint.vue.config.mjs`, `lint/eslint.react.config.mjs` | `<component>/eslint.config.mjs` | `--stack vue` / `--stack react` | — |
| `lint/checkstyle.xml` | `<component>/checkstyle.xml` | `--stack java-spring` | — |
| `task-brief.md` | prompt of each Agent launch | not copied | — |
| `decision.md` | `docs/decisions/YYYY-MM-DD-[tech-]<slug>.md` | not copied (folder created) | per decision |
| `spec-review.md`, `code-review.md` | `docs/reviews/{spec,code}/<task-id>.md` | not copied (folders created) | written by the reviewing agents |
| `usability-review.md` | `docs/ux/<screen>.md` | not copied (folder created) | written by frontend agents / developer |
| `release.md` | `docs/releases/<version>.md` | not copied (folder created) | per test version |

`.claude/dev-orchestration/VERSION` records the plugin version; `bootstrap.py <project> --check-version` compares it with the installed plugin, and `--upgrade` refreshes the kit and the hook scripts without touching project files.

## Stack presets

`--stack <component>=<preset>` (one per component, each in its own folder; `--stack <preset>` alone puts a single component at the project root). Presets live in `shared/presets/`:

| Preset | Kind | Lint (Clean Code limits) | On write | When the agent stops | CI setup |
|---|---|---|---|---|---|
| `python` | backend | ruff (`ruff.toml`) | ruff | pytest `tests/unit` | setup-python, `.venv` + `requirements-dev.txt` |
| `node-ts` | backend | ESLint + typescript-eslint | eslint | vitest related, tsc | setup-node, `npm ci` |
| `java-spring` | backend | Checkstyle (`checkstyle.xml`) | — (Maven too slow per write) | checkstyle, `./mvnw test` | setup-java |
| `vue` | frontend | ESLint + eslint-plugin-vue | eslint | vitest related, vue-tsc | setup-node, `npm ci` |
| `react` | frontend | ESLint + react-hooks | eslint | vitest related, tsc | setup-node, `npm ci` |
| `flutter` | frontend | `analysis_options.yaml` | dart analyze | flutter test `test/unit` | flutter-action, `pub get` |

Each command runs in its component folder (`cwd` in `quality.json`); `{venv_python}` is the project's `.venv` interpreter; `./mvnw`-style wrappers are looked up in the component folder. In a full team each component gets its own agent (`backend-<component>` or `frontend-<component>`, with its folder as write area); in a small team the developer's definition lists the stacks. The report also gives the BDD tooling suggested per stack. A stack without a preset: `--backend` / `--frontend` / `--lint`, then adapt `quality.json` and CI by hand. To add a preset, copy one of `shared/presets/*.json`.

The bootstrap also creates `docs/decisions/`, `docs/reviews/spec/`, `docs/reviews/code/`, `docs/ux/`, `docs/releases/`, `spikes/` and renders `docs/agents/assignments.md`.

`features/`, `tests/acceptance/` and `tests/differential/` (BDD framework, differential harness) are set up by the **bdd agent** in a first `tooling` task (already in the registry as T1): the scope guard blocks the orchestrator there on purpose.
