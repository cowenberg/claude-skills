---
name: "make-3d"
description: "Deliver 3D-printable parts as a ready-to-print Bambu Studio project (.3mf) with their settings already in place (printer, filament, profile, walls, infill), instead of a bare STL: one part, several copies, or several parts each with its own settings and AMS slot, always delivered with the STL files and a render, plus 3:4 and 4:3 MakerWorld cover images when the user agrees to them. Use whenever a part has to be designed, modeled (OpenSCAD…) or converted for printing on a Bambu Lab printer (A1 by default), when the user asks for a .3mf, a Bambu Studio file or a \"ready-to-print\" part, or wants to turn one of their Bambu Studio projects into a reusable template."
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
2. Filament and AMS slot: the default template has **a single filament** (slot 1, white Bambu PLA Basic), so with it every part prints from slot 1 and `--extruder` must be 1. When the user wants another filament, another colour or several AMS slots, ask them to save any project in Bambu Studio with their AMS filaments loaded, turn it into a template with `make-template` (see "Other commands") and build with `--template`; then ask which slot holds each filament, unless they already said.
3. **MakerWorld covers: ask first, every time.** Never make them without the user's permission. Before building, ask the user whether they want the two MakerWorld cover images (3:4 and 4:3, with an English title, subtitle and tags), unless they already answered for this model in this conversation. Only when they say yes, add `--makerworld` and the cover text below; propose the title, subtitle and tags in the same question so they can correct them. If they decline, or do not answer, build without `--makerworld`. If they ask for the covers later, run the same `build` again with `--makerworld` added.
4. Build:
   - One part: `python3 SCRIPT build OUTPUT.3mf --stl PART.stl --name NAME --set wall_loops=6` (add `--extruder N` with a template that has several slots)
   - With the MakerWorld covers (only after the user said yes, see step 3): add `--makerworld --cover-title "TITLE" --cover-subtitle "ONE-LINE DESCRIPTION" --cover-tags "tag1, tag2, tag3"`.
   - MakerWorld cover text (required with `--makerworld`, all in **English**, drawn on the two covers):
     - `--cover-title`: what the model is, on **one line**: at most about 40 characters (e.g. `Desk Cable Grommet - 80 mm`). The script shrinks it to fit and refuses a title that still does not fit, saying how many characters fit.
     - `--cover-subtitle`: **one line** under the title that says what it is for or what makes it useful: a short sentence (e.g. `Clean cable pass-through for 80 mm desk holes`) or a few key words separated by ` · ` (e.g. `PLA · No supports · Fits 80 mm holes`); at most about 70 characters.
     - `--cover-tags`: 3 to 8 short tags, comma-separated, that someone would search for on MakerWorld (e.g. `desk, cable management, grommet, office`).
     With `PARTS.json`, put them in `"cover": {"title": "...", "subtitle": "...", "tags": ["...", "..."]}` and still pass `--makerworld`.
   - Several copies with the same settings: add `--copies N` (named `NAME-1`, `NAME-2`…).
   - Several parts, or copies with **different settings or slots** (slots other than 1 need a template with several filaments): write a `PARTS.json` and run `python3 SCRIPT build OUTPUT.3mf --parts PARTS.json`:
     ```json
     {"cover": {"title": "Wall Bracket Set", "subtitle": "Light and strong versions, no supports",
                "tags": ["wall mount", "bracket", "shelf"]},
      "settings": {"layer_height": "0.2"},
      "parts": [
        {"stl": "bracket.stl", "name": "bracket-light", "extruder": 1, "settings": {"wall_loops": "2", "sparse_infill_density": "15%"}},
        {"stl": "bracket.stl", "name": "bracket-strong", "extruder": 3, "settings": {"wall_loops": "6", "sparse_infill_density": "60%"}},
        {"stl": "clip.stl", "name": "clip", "copies": 4}
      ]}
     ```
     `stl` paths are relative to the JSON file. Top-level `settings` (and `--set`) apply to the whole project; a part's `settings` apply to that part only (print settings such as walls, infill, layer height, ironing, supports; printer and filament settings are project-wide). Every part entry can have `copies`.
   - Options: `--template OTHER.3mf` (user's template), `--spacing MM` (gap between parts, default 10), `--title`, `--no-thumbnail`, `--no-check`, `--no-extras` (only when the user does not want the STL and render of step 6), `--font FONT.ttf` (cover text font; a system font is found automatically: Segoe UI or Arial on Windows, Arial on macOS, DejaVu Sans on Linux).
   - Default finish: every project gets ironing of all top surfaces at 15 % flow and 0.08 mm line spacing (see "Reference settings"); it shows in `project settings changed`.
   - Settings must be keys that already exist in the template's project settings, with a value of the same kind (whole number, number, percentage); the script refuses anything else. Useful keys: `layer_height`, `wall_loops`, `top_shell_layers`, `bottom_shell_layers`, `sparse_infill_density` (e.g. `40%`), `sparse_infill_pattern` (e.g. `gyroid`), `ironing_type` (`no ironing` / `top` / `topmost` / `solid`), `enable_support` (`0`/`1`), `brim_type`.
5. Read the script output:
   - `ERROR: ...`: nothing was written; fix the request (unknown key, wrong value type, part too large, parts do not fit on one plate…).
   - `WARNING: ... mesh is not closed`: fix the part and run again, do not deliver.
   - Other `WARNING`s (overhangs, small contact with the plate, tall part on a small base, suspicious units, inverted normals): reorient or fix the part, or change settings (`enable_support=1`, a brim), and tell the user what you chose.
   - `NOTE: N AMS slots on one plate`: the A1 swaps filament on every layer where the slots alternate, so the plate takes far longer and purges more filament (e.g. three 45 mm brackets: about 20 h on three slots instead of about 2 h 15 on one). Tell the user the time Bambu Studio reports and offer one slot, or one plate per slot, unless they want the colours. The script keeps the prime tower on the plate and the parts away from it.
   - `NOTE: cover text given without --makerworld`: no covers were made; that is expected when the user has not agreed to them.
   - `personal data cleared`: expected with a project supplied by the user.
   - `Bambu Studio check: OK, ...`: Bambu Studio sliced the project; give the user the print time and filament per slot it reports. `REJECTED` or `FAILED`: do not deliver; fix and rebuild. `skipped`: Bambu Studio is not installed here; say that the project was not sliced.
6. **Deliver the files** written by `build` next to `OUTPUT.3mf` (listed under `files to deliver with the project`):
   - always: `OUTPUT.3mf`, the ready-to-print Bambu Studio project;
   - always: the STL of each part, `OUTPUT.stl`, or `OUTPUT-<part>.stl` with several different parts (as printed, lowest point at z = 0);
   - always: `OUTPUT-render.png` (1600 x 1600), a render of the model;
   - only when the user agreed in step 3: `OUTPUT-makerworld-3x4.png` (1200 x 1600) and `OUTPUT-makerworld-4x3.png` (1600 x 1200), the MakerWorld covers with the English title and subtitle at the top and the tags at the bottom; then also give the same title, subtitle and tags as text, ready to paste into MakerWorld, and say that the covers are renders: MakerWorld may require photos of the real print for the cover.
   Send them to the user (with SendUserFile if available, otherwise by giving their paths), with the list of parts, their slots and own settings, and, if useful, the OpenSCAD source. Remind them to check the slicing before printing.

## Other commands
- `python3 SCRIPT check PROJECT.3mf`: slice any project with Bambu Studio and report time, filament and errors.
- `python3 SCRIPT audit PROJECT.3mf`: list personal data (account ID, printer address, API key, IP, email, attached files). Exit code 1 when something is found.
- `python3 SCRIPT make-template PROJECT.3mf TEMPLATE.3mf`: turn a project the user saved in Bambu Studio into a clean, reusable template (parts, thumbnails, slicing results, attachments and personal data removed; printer, filaments, plate and settings kept). Use it when the user has another printer, other filaments or a newer Bambu Studio: ask them to save any project with the right printer, filaments and process, run `make-template`, then build with `--template TEMPLATE.3mf`. It prints the printer, process, filament per slot, size and SHA-256.

Bambu Studio is found automatically (PATH, Windows registry, usual install folders); set the `BAMBU_STUDIO` environment variable to its executable otherwise.

## Reference settings (functional PLA part)
The default template uses the stock 0.20mm Standard @BBL A1 process (2 walls, 5 top and 3 bottom solid layers, 15 % grid infill). For a functional part, pass: `--set wall_loops=6 --set top_shell_layers=6 --set bottom_shell_layers=6 --set sparse_infill_density=40% --set sparse_infill_pattern=gyroid` (no supports). Finish: ironing of every top surface with 15 % ironing flow and 0.08 mm ironing line spacing; the script applies it to every project, whatever the template (`ironing_type=top`, `ironing_flow=15%`, `ironing_spacing=0.08`). Change it only when the user asks, with `--set` or a part's `settings` (e.g. `ironing_type=no ironing` for a part whose top is not visible). Hole tapped directly into the plastic: 5.4 mm pilot hole for a 1/4"-20 screw.

## Limits
- All parts go on one plate; the script stops when they do not fit.
- Each part is a separate object (copies included), so each can have its own settings; the mesh is stored once per copy.
- The template's printer, filaments and build plate are kept.

## Default template project
`modele_A1.3mf`: Bambu Studio 02.09.02.60 (made from a project generated by MakerWorld's Parametric Model Maker), Bambu Lab A1 0.4 nozzle, textured PEI plate, 1 × Bambu PLA Basic @BBL A1 (white), 0.20mm Standard @BBL A1 process (2 walls, 5/3 top/bottom solid layers, 15 % grid infill, no ironing in the template; the script adds the default finish). Part removed (empty mesh), no personal data, MakerWorld identifiers cleared. 14,534 bytes, SHA-256 `375c0d1c7a2b851ca101aff6f63e088ad281b244f2234e6113b1d7e9e2911ead`. Sliced successfully by Bambu Studio 02.09.02.65.
