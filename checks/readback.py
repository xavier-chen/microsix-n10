# /// script
# dependencies = ["cad[build123d]"]
# ///
from pathlib import Path
import sys, json
import build123d as b, numpy as np
from PIL import Image, ImageDraw

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "src"))
from arm import bodies
from drive import cyl

preview = root / "preview"
preview.mkdir(exist_ok=True)


def render(parts, path, view=(1.2, -1.52, 1.1), size=(480, 320)):
    n = np.array(view, dtype=float)
    n /= np.linalg.norm(n)
    u = np.cross([0, 0, 1], n)
    u /= np.linalg.norm(u)
    v = np.cross(n, u)
    polys = []
    pc = []
    for sh, base in parts:
        try:
            vs, ts = sh.tessellate(0.08, 0.14)
        except AttributeError:
            vs = []
            ts = []
            for face in sh.faces():
                try:
                    fv, ft = face.tessellate(0.045, 0.11)
                except AttributeError:
                    continue
                ts.extend([tuple(i + len(vs) for i in tr) for tr in ft])
                vs.extend(fv)
        vert = np.array([list(q) for q in vs])
        t = np.asarray(ts)
        if not len(t):
            continue
        points = vert[t]
        normals = np.cross(points[:, 1] - points[:, 0], points[:, 2] - points[:, 0])
        normals /= np.maximum(np.linalg.norm(normals, axis=1)[:, None], 1e-9)
        front = (normals @ n) > 0
        points = points[front]
        normals = normals[front]
        xy = np.stack((points @ u, -(points @ v)), axis=-1)
        depth = (points @ n).mean(axis=1)
        light = 0.72 + 0.28 * np.maximum(
            0, normals @ ((n + v * 0.8 - u * 0.4) / np.linalg.norm(n + v * 0.8 - u * 0.4))
        )
        polys.extend(zip(depth, xy, (light[:, None] * np.array(base)).astype(int)))
        pc.append(xy.reshape((-1, 2)))
    pts = np.concatenate(pc)
    lo, hi = pts.min(0), pts.max(0)
    w, h = size
    scale = min((w - 30) / (hi[0] - lo[0]), (h - 22) / (hi[1] - lo[1]))
    shift = np.array([w, h]) / 2 - (lo + hi) / 2 * scale
    im = Image.new("RGB", (w * 2, h * 2), "#f1f5f4")
    draw = ImageDraw.Draw(im)
    for _, xy, co in sorted(polys, key=lambda a: a[0]):
        pix = np.round((xy * scale + shift) * 2).astype(int)
        color = tuple(int(x) for x in co)
        draw.polygon(list(map(tuple, pix)), fill=color, outline=color)
    im.resize((w, h), Image.Resampling.LANCZOS).save(path)


check = {}
for file in sorted((root / "hardware" / "打印件_STEP").glob("*.step")):
    sh = b.import_step(file)
    sol = sh.solids()
    code = file.stem.split("_")[0]
    check[code] = dict(
        solids=len(sol),
        valid=all(x.is_valid for x in sol),
        size_mm=list(np.round(list(sh.bounding_box().size), 3)),
    )
    assert len(sol) == 1 and check[code]["valid"]
    color = (
        (173, 188, 190)
        if code.startswith(("P", "T"))
        else (87, 106, 110)
        if code.startswith("F")
        else (195, 168, 116)
        if code in ("G03", "G04")
        else (119, 158, 142)
        if code == "P16"
        else (156, 171, 177)
    )
    render([(sh, color)], preview / (code + ".png"), view=(-1, -1.5, 1.28))
(root / "checks" / "STEP_parts.json").write_text(json.dumps(check, indent=2))
gs, ps, fs = bodies()
access = {}
for i, j in [(0, 1), (3, 4)]:
    fr = fs[i]
    tip = 15.115
    # central hex tool radius 0.87 mm (1.5 mm hex across flats), enters opposite transverse shell
    bit = fr * cyl(0.87, tip + 0.01, tip + 48)
    contacts = []
    for g in (gs[j], ps[j]):
        for item in g.children:
            if item.label in ("Spindle_retainer",):
                continue
            if item.distance_to(bit) > 1e-6:
                continue
            for s in item.solids():
                res = s.intersect(bit)
                vol = sum(abs(k.volume) for k in (res or []))
                if vol > 0.003:
                    contacts.append((item.label, round(vol, 3)))
    access["J" + str(j + 1)] = contacts
(root / "checks" / "driver_access.json").write_text(json.dumps(access, indent=2))
print("tool", access, flush=True)
