"""Ikony nawigacji i walut. Render: python3 iconkit.py icons_nav.py [nazwa ...]"""
from iconkit import *
from mathutils import Matrix

GOLD, GOLD_D, GOLD_L = "#ffc21f", "#f08c00", "#ffe45c"
INK = "#1b1b2b"

# ---------- pomocnicze bryły ----------
def _mesh(verts, faces, color, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.0, **k):
    me = bpy.data.meshes.new("m"); bm = bmesh.new()
    vs = [bm.verts.new(v) for v in verts]
    for f in faces: bm.faces.new([vs[i] for i in f])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("m", me); bpy.context.collection.objects.link(o)
    return finish(_place_(o, loc, rot), color, bevel, **k)
def _place_(o, loc, rot):
    o.location = loc; o.rotation_euler = [math.radians(a) for a in rot]; bpy.context.view_layer.update(); return o
def arc(cx, cz, r, a0, a1, n=16, rz=None):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cz + (rz or r) * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
def rounded(pts, r, n=6):
    """Zaokrągla narożniki wielokąta (krzywa kwadratowa)."""
    out = []
    for i, p in enumerate(pts):
        p = Vector(p); a = Vector(pts[i - 1]) - p; b = Vector(pts[(i + 1) % len(pts)]) - p
        a = p + a.normalized() * min(r, a.length * .49); b = p + b.normalized() * min(r, b.length * .49)
        for j in range(n + 1):
            t = j / n; q = a * (1 - t) ** 2 + p * 2 * t * (1 - t) + b * t * t; out.append((q.x, q.y))
    return out
def puff(pts, depth, loc=(0, 0, 0), color="#fff", rot=(0, 0, 0), c=(0, 0), p=2.2, rings=14, soft=0, **k):
    """Napompowana poduszka o obrysie pts (x, z), gwiaździstym względem c."""
    n = len(pts); V = []; F = []
    ts = [math.sin(math.pi / 2 * i / rings) for i in range(1, rings + 1)]
    layers = [(t, -1) for t in ts] + [(t, 1) for t in reversed(ts[:-1])]
    R = soft and min(math.hypot(x - c[0], z - c[1]) for x, z in pts) * soft
    for t, s in layers:
        y = s * depth / 2 * max(0, 1 - t ** p) ** (1 / p)
        for x, z in pts:  # soft: wnętrze przechodzi w koło, więc wcięcie obrysu nie robi bruzdy
            d = Vector((x - c[0], z - c[1])); w = t ** 5 if soft else 1; d = d * w + d.normalized() * R * (1 - w)
            V.append((c[0] + d.x * t, y, c[1] + d.y * t))
    for a in range(len(layers) - 1):
        F += [(a * n + i, a * n + (i + 1) % n, (a + 1) * n + (i + 1) % n, (a + 1) * n + i) for i in range(n)]
    V += [(c[0], -depth / 2, c[1]), (c[0], depth / 2, c[1])]; L = (len(layers) - 1) * n
    F += [(i, (i + 1) % n, len(V) - 2) for i in range(n)] + [(L + i, L + (i + 1) % n, len(V) - 1) for i in range(n)]
    return _mesh(V, F, color, loc, rot, **k)
def lathe(prof, loc=(0, 0, 0), color="#fff", rot=(0, 0, 0), n=64, **k):
    V = [(r * math.cos(2 * math.pi * j / n), r * math.sin(2 * math.pi * j / n), z) for r, z in prof for j in range(n)]
    F = [(a * n + j, a * n + (j + 1) % n, (a + 1) * n + (j + 1) % n, (a + 1) * n + j) for a in range(len(prof) - 1) for j in range(n)]
    F += [tuple(range(n)), tuple(range((len(prof) - 1) * n, len(prof) * n))]
    return _mesh(V, F, color, loc, rot, **k)
def holed(outer, inner, depth, loc=(0, 0, 0), color="#fff", rot=(0, 0, 0), bevel=.06, **k):
    n = len(outer); V = [(x, y, z) for y in (-depth / 2, depth / 2) for L in (outer, inner) for x, z in L]; F = []
    for i in range(n):
        j = (i + 1) % n
        F += [(i, j, n + j, n + i), (2 * n + i, 2 * n + j, 3 * n + j, 3 * n + i), (i, j, 2 * n + j, 2 * n + i), (n + i, n + j, 3 * n + j, 3 * n + i)]
    k.setdefault("smooth", False)
    return _mesh(V, F, color, loc, rot, bevel, **k)
def tube(pts, r, color, loc=(0, 0, 0), radii=None, outline=True, cyclic=False):
    cu = bpy.data.curves.new("tube", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 6; cu.use_fill_caps = True
    s = cu.splines.new("POLY"); s.points.add(len(pts) - 1); s.use_cyclic_u = cyclic
    for i, p in enumerate(pts): s.points[i].co = (*p, 1); s.points[i].radius = radii[i] if radii else 1
    o = bpy.data.objects.new("tube", cu); bpy.context.collection.objects.link(o); o.location = loc
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.convert(target="MESH"); o = bpy.context.object
    if not cyclic:
        rr = radii or [1] * len(pts)
        for p, q in ((pts[0], rr[0]), (pts[-1], rr[-1])):
            ball(r * q * .995, tuple(a + b for a, b in zip(p, loc)), color, outline=outline)
    return finish(o, color, outline=outline)
def group(before, m):
    """Przekształca wszystko, co powstało po zapamiętanym zbiorze before."""
    for o in list(bpy.context.scene.objects):
        if o.type == "MESH" and o not in before: o.matrix_world = m @ o.matrix_world
    bpy.context.view_layer.update()
def now(): return set(bpy.context.scene.objects)
def move(x=0, y=0, z=0): return Matrix.Translation((x, y, z))
def spin(a, ax="Y"): return Matrix.Rotation(math.radians(a), 4, ax)
def shine(pts, y, r=.05): tube([(x, y, z) for x, z in pts], r, "#ffffff", outline=False)
def polar(n, f, off=0): return [(f(2 * math.pi * i / n + off) * math.cos(2 * math.pi * i / n + off), f(2 * math.pi * i / n + off) * math.sin(2 * math.pi * i / n + off)) for i in range(n)]
def ngon_r(sides, r, rot=0):
    s = 2 * math.pi / sides
    return lambda a: r * math.cos(s / 2) / math.cos(((a - rot) % s) - s / 2)

# ---------- ikony ----------
def icon_cash():
    for i in range(3):
        z = -0.42 + i * 0.38; r = (7, -5, 4)[i]; b = now()
        box((2.0, 1.25, 0.34), (0, 0, z), "#2fc648", bevel=.06)
        for d in (-.07, .05): box((2.02, 1.27, .03), (0, 0, z + d), "#1c9a38", bevel=0, outline=False)
        box((.52, 1.3, .37), (0, 0, z), "#fff0b0", bevel=.04)
        group(b, spin(r, "Z"))
    b = now()
    for s in (-1, 1): box((.62, 1.02, .03), (s * .61, 0, .53), "#8ff08a", bevel=.01, outline=False)
    cyl(.36, .04, (0, 0, .53), "#1c9a38", bevel=.01, outline=False)
    group(b, spin(4, "Z")); b = now()
    cyl(.58, .2, color=GOLD, rot=(90, 0, 0), bevel=.06); cyl(.46, .05, (0, -.1, 0), GOLD_L, rot=(90, 0, 0), bevel=.02, outline=False)
    text("$", .95, (0, -.14, 0), "#a85a00", depth=.03, outline=False)
    group(b, move(.62, -.95, -.2) @ spin(8, "Z") @ spin(-25, "X"))
    return dict(view=(.5, -2.4, 1.9))

def icon_star():
    puff(rounded(star_points(5, 1.05, .6), .2), .75, color=GOLD, p=1.7)
    puff(rounded(star_points(5, .62, .36), .12), .2, (0, -.3, 0), GOLD_L, p=1.7, outline=False)
    shine([(-.5, .27), (-.3, .3)], -.27, .05)

def icon_luck():
    leaf = []
    for i in range(48):
        t = 2 * math.pi * i / 48; leaf.append((.031 * 16 * math.sin(t) ** 3, .034 * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) + .58))
    tube([(0, .1, 0), (.12, .1, -.5), (.3, .1, -.85), (.6, .1, -1.15)], .12, "#1f9e35", radii=[.8, .9, 1, 1.25])
    for k in range(4):
        b = now(); g = ("#3ddc4e", "#2cc743")[k % 2]; puff(leaf, .5, color=g, c=(0, .55), soft=1.1, outline=False); shape(leaf, .1, color=g, bevel=0)
        tube([(0, -.2, .2), (0, -.27, .5), (0, -.25, .7)], .035, "#b6ff8a", outline=False)
        group(b, spin(45 + 90 * k))
    ball(.17, (0, -.18, 0), "#b6ff8a")

def icon_power():
    S, D = "#ffb870", "#ff9f50"
    cyl(.4, .7, (0, 0, -.85), S, r2=.46)
    cyl(.53, .36, (0, 0, -.85), "#ff3b3b", bevel=.1); cyl(.545, .1, (0, 0, -.85), "#ffffff", bevel=.03, outline=False)
    box((1.3, .85, 1.0), (0, .1, .02), S, bevel=.28)
    for i in range(4):
        x = -.54 + .36 * i; z = (.27, .36, .34, .24)[i]
        box((.37, .62, .74), (x, -.22, z), S, bevel=.17, segs=6)
    tube([(-.62, -.3, -.3), (-.3, -.58, -.22), (.2, -.62, -.16)], .2, D)
    for x, z in ((-.56, .5), (-.2, .59), (.16, .57), (.52, .47)): shine([(x - .05, z), (x + .04, z)], -.51, .035)

def _heart(s=1):
    return [(s * .064 * 16 * math.sin(t) ** 3, s * .064 * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) + .1) for t in [2 * math.pi * i / 72 for i in range(72)]]
def icon_health():
    puff(_heart(), .95, color="#ff2d46", c=(0, .12), rings=24, soft=1.15, outline=False)
    shape(_heart(.99), .12, color="#ff2d46", bevel=0)  # sam kontur sylwetki, bez pęknięć we wcięciu
    tube([(-.68, -.33, .28), (-.6, -.35, .5), (-.4, -.33, .6)], .085, "#ffffff", outline=False)
    ball(.085, (-.68, -.36, .04), "#ffffff", outline=False)

def icon_shop():
    R, D = "#ff3f3f", "#c81e35"
    tube([(x, .1, z) for x, z in arc(0, .1, .72, 0, 180, 24, .95)], .1, "#ffffff")
    ball(.3, (-.42, .1, .3), "#3ddc4e"); box((.42, .3, .6), (.05, .15, .36), "#35a8ff", rot=(0, 10, 0)); ball(.27, (.48, .1, .28), GOLD)
    shape(rounded([(-.98, .12), (.98, .12), (.74, -.95), (-.74, -.95)], .14), .95, color=R, bevel=.08)
    for i in range(4):
        x = -.54 + .36 * i
        box((.15, .06, .56), (x * .95, -.49, -.44), D, rot=(0, -x * 13, 0), bevel=.05, outline=False)
    box((2.2, 1.15, .27), (0, 0, .12), "#ffffff", bevel=.1)

def _sword(blade="#dff1ff", grip="#e0343c"):
    shape([(-.21, -.35), (.21, -.35), (.21, 1.12), (0, 1.45), (-.21, 1.12)], .2, color=blade, bevel=.05)
    shape([(.0, -.35), (.17, -.35), (.17, 1.1), (0, 1.36)], .05, (0, -.1, 0), "#8fc3ec", bevel=0, outline=False)
    box((.92, .34, .22), (0, 0, -.4), GOLD, bevel=.09)
    for s in (-1, 1): ball(.15, (s * .46, 0, -.36), GOLD)
    cyl(.115, .5, (0, 0, -.72), grip)
    for z in (-.62, -.76, -.9): cyl(.125, .045, (0, 0, z), "#8c1a2b", bevel=.01, outline=False)
    ball(.19, (0, 0, -1.05), GOLD)
def icon_sword():
    for s, y in ((-1, .2), (1, -.2)):
        b = now(); _sword(grip="#3b7bff" if s < 0 else "#e0343c"); group(b, move(-s * .14, y, 0) @ spin(45 * s) @ move(z=-.15))

def icon_armor():
    def plate(k, half): return rounded([(x * k, z) for x, z in half] + [(-x * k, z) for x, z in reversed(half)], .1, 4)
    shape(plate(1, [(.3, .55), (.42, .95), (.8, .9), (.86, .1), (.7, -.4), (.74, -.95)]), .8, color="#4f9be6", bevel=.12)
    shape(plate(1, [(.22, .36), (.5, .58), (.68, .5), (.7, .1), (.5, -.12), (.1, -.24)]), .12, (0, -.42, 0), "#a9dcff", bevel=.05)
    for z, w in ((-.32, .5), (-.5, .54)): box((w * 2, .08, .09), (0, -.41, z), "#2c6db5", bevel=.03, outline=False)
    for s in (-1, 1):
        ball(.46, (s * .84, 0, .62), GOLD, scale=(1, 1.05, .9)); ring(.42, .07, (s * .87, 0, .46), GOLD_D, rot=(0, s * 12, 0), outline=False)
        ball(.1, (s * .84 - .12, -.42, .82), "#ffffff", outline=False)
    box((1.6, .95, .28), (0, 0, -.8), GOLD, bevel=.08); box((.42, .2, .4), (0, -.45, -.8), "#ffffff", bevel=.07)
    puff(star_points(2, .32, .23), .34, (0, -.5, .16), "#ff3b4e", p=1.4)

def _arrow(color, depth=.45, **k):
    p = [(0, .95), (.98, 0), (.42, 0), (.42, -.8), (-.42, -.8), (-.42, 0), (-.98, 0)]
    return shape(rounded(p, .12, 5), depth, color=color, bevel=.1, **k)
def icon_upgrades():
    b = now(); _arrow("#b9f52e"); group(b, move(.62, .35, .42) @ Matrix.Scale(.88, 4))
    b = now(); _arrow("#25c93f"); shape(rounded([(0, .72), (.6, .13), (.28, .13), (.28, -.66), (-.28, -.66), (-.28, .13), (-.6, .13)], .08, 4), .05, (0, -.23, 0), "#5cf060", bevel=.02, outline=False)
    group(b, move(-.4, -.15, -.25))

def icon_backpack():
    O, D = "#ff7a1f", "#d9480f"
    tube([(x, .1, z) for x, z in arc(0, .85, .3, 0, 180, 16, .36)], .09, "#6b3416")
    for s in (-1, 1): box((.36, .55, .85), (s * .82, .05, -.45), D, bevel=.15)
    b = box((1.5, .9, 1.9), (0, 0, -.02), O, bevel=.38, segs=8)
    box((1.12, .4, .72), (0, -.46, -.5), "#ffa53d", bevel=.16)
    box((.9, .06, .09), (0, -.67, -.3), D, bevel=.03, outline=False)
    box((1.56, .62, .66), (0, -.22, .44), D, bevel=.25, segs=6)
    for s in (-1, 1):
        box((.19, .12, .62), (s * .42, -.56, .18), "#6b3416", bevel=.05); box((.29, .14, .24), (s * .42, -.62, -.04), GOLD, bevel=.05)

def icon_portal():
    P = "#7a1fe0"
    disc = arc(0, .1, .72, 0, 180, 24) + [(-.72, -.9), (.72, -.9)]
    shape(disc, .2, (0, .1, 0), mat(P, glow=.35), bevel=0, outline=False)
    for k, c in enumerate(("#ff6bff", "#5ce1ff", "#d9a0ff")):
        pts = []; rad = []
        for i in range(40):
            t = i / 39; a = 2.1 * math.pi * t + k * 2 * math.pi / 3; r = .04 + .62 * t; pts.append((r * math.cos(a), -.03, r * math.sin(a) * 1.08 - .02)); rad.append(.55 + .9 * math.sin(math.pi * t))
        tube(pts, .075, mat(c, glow=.6), radii=rad, outline=False)
    ball(.15, (0, -.06, -.02), mat("#ffffff", glow=.8), outline=False)
    G = ("#8c93b0", "#a9b1cc")
    for i in range(7):
        a = 180 * (i + .5) / 7; x, z = .92 * math.cos(math.radians(a)), .1 + .92 * math.sin(math.radians(a))
        box((.36, .56, .44), (x, 0, z), GOLD if i == 3 else G[i % 2], rot=(0, 90 - a, 0), bevel=.07)
    for s in (-1, 1):
        for j in range(2): box((.4, .56, .46), (s * .84, 0, -.16 - .48 * j), G[(j + 1) % 2], bevel=.07)
    box((2.5, .95, .26), (0, -.05, -.98), "#6d7494", bevel=.08)

def icon_settings():
    N = 8; pts = []
    for i in range(N):
        for a, r in ((-17, .74), (-11, 1.05), (11, 1.05), (17, .74)):
            t = math.radians(360 / N * i + a); pts.append((r * math.cos(t), r * math.sin(t)))
    inner = [(.4 * x / math.hypot(x, z), .4 * z / math.hypot(x, z)) for x, z in pts]
    holed(pts, inner, .5, color="#b9c4d8", bevel=.07)
    ring(.55, .1, (0, -.24, 0), "#5b6a8c", outline=False); ring(.4, .07, (0, -.2, 0), "#eef4ff", outline=False)

def icon_gift():
    P, Y = "#ff3f8e", "#ffd52e"
    box((1.6, 1.5, 1.15), (0, 0, -.42), P, bevel=.08); box((1.84, 1.74, .4), (0, 0, .24), "#ff6fae", bevel=.09)
    box((.36, 1.56, 1.16), (0, 0, -.42), Y, bevel=.03, outline=False); box((1.66, .36, 1.16), (0, 0, -.42), Y, bevel=.03, outline=False)
    box((.4, 1.8, .44), (0, 0, .24), Y, bevel=.06, outline=False); box((1.9, .4, .44), (0, 0, .24), Y, bevel=.06, outline=False)
    for s in (-1, 1): ring(.27, .13, (s * .37, -.05, .7), Y, scale=(1.25, .85, 1.3), rot=(90, s * 28, 0))
    ball(.2, (0, -.1, .56), "#ffb300")
    return dict(view=(1.0, -2.8, 1.0))

def icon_play():
    cyl(1.0, .4, color="#1fae3a", rot=(90, 0, 0), bevel=.12, segs=6); cyl(.84, .1, (0, -.2, 0), "#43e052", rot=(90, 0, 0), bevel=.05, outline=False)
    shape(rounded([(-.36, .56), (.62, 0), (-.36, -.56)], .16), .26, (0, -.3, 0), "#ffffff", bevel=.07)
    tube([(x, -.25, z) for x, z in arc(0, 0, .73, 115, 155, 10)], .05, "#d5ffd0", outline=False)

def icon_exit():
    W = "#ffffff"
    box((1.3, .2, 1.9), (-.35, .12, 0), INK, bevel=.02)
    for s in (-1, 1): box((.2, .4, 2.05), (-.35 + s * .66, 0, 0), W, bevel=.05)
    box((1.52, .4, .2), (-.35, 0, .96), W, bevel=.05)
    b = now(); box((.98, .14, 1.78), (.49, 0, 0), "#ff3b3b", bevel=.04)
    for z in (.42, -.4): box((.62, .06, .6), (.49, -.07, z), "#c41f30", bevel=.05, outline=False)
    ball(.1, (.84, -.13, .02), GOLD); group(b, move(-.9, -.15, -.03) @ spin(-52, "Z"))
    b = now(); shape(rounded([(-.62, .2), (.08, .2), (.08, .52), (.68, 0), (.08, -.52), (.08, -.2), (-.62, -.2)], .07, 4), .3, color=GOLD, bevel=.06)
    group(b, move(.62, -.55, -.05))

def icon_skull():
    G, D = "#8be04e", "#5fb532"
    ball(.95, (0, 0, .2), G, scale=(1.05, .9, .9)); box((1.05, .9, .62), (0, -.12, -.62), G, bevel=.18, segs=6)
    ball(.42, (.1, .06, .84), "#ff7fb4", scale=(1.5, 1.4, .75)); 
    for x in (-.2, .1, .4): tube([(x - .06, -.44, .94), (x + .06, -.3, 1.05), (x - .02, 0, 1.14)], .035, "#d6478a", outline=False)
    for s, r in ((-1, .33), (1, .27)):
        ball(r, (s * .4, -.72, .08), INK, scale=(1, .5, 1.08), outline=False)
        ball(r * .42, (s * .4 + .03, -.88, .08), mat("#ff3b3b" if s < 0 else "#ffe93b", glow=.7), scale=(1, .5, 1), outline=False)
    shape(rounded([(0, .13), (.12, -.09), (-.12, -.09)], .04, 3), .12, (0, -.82, -.28), INK, bevel=.01, outline=False)
    box((.92, .12, .3), (0, -.56, -.68), INK, bevel=.05, outline=False)
    for x in (-.31, -.1, .11, .32): box((.17, .14, .21 if x != .11 else .13), (x, -.61, -.62), "#fffbe0", bevel=.04, outline=False)
    tube([(.5, -.68, .62), (.66, -.55, .46), (.84, -.38, .4)], .03, D, outline=False)
    shine([(-.6, .62), (-.42, .74)], -.6, .06)

def icon_trophy():
    for s in (-1, 1): ring(.36, .1, (s * .66, 0, .42), GOLD_D, scale=(1, 1, 1.1))
    lathe([(.1, -.5), (.14, -.32), (.42, -.12), (.64, .15), (.72, .5), (.74, .92), (.6, .92), (.55, .5), (.3, .1)], color=GOLD)
    ring(.7, .1, (0, 0, .92), GOLD_L, rot=(0, 0, 0)); cyl(.62, .03, (0, 0, .82), "#b86a00", bevel=0, outline=False)
    cyl(.34, .3, (0, 0, -.5), GOLD, r2=.12); cyl(.62, .32, (0, 0, -.8), "#8a4a24", bevel=.07); cyl(.72, .16, (0, 0, -.99), "#5f2f18", bevel=.05)
    box((.5, .1, .17), (0, -.6, -.8), GOLD_L, bevel=.03, outline=False)
    b = now(); puff(star_points(5, .34, .17), .22, color="#ffffff", p=1.5); group(b, move(0, -.68, .42) @ spin(-12, "X"))

def icon_lock():
    pts = [(-.46, 0, -.1)] + [(x, 0, z) for x, z in arc(0, .42, .46, 180, 0, 24)] + [(.46, 0, -.1)]
    tube(pts, .15, "#c3cee2")
    box((1.6, .75, 1.2), (0, 0, -.45), GOLD, bevel=.17, segs=6); box((1.34, .06, .94), (0, -.37, -.45), GOLD_L, bevel=.1, outline=False)
    cyl(.2, .1, (0, -.4, -.32), INK, rot=(90, 0, 0), bevel=.02, outline=False)
    shape([(-.08, -.3), (.08, -.3), (.16, -.75), (-.16, -.75)], .1, (0, -.4, 0), INK, bevel=.02, outline=False)

def icon_check():
    shape(rounded([(-1.0, .02), (-.62, .4), (-.24, .02), (.62, .88), (1.0, .5), (-.24, -.74)], .13, 5), .5, color="#27cf3f", bevel=.11)
    shape(rounded([(-.8, .02), (-.62, .2), (-.24, -.18), (.62, .68), (.8, .5), (-.24, -.54)], .06, 4), .05, (0, -.25, 0), "#74f56a", bevel=.02, outline=False)

def icon_info():
    cyl(1.0, .4, color="#ffffff", rot=(90, 0, 0), bevel=.12, segs=6); cyl(.83, .1, (0, -.2, 0), "#1e8dff", rot=(90, 0, 0), bevel=.05, outline=False)
    ball(.19, (0, -.3, .45), "#ffffff", scale=(1, .7, 1))
    shape(rounded([(-.27, .16), (.16, .16), (.16, -.38), (.29, -.38), (.29, -.62), (-.29, -.62), (-.29, -.38), (-.14, -.38), (-.14, -.06), (-.27, -.06)], .05, 3), .24, (0, -.3, 0), "#ffffff", bevel=.05)

def icon_crown():
    n = 80; P = 8; V = []
    top = lambda i: .02 + .68 * (abs(((i / n * P + .0) % 1) - .5) * 2) ** 1.15
    for f in (lambda i: (.92, -.62), lambda i: (.92 + .16 * top(i), top(i)), lambda i: (.82 + .16 * top(i), top(i)), lambda i: (.82, -.62)):
        for i in range(n):
            a = 2 * math.pi * i / n - math.pi / 2; r, z = f(i); V.append((r * math.cos(a), r * math.sin(a) * .8, z))
    F = [(q * n + i, q * n + (i + 1) % n, (q + 1) % 4 * n + (i + 1) % n, (q + 1) % 4 * n + i) for q in range(4) for i in range(n)]
    _mesh(V, F, GOLD, smooth=False, bevel=.03)
    ball(.8, (0, 0, -.3), "#d3203c", scale=(1, .8, .75))
    for i in range(P):
        a = 2 * math.pi * i / P - math.pi / 2; ball(.14, (1.04 * math.cos(a), .83 * math.sin(a), .78), GOLD_L)
    for z in (-.6, -.16): ring(.93, .075, (0, 0, z), GOLD_D, rot=(0, 0, 0), scale=(1, .8, 1), outline=z < -.5)
    for x, c in ((-.6, "#35a8ff"), (0, "#ff2d46"), (.6, "#3ddc4e")):
        y = -.8 * math.sqrt(.95 ** 2 - x * x); ball(.17, (x, y, -.38), c, scale=(1, .6, 1))

def icon_robux():
    n = 48; r6 = ngon_r(6, 1.08); r4 = lambda q: ngon_r(4, q)
    holed(polar(n, r6), polar(n, r4(.47)), .5, color=GOLD, bevel=.045)
    holed(polar(n, ngon_r(6, .84)), polar(n, r4(.6)), .1, (0, -.25, 0), "#ffffff", bevel=.03, outline=False)
