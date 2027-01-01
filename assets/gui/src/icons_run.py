"""Ikony kart ulepszeń (up_*) i portrety bossów (boss_*)."""
from iconkit import *
import random
from contextlib import contextmanager
from mathutils import Matrix, Euler

STEEL, STEEL_D, GOLD, WHITE, DARK = "#c9d6ea", "#7f90ad", "#ffc21f", "#ffffff", "#2a2638"
FRONT = dict(view=(0.32, -3.0, 0.42))

# ---------- pomocnicze ----------
@contextmanager
def group(loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
    """Wszystkie bryły zbudowane w bloku zostają razem przekształcone."""
    before = set(bpy.data.objects); yield
    M = Matrix.Translation(loc) @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4() @ Matrix.Scale(scale, 4)
    bpy.context.view_layer.update()
    for o in set(bpy.data.objects) - before:
        o.data.transform(M @ o.matrix_world); o.matrix_world = Matrix.Identity(4)

def rod(a, b, r1, r2=None, color=WHITE, bevel=0.04, **k):
    a, b = Vector(a), Vector(b); d = b - a
    e = d.to_track_quat("Z", "Y").to_euler()
    return cyl(r1, d.length, (a + b) / 2, color, rot=[math.degrees(x) for x in e], r2=r2, bevel=bevel, **k)

def tube(pts, radii, color, **k):
    """Gładka rura/róg przez punkty 3D, ze zmiennym promieniem."""
    cu = bpy.data.curves.new("tube", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 1; cu.bevel_resolution = 6
    cu.use_fill_caps = True; cu.resolution_u = 12
    s = cu.splines.new("NURBS"); s.points.add(len(pts) - 1); s.order_u = 3; s.use_endpoint_u = True
    for p, q, r in zip(s.points, pts, radii): p.co = (*q, 1); p.radius = r
    o = bpy.data.objects.new("tube", cu); bpy.context.collection.objects.link(o)
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.convert(target="MESH"); o = bpy.context.object
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    return finish(o, color, **k)

def blob(size, loc, color, p=0.6, rot=(0, 0, 0), taper=0.0, **k):
    """Zaokrąglona bryła (superelipsoida); p<1 = bardziej kanciasta; taper>0 = węższa u dołu."""
    o = ball(1, (0, 0, 0), color, **k)
    for v in o.data.vertices:
        x, y, z = [math.copysign(abs(c) ** p, c) for c in v.co]; f = 1 + taper * z
        v.co = (x * size[0] * f, y * size[1] * f, z * size[2])
    o.location = loc; o.rotation_euler = [math.radians(a) for a in rot]
    return o

def rock(r, loc, color, scale=(1, 1, 1), seed=0, amp=0.16, rot=(0, 0, 0), bevel=0.04, **k):
    bpy.ops.mesh.primitive_ico_sphere_add(radius=r, subdivisions=2); o = bpy.context.object; rnd = random.Random(seed)
    for v in o.data.vertices: v.co *= 1 + rnd.uniform(-amp, amp)
    return finish(_pl(o, loc, rot, scale), color, bevel, smooth=False, segs=2, **k)
def _pl(o, loc, rot, scale):
    import iconkit; return iconkit._place(o, loc, rot, scale)

def mir(pts): return [(-x, z) for x, z in reversed(pts)]
def both(f):
    for s in (-1, 1): f(s)

def angry_eye(s, x, y, z, w=0.3, h=0.26, color="#ffe93b", pupil=DARK, socket=None, tilt=0.55, glow=0.7):
    """Skośne, groźne oko; s = strona."""
    pts = [(-w * .5, -h * .1), (-w * .32, -h * .48), (w * .3, -h * .48), (w * .55, -h * .05), (w * .5, h * .5), (-w * .5, h * (.5 - tilt))]
    if s < 0: pts = mir(pts)
    if socket: shape([(a * 1.45, b * 1.45) for a, b in pts], 0.1, (s * x, y + 0.04, z), socket, bevel=0.02, outline=False)
    shape(pts, 0.12, (s * x, y, z), mat(color, glow=glow), bevel=0.03)
    if pupil: ball(h * .19, (s * (x - w * .02), y - 0.09, z - h * .1), pupil, scale=(1, .4, 1.25), outline=False)

def brow(s, x, y, z, w, t, color, a=24, d=0.22): box((w, d, t), (s * x, y, z), color, rot=(0, -s * a, 0), bevel=0.06)
def fang(x, y, z, r, h, up=False, color="#fff6dc", lean=0):
    d = h if up else -h; rod((x, y, z), (x + lean, y - 0.02, z + d), r, 0.015, color, bevel=0.012, verts=20)
def ell(rx, rz, n=40, a0=0, a1=360):
    return [(rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)), rz * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + (a1 - a0 < 360))]
def flame(w, h, depth, loc, color, rot=(0, 0, 0), glow=0.5, **k):
    p = [(0, -.5), (.42, -.36), (.52, -.02), (.34, .3), (.3, .08), (.12, .28), (.16, 1.0), (-.18, .62), (-.24, .28), (-.36, .5), (-.54, .05), (-.42, -.36)]
    shape([(x * w, z * h) for x, z in p], depth, loc, mat(color, glow=glow), rot=rot, bevel=0.03, **k)
def tufts(n, r0, r1, loc, depth, color, sx=1, sz=1, a0=0, a1=360, jit=0.12, seed=1, rot=(0, 0, 0), skew=0.35, **k):
    """Poszarpana tarcza futra."""
    rnd = random.Random(seed); p = []; st = (a1 - a0) / n
    for i in range(n):
        a = a0 + st * i; b = a + st * (.5 + skew); q = r1 * (1 + rnd.uniform(-jit, jit))
        for ang, r in ((a, r0), (b, q)):
            t = math.radians(ang); p.append((math.cos(t) * r * sx, math.sin(t) * r * sz))
    shape(p, depth, loc, color, rot=rot, bevel=0.03, **k)

def sword(L=1.5, w=0.3, blade=STEEL, grip="#8a4b22", guard=GOLD, gem="#ff3b3b"):
    """Pionowy miecz; gardа w z=0, ostrze w górę."""
    shape([(-w / 2, 0), (w / 2, 0), (w / 2, L - w * .7), (0, L), (-w / 2, L - w * .7)], 0.16, color=blade, bevel=0.05)
    shape([(-w * .13, 0.05), (w * .13, 0.05), (w * .13, L - w * 1.1), (0, L - w * .85), (-w * .13, L - w * 1.1)], 0.2, color=WHITE, bevel=0.02, outline=False)
    box((w * 2.4, 0.26, 0.17), (0, 0, -0.02), guard, bevel=0.07)
    cyl(w * .3, 0.42, (0, 0, -0.3), grip); ball(w * .44, (0, 0, -0.55), guard)
    if gem: ball(w * .3, (0, -0.13, -0.02), gem, scale=(1, .6, 1))

def plus(s, depth, loc, color, bevel=0.05, **k):
    a, b = s, s * .36
    shape([(-b, -a), (b, -a), (b, -b), (a, -b), (a, b), (b, b), (b, a), (-b, a), (-b, b), (-a, b), (-a, -b), (-b, -b)], depth, loc, color, bevel=bevel, **k)
def heart_pts(s=1.0, n=64):
    r = []
    for i in range(n):
        t = 2 * math.pi * (i + .5) / n
        r.append((s * 16 * math.sin(t) ** 3 / 16, s * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t) + 2) / 15.5))
    return r[::-1]

# ---------- ulepszenia ----------
def icon_up_damage():
    shape([(x * (1 if i % 4 else 1.18), z * (1 if i % 4 else 1.18)) for i, (x, z) in enumerate(star_points(10, 1.05, .68))], 0.25, (0, .35, 0), "#ff3a1f")
    shape(star_points(10, .84, .54, 72), 0.25, (0, .16, 0), "#ff9a1a"); shape(star_points(8, .56, .36), 0.2, (0, 0, 0), "#ffee52", outline=False)
    with group((-.42, -.35, -.42), (0, 45, 0), 1.12): sword(1.42, .36)
def icon_up_rate():
    shape([(.1, 1.1), (.78, 1.1), (.42, .3), (.92, .3), (-.2, -1.2), (.02, -.22), (-.5, -.22)], .42, color="#ffd21c", bevel=.045)
    for z, x, l in ((.62, -.58, .75), (.12, -.95, .8), (-.4, -.68, .85), (-.86, -.75, .5)):
        box((l, .24, .19), (x, .05, z), "#35d2ff", bevel=.09)
def icon_up_count():
    for a, c, y in ((-48, "#2f9bff", .16), (48, "#ff4a3d", .16), (0, "#ffc21f", -.16)):
        with group((math.sin(math.radians(a)) * .86, y, -.42 - abs(a) * .002), (0, a * .8, 0), 1.0 if a else 1.08):
            shape([(-.2, 0), (.2, 0), (.2, .95), (0, 1.42), (-.2, .95)], .17, color=STEEL, bevel=.04)
            shape([(0, .05), (.2, .05), (.2, .95), (0, 1.42)], .19, color=WHITE, bevel=.01, outline=False)
            box((.68, .3, .2), (0, 0, -.02), c, bevel=.08); cyl(.13, .42, (0, 0, -.3), "#5a3524"); ball(.19, (0, 0, -.56), c)
def icon_up_pierce():
    with group(rot=(0, -38, 0)), group((0, 0, 0), (0, 0, -52)):
        for r, c, y in ((1.05, "#f0323c", .1), (.76, WHITE, .02), (.48, "#f0323c", -.04), (.2, WHITE, -.08)): cyl(r, .24, (0, y, 0), c, rot=(90, 0, 0), outline=r > 1)
        rod((0, 1.45, 0), (0, -1.15, 0), .12, color="#ffb52e")
        rod((0, -.95, 0), (0, -1.75, 0), .42, .01, STEEL, bevel=.03, verts=4, smooth=False)
        for a in (0, 90, 180, 270):
            with group((0, 1.15, 0), (0, a + 45, 0)): shape([(-.3, 0), (.3, 0), (.5, .4), (-.1, .4)], .08, color="#35c8ff", rot=(0, 0, 90), bevel=.02)
    return dict(view=(0, -3, .8))
def icon_up_blades():
    ring(.62, .1, (0, .08, 0), mat("#2fc4ff", glow=.4))
    for i in range(6):
        with group((0, -.02, 0), (0, i * 60, 0)):
            shape([(-.2, .42), (.14, .42), (.36, .66), (.62, .84), (.98, .86), (.72, 1.14), (.3, 1.2), (-.06, 1.02), (-.22, .72)], .16, color=STEEL, bevel=.05)
            shape([(-.0, .6), (.24, .85), (.6, .98), (.72, 1.14), (.3, 1.2), (-.06, 1.02)], .2, color=WHITE, bevel=.02, outline=False)
    cyl(.4, .36, (0, -.05, 0), "#ff8a1c", rot=(90, 0, 0), bevel=.09); ball(.18, (0, -.24, 0), GOLD, scale=(1, .6, 1))
def icon_up_aura():
    for a in (-100, -66, -33, 0, 33, 66, 100):
        with group((0, .4, 0), (0, a, 0)): shape([(-.36, 0), (.36, 0), (.42, .6), (.24, .95), (.08, 1.34 - abs(a) * .001), (-.1, 1.0), (-.38, .7)], .2, color=mat("#17a03a", glow=.25), bevel=.04)
    ball(.86, (0, 0, -.05), mat("#5df03a", glow=.25, rough=.15))
    # kropla-duch: własny symbol trucizny
    shape([(0, .66), (-.16, .4), (-.4, .1), (-.46, -.2), (-.32, -.46), (-.2, -.3), (0, -.52), (.2, -.3), (.32, -.46), (.46, -.2), (.4, .1), (.16, .4)], .36, (0, -.72, -.05), "#0f4a20", bevel=.05, outline=False)
    both(lambda s: ball(.12, (s * .17, -.92, -.1), mat("#f4ff7a", glow=.5), scale=(.85, .4, 1.2), rot=(0, s * -24, 0), outline=False))
    for x, z, r in ((-.92, .5, .2), (.95, .42, .25), (-.88, -.68, .26), (.86, -.8, .19)): ball(r, (x, -.4, z), mat("#c4ff4a", glow=.25, rough=.1))
def icon_up_hp():
    shape(heart_pts(1.05), .7, color="#ff2740", bevel=.12, smooth=True, segs=6)
    plus(.46, .3, (0, -.4, -.02), WHITE, .07); ball(.15, (-.62, -.32, .5), "#ffc3cb", scale=(1.3, .4, .8), rot=(0, -35, 0), outline=False)
def icon_up_regen():
    R = [(.8 * math.sin(math.pi * t) ** .8 * (1.12 - .35 * t), -1 + 2.2 * t) for t in [i / 16 for i in range(17)]]; L = R + [(-x, z) for x, z in R[-2:0:-1]]
    with group((-.12, 0, .1), (0, 32, 0)):
        shape(L, .3, color="#38d43c", bevel=.12); shape([(x * .96, z * .96) for x, z in R], .36, color="#86f04e", bevel=.04, outline=False)
        rod((0, -.05, -1.45), (0, -.05, -.7), .1, .08, "#1c8c2c"); box((.09, .4, 1.6), (0, 0, .02), "#1c8c2c", bevel=.03, outline=False)
        for z in (-.4, .05, .5):
            for s in (-1, 1): box((.42, .4, .07), (s * .2, 0, z + .12), "#1c8c2c", rot=(0, -s * 38, 0), bevel=.02, outline=False)
    plus(.5, .32, (.55, -.45, -.5), WHITE, .08)
def icon_up_armor():
    P = lambda s: [(x * s, z * s) for x, z in [(0, 1.12), (.42, .92), (.92, .84), (.9, .1), (.66, -.5), (.32, -.9), (0, -1.15), (-.32, -.9), (-.66, -.5), (-.9, .1), (-.92, .84), (-.42, .92)]]
    shape(P(1), .3, color=STEEL_D, bevel=.09); shape(P(.76), .3, (0, -.12, 0), STEEL, bevel=.07)
    shape([(0, .82), (.32, .7), (.68, .62), (.66, .08), (.48, -.38), (.24, -.68), (0, -.85)], .3, (0, -.14, 0), "#eef4ff", bevel=.05, outline=False)
    shape(star_points(4, .42, .2), .3, (0, -.2, .02), "#2f9bff", bevel=.06, outline=False)
    for x, z in ((-.76, .7), (.76, .7), (0, -.98), (-.74, 0), (.74, 0)): ball(.08, (x, -.17, z), GOLD, outline=False)
def icon_up_speed():
    S = [(-1.0, -.42), (1.1, -.42), (1.2, -.2), (1.12, .04), (.85, .2), (.55, .3), (.32, .52), (.16, .86), (.0, .95), (-.3, .8), (-.6, .78), (-.86, .98), (-1.02, .9), (-1.06, .3)]
    shape(S, .8, color="#ff3b30", bevel=.12, smooth=True); box((2.42, .94, .28), (.07, 0, -.5), WHITE, bevel=.12)
    shape([(.72, -.4), (1.14, -.4), (1.22, -.2), (1.13, .05), (.86, .22)], .86, color=WHITE, bevel=.06, outline=False)
    for i in range(3): box((.34, .7, .1), (.24 + i * .15, -.09, .72 - i * .2), WHITE, rot=(0, 52 - i * 8, 0), bevel=.03, outline=False)
    for i, (l, a) in enumerate(((1.4, 52), (1.12, 30), (.8, 8))):
        with group((-.2 - i * .05, -.52 - i * .08, -.02 - i * .07), (0, a, 0)):
            shape([(.14, -.12), (.14, .16), (-l * .5, .26), (-l * .85, .22), (-l, .06), (-l * .75, -.12), (-l * .4, -.18)], .16, color=("#ffe98a", "#ffd84a", "#ffb91c")[i], bevel=.06)
def icon_up_pickup():
    def arc(a0, a1, r1, r0): return ell(r1, r1, 24, a0, a1) + ell(r0, r0, 24, a0, a1)[::-1]
    with group((-.12, 0, .12), (0, -140, 0)):
        U = ell(.86, .86, 28, 0, 180) + [(-.86, -.5), (-.36, -.5), (-.36, 0)] + ell(.36, .36, 24, 0, 180)[::-1][1:-1] + [(.36, 0), (.36, -.5), (.86, -.5)]
        shape(U, .5, color="#f5263a", bevel=.09)
        for s in (-1, 1): box((.52, .52, .42), (s * .61, 0, -.68), "#eef3fb", bevel=.08)
    with group((.62, -.42, .82), (0, 20, 0), .95):
        rod((0, 0, 0), (0, 0, .52), .34, .02, mat("#2fb8ff", .12, glow=.25), .02, verts=6, smooth=False); rod((0, 0, 0), (0, 0, -.52), .34, .02, mat("#1a86f5", .12, glow=.2), .02, verts=6, smooth=False)
def icon_up_heal():
    ring(.42, .11, (0, 0, .68), DARK, scale=(1, 1, .8)); box((2.0, .9, 1.4), (0, 0, -.1), "#f32c3c", bevel=.18); box((2.04, .94, .12), (0, 0, .3), "#a81428", bevel=.03, outline=False)
    cyl(.53, .12, (0, -.47, -.14), WHITE, rot=(90, 0, 0)); plus(.36, .16, (0, -.55, -.14), "#f32c3c", .04, outline=False)
    for s in (-1, 1): box((.24, .14, .3), (s * .72, -.45, .32), GOLD, bevel=.05)
def icon_up_reach():
    with group((-.78, 0, -.6), (0, 45, 0)): sword(2.15, .36, gem="#35b8ff")
    with group((.42, -.1, -.42), (0, 45, 0)):
        shape([(0, 1.05), (.32, .66), (.13, .66), (.13, -.66), (.32, -.66), (0, -1.05), (-.32, -.66), (-.13, -.66), (-.13, .66), (-.32, .66)], .24, color="#46e83c", bevel=.05)
def icon_up_crit():
    ring(.78, .13, color="#ff2436")
    for a in range(0, 360, 90):
        with group((0, 0, 0), (0, a, 0)): box((.22, .3, .58), (0, 0, .88), "#ff2436", bevel=.07)
    shape([(x * (1 if i % 4 else 1.25), z * (1 if i % 4 else 1.25)) for i, (x, z) in enumerate(star_points(8, .6, .3))], .3, (0, -.3, 0), "#ffd21c", bevel=.05)
    shape(star_points(4, .32, .13), .3, (0, -.42, 0), WHITE, bevel=.03, outline=False)

# ---------- bossowie ----------
def shoulders(color, w=1.0, z=-1.0, h=.42, d=.5, **k): blob((w, d, h), (0, .15, z), color, .65, **k)
def icon_boss_Butcher():
    R, RD = "#e8443a", "#a81f24"
    shoulders(R, 1.08, -.92); blob((.62, .3, .42), (0, -.28, -1.0), "#f4ead6", .4); ball(.13, (-.25, -.58, -.92), RD, scale=(1.2, .3, 1), outline=False)
    both(lambda s: blob((.17, .13, .23), (s * .8, .05, .15), R, .8))
    blob((.78, .62, .8), (0, 0, .1), R, .62, taper=-.1); blob((.68, .4, .33), (0, -.36, -.42), "#f2685a", .65)
    blob((.8, .66, .13), (0, 0, .72), "#f4ead6", .5); blob((.68, .56, .3), (0, .03, 1.0), WHITE, .7)
    both(lambda s: angry_eye(s, .33, -.66, .24, .42, .36, socket="#5a0f18")); both(lambda s: brow(s, .34, -.68, .48, .54, .17, "#5a1420"))
    blob((.17, .16, .13), (0, -.72, .02), RD, .8)
    box((.92, .16, .3), (0, -.74, -.4), "#4a0a14", bevel=.08, outline=False)
    for i, x in enumerate((-.33, -.11, .11, .33)): fang(x, -.82, -.27, .1, .17); 
    for x in (-.24, .24): fang(x, -.84, -.55, .13, .3, True)
    with group((.98, -.45, -.62), (0, 14, 0), 1.0):
        cyl(.11, .75, (0, 0, -.12), "#8a4b22"); shape([(-.16, .26), (.62, .26), (.66, .5), (.7, 1.12), (.5, 1.24), (-.16, 1.2)], .16, color=STEEL, bevel=.05)
        box((.86, .19, .16), (.22, 0, .4), "#d81c2c", bevel=.02, outline=False); shape([(.42, .26), (.62, .26), (.66, .5), (.7, 1.12), (.5, 1.24), (.42, 1.23)], .2, color=WHITE, bevel=.02, outline=False); cyl(.09, .22, (.02, 0, 1.03), DARK, rot=(90, 0, 0), bevel=0, outline=False)
        ball(.19, (0, -.05, -.1), R, scale=(1, 1, .9))
    return FRONT
def icon_boss_Mutant():
    G, GL, GD = "#4fc72e", "#9af04a", "#2a8a24"
    shoulders(G, .95, -.95); ball(.46, (-.85, .1, -.72), GL); ball(.3, (.95, .1, -.8), GD)
    blob((.8, .6, .72), (0, 0, .02), G, .75, taper=.1); ball(.52, (-.42, .05, .62), GL); ball(.38, (.38, .1, .74), G); ball(.24, (.82, 0, .42), GL); ball(.19, (-.92, -.1, .3), G); ball(.15, (.0, -.05, 1.02), GL)
    ball(.36, (-.34, -.52, .32), WHITE); ball(.19, (-.32, -.82, .27), "#ff3b20", scale=(1, .5, 1), outline=False); ball(.09, (-.31, -.92, .26), DARK, scale=(1, .5, 1.3), outline=False)
    ball(.23, (.36, -.54, .3), "#ffe93b"); ball(.09, (.36, -.75, .27), DARK, scale=(1, .5, 1.3), outline=False)
    brow(-1, .36, -.72, .64, .64, .2, GD, 20); brow(1, .4, -.68, .54, .52, .18, GD, 26)
    blob((.68, .32, .3), (0, -.44, -.42), GL, .7); blob((.56, .1, .19), (0, -.72, -.36), "#14361a", .7, outline=False)
    for x, h in ((-.38, .3), (-.13, .2), (.16, .34), (.4, .22)): fang(x, -.8, -.52, .11, h, True)
    for x, z in ((-.62, .82), (-.2, .92), (.68, -.05)): ball(.07, (x, -.4 if z > 0 else -.5, z - .1), GD, scale=(1, .5, 1), outline=False)
    return FRONT
def icon_boss_Plague():
    P, PD, B = "#8a3df0", "#4a1f96", "#efe0bb"
    shoulders(PD, 1.05, -1.0); tufts(9, .72, .95, (0, .1, -.72), .3, P, sx=1.05, sz=.5, jit=.05, skew=0)
    blob((.68, .6, .74), (0, .1, .05), P, .75); blob((.52, .36, .56), (0, -.3, .02), B, .8)
    tube([(.02, -.35, .02), (-.2, -1.0, .02), (-.62, -1.35, -.22), (-.98, -1.5, -.78)], [.42, .36, .22, .02], B)
    for s, x, y in ((-1, -.42, -.66), (1, .3, -.68)):
        cyl(.27, .2, (x, y, .2), GOLD, rot=(90, 0, s * 14), bevel=.05); cyl(.18, .24, (x, y - .02, .2), mat("#5cff5a", glow=.8), rot=(90, 0, s * 14), outline=False)
    brow(-1, .42, -.84, .42, .42, .12, DARK, 20, .14); brow(1, .3, -.86, .42, .42, .12, DARK, 20, .14)
    with group((0, 0, .58), (-4, 6, 0)):
        cyl(1.1, .14, (0, 0, 0), "#33264f", bevel=.05, scale=(1, .8, 1)); cyl(.62, .74, (0, 0, .4), "#33264f", r2=.52, bevel=.08); cyl(.65, .19, (0, 0, .16), P, r2=.63, bevel=.03)
    for t, x, z in ((.1, -.42, -.24), (.1, -.62, -.4)): ball(.05, (x, -1.62, z), "#8a6a3a", outline=False)
    return FRONT
def icon_boss_Titan():
    C, CL, CD = "#8e98a6", "#b9c3cf", "#5a6472"
    box((2.3, .9, .6), (0, .15, -1.0), CD, bevel=.12); both(lambda s: box((.62, .95, .62), (s * .92, .1, -.78), C, rot=(0, s * 12, 0), bevel=.1))
    box((1.5, 1.2, 1.35), (0, 0, .2), C, bevel=.14); box((1.62, 1.25, .3), (0, -.05, .66), CL, bevel=.08); box((1.3, .5, .5), (0, -.5, -.42), CL, bevel=.1)
    box((1.2, .2, .32), (0, -.56, .33), "#20242e", bevel=.04, outline=False)
    both(lambda s: angry_eye(s, .33, -.68, .32, .46, .3, "#ffb51c", None))
    for x in (-.42, -.14, .14, .42): box((.19, .16, .26), (x, -.76, -.36), "#20242e", bevel=.03, outline=False)
    both(lambda s: cyl(.23, .2, (s * .82, -.05, .12), "#ff9a1a", rot=(0, 90, 0)))
    both(lambda s: cyl(.1, .1, (s * .62, -.7, .66), GOLD, rot=(90, 0, 0), bevel=.02, outline=False))
    for x, h, l in ((-.45, .5, -.12), (.1, .34, .05), (.42, .55, .15)): rod((x, .1, .8), (x + l, .1, .85 + h), .07, color="#c0562a", bevel=.02)
    shape([(-.05, .2), (.08, .0), (-.02, -.1), (.12, -.35), (.02, -.12), (.14, .0), (.05, .2)], .05, (-.5, -.61, .12), "#3a424e", bevel=0, outline=False)
    return FRONT
def icon_boss_Yeti():
    W, WS, F = "#f7fbff", "#c4dcf5", "#6fb4ea"
    shoulders(WS, 1.0, -.98); tufts(18, .92, 1.2, (0, .3, 0), .3, WS, sx=.95, sz=.98, seed=3); tufts(16, .82, 1.04, (0, .02, .02), .3, W, sx=.98, sz=1, seed=5, outline=False)
    blob((.68, .32, .6), (0, -.22, -.06), F, .75)
    both(lambda s: tube([(s * .55, 0, .62), (s * 1.02, -.1, .72), (s * 1.2, -.15, 1.05), (s * .98, -.2, 1.42)], [.24, .2, .14, .02], "#7a5a48"))
    tufts(9, .2, .52, (0, -.42, .5), .25, W, sx=1.35, sz=.7, seed=2, skew=0, outline=False)
    both(lambda s: angry_eye(s, .27, -.56, .1, .38, .34, "#fff04a", socket="#1f4a80")); both(lambda s: brow(s, .3, -.6, .33, .56, .18, W, 22))
    blob((.13, .1, .09), (0, -.56, -.08), "#1f3d6b", .8)
    blob((.44, .1, .2), (0, -.5, -.35), "#16305a", .7)
    both(lambda s: fang(s * .27, -.62, -.52, .13, .46, True)); [fang(x, -.6, -.2, .08, .16) for x in (-.1, .1)]
    return FRONT
def icon_boss_Wendigo():
    B, BD, S = "#8a5630", "#543018", "#f3e6c8"
    tufts(14, .7, 1.05, (0, .35, -.62), .35, BD, sx=1.1, sz=.72, seed=4); tufts(12, .5, .84, (0, .12, -.4), .3, B, sx=1.05, sz=.85, seed=8)
    blob((.56, .42, .46), (0, -.05, .28), S, .8)
    tube([(0, -.2, .28), (0, -.42, -.15), (0, -.62, -.6), (0, -.68, -.92)], [.44, .36, .26, .22], S)
    both(lambda s: angry_eye(s, .3, -.48, .22, .44, .42, "#ff5a1c", None, socket="#24140c", glow=.9))
    both(lambda s: brow(s, .31, -.5, .47, .5, .15, S, 24)); both(lambda s: ball(.085, (s * .11, -.86, -.68), "#24140c", scale=(.8, .5, 1.7), rot=(0, s * 14, 0), outline=False))
    for x in (-.17, 0, .17): fang(x, -.76, -1.0, .075, .2)
    both(lambda s: blob((.3, .12, .14), (s * .72, .05, .3), B, .85, rot=(0, s * 18, 0)))
    A = "#c99a5c"
    def ant(s):
        tube([(s * .26, .05, .6), (s * .5, .05, .95), (s * 1.05, 0, 1.0), (s * 1.2, -.05, 1.75)], [.13, .13, .11, .02], A)
        tube([(s * .5, .02, .86), (s * .42, 0, 1.2), (s * .5, 0, 1.6)], [.11, .09, .02], A); tube([(s * .84, 0, 1.02), (s * .8, 0, 1.3), (s * .88, 0, 1.68)], [.1, .08, .02], A)
        tube([(s * .95, 0, 1.02), (s * 1.25, 0, 1.0), (s * 1.5, 0, 1.25)], [.1, .08, .02], A)
    both(ant); return FRONT
def crystal(x, y, z, r, h, lean, color, glow=.25): 
    with group((x, y, z), (0, lean, 0)):
        rod((0, 0, 0), (0, 0, h * .62), r * .8, r, mat(color, .12, glow=glow), .02, verts=6, smooth=False); rod((0, 0, h * .615), (0, 0, h), r, .01, mat(color, .12, glow=glow), .015, verts=6, smooth=False, outline=True)
def icon_boss_IceWitch():
    SK, H = "#a9e4ff", "#eefaff"
    shoulders("#2f7fd6", .9, -1.02, .36); both(lambda s: tube([(s * .4, .1, .7), (s * 1.0, .05, .4), (s * .82, 0, -.4), (s * 1.08, -.1, -1.2)], [.3, .36, .34, .05], H))
    blob((.72, .5, .7), (0, .16, .2), H, .85); blob((.54, .46, .64), (0, -.12, .02), SK, .85, taper=.18)
    both(lambda s: tube([(0, -.42, .62), (s * .34, -.55, .5), (s * .56, -.42, .1), (s * .6, -.32, -.3)], [.12, .15, .13, .03], H))
    both(lambda s: angry_eye(s, .24, -.6, .08, .36, .28, "#ffffff", "#1450c8", socket="#1d3f9a")); both(lambda s: brow(s, .25, -.62, .28, .4, .09, "#1d3f9a", 24, .12))
    shape([(-.22, .02), (-.08, .08), (0, .04), (.08, .08), (.22, .02), (0, -.1)], .1, (0, -.58, -.34), "#7a2be0", bevel=.02, outline=False)
    ring(.6, .09, (0, 0, .66), "#2f8df5", rot=(0, 0, 0), scale=(1, .85, 1))
    for x, h, l in ((-.52, .42, -24), (-.27, .56, -10), (0, .8, 0), (.27, .56, 10), (.52, .42, 24)): crystal(x, -.38 + abs(x) * .4, .68, .15, h, l, "#46c8ff")
    ball(.13, (0, -.6, .7), mat("#c04bff", .1, glow=.3)); return FRONT
def icon_boss_IceKing():
    K, KD, BE = "#2f62f0", "#1a2f9c", "#e4f5ff"
    shoulders(KD, 1.1, -1.0); both(lambda s: [crystal(s * (.72 + i * .22), .0, -.78 - i * .1, .15, .6 - i * .12, s * (18 + i * 22), "#7fe0ff") for i in range(2)])
    blob((.76, .56, .66), (0, 0, .12), K, .62)
    for i, x in enumerate((-.56, -.3, 0, .3, .56)):
        l = (.6, .78, .92, .78, .6)[i]; rod((x, -.42, -.12), (x * 1.05, -.62, -.18 - l), .26, .02, BE, bevel=.03, verts=20)
    both(lambda s: tube([(0, -.76, -.12), (s * .3, -.82, -.1), (s * .62, -.72, -.26), (s * .88, -.6, -.08)], [.13, .16, .12, .02], WHITE)); blob((.13, .16, .17), (0, -.72, .04), "#5c8cff", .8)
    both(lambda s: angry_eye(s, .3, -.6, .24, .4, .32, "#a8fbff", None, socket="#0d1a5c", glow=.9)); both(lambda s: brow(s, .32, -.66, .46, .54, .16, BE, 22))
    cyl(.8, .26, (0, 0, .72), GOLD, bevel=.05, scale=(1, .86, 1)); 
    for x, h, l, r in ((-.68, .62, -24, .2), (-.36, .72, -10, .21), (0, .98, 0, .27), (.36, .72, 10, .21), (.68, .62, 24, .2)): crystal(x, -.45 + abs(x) * .45, .78, r, h, l, "#5fd4ff")
    for x, c in ((-.44, "#ff3b55"), (0, "#35e0ff"), (.44, "#ff3b55")): ball(.1, (x, -.7 + abs(x) * .22, .72), c, scale=(1, .6, 1), outline=False)
    return FRONT
def icon_boss_Hellhound():
    O, OD, Y = "#f2621a", "#8c2410", "#ffd21c"
    for a, h in ((-75, .8), (-48, 1.0), (-22, 1.1), (0, 1.2), (22, 1.1), (48, 1.0), (75, .8)): 
        with group((0, .4, 0), (0, a, 0)): flame(.72, .95 * h, .2, (0, 0, .85), "#ff3a12"); flame(.42, .62 * h, .2, (0, -.14, .72), Y, outline=False)
    shoulders(OD, .72, -.95, .4)
    both(lambda s: shape([(s * .2, .4), (s * .78, .3), (s * .86, 1.2)][::s], .24, (0, -.12, .1), OD, bevel=.05)); both(lambda s: shape([(s * .38, .5), (s * .68, .45), (s * .76, .95)][::s], .1, (0, -.24, .1), "#ff9a4a", bevel=.03, outline=False))
    blob((.72, .55, .6), (0, 0, .05), O, .75, taper=.1); both(lambda s: blob((.26, .3, .26), (s * .5, -.2, -.25), O, .8))
    blob((.36, .42, .15), (0, -.52, -.7), OD, .7); blob((.3, .4, .1), (0, -.6, -.55), "#ff2a3a", .7, outline=False)
    blob((.4, .5, .25), (0, -.58, -.26), "#ff8a3a", .7); blob((.19, .13, .13), (0, -1.06, -.12), DARK, .7)
    both(lambda s: fang(s * .25, -.98, -.42, .1, .36)); both(lambda s: fang(s * .2, -.9, -.64, .07, .2, True))
    both(lambda s: angry_eye(s, .36, -.56, .22, .44, .36, Y, DARK, socket="#4a0f08", glow=.9)); both(lambda s: brow(s, .36, -.6, .45, .54, .16, OD, 28))
    return FRONT
def icon_boss_Reaper():
    H, HD, S = "#3c3358", "#1d1830", "#f4eedd"
    with group((.98, .2, -.1), (0, 8, 0)):
        rod((0, 0, -1.2), (0, 0, 1.3), .09, color="#8a5a2c"); cyl(.15, .22, (0, 0, 1.15), GOLD)
        shape([(.1, 1.02), (.1, 1.32), (-.5, 1.5), (-1.15, 1.42), (-1.8, .95), (-1.2, 1.1), (-.55, 1.12)], .14, color=STEEL, bevel=.04)
        shape([(-.0, 1.03), (-.55, 1.13), (-1.2, 1.11), (-1.75, .98), (-1.2, 1.22), (-.55, 1.24)], .18, color="#b05cff", bevel=.0, outline=False)
    shoulders(H, 1.0, -1.0, .45)
    hood = [(0, 1.1), (.36, .92), (.72, .55), (.86, .05), (.8, -.45), (.55, -.85), (-.55, -.85), (-.8, -.45), (-.86, .05), (-.72, .55), (-.36, .92)]
    shape(hood, .8, (-.05, .1, -.02), H, bevel=.2, smooth=True); shape([(x * .77, z * .76) for x, z in hood], .1, (-.05, -.3, -.04), HD, bevel=.03, outline=False)
    blob((.48, .34, .42), (-.05, -.38, .12), S, .85); blob((.31, .28, .27), (-.05, -.42, -.32), S, .6)
    both(lambda s: ball(.19, (-.05 + s * .21, -.7, .06), HD, scale=(1, .35, 1), rot=(0, s * -15, 0), outline=False)); both(lambda s: ball(.085, (-.05 + s * .2, -.78, .05), mat("#c45cff", glow=1.0), scale=(1, .5, 1), outline=False))
    shape([(-.08, -.1), (.08, -.1), (0, .1)], .1, (-.05, -.71, -.17), HD, bevel=0, outline=False)
    box((.46, .1, .05), (-.05, -.69, -.4), HD, bevel=0, outline=False); [box((.045, .1, .22), (-.05 + x, -.69, -.4), HD, bevel=0, outline=False) for x in (-.15, -.05, .05, .15)]
    both(lambda s: brow(s, .2 - s * .05, -.7, .29, .36, .1, S, 20, .14)); return FRONT
def icon_boss_LavaGolem():
    L, R, RD = mat("#ff7a12", glow=.9), "#4b4350", "#352f3c"
    blob((1.0, .4, .36), (0, .15, -.95), L, .7, outline=False); both(lambda s: rock(.46, (s * .88, .05, -.78), R, seed=5 + s)); rock(.36, (0, -.1, -1.05), RD, seed=9, scale=(1.2, 1, .8))
    blob((.72, .52, .74), (0, 0, .1), L, .65)
    for x, y, z, r, sc, sd in ((-.4, -.12, .72, .42, (1.05, 1, .75), 1), (.38, -.12, .74, .42, (1.05, 1, .8), 2), (-.7, -.1, .16, .28, (.8, 1.3, 1.1), 3), (.7, -.1, .16, .28, (.8, 1.3, 1.1), 4), (-.42, -.32, -.46, .32, (1.05, 1, .8), 6), (.42, -.32, -.46, .32, (1.05, 1, .8), 7), (0, -.46, -.6, .27, (1, .8, .7), 8), (0, -.56, .06, .2, (.95, .8, 1.1), 12)):
        rock(r, (x, y, z), R if sd % 2 else RD, sc, sd)
    both(lambda s: box((.62, .4, .24), (s * .34, -.52, .45), R, rot=(0, -s * 22, 0), bevel=.06, smooth=False))
    both(lambda s: angry_eye(s, .33, -.66, .19, .42, .3, "#fff04a", None, glow=1.0))
    shape([(-.46, .08), (-.3, -.1), (-.15, .04), (0, -.1), (.15, .04), (.3, -.1), (.46, .08), (.4, .2), (-.4, .2)], .12, (0, -.64, -.33), mat("#ffc21c", glow=1.0), bevel=.02)
    for x, l, h in ((-.62, -24, .5), (-.1, -4, .62), (.55, 22, .5)):
        with group((x, .1, .85), (0, l, 0)): rod((0, 0, 0), (0, 0, h), .2, .03, RD, .03, verts=5, smooth=False)
    return FRONT
def icon_boss_Overlord():
    R, RD, H = "#e3182c", "#8a0c20", "#3a2a3c"
    shoulders("#3a2a3c", 1.08, -1.0); both(lambda s: [rod((s * (.62 + i * .3), 0, -.78 - i * .08), (s * (.72 + i * .45), 0, -.34 - i * .12), .13, .01, GOLD, .02) for i in range(2)])
    both(lambda s: tube([(s * .42, .05, .5), (s * .95, .05, .5), (s * 1.25, -.05, .9), (s * .92, -.2, 1.55)], [.32, .3, .22, .015], H))
    both(lambda s: ring(.25, .055, (s * .82, .03, .62), GOLD, rot=(0, 90, s * 8), outline=False))
    both(lambda s: shape([(s * .5, .2), (s * .55, -.15), (s * 1.12, .22)][::-s], .16, (0, .05, .0), R, bevel=.05))
    blob((.74, .56, .76), (0, 0, .06), R, .7, taper=.12); both(lambda s: blob((.2, .16, .16), (s * .4, -.42, -.16), "#ff4a4a", .8, outline=False))
    flame(.5, .5, .2, (0, -.4, .78), "#ffb51c", glow=.8)
    both(lambda s: flame(.3, .42, .1, (s * .42, -.58, .4), "#ff8a12", rot=(0, s * 28, 0), glow=.9, outline=False))
    both(lambda s: angry_eye(s, .3, -.66, .16, .46, .34, "#fff04a", None, socket="#3a0410", glow=1.0)); both(lambda s: brow(s, .29, -.68, .37, .46, .14, RD, 28))
    blob((.1, .1, .09), (0, -.66, -.06), RD, .8)
    shape([(-.44, .12), (-.2, .04), (.2, .04), (.44, .12), (.3, -.18), (-.3, -.18)], .12, (0, -.6, -.34), "#2a0410", bevel=.03)
    for x, h in ((-.3, .28), (-.1, .16), (.1, .16), (.3, .28)): fang(x, -.68, -.27, .08, h)
    rod((0, -.42, -.62), (0, -.62, -1.1), .24, .04, RD, .03); return FRONT

def icon_up_bolts():
    for pts, c, y in (([(-1.0, -1.0), (0.05, 0.72), (0.72, 0.05)], "#7a35ff", 0.1), ([(-0.72, -0.72), (0.0, 0.45), (0.45, 0.0)], "#46d9ff", -0.1)):
        shape(pts, 0.35, (0, y, 0), color=c, bevel=0.05)
    ball(0.6, (0.42, -0.15, 0.42), "#b05cff")
    shape(star_points(4, 0.42, 0.15), 0.12, (0.42, -0.78, 0.46), color="#ffffff", bevel=0.02, outline=False)
    for x, z, r in ((-0.75, 0.25, 0.14), (0.3, -0.75, 0.16)):
        shape(star_points(4, r * 1.8, r * 0.7), 0.15, (x, 0, z), color="#ffd84a", bevel=0.02)

def icon_up_lifesteal():
    pts = [(0, 1.05)] + [(0.68 * math.sin(math.radians(a)), -0.32 - 0.68 * math.cos(math.radians(a))) for a in range(110, -111, -10)]
    shape(pts, 0.55, color="#e3213c", bevel=0.16)
    ball(0.17, (-0.3, -0.32, -0.25), "#ffb3bd", scale=(0.7, 0.4, 1.5), rot=(0, 20, 0), outline=False)
    for x in (-0.24, 0.24):
        shape([(x - 0.16, -0.3), (x + 0.16, -0.3), (x, -0.82)], 0.2, (0, -0.36, 0), color="#ffffff", bevel=0.04)

def icon_up_might():
    shape(star_points(12, 1.05, 0.7), 0.3, (0, 0.35, 0), color="#ff5a2a", bevel=0.04)
    shape(star_points(12, 0.82, 0.56, start=75), 0.3, (0, 0.2, 0), color="#ffd23c", bevel=0.04)
    for z, c in ((-0.28, "#b347ff"), (0.18, "#d98bff")):
        shape([(-0.5, z - 0.25), (0, z + 0.2), (0.5, z - 0.25), (0.5, z + 0.08), (0, z + 0.53), (-0.5, z + 0.08)], 0.35, (0, -0.2, 0), color=c, bevel=0.05)
