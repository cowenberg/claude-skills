---
name: "bambu-3mf-projet"
description: "Deliver 3D-printable parts as a ready-to-print Bambu Studio project (.3mf) with their settings already in place (printer, filament, profile, walls, infill), instead of a bare STL: one part, several copies, or several parts each with its own settings and AMS slot. Use whenever a part has to be designed, modeled (OpenSCAD…) or converted for printing on a Bambu Lab printer (A1 by default), when the user asks for a .3mf, a Bambu Studio file or a \"ready-to-print\" part, or wants to turn one of their Bambu Studio projects into a reusable template."
---

# Ready-to-print Bambu Studio project (.3mf)

> Status: work in progress. Projects are confirmed by slicing them with Bambu Studio's command line when it is installed, but have not yet been printed on a real part: remind the user to check the slicing, and when something does not work, tell the user.

For any part to print, deliver a **Bambu Studio .3mf project that already contains the right settings**, not just an STL: the user only has to open it, check the slicing and print.

## Key rule
Bambu Studio rejects the settings of a 3MF that does not contain a complete `Metadata/project_settings.config` (~580 parameters) in the format of its own version: it reports an invalid configuration and loads the geometry only. Never build this file from scratch. **Always start from a .3mf project saved by Bambu Studio** (the bundled template or one from the user) and change only the parts and the requested settings, with the script below.

## Skill files
In this skill's directory (the one that contains this `SKILL.md`):
- `modele_A1.3mf`: default template project (see "Default template project").
- `scripts/bambu_3mf_from_template.py`: builds, checks and audits projects, and makes templates. Python 3 only, no dependencies. Run it with `python3` (`python` on Windows); copy it to the working directory if the skill directory is read-only.

Below, `SCRIPT` stands for `<skill directory>/scripts/bambu_3mf_from_template.py`.

## Building a project
1. Model each part and export it as STL **in its print orientation** (largest flat face on the bed, no overhangs: e.g. counterbores open upwards, never on the ceiling of a counterbore). Prefer exact facets (OpenSCAD, CadQuery…) to marching cubes: closed and light mesh.
2. Ask the user which AMS slot holds each filament to use, unless they already said.
3. Build:
   - One part: `python3 SCRIPT build OUTPUT.3mf --stl PART.stl --name NAME --extruder 3 --set wall_loops=6`
   - Several copies with the same settings: add `--copies N` (named `NAME-1`, `NAME-2`…).
   - Several parts, or copies with **different settings or slots**: write a `PARTS.json` and run `python3 SCRIPT build OUTPUT.3mf --parts PARTS.json`:
     ```json
     {"settings": {"layer_height": "0.2"},
      "parts": [
        {"stl": "bracket.stl", "name": "bracket-light", "extruder": 1, "settings": {"wall_loops": "2", "sparse_infill_density": "15%"}},
        {"stl": "bracket.stl", "name": "bracket-strong", "extruder": 3, "settings": {"wall_loops": "6", "sparse_infill_density": "60%"}},
        {"stl": "clip.stl", "name": "clip", "copies": 4}
      ]}
     ```
     `stl` paths are relative to the JSON file. Top-level `settings` (and `--set`) apply to the whole project; a part's `settings` apply to that part only (print settings such as walls, infill, layer height, ironing, supports; printer and filament settings are project-wide). Every part entry can have `copies`.
   - Options: `--template OTHER.3mf` (user's template), `--spacing MM` (gap between parts, default 10), `--title`, `--no-thumbnail`, `--no-check`.
   - Default finish: every project gets ironing of all top surfaces at 15 % flow and 0.08 mm line spacing (see "Reference settings"); it shows in `project settings changed`.
   - Settings must be keys that already exist in the template's project settings, with a value of the same kind (whole number, number, percentage); the script refuses anything else. Useful keys: `layer_height`, `wall_loops`, `top_shell_layers`, `bottom_shell_layers`, `sparse_infill_density` (e.g. `40%`), `sparse_infill_pattern` (e.g. `gyroid`), `ironing_type` (`no ironing` / `top` / `topmost` / `solid`), `enable_support` (`0`/`1`), `brim_type`.
4. Read the script output:
   - `ERROR: ...`: nothing was written; fix the request (unknown key, wrong value type, part too large, parts do not fit on one plate…).
   - `WARNING: ... mesh is not closed`: fix the part and run again, do not deliver.
   - Other `WARNING`s (overhangs, small contact with the plate, tall part on a small base, suspicious units, inverted normals): reorient or fix the part, or change settings (`enable_support=1`, a brim), and tell the user what you chose.
   - `NOTE: N AMS slots on one plate`: the A1 swaps filament on every layer where the slots alternate, so the plate takes far longer and purges more filament (e.g. three 45 mm brackets: about 20 h on three slots instead of about 2 h 15 on one). Tell the user the time Bambu Studio reports and offer one slot, or one plate per slot, unless they want the colours. The script keeps the prime tower on the plate and the parts away from it.
   - `personal data cleared`: expected with a project supplied by the user.
   - `Bambu Studio check: OK, ...`: Bambu Studio sliced the project; give the user the print time and filament per slot it reports. `REJECTED` or `FAILED`: do not deliver; fix and rebuild. `skipped`: Bambu Studio is not installed here; say that the project was not sliced.
5. Send the .3mf to the user (with SendUserFile if available, otherwise by giving its path), with the list of parts, their slots and own settings, and, if useful, the OpenSCAD source. Remind them to check the slicing before printing.

## Other commands
- `python3 SCRIPT check PROJECT.3mf`: slice any project with Bambu Studio and report time, filament and errors.
- `python3 SCRIPT audit PROJECT.3mf`: list personal data (account ID, printer address, API key, IP, email, attached files). Exit code 1 when something is found.
- `python3 SCRIPT make-template PROJECT.3mf TEMPLATE.3mf`: turn a project the user saved in Bambu Studio into a clean, reusable template (parts, thumbnails, slicing results, attachments and personal data removed; printer, filaments, plate and settings kept). Use it when the user has another printer, other filaments or a newer Bambu Studio: ask them to save any project with the right printer, filaments and process, run `make-template`, then build with `--template TEMPLATE.3mf`. It prints the printer, process, filament per slot, size and SHA-256.

Bambu Studio is found automatically (PATH, Windows registry, usual install folders); set the `BAMBU_STUDIO` environment variable to its executable otherwise.

## Reference settings (functional PLA part)
6 walls; 6 solid top and bottom layers; 40 % gyroid infill; no supports (the default template's settings). Finish: ironing of every top surface with 15 % ironing flow and 0.08 mm ironing line spacing; the script applies it to every project, whatever the template (`ironing_type=top`, `ironing_flow=15%`, `ironing_spacing=0.08`). Change it only when the user asks, with `--set` or a part's `settings` (e.g. `ironing_type=no ironing` for a part whose top is not visible). Hole tapped directly into the plastic: 5.4 mm pilot hole for a 1/4"-20 screw.

## Limits
- All parts go on one plate; the script stops when they do not fit.
- Each part is a separate object (copies included), so each can have its own settings; the mesh is stored once per copy.
- The template's printer, filaments and build plate are kept.

## Default template project
`modele_A1.3mf`: Bambu Studio 02.08.02.61, Bambu Lab A1 0.4 nozzle, textured PEI plate, 4 × Bambu PLA Basic @BBL A1, 0.16mm Optimal @BBL A1 profile (6 walls, 6/6 solid layers, 40 % gyroid, top ironing). Part removed (empty mesh), no personal data. 14,879 bytes, SHA-256 `e4c6995def922cdec40f6937d40133c291ffbed003aedbbbe005b23454a5f84a`.
