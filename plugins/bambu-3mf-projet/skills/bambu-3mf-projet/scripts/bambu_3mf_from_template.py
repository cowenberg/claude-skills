#!/usr/bin/env python3
"""Build a Bambu Studio project (.3mf) from a template project and an STL.

Usage:
  python bambu_3mf_from_template.py PART.stl OUTPUT.3mf --name NAME [--extruder 3] [--set key=value ...]
  python bambu_3mf_from_template.py --audit TEMPLATE.3mf   (looks for personal data, writes nothing)

Without --template, the template project is ../modele_A1.3mf (next to SKILL.md).
Python 3 only, no dependencies.
"""
import argparse, json, os, re, struct, sys, uuid, zipfile
from xml.sax.saxutils import escape

DEFAULT_TEMPLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, "modele_A1.3mf")

# Fields that may contain personal data.
MODEL_META = ["Designer", "DesignerUserId", "DesignerCover", "CreationDate", "ModificationDate"]
SETTINGS_KEYS = ["print_host", "print_host_webui", "printhost_apikey", "printhost_user",
                 "printhost_password", "printhost_cafile", "printhost_port"]


def read_stl(path):
    data = open(path, "rb").read()
    tris = []
    if len(data) >= 84 and 84 + 50 * struct.unpack("<I", data[80:84])[0] == len(data):
        n = struct.unpack("<I", data[80:84])[0]
        for i in range(n):
            vals = struct.unpack_from("<12f", data, 84 + 50 * i)
            tris.append((vals[3:6], vals[6:9], vals[9:12]))
    else:
        pts = [tuple(map(float, l.split()[1:4])) for l in data.decode("utf-8", "replace").splitlines()
               if l.strip().startswith("vertex")]
        if len(pts) % 3:
            raise SystemExit(f"unreadable ASCII STL: {path}")
        tris = [tuple(pts[i:i + 3]) for i in range(0, len(pts), 3)]
    if not tris:
        raise SystemExit(f"empty STL: {path}")
    index, verts, faces = {}, [], []
    for tri in tris:
        ids = []
        for p in tri:
            key = (round(p[0], 5), round(p[1], 5), round(p[2], 5))
            if key not in index:
                index[key] = len(verts)
                verts.append(key)
            ids.append(index[key])
        if len(set(ids)) == 3:
            faces.append(tuple(ids))
    return verts, faces


def mesh_defects(faces):
    """Unpaired edges (holes) and edges shared by more than 2 faces."""
    count = {}
    for a, b, c in faces:
        for e in ((a, b), (b, c), (c, a)):
            k = (min(e), max(e))
            count[k] = count.get(k, 0) + 1
    open_edges = sum(1 for n in count.values() if n == 1)
    nonmanifold = sum(1 for n in count.values() if n > 2)
    return open_edges, nonmanifold


def sub_meta(text, name, value):
    """Replace <metadata name="name">...</metadata>; return (text, old value)."""
    pat = re.compile(r'(<metadata name="%s">)([^<]*)(</metadata>)' % re.escape(name))
    m = pat.search(text)
    if not m:
        return text, ""
    return pat.sub(lambda mm: mm.group(1) + value + mm.group(3), text, count=1), m.group(2)


def audit(files):
    """List of personal data found (field, value)."""
    found = []
    model = files.get("3D/3dmodel.model", b"").decode("utf-8", "replace")
    for name in MODEL_META:
        _, old = sub_meta(model, name, "")
        if old.strip():
            found.append((name, old))
    ps = json.loads(files.get("Metadata/project_settings.config", b"{}"))
    for k in SETTINGS_KEYS:
        if ps.get(k) not in (None, "", [], [""]):
            found.append((k, str(ps[k])))
    for n, data in files.items():
        if n.endswith((".config", ".model", ".xml", ".json")):
            t = data.decode("utf-8", "replace")
            for m in re.findall(r'\b(?:\d{1,3}\.){3}\d{1,3}\b', t):
                if not re.fullmatch(r'0?\d\.\d\d\.\d\d\.\d\d', m):  # Bambu Studio version numbers
                    found.append((n, "IP address? " + m))
            for m in re.findall(r'[\w.+-]+@[\w-]+\.[\w.]+', t):
                found.append((n, "email? " + m))
            for m in re.findall(r'"(?:dev_id|serial|sn|access_code)"\s*[:=]\s*"([^"]+)"', t, re.I):
                found.append((n, "printer identifier? " + m))
    return found


def bed_geometry(ps):
    pts = [tuple(map(float, p.split("x"))) for p in ps.get("printable_area", ["0x0", "256x256"])]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    height = float(ps.get("printable_height", "256"))
    return (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, max(xs) - min(xs), max(ys) - min(ys), height


def main():
    ap = argparse.ArgumentParser(description="Bambu Studio project (.3mf) from a template and an STL.")
    ap.add_argument("stl", nargs="?")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--template", default=DEFAULT_TEMPLATE, help="template .3mf project (default: modele_A1.3mf)")
    ap.add_argument("--audit", metavar="TEMPLATE.3mf", help="look for personal data in a .3mf and stop")
    ap.add_argument("--name")
    ap.add_argument("--extruder", type=int, help="AMS slot (1 to N)")
    ap.add_argument("--set", action="append", default=[], metavar="key=value")
    a = ap.parse_args()

    if a.audit:
        found = audit({n: zipfile.ZipFile(a.audit).read(n) for n in zipfile.ZipFile(a.audit).namelist()})
        for k, v in found:
            print(f"PERSONAL DATA? {k} = {v}")
        print("no personal data found" if not found else f"{len(found)} item(s) to check")
        sys.exit(1 if found else 0)
    if not (a.stl and a.out and a.name):
        ap.error("PART.stl, OUTPUT.3mf and --name are required (or --audit TEMPLATE.3mf)")

    zin = zipfile.ZipFile(a.template)
    files = {n: zin.read(n) for n in zin.namelist()}
    ps = json.loads(files["Metadata/project_settings.config"])
    bx, by, bw, bd, bh = bed_geometry(ps)

    verts, faces = read_stl(a.stl)
    lo = [min(v[i] for v in verts) for i in range(3)]
    hi = [max(v[i] for v in verts) for i in range(3)]
    size = [hi[i] - lo[i] for i in range(3)]
    if size[0] > bw or size[1] > bd or size[2] > bh:
        raise SystemExit(f"part too large: {size[0]:.1f} x {size[1]:.1f} x {size[2]:.1f} mm "
                         f"for a build volume of {bw:g} x {bd:g} x {bh:g} mm")
    c = [(lo[i] + hi[i]) / 2 for i in range(3)]
    tz = f"{size[2] / 2:.6g}"
    open_edges, nonmanifold = mesh_defects(faces)

    n_filaments = len(ps.get("filament_settings_id", [])) or 1
    if a.extruder is not None and not 1 <= a.extruder <= n_filaments:
        raise SystemExit(f"--extruder must be between 1 and {n_filaments}")

    name_text, name_attr = escape(a.name), escape(a.name, {'"': "&quot;"})

    # Part
    obj = files["3D/Objects/object_1.model"].decode()
    head = obj[:obj.index("<vertices>")]
    new_uuid = f"00010000-{uuid.uuid4().hex[8:12]}-4c03-9d28-{uuid.uuid4().hex[:12]}"
    head = re.sub(r'p:UUID="[^"]+"', lambda m: f'p:UUID="{new_uuid}"', head, count=1)
    vx = "\n".join(f'     <vertex x="{x - c[0]:.6g}" y="{y - c[1]:.6g}" z="{z - c[2]:.6g}"/>' for x, y, z in verts)
    tx = "\n".join(f'     <triangle v1="{i}" v2="{j}" v3="{k}"/>' for i, j, k in faces)
    files["3D/Objects/object_1.model"] = (head + f"<vertices>\n{vx}\n    </vertices>\n    <triangles>\n{tx}\n"
                                          "    </triangles>\n   </mesh>\n  </object>\n </resources>\n <build/>\n</model>\n").encode()

    # Model: title, placement, personal data
    cleared = []
    model = files["3D/3dmodel.model"].decode()
    model, _ = sub_meta(model, "Title", name_text)
    for meta in MODEL_META:
        model, old = sub_meta(model, meta, "")
        if old.strip():
            cleared.append(meta)
    place = f"1 0 0 0 1 0 0 0 1 {bx:g} {by:g} {tz}"
    model = re.sub(r'(<item objectid="\d+"[^>]*transform=")[^"]+(")', lambda m: m.group(1) + place + m.group(2), model)
    files["3D/3dmodel.model"] = model.encode()

    # Object settings
    ms = files["Metadata/model_settings.config"].decode()
    ms = re.sub(r'(<metadata key="name" value=")[^"]*(")', lambda m: m.group(1) + name_attr + m.group(2), ms)
    ms = re.sub(r'face_count="\d+"', f'face_count="{len(faces)}"', ms)
    ms = re.sub(r'(<metadata key="source_file" value=")[^"]*(")', lambda m: m.group(1) + name_attr + ".stl" + m.group(2), ms)
    ms = re.sub(r'(<metadata key="source_offset_z" value=")[^"]*(")', lambda m: m.group(1) + tz + m.group(2), ms)
    ms = re.sub(r'(transform="1 0 0 0 1 0 0 0 1 )[\d.\-]+ [\d.\-]+ [\d.\-]+(" offset)',
                lambda m: m.group(1) + f"{bx:g} {by:g} {tz}" + m.group(2), ms)
    ms = re.sub(r'\s*<metadata key="(thumbnail_file|thumbnail_no_light_file|top_file|pick_file)" value="[^"]*"/>', "", ms)
    if a.extruder is not None:
        ms = re.sub(r'(<object id="\d+">\s*<metadata key="name" value="[^"]*"/>\s*<metadata key="extruder" value=")\d+(")',
                    lambda m: m.group(1) + str(a.extruder) + m.group(2), ms)
    files["Metadata/model_settings.config"] = ms.encode()

    # Project settings
    changed = []
    for kv in a.set:
        if "=" not in kv:
            raise SystemExit(f"--set expects key=value: {kv}")
        k, val = kv.split("=", 1)
        if k not in ps:
            raise SystemExit(f"unknown parameter in the template: {k}")
        ps[k] = [val] * len(ps[k]) if isinstance(ps[k], list) else val
        changed.append(k)
    if changed and "different_settings_to_system" in ps:
        d = ps["different_settings_to_system"]
        keys = set(filter(None, d[0].split(";"))) | {k for k in changed if not k.startswith(("filament_", "printer_", "machine_", "nozzle_"))}
        d[0] = ";".join(sorted(keys))
    for k in SETTINGS_KEYS:
        if ps.get(k) not in (None, "", [], [""]):
            ps[k] = [""] * len(ps[k]) if isinstance(ps[k], list) else ""
            cleared.append(k)
    files["Metadata/project_settings.config"] = json.dumps(ps, indent=4, ensure_ascii=False).encode()

    # Outdated thumbnails and slicing data
    for n in list(files):
        if n.startswith("Metadata/") and (n.endswith((".png", ".gcode")) or re.match(r"Metadata/plate_\d+\.json", n)):
            del files[n]
    rels = files["_rels/.rels"].decode()
    files["_rels/.rels"] = re.sub(r'\s*<Relationship Target="/Metadata/[^"]+\.png"[^>]*/>', "", rels).encode()

    order = ["[Content_Types].xml", "_rels/.rels", "3D/3dmodel.model", "3D/_rels/3dmodel.model.rels"]
    with zipfile.ZipFile(a.out, "w", zipfile.ZIP_DEFLATED) as z:
        for n in order + [n for n in files if n not in order]:
            if n in files:
                z.writestr(n, files[n])

    print(f"{a.out}: {len(verts)} vertices, {len(faces)} triangles, "
          f"{size[0]:.2f} x {size[1]:.2f} x {size[2]:.2f} mm, AMS slot: {a.extruder or 'from the template'}, "
          f"changed settings: {', '.join(changed) or 'none'}")
    if cleared:
        print(f"personal data cleared: {', '.join(cleared)}")
    if open_edges or nonmanifold:
        print(f"WARNING: mesh is not closed: {open_edges} open edge(s), {nonmanifold} non-manifold edge(s). "
              "Fix the part before delivering.")
    else:
        print("mesh is closed")


if __name__ == "__main__":
    main()
