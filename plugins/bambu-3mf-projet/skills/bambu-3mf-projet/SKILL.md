---
name: "bambu-3mf-projet"
description: "Deliver a 3D-printable part as a ready-to-print Bambu Studio project (.3mf) with its settings already in place (printer, filament, profile, walls, infill), instead of a bare STL. Use whenever a part has to be designed, modeled (OpenSCAD…) or converted for printing on a Bambu Lab printer (A1 by default), or when the user asks for a .3mf, a Bambu Studio file or a \"ready-to-print\" part."
---

# Ready-to-print Bambu Studio project (.3mf)

> Status: work in progress. Generated projects have not yet been confirmed in Bambu Studio on a real part: remind the user to check the slicing, and when something does not work, tell the user.

For any part to print, deliver a **Bambu Studio .3mf project that already contains the right settings**, not just an STL: the user only has to open it, slice and print.

## Key rule
Bambu Studio rejects the settings of a 3MF that does not contain a complete `Metadata/project_settings.config` (~580 parameters) in the format of its own version: it reports an invalid configuration and loads the geometry only. Never build this file from scratch. **Always start from a .3mf project saved by Bambu Studio** and replace only the part and the requested settings.

## Skill files
In this skill's directory (the one that contains this `SKILL.md`):
- `modele_A1.3mf`: default template project (see "Default template project").
- `scripts/bambu_3mf_from_template.py`: builds the project. Python 3 only, no dependencies.

If the user attaches a .3mf project saved by their Bambu Studio, use it instead of the default template with `--template`. Ask for one if they use another printer, another Bambu Studio version or other filaments than the default template.

## Steps
1. Model the part and export it as STL **in its print orientation** (largest flat face on the bed, no overhangs: e.g. counterbores open upwards, never on the ceiling of a counterbore). Prefer exact facets (OpenSCAD, CadQuery…) to marching cubes: closed and light mesh.
2. Ask the user which AMS slot holds the filament to use, unless they already said.
3. Build the project (copy the script to the working directory if the skill directory is read-only):
   `python3 <skill directory>/scripts/bambu_3mf_from_template.py PART.stl OUTPUT.3mf --name NAME --extruder 3 --set wall_loops=6 ...`
   - `--extruder`: AMS slot (1 to 4 with the default template).
   - `--set`: only keys that already exist in the template's project_settings (the script rejects unknown keys). Useful values: `layer_height`, `wall_loops`, `top_shell_layers`, `bottom_shell_layers`, `sparse_infill_density` (e.g. `40%`), `sparse_infill_pattern` (e.g. `gyroid`), `ironing_type` (`no ironing` / `top` / `topmost` / `solid`), `enable_support` (`0`/`1`).
   - `--template OTHER.3mf`: template project supplied by the user.
4. Read the script output:
   - "WARNING: mesh is not closed": fix the part and run again, do not deliver.
   - "part too large": the part exceeds the template's build volume. Reorient or split it.
   - "personal data cleared": expected with a project supplied by the user, the script emptied those fields.
   - Check dimensions, triangle count, AMS slot and changed settings.
5. Send the .3mf to the user (with SendUserFile if available, otherwise by giving its path) and, if useful, the OpenSCAD source. Remind them to check the slicing before printing.

To check a project without building anything: `python3 .../bambu_3mf_from_template.py --audit PROJECT.3mf` lists the personal data found (account ID, printer address, API key, IP, email).

## Reference settings (functional PLA part)
6 walls; 6 solid top and bottom layers; 40 % gyroid infill; top surface ironing; no supports. These are the default template's settings. Hole tapped directly into the plastic: 5.4 mm pilot hole for a 1/4"-20 screw.

## Limits
- One part per project: the template contains a single object. For several parts on one plate, ask for a template with the same number of objects or adapt the script.
- The script keeps the template's printer, filaments and build plate.

## Default template project
`modele_A1.3mf`: Bambu Studio 02.08.02.61, Bambu Lab A1 0.4 nozzle, textured PEI plate, 4 × Bambu PLA Basic @BBL A1, 0.16mm Optimal @BBL A1 profile (6 walls, 6/6 solid layers, 40 % gyroid, top ironing). Part removed (empty mesh), no personal data. 14,879 bytes, SHA-256 `e4c6995def922cdec40f6937d40133c291ffbed003aedbbbe005b23454a5f84a`.
