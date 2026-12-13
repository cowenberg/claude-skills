"""Tests for bambu_3mf_from_template.py. Run from the repository root:

    python -m unittest discover -s plugins/make-3d/tests -v

The Bambu Studio slicing test runs only when Bambu Studio is installed (or BAMBU_STUDIO is set).
"""
import importlib.util, json, os, re, shutil, struct, subprocess, sys, tempfile, unittest, zipfile
import xml.dom.minidom

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.join(HERE, os.pardir, "skills", "make-3d")
SCRIPT = os.path.join(SKILL, "scripts", "bambu_3mf_from_template.py")
TEMPLATE = os.path.join(SKILL, "modele_A1.3mf")
TEMPLATE_SHA256 = "375c0d1c7a2b851ca101aff6f63e088ad281b244f2234e6113b1d7e9e2911ead"
# The default template has a single filament; this older 4-slot template (Bambu Studio 02.08) covers the
# AMS-slot features: per-part slots, filament swaps and the prime tower.
FOUR_SLOTS = os.path.join(HERE, "fixtures", "modele_A1_4slots_02.08.3mf")
COVER = ("--makerworld", "--cover-title", "Test Cube for the Covers", "--cover-subtitle", "A 20 mm cube to check the cover layout",
         "--cover-tags", "test, cube, calibration")

spec = importlib.util.spec_from_file_location("bambu3mf", SCRIPT)
bambu3mf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bambu3mf)


def dump_json(data, path):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh)


def read_bytes(path):
    with open(path, "rb") as fh:
        return fh.read()


def box(x0, y0, z0, x1, y1, z1):
    v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    f = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1),
         (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]
    return [[v[i] for i in t] for t in f]


def write_binary_stl(path, tris):
    with open(path, "wb") as fh:
        fh.write(b"solid header that is really binary".ljust(80) + struct.pack("<I", len(tris)))
        for t in tris:
            fh.write(struct.pack("<12fH", 0, 0, 0, *t[0], *t[1], *t[2], 0))


def write_ascii_stl(path, tris):
    with open(path, "w") as fh:
        fh.write("solid t\n")
        for t in tris:
            fh.write(" facet normal 0 0 0\n  outer loop\n"
                     + "".join(f"   vertex {a} {b} {c}\n" for a, b, c in t) + "  endloop\n endfacet\n")
        fh.write("endsolid t\n")


class Bambu3mfTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="bambu3mf_test_")
        cls.cube = cls.path("cube.stl")
        write_binary_stl(cls.cube, box(5, 5, 10, 25, 25, 30))
        write_ascii_stl(cls.path("open.stl"), box(0, 0, 0, 20, 20, 20)[:-1])
        write_binary_stl(cls.path("big.stl"), box(0, 0, 0, 300, 300, 300))
        write_binary_stl(cls.path("tee.stl"), box(8, 8, 0, 12, 12, 20) + box(0, 0, 20, 20, 20, 25))
        write_binary_stl(cls.path("tiny.stl"), box(0, 0, 0, 0.5, 0.5, 0.5))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    @classmethod
    def path(cls, name):
        return os.path.join(cls.tmp, name)

    def run_script(self, *args, ok=True):
        proc = subprocess.run([sys.executable, "-I", SCRIPT, *args], capture_output=True, text=True)
        if ok:
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        return proc

    def build(self, out, *args, ok=True, extras=False):
        # The STL, render and MakerWorld images take a few seconds: only the test that checks them builds them.
        return self.run_script("build", self.path(out), "--no-check", *(() if extras else ("--no-extras",)), *args, ok=ok)

    def read(self, out):
        with zipfile.ZipFile(self.path(out)) as z:
            return {n: z.read(n) for n in z.namelist()}

    def assert_valid(self, files):
        for n, data in files.items():
            if n.endswith((".model", ".xml", ".rels")) or n.endswith(("model_settings.config", "slice_info.config")):
                xml.dom.minidom.parseString(data)
            elif n.endswith(("project_settings.config", ".json")):
                json.loads(data)

    def test_template_checksum(self):
        import hashlib
        self.assertEqual(hashlib.sha256(read_bytes(TEMPLATE)).hexdigest(), TEMPLATE_SHA256)

    def test_single_part_with_tricky_name(self):
        name = 'Support "A&B" \\1 <x>'
        out = self.build("single.3mf", "--stl", self.cube, "--name", name, "--extruder", "2", "--template", FOUR_SLOTS,
                         "--set", "wall_loops=4", "--set", "sparse_infill_density=20%").stdout
        self.assertIn("mesh checks: OK", out)
        files = self.read("single.3mf")
        self.assert_valid(files)
        ps = json.loads(files["Metadata/project_settings.config"])
        self.assertEqual(ps["wall_loops"], "4")
        self.assertEqual(ps["sparse_infill_density"], "20%")
        ms = files["Metadata/model_settings.config"].decode()
        self.assertIn('key="extruder" value="2"', ms)
        self.assertIn("Support &quot;A&amp;B&quot;", ms)

    def test_default_finish_is_top_ironing(self):
        self.build("finish.3mf", "--stl", self.cube, "--name", "cube")
        ps = json.loads(self.read("finish.3mf")["Metadata/project_settings.config"])
        self.assertEqual((ps["ironing_type"], ps["ironing_flow"], ps["ironing_spacing"]), ("top", "15%", "0.08"))
        for key in ("ironing_flow", "ironing_spacing"):
            self.assertIn(key, ps["different_settings_to_system"][0].split(";"))
        self.build("override.3mf", "--stl", self.cube, "--name", "cube", "--set", "ironing_flow=12%")
        ps = json.loads(self.read("override.3mf")["Metadata/project_settings.config"])
        self.assertEqual((ps["ironing_flow"], ps["ironing_spacing"]), ("12%", "0.08"))

    def test_copies_are_laid_out_without_overlap(self):
        self.build("copies.3mf", "--stl", self.cube, "--name", "cube", "--copies", "3")
        files = self.read("copies.3mf")
        self.assert_valid(files)
        self.assertEqual(sum(n.startswith("3D/Objects/") for n in files), 3)
        xs = sorted(float(m) for m in re.findall(r'<item objectid="\d+"[^>]*transform="(?:\S+ ){9}(\S+)',
                                                files["3D/3dmodel.model"].decode()))
        self.assertEqual(len(xs), 3)
        self.assertTrue(all(b - a >= 20 for a, b in zip(xs, xs[1:])), xs)
        for n in ("cube-1", "cube-2", "cube-3"):
            self.assertIn(f'value="{n}"', files["Metadata/model_settings.config"].decode())

    def test_parts_file_with_per_part_settings(self):
        spec = {"settings": {"layer_height": "0.2"}, "parts": [
            {"stl": "cube.stl", "name": "A", "extruder": 1, "settings": {"wall_loops": "2"}},
            {"stl": "cube.stl", "name": "B", "extruder": 3, "settings": {"sparse_infill_density": "80%"}}]}
        dump_json(spec, self.path("parts.json"))
        self.build("parts.3mf", "--parts", self.path("parts.json"), "--template", FOUR_SLOTS)
        files = self.read("parts.3mf")
        self.assert_valid(files)
        ms = files["Metadata/model_settings.config"].decode()
        self.assertIn('<metadata key="wall_loops" value="2"/>', ms)
        self.assertIn('<metadata key="sparse_infill_density" value="80%"/>', ms)
        self.assertIn('key="extruder" value="3"', ms)
        self.assertEqual(json.loads(files["Metadata/project_settings.config"])["layer_height"], "0.2")

    def test_several_slots_move_the_prime_tower(self):
        spec = {"parts": [{"stl": "cube.stl", "name": "A", "extruder": 1},
                          {"stl": "cube.stl", "name": "B", "extruder": 2}]}
        dump_json(spec, self.path("slots.json"))
        out = self.build("slots.3mf", "--parts", self.path("slots.json"), "--template", FOUR_SLOTS).stdout
        self.assertIn("2 AMS slots on one plate", out)
        self.assertIn("prime tower moved", out)
        files = self.read("slots.3mf")
        tower_y = float(json.loads(files["Metadata/project_settings.config"])["wipe_tower_y"][0])
        ys = [float(m) for m in re.findall(r'<item objectid="\d+"[^>]*transform="(?:\S+ ){10}(\S+)',
                                           files["3D/3dmodel.model"].decode())]
        self.assertTrue(all(y + 10 < tower_y for y in ys), (ys, tower_y))

    def test_thumbnail(self):
        self.build("thumb.3mf", "--stl", self.cube, "--name", "cube")
        files = self.read("thumb.3mf")
        self.assertTrue(files["Metadata/plate_1.png"].startswith(b"\x89PNG"))
        self.assertIn(b"plate_1_small.png", files["_rels/.rels"])
        self.build("nothumb.3mf", "--stl", self.cube, "--name", "cube", "--no-thumbnail")
        self.assertNotIn("Metadata/plate_1.png", self.read("nothumb.3mf"))

    def png_size(self, path):
        data = read_bytes(path)
        self.assertTrue(data.startswith(b"\x89PNG"), path)
        return struct.unpack(">II", data[16:24])

    @unittest.skipUnless(bambu3mf.find_fonts(), "no TrueType font on this machine")
    def test_delivered_files_stl_render_and_makerworld_covers(self):
        self.build("deliver.3mf", "--stl", self.cube, "--name", "cube", *COVER, extras=True)
        for name, size in (("render", (1600, 1600)), ("makerworld-4x3", (1600, 1200)), ("makerworld-3x4", (1200, 1600))):
            self.assertEqual(self.png_size(self.path(f"deliver-{name}.png")), size)
        self.assertNotEqual(read_bytes(self.path("deliver-makerworld-4x3.png")), read_bytes(self.path("deliver-render.png")))
        verts, faces = bambu3mf.read_stl(self.path("deliver.stl"))
        self.assertEqual(len(faces), 12)
        self.assertEqual(min(v[2] for v in verts), 0)
        self.assertEqual(max(v[2] for v in verts), 20)
        # several parts: one STL per distinct mesh, named after its part
        dump_json({"cover": {"title": "Two Test Parts", "subtitle": "Cube and tee", "tags": ["test", "cube"]},
                   "parts": [{"stl": "cube.stl", "name": "cube", "copies": 2},
                             {"stl": "tee.stl", "name": "tee"}]}, self.path("two.json"))
        self.build("two.3mf", "--parts", self.path("two.json"), "--makerworld", extras=True)
        self.assertTrue(os.path.isfile(self.path("two-cube.stl")))
        self.assertTrue(os.path.isfile(self.path("two-tee.stl")))
        # the covers need a title and tags
        proc = self.run_script("build", self.path("untitled.3mf"), "--no-check", "--stl", self.cube, "--name", "c",
                               "--makerworld", ok=False)
        self.assertIn("one-line subtitle", proc.stderr)
        # the title must fit on one line
        long_title = ["--makerworld", "--cover-title", "A Very Long Title That Explains Far Too Much About This Little Test Cube",
                      "--cover-subtitle", "short", "--cover-tags", "test"]
        proc = self.run_script("build", self.path("long.3mf"), "--no-check", "--stl", self.cube, "--name", "c",
                               *long_title, ok=False)
        self.assertIn("does not fit on one line", proc.stderr)
        # without --makerworld: STL and render, but no covers and no cover text needed
        out = self.build("plain.3mf", "--stl", self.cube, "--name", "cube", extras=True).stdout
        self.assertTrue(os.path.isfile(self.path("plain.stl")))
        self.assertTrue(os.path.isfile(self.path("plain-render.png")))
        self.assertFalse(os.path.exists(self.path("plain-makerworld-4x3.png")))
        self.assertFalse(os.path.exists(self.path("plain-makerworld-3x4.png")))
        self.assertNotIn("makerworld", out)
        self.assertIn("without --makerworld",
                      self.build("note.3mf", "--stl", self.cube, "--name", "c", "--cover-title", "T", extras=True).stdout)
        self.build("bare.3mf", "--stl", self.cube, "--name", "cube", "--no-extras")
        self.assertFalse(os.path.exists(self.path("bare.stl")))
        self.assertFalse(os.path.exists(self.path("bare-render.png")))

    def test_mesh_warnings(self):
        self.assertIn("mesh is not closed", self.build("o.3mf", "--stl", self.path("open.stl"), "--name", "o").stdout)
        tee = self.build("t.3mf", "--stl", self.path("tee.stl"), "--name", "t").stdout
        self.assertIn("overhangs", tee)
        self.assertIn("touch the plate", tee)
        self.assertIn("export units", self.build("u.3mf", "--stl", self.path("tiny.stl"), "--name", "u").stdout)

    def test_errors(self):
        cases = [
            (["--stl", self.path("big.stl"), "--name", "b"], "part too large"),
            (["--stl", self.cube, "--name", "x", "--copies", "200"], "do not fit"),
            (["--stl", self.cube, "--name", "x", "--extruder", "2"], "extruder must be between 1 and 1"),
            (["--stl", self.cube, "--name", "x", "--extruder", "7", "--template", FOUR_SLOTS], "extruder must be between 1 and 4"),
            (["--stl", self.cube, "--name", "x", "--set", "foo=1"], "unknown parameter"),
            (["--stl", self.cube, "--name", "x", "--set", "wall_loops=six"], "whole number"),
            (["--stl", self.cube, "--name", "x", "--set", "sparse_infill_density=abc"], "percentage"),
        ]
        for args, message in cases:
            proc = self.build("err.3mf", *args, ok=False)
            self.assertNotEqual(proc.returncode, 0, args)
            self.assertIn(message, proc.stderr, args)
        dump_json({"parts": [{"stl": "cube.stl", "name": "a", "settings": {"nozzle_diameter": "0.6"}}]},
                  self.path("bad.json"))
        self.assertIn("printer or filament setting",
                      self.build("err.3mf", "--parts", self.path("bad.json"), ok=False).stderr)

    def dirty_template(self):
        with zipfile.ZipFile(TEMPLATE) as z:
            files = {n: z.read(n) for n in z.namelist()}
        files["3D/3dmodel.model"] = files["3D/3dmodel.model"].replace(
            b'name="DesignerUserId"></metadata>', b'name="DesignerUserId">123456789</metadata>').replace(
            b'name="MakerLabFileId"></metadata>', b'name="MakerLabFileId">179672828375059715</metadata>')
        ps = json.loads(files["Metadata/project_settings.config"])
        ps["print_host"], ps["printhost_apikey"] = "192.168.1.42", "secret"
        files["Metadata/project_settings.config"] = json.dumps(ps).encode()
        files["Auxiliaries/notes.txt"] = b"private"
        with zipfile.ZipFile(self.path("dirty.3mf"), "w") as z:
            for n, d in files.items():
                z.writestr(n, d)
        return self.path("dirty.3mf")

    def test_audit(self):
        self.assertIn("no personal data found", self.run_script("audit", TEMPLATE).stdout)
        proc = self.run_script("audit", self.dirty_template(), ok=False)
        self.assertEqual(proc.returncode, 1)
        for item in ("DesignerUserId", "MakerLabFileId", "print_host", "printhost_apikey", "Auxiliaries/notes.txt"):
            self.assertIn(item, proc.stdout)

    def test_make_template_and_build_from_it(self):
        out = self.run_script("make-template", self.dirty_template(), self.path("tpl.3mf")).stdout
        self.assertIn("personal data audit: clean", out)
        self.assertIn("SHA-256", out)
        files = self.read("tpl.3mf")
        self.assertFalse(any(n.startswith("Auxiliaries/") for n in files))
        self.assertEqual(self.run_script("audit", self.path("tpl.3mf")).returncode, 0)
        self.build("from_tpl.3mf", "--stl", self.cube, "--name", "cube", "--template", self.path("tpl.3mf"))
        self.assert_valid(self.read("from_tpl.3mf"))

    @unittest.skipUnless(bambu3mf.find_bambu_studio(), "Bambu Studio not installed")
    def test_bambu_studio_accepts_the_default_template(self):
        proc = self.run_script("build", self.path("default.3mf"), "--no-extras", "--stl", self.cube, "--name", "cube", "--copies", "2")
        self.assertIn("Bambu Studio check: OK", proc.stdout)

    @unittest.skipUnless(bambu3mf.find_bambu_studio(), "Bambu Studio not installed")
    def test_bambu_studio_accepts_several_slots(self):
        spec = {"parts": [{"stl": "cube.stl", "name": "A", "settings": {"sparse_infill_density": "10%"}},
                          {"stl": "cube.stl", "name": "B", "extruder": 2, "settings": {"sparse_infill_density": "80%"}}]}
        dump_json(spec, self.path("check.json"))
        proc = self.run_script("build", self.path("checked.3mf"), "--no-extras", "--parts", self.path("check.json"),
                               "--set", "wall_loops=3", "--template", FOUR_SLOTS)
        self.assertIn("Bambu Studio check: OK", proc.stdout)
        grams = [float(g) for g in re.findall(r"slot \d+: ([\d.]+) g", proc.stdout)]
        self.assertEqual(len(grams), 2)
        self.assertLess(grams[0], grams[1])  # per-part infill applied


if __name__ == "__main__":
    unittest.main()
