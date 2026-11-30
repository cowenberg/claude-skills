# bambu-3mf-projet

> **Work in progress.** The script is tested on sample meshes, but the projects it generates have not yet been opened and printed in Bambu Studio on a real part. Expect changes; always check the slicing before printing.

Skill for Claude: deliver a 3D-printable part as a **ready-to-print Bambu Studio project (.3mf)**, instead of a bare STL.

Bambu Studio only accepts the settings of a 3MF if it contains the complete project configuration (printer, filaments, profile, ~580 parameters) in the format of its version. Otherwise it loads the geometry only. The skill therefore starts from a real Bambu Studio project (bundled, without the part or any personal data) and replaces only the part, the AMS slot and the requested settings.

## Contents
- `skills/bambu-3mf-projet/SKILL.md`: the method Claude follows.
- `skills/bambu-3mf-projet/modele_A1.3mf`: the default template project.
- `skills/bambu-3mf-projet/scripts/bambu_3mf_from_template.py`: the script that builds the project (Python 3, no dependencies). It also checks that the mesh is closed and that the part fits the build volume, and clears personal data from a template project supplied by the user.

## Default template project
Bambu Studio 02.08.02.61 · Bambu Lab A1, 0.4 nozzle · textured PEI plate · 4 × Bambu PLA Basic @BBL A1 · 0.16mm Optimal @BBL A1 profile (6 walls, 6/6 solid layers, 40 % gyroid infill, top ironing).

For another printer, another Bambu Studio version or other filaments, attach a .3mf project saved by your Bambu Studio: the skill will use it as the template.

## Installation
**Claude Code**
```
/plugin marketplace add cowenberg/claude-skills
/plugin install bambu-3mf-projet@claude-skills
```
Update: `/plugin marketplace update claude-skills`.

**claude.ai / Claude app**: zip the `plugins/bambu-3mf-projet/skills/bambu-3mf-projet` folder and add it under Settings → Capabilities → Skills.

## Using the script directly
From `plugins/bambu-3mf-projet/`:
```
python3 skills/bambu-3mf-projet/scripts/bambu_3mf_from_template.py part.stl part.3mf --name part --extruder 1 --set wall_loops=4
python3 skills/bambu-3mf-projet/scripts/bambu_3mf_from_template.py --audit my_project.3mf
```

## Limits
- One part per project.
- Not affiliated with Bambu Lab. Always check the slicing before printing.

## License
MIT, see [LICENSE](../../LICENSE).
