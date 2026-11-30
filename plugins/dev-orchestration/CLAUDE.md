# Plugin "dev-orchestration"

Generic skill (Windows only for now; Linux and macOS untested): organizes software development as a team of specialized subagents coordinated by the main session, with quality rules enforced by hooks and CI. **Status: work in progress (0.x).**

## Structure
- `.claude-plugin/plugin.json`: plugin manifest (listed in the `claude-skills` marketplace at the repository root).
- `skills/full-team/SKILL.md`, `skills/small-team/SKILL.md`: the two manual commands (`disable-model-invocation: true`). **Generated** from `shared/skill-source/SKILL.md.template` and `teams.json` by `python shared/scripts/build_skills.py`: edit the source, never the generated files (a test fails when they are out of date).
- `shared/presets/`: stack presets used by `bootstrap.py --stack` (one JSON per stack).
- `shared/references/`: roles, workflow, conflicts and enforcement, clean code, testing, performance, documentation (loaded only when needed).
- `shared/scripts/`: `bootstrap.py` (installs the organization in a project, including a copy of the references in `.claude/dev-orchestration/`), `smoke_test.py` (hooks end to end in real Claude Code), `invocation_test.py` (the commands load their skill, nothing triggers automatically), and their tests.
- `shared/templates/`: agent definitions, docs templates, registry, hooks and their tests, CI workflow, lint configs. `templates/README.md` maps each template to its destination in a project.
- `README.md`: overview and installation.

## Rules
- All content is in English (see the root `CLAUDE.md`); the skill tells the orchestrator to speak the user's language.
- Keep the skill generic: no project, product, stack or user hard-coded.
- Each SKILL.md stays a short index; details go to `shared/references/`.
- Hook scripts: Python standard library only, they must pass their own lint rules and tests:
  - `python -m unittest discover -s shared/templates/hooks/tests` (run from this plugin folder);
  - `python -m unittest discover -s shared/scripts/tests` (includes static checks of both skills);
  - `ruff check --config shared/templates/lint/ruff.toml shared/templates/hooks shared/scripts`;
  - after changing hooks, settings or agent templates: `python shared/scripts/smoke_test.py`; after changing a SKILL.md: `python shared/scripts/invocation_test.py` (both need the `claude` CLI and cost a few cents).
- Check the current Claude Code docs (skills, subagents, hooks, settings) before changing formats.
- On every change, bump `version` in `plugin.json` (stay in 0.x while work in progress), commit, `git push`. Users update with `/plugin marketplace update claude-skills`.
