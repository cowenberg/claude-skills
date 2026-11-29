# Plugin "bambu-3mf-projet"

Claude Code plugin that delivers 3D-printable parts as ready-to-print Bambu Studio projects (.3mf). It is part of the `claude-skills` marketplace (see the `CLAUDE.md` at the repository root). Paths below are relative to `plugins/bambu-3mf-projet/`.

## Structure
- `.claude-plugin/plugin.json`: plugin manifest (version).
- `skills/bambu-3mf-projet/SKILL.md`: the skill (method; size and SHA-256 of the template project).
- `skills/bambu-3mf-projet/modele_A1.3mf`: the bundled template project.
- `skills/bambu-3mf-projet/scripts/bambu_3mf_from_template.py`: the script (Python 3 only; `--audit` looks for personal data in a .3mf).
- `README.md`: plugin overview and installation.

## Rules
- Never commit personal data: before any commit, check that no non-empty `DesignerUserId`, serial number, IP address or printer access code appears in the template project.
- After changing the bundled template project, recompute its SHA-256 and size and update them in `SKILL.md`.

## Publishing an update
1. Update the content (`SKILL.md`, `README.md`…).
2. If the bundled template project changes: check that it contains no personal data (empty `DesignerUserId`, no serial number, IP address or access code; `python3 skills/bambu-3mf-projet/scripts/bambu_3mf_from_template.py --audit skills/bambu-3mf-projet/modele_A1.3mf` helps), then recompute its SHA-256 and size and update them in `SKILL.md`.
3. Bump `version` in `.claude-plugin/plugin.json` (1.0.0 → 1.0.1 for a fix, 1.1.0 for a new feature).
4. `git add`, commit with a clear message, then `git push`.
5. Users get the update with `/plugin marketplace update claude-skills`.
