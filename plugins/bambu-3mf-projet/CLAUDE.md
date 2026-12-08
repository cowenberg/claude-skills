# Plugin "bambu-3mf-projet"

Claude Code plugin that delivers 3D-printable parts as ready-to-print Bambu Studio projects (.3mf). It is part of the `claude-skills` marketplace (see the `CLAUDE.md` at the repository root). Paths below are relative to `plugins/bambu-3mf-projet/`.

## Structure
- `.claude-plugin/plugin.json`: plugin manifest (version).
- `skills/bambu-3mf-projet/SKILL.md`: the skill (method; size and SHA-256 of the template project).
- `skills/bambu-3mf-projet/modele_A1.3mf`: the bundled template project (single filament).
- `tests/fixtures/modele_A1_4slots_02.08.3mf`: a 4-slot template used only by the tests that cover several AMS slots.
- `skills/bambu-3mf-projet/scripts/bambu_3mf_from_template.py`: the script (Python 3 only). Commands: `build`, `check` (slices with Bambu Studio's command line), `audit` (personal data), `make-template`.
- `tests/test_bambu_3mf.py`: unittest suite; the Bambu Studio slicing test is skipped when Bambu Studio is not installed. There is no CI for now: the tests run locally only.
- `README.md`: plugin overview and installation.

## Rules
- Never commit personal data: before any commit, `audit` the template project (empty `DesignerUserId`, no serial number, IP address, access code or attachment).
- After changing the bundled template project, recompute its SHA-256 and size and update them in `SKILL.md` and in `TEMPLATE_SHA256` in the tests. `make-template` prints both.
- Run the tests before every commit, with Bambu Studio installed when possible: the slicing test is the only proof that Bambu Studio accepts the generated projects.

## Publishing an update
1. Update the content (`SKILL.md`, script, tests, `README.md`…) and run the tests: `python -m unittest discover -s plugins/bambu-3mf-projet/tests -v` from the repository root.
2. If the bundled template project changes: build it with `make-template` from a project saved in Bambu Studio, check the `audit`, then update its SHA-256 and size in `SKILL.md` and the tests.
3. Bump `version` in `.claude-plugin/plugin.json` (x.y.z+1 for a fix, x.y+1.0 for a new feature, x+1.0.0 when the script's command line changes).
4. Commit on a `bambu-3mf-projet/<topic>` branch and push it, following "Working on the repository" in the root `CLAUDE.md`; merge into `main` when the user asks.
5. Users get the update with `/plugin marketplace update claude-skills`.
