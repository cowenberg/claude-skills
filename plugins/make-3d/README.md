# make-3d

> **Work in progress.** Generated projects are sliced by Bambu Studio's command line in the tests, but have not yet been printed on a real part. Expect changes; always check the slicing before printing.

Skill for Claude: deliver 3D-printable parts as a **ready-to-print Bambu Studio project (.3mf)**, instead of a bare STL: one part, several copies, or several parts each with its own settings and AMS slot.

Bambu Studio only accepts the settings of a 3MF if it contains the complete project configuration (printer, filaments, profile, ~580 parameters) in the format of its version. Otherwise it loads the geometry only. The skill therefore starts from a real Bambu Studio project (bundled, without any part or personal data) and adds the parts, their AMS slots and the requested settings.

## What the script does
- **build**: one STL, `--copies N` of it, or a `PARTS.json` listing several parts with their own settings and slots; lays them out on the plate; adds a thumbnail. Next to the project it also writes the STL of each part and a render (1600 x 1600). Only on request (`--makerworld`, which Claude adds only after asking you), it also makes two MakerWorld cover images, 3:4 (1200 x 1600) and 4:3 (1600 x 1200), with an English title (`--cover-title`, one line), a one-line subtitle (`--cover-subtitle`) and tags (`--cover-tags`) drawn in a system TrueType font (`--no-extras` skips the STL and render).
- **Checks before writing**: closed mesh, part size against the build volume, overhangs steeper than 45°, contact area with the plate, tall parts on a small base, suspicious units, inverted normals, and the type of every setting value.
- **check**: when Bambu Studio is installed, slices the project with its command line to confirm it is accepted and that the settings were applied, and reports print time and filament per slot.
- **audit**: lists personal data in any .3mf.
- **make-template**: turns a project saved in your Bambu Studio (any printer, filaments, version) into a clean template.

## Contents
- `skills/make-3d/SKILL.md`: the method Claude follows.
- `skills/make-3d/modele_A1.3mf`: the default template project.
- `skills/make-3d/scripts/bambu_3mf_from_template.py`: the script (Python 3, no dependencies).
- `tests/fixtures/modele_A1_4slots_02.08.3mf`: the previous template (Bambu Studio 02.08, 4 AMS slots), kept to test multi-slot projects.
- `tests/test_bambu_3mf.py`: tests (run locally; no CI yet).

## Default template project
Bambu Studio 02.09.02.60 · Bambu Lab A1, 0.4 nozzle · textured PEI plate · 1 × Bambu PLA Basic @BBL A1 (white) · 0.20mm Standard @BBL A1 process (2 walls, 5/3 top/bottom solid layers, 15 % grid infill). With a single filament, every part prints from AMS slot 1: for other filaments or several slots, use a template made from your own project (below).

**Finish of every project**: ironing of all top surfaces, 15 % ironing flow, 0.08 mm ironing line spacing. The script applies it whatever the template; it can be changed per project (`--set`) or per part.

For another printer, another Bambu Studio version or other filaments, save any project in your Bambu Studio with the right printer, filaments and process, and give it to Claude: the skill turns it into a template with `make-template`.

## Installation
_Formerly named `bambu-3mf-projet` (renamed in 3.0.0): if you installed it under that name, uninstall it and install `make-3d`._

**Claude Code**
```
/plugin marketplace add cowenberg/claude-skills
/plugin install make-3d@claude-skills
```
Update: see the repository [README](../../README.md#updating-claude-code).

**claude.ai / Claude app**: add the `cowenberg/claude-skills` marketplace in claude.ai's plugin settings and install `make-3d` from it; claude.ai then updates it from the marketplace (see the repository [README](../../README.md#installation-claudeai--claude-app)).

## Using the script directly
From `plugins/make-3d/` (`python` instead of `python3` on Windows):
```
python3 skills/make-3d/scripts/bambu_3mf_from_template.py build part.3mf --stl part.stl --name part --makerworld --cover-title "Part Title in English" --cover-subtitle "What it is for, in one line" --cover-tags "tag1, tag2, tag3" --set wall_loops=4
python3 skills/make-3d/scripts/bambu_3mf_from_template.py build parts.3mf --parts parts.json
python3 skills/make-3d/scripts/bambu_3mf_from_template.py check part.3mf
python3 skills/make-3d/scripts/bambu_3mf_from_template.py audit my_project.3mf
python3 skills/make-3d/scripts/bambu_3mf_from_template.py make-template my_project.3mf my_template.3mf
```
`python3 skills/make-3d/scripts/bambu_3mf_from_template.py --help` shows every option and the `parts.json` format.

## Tests
From the repository root:
```
python -m unittest discover -s plugins/make-3d/tests -v
```
The Bambu Studio slicing test runs only when Bambu Studio is installed (or `BAMBU_STUDIO` points to it).

## Limits
- All parts go on one plate.
- Not affiliated with Bambu Lab. Always check the slicing before printing.

## License
MIT, see [LICENSE](../../LICENSE).
