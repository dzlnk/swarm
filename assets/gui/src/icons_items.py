"""Ikony mieczy i zbroi (item_<id>) z modeli, które są w grze (assets/Gear.rbxmx).
Najpierw: lune run assets/gui/src/gear_to_json.luau /tmp/gear.json"""
import json
from iconkit import *
import iconkit
GEAR = json.load(open("/tmp/gear.json"))

def _verts(p):
    x, y, z = (s / 2 for s in p["size"])
    if p["shape"] == "Wedge":  # pełna ściana z tyłu (+Z), skos od przodu
        return [(-x, -y, -z), (x, -y, -z), (x, -y, z), (-x, -y, z), (x, y, z), (-x, y, z)], [(0, 1, 2, 3), (3, 2, 4, 5), (0, 5, 4, 1), (1, 4, 2), (0, 3, 5)]
    if p["shape"] == "Cylinder":  # oś X
        n = 24; r = min(y, z)
        v = [(s, r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for s in (-x, x) for i in range(n)]
        return v, [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    if p["shape"] == "Ball":
        r = min(x, y, z); n, m = 20, 12; v = [(0, -r, 0)]; f = []
        for j in range(1, m):
            a = math.pi * j / m
            v += [(r * math.sin(a) * math.cos(2 * math.pi * i / n), -r * math.cos(a), r * math.sin(a) * math.sin(2 * math.pi * i / n)) for i in range(n)]
        v.append((0, r, 0)); top = len(v) - 1
        for i in range(n):
            k = (i + 1) % n; f += [(0, 1 + i, 1 + k), (top, top - n + k, top - n + i)]
            f += [(1 + j * n + i, 1 + j * n + k, 1 + (j + 1) * n + k, 1 + (j + 1) * n + i) for j in range(m - 2)]
        return v, f
    v = [(a * x, b * y, c * z) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
    return v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]

def _item(name):
    item = GEAR[name]; sword = item["kind"] == "Swords"; made = []; every = []
    parts = item["parts"]
    if not sword:  # popiersie na ciemnym manekinie, bez butów
        parts = [p for p in parts if p["cf"][1] > 1.9]
        for size, at in (((1.1, 1.1, 1.1), (0, 4.58, 0)), ((1.9, 1.9, 0.9), (0, 3.0, 0)), ((0.9, 2.1, 0.9), (1.5, 2.95, 0)), ((0.9, 2.1, 0.9), (-1.5, 2.95, 0))):
            parts.append({"shape": "Block", "size": size, "cf": [*at, 1, 0, 0, 0, 1, 0, 0, 0, 1], "color": "#4a5070", "material": "Plastic"})
    for p in parts:
        v, f = _verts(p); c = p["cf"]; out = []
        for a, b, d in v:
            q = [c[i] + c[3 + 3 * i] * a + c[4 + 3 * i] * b + c[5 + 3 * i] * d for i in range(3)]
            out.append(Vector((-q[0], q[2], q[1])))
        made.append((p, out, f)); every += out
    if sword:
        t = math.radians(40)
        for _, out, _f in made:
            for q in out: q.x, q.z = q.x * math.cos(t) + q.z * math.sin(t), -q.x * math.sin(t) + q.z * math.cos(t)
    lo = [min(q[i] for q in every) for i in range(3)]; hi = [max(q[i] for q in every) for i in range(3)]
    k = 2 / max(h - l for l, h in zip(lo, hi)); mid = Vector([(l + h) / 2 for l, h in zip(lo, hi)])
    for p, out, f in made:
        me = bpy.data.meshes.new("p"); bm = bmesh.new(); vs = [bm.verts.new((q - mid) * k) for q in out]
        for face in f: bm.faces.new([vs[i] for i in face])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new("p", me); bpy.context.collection.objects.link(o)
        m = p["material"]
        finish(o, mat(p["color"], 0.25 if m in ("Metal", "DiamondPlate", "Glass", "Ice", "Foil") else 0.5, 0.0, 0.9 if m == "Neon" else 0.0), 0.014, smooth=False, segs=2)
    iconkit.OUTLINE = 0.05
    return {"view": (0.25, -3, 0.25)} if sword else {"view": (0.75, -3, 0.45)}

for _name in GEAR:
    globals()["icon_item_" + _name] = (lambda n: lambda: _item(n))(_name)
