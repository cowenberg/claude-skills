#!/usr/bin/env python3
"""Build ready-to-print Bambu Studio projects (.3mf) from a template project and STL files.

Commands:
  build OUTPUT.3mf --stl PART.stl --name NAME [--copies N] [--extruder E] [--set key=value ...]
  build OUTPUT.3mf --parts PARTS.json [--set key=value ...]
      Build a project. Checks the meshes, lays the parts out on the plate, adds a thumbnail and,
      when Bambu Studio is installed, slices the result to confirm it is accepted (--no-check to skip).
      Next to OUTPUT.3mf it also writes (unless --no-extras): the STL of each part (OUTPUT.stl, or
      OUTPUT-<part>.stl with several parts) and a render (OUTPUT-render.png, 1600 x 1600).
      Only with --makerworld (when the user has asked for them): the MakerWorld covers
      OUTPUT-makerworld-4x3.png (1600 x 1200) and OUTPUT-makerworld-3x4.png (1200 x 1600), with the English
      title (--cover-title, one line), a one-line subtitle (--cover-subtitle) and tags (--cover-tags) drawn on them.
  check PROJECT.3mf
      Slice a project with Bambu Studio (command line) and report time, filament and errors.
  audit PROJECT.3mf
      Look for personal data (account ID, printer address, API key, IP, email). Writes nothing.
  make-template PROJECT.3mf TEMPLATE.3mf
      Turn a project saved by Bambu Studio into a clean template: parts, thumbnails, slicing
      results, attachments and personal data removed; printer, filaments and settings kept.

PARTS.json:
  {"cover": {"title": "Desk Cable Grommet", "subtitle": "Clean cable pass-through for 80 mm desk holes",
             "tags": ["desk", "cable management"]},                     # MakerWorld covers, with --makerworld
   "settings": {"layer_height": "0.2"},                      # optional, whole project
   "parts": [{"stl": "a.stl", "name": "A", "copies": 1,      # stl is relative to the JSON file
              "extruder": 1, "settings": {"wall_loops": "3"}}]}  # settings: this part only

Without --template, the template project is ../modele_A1.3mf (next to SKILL.md).
Python 3 only, no dependencies.
"""
import argparse, hashlib, json, math, os, re, shutil, struct, subprocess, sys, tempfile, uuid, zipfile, zlib
from array import array
from xml.sax.saxutils import escape

DEFAULT_TEMPLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, "modele_A1.3mf")

# Fields that may contain personal data.
MODEL_META = ["Designer", "DesignerUserId", "DesignerCover", "CreationDate", "ModificationDate",
              # MakerWorld / MakerLab identifiers written by projects generated on MakerWorld
              "DesignModelId", "DesignRegion", "MakerLab", "MakerLabFileId", "MakerLabRegion", "MakerLabVersion"]
SETTINGS_KEYS = ["print_host", "print_host_webui", "printhost_apikey", "printhost_user",
                 "printhost_password", "printhost_cafile", "printhost_port"]
# Settings that belong to the printer or the filaments, never to a single part.
NOT_PER_PART = ("filament_", "printer_", "machine_", "nozzle_", "extruder_", "bed_", "printable_",
                "different_settings_to_system", "inherits", "version", "name", "from")
DEFAULT_FILAMENT_SEQUENCE = b'{"plate_1":{"nozzle_sequence":[],"optimal_assignment":[],"sequence":[]}}'
OVERHANG_COS = math.cos(math.radians(45))  # faces steeper than 45 degrees from vertical, facing down
# Finish applied to every project unless overridden: ironing of all top surfaces, 15 % flow, 0.08 mm line spacing.
DEFAULT_FINISH = {"ironing_type": "top", "ironing_flow": "15%", "ironing_spacing": "0.08"}


def fail(msg, code=1):
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(code)


# ---------------------------------------------------------------- reading files

def read_zip(path):
    try:
        z = zipfile.ZipFile(path)
    except (OSError, zipfile.BadZipFile) as e:
        fail(f"cannot read {path}: {e}")
    return {n: z.read(n) for n in z.namelist()}


def read_stl(path):
    try:
        data = open(path, "rb").read()
    except OSError as e:
        fail(f"cannot read {path}: {e}")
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
            fail(f"unreadable ASCII STL: {path}")
        tris = [tuple(pts[i:i + 3]) for i in range(0, len(pts), 3)]
    if not tris:
        fail(f"empty STL: {path}")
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


# ---------------------------------------------------------------- mesh checks

def mesh_defects(faces):
    """Unpaired edges (holes) and edges shared by more than 2 faces."""
    count = {}
    for a, b, c in faces:
        for e in ((a, b), (b, c), (c, a)):
            k = (min(e), max(e))
            count[k] = count.get(k, 0) + 1
    return sum(1 for n in count.values() if n == 1), sum(1 for n in count.values() if n > 2)


def face_normal_area(verts, f):
    a, b, c = verts[f[0]], verts[f[1]], verts[f[2]]
    u = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    v = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
    length = math.sqrt(n[0] ** 2 + n[1] ** 2 + n[2] ** 2)
    if length == 0:
        return (0.0, 0.0, 0.0), 0.0
    return (n[0] / length, n[1] / length, n[2] / length), length / 2


def printability(verts, faces, size, supports_on):
    """Warnings about the part as it sits on the plate (z = 0 is its lowest point)."""
    warnings = []
    zmin = min(v[2] for v in verts)
    volume = sum(verts[a][0] * (verts[b][1] * verts[c][2] - verts[b][2] * verts[c][1])
                 - verts[a][1] * (verts[b][0] * verts[c][2] - verts[b][2] * verts[c][0])
                 + verts[a][2] * (verts[b][0] * verts[c][1] - verts[b][1] * verts[c][0])
                 for a, b, c in faces) / 6
    contact = overhang = 0.0
    for f in faces:
        n, area = face_normal_area(verts, f)
        if volume < 0:
            n = (-n[0], -n[1], -n[2])
        low = min(verts[i][2] for i in f) - zmin
        high = max(verts[i][2] for i in f) - zmin
        if n[2] < -0.999 and high < 0.01:
            contact += area
        elif n[2] < -OVERHANG_COS and low > 0.05:
            overhang += area
    if volume < 0:
        warnings.append("normals point inwards (inverted mesh): fix the export")
    if max(size) < 2:
        warnings.append(f"part is only {max(size):.3f} mm across: check the export units (cm, m or inches?)")
    if contact < 25:
        warnings.append(f"only {contact:.1f} mm2 touch the plate: the part may come loose; "
                        "put a large flat face down or add a brim")
    elif size[2] > 4 * math.sqrt(contact):
        warnings.append(f"tall part ({size[2]:.1f} mm) on a small base ({contact:.0f} mm2): "
                        "risk of tipping over; reorient it or add a brim")
    if overhang > 5:
        hint = "" if supports_on else "supports are off: "
        warnings.append(f"{overhang:.0f} mm2 of overhangs steeper than 45 degrees: {hint}reorient the part, "
                        "enable supports (enable_support=1) or make sure they are short bridges")
    return warnings


# ---------------------------------------------------------------- settings

def classify(value):
    if isinstance(value, list):
        value = value[0] if value else ""
    if re.fullmatch(r"-?\d+", value):
        return "integer"
    if re.fullmatch(r"-?\d+(\.\d+)?%", value):
        return "percent"
    if re.fullmatch(r"-?\d*\.\d+(e-?\d+)?|-?\d+e-?\d+", value):
        return "number"
    return "text"


def check_value(key, current, new):
    """Error message when `new` does not have the type of the template's current value."""
    kind = classify(current)
    if kind == "integer" and not re.fullmatch(r"-?\d+", new):
        return f"{key} expects a whole number (template value: {current if isinstance(current, str) else current[0]}), got {new!r}"
    if kind == "number" and not re.fullmatch(r"-?\d+(\.\d+)?", new):
        return f"{key} expects a number, got {new!r}"
    if kind == "percent" and not re.fullmatch(r"-?\d+(\.\d+)?%?", new):
        return f"{key} expects a percentage such as 40% (or a value in mm), got {new!r}"
    return None


def apply_settings(ps, settings, per_part=False, where="--set"):
    for k, val in settings.items():
        val = str(val)
        if k not in ps:
            fail(f"{where}: unknown parameter in the template: {k}")
        if per_part and (k.startswith(NOT_PER_PART) or k in NOT_PER_PART):
            fail(f"{where}: {k} is a printer or filament setting; it can only be set for the whole project")
        err = check_value(k, ps[k], val)
        if err:
            fail(f"{where}: {err}")
        if not per_part:
            ps[k] = [val] * len(ps[k]) if isinstance(ps[k], list) else val


def parse_set(items):
    out = {}
    for kv in items:
        if "=" not in kv:
            fail(f"--set expects key=value: {kv}")
        k, v = kv.split("=", 1)
        out[k.strip()] = v.strip()
    return out


def bed_geometry(ps):
    pts = [tuple(map(float, p.split("x"))) for p in ps.get("printable_area", ["0x0", "256x256"])]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    height = float(ps.get("printable_height", "256"))
    return (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, max(xs) - min(xs), max(ys) - min(ys), height


# ---------------------------------------------------------------- personal data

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
        if n.endswith((".config", ".model", ".xml", ".json", ".rels")):
            t = data.decode("utf-8", "replace")
            for m in re.findall(r'\b(?:\d{1,3}\.){3}\d{1,3}\b', t):
                if not re.fullmatch(r'0?\d\.\d\d\.\d\d\.\d\d', m):  # Bambu Studio version numbers
                    found.append((n, "IP address? " + m))
            for m in re.findall(r'[\w.+-]+@[\w-]+\.[\w.]+', t):
                found.append((n, "email? " + m))
            for m in re.findall(r'"(?:dev_id|serial|sn|access_code)"\s*[:=]\s*"([^"]+)"', t, re.I):
                found.append((n, "printer identifier? " + m))
    for n in files:
        if n.startswith("Auxiliaries/"):
            found.append((n, "attached file"))
    return found


def clear_personal(ps):
    cleared = []
    for k in SETTINGS_KEYS:
        if ps.get(k) not in (None, "", [], [""]):
            ps[k] = [""] * len(ps[k]) if isinstance(ps[k], list) else ""
            cleared.append(k)
    return cleared


# ---------------------------------------------------------------- layout

def layout(parts, bed, spacing):
    bx, by, bw, bd, _ = bed
    rows, row, x = [], [], 0.0
    for p in parts:
        w = p["size"][0]
        if row and x + w > bw:
            rows.append(row)
            row, x = [], 0.0
        row.append(p)
        x += w + spacing
    rows.append(row)
    widths = [sum(p["size"][0] for p in r) + spacing * (len(r) - 1) for r in rows]
    depths = [max(p["size"][1] for p in r) for r in rows]
    total_d = sum(depths) + spacing * (len(rows) - 1)
    if max(widths) > bw or total_d > bd:
        fail(f"the {len(parts)} parts do not fit on one {bw:g} x {bd:g} mm plate "
             f"(layout needs {max(widths):.0f} x {total_d:.0f} mm): build fewer copies per project")
    y = by + total_d / 2
    for r, width, depth in zip(rows, widths, depths):
        x = bx - width / 2
        for p in r:
            p["x"], p["y"] = x + p["size"][0] / 2, y - depth / 2
            x += p["size"][0] + spacing
        y -= depth + spacing


# ---------------------------------------------------------------- images

COVER_FILL = 0.84         # share of a MakerWorld image the parts take
SOURCE_LONG_SIDE = 2400   # resolution of the single rendering every image is scaled down from (anti-aliasing)
IMAGE_SIZES = {"render": (1600, 1600), "makerworld-4x3": (1600, 1200), "makerworld-3x4": (1200, 1600)}
MAX_RENDER_FACES = 400000


def png(width, height, rgba):
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    raw = b"".join(b"\x00" + bytes(rgba[y * width * 4:(y + 1) * width * 4]) for y in range(height))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def part_colour(colours, extruder):
    r, g, b = colours[extruder - 1] if extruder - 1 < len(colours) else (200, 200, 200)
    if (0.3 * r + 0.59 * g + 0.11 * b) / 255 < 0.3:  # keep dark filaments readable
        r, g, b = (int(c * 0.4 + 150 * 0.6) for c in (r, g, b))
    return r, g, b


def project(parts, colours):
    """Triangles of the parts as laid out, seen from the front right and above, with a flat shade each."""
    az, el = math.radians(35), math.radians(32)
    ca, sa, ce, se = math.cos(az), math.sin(az), math.cos(el), math.sin(el)
    key, fill = (-0.45, -0.55, 0.7), (0.6, -0.3, 0.2)
    tris = []
    for p in parts:
        r, g, b = part_colour(colours, p["extruder"])
        pts = []
        for x, y, z in p["verts"]:
            wx, wy, wz = x + p["x"], y + p["y"], z + p["size"][2] / 2
            xr, yr = wx * ca - wy * sa, wx * sa + wy * ca
            pts.append((xr, yr * se + wz * ce, yr * ce - wz * se))
        for f in p["faces"]:
            a, b2, c = pts[f[0]], pts[f[1]], pts[f[2]]
            u = (b2[0] - a[0], b2[1] - a[1], b2[2] - a[2])
            v = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
            n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
            ln = math.sqrt(n[0] ** 2 + n[1] ** 2 + n[2] ** 2) or 1
            n = (n[0] / ln, n[1] / ln, n[2] / ln)
            shade = (0.28 + 0.6 * abs(n[0] * key[0] + n[1] * key[1] + n[2] * key[2])
                     + 0.18 * abs(n[0] * fill[0] + n[1] * fill[1] + n[2] * fill[2]))
            shade = min(shade, 1.0)
            tris.append((a, b2, c, (int(r * shade), int(g * shade), int(b * shade))))
    return tris


def rasterize(tris, long_side):
    """Z-buffered scanline rendering, cropped to the parts; returns (width, height, RGBA)."""
    xs = [q[0] for t in tris for q in t[:3]]
    ys = [q[1] for t in tris for q in t[:3]]
    minx, maxy = min(xs), max(ys)
    scale = (long_side - 2) / max(max(xs) - minx, maxy - min(ys), 1e-6)
    w = int((max(xs) - minx) * scale) + 3
    h = int((maxy - min(ys)) * scale) + 3
    depth = array("f", [float("inf")]) * (w * h)
    img = bytearray(w * h * 4)
    for a, b, c, col in tris:
        p = [((q[0] - minx) * scale + 1, (maxy - q[1]) * scale + 1, q[2]) for q in (a, b, c)]
        (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) = p
        den = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(den) < 1e-12:
            continue
        dzdx = ((z1 - z0) * (y2 - y0) - (z2 - z0) * (y1 - y0)) / den
        dzdy = ((x1 - x0) * (z2 - z0) - (x2 - x0) * (z1 - z0)) / den
        edges = ((p[0], p[1]), (p[1], p[2]), (p[2], p[0]))
        pix = bytes((col[0], col[1], col[2], 255))
        for py in range(max(0, math.ceil(min(y0, y1, y2) - 0.5)), min(h - 1, math.floor(max(y0, y1, y2) - 0.5)) + 1):
            yc = py + 0.5
            xl, xr = float("inf"), float("-inf")
            for (ax, ay, _), (bx, by, _) in edges:
                if (ay <= yc < by) or (by <= yc < ay):
                    x = ax + (yc - ay) * (bx - ax) / (by - ay)
                    xl, xr = min(xl, x), max(xr, x)
            px0, px1 = max(0, math.ceil(xl - 0.5)), min(w - 1, math.floor(xr - 0.5))
            if px0 > px1:
                continue
            z = z0 + dzdx * (px0 + 0.5 - x0) + dzdy * (yc - y0)
            row = py * w
            for i in range(row + px0, row + px1 + 1):
                if z < depth[i]:
                    depth[i] = z
                    img[4 * i:4 * i + 4] = pix
                z += dzdx
    return w, h, img


def downscale(src, sw, sh, s):
    """Box-filter src (RGBA) by a factor s <= 1; transparent pixels give anti-aliased edges."""
    tw, th = max(1, round(sw * s)), max(1, round(sh * s))
    acc = array("d", [0.0]) * (tw * th * 4)
    txs = [min(int(x * tw / sw), tw - 1) for x in range(sw)]
    tys = [min(int(y * th / sh), th - 1) for y in range(sh)]
    nx, ny = [0] * tw, [0] * th  # source pixels per target column / row
    for t in txs:
        nx[t] += 1
    for t in tys:
        ny[t] += 1
    for y in range(sh):
        srow = y * sw * 4
        alphas = bytes(src[srow + 3:srow + 4 * sw:4])
        first = sw - len(alphas.lstrip(b"\0"))  # skip the empty ends of the row
        last = len(alphas.rstrip(b"\0"))
        base = tys[y] * tw
        for x in range(first, last):
            k = srow + 4 * x
            a = src[k + 3]
            if a:
                j = 4 * (base + txs[x])
                acc[j] += src[k] * a
                acc[j + 1] += src[k + 1] * a
                acc[j + 2] += src[k + 2] * a
                acc[j + 3] += a
    out = bytearray(tw * th * 4)
    for t in range(tw * th):
        a = acc[4 * t + 3]
        if a:
            out[4 * t:4 * t + 4] = bytes((int(acc[4 * t] / a), int(acc[4 * t + 1] / a), int(acc[4 * t + 2] / a),
                                          min(255, int(a / (nx[t % tw] * ny[t // tw])))))
    return tw, th, out


def compose(img, iw, ih, cw, ch, background, box=None):
    """Centre img in box (x, y, w, h; default: whole canvas) on a cw x ch canvas with a vertical gradient
    (top, bottom RGB) or transparent (None)."""
    canvas = bytearray(cw * ch * 4)
    if background:
        (r0, g0, b0), (r1, g1, b1) = background
        for y in range(ch):
            f = y / max(ch - 1, 1)
            canvas[y * cw * 4:(y + 1) * cw * 4] = bytes((int(r0 + (r1 - r0) * f), int(g0 + (g1 - g0) * f),
                                                         int(b0 + (b1 - b0) * f), 255)) * cw
    bx, by, bw, bh = box or (0, 0, cw, ch)
    ox, oy = bx + (bw - iw) // 2, by + (bh - ih) // 2
    for y in range(ih):
        for x in range(iw):
            k = (y * iw + x) * 4
            a = img[k + 3]
            if not a:
                continue
            j = ((y + oy) * cw + x + ox) * 4
            if a == 255 or not background:
                canvas[j:j + 4] = img[k:k + 4]
            else:
                canvas[j:j + 3] = bytes(int(img[k + c] * a / 255 + canvas[j + c] * (255 - a) / 255) for c in range(3))
    return canvas


# ---------------------------------------------------------------- text (TrueType fonts, pure Python)

FONT_CANDIDATES = {
    "bold": [r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf",
             "/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/Library/Fonts/Arial Bold.ttf",
             "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
             "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf",
             "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"],
    "regular": [r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf",
                "/System/Library/Fonts/Supplemental/Arial.ttf", "/Library/Fonts/Arial.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/TTF/DejaVuSans.ttf",
                "/usr/share/fonts/dejavu/DejaVuSans.ttf",
                "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"],
}


class Font:
    """Minimal TrueType reader: cmap (formats 4 and 12), hmtx, simple and composite glyf outlines."""

    def __init__(self, path):
        d = self.d = open(path, "rb").read()
        base = struct.unpack(">I", d[12:16])[0] if d[:4] == b"ttcf" else 0  # first font of a collection
        self.tables = {}
        for i in range(struct.unpack(">H", d[base + 4:base + 6])[0]):
            tag, _, off, length = struct.unpack(">4sIII", d[base + 12 + 16 * i:base + 28 + 16 * i])
            self.tables[tag.decode("latin-1")] = off
        if "glyf" not in self.tables:
            raise ValueError(f"{path}: no TrueType outlines")
        head, hhea = self.tables["head"], self.tables["hhea"]
        self.upem = self.u16(head + 18)
        self.long_loca = self.s16(head + 50) == 1
        self.ascent, self.descent = self.s16(hhea + 4), self.s16(hhea + 6)
        self.n_hmetrics = self.u16(hhea + 34)
        self.cmap = self.read_cmap()

    def u16(self, o):
        return struct.unpack(">H", self.d[o:o + 2])[0]

    def s16(self, o):
        return struct.unpack(">h", self.d[o:o + 2])[0]

    def read_cmap(self):
        c = self.tables["cmap"]
        subs = {}
        for i in range(self.u16(c + 2)):
            plat, enc, off = struct.unpack(">HHI", self.d[c + 4 + 8 * i:c + 12 + 8 * i])
            subs[(plat, enc)] = c + off
        for key in ((3, 10), (0, 4), (3, 1), (0, 3), (0, 1), (0, 0)):
            if key not in subs:
                continue
            o = subs[key]
            fmt = self.u16(o)
            if fmt == 12:
                groups = {}
                for g in range(struct.unpack(">I", self.d[o + 12:o + 16])[0]):
                    a, b, gid = struct.unpack(">III", self.d[o + 16 + 12 * g:o + 28 + 12 * g])
                    groups[(a, b)] = gid
                return ("12", groups)
            if fmt == 4:
                return ("4", o)
        return ("none", None)

    def glyph_index(self, cp):
        kind, data = self.cmap
        if kind == "12":
            for (a, b), gid in data.items():
                if a <= cp <= b:
                    return gid + cp - a
            return 0
        if kind != "4" or cp > 0xFFFF:
            return 0
        o = data
        segx2 = self.u16(o + 6)
        ends, starts, deltas, ranges = o + 14, o + 16 + segx2, o + 16 + 2 * segx2, o + 16 + 3 * segx2
        for s in range(segx2 // 2):
            if self.u16(ends + 2 * s) >= cp:
                if self.u16(starts + 2 * s) > cp:
                    return 0
                ro = self.u16(ranges + 2 * s)
                if ro == 0:
                    return (cp + self.s16(deltas + 2 * s)) & 0xFFFF
                g = self.u16(ranges + 2 * s + ro + 2 * (cp - self.u16(starts + 2 * s)))
                return (g + self.s16(deltas + 2 * s)) & 0xFFFF if g else 0
        return 0

    def advance(self, gid):
        hm = self.tables["hmtx"]
        return self.u16(hm + 4 * min(gid, self.n_hmetrics - 1))

    def glyph_offset(self, gid):
        loca = self.tables["loca"]
        if self.long_loca:
            a, b = struct.unpack(">II", self.d[loca + 4 * gid:loca + 4 * gid + 8])
        else:
            a, b = (2 * v for v in struct.unpack(">HH", self.d[loca + 2 * gid:loca + 2 * gid + 4]))
        return self.tables["glyf"] + a, b - a

    def contours(self, gid, depth=0):
        """Closed polylines of a glyph in font units (quadratic curves flattened)."""
        o, length = self.glyph_offset(gid)
        if length == 0 or depth > 8:
            return []
        n = self.s16(o)
        if n < 0:  # composite glyph
            out, p = [], o + 10
            while True:
                flags, sub = self.u16(p), self.u16(p + 2)
                p += 4
                if flags & 1:
                    dx, dy = struct.unpack(">hh", self.d[p:p + 4])
                    p += 4
                else:
                    dx, dy = struct.unpack(">bb", self.d[p:p + 2])
                    p += 2
                if not flags & 2:
                    dx = dy = 0
                a, b, c, e = 1.0, 0.0, 0.0, 1.0
                if flags & 8:
                    a = e = self.s16(p) / 16384
                    p += 2
                elif flags & 0x40:
                    a, e = self.s16(p) / 16384, self.s16(p + 2) / 16384
                    p += 4
                elif flags & 0x80:
                    a, b, c, e = (self.s16(p + 2 * k) / 16384 for k in range(4))
                    p += 8
                for poly in self.contours(sub, depth + 1):
                    out.append([(x * a + y * c + dx, x * b + y * e + dy) for x, y in poly])
                if not flags & 0x20:
                    return out
        ends = [self.u16(o + 10 + 2 * i) for i in range(n)]
        npts = ends[-1] + 1 if ends else 0
        p = o + 10 + 2 * n
        p += 2 + self.u16(p)
        flags = []
        while len(flags) < npts:
            f = self.d[p]
            p += 1
            flags.append(f)
            if f & 8:
                flags += [f] * self.d[p]
                p += 1
        flags = flags[:npts]
        coords = []
        for short, same in ((2, 16), (4, 32)):
            v, vals = 0, []
            for f in flags:
                if f & short:
                    delta = self.d[p]
                    p += 1
                    v += delta if f & same else -delta
                elif not f & same:
                    v += self.s16(p)
                    p += 2
                vals.append(v)
            coords.append(vals)
        pts = [(coords[0][i], coords[1][i], flags[i] & 1) for i in range(npts)]
        out, first = [], 0
        for end in ends:
            out.append(self.flatten(pts[first:end + 1]))
            first = end + 1
        return out

    @staticmethod
    def flatten(c):
        if not c:
            return []
        if not c[0][2]:  # start on an on-curve point
            k = next((i for i, q in enumerate(c) if q[2]), None)
            c = c[k:] + c[:k] if k is not None else [((c[0][0] + c[-1][0]) / 2, (c[0][1] + c[-1][1]) / 2, 1)] + c
        poly, prev, ctrl = [(c[0][0], c[0][1])], c[0], None
        for q in c[1:] + [c[0]]:
            if q[2]:
                if ctrl:
                    for s in range(1, 7):
                        t = s / 6
                        poly.append(((1 - t) ** 2 * prev[0] + 2 * (1 - t) * t * ctrl[0] + t * t * q[0],
                                     (1 - t) ** 2 * prev[1] + 2 * (1 - t) * t * ctrl[1] + t * t * q[1]))
                else:
                    poly.append((q[0], q[1]))
                prev, ctrl = q, None
            elif ctrl:
                mid = ((ctrl[0] + q[0]) / 2, (ctrl[1] + q[1]) / 2, 1)
                for s in range(1, 7):
                    t = s / 6
                    poly.append(((1 - t) ** 2 * prev[0] + 2 * (1 - t) * t * ctrl[0] + t * t * mid[0],
                                 (1 - t) ** 2 * prev[1] + 2 * (1 - t) * t * ctrl[1] + t * t * mid[1]))
                prev, ctrl = mid, q
            else:
                ctrl = q
        return poly

    def width(self, text, size):
        return sum(self.advance(self.glyph_index(ord(ch))) for ch in text) * size / self.upem

    def missing(self, text):
        return sorted({ch for ch in text if ch.strip() and not self.glyph_index(ord(ch))})


def find_fonts(path=None):
    """(bold, regular) fonts; `path` forces one font for both."""
    if path:
        f = Font(path)
        return f, f
    found = {}
    for style, paths in FONT_CANDIDATES.items():
        for cand in paths:
            if os.path.isfile(cand):
                try:
                    found[style] = Font(cand)
                    break
                except (ValueError, OSError, struct.error):
                    continue
    if not found:
        return None
    return found.get("bold") or found["regular"], found.get("regular") or found["bold"]


def blend(canvas, cw, x, y, rgb, alpha):
    j = (y * cw + x) * 4
    if alpha >= 255:
        canvas[j:j + 3] = bytes(rgb)
    elif alpha > 0:
        canvas[j:j + 3] = bytes(int(rgb[c] * alpha / 255 + canvas[j + c] * (255 - alpha) / 255) for c in range(3))


def draw_text(canvas, cw, ch, font, text, x, baseline, size, rgb, ss=3):
    """Anti-aliased text (non-zero fill, ss x ss supersampling); returns the advance in pixels."""
    scale, edges, pen = size / font.upem, [], 0.0
    for c in text:
        gid = font.glyph_index(ord(c))
        for poly in font.contours(gid):
            pts = [(x + pen + px * scale, baseline - py * scale) for px, py in poly]
            for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
                if y0 != y1:
                    edges.append((x0, y0, x1, y1, 1 if y1 > y0 else -1))
        pen += font.advance(gid) * scale
    if not edges:
        return pen
    top = max(0, int(min(min(e[1], e[3]) for e in edges)))
    bottom = min(ch - 1, int(max(max(e[1], e[3]) for e in edges)) + 1)
    left = max(0, int(min(min(e[0], e[2]) for e in edges)))
    right = min(cw - 1, int(max(max(e[0], e[2]) for e in edges)) + 1)
    w = right - left + 1
    for py in range(top, bottom + 1):
        cover = [0] * (w * ss)
        for sub in range(ss):
            yc = py + (sub + 0.5) / ss
            xs = []
            for x0, y0, x1, y1, d in edges:
                if (y0 <= yc < y1) or (y1 <= yc < y0):
                    xs.append((x0 + (yc - y0) * (x1 - x0) / (y1 - y0), d))
            xs.sort()
            wind = 0
            for k, (xc, d) in enumerate(xs):
                before = wind
                wind += d
                if before == 0 and wind != 0:
                    start = xc
                elif before != 0 and wind == 0:
                    a = max(0, int(round((start - left) * ss)))
                    b = min(w * ss, int(round((xc - left) * ss)))
                    for i in range(a, b):
                        cover[i] += 1
        for px in range(w):
            s = sum(cover[px * ss:(px + 1) * ss])
            if s:
                blend(canvas, cw, left + px, py, rgb, 255 * s // (ss * ss))
    return pen


def fill_round_rect(canvas, cw, ch, x0, y0, x1, y1, r, rgb, alpha):
    for y in range(max(0, int(y0)), min(ch, int(y1))):
        dy = max(y0 + r - (y + 0.5), (y + 0.5) - (y1 - r), 0)
        inset = r - math.sqrt(max(r * r - dy * dy, 0)) if dy else 0
        for x in range(max(0, int(x0 + inset)), min(cw, int(x1 - inset))):
            blend(canvas, cw, x, y, rgb, alpha)


# Cover text sizes, as a share of the canvas width: start size and smallest size before giving up.
TITLE_SIZE, TITLE_MIN = 0.062, 0.04
SUBTITLE_SIZE, SUBTITLE_MIN = 0.03, 0.022


def fit_line(font, text, start, minimum, max_width):
    """Largest font size from start down to minimum at which text fits on one line, or None."""
    size = start
    while size >= minimum:
        if font.width(text, size) <= max_width:
            return size
        size -= 1
    return None


def cover_text_problems(fonts, title, subtitle):
    """Messages when the title or the subtitle cannot fit on one line of a MakerWorld cover."""
    bold, regular = fonts
    problems = []
    for label, font, text, start, minimum in (("title", bold, title, TITLE_SIZE, TITLE_MIN),
                                              ("subtitle", regular, subtitle, SUBTITLE_SIZE, SUBTITLE_MIN)):
        fits = None
        for name, (cw, ch) in IMAGE_SIZES.items():
            if not name.startswith("makerworld"):
                continue
            room = cw - 2 * round(0.055 * min(cw, ch))
            if fit_line(font, text, round(start * cw), round(minimum * cw), room) is None:
                k = len(text)
                while k and font.width(text[:k], round(minimum * cw)) > room:
                    k -= 1
                fits = k if fits is None else min(fits, k)
        if fits is not None:
            problems.append(f"the {label} does not fit on one line of the covers: {len(text)} characters, "
                            f"about {fits} fit; shorten it")
    return problems


def cover_layout(fonts, cw, ch, title, subtitle, tags):
    """Title and subtitle (one line each), tag rows, their font sizes, and the free box for the model."""
    bold, regular = fonts
    margin = round(0.055 * min(cw, ch))
    room = cw - 2 * margin
    size = fit_line(bold, title, round(TITLE_SIZE * cw), round(TITLE_MIN * cw), room) or round(TITLE_MIN * cw)
    ssize = fit_line(regular, subtitle, round(SUBTITLE_SIZE * cw), round(SUBTITLE_MIN * cw), room) or round(SUBTITLE_MIN * cw)
    tsize = max(18, round(TITLE_SIZE * cw * 0.42))
    pad, gap, chip_h = round(tsize * 0.7), round(tsize * 0.55), round(tsize * 1.9)
    rows, cur, cur_w = [], [], 0
    for tag in tags:
        wtag = regular.width(tag, tsize) + 2 * pad
        if cur and cur_w + gap + wtag > room:
            rows.append(cur)
            cur, cur_w = [], 0
        cur.append((tag, wtag))
        cur_w += (gap if cur_w else 0) + wtag
    if cur:
        rows.append(cur)
    head_h = round(size * 1.18 + ssize * 1.5)
    tags_h = len(rows) * chip_h + max(len(rows) - 1, 0) * gap
    box = (margin, margin + head_h + margin // 2, room, ch - 2 * margin - head_h - tags_h - margin)
    return title, size, subtitle, ssize, rows, tsize, pad, gap, chip_h, margin, box


def draw_cover_text(canvas, cw, ch, fonts, layout_info, dark_background):
    title, size, subtitle, ssize, rows, tsize, pad, gap, chip_h, margin, _ = layout_info
    bold, regular = fonts
    ink = (245, 246, 248) if dark_background else (28, 32, 38)
    soft = (190, 196, 205) if dark_background else (78, 86, 98)
    chip_rgb, chip_alpha = ((255, 255, 255), 38) if dark_background else ((20, 24, 30), 24)
    baseline = margin + size * bold.ascent / (bold.ascent - bold.descent)
    draw_text(canvas, cw, ch, bold, title, (cw - bold.width(title, size)) / 2, baseline, size, ink)
    baseline += size * 0.32 + ssize * 1.25
    draw_text(canvas, cw, ch, regular, subtitle, (cw - regular.width(subtitle, ssize)) / 2, baseline, ssize, soft)
    y = ch - margin - len(rows) * chip_h - max(len(rows) - 1, 0) * gap
    for row in rows:
        total = sum(wt for _, wt in row) + gap * (len(row) - 1)
        x = (cw - total) / 2
        for tag, wt in row:
            fill_round_rect(canvas, cw, ch, x, y, x + wt, y + chip_h, chip_h / 2, chip_rgb, chip_alpha)
            draw_text(canvas, cw, ch, regular, tag, x + pad, y + chip_h / 2 + tsize * 0.35, tsize, ink)
            x += wt + gap
        y += chip_h + gap


def make_images(parts, colours, thumbnails=True, extras=True, cover=None):
    """PNG files: 3MF thumbnails (Metadata/...) and, with extras, the render and the MakerWorld covers.
    cover: {"title": str, "subtitle": str, "tags": [str], "fonts": (bold, regular)} - drawn on the MakerWorld covers."""
    if not (thumbnails or extras) or sum(len(p["faces"]) for p in parts) > MAX_RENDER_FACES:
        return {}
    tris = project(parts, colours)
    if not tris:
        return {}
    sw, sh, src = rasterize(tris, SOURCE_LONG_SIDE if extras else 520)
    lum = sum(0.3 * r + 0.59 * g + 0.11 * b for r, g, b in (part_colour(colours, p["extruder"]) for p in parts)) / len(parts) / 255
    dark = lum > 0.55
    background = ((58, 63, 71), (24, 27, 31)) if dark else ((244, 246, 249), (210, 215, 222))
    # targets: name -> (canvas size, model box (x, y, w, h), fill of the box, background, cover text layout)
    targets = {}
    if extras:
        for name, (cw, ch) in IMAGE_SIZES.items():
            info = None
            box = (0, 0, cw, ch)
            if name.startswith("makerworld"):
                if not cover:  # MakerWorld covers only when the user asked for them (--makerworld)
                    continue
                info = cover_layout(cover["fonts"], cw, ch, cover["title"], cover["subtitle"], cover["tags"])
                box = info[-1]
            targets[name] = ((cw, ch), box, COVER_FILL if info is None else 0.94, background, info)
    if thumbnails:
        for name, s in (("Metadata/plate_1.png", 256), ("Metadata/plate_1_small.png", 128)):
            targets[name] = ((s, s), (0, 0, s, s), 0.9, None, None)
    # Scale the source once to the largest target, then derive the smaller ones from it.
    scales = {name: min(fill * box[2] / sw, fill * box[3] / sh, 1.0) for name, (_, box, fill, _, _) in targets.items()}
    top = max(scales.values())
    bw, bh, big = downscale(src, sw, sh, top)
    out = {}
    for name, ((cw, ch), box, fill, bg, info) in targets.items():
        s = scales[name] / top
        iw, ih, img = (bw, bh, big) if s >= 0.999 else downscale(big, bw, bh, s)
        canvas = compose(img, iw, ih, cw, ch, bg, box)
        if info is not None:
            draw_cover_text(canvas, cw, ch, cover["fonts"], info, dark)
        out[name] = png(cw, ch, canvas)
    return out


def write_stl(path, verts, faces, z_offset):
    """Binary STL of one part, lowest point at z = 0."""
    with open(path, "wb") as fh:
        fh.write(b"make-3d".ljust(80, b" ") + struct.pack("<I", len(faces)))
        for f in faces:
            pts = [(verts[i][0], verts[i][1], verts[i][2] + z_offset) for i in f]
            n, _ = face_normal_area(verts, f)
            fh.write(struct.pack("<12fH", *n, *pts[0], *pts[1], *pts[2], 0))


def filament_colours(ps):
    out = []
    for c in ps.get("filament_colour", []):
        m = re.fullmatch(r"#?([0-9a-fA-F]{6})([0-9a-fA-F]{2})?", c.strip())
        out.append(tuple(int(m.group(1)[i:i + 2], 16) for i in (0, 2, 4)) if m else (200, 200, 200))
    return out


# ---------------------------------------------------------------- writing the project

def write_project(template, parts, ps, out, title, images=None):
    """Write a project with `parts` (dicts with name, verts, faces, size, x, y, extruder, settings).
    `images`: PNG files from make_images(); its Metadata/plate_1*.png entries become the project thumbnails."""
    files = {}
    files["[Content_Types].xml"] = template.get("[Content_Types].xml") or (
        b'<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
        b' <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
        b' <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
        b' <Default Extension="png" ContentType="image/png"/>\n'
        b' <Default Extension="gcode" ContentType="text/x.gcode"/>\n</Types>\n')

    # Main model: header (metadata) from the template, objects and build items generated.
    model = template["3D/3dmodel.model"].decode()
    head = model[:model.index("<resources>")]
    head, _ = sub_meta(head, "Title", escape(title))
    for meta in MODEL_META:
        head, _ = sub_meta(head, meta, "")
    resources, items, rels = [], [], []
    for i, p in enumerate(parts):
        mid, wid = 2 * i + 1, 2 * i + 2
        p["mid"], p["wid"], p["tz"] = mid, wid, f"{p['size'][2] / 2:.6g}"
        path = f"/3D/Objects/object_{i + 1}.model"
        resources.append(f'  <object id="{wid}" p:UUID="{i + 1:08x}-61cb-4c03-9d28-80fed5dfa1dc" type="model">\n'
                         f'   <components>\n    <component p:path="{path}" objectid="{mid}" '
                         f'p:UUID="{(i + 1) << 16:08x}-b206-40ff-9872-83e8017abed1" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n'
                         f'   </components>\n  </object>')
        items.append(f'  <item objectid="{wid}" p:UUID="{wid:08x}-b1ec-4553-aec9-835e5b724bb4" '
                     f'transform="1 0 0 0 1 0 0 0 1 {p["x"]:.6g} {p["y"]:.6g} {p["tz"]}" printable="1"/>')
        rels.append(f' <Relationship Target="{path}" Id="rel-{i + 1}" '
                    'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>')
        vx = "\n".join(f'     <vertex x="{x:.6g}" y="{y:.6g}" z="{z:.6g}"/>' for x, y, z in p["verts"])
        tx = "\n".join(f'     <triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in p["faces"])
        files[path[1:]] = (
            '<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" '
            'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" '
            'xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
            'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p">\n'
            ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n <resources>\n'
            f'  <object id="{mid}" p:UUID="{(i + 1) << 16:08x}-81cb-4c03-9d28-80fed5dfa1dc" type="model">\n'
            f'   <mesh>\n    <vertices>\n{vx}\n    </vertices>\n    <triangles>\n{tx}\n    </triangles>\n'
            '   </mesh>\n  </object>\n </resources>\n <build/>\n</model>\n').encode()
    files["3D/3dmodel.model"] = (head + "<resources>\n" + "\n".join(resources) + "\n </resources>\n"
                                 ' <build p:UUID="2c7c17d8-22b5-4d84-8835-1976022ea369">\n' + "\n".join(items)
                                 + "\n </build>\n</model>\n").encode()
    files["3D/_rels/3dmodel.model.rels"] = (
        '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        + "\n".join(rels) + "\n</Relationships>\n").encode()

    # Thumbnails
    thumbs = []
    for name in ("Metadata/plate_1.png", "Metadata/plate_1_small.png"):
        if (images or {}).get(name):
            files[name] = images[name]
            thumbs.append(name)
    root_rels = [' <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>']
    if thumbs:
        root_rels += [' <Relationship Target="/Metadata/plate_1.png" Id="rel-2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/thumbnail"/>',
                      ' <Relationship Target="/Metadata/plate_1.png" Id="rel-4" Type="http://schemas.bambulab.com/package/2021/cover-thumbnail-middle"/>',
                      ' <Relationship Target="/Metadata/plate_1_small.png" Id="rel-5" Type="http://schemas.bambulab.com/package/2021/cover-thumbnail-small"/>']
    files["_rels/.rels"] = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
                            + "\n".join(root_rels) + "\n</Relationships>\n").encode()

    # Object settings and plate
    ms_t = template.get("Metadata/model_settings.config", b"").decode()
    plate_meta = re.findall(r'\s*<metadata key="(?!thumbnail_file|thumbnail_no_light_file|top_file|pick_file)[^"]+" value="[^"]*"/>',
                            (re.search(r"<plate>(.*?)</plate>", ms_t, re.S) or re.match("", "")).group(1) or "") \
        if "<plate>" in ms_t else ['\n    <metadata key="plater_id" value="1"/>', '\n    <metadata key="plater_name" value=""/>',
                                   '\n    <metadata key="locked" value="false"/>']
    plate_meta = [m.strip() for m in plate_meta]
    if thumbs:
        plate_meta.append('<metadata key="thumbnail_file" value="Metadata/plate_1.png"/>')
    ms = ['<?xml version="1.0" encoding="UTF-8"?>', "<config>"]
    for i, p in enumerate(parts):
        name = escape(p["name"], {'"': "&quot;"})
        ms.append(f'  <object id="{p["wid"]}">')
        ms.append(f'    <metadata key="name" value="{name}"/>')
        ms.append(f'    <metadata key="extruder" value="{p["extruder"]}"/>')
        for k, v in p["settings"].items():
            ms.append(f'    <metadata key="{escape(k)}" value="{escape(str(v), {chr(34): "&quot;"})}"/>')
        ms.append(f'    <metadata face_count="{len(p["faces"])}"/>')
        ms.append(f'    <part id="{p["mid"]}" subtype="normal_part" uuid="{uuid.uuid4()}">')
        ms.append(f'      <metadata key="name" value="{name}"/>')
        ms.append('      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>')
        ms.append(f'      <metadata key="source_file" value="{name}.stl"/>')
        ms.append(f'      <metadata key="source_object_id" value="{i}"/>')
        ms.append('      <metadata key="source_volume_id" value="0"/>')
        ms.append('      <metadata key="source_offset_x" value="0"/>')
        ms.append('      <metadata key="source_offset_y" value="0"/>')
        ms.append(f'      <metadata key="source_offset_z" value="{p["tz"]}"/>')
        ms.append(f'      <mesh_stat face_count="{len(p["faces"])}" edges_fixed="0" degenerate_facets="0" '
                  'facets_removed="0" facets_reversed="0" backwards_edges="0"/>')
        ms.append("    </part>")
        ms.append("  </object>")
    ms.append("  <plate>")
    ms += ["    " + m for m in plate_meta]
    for i, p in enumerate(parts):
        ms += ["    <model_instance>", f'      <metadata key="object_id" value="{p["wid"]}"/>',
               '      <metadata key="instance_id" value="0"/>',
               f'      <metadata key="identify_id" value="{100 + i}"/>', "    </model_instance>"]
    ms += ["  </plate>", "  <assemble>"]
    for p in parts:
        ms.append(f'   <assemble_item object_id="{p["wid"]}" instance_id="0" '
                  f'transform="1 0 0 0 1 0 0 0 1 {p["x"]:.6g} {p["y"]:.6g} {p["tz"]}" offset="0 0 0" />')
    ms += ["  </assemble>", "</config>", ""]
    files["Metadata/model_settings.config"] = "\n".join(ms).encode()

    files["Metadata/project_settings.config"] = json.dumps(ps, indent=4, ensure_ascii=False).encode()
    si = template.get("Metadata/slice_info.config", b"").decode()
    header = re.search(r"\s*<header>.*?</header>", si, re.S)
    files["Metadata/slice_info.config"] = ('<?xml version="1.0" encoding="UTF-8"?>\n<config>'
                                           + (header.group(0) if header else "") + "\n</config>\n").encode()
    files["Metadata/cut_information.xml"] = ('<?xml version="1.0" encoding="utf-8"?>\n<objects>\n' + "".join(
        f' <object id="{i + 1}">\n  <cut_id id="0" check_sum="1" connectors_cnt="0"/>\n </object>\n'
        for i in range(len(parts))) + "</objects>\n").encode()
    files["Metadata/filament_sequence.json"] = DEFAULT_FILAMENT_SEQUENCE

    order = ["[Content_Types].xml", "_rels/.rels", "3D/3dmodel.model", "3D/_rels/3dmodel.model.rels"]
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for n in order + sorted(n for n in files if n not in order):
            z.writestr(n, files[n])
    return files


# ---------------------------------------------------------------- Bambu Studio check

def find_bambu_studio():
    env = os.environ.get("BAMBU_STUDIO")
    if env:
        return env if os.path.isfile(env) else None
    for name in ("bambu-studio", "BambuStudio", "bambu-studio.exe"):
        found = shutil.which(name)
        if found:
            return found
    candidates = [r"C:\Program Files\Bambu Studio\bambu-studio.exe",
                  "/Applications/BambuStudio.app/Contents/MacOS/BambuStudio"]
    if sys.platform == "win32":
        try:
            import winreg
            for hive, key in ((winreg.HKEY_LOCAL_MACHINE, r"Software\Microsoft\Windows\CurrentVersion\Uninstall"),
                              (winreg.HKEY_LOCAL_MACHINE, r"Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
                              (winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Uninstall")):
                try:
                    root = winreg.OpenKey(hive, key)
                except OSError:
                    continue
                for i in range(winreg.QueryInfoKey(root)[0]):
                    try:
                        sub = winreg.OpenKey(root, winreg.EnumKey(root, i))
                        if "Bambu Studio" in str(winreg.QueryValueEx(sub, "DisplayName")[0]):
                            candidates.insert(0, str(winreg.QueryValueEx(sub, "DisplayIcon")[0]).split(",")[0].strip('"'))
                    except OSError:
                        pass
        except ImportError:
            pass
    return next((c for c in candidates if os.path.isfile(c)), None)


def slicer_check(path, expected=None, n_objects=None):
    """Slice with Bambu Studio. Returns True (accepted), False (rejected) or None (not available)."""
    exe = find_bambu_studio()
    if not exe:
        print("Bambu Studio check: skipped (Bambu Studio not found; set BAMBU_STUDIO to its executable)")
        return None
    tmp = tempfile.mkdtemp(prefix="bambu3mf_")
    try:
        try:
            proc = subprocess.run([exe, "--slice", "0", "--outputdir", tmp, os.path.abspath(path)],
                                  capture_output=True, timeout=900)
        except (OSError, subprocess.TimeoutExpired) as e:
            print(f"Bambu Studio check: could not run {exe}: {e}")
            return None
        try:
            result = json.load(open(os.path.join(tmp, "result.json"), encoding="utf-8"))
        except (OSError, ValueError):
            print(f"Bambu Studio check: no result from {exe} (exit code {proc.returncode})")
            return None
        if result.get("return_code") != 0:
            print(f"Bambu Studio check: REJECTED: {result.get('error_string')} (code {result.get('return_code')})")
            return False
        ok = True
        plates = result.get("sliced_plates", [])
        if n_objects is not None and sum(len(p.get("objects", [])) for p in plates) != n_objects:
            print(f"Bambu Studio check: FAILED: expected {n_objects} object(s), Bambu Studio sliced "
                  f"{sum(len(p.get('objects', [])) for p in plates)}")
            ok = False
        gcode = "".join(open(os.path.join(tmp, f), encoding="utf-8", errors="replace").read()
                        for f in os.listdir(tmp) if f.endswith(".gcode"))
        for k, v in (expected or {}).items():
            m = re.search(r"^; %s = (.*)$" % re.escape(k), gcode, re.M)
            got = m.group(1).strip() if m else None
            if got is not None and [s.strip('"') for s in got.split(";")] != [v] * len(got.split(";")):
                print(f"Bambu Studio check: FAILED: {k} is {got} in the sliced file, expected {v}")
                ok = False
        seconds = sum(p.get("total_predication", 0) for p in plates)
        grams = {}
        for p in plates:
            for f in p.get("filaments", []):
                grams[f.get("id")] = grams.get(f.get("id"), 0) + f.get("total_used_g", 0)
        used = ", ".join(f"slot {k}: {v:.1f} g" for k, v in sorted(grams.items()))
        warn = " ".join(filter(None, (p.get("warning_message") for p in plates)))
        if ok:
            print(f"Bambu Studio check: OK, sliced in Bambu Studio: about {int(seconds // 3600)} h "
                  f"{int(seconds % 3600 // 60):02d} min, {used}" + (f"; warnings: {warn}" if warn else ""))
        return ok
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------- commands

def load_template(path):
    files = read_zip(path)
    if "Metadata/project_settings.config" not in files or "3D/3dmodel.model" not in files:
        fail(f"{path} is not a project saved by Bambu Studio (no Metadata/project_settings.config)")
    return files, json.loads(files["Metadata/project_settings.config"])


def make_part(stl, name, extruder, settings):
    verts, faces = read_stl(stl)
    lo = [min(v[i] for v in verts) for i in range(3)]
    hi = [max(v[i] for v in verts) for i in range(3)]
    c = [(lo[i] + hi[i]) / 2 for i in range(3)]
    return {"stl": stl, "name": name, "extruder": extruder, "settings": settings,
            "verts": [(x - c[0], y - c[1], z - c[2]) for x, y, z in verts], "faces": faces,
            "size": [hi[i] - lo[i] for i in range(3)]}


def cmd_build(a):
    template, ps = load_template(a.template)
    bed = bed_geometry(ps)
    n_slots = len(ps.get("filament_settings_id", [])) or 1
    # Default finish: ironing on every top surface. Overridden by PARTS.json settings, --set or a part's settings.
    global_settings = {k: v for k, v in DEFAULT_FINISH.items() if k in ps}
    if a.parts:
        try:
            spec = json.load(open(a.parts, encoding="utf-8"))
        except (OSError, ValueError) as e:
            fail(f"cannot read {a.parts}: {e}")
        base = os.path.dirname(os.path.abspath(a.parts))
        global_settings.update({k: str(v) for k, v in spec.get("settings", {}).items()})
        entries = spec.get("parts") or fail(f"{a.parts}: no \"parts\"")
    else:
        if not (a.stl and a.name):
            fail("build needs --stl and --name, or --parts PARTS.json")
        base = os.getcwd()
        entries = [{"stl": a.stl, "name": a.name, "copies": a.copies, "extruder": a.extruder}]
    global_settings.update(parse_set(a.set))
    apply_settings(ps, global_settings)

    # MakerWorld covers: only with --makerworld, i.e. once the user has said yes to them.
    # An English title, a one-line subtitle and a few tags are drawn on both covers.
    cover = None
    spec_cover = (spec.get("cover") or {}) if a.parts else {}
    if a.makerworld and a.no_extras:
        fail("--makerworld and --no-extras cannot be used together")
    if not a.makerworld and (a.cover_title or a.cover_subtitle or a.cover_tags or spec_cover):
        print("NOTE: cover text given without --makerworld: no MakerWorld covers are made "
              "(ask the user first, then add --makerworld)")
    if a.makerworld:
        title_text = (a.cover_title or spec_cover.get("title") or "").strip()
        subtitle = (a.cover_subtitle or spec_cover.get("subtitle") or "").strip()
        tags = [s.strip() for s in (a.cover_tags.split(",") if a.cover_tags else spec_cover.get("tags") or []) if s.strip()]
        if not title_text or not subtitle or not tags:
            fail("the MakerWorld covers need an English title, a one-line subtitle and tags: --cover-title \"...\" "
                 "--cover-subtitle \"...\" --cover-tags \"tag1, tag2\" (or \"cover\": {\"title\": ..., \"subtitle\": ..., "
                 "\"tags\": [...]} in PARTS.json)")
        if len(tags) > 8:
            fail(f"{len(tags)} cover tags: keep at most 8 so that they stay readable")
        try:
            fonts = find_fonts(a.font)
        except (OSError, ValueError, struct.error) as e:
            fail(f"cannot read the font: {e}")
        if not fonts:
            fail("no TrueType font found for the cover text: pass --font PATH.ttf")
        missing = sorted(set(fonts[0].missing(title_text)) | set(fonts[1].missing(" ".join(tags + [subtitle]))))
        if missing:
            fail(f"the cover font has no glyph for: {' '.join(missing)}")
        for problem in cover_text_problems(fonts, title_text, subtitle):
            fail(problem)
        cover = {"title": title_text, "subtitle": subtitle, "tags": tags, "fonts": fonts}
    supports_on = ps.get("enable_support") in ("1", ["1"])

    parts, meshes = [], {}
    for n, e in enumerate(entries, 1):
        where = f"part {n} ({e.get('name', '?')})"
        if "stl" not in e or "name" not in e:
            fail(f"{where}: each part needs \"stl\" and \"name\"")
        extruder = int(e.get("extruder") or 1)
        if not 1 <= extruder <= n_slots:
            fail(f"{where}: extruder must be between 1 and {n_slots}")
        settings = {k: str(v) for k, v in (e.get("settings") or {}).items()}
        apply_settings(ps, settings, per_part=True, where=where)
        copies = int(e.get("copies") or 1)
        stl = e["stl"] if os.path.isabs(e["stl"]) else os.path.join(base, e["stl"])
        if stl not in meshes:
            meshes[stl] = make_part(stl, "", 1, {})
            meshes[stl]["label"] = e["name"]
        for k in range(copies):
            p = dict(meshes[stl])
            p.update(name=e["name"] if copies == 1 else f"{e['name']}-{k + 1}", extruder=extruder, settings=settings)
            parts.append(p)

    problems = False
    for p in parts:
        if p["size"][0] > bed[2] or p["size"][1] > bed[3] or p["size"][2] > bed[4]:
            fail(f"{p['name']}: part too large: {p['size'][0]:.1f} x {p['size'][1]:.1f} x {p['size'][2]:.1f} mm "
                 f"for a build volume of {bed[2]:g} x {bed[3]:g} x {bed[4]:g} mm")
    for stl, m in meshes.items():
        label = os.path.basename(stl)
        open_edges, nonmanifold = mesh_defects(m["faces"])
        if open_edges or nonmanifold:
            print(f"WARNING: {label}: mesh is not closed: {open_edges} open edge(s), {nonmanifold} non-manifold "
                  "edge(s). Fix the part before delivering.")
            problems = True
        part_supports = supports_on or any(p["settings"].get("enable_support") == "1" for p in parts if p["stl"] == stl)
        for w in printability(m["verts"], m["faces"], m["size"], part_supports):
            print(f"WARNING: {label}: {w}")
            problems = True
    slots = sorted({p["extruder"] for p in parts})
    tower_note = None
    if len(slots) > 1:
        print(f"NOTE: {len(slots)} AMS slots on one plate ({', '.join(map(str, slots))}): the printer changes filament "
              "on every layer where they alternate, which adds a lot of time and purged filament (see the "
              "Bambu Studio check). Printing each slot on its own plate is much faster.")
        # Keep the prime tower inside the plate (it grows with the part height) and keep parts away from it.
        y_max = bed[1] + bed[3] / 2
        tower_y = y_max - 60
        if "wipe_tower_y" in ps and "wipe_tower_y" not in global_settings:
            current = ps["wipe_tower_y"][0] if isinstance(ps["wipe_tower_y"], list) else ps["wipe_tower_y"]
            if float(current) > tower_y:
                ps["wipe_tower_y"] = [f"{tower_y:g}"] if isinstance(ps["wipe_tower_y"], list) else f"{tower_y:g}"
                tower_note = f"prime tower moved to y={tower_y:g} so that it stays on the plate"
            tower_y = min(tower_y, float(current))
        y_min = bed[1] - bed[3] / 2
        bed = (bed[0], (y_min + tower_y - 5) / 2, bed[2], tower_y - 5 - y_min, bed[4])
    layout(parts, bed, a.spacing)

    files = template
    cleared = clear_personal(ps)
    model = files["3D/3dmodel.model"].decode()
    cleared += [meta for meta in MODEL_META if sub_meta(model, meta, "")[1].strip()]
    if global_settings and "different_settings_to_system" in ps:
        d = ps["different_settings_to_system"]
        keys = set(filter(None, d[0].split(";"))) | {k for k in global_settings if not k.startswith(NOT_PER_PART)}
        d[0] = ";".join(sorted(keys))
    title = a.title or parts[0]["name"]
    images = make_images(parts, filament_colours(ps), thumbnails=not a.no_thumbnail, extras=not a.no_extras,
                         cover=cover)
    written = write_project(template, parts, ps, a.out, title, images)

    # Files delivered with the project: the STL of each part and the images for MakerWorld.
    delivered = []
    if not a.no_extras:
        stem = os.path.splitext(a.out)[0]
        for stl, m in meshes.items():
            name = re.sub(r"[^A-Za-z0-9._-]+", "_", m["label"]).strip("_") or "part"
            out_stl = f"{stem}.stl" if len(meshes) == 1 else f"{stem}-{name}.stl"
            if os.path.abspath(out_stl) == os.path.abspath(stl):
                delivered.append(f"{out_stl} (the input STL, left as it is)")
                continue
            write_stl(out_stl, m["verts"], m["faces"], m["size"][2] / 2)
            delivered.append(out_stl)
        for name in IMAGE_SIZES:
            if name in images:
                with open(f"{stem}-{name}.png", "wb") as fh:
                    fh.write(images[name])
                delivered.append(f"{stem}-{name}.png ({IMAGE_SIZES[name][0]} x {IMAGE_SIZES[name][1]})")

    print(f"{a.out}: {len(parts)} part(s) on the plate")
    for p in parts:
        extra = ", ".join(f"{k}={v}" for k, v in p["settings"].items())
        print(f"  {p['name']}: {p['size'][0]:.1f} x {p['size'][1]:.1f} x {p['size'][2]:.1f} mm at "
              f"({p['x']:.0f}, {p['y']:.0f}), {len(p['faces'])} triangles, AMS slot {p['extruder']}"
              + (f", own settings: {extra}" if extra else ""))
    print(f"project settings changed: {', '.join(f'{k}={v}' for k, v in global_settings.items()) or 'none'}")
    if tower_note:
        print(tower_note)
    print("thumbnail: " + ("added" if "Metadata/plate_1.png" in written else "none"))
    if delivered:
        print("files to deliver with the project:")
        for f in delivered:
            print(f"  {f}")
    elif not a.no_extras:
        print(f"WARNING: no render or MakerWorld images (more than {MAX_RENDER_FACES} triangles)")
    if cleared:
        print(f"personal data cleared: {', '.join(cleared)}")
    if not problems:
        print("mesh checks: OK (closed, flat base, no steep overhangs)")
    if not a.no_check:
        if slicer_check(a.out, global_settings, len(parts)) is False:
            fail("Bambu Studio rejected the project: do not deliver it", code=3)


def cmd_check(a):
    result = slicer_check(a.project)
    sys.exit({True: 0, False: 3, None: 2}[result])


def cmd_audit(a):
    found = audit(read_zip(a.project))
    for k, v in found:
        print(f"PERSONAL DATA? {k} = {v}")
    print("no personal data found" if not found else f"{len(found)} item(s) to check")
    sys.exit(1 if found else 0)


def cmd_make_template(a):
    files, ps = load_template(a.project)
    cleared = clear_personal(ps)
    model = files["3D/3dmodel.model"].decode()
    cleared += [meta for meta in MODEL_META if sub_meta(model, meta, "")[1].strip()]
    dropped = sorted(n for n in files if n.startswith("Auxiliaries/") or n.endswith((".png", ".gcode"))
                     or re.match(r"Metadata/plate_\d+\.json", n))
    bed = bed_geometry(ps)
    empty = [{"name": "piece", "verts": [], "faces": [], "size": [0, 0, 0], "x": bed[0], "y": bed[1],
              "extruder": 1, "settings": {}}]
    write_project(files, empty, ps, a.out, "piece")
    data = open(a.out, "rb").read()
    found = audit(read_zip(a.out))
    fil = ps.get("filament_settings_id", [])
    print(f"{a.out}: template created from {a.project}")
    print(f"  Bambu Studio {ps.get('version', '?')}, printer: {ps.get('printer_settings_id', '?')}, "
          f"process: {ps.get('print_settings_id', '?')}")
    print(f"  filaments ({len(fil)} slots): " + "; ".join(f"{i + 1}: {f}" for i, f in enumerate(fil)))
    print(f"  removed: parts, thumbnails and slicing results ({len(dropped)} file(s)); "
          f"personal data cleared: {', '.join(cleared) or 'none'}")
    print(f"  size {len(data)} bytes, SHA-256 {hashlib.sha256(data).hexdigest()}")
    if found:
        for k, v in found:
            print(f"PERSONAL DATA? {k} = {v}")
        fail("the template still contains data to check (see above)")
    print("  personal data audit: clean")


def main():
    ap = argparse.ArgumentParser(description="Ready-to-print Bambu Studio projects (.3mf) from a template and STL files.",
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    sub = ap.add_subparsers(dest="command", required=True)
    b = sub.add_parser("build", help="build a project")
    b.add_argument("out", metavar="OUTPUT.3mf")
    b.add_argument("--stl", help="part to print (with --name)")
    b.add_argument("--name", help="part name")
    b.add_argument("--copies", type=int, default=1, help="number of copies of --stl (same settings)")
    b.add_argument("--extruder", type=int, default=1, help="AMS slot for --stl (1 to N)")
    b.add_argument("--parts", metavar="PARTS.json", help="several parts, each with its own settings")
    b.add_argument("--set", action="append", default=[], metavar="key=value", help="project-wide setting")
    b.add_argument("--template", default=DEFAULT_TEMPLATE, help="template .3mf project (default: modele_A1.3mf)")
    b.add_argument("--title", help="project title (default: first part name)")
    b.add_argument("--spacing", type=float, default=10.0, help="gap between parts in mm (default 10)")
    b.add_argument("--no-thumbnail", action="store_true", help="do not add a thumbnail to the project")
    b.add_argument("--makerworld", action="store_true",
                   help="also make the two MakerWorld covers (only once the user has agreed); needs --cover-title, "
                        "--cover-subtitle and --cover-tags")
    b.add_argument("--cover-title", help="English title explaining the model, drawn on the MakerWorld covers")
    b.add_argument("--cover-subtitle", help="one-line English description under the title (short text or a few key "
                                            "words separated by ' · ')")
    b.add_argument("--cover-tags", help="comma-separated English tags drawn on the MakerWorld covers (at most 8)")
    b.add_argument("--font", help="TrueType font (.ttf) for the cover text (default: a system font)")
    b.add_argument("--no-extras", action="store_true",
                   help="do not write the STL files and the render next to OUTPUT.3mf")
    b.add_argument("--no-check", action="store_true", help="do not slice the result with Bambu Studio")
    b.set_defaults(func=cmd_build)
    c = sub.add_parser("check", help="slice a project with Bambu Studio")
    c.add_argument("project", metavar="PROJECT.3mf")
    c.set_defaults(func=cmd_check)
    d = sub.add_parser("audit", help="look for personal data")
    d.add_argument("project", metavar="PROJECT.3mf")
    d.set_defaults(func=cmd_audit)
    t = sub.add_parser("make-template", help="turn a saved project into a clean template")
    t.add_argument("project", metavar="PROJECT.3mf")
    t.add_argument("out", metavar="TEMPLATE.3mf")
    t.set_defaults(func=cmd_make_template)
    a = ap.parse_args()
    if getattr(a, "copies", 1) < 1:
        fail("--copies must be at least 1")
    a.func(a)


if __name__ == "__main__":
    main()
