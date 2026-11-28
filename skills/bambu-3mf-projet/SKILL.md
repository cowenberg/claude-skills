---
name: "bambu-3mf-projet"
description: "Livrer une pièce à imprimer en 3D comme projet Bambu Studio (.3mf) déjà paramétré pour l'A1 de l'utilisateur, à partir du projet modèle intégré (ou d'un projet plus récent qu'il joint)."
---

# Projet Bambu Studio (.3mf) prêt à imprimer

L'utilisateur imprime sur une Bambu Lab A1 (buse 0.4, AMS lite 4 emplacements, plateau PEI texturé) avec Bambu Studio. Pour toute pièce à imprimer, il veut un **projet .3mf Bambu Studio contenant directement les bons réglages**, pas un STL seul.

## Règle clé
Bambu Studio refuse les réglages d'un 3MF qui ne contient pas un `Metadata/project_settings.config` complet (~580 paramètres) au format de sa version : il affiche « configuration invalide / chargement de la géométrie seule ». Ne jamais fabriquer ce fichier de zéro. **Toujours partir d'un projet .3mf enregistré par Bambu Studio** (fourni par l'utilisateur) et ne remplacer que la pièce et les réglages voulus.

Un projet modèle est **intégré à cette compétence** (section « Projet modèle intégré » en bas) : l'utiliser par défaut, sans rien demander. Le recréer sur disque, puis vérifier son SHA-256. Si la somme ne correspond pas (erreur de recopie), ne pas l'utiliser : demander à l'utilisateur de joindre son projet de référence (projet Bambu Studio enregistré le plus récent).

Si l'utilisateur joint un projet plus récent, l'utiliser à la place. Le modèle intégré correspond à Bambu Studio 02.08.02.61, A1 0.4, AMS : 1 PLA Basic noir, 2 orange, 3 blanc, 4 blanc. Si l'utilisateur a changé de version de Bambu Studio, d'imprimante ou de filaments dans l'AMS, lui demander d'enregistrer et de joindre un nouveau projet, et proposer de mettre à jour cette compétence avec.

## Étapes
1. Modéliser la pièce et l'exporter en STL **dans son orientation d'impression** (face la plus large et plate sur le plateau, pas de surplomb : par ex. lamages ouverts vers le haut, jamais au plafond d'un lamage).
2. Construire le projet avec le script ci-dessous (à écrire dans le répertoire de travail) :
   `python3 bambu_3mf_from_template.py MODELE.3mf PIECE.stl SORTIE.3mf --name NOM --extruder 3 --set layer_height=0.16 --set wall_loops=6 ...`
   - `--extruder` : emplacement AMS (1-4). Le PLA Basic blanc est habituellement à l'emplacement 3, à confirmer.
   - `--set` : uniquement des clés existant déjà dans le project_settings du modèle (le script refuse les clés inconnues). Valeurs utiles : `layer_height`, `wall_loops`, `top_shell_layers`, `bottom_shell_layers`, `sparse_infill_density` (ex. `40%`), `sparse_infill_pattern` (ex. `gyroid`), `ironing_type` (`no ironing` / `top` / `topmost` / `solid`), `enable_support` (`0`/`1`).
3. Vérifier : XML/JSON valides, aucune donnée personnelle (le script vide `DesignerUserId`, l'identifiant de compte Bambu que Bambu Studio écrit dans chaque projet), nombre de triangles, hauteur, réglages modifiés affichés par le script. Le maillage doit être fermé (pas d'arête non appariée) et léger (facettes exactes plutôt que marching cubes).
4. Envoyer le .3mf avec SendUserFile et, si utile, la source OpenSCAD. Rappeler qu'il suffit d'ouvrir, trancher, imprimer.

## Réglages de référence (pièce fonctionnelle PLA, plaque vissée)
Profil 0.16mm Optimal @BBL A1 ; 6 parois ; 6 couches pleines dessus et dessous ; remplissage 40 % gyroïde ; lissage de la surface du dessus ; sans supports ; trou taraudé directement dans le plastique : avant-trou 5,4 mm pour 1/4"-20.

## Script `bambu_3mf_from_template.py`
```python
#!/usr/bin/env python3
import argparse, json, re, struct, zipfile, uuid
import numpy as np

def read_stl(path):
    data = open(path, "rb").read()
    n = struct.unpack("<I", data[80:84])[0]
    if 84 + 50 * n == len(data):
        rec = np.frombuffer(data[84:], dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
        tri = rec["v"].astype(np.float64)
    else:
        pts = [list(map(float, l.split()[1:4])) for l in data.decode().splitlines() if l.strip().startswith("vertex")]
        tri = np.array(pts).reshape(-1, 3, 3)
    flat = np.round(tri.reshape(-1, 3), 5)
    verts, inv = np.unique(flat, axis=0, return_inverse=True)
    faces = inv.reshape(-1, 3)
    faces = faces[(faces[:, 0] != faces[:, 1]) & (faces[:, 1] != faces[:, 2]) & (faces[:, 0] != faces[:, 2])]
    return verts, faces

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("template"); ap.add_argument("stl"); ap.add_argument("out")
    ap.add_argument("--name", required=True)
    ap.add_argument("--extruder", default=None)
    ap.add_argument("--set", action="append", default=[])
    ap.add_argument("--bed", default="128,128")
    a = ap.parse_args()
    zin = zipfile.ZipFile(a.template)
    files = {n: zin.read(n) for n in zin.namelist()}
    v, f = read_stl(a.stl)
    lo, hi = v.min(0), v.max(0); c = (lo + hi) / 2
    v = v - c
    h = hi[2] - lo[2]
    bx, by = map(float, a.bed.split(","))
    obj = files["3D/Objects/object_1.model"].decode()
    head = obj[:obj.index("<vertices>")]
    head = re.sub(r'p:UUID="[^"]+"', f'p:UUID="00010000-{uuid.uuid4().hex[8:12]}-4c03-9d28-{uuid.uuid4().hex[:12]}"', head, count=1)
    vx = "\n".join(f'     <vertex x="{x:.5g}" y="{y:.5g}" z="{z:.5g}"/>' for x, y, z in v)
    tx = "\n".join(f'     <triangle v1="{i}" v2="{j}" v3="{k}"/>' for i, j, k in f)
    files["3D/Objects/object_1.model"] = (head + f"<vertices>\n{vx}\n    </vertices>\n    <triangles>\n{tx}\n    </triangles>\n   </mesh>\n  </object>\n </resources>\n <build/>\n</model>\n").encode()
    tz = f"{h/2:.5g}"
    model = files["3D/3dmodel.model"].decode()
    model = re.sub(r'(<metadata name="Title">)[^<]*(</metadata>)', rf"\g<1>{a.name}\g<2>", model)
    model = re.sub(r'(<metadata name="DesignerUserId">)[^<]*(</metadata>)', r"\g<1>\g<2>", model)
    model = re.sub(r'(<item objectid="\d+"[^>]*transform=")[^"]+(")', rf"\g<1>1 0 0 0 1 0 0 0 1 {bx:g} {by:g} {tz}\g<2>", model)
    files["3D/3dmodel.model"] = model.encode()
    ms = files["Metadata/model_settings.config"].decode()
    ms = re.sub(r'(<metadata key="name" value=")[^"]*(")', rf"\g<1>{a.name}\g<2>", ms)
    ms = re.sub(r'face_count="\d+"', f'face_count="{len(f)}"', ms)
    ms = re.sub(r'(<metadata key="source_file" value=")[^"]*(")', rf"\g<1>{a.name}.stl\g<2>", ms)
    ms = re.sub(r'(<metadata key="source_offset_z" value=")[^"]*(")', rf"\g<1>{tz}\g<2>", ms)
    ms = re.sub(r'(transform="1 0 0 0 1 0 0 0 1 )[\d.\-]+ [\d.\-]+ [\d.\-]+(" offset)', rf"\g<1>{bx:g} {by:g} {tz}\g<2>", ms)
    ms = re.sub(r'\s*<metadata key="(thumbnail_file|thumbnail_no_light_file|top_file|pick_file)" value="[^"]*"/>', "", ms)
    if a.extruder:
        ms = re.sub(r'(<object id="\d+">\s*<metadata key="name" value="[^"]*"/>\s*<metadata key="extruder" value=")\d+(")', rf"\g<1>{a.extruder}\g<2>", ms)
    files["Metadata/model_settings.config"] = ms.encode()
    ps = json.loads(files["Metadata/project_settings.config"])
    changed = []
    for kv in a.set:
        k, val = kv.split("=", 1)
        if k not in ps: raise SystemExit(f"parametre inconnu dans le modele : {k}")
        cur = ps[k]
        ps[k] = [val] * len(cur) if isinstance(cur, list) else val
        changed.append(k)
    if changed and "different_settings_to_system" in ps:
        d = ps["different_settings_to_system"]
        keys = set(filter(None, d[0].split(";"))) | {k for k in changed if not k.startswith(("filament_", "printer_", "machine_", "nozzle_"))}
        d[0] = ";".join(sorted(keys))
    files["Metadata/project_settings.config"] = json.dumps(ps, indent=4, ensure_ascii=False).encode()
    for n in list(files):
        if n.startswith("Metadata/") and (n.endswith(".png") or re.match(r"Metadata/plate_\d+\.json", n) or n.endswith(".gcode")):
            del files[n]
    rels = files["_rels/.rels"].decode()
    rels = re.sub(r'\s*<Relationship Target="/Metadata/[^"]+\.png"[^>]*/>', "", rels)
    files["_rels/.rels"] = rels.encode()
    order = ["[Content_Types].xml", "_rels/.rels", "3D/3dmodel.model", "3D/_rels/3dmodel.model.rels"]
    with zipfile.ZipFile(a.out, "w", zipfile.ZIP_DEFLATED) as z:
        for n in order + [n for n in files if n not in order]:
            if n in files: z.writestr(n, files[n])
    print(f"{a.out} : {len(v)} sommets, {len(f)} triangles, hauteur {h:.2f} mm, reglages modifies : {', '.join(changed) or 'aucun'}")

if __name__ == "__main__":
    main()
```

Limites : le modèle ne doit contenir qu'un seul objet (une pièce) ; le script conserve imprimante, filaments et plateau du modèle. Pour plusieurs pièces sur un plateau, demander un modèle contenant le même nombre d'objets ou adapter le script.

## Projet modèle intégré
Bambu Studio 02.08.02.61, Bambu Lab A1 0.4, PEI texturé, 4 × Bambu PLA Basic @BBL A1, profil 0.16mm Optimal @BBL A1 (6 parois, 6/6 couches pleines, 40 % gyroïde, lissage dessus). Pièce retirée (maillage vide). Zip de 14 879 octets, SHA-256 `e4c6995def922cdec40f6937d40133c291ffbed003aedbbbe005b23454a5f84a`.

Pour le recréer : écrire le bloc ci-dessous tel quel dans `modele_b64.txt`, puis
`python3 -c "import base64,hashlib;b=base64.b64decode(open('modele_b64.txt').read());open('modele_A1.3mf','wb').write(b);print(hashlib.sha256(b).hexdigest())"`
et comparer la somme affichée à celle ci-dessus avant d'utiliser `modele_A1.3mf` comme MODELE.3mf.

```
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
cy8ucmVsc1BLBQYAAAAACgAKAMECAABINwAAAAA=
```