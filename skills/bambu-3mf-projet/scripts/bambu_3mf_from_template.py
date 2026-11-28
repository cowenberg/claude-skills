#!/usr/bin/env python3
"""Construit un projet Bambu Studio (.3mf) a partir d'un projet modele et d'un STL.

Usage :
  python bambu_3mf_from_template.py PIECE.stl SORTIE.3mf --name NOM [--extruder 3] [--set cle=valeur ...]
  python bambu_3mf_from_template.py --audit MODELE.3mf   (cherche les donnees personnelles, n'ecrit rien)

Sans --template, le projet modele utilise est ../modele_A1.3mf (a cote de SKILL.md).
Python 3 seul, sans dependance.
"""
import argparse, json, os, re, struct, sys, uuid, zipfile
from xml.sax.saxutils import escape

DEFAULT_TEMPLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, "modele_A1.3mf")

# Champs pouvant contenir des donnees personnelles.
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
            raise SystemExit(f"STL ASCII illisible : {path}")
        tris = [tuple(pts[i:i + 3]) for i in range(0, len(pts), 3)]
    if not tris:
        raise SystemExit(f"STL vide : {path}")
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
    """Aretes non appariees (trous) et aretes partagees par plus de 2 faces."""
    count = {}
    for a, b, c in faces:
        for e in ((a, b), (b, c), (c, a)):
            k = (min(e), max(e))
            count[k] = count.get(k, 0) + 1
    open_edges = sum(1 for n in count.values() if n == 1)
    nonmanifold = sum(1 for n in count.values() if n > 2)
    return open_edges, nonmanifold


def sub_meta(text, name, value):
    """Remplace <metadata name="name">...</metadata> ; renvoie (texte, ancienne valeur)."""
    pat = re.compile(r'(<metadata name="%s">)([^<]*)(</metadata>)' % re.escape(name))
    m = pat.search(text)
    if not m:
        return text, ""
    return pat.sub(lambda mm: mm.group(1) + value + mm.group(3), text, count=1), m.group(2)


def audit(files):
    """Liste des donnees personnelles trouvees (champ, valeur)."""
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
                if not re.fullmatch(r'0?\d\.\d\d\.\d\d\.\d\d', m):  # numeros de version Bambu Studio
                    found.append((n, "adresse IP ? " + m))
            for m in re.findall(r'[\w.+-]+@[\w-]+\.[\w.]+', t):
                found.append((n, "e-mail ? " + m))
            for m in re.findall(r'"(?:dev_id|serial|sn|access_code)"\s*[:=]\s*"([^"]+)"', t, re.I):
                found.append((n, "identifiant d'imprimante ? " + m))
    return found


def bed_geometry(ps):
    pts = [tuple(map(float, p.split("x"))) for p in ps.get("printable_area", ["0x0", "256x256"])]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    height = float(ps.get("printable_height", "256"))
    return (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, max(xs) - min(xs), max(ys) - min(ys), height


def main():
    ap = argparse.ArgumentParser(description="Projet Bambu Studio (.3mf) a partir d'un modele et d'un STL.")
    ap.add_argument("stl", nargs="?")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--template", default=DEFAULT_TEMPLATE, help="projet modele .3mf (defaut : modele_A1.3mf)")
    ap.add_argument("--audit", metavar="MODELE.3mf", help="cherche les donnees personnelles dans un .3mf et s'arrete")
    ap.add_argument("--name")
    ap.add_argument("--extruder", type=int, help="emplacement AMS (1 a N)")
    ap.add_argument("--set", action="append", default=[], metavar="cle=valeur")
    a = ap.parse_args()

    if a.audit:
        found = audit({n: zipfile.ZipFile(a.audit).read(n) for n in zipfile.ZipFile(a.audit).namelist()})
        for k, v in found:
            print(f"DONNEE PERSONNELLE ? {k} = {v}")
        print("aucune donnee personnelle trouvee" if not found else f"{len(found)} element(s) a verifier")
        sys.exit(1 if found else 0)
    if not (a.stl and a.out and a.name):
        ap.error("PIECE.stl, SORTIE.3mf et --name sont requis (ou --audit MODELE.3mf)")

    zin = zipfile.ZipFile(a.template)
    files = {n: zin.read(n) for n in zin.namelist()}
    ps = json.loads(files["Metadata/project_settings.config"])
    bx, by, bw, bd, bh = bed_geometry(ps)

    verts, faces = read_stl(a.stl)
    lo = [min(v[i] for v in verts) for i in range(3)]
    hi = [max(v[i] for v in verts) for i in range(3)]
    size = [hi[i] - lo[i] for i in range(3)]
    if size[0] > bw or size[1] > bd or size[2] > bh:
        raise SystemExit(f"piece trop grande : {size[0]:.1f} x {size[1]:.1f} x {size[2]:.1f} mm "
                         f"pour un volume de {bw:g} x {bd:g} x {bh:g} mm")
    c = [(lo[i] + hi[i]) / 2 for i in range(3)]
    tz = f"{size[2] / 2:.6g}"
    open_edges, nonmanifold = mesh_defects(faces)

    n_filaments = len(ps.get("filament_settings_id", [])) or 1
    if a.extruder is not None and not 1 <= a.extruder <= n_filaments:
        raise SystemExit(f"--extruder doit etre entre 1 et {n_filaments}")

    name_text, name_attr = escape(a.name), escape(a.name, {'"': "&quot;"})

    # Piece
    obj = files["3D/Objects/object_1.model"].decode()
    head = obj[:obj.index("<vertices>")]
    new_uuid = f"00010000-{uuid.uuid4().hex[8:12]}-4c03-9d28-{uuid.uuid4().hex[:12]}"
    head = re.sub(r'p:UUID="[^"]+"', lambda m: f'p:UUID="{new_uuid}"', head, count=1)
    vx = "\n".join(f'     <vertex x="{x - c[0]:.6g}" y="{y - c[1]:.6g}" z="{z - c[2]:.6g}"/>' for x, y, z in verts)
    tx = "\n".join(f'     <triangle v1="{i}" v2="{j}" v3="{k}"/>' for i, j, k in faces)
    files["3D/Objects/object_1.model"] = (head + f"<vertices>\n{vx}\n    </vertices>\n    <triangles>\n{tx}\n"
                                          "    </triangles>\n   </mesh>\n  </object>\n </resources>\n <build/>\n</model>\n").encode()

    # Modele : titre, placement, donnees personnelles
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

    # Reglages de l'objet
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

    # Reglages du projet
    changed = []
    for kv in a.set:
        if "=" not in kv:
            raise SystemExit(f"--set attend cle=valeur : {kv}")
        k, val = kv.split("=", 1)
        if k not in ps:
            raise SystemExit(f"parametre inconnu dans le modele : {k}")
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

    # Miniatures et tranchage obsoletes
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

    print(f"{a.out} : {len(verts)} sommets, {len(faces)} triangles, "
          f"{size[0]:.2f} x {size[1]:.2f} x {size[2]:.2f} mm, emplacement AMS : {a.extruder or 'celui du modele'}, "
          f"reglages modifies : {', '.join(changed) or 'aucun'}")
    if cleared:
        print(f"donnees personnelles videes : {', '.join(cleared)}")
    if open_edges or nonmanifold:
        print(f"ATTENTION maillage non ferme : {open_edges} arete(s) ouverte(s), {nonmanifold} arete(s) non-manifold. "
              "Corriger la piece avant de livrer.")
    else:
        print("maillage ferme")


if __name__ == "__main__":
    main()
