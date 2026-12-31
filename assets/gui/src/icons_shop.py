"""Ikony sklepu (produkty, skrzynie, drobne ikony) i trzy szerokie obrazki aren."""
import math, random
import bpy, bmesh
from mathutils import Matrix, Vector
import iconkit
from iconkit import *

GOLD, GOLD_D, GREEN, GREEN_D, CREAM = "#ffc21f", "#f08c00", "#35c94a", "#1d9a3a", "#fff2b8"
STEEL, DARK = "#c9d6e6", "#2b3350"
V = (0.55, -3.0, 1.15)      # wspólna kamera dla obrazków produktów

# ---------- pomocnicze ----------
class grp:
    """with grp(loc, rot, scale): wszystko zbudowane w środku zostaje przesunięte/obrócone razem."""
    def __init__(s, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0): s.a = (loc, rot, scale)
    def __enter__(s): s.old = set(bpy.context.scene.objects); return s
    def __exit__(s, *e):
        bpy.context.view_layer.update()
        loc, rot, sc = s.a
        r = Matrix.Rotation(math.radians(rot[2]), 4, "Z") @ Matrix.Rotation(math.radians(rot[1]), 4, "Y") @ Matrix.Rotation(math.radians(rot[0]), 4, "X")
        m = Matrix.Translation(loc) @ r @ Matrix.Scale(sc, 4)
        for o in [o for o in bpy.context.scene.objects if o not in s.old]: o.matrix_world = m @ o.matrix_world
        bpy.context.view_layer.update()

def thin(o, t=0.035):
    """Cieńszy kontur dla drobnych detali zamiast standardowego."""
    o["outline"] = 0
    c = o.copy(); c.data = o.data.copy(); bpy.context.collection.objects.link(c)
    c.data.materials.clear(); c.data.materials.append(iconkit._black())
    d = c.modifiers.new("w", "WELD"); d.merge_threshold = 0.0005
    d = c.modifiers.new("o", "DISPLACE"); d.strength = t; d.mid_level = 0
    c.visible_shadow = c.visible_diffuse = c.visible_glossy = c.visible_transmission = False
    return o

def lathe(profile, loc=(0, 0, 0), color="#ffffff", rot=(0, 0, 0), scale=(1, 1, 1), n=48, bevel=0, **k):
    """Bryła obrotowa: profil [(promień, z)] od dołu do góry."""
    vs = [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), z) for r, z in profile for i in range(n)]
    fs = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(profile) - 1) for i in range(n)]
    fs += [tuple(reversed(range(n))), tuple(range((len(profile) - 1) * n, len(profile) * n))]
    me = bpy.data.meshes.new("lathe"); me.from_pydata(vs, [], fs); me.update()
    o = bpy.data.objects.new("lathe", me); bpy.context.collection.objects.link(o)
    return finish(iconkit._place(o, loc, rot, scale), color, bevel, **k)

def curve_pts(keys, n=6):
    """Wygładzenie profilu (Catmull-Rom)."""
    out = []; k = [keys[0]] + list(keys) + [keys[-1]]
    for i in range(1, len(k) - 2):
        for s in range(n):
            t = s / n
            out.append(tuple(0.5 * (2 * k[i][a] + (k[i + 1][a] - k[i - 1][a]) * t + (2 * k[i - 1][a] - 5 * k[i][a] + 4 * k[i + 1][a] - k[i + 2][a]) * t * t
                       + (3 * k[i][a] - k[i - 1][a] - 3 * k[i + 1][a] + k[i + 2][a]) * t ** 3) for a in (0, 1)))
    return out + [keys[-1]]

def heart_points(s=1.0, n=40):
    return [(s * math.sin(a) ** 3, s * (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)) / 16)
            for a in (2 * math.pi * (i + 0.5) / n for i in range(n))]

def to_cam(view):
    x, y, z = view
    return (90 - math.degrees(math.atan2(z, math.hypot(x, y))), 0, math.degrees(math.atan2(x, -y)))

def big2x(loc, size=1.15, color="#ffffff", view=V):
    r = to_cam(view)
    with grp(loc, (0, 0, 0)):
        puff(text("2x", size, (0, 0, 0), color, rot=(r[0], -7, r[2]), depth=0.12))

def glow_disc(r, loc, color, strength=1.5, view=V, power=2.0, opacity=1.0):
    """Miękka poświata: dysk do kamery, przezroczysty ku brzegom."""
    bpy.ops.mesh.primitive_circle_add(vertices=64, radius=r, fill_type="NGON"); o = bpy.context.object
    m = bpy.data.materials.new("glow"); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; n.clear()
    out, mix, tr, em = (n.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeMixShader", "ShaderNodeBsdfTransparent", "ShaderNodeEmission"))
    tc, ln, su, po, mu = n.new("ShaderNodeTexCoord"), n.new("ShaderNodeVectorMath"), n.new("ShaderNodeMath"), n.new("ShaderNodeMath"), n.new("ShaderNodeMath")
    ln.operation = "LENGTH"; su.operation = "MULTIPLY_ADD"; su.inputs[1].default_value = -1 / r; su.inputs[2].default_value = 1; su.use_clamp = True
    po.operation = "POWER"; po.inputs[1].default_value = power; mu.operation = "MULTIPLY"; mu.inputs[1].default_value = opacity
    em.inputs[0].default_value = srgb(color); em.inputs[1].default_value = strength
    l.new(tc.outputs["Object"], ln.inputs[0]); l.new(ln.outputs["Value"], su.inputs[0]); l.new(su.outputs[0], po.inputs[0]); l.new(po.outputs[0], mu.inputs[0])
    l.new(mu.outputs[0], mix.inputs[0]); l.new(tr.outputs[0], mix.inputs[1]); l.new(em.outputs[0], mix.inputs[2]); l.new(mix.outputs[0], out.inputs[0])
    o.data.materials.append(m); o.location = loc; o.rotation_euler = [math.radians(a) for a in to_cam(view)]
    o["outline"] = 0; o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
    return o

def puff(o, voxel=0.03, it=4):
    """Zlewa zagięcia siatki i zmiękcza krawędzie (napisy); działa też na kopii konturowej."""
    d = o.modifiers.new("pw", "WELD"); d.merge_threshold = 0.0005
    d = o.modifiers.new("pr", "REMESH"); d.mode = "VOXEL"; d.voxel_size = voxel; d.use_smooth_shade = True
    d = o.modifiers.new("ps", "SMOOTH"); d.iterations = it; d.factor = 0.5
    return o
def glyph(s, size, loc, color, rot=(90, 0, 0), depth=0.02):
    """Mały czysty znak bez konturu (faza skaluje się razem ze znakiem)."""
    with grp(loc, rot, size): text(s, 1, (0, 0, 0), color, rot=(0, 0, 0), depth=depth, outline=False)
def puffy(points, depth, loc=(0, 0, 0), color="#ffffff", rot=(0, 0, 0), e=0.55, n=9, **k):
    """Poduszkowata bryła z obrysu (x, z) gwiaździstego względem (0, 0)."""
    m = len(points); vs = []; fs = []
    for j in range(2 * n - 1):
        a = math.pi / 2 * (j - n + 1) / n; c = math.cos(a) ** e; y = math.copysign(abs(math.sin(a)) ** 0.9, a) * depth / 2
        vs += [(x * c, y, z * c) for x, z in points]
    fs = [(j * m + i, (j + 1) * m + i, (j + 1) * m + (i + 1) % m, j * m + (i + 1) % m) for j in range(2 * n - 2) for i in range(m)]
    q = (2 * n - 1) * m; vs += [(0, -depth / 2, 0), (0, depth / 2, 0)]
    fs += [(q, i, (i + 1) % m) for i in range(m)] + [(q + 1, q - m + (i + 1) % m, q - m + i) for i in range(m)]
    me = bpy.data.meshes.new("puffy"); me.from_pydata(vs, [], fs); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("puffy", me); bpy.context.collection.objects.link(o)
    return finish(iconkit._place(o, loc, rot, (1, 1, 1)), color, **k)

# ---------- klocki wielokrotnego użytku ----------
def coin(loc, r=0.3, rot=(90, 0, 0), sign=True):
    """Moneta; rot=(90,..) stoi przodem do kamery, rot=(0,0,0) leży."""
    with grp(loc, rot):
        thin(cyl(r, r * 0.36, color=GOLD, bevel=r * 0.1), 0.045)
        ring(r * 0.8, r * 0.07, (0, 0, r * 0.18), GOLD_D, rot=(0, 0, 0), outline=False)
        if sign: glyph("$", r * 1.3, (0, 0, r * 0.18), "#d96f00", (0, 0, 0))
def coins(loc, n, r=0.3):
    for i in range(n): coin((loc[0] + 0.03 * math.sin(i * 2.3), loc[1] + 0.03 * math.cos(i * 1.7), loc[2] + i * r * 0.38), r, (0, 0, i * 40), sign=i == n - 1)
def wad(loc=(0, 0, 0), rot=(0, 0, 0), size=(1.0, 0.55, 0.26), line=0.05):
    """Paczka banknotów z banderolą i znakiem dolara."""
    x, y, z = size
    with grp(loc, rot):
        thin(box(size, color=GREEN, bevel=0.035), line)
        for i in range(3):
            box((x * 1.004, y * 1.006, z * 0.05), (0, 0, z * (-0.27 + 0.27 * i)), GREEN_D, bevel=0, outline=False)
        box((x * 0.8, y * 0.72, 0.02), (0, 0, z / 2), "#8cf08a", bevel=0, outline=False)
        box((x * 0.3, y * 1.03, z * 1.05), color=CREAM, bevel=0.02, outline=False)
        glyph("$", y * 0.75, (0, 0, z / 2 + 0.01), GREEN_D, (0, 0, 0))
def note(loc=(0, 0, 0), rot=(0, 0, 0), w=1.25, h=0.68):
    """Pojedynczy banknot stojący przodem do kamery."""
    with grp(loc, rot):
        box((w, 0.05, h), color=GREEN, bevel=0.02)
        box((w * 0.88, 0.02, h * 0.8), (0, -0.025, 0), "#a6f59a", bevel=0, outline=False)
        box((w * 0.8, 0.02, h * 0.68), (0, -0.032, 0), GREEN, bevel=0, outline=False)
        cyl(h * 0.27, 0.02, (0, -0.045, 0), CREAM, (90, 0, 0), bevel=0, outline=False)
        glyph("$", h * 0.5, (0, -0.05, 0), GREEN_D)
        for s in (-1, 1): cyl(h * 0.08, 0.02, (s * w * 0.31, -0.045, 0), "#a6f59a", (90, 0, 0), bevel=0, outline=False)
def goldbar(loc, rot=(0, 0, 0), s=1.0):
    with grp(loc, rot, s):
        thin(box((0.62, 0.3, 0.2), color=GOLD, bevel=0.05), 0.045); box((0.4, 0.14, 0.02), (0, 0, 0.1), "#ffe680", bevel=0, outline=False)
def blade(L, w, c1, c2, d=0.16, glow=0.0, tip=0.4):
    """Ostrze w górę od z=0, dwa odcienie po obu stronach grani."""
    shape([(-w, 0), (w, 0), (w, L - tip), (0, L), (-w, L - tip)], d, color=mat(c2, glow=glow), bevel=0.03)
    shape([(-w * 0.72, 0.03), (0, 0.03), (0, L - tip * 0.42), (-w * 0.72, L - tip * 0.97)], d + 0.04, color=mat(c1, glow=glow), bevel=0, outline=False)
def hilt(guard=0.42, grip="#7a4424", metal=GOLD, L=0.42, gem=None):
    box((guard * 2, 0.3, 0.17), (0, 0, -0.06), metal, bevel=0.06)
    cyl(0.095, L, (0, 0, -0.12 - L / 2), grip)
    for i in range(3): ring(0.095, 0.025, (0, 0, -0.22 - i * L * 0.27), "#ffd9a0", rot=(0, 18, 0), outline=False)
    ball(0.15, (0, 0, -0.17 - L), metal)
    if gem: ball(0.12, (0, -0.15, -0.06), mat(gem, rough=0.1, glow=0.6), outline=False)
def flask(loc, color, s=1.0, rot=(0, 0, 0), glow=0.35, line=None):
    """Okrągła kolba: płyn, szkło u góry, korek."""
    with grp(loc, rot, s):
        body = lathe(curve_pts([(0.3, -0.62), (0.56, -0.42), (0.68, -0.05), (0.52, 0.32), (0.25, 0.52), (0.2, 0.8)]), color=mat(color, rough=0.12, glow=glow))
        lathe(curve_pts([(0.665, 0.0), (0.59, 0.22), (0.4, 0.42), (0.262, 0.52), (0.215, 0.81)]), color=mat("#e6f3ff", rough=0.08), scale=(1.005, 1.005, 1), outline=False)
        lathe([(0.3, 0.7), (0.3, 0.84)], color="#e6f3ff", bevel=0.04); cyl(0.2, 0.3, (0, 0, 0.95), "#b87333")
        ball(0.13, (-0.38, -0.47, 0.06), mat("#ffffff", glow=0.6), (0.7, 0.5, 1.5), rot=(0, 28, 0), outline=False)
        for x, z, r in ((0.16, -0.28, 0.09), (0.32, -0.08, 0.065), (0.02, -0.12, 0.05)):
            ball(r, (x, -math.sqrt(max(0, (0.6 - abs(z) * 0.35) ** 2 - x * x)), z), mat("#ffffff", glow=0.35), (1, 0.4, 1), outline=False)

# ---------- produkty ----------
def icon_money2():
    for i, (x, z) in enumerate(((-0.56, 0), (0.56, 0), (-0.56, 0.45), (0.56, 0.45), (0, 0.9))):
        wad((x * 1.02, 0.1 * (i % 2), z), (0, 0, (6, -7, -5, 8, -9)[i]), (1.06, 0.8, 0.43), 0.07)
    coin((-0.95, -0.62, 0.02), 0.27, (72, 0, 8)); big2x((0.3, -0.95, 0.2), 1.3, "#ffe033")
    return {"view": V}
def icon_exp2():
    with grp((0, 0, 0), (0, 8, 0)):
        shape(star_points(5, 1.15, 0.64), 0.5, color="#1f9bff", bevel=0.13)
        shape(star_points(5, 0.8, 0.45), 0.56, color=mat("#5fe0ff", glow=0.25), bevel=0.05, outline=False)
    for x, z, r in ((-1.02, 0.78, 0.2), (1.08, 0.72, 0.15), (-0.98, -0.62, 0.14)): shape(star_points(4, r * 1.3, 0.35 * r * 1.3), 0.12, (x, -0.1, z), mat("#ffffff", glow=0.6), bevel=0.02)
    big2x((0.32, -0.6, -0.42), 1.3, "#ffe033")
    return {"view": V}
def clover(s=1.0):
    pts = heart_points(0.56); inn = [(x * 0.66, z * 0.66 - 0.02) for x, z in pts]
    for i in range(4):
        with grp((0, 0, 0), (0, 39 + 90 * i, 0)):
            puffy(pts, 0.42, (0, 0, 0.62), "#25bd3c"); puffy(inn, 0.42, (0, -0.06, 0.63), "#86f25c", outline=False)
            box((0.05, 0.03, 0.5), (0, -0.27, 0.42), "#1d9a3a", bevel=0.01, outline=False)
def icon_luck2():
    for i in range(7):
        t = i / 6; ball(0.1 + 0.02 * t, (0.06 + 0.32 * t * t - 0.5 * t, 0.12, -0.35 - 0.85 * t), "#1d9a3a")
    clover(); big2x((0.42, -0.6, -0.55), 1.25, "#ffe033")
    return {"view": V}
def icon_moneyS():
    for i, a in enumerate((-34, -8, 20)): note((0.42 * math.sin(math.radians(a)) * 1.3 - 0.08, 0.25 - 0.14 * i, 0.32 + 0.1 * math.cos(math.radians(a * 2))), (0, a, 0), 1.35, 0.76)
    coins((0.62, -0.5, -0.42), 3, 0.36); coin((-0.42, -0.62, -0.2), 0.38, (80, 0, 6))
    return {"view": V}
def icon_moneyM():
    for x, a in ((-0.3, -20), (0.05, 4), (0.36, 24)): note((x, 0.02, 1.2), (0, 90 + a, 0), 0.8, 0.44)
    lathe(curve_pts([(0.55, -0.95), (0.92, -0.8), (1.02, -0.35), (0.86, 0.15), (0.52, 0.52), (0.3, 0.72)]), color="#d99a4e", scale=(1.02, 0.85, 1))
    lathe(curve_pts([(0.26, 0.74), (0.34, 0.85), (0.52, 1.0), (0.5, 1.04)]), color="#e9b368", scale=(1.02, 0.85, 1))
    ring(0.3, 0.085, (0, 0, 0.74), "#e8332f", rot=(0, 0, 0)); ball(0.12, (0.05, -0.32, 0.74), "#e8332f")
    for s in (-1, 1): box((0.12, 0.07, 0.34), (0.05 + s * 0.13, -0.38, 0.58), "#e8332f", rot=(-14, s * -28, 0), bevel=0.03, outline=False)
    with grp((0.14, -0.86, -0.2), (-9, 0, 9)): puff(text("$", 1.2, color=GOLD, depth=0.09))
    coins((1.0, -0.5, -0.86), 2, 0.3); coin((-0.86, -0.75, -0.7), 0.3, (78, 0, -8))
    return {"view": V}
def icon_moneyL():
    W, D, H, t = 1.7, 1.0, 1.7, 0.16; c = "#5b7fb8"
    box((W, t, H), (0, D / 2, 0), "#24365c", outline=True); 
    for s in (-1, 1): box((t, D, H), (s * (W - t) / 2, 0, 0), c); box((W, D, t), (0, 0, s * (H - t) / 2), c)
    for s in (-1, 1): box((W * 1.02, 0.1, 0.09), (0, -D / 2, s * (H / 2 - 0.09)), "#a9c4ee", outline=False, bevel=0.02); box((0.09, 0.1, H), (s * (W / 2 - 0.09), -D / 2, 0), "#a9c4ee", outline=False, bevel=0.02)
    # drzwi otwarte w lewo
    with grp((-W / 2 + 0.02, -D / 2, 0), (0, 0, 70)):
        with grp((-0.74, 0.02, 0)):
            box((1.42, 0.2, 1.6), color=c, bevel=0.08); box((1.14, 0.06, 1.32), (0, -0.1, 0), "#7ea2dd", outline=False)
            cyl(0.4, 0.1, (0, -0.15, 0), "#a9c4ee", (90, 0, 0)); ring(0.27, 0.05, (0, -0.27, 0), GOLD); cyl(0.09, 0.2, (0, -0.25, 0), GOLD, (90, 0, 0), outline=False)
            for a in (0, 60, 120): box((0.66, 0.06, 0.06), (0, -0.27, 0), GOLD, rot=(0, a, 0), bevel=0.02, outline=False)
    l = bpy.data.lights.new("p", "POINT"); l.energy = 25; l.color = (1, 0.75, 0.3); l.shadow_soft_size = 0.3; o = bpy.data.objects.new("p", l); bpy.context.collection.objects.link(o); o.location = (0, -0.4, 0.5)
    for i in range(3): wad((-0.32, 0.05, -0.62 + 0.27 * i), (0, 0, 4 - 5 * i), (0.78, 0.6, 0.25), 0.045)
    for i, (x, z) in enumerate(((0.2, -0.65), (0.55, -0.65), (0.38, -0.45), (0.22, -0.25), (0.54, -0.25), (0.38, -0.05))): goldbar((x + 0.03, 0.0, z), (0, 0, 90), 1.0)
    coin((-0.3, -0.05, 0.36), 0.24, (80, 0, 10))
    # wysypane przed sejfem
    wad((0.55, -0.98, -0.72), (0, 0, 16), (0.95, 0.55, 0.27)); wad((0.62, -0.95, -0.45), (0, 0, -8), (0.95, 0.55, 0.27))
    goldbar((-0.1, -1.05, -0.76), (0, 0, -14), 1.1); goldbar((-0.12, -1.0, -0.54), (0, 0, 20), 1.1); coins((1.18, -0.75, -0.8), 4, 0.25); coin((0.13, -1.4, -0.66), 0.22, (75, 0, 12))
    return {"view": V}
def crate(w=1.7, d=0.95, h=0.7, loc=(0, 0, 0)):
    with grp(loc):
        box((w, d, h), color="#c98a45", bevel=0.04)
        for z in (-0.17, 0.0, 0.17): box((w * 0.99, d + 0.02, 0.025), (0, 0, z * h / 0.62), "#7d4c1e", bevel=0, outline=False)
        for s in (-1, 1): box((0.17, d + 0.13, h + 0.05), (s * (w / 2 - 0.07), 0, 0), "#e6ab62", bevel=0.02, outline=False); box((w + 0.03, d + 0.08, 0.13), (0, 0, s * (h / 2 - 0.05)), "#e6ab62", bevel=0.02, outline=False)
def icon_starter():
    crate(1.9, 0.9, 0.66, (0, 0.1, -0.85))
    with grp((-0.62, 0.28, 0.02), (0, -22, 0), 1.0): blade(1.45, 0.2, "#ffffff", "#a9bdd6"); hilt(0.4, L=0.34)
    # tarcza szturmowa
    with grp((0.38, -0.1, 0.3), (0, 7, -8)):
        o = [(-0.55, 0.72), (0, 0.82), (0.55, 0.72), (0.58, -0.35), (0.32, -0.72), (0, -0.86), (-0.32, -0.72), (-0.58, -0.35)]
        shape(o, 0.2, color="#2f6fe0", bevel=0.06); shape([(x * 0.8, z * 0.84) for x, z in o], 0.26, color="#4f9bff", bevel=0.03, outline=False)
        shape([(-0.36, 0.3), (0.36, 0.3), (0.36, 0.52), (0, 0.58), (-0.36, 0.52)], 0.32, color=mat("#d5f3ff", rough=0.1), bevel=0.02, outline=False)
        shape(star_points(5, 0.32, 0.15), 0.34, (0, 0, -0.12), GOLD, bevel=0.03, outline=False)
    wad((-0.52, -0.62, -0.98), (0, 0, 10), (0.9, 0.5, 0.28)); wad((-0.5, -0.6, -0.68), (0, 0, -9), (0.9, 0.5, 0.28)); coins((0.45, -0.62, -1.06), 3, 0.25)
    return {"view": V}
def icon_hunter():
    with grp((0.5, 0.45, -0.2), (0, 30, 0), 1.12):
        blade(1.6, 0.21, "#d8ff7a", "#4fe01f", glow=0.45); hilt(0.4, "#2b3350", "#3d4a63", 0.4)
        for z in (0.35, 0.75, 1.1): ball(0.07, (0.07, -0.1, z), mat("#f3ffc0", glow=0.7), outline=False)
    glow_disc(0.85, (0.95, 0.8, 0.75), "#a8ff3a", 1.3, V, 1.3, 0.75)
    for x, z, a in ((1.02, 0.1, 0.1), (0.83, -0.12, 0.075)): lathe(curve_pts([(0.02, -a), (a, -a * 0.6), (a * 0.9, 0), (0.01, a * 1.9)]), (x, 0.3, z), mat("#8dff3a", glow=0.4))
    # hełm hazmat
    with grp((-0.18, 0, 0.12), (0, 0, 4)):
        ball(0.82, color="#ffcf1f", scale=(0.98, 0.9, 1.02)); lathe([(0.8, -0.95), (0.7, -0.62)], color="#f0a800", bevel=0.05)
        box((1.3, 0.3, 0.72), (0, -0.62, 0.12), DARK, bevel=0.24); box((1.08, 0.3, 0.5), (0, -0.67, 0.12), mat("#3fe06a", rough=0.08, glow=0.3), bevel=0.2, outline=False)
        box((0.12, 0.05, 0.36), (-0.33, -0.83, 0.16), mat("#ffffff", glow=0.6), rot=(0, 24, 0), bevel=0.02, outline=False); box((0.05, 0.05, 0.3), (-0.17, -0.83, 0.16), mat("#ffffff", glow=0.6), rot=(0, 24, 0), bevel=0.02, outline=False)
        for s in (-1, 1): cyl(0.24, 0.24, (s * 0.36, -0.72, -0.5), "#4a5672", (78, 0, s * 25)); cyl(0.14, 0.26, (s * 0.365, -0.74, -0.5), "#96a5c4", (78, 0, s * 25), outline=False)
        box((0.16, 0.5, 0.1), (0, -0.1, 0.82), "#ff7a1a", rot=(8, 0, 0), bevel=0.04, outline=False)
    flask((0.78, -0.62, -0.55), "#3fe02a", 0.52); flask((0.18, -0.95, -0.72), "#b23cff", 0.4, (0, -8, 0))
    return {"view": V}
def crystal(loc, r, h, color="#7fe6ff", rot=(0, 0, 0), glow=0.2, **k):
    """Sześciokątny kryształ z czubkiem, podstawa w loc."""
    with grp(loc, rot):
        lathe([(r * 0.75, 0), (r, h * 0.25), (r * 0.9, h * 0.68), (0.01, h)], color=mat(color, rough=0.12, glow=glow), n=6, smooth=False, **k)
def crown(loc, s=1.0, rot=(0, 0, 0)):
    with grp(loc, rot, s):
        n = 60; pts = []
        lathe([(0.44, -0.17), (0.47, 0.06)], color=GOLD, bevel=0.03)
        for i in range(8):
            a = 2 * math.pi * (i + 0.5) / 8 - math.pi / 2; x, y = math.cos(a), math.sin(a)
            shape([(-0.185, 0), (0.185, 0), (0.02, 0.42), (-0.02, 0.42)], 0.09, (x * 0.44, y * 0.44, 0.0), GOLD, (0, 0, math.degrees(a) + 90), bevel=0.02, outline=y < 0)
            thin(ball(0.085, (x * 0.44, y * 0.44, 0.44), "#fff0a0"), 0.045)
            ball(0.07, (x * 0.47, y * 0.47, -0.04), mat(("#ff3b5c", "#2fd0ff")[i % 2], rough=0.1, glow=0.4), outline=False)
def icon_legend():
    ice, ice2, deep = "#d6fbff", "#4cc8ff", "#1c74e8"
    for x, z, r, h, a in ((-0.95, -0.6, 0.2, 1.25, -40), (-0.72, -0.5, 0.25, 1.7, -22), (0.2, -0.4, 0.24, 1.9, 14)): crystal((x, 0.5, z), r, h, ice2, (0, a, 0), 0.15)
    # wielki miecz obok zbroi
    with grp((0.72, -0.45, -0.42), (0, 13, 0), 1.08):
        shape([(-0.24, 0), (0.24, 0), (0.38, 0.45), (0.27, 0.62), (0.42, 1.15), (0.3, 1.35), (0.34, 1.7), (0, 2.25), (-0.34, 1.7), (-0.3, 1.35), (-0.42, 1.15), (-0.27, 0.62), (-0.38, 0.45)], 0.2, color=mat(ice2, rough=0.12, glow=0.25), bevel=0.03)
        shape([(0, 0.05), (0.13, 0.05), (0.15, 1.6), (0, 1.95)], 0.27, color=mat("#8feaff", rough=0.1, glow=0.4), bevel=0.0, outline=False)
        shape([(-0.13, 0.05), (0, 0.05), (0, 1.95), (-0.15, 1.6)], 0.29, color=mat("#e8fdff", rough=0.1, glow=0.5), bevel=0.0, outline=False)
        hilt(0.52, "#2346a8", GOLD, 0.36, "#2fd0ff")
    # kryształowy napierśnik
    with grp((-0.36, -0.2, -0.2), (0, 0, 0), 1.02):
        o = [(-0.24, 0.62), (0.24, 0.62), (0.5, 0.7), (0.68, 0.36), (0.55, 0.05), (0.52, -0.42), (0.3, -0.66), (0, -0.76), (-0.3, -0.66), (-0.52, -0.42), (-0.55, 0.05), (-0.68, 0.36), (-0.5, 0.7)]
        shape(o, 0.5, color=mat(deep, rough=0.15, glow=0.1), bevel=0.1)
        for s in (-1, 1):
            shape([(s * x, z) for x, z in ((0.03, 0.42), (0.46, 0.5), (0.54, 0.25), (0.42, 0.0), (0.03, -0.06))], 0.62, color=mat("#8feaff", rough=0.1, glow=0.25), bevel=0.05, outline=False)
            shape([(s * x, z) for x, z in ((0.03, -0.12), (0.41, -0.06), (0.4, -0.38), (0.03, -0.6))], 0.6, color=mat("#4cc8ff", rough=0.1, glow=0.2), bevel=0.04, outline=False)
            with grp((s * 0.7, 0, 0.52), (0, s * 16, 0)):
                ball(0.32, color=GOLD, scale=(1.05, 1, 0.62)); crystal((s * 0.02, 0, 0.1), 0.14, 0.52, ice, (0, s * 14, 0), 0.4); crystal((s * 0.2, -0.05, 0.05), 0.1, 0.36, ice, (0, s * 46, 0), 0.4)
        shape([(0, 0.25), (0.15, 0.05), (0, -0.18), (-0.15, 0.05)], 0.74, color=GOLD, bevel=0.03, outline=False); shape([(0, 0.17), (0.09, 0.05), (0, -0.1), (-0.09, 0.05)], 0.82, color=mat("#ffffff", glow=0.7), bevel=0.02, outline=False)
    crown((-0.36, -0.22, 0.7), 0.92, (12, 0, 0))
    coins((-1.0, -0.6, -1.0), 4, 0.29); coins((1.12, -0.6, -1.0), 3, 0.29); coin((0.12, -0.85, -0.88), 0.32, (78, 0, 8)); coin((-0.42, -0.8, -0.95), 0.24, (68, 0, -20))
    return {"view": (0.4, -3, 0.95)}

# ---------- pozostałe ----------
def _chest(open_):
    W, D, H = 1.9, 1.15, 0.8; wood, dark = "#8b35d6", "#5f1fa3"
    def half(r, w, color, x=0, **k):   # połówka walca = wieko
        pts = [(r * math.cos(math.pi * i / 20), r * 0.92 * math.sin(math.pi * i / 20)) for i in range(21)]
        return shape(pts, w, (x, 0, 0), color, (0, 0, 90), **k)
    if not open_: box((W, D, H), (0, 0, -H / 2), wood, bevel=0.06)
    else:
        for s in (-1, 1): box((W, 0.12, H), (0, s * (D / 2 - 0.06), -H / 2), wood, bevel=0.04); box((0.12, D, H), (s * (W / 2 - 0.06), 0, -H / 2), wood, bevel=0.04)
        box((W, D, 0.1), (0, 0, -H + 0.05), wood)
    for s in (-1, 1):
        for z in (-0.3, -0.55): box((W * 0.98, D + 0.015, 0.03), (0, 0, z), dark, bevel=0, outline=False)
        if not open_: box((0.26, D + 0.12, H + 0.06), (s * (W / 2 - 0.12), 0, -H / 2), GOLD, bevel=0.05)
        else: box((0.26, 0.24, H + 0.06), (s * (W / 2 - 0.12), -D / 2, -H / 2), GOLD, bevel=0.05); box((0.14, D, 0.12), (s * (W / 2 - 0.05), 0.05, -0.05), GOLD, bevel=0.03, outline=False)
        for z in (-0.17, -0.65): ball(0.055, (s * (W / 2 - 0.12), -D / 2 - (0.12 if open_ else 0.07), z), "#fff0a0", outline=False)
    box((W + 0.08, 0.14, 0.17), (0, -D / 2, -0.09), GOLD, bevel=0.04); box((W + 0.08, 0.14, 0.15), (0, -D / 2, -H + 0.06), GOLD, bevel=0.04)
    with grp((0, D / 2, 0.02), (-68 if open_ else 0, 0, 0)):
        with grp((0, -D / 2, 0)):
            half(D / 2, W, wood, bevel=0.03)
            if open_: box((W - 0.2, D - 0.16, 0.03), (0, 0, -0.005), "#e87a12", bevel=0, outline=False)
            for s in (-1, 1): half(D / 2 + 0.07, 0.26, GOLD, s * (W / 2 - 0.12), bevel=0.04)
            for a in (35, 65, 100): box((W * 0.75, 0.02, 0.035), (0, -D / 2 * math.cos(math.radians(a)) * 1.0, D / 2 * 0.92 * math.sin(math.radians(a))), dark, rot=(90 - a, 0, 0), bevel=0, outline=False)
            box((W + 0.08, 0.14, 0.16), (0, -D / 2, 0.07), GOLD, bevel=0.04)
            if open_: box((0.4, 0.14, 0.3), (0, -D / 2 - 0.04, 0.06), GOLD_D, bevel=0.05, outline=False)
    if not open_:
        box((0.5, 0.2, 0.56), (0, -D / 2 - 0.08, -0.06), "#ffd94a", bevel=0.09)
        cyl(0.095, 0.08, (0, -D / 2 - 0.17, 0.0), "#3a1a00", (90, 0, 0), bevel=0.01, outline=False); shape([(-0.045, 0), (0.045, 0), (0.08, -0.2), (-0.08, -0.2)], 0.08, (0, -D / 2 - 0.17, 0), "#3a1a00", bevel=0.01, outline=False)
def icon_chest():
    _chest(False); return {"view": (0.95, -3, 1.05)}
def icon_chest_open():
    v = (0.75, -3, 1.25); _chest(True)
    box((1.66, 0.9, 0.1), (0, 0, -0.2), mat("#ffdf4a", glow=1.2), bevel=0, outline=False)
    rnd = random.Random(4)
    for i in range(16): coin((rnd.uniform(-0.66, 0.66), rnd.uniform(-0.32, 0.25), -0.08 + 0.12 * rnd.random()), 0.2, (rnd.uniform(-10, 75), 0, rnd.uniform(-50, 50)), sign=i % 2 == 0)
    crystal((-0.45, 0.05, -0.05), 0.16, 0.55, "#ff4fd0", (0, -18, 0), 0.4); crystal((0.5, 0.05, -0.05), 0.17, 0.6, "#2fd0ff", (0, 16, 0), 0.4); shape(star_points(5, 0.36, 0.19), 0.16, (0.03, -0.05, 0.42), mat("#ffd21f", glow=0.25), (0, 10, 0), bevel=0.05)
    for x, z, r in ((-0.98, 0.72, 0.17), (1.02, 0.85, 0.2), (0.72, 0.42, 0.11), (-0.62, 0.55, 0.1)): thin(shape(star_points(4, r, r * 0.33), 0.06, (x, -0.55, z), mat("#fffbd0", glow=1), bevel=0.01), 0.03)
    glow_disc(1.35, (0, -0.35, 0.1), "#ffdf5a", 1.2, v, 1.6, 0.28)
    return {"view": v}
def icon_clock():
    for s in (-1, 1):
        with grp((s * 0.6, 0, 0.86), (0, s * 36, 0)): lathe(curve_pts([(0.36, 0), (0.33, 0.14), (0.18, 0.27), (0.03, 0.31)]), color=GOLD); cyl(0.07, 0.12, (0, 0, 0.36), GOLD_D)
        cyl(0.11, 0.42, (s * 0.58, 0, -0.95), "#1c5fc8", (0, s * -32, 0), r2=0.15)
    box((0.14, 0.2, 0.3), (0, 0, 1.02), "#1c5fc8"); box((0.4, 0.22, 0.14), (0, 0, 1.18), GOLD_D)
    cyl(1.0, 0.56, color="#2b8cff", rot=(90, 0, 0), bevel=0.14); cyl(0.8, 0.06, (0, -0.28, 0), "#ffffff", (90, 0, 0), bevel=0.02, outline=False); ring(0.82, 0.055, (0, -0.29, 0), "#1457b8", outline=False)
    for i in range(12):
        a = math.radians(30 * i); box((0.07, 0.04, 0.17 if i % 3 == 0 else 0.09), (0.66 * math.sin(a), -0.32, 0.66 * math.cos(a)), DARK, rot=(0, 30 * i, 0), bevel=0.01, outline=False)
    shape([(0, 0), (0, 0.6), (0.5, 0.33)], 0.02, (0, -0.31, 0), "#ffd23f", bevel=0, outline=False)
    box((0.1, 0.06, 0.58), (0, -0.35, 0.26), "#e8332f", bevel=0.03, outline=False); box((0.1, 0.06, 0.48), (0.18, -0.36, 0.11), "#e8332f", rot=(0, 60, 0), bevel=0.03, outline=False); cyl(0.11, 0.12, (0, -0.35, 0), "#e8332f", (90, 0, 0), outline=False)
    shape([(0.1, 0.62), (-0.34, -0.08), (-0.05, -0.08), (-0.16, -0.62), (0.34, 0.12), (0.06, 0.12), (0.3, 0.62)], 0.2, (0.74, -0.5, -0.58), mat("#ffe033", glow=0.25), bevel=0.04)
def icon_potion():
    flask((0, 0, 0), "#a62bff", 1.35, (0, 0, 0), 0.4)
def icon_medal():
    for s, c in ((-1, "#2b7bff"), (1, "#e8332f")):
        with grp((s * 0.36, 0.12 + 0.05 * s, 0.72), (0, s * 28, 0)): box((0.5, 0.12, 1.1), color=c, bevel=0.03); box((0.14, 0.14, 1.09), color="#ffffff", bevel=0.01, outline=False)
    with grp((0, -0.08, -0.3)):
        shape(star_points(14, 0.92, 0.89), 0.3, color=GOLD, bevel=0.07); ring(0.72, 0.06, (0, -0.15, 0), "#ffe680", outline=False); cyl(0.68, 0.04, (0, -0.14, 0), GOLD_D, (90, 0, 0), bevel=0, outline=False)
        shape(star_points(5, 0.56, 0.28), 0.2, (0, -0.16, -0.02), "#fff0a0", bevel=0.05, outline=False)
def icon_revive():
    for s in (-1, 1):
        for i, (L, a) in enumerate(((1.05, 62), (0.92, 84), (0.72, 106))):
            with grp((s * 0.52, 0.12 + 0.05 * i, 0.22 - 0.2 * i), (0, s * a, 0)):
                ball(0.22, (0, 0, L * 0.5), "#ffffff" if i % 2 == 0 else "#d9ecff", (1, 0.6, L * 0.5 / 0.22 * 1.05))
    puffy(heart_points(1.02), 0.7, (0, 0, 0), "#ff2f52")
    for sz in ((0.62, 0.12, 0.22), (0.22, 0.12, 0.62)): box(sz, (0, -0.38, -0.02), mat("#ffffff", glow=0.3), bevel=0.04, outline=False)
    ball(0.13, (-0.56, -0.29, 0.5), "#ffb3c0", (1.3, 0.5, 0.8), rot=(0, -40, 0), outline=False)
    ring(0.42, 0.07, (0, 0, 1.2), mat("#ffe04a", glow=0.4), rot=(12, 0, 0))
def figure(loc, shirt, trousers, skin="#ffd23f", s=1.0, rot=0, hair=None):
    with grp(loc, (0, 0, rot), s):
        for x in (-1, 1): box((0.33, 0.34, 0.6), (x * 0.18, 0, -0.68), trousers, bevel=0.05); box((0.25, 0.32, 0.7), (x * 0.5, 0, -0.03), skin, bevel=0.06); box((0.27, 0.34, 0.34), (x * 0.5, 0, 0.17), shirt, bevel=0.05, outline=False)
        box((0.72, 0.38, 0.75), (0, 0, -0.03), shirt, bevel=0.06); box((0.58, 0.54, 0.56), (0, 0, 0.66), skin, bevel=0.13)
        for x in (-1, 1): ball(0.055, (x * 0.12, -0.27, 0.7), "#15151f", (1, 0.4, 1.4), outline=False)
        for i in range(-3, 4): ball(0.026, (i * 0.042, -0.275, 0.52 + 0.006 * i * i), "#15151f", outline=False)
        if hair: box((0.64, 0.6, 0.2), (0, 0.02, 0.93), hair, bevel=0.07); box((0.64, 0.2, 0.4), (0, 0.24, 0.75), hair, bevel=0.06, outline=False)
def icon_people():
    figure((0.48, 0.35, 0.12), "#8b45e8", "#33406e", "#c98a5c", s=1.0, rot=8, hair="#2a1a18"); figure((-0.38, -0.3, -0.08), "#ff8a1f", "#2b6fd8", "#ffcfa0", s=1.12, rot=-6, hair="#8a4a1c")
    shape(star_points(5, 0.17, 0.08), 0.05, (-0.38, -0.55, -0.08), "#ffffff", (0, 0, -6), bevel=0.01, outline=False)

# ---------- areny ----------
AV = (0.0, -3.0, 0.34); G = -1.25     # kamera i poziom gruntu
def mix(a, b, t):
    p = lambda h: [int(h[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * max(0, min(1, t))) for x, y in zip(p(a), p(b)))
def arena(sky, ambient, key, samples=64):
    """Czyści światła zestawu; sky=[(sin wysokości, kolor)], key=(położenie, energia, rozmiar, kolor)."""
    s = bpy.context.scene
    for o in [o for o in s.objects if o.type == "LIGHT"]: bpy.data.objects.remove(o)
    s.render.film_transparent = False; s.cycles.samples = samples
    n, l = s.world.node_tree.nodes, s.world.node_tree.links; bg = n["Background"]
    tc, sp, mp, cr = (n.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeMapRange", "ShaderNodeValToRGB"))
    lo, hi = sky[0][0], sky[-1][0]; mp.inputs[1].default_value = lo; mp.inputs[2].default_value = hi
    e = cr.color_ramp.elements
    while len(e) < len(sky): e.new(0.5)
    for i, (z, c) in enumerate(sky): e[i].position = (z - lo) / (hi - lo)
    for i, (z, c) in enumerate(sky): e[i].color = srgb(c)
    l.new(tc.outputs["Generated"], sp.inputs[0]); l.new(sp.outputs[2], mp.inputs[0]); l.new(mp.outputs[0], cr.inputs[0]); l.new(cr.outputs[0], bg.inputs[0])
    # kamera widzi niebo 1:1, a światło otoczenia ma osobną moc
    lp, mr = n.new("ShaderNodeLightPath"), n.new("ShaderNodeMapRange"); mr.inputs[3].default_value = ambient; mr.inputs[4].default_value = 1
    l.new(lp.outputs["Is Camera Ray"], mr.inputs[0]); l.new(mr.outputs[0], bg.inputs[1])
    for k in key: lamp(*k)
def lamp(loc, energy, size=1.0, color="#ffffff", target=(0, 0, -0.5)):
    l = bpy.data.lights.new("l", "AREA"); l.energy = energy; l.size = size; l.color = srgb(color)[:3]
    o = bpy.data.objects.new("l", l); bpy.context.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
def point(loc, energy, color, r=0.2):
    l = bpy.data.lights.new("p", "POINT"); l.energy = energy; l.color = srgb(color)[:3]; l.shadow_soft_size = r; o = bpy.data.objects.new("p", l); bpy.context.collection.objects.link(o); o.location = loc
def B(size, loc, color, rot=(0, 0, 0), bevel=0.02, **k):
    k.setdefault("smooth", bevel > 0); return box(size, loc, color, rot, bevel, outline=False, **k)
def S(pts, depth, loc, color, rot=(0, 0, 0), bevel=0.0): return shape(pts, depth, loc, color, rot, bevel, outline=False)
def terrain(f, color, x=(-16, 16), y=(-9, 30), nx=90, ny=90, smooth=False, rough=0.9):
    vs = [(x[0] + (x[1] - x[0]) * i / nx, y[0] + (y[1] - y[0]) * (j / ny) ** 1.6) for j in range(ny + 1) for i in range(nx + 1)]
    me = bpy.data.meshes.new("t"); me.from_pydata([(a, b, f(a, b)) for a, b in vs], [], [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)])
    o = bpy.data.objects.new("t", me); bpy.context.collection.objects.link(o); return finish(o, mat(color, rough=rough), smooth=smooth, outline=False)
def rock(loc, r, color, rnd, h=1.0, n=7, glow=0.0):
    """Kanciasta skała / iglica o losowym obrysie."""
    prof = [(1.0, -0.15), (0.92, 0.12), (0.62, 0.42), (0.36, 0.72), (0.04, 1.0)]; vs = []; dx = rnd.uniform(-0.25, 0.25) * r
    for p, z in prof:
        for i in range(n):
            q = p * r * rnd.uniform(0.78, 1.15); a = 2 * math.pi * (i + rnd.uniform(-0.2, 0.2)) / n
            vs.append((q * math.cos(a) + dx * z, q * math.sin(a), z * h * rnd.uniform(0.94, 1.04)))
    fs = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(4) for i in range(n)] + [tuple(range(4 * n, 5 * n))]
    me = bpy.data.meshes.new("r"); me.from_pydata(vs, [], fs); o = bpy.data.objects.new("r", me); bpy.context.collection.objects.link(o); o.location = loc
    return finish(o, mat(color, rough=0.75, glow=glow), smooth=False, outline=False)
def zombie(loc, s=1.0, rot=0, skin="#4f8f4a", cloth="#3a3560", eye="#ff3020", lean=10, arms=(82, 100)):
    """Klockowaty zombie: stopy w loc, przodem do kamery, ręce wyciągnięte przed siebie."""
    dk = mix(skin, "#000000", 0.45)
    with grp(loc, (0, 0, rot), s):
        for x in (-1, 1): B((0.24, 0.26, 0.6), (x * 0.16, 0.1 * x, 0.32), mix(cloth, "#000000", 0.4), (x * 12, 0, 0), 0.04); B((0.24, 0.34, 0.12), (x * 0.16, 0.16 * x - 0.05, 0.06), "#1c1626", bevel=0.03)
        with grp((0, 0, 0.6), (lean, 0, 0)):
            B((0.58, 0.32, 0.5), (0, 0, 0.42), cloth, bevel=0.05); B((0.5, 0.28, 0.2), (0, 0, 0.08), skin, bevel=0.03)
            for i in range(4): S([(-0.08, 0), (0.08, 0), (0.02, -0.16 - 0.05 * (i % 2))], 0.33, (-0.21 + i * 0.14, 0, 0.2), cloth)
            for z in (0.36, 0.47, 0.58): B((0.2, 0.02, 0.04), (0.1, -0.165, z), "#e6dcc4", (0, 8, 0), 0.01)
            with grp((0.02, -0.1, 0.92), (0, 10, 0)):
                B((0.48, 0.46, 0.46), (0, 0, 0), skin, bevel=0.07); B((0.36, 0.3, 0.12), (0.03, -0.06, -0.26), skin, bevel=0.04); B((0.3, 0.05, 0.13), (0.02, -0.225, -0.15), "#160a12", bevel=0.01)
                for i in range(4): S([(-0.03, 0), (0.03, 0), (0, -0.065)], 0.06, (-0.09 + i * 0.075, -0.235, -0.09), "#efe6c8")
                for x in (-1, 1):
                    B((0.16, 0.04, 0.13), (x * 0.115, -0.225, 0.04), "#120a14", bevel=0.02); ball(0.048, (x * 0.11, -0.25, 0.03), mat(eye, glow=3), (1.1, 0.5, 1), outline=False)
                    B((0.2, 0.08, 0.05), (x * 0.115, -0.24, 0.115), dk, (0, x * -20, 0), 0.01); glow_disc(0.15, (x * 0.11, -0.3, 0.03), eye, 1.6, AV, 2.0, 0.6)
                B((0.2, 0.3, 0.05), (-0.1, 0.05, 0.23), dk, bevel=0.02)
        for x, a in zip((-1, 1), arms):
            with grp((x * 0.4, -0.1, 1.2), (a, 0, x * -8)):
                B((0.19, 0.21, 0.26), (0, 0, 0.06), cloth, bevel=0.04); B((0.16, 0.18, 0.42), (0, 0, 0.36), skin, bevel=0.04)
                for i in (-1, 0, 1): B((0.045, 0.07, 0.15), (i * 0.057, 0.02, 0.63), skin, (-18, i * 10, 0), 0.015)
def flakes(n, color, rnd, glow=1.0, r=(0.012, 0.035), box_=((-5, 5), (-5, 4), (-1.2, 3.5))):
    for _ in range(n):
        p = [rnd.uniform(*b) for b in box_]
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=rnd.uniform(*r), location=p); finish(bpy.context.object, mat(color, glow=glow), outline=False)
ARENA = {"width": 768, "height": 432, "fit": False, "view": AV, "lens": 28}

def icon_arena_City():
    rnd = random.Random(11); fog = "#d8567a"
    arena([(-0.05, "#ffb257"), (0.06, "#ff8a4c"), (0.16, "#e0527c"), (0.32, "#7a3aa8"), (0.55, "#2c2470")], 0.8,
          [((-7, -9, 8), 1500, 5, "#9db4ff"), ((2, 22, 7), 5200, 7, "#ff9a50", (0, -2, -1))])
    ball(3.1, (1.5, 40, 5.2), mat("#ffe08a", glow=1.1), outline=False); glow_disc(11, (1.5, 38, 5.2), "#ffcf6a", 1.0, AV, 2.0, 0.6)
    terrain(lambda x, y: G, "#454068", nx=4, ny=4)
    for i in range(12): B((0.16, 1.0, 0.02), (0, -6 + i * 2.2, G + 0.01), "#f3c65a", bevel=0)
    for s in (-1, 1): B((6, 40, 0.2), (s * 5.75, 12, G + 0.06), "#6b6390"); B((0.14, 40, 0.24), (s * 2.75, 12, G + 0.06), "#a79ac8")
    def building(x, y, w, d, h, col, side):
        k = max(0, (y - 1) / 30); c = mix(col, fog, k); top = []; n = 8
        for i in range(n + 1): top.append((w / 2 - w * i / n, h + (rnd.uniform(-0.75, -0.2) if i % 2 else rnd.uniform(0.0, 0.6))))
        S([(-w / 2, 0), (w / 2, 0)] + top, d, (x, y, G), c)
        B((w * 0.8, d * 0.8, 0.1), (x, y, G + h * 0.8), mix("#1b1535", fog, k))
        lit = lambda: rnd.random() < 0.3
        def win(loc, size):
            g = lit(); B(size, loc, mat(mix(rnd.choice(("#ffd45a", "#ffb03a", "#7dffb0")), fog, k * 0.4), glow=1.4) if g else mix("#211a40", fog, k), bevel=0)
        fx = x - side * w / 2; rows = int((h - 1.45) / 0.75) + 1; cols = int(d / 0.75)
        for r in range(rows):
            for q in range(cols): win((fx, y - d / 2 + (q + 0.5) * d / cols, G + 0.95 + r * 0.75), (0.06, 0.4, 0.46))
            for q in range(int(w / 0.75)): win((x - w / 2 + (q + 0.5) * w / int(w / 0.75), y - d / 2, G + 0.95 + r * 0.75), (0.4, 0.06, 0.46))
        for z in (0.55, h * 0.72): B((w + 0.12, d + 0.12, 0.1), (x, y, G + z), mix(c, "#ffffff", 0.15))
    for x, y, w, d, h, c, s in ((-5.0, 0.6, 2.6, 3.4, 2.9, "#7b4fa8", -1), (5.1, 1.6, 2.6, 3.4, 2.7, "#b0506e", 1), (-4.9, 5.2, 2.6, 3.8, 4.4, "#4a5aa8", -1), (5.0, 6.2, 2.6, 4, 4.6, "#7a48a0", 1),
                                (-4.7, 10.5, 2.6, 4.5, 4.6, "#a8506a", -1), (4.8, 12, 2.6, 5, 5.0, "#5058a0", 1), (-4.6, 17, 2.6, 5, 8, "#6a4aa0", -1), (4.7, 20, 2.6, 6, 8.5, "#9a4a80", 1)): building(x, y, w, d, h, c, s)
    for i in range(9):
        hh = rnd.uniform(3.2, 7.2)
        S([(-0.8, 0), (0.8, 0), (0.8, hh), (0.35, hh - 0.7), (0.1, hh + 0.5), (-0.3, hh - 0.2), (-0.8, hh + 0.3)], 1, (-7.5 + i * 1.9, 31, G), mix("#7a3a8a", fog, 0.55))
    # rozbite auto
    with grp((2.0, -2.5, G), (0, 0, -32), 0.95):
        B((1.1, 2.3, 0.42), (0, 0, 0.45), "#f0b81e", bevel=0.1); B((0.95, 1.1, 0.42), (0, 0.12, 0.84), "#f0b81e", bevel=0.12); B((0.99, 0.9, 0.28), (0, 0.12, 0.85), "#241f45", bevel=0.05); B((0.78, 1.14, 0.28), (0, 0.12, 0.84), "#241f45", bevel=0.05)
        B((1.0, 0.7, 0.05), (0.04, -0.85, 0.83), "#d99a10", (-34, 0, 5)); B((0.4, 0.2, 0.12), (0, 0.12, 1.1), "#fff2c0")
        for s in (-1, 1):
            for y in (-0.7, 0.72): cyl(0.25, 0.2, (s * 0.52, y, 0.25), "#1c1a2c", (0, 90, 0), outline=False); cyl(0.12, 0.22, (s * 0.52, y, 0.25), "#9a9ab8", (0, 90, 0), outline=False)
            ball(0.11, (s * 0.36, -1.16, 0.5), mat("#fff3b0", glow=3 if s < 0 else 0.2), (1, 0.4, 1), outline=False)
        B((1.0, 0.08, 0.14), (0, -1.17, 0.3), "#8a88a8", (0, 8, 0))
    # latarnie, barykada, gruz
    for x, y, a, on in ((-2.95, -1.2, 7, 1), (2.95, 4, -4, 1), (-2.95, 7.5, 0, 0)):
        with grp((x, y, G), (0, a, 0)):
            s = 1 if x < 0 else -1; cyl(0.06, 3.0, (0, 0, 1.5), "#2a2648", outline=False); B((0.8, 0.08, 0.08), (s * 0.36, 0, 2.98), "#2a2648"); B((0.36, 0.2, 0.1), (s * 0.68, 0, 2.92), mat("#ffe9a0", glow=3) if on else "#2a2648")
            if on: glow_disc(0.9, (s * 0.68, -0.15, 2.88), "#ffd870", 1.3, AV, 2.2, 0.6)
        if on: point((x + s * 0.7, y, G + 2.6), 60, "#ffc860")
    with grp((-2.0, -3.2, G), (0, 0, 14)):
        for s in (-1, 1): B((0.08, 0.5, 0.7), (s * 0.55, 0, 0.35), "#e8e4ff", (12, 0, 0))
        for z in (0.36, 0.66):
            B((1.5, 0.08, 0.2), (0, -0.05, z), "#ffffff")
            for i in range(4): S([(-0.08, -0.1), (0.1, -0.1), (0.2, 0.1), (0.02, 0.1)], 0.1, (-0.6 + i * 0.36, -0.05, z), "#ff4a2a")
    for _ in range(46):
        s = rnd.choice((-1, 1)); a = rnd.uniform(0.07, 0.26); B((a, a * 0.8, a * 0.7), (s * rnd.uniform(2.3, 3.6), rnd.uniform(-4, 8), G + 0.18), rnd.choice(("#8a7fb0", "#6a5a90", "#b0607a")), (rnd.uniform(0, 90), 0, rnd.uniform(0, 90)), 0.02)
    zombie((-0.55, -2.7, G), 1.12, 12, "#5fae55", "#5a4a9a"); zombie((0.75, 0.6, G), 1.1, -10, "#4a8f52", "#7a3a5a", arms=(70, 30)); zombie((-1.5, 2.2, G), 1.1, 14, "#4a8a58", "#3f4a80")
    zombie((0.0, 5.2, G), 1.1, 0, "#4a6a58", "#5a3a70"); zombie((1.7, 6.5, G), 1.1, -8, "#5a6a60", "#5a3a70"); zombie((-1.1, 8.5, G), 1.1, 5, "#6a6068", "#6a3a70")
    return ARENA

def icon_arena_Frost():
    rnd = random.Random(5); fog = "#8fd4f5"
    arena([(-0.05, "#c8f2ff"), (0.07, "#86d6fa"), (0.2, "#3f8fe0"), (0.38, "#2350a8"), (0.6, "#142a70")], 0.75,
          [((6, -8, 9), 1300, 4, "#cfe4ff"), ((-8, 10, 8), 1700, 5, "#6ab8ff")])
    hills = lambda x, y: G + 0.10 * math.sin(x * 1.3 + y * 0.5) + 0.08 * math.sin(y * 1.1 - x * 0.7) + 0.055 * max(0, abs(x) - 2.2) ** 1.5
    terrain(hills, "#e4f4ff", smooth=True)
    # zorza
    for i, (c, z, op) in enumerate((("#4dffc3", 9.5, 0.55), ("#6fa8ff", 11.5, 0.45))): 
        o = glow_disc(7, (-5 + i * 9, 34, z), c, 1.1, AV, 1.4, op); o.scale = (2.2, 0.33, 1); o.rotation_euler[1] = 0.12 - 0.3 * i
    for i in range(12):
        x = -17 + i * 3.1 + rnd.uniform(-0.6, 0.6); h = rnd.uniform(4.5, 8); y = 26 + rnd.uniform(-2, 3)
        rock((x, y, G - 0.3), 3.2, mix("#4d7fc4", fog, 0.35), rnd, h, 6); rock((x + 0.02, y - 0.1, G - 0.3 + h * 0.52), 1.72, "#f0faff", rnd, h * 0.5, 6)
    def pine(x, y, s):
        with grp((x, y, hills(x, y)), (0, rnd.uniform(-3, 3), rnd.uniform(0, 60)), s):
            k = max(0, y / 26); cyl(0.1, 0.5, (0, 0, 0.2), "#5a3d3a", outline=False)
            for r, z in ((0.62, 0.62), (0.5, 1.05), (0.36, 1.45)): cyl(r, 0.62, (0, 0, z), mix("#1f6a78", fog, k), r2=0.05, verts=8, bevel=0, smooth=False, outline=False); cyl(r * 0.72, 0.42, (0, 0, z + 0.13), mix("#f2fbff", fog, k * 0.5), r2=0.04, verts=8, bevel=0, smooth=False, outline=False)
    for x, y, s in ((-4.9, -1.0, 1.5), (-5.6, 1.5, 1.9), (-3.9, 4.5, 1.5), (-6.5, 6, 2.2), (4.9, 4.2, 1.7), (6.3, 2.4, 2.0), (3.6, 9, 1.8), (-2.4, 11, 1.8), (6.8, 9, 2.4), (-5, 13, 2.4), (1.0, 14, 1.9), (5, 15, 2.4), (-7.8, 11, 2.6)): pine(x, y, s)
    # wieża strażnicza
    with grp((2.75, 0.9, hills(2.75, 0.9) - 0.1), (0, 0, -20), 0.86):
        for sx in (-1, 1):
            for sy in (-1, 1): B((0.13, 0.13, 2.4), (sx * 0.52, sy * 0.52, 1.2), "#8a5a3c", (sy * 4, -sx * 4, 0))
        for z in (0.55, 1.45):
            for s in (-1, 1): B((1.5, 0.07, 0.1), (0, -0.56, z), "#a56d48", (0, s * 33, 0)); B((0.07, 1.5, 0.1), (-0.56, 0, z), "#a56d48", (s * 33, 0, 0))
        B((1.5, 1.5, 0.12), (0, 0, 2.42), "#b57b52"); B((1.25, 1.25, 0.75), (0, 0, 2.85), "#8a5a3c", bevel=0.03)
        for z in (2.65, 2.9, 3.12): B((1.27, 1.27, 0.03), (0, 0, z), "#5f3a28", bevel=0)
        B((0.7, 0.06, 0.34), (0, -0.63, 2.95), mat("#ffc84a", glow=2.2)); B((0.06, 0.7, 0.34), (-0.63, 0, 2.95), mat("#ffc84a", glow=2.2)); B((0.05, 0.08, 0.36), (0, -0.65, 2.95), "#5f3a28")
        cyl(1.15, 0.7, (0, 0, 3.55), "#3f6fb0", (0, 0, 45), r2=0.1, verts=4, bevel=0, smooth=False, outline=False); cyl(1.2, 0.5, (0, 0, 3.68), "#f4fbff", (0, 0, 45), r2=0.12, verts=4, bevel=0.06, smooth=False, outline=False)
        cyl(0.03, 0.9, (0, 0, 4.3), "#4a3a48", outline=False); S([(0, 0), (0.6, -0.16), (0, -0.34)], 0.03, (0.02, 0, 4.7), "#ff4a4a")
        for i in range(7): cyl(0.045, rnd.uniform(0.2, 0.42), (-0.7 + i * 0.23, -0.77, 2.24), mat("#c4f3ff", rough=0.1, glow=0.3), (180, 0, 0), r2=0.004, verts=6, bevel=0, outline=False)
        glow_disc(1.3, (-0.2, -0.8, 2.95), "#ffd060", 1.2, AV, 2.2, 0.5); point((-0.3, -1.2, 2.7), 50, "#ffb84a")
    # barak
    with grp((-2.7, 2.6, hills(-2.7, 2.6) - 0.08), (0, 0, 16), 1.05):
        B((2.4, 1.6, 1.1), (0, 0, 0.55), "#5a7fa8"); 
        for i in range(6): B((0.05, 1.63, 1.1), (-1.0 + i * 0.4, 0, 0.55), "#46688f", bevel=0)
        S([(-1.02, 0), (1.02, 0), (0, 0.72)], 2.6, (0, 0, 1.08), "#f4fbff", (0, 0, 90), 0.06); B((0.5, 0.06, 0.8), (0.55, -0.81, 0.42), "#8a3a3a"); B((0.55, 0.06, 0.36), (-0.5, -0.81, 0.66), mat("#ffc84a", glow=2)); glow_disc(0.8, (-0.5, -0.9, 0.66), "#ffd060", 1.2, AV, 2.2, 0.5)
        cyl(0.1, 0.6, (0.7, 0.2, 1.75), "#3a4a68", outline=False)
    # kryształy lodu
    for cx, cy, s in ((-2.75, -2.3, 0.85), (2.95, -2.4, 0.95), (0.9, 3.4, 0.8), (-0.6, 7, 1.2)):
        base = (cx, cy, hills(cx, cy) - 0.1); ks = [(0, 0, 0.26, 1.75, 4), (-0.3, 0.05, 0.2, 1.2, -24), (0.32, 0.0, 0.2, 1.3, 26), (0.14, -0.28, 0.14, 0.75, 14), (-0.2, -0.25, 0.13, 0.6, -30), (0.55, -0.1, 0.12, 0.6, 48)]
        with grp(base, (0, 0, 0), s):
            for x, y, r, h, a in ks: crystal((x, y, 0), r, h, rnd.choice(("#5fe3ff", "#8ff0ff", "#4fb4ff")), (rnd.uniform(-8, 8), a, 0), 0.45, outline=False)
            glow_disc(1.5, (0, -0.4, 0.7), "#7fefff", 1.0, AV, 2.0, 0.4)
        point((cx, cy - 0.6, base[2] + 0.7), 30, "#5fe3ff")
    # płot
    for i in range(7):
        x = -1.9 + i * 0.5; y = 0.5 + 0.1 * i
        if i != 3 and i != 4: S([(-0.12, 0), (0.12, 0), (0.12, 0.6), (0, 0.8), (-0.12, 0.6)], 0.1, (x - (0.3 if i < 3 else -0.1), y, hills(x, y) - 0.05), "#8a5a3c", (0, rnd.uniform(-7, 7), 8)); ball(0.13, (x - (0.3 if i < 3 else -0.1), y, hills(x, y) + 0.72), "#f4fbff", (1.1, 0.8, 0.6), outline=False)
    zombie((-0.9, -2.7, G), 1.12, 12, "#6fb8d8", "#35508f", "#fff04a"); zombie((0.85, -0.6, G), 1.1, -8, "#5fa8cc", "#4a5f9a", "#fff04a", arms=(75, 35)); zombie((-0.25, 2.4, G), 1.1, 4, "#7fb8d8", "#4a6aa8", "#fff04a")
    flakes(150, "#ffffff", rnd, 0.8)
    return ARENA

def icon_arena_Inferno():
    rnd = random.Random(8); fog = "#c22a1a"
    arena([(-0.05, "#ff9a2a"), (0.06, "#f2501e"), (0.18, "#a81f2c"), (0.36, "#541238"), (0.6, "#240a28")], 0.6,
          [((-7, -9, 8), 1900, 5, "#d8b0ff"), ((0, 20, 8), 3500, 7, "#ff6a20", (0, -2, -1))])
    glow_disc(15, (0, 36, 4.5), "#ffb02a", 1.1, AV, 1.8, 0.75)
    mid = lambda y: 0.95 * math.sin(y * 0.42 + 0.5) * max(0.0, min(1, (7 - y) / 6)); half = lambda y: 1.05 + 0.18 * math.sin(y * 1.7)
    r2 = random.Random(3); jit = {}
    def ground(x, y):
        d = abs(x - mid(y)) - half(y)
        if d < 0: return G - 0.5
        return G + min(0.12, d) + 0.03 * max(0, d) ** 1.4 + r2.uniform(-0.07, 0.07)
    terrain(ground, "#3a2440", nx=130, ny=120)
    # lawa z jaśniejszymi żyłami i plamami skorupy
    o = terrain(lambda x, y: G - 0.12, "#ff7a14", nx=2, ny=2); m = bpy.data.materials.new("lava"); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; n.clear()
    out, em, cr, vo, tc = (n.new(t) for t in ("ShaderNodeOutputMaterial", "ShaderNodeEmission", "ShaderNodeValToRGB", "ShaderNodeTexVoronoi", "ShaderNodeTexCoord"))
    vo.feature = "DISTANCE_TO_EDGE"; vo.inputs["Scale"].default_value = 1.7; e = cr.color_ramp.elements; e[0].color = srgb("#fff08a"); e[0].position = 0.03; e[1].color = srgb("#ff4a0c"); e[1].position = 0.32; q = e.new(0.13); q.color = srgb("#ffa31c")
    l.new(tc.outputs["Object"], vo.inputs["Vector"]); l.new(vo.outputs["Distance"], cr.inputs[0]); l.new(cr.outputs[0], em.inputs[0]); em.inputs[1].default_value = 1.25; l.new(em.outputs[0], out.inputs[0]); o.data.materials[0] = m
    for y, e_ in ((-4, 60), (-1.5, 80), (1.5, 90), (4.5, 100)): point((mid(y), y, G + 0.5), e_, "#ff6a14", 0.5)
    for i in range(26):   # kamienie na brzegu
        y = rnd.uniform(-5, 7); s = rnd.choice((-1, 1)); rock((mid(y) + s * (half(y) + rnd.uniform(0.0, 0.4)), y, G - 0.1), rnd.uniform(0.15, 0.36), rnd.choice(("#4a3050", "#3a2442", "#5a3a58")), rnd, rnd.uniform(0.25, 0.5), 6)
    for x, y, r, h in ((-4.6, -1.8, 0.85, 3.3), (-3.7, -0.6, 0.55, 1.9), (4.4, -1.6, 0.8, 2.9), (5.4, 0.2, 1.1, 4.4), (-5.8, 1.5, 1.2, 5.0), (3.6, -0.2, 0.45, 1.4), (-4.5, 5, 1.0, 4.4), (5.0, 5.5, 1.1, 5.2), (-7.5, 9, 1.8, 7.5), (7.6, 10, 1.8, 7), (-4.6, 12, 1.2, 5), (5.2, 13, 1.3, 5.6)):
        rock((x, y, G), r, mix("#46284e", fog, max(0, y / 24)), rnd, h)
    for i in range(12): rock((-16 + i * 3 + rnd.uniform(-0.7, 0.7), 27, G), 2.4, mix("#6a1f3a", fog, 0.45), rnd, rnd.uniform(3, 7.5), 6)
    # brama demona
    with grp((0, 6.2, G + 0.05), (0, 0, 0), 1.02):
        st, st2 = "#5a3560", "#7d4a78"
        for i in range(3): B((4.2 - i * 0.5, 1.5 - i * 0.3, 0.16), (0, -0.3 + i * 0.15, 0.08 + i * 0.16), mix(st, "#000000", 0.15 - 0.05 * i))
        for s in (-1, 1):
            B((0.72, 0.8, 0.4), (s * 1.3, 0, 0.6), st2, bevel=0.05); B((0.54, 0.62, 2.1), (s * 1.3, 0, 1.75), st, bevel=0.05); B((0.74, 0.82, 0.28), (s * 1.3, 0, 2.85), st2, bevel=0.05)
            for z in (1.1, 1.6, 2.1): S([(0, 0.16), (0.1, 0), (0, -0.16), (-0.1, 0)], 0.1, (s * 1.3, -0.3, z), mat("#ffb02a", glow=2.5))
            for i in range(9):   # rogi
                t = i / 8; a = math.radians(-20 + 105 * t); ball(0.27 * (1 - t * 0.85), (s * (1.35 + 0.95 * math.sin(max(a, -0.2)) * 0.8 + 0.12), 0, 3.1 + 1.55 * t), mix("#f3dcc0", "#8a3a3a", 1 - t if t < 0.35 else 0), outline=False)
        arch = [(1.35 * math.cos(math.pi * i / 12), 2.35 + 0.95 * math.sin(math.pi * i / 12)) for i in range(13)]; inn = [(1.02 * math.cos(math.pi * i / 12), 2.2 + 0.62 * math.sin(math.pi * i / 12)) for i in range(12, -1, -1)]
        S(arch + inn, 0.55, (0, 0, 0.35), st2)
        S([(-1.03, 0.4), (1.03, 0.4)] + [(1.03 * math.cos(math.pi * i / 12), 2.5 + 0.7 * math.sin(math.pi * i / 12)) for i in range(13)], 0.06, (0, 0.1, 0), mat("#ff3a1a", glow=1.2))
        o = glow_disc(1.25, (0, -0.3, 1.55), "#fff2a0", 1.5, AV, 1.2, 1.0); o.scale = (0.8, 1.1, 1)
        with grp((0, -0.4, 3.15), (0, 0, 0), 1.0):   # czaszka
            ball(0.46, (0, 0, 0.12), "#f3dcc0", (1.05, 0.8, 0.95), outline=False); B((0.5, 0.42, 0.32), (0, -0.1, -0.3), "#e2c4a4", bevel=0.06)
            for s in (-1, 1): ball(0.14, (s * 0.18, -0.33, 0.08), "#2a0a14", (1.1, 0.5, 1), outline=False); ball(0.07, (s * 0.18, -0.4, 0.08), mat("#ffdc3a", glow=4), outline=False)
            S([(-0.05, 0), (0.05, 0), (0, 0.13)], 0.1, (0, -0.35, -0.12), "#2a0a14")
            for i in range(-1, 2): B((0.03, 0.05, 0.2), (i * 0.12, -0.31, -0.35), "#2a0a14", bevel=0)
    glow_disc(5, (0, 5.0, 1.0), "#ff8a2a", 1.2, AV, 2.0, 0.45); point((0, 4.6, 1.0), 220, "#ff8a2a", 0.6)
    zombie((-2.35, -2.6, G + 0.1), 1.12, 16, "#a83a3a", "#3a2038", "#ffe03a"); zombie((2.3, -1.4, G + 0.1), 1.12, -14, "#b8443a", "#40203a", "#ffe03a", arms=(75, 40)); zombie((-2.2, 1.6, G + 0.1), 1.1, 10, "#a03838", "#3a2038", "#ffe03a"); zombie((1.95, 3.0, G + 0.1), 1.1, -8, "#a03838", "#3a2038", "#ffe03a")
    flakes(120, "#ffb03a", rnd, 3.0, (0.01, 0.03)); return ARENA
