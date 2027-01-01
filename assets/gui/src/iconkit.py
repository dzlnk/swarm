"""Wspólny styl ikon GUI: gładkie, nasycone bryły 3D z grubym czarnym konturem.
Użycie:  python3 iconkit.py <plik_z_ikonami.py> [nazwa ...]
Plik definiuje funkcje icon_<nazwa>(); każda buduje bryły w kostce ok. -1..1
(kamera patrzy z przodu od strony -Y, lekko z góry i z prawej; Z w górę).
Wynik: ../icons/<nazwa>.png, 256x256, przezroczyste tło."""
import importlib.util, math, os, sys
import bpy, bmesh
from mathutils import Vector

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "icons")
OUTLINE = 0.075

def srgb(h):
    h = h.lstrip("#")
    f = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return tuple(f(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)) + (1.0,)

_mats = {}
def mat(color, rough=0.35, metal=0.0, glow=0.0, alpha=1.0):
    key = (color, rough, metal, glow, alpha)
    if key in _mats: return _mats[key]
    m = bpy.data.materials.new(str(key)); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = srgb(color)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Alpha"].default_value = alpha
    if glow:
        b.inputs["Emission Color"].default_value = srgb(color)
        b.inputs["Emission Strength"].default_value = glow
    _mats[key] = m
    return m

def _black():
    if "outline" in _mats: return _mats["outline"]
    m = bpy.data.materials.new("outline"); m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links; n.clear()
    out = n.new("ShaderNodeOutputMaterial"); mix = n.new("ShaderNodeMixShader")
    geo = n.new("ShaderNodeNewGeometry"); tr = n.new("ShaderNodeBsdfTransparent"); em = n.new("ShaderNodeEmission")
    em.inputs[0].default_value = srgb("#101018")
    l.new(geo.outputs["Backfacing"], mix.inputs[0]); l.new(tr.outputs[0], mix.inputs[1]); l.new(em.outputs[0], mix.inputs[2])
    l.new(mix.outputs[0], out.inputs[0]); _mats["outline"] = m
    return m

def finish(o, m, bevel=0.0, smooth=True, outline=True, segs=4):
    o.data.materials.clear(); o.data.materials.append(m if not isinstance(m, str) else mat(m))
    if bevel:
        b = o.modifiers.new("bevel", "BEVEL"); b.width = bevel; b.segments = segs; b.limit_method = "ANGLE"
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
    o["outline"] = 1 if outline else 0
    return o

def _place(o, loc, rot, scale):
    o.location = loc; o.rotation_euler = [math.radians(a) for a in rot]
    o.scale = scale if hasattr(scale, "__len__") else (scale,) * 3
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return o

def box(size, loc=(0, 0, 0), color="#ffffff", rot=(0, 0, 0), bevel=0.08, **k):
    bpy.ops.mesh.primitive_cube_add(size=1); return finish(_place(bpy.context.object, loc, rot, size), color, bevel, **k)
def ball(r, loc=(0, 0, 0), color="#ffffff", scale=(1, 1, 1), rot=(0, 0, 0), **k):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=48, ring_count=24); return finish(_place(bpy.context.object, loc, rot, scale), color, **k)
def cyl(r, h, loc=(0, 0, 0), color="#ffffff", rot=(0, 0, 0), bevel=0.05, verts=48, r2=None, scale=(1, 1, 1), **k):
    """Oś wzdłuż Z; r2 = promień górny (stożek ścięty). rot=(90,0,0) obraca przodem do kamery."""
    bpy.ops.mesh.primitive_cone_add(radius1=r, radius2=r if r2 is None else r2, depth=h, vertices=verts)
    return finish(_place(bpy.context.object, loc, rot, scale), color, bevel, **k)
def ring(r, tube, loc=(0, 0, 0), color="#ffffff", rot=(90, 0, 0), scale=(1, 1, 1), **k):
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=tube, major_segments=64, minor_segments=20)
    return finish(_place(bpy.context.object, loc, rot, scale), color, **k)
def shape(points, depth, loc=(0, 0, 0), color="#ffffff", rot=(0, 0, 0), bevel=0.06, **k):
    """Wielokąt z punktów (x, z) widziany z przodu, wyciągnięty w głąb o depth."""
    me = bpy.data.meshes.new("shape"); bm = bmesh.new()
    f = bm.faces.new([bm.verts.new((x, -depth / 2, z)) for x, z in points])
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, vec=(0, depth, 0), verts=[v for v in r["geom"] if isinstance(v, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("shape", me); bpy.context.collection.objects.link(o)
    k.setdefault("smooth", False)
    return finish(_place(o, loc, rot, (1, 1, 1)), color, bevel, **k)
def text(s, size, loc=(0, 0, 0), color="#ffffff", rot=(90, 0, 0), depth=0.12, font="/tmp/fonts/Fredoka%5Bwdth,wght%5D.ttf", **k):
    cu = bpy.data.curves.new("t", "FONT"); cu.body = s; cu.size = size; cu.extrude = depth; cu.bevel_depth = 0.03
    cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.offset = 0.02
    if os.path.exists(font): cu.font = bpy.data.fonts.load(font, check_existing=True)
    o = bpy.data.objects.new("t", cu); bpy.context.collection.objects.link(o)
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.convert(target="MESH")
    return finish(_place(bpy.context.object, loc, rot, (1, 1, 1)), color, smooth=False, **k)

def star_points(n=5, r=1.0, inner=0.5, start=90):
    return [((r if i % 2 == 0 else inner) * math.cos(math.radians(start + 180 * i / n)),
             (r if i % 2 == 0 else inner) * math.sin(math.radians(start + 180 * i / n))) for i in range(2 * n)]

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); _mats.clear()
    s = bpy.context.scene
    s.render.engine = "CYCLES"; s.cycles.samples = 48; s.cycles.use_denoising = True; s.cycles.max_bounces = 6; s.cycles.transparent_max_bounces = 24
    s.render.film_transparent = True; s.view_settings.view_transform = "Standard"
    s.render.image_settings.file_format = "PNG"; s.render.image_settings.color_mode = "RGBA"
    w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.75, 0.82, 1, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.75
    for loc, energy, size in (((-3, -5, 6), 520, 3), ((5, -4, 1), 130, 4), ((0, 5, 5), 260, 3)):
        l = bpy.data.lights.new("l", "AREA"); l.energy = energy; l.size = size
        o = bpy.data.objects.new("l", l); s.collection.objects.link(o); o.location = loc
        o.rotation_euler = (-Vector(loc)).to_track_quat("-Z", "Y").to_euler()

def render(path, width=256, height=256, margin=1.06, view=(0.45, -3.0, 0.75), lens=70, fit=True):
    s = bpy.context.scene
    for o in [o for o in s.objects if o.type == "MESH" and o.get("outline")]:
        c = o.copy(); c.data = o.data.copy(); s.collection.objects.link(c)
        c.data.materials.clear(); c.data.materials.append(_black()); c["outline"] = 0
        d = c.modifiers.new("w", "WELD"); d.merge_threshold = 0.0005
        d = c.modifiers.new("o", "DISPLACE"); d.strength = OUTLINE; d.mid_level = 0
        c.visible_shadow = False; c.visible_diffuse = False; c.visible_glossy = False; c.visible_transmission = False
    cam = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", cam); s.collection.objects.link(co); s.camera = co
    cam.lens = lens; d = Vector(view).normalized(); co.location = d * 8; co.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    s.render.resolution_x, s.render.resolution_y = width, height
    bpy.context.view_layer.update()
    if fit:
        dep = bpy.context.evaluated_depsgraph_get(); pts = []
        for o in s.objects:
            if o.type == "MESH":
                e = o.evaluated_get(dep); pts += [c for b in e.bound_box for c in (e.matrix_world @ Vector(b))[:]]
        co.location, _ = co.camera_fit_coords(dep, pts); co.location += d * (co.location.length * (margin - 1))
    s.render.filepath = os.path.abspath(path); bpy.ops.render.render(write_still=True)

if __name__ == "__main__":
    spec = importlib.util.spec_from_file_location("icons", sys.argv[1]); mod = importlib.util.module_from_spec(spec)
    sys.modules["iconkit"] = sys.modules["__main__"]; spec.loader.exec_module(mod)
    os.makedirs(OUT, exist_ok=True)
    for n in sys.argv[2:] or [k[5:] for k in dir(mod) if k.startswith("icon_")]:
        reset(); opts = getattr(mod, "icon_" + n)() or {}; render(os.path.join(OUT, n + ".png"), **opts); print("icon", n)
