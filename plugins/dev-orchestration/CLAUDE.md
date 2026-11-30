# Plugin "dev-orchestration"

Generic skill: organizes software development as a team of specialized subagents coordinated by the main session, with quality rules enforced by hooks and CI. **Status: work in progress (0.x).**

## Structure
- `.claude-plugin/plugin.json`: plugin manifest (listed in the `claude-skills` marketplace at the repository root).
- `skills/dev-orchestration/SKILL.md`: short index — when to use, bootstrap procedure, request procedure, pointers.
- `skills/dev-orchestration/references/`: roles, workflow, conflicts and enforcement, clean code, testing, performance, documentation (loaded only when needed).
- `skills/dev-orchestration/scripts/`: `bootstrap.py` (installs the organization in a project), `smoke_test.py` (end-to-end check of the hooks in real Claude Code), and their tests.
- `skills/dev-orchestration/templates/`: agent definitions, docs templates, registry, hooks and their tests, CI workflow, lint configs. `templates/README.md` maps each template to its destination in a project.
- `README.md`: overview and installation.

## Rules
- All content is in English (see the root `CLAUDE.md`); the skill tells the orchestrator to speak the user's language.
- Keep the skill generic: no project, product, stack or user hard-coded.
- SKILL.md stays a short index; details go to `references/`.
- Hook scripts: Python standard library only, they must pass their own lint rules and tests:
  - `python -m unittest discover -s skills/dev-orchestration/templates/hooks/tests` (run from this plugin folder);
  - `python -m unittest discover -s skills/dev-orchestration/scripts/tests`;
  - `ruff check --config skills/dev-orchestration/templates/lint/ruff.toml skills/dev-orchestration/templates/hooks skills/dev-orchestration/scripts`;
  - after changing hooks, settings or agent templates: `python skills/dev-orchestration/scripts/smoke_test.py` (needs the `claude` CLI, costs a few cents).
- Check the current Claude Code docs (skills, subagents, hooks, settings) before changing formats.
- On every change, bump `version` in `plugin.json` (stay in 0.x while work in progress), commit, `git push`. Users update with `/plugin marketplace update claude-skills`.
