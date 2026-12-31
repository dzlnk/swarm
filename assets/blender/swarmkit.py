"""Swarm map kit. Build with Roblox coordinates (studs, Y up); objects are created in Blender.

Every object is a unit primitive (box / wedge / cylinder) whose object scale is its size in studs,
so the scene can be edited in Blender and exported again as plain Roblox Parts.
"""
import math, json, bpy
from mathutils import Matrix, Vector, Euler

# Roblox (x, y, z) -> Blender (x, -z, y)
C = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))
CI = C.transposed()

MATERIALS = dict(Plastic=256, SmoothPlastic=272, Neon=288, Wood=512, WoodPlanks=528, Marble=784, Slate=800,
    Concrete=816, Granite=832, Pavement=836, Brick=848, Pebble=864, Cobblestone=880, Rock=896, CorrodedMetal=1040,
    DiamondPlate=1056, Foil=1072, Metal=1088, Grass=1280, LeafyGrass=1284, Sand=1296, Fabric=1312, Mud=1344,
    Ground=1360, Asphalt=1376, Ice=1536, Glass=1568)

PALETTE = dict(
    asphalt='#3b3d42', asphalt_dark='#2e3035', sidewalk='#8b8a84', concrete='#9a978f', concrete_dark='#6e6c67',
    brick='#8a4b3c', brick_dark='#63382f', plaster='#b9a98a', plaster_blue='#6f8790', plaster_green='#7c8a6a',
    roof='#4a4744', metal='#7d8286', metal_dark='#45494d', rust='#8c5230', wood='#7a5a3a', wood_dark='#523c28',
    window='#1f2a30', window_lit='#ffd27a', grass='#5e6f3a', grass_dry='#8a8048', ivy='#3f5a2c', dirt='#5d4a36',
    white='#d8d5cb', black='#1c1d1f', red='#a63a2e', orange='#d07a2a', yellow='#d9b13b', blue='#3b5f85',
    green='#4f7a45', hazard='#e0b423', blood='#5c1512', paint='#c9c5b4', neon_red='#ff4a3a', neon_blue='#49b6ff',
    neon_green='#6bff7a', neon_orange='#ff9a3a')


def rgb(c):
    c = PALETTE.get(c, c)
    if isinstance(c, str):
        c = c.lstrip('#')
        return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    return tuple(int(v) for v in c)


def _lin(v):
    v /= 255
    return v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4


def _mesh(shape):
    n = 'unit_' + shape
    if n in bpy.data.meshes:
        return bpy.data.meshes[n]
    h = .5
    if shape == 'box':
        v = [(x, y, z) for x in (-h, h) for y in (-h, h) for z in (-h, h)]
        f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    elif shape == 'wedge':  # like WedgePart: tall face at +Z, slopes down to -Z
        v = [(-h, -h, -h), (h, -h, -h), (h, -h, h), (-h, -h, h), (-h, h, h), (h, h, h)]
        f = [(0, 1, 2, 3), (3, 2, 5, 4), (0, 4, 5, 1), (0, 3, 4), (1, 5, 2)]
    else:  # cylinder along X, like a Roblox cylinder Part
        N = 16
        v = [(x, h * math.cos(2 * math.pi * i / N), h * math.sin(2 * math.pi * i / N)) for x in (-h, h) for i in range(N)]
        f = [tuple(range(N)), tuple(reversed(range(N, 2 * N)))] + [(i, N + i, N + (i + 1) % N, (i + 1) % N) for i in range(N)]
    m = bpy.data.meshes.new(n)
    m.from_pydata([C @ Vector(p) for p in v], [], f)
    m.materials.append(None)
    import bmesh
    b = bmesh.new(); b.from_mesh(m); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(m); b.free()
    return m


def _material(color, mat, alpha):
    r = rgb(color)
    n = '%s_%02x%02x%02x_%d' % (mat, *r, round(alpha * 100))
    m = bpy.data.materials.get(n)
    if m:
        return m
    m = bpy.data.materials.new(n)
    m.use_nodes = True
    col = (*[_lin(v) for v in r], 1)
    m.diffuse_color = (*col[:3], 1 - alpha)
    p = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value = col
    p.inputs['Roughness'].default_value = .25 if mat in ('Glass', 'Foil', 'Ice') else .55 if 'Metal' in mat or mat == 'Plastic' else .9
    if mat == 'Neon':
        p.inputs['Emission Color'].default_value = col
        p.inputs['Emission Strength'].default_value = 2
    p.inputs['Alpha'].default_value = 1 - alpha
    return m


def rot_matrix(rot):
    """Same as Part.Orientation in Studio: degrees (x, y, z), applied as Ry * Rx * Rz."""
    x, y, z = (math.radians(a) for a in rot)
    return Matrix.Rotation(y, 3, 'Y') @ Matrix.Rotation(x, 3, 'X') @ Matrix.Rotation(z, 3, 'Z')


class Kit:
    def __init__(self, name):
        self.piece = name
        self.col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(self.col)
        self.items = []

    def _add(self, shape, name, size, pos, rot, color, mat, alpha, collide, shadow, light, text, kind='part', extra=None):
        assert mat in MATERIALS, mat
        assert min(size) > 0, (name, size)
        o = bpy.data.objects.new(name, _mesh(shape))
        R = rot_matrix(rot)
        if extra is not None:
            R = R @ extra
        o.matrix_world = Matrix.LocRotScale(C @ Vector(pos), (C @ R @ CI), Vector((size[0], size[2], size[1])))
        o.material_slots[0].link = 'OBJECT'
        o.material_slots[0].material = _material(color, mat, alpha)
        o['kind'], o['shape'], o['mat'], o['color'] = kind, shape, mat, '#%02x%02x%02x' % rgb(color)
        o['alpha'], o['collide'], o['shadow'] = float(alpha), bool(collide), bool(shadow)
        if light:
            o['light'] = json.dumps(dict(color='#%02x%02x%02x' % rgb(light[0]), range=light[1], brightness=light[2]))
        if text:
            o['text'] = json.dumps(text)
        self.col.objects.link(o)
        self.items.append(o)
        return o

    def box(self, name, size, pos, rot=(0, 0, 0), color='concrete', mat='SmoothPlastic', alpha=0, collide=False, shadow=True, light=None):
        """size (x, y, z), pos = centre. light=(color, range, brightness) adds a PointLight."""
        return self._add('box', name, size, pos, rot, color, mat, alpha, collide, shadow, light, None)

    def wedge(self, name, size, pos, rot=(0, 0, 0), color='concrete', mat='SmoothPlastic', alpha=0, collide=False, shadow=True):
        """Tall side at local +Z, slope falls to -Z. Turn with rot=(0, yaw, 0)."""
        return self._add('wedge', name, size, pos, rot, color, mat, alpha, collide, shadow, None, None)

    def cyl(self, name, radius, length, pos, axis='y', rot=(0, 0, 0), color='concrete', mat='SmoothPlastic', alpha=0, collide=False, shadow=True, light=None):
        """Cylinder along axis 'x', 'y' or 'z'; rot is applied after that."""
        e = {'x': None, 'y': Matrix.Rotation(math.pi / 2, 3, 'Z'), 'z': Matrix.Rotation(math.pi / 2, 3, 'Y')}[axis]
        return self._add('cyl', name, (length, radius * 2, radius * 2), pos, rot, color, mat, alpha, collide, shadow, light, None, extra=e)

    def sign(self, name, size, pos, text, face='Front', rot=(0, 0, 0), color='black', text_color='white', mat='SmoothPlastic', collide=False, light=None):
        """Board with text on one face: Front=-Z, Back=+Z, Left=-X, Right=+X, Top=+Y. The text fills the face."""
        assert face in ('Front', 'Back', 'Left', 'Right', 'Top')
        o = self._add('box', name, size, pos, rot, color, mat, 0, collide, True, light,
                      dict(text=text, face=face, color='#%02x%02x%02x' % rgb(text_color)))
        # preview text in Blender only (kind=preview is not exported)
        cu = bpy.data.curves.new(name + '_txt', 'FONT'); cu.body = text; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
        t = bpy.data.objects.new(name + '_txt', cu); t['kind'] = 'preview'
        w, h = {'Front': (size[0], size[1]), 'Back': (size[0], size[1]), 'Left': (size[2], size[1]), 'Right': (size[2], size[1]), 'Top': (size[0], size[2])}[face]
        lines = text.split('\n')
        cu.size = min(h * .8 / len(lines), w * .9 / (max(map(len, lines)) * .62))
        cu.materials.append(_material(text_color, 'SmoothPlastic', 0))
        # basis (right, up, normal) of the face in Roblox axes
        r, u, n = {'Front': ((-1, 0, 0), (0, 1, 0), (0, 0, -1)), 'Back': ((1, 0, 0), (0, 1, 0), (0, 0, 1)),
                   'Left': ((0, 0, 1), (0, 1, 0), (-1, 0, 0)), 'Right': ((0, 0, -1), (0, 1, 0), (1, 0, 0)),
                   'Top': ((1, 0, 0), (0, 0, -1), (0, 1, 0))}[face]
        R = rot_matrix(rot)
        B = Matrix((r, u, n)).transposed()
        half = {'Front': size[2], 'Back': size[2], 'Left': size[0], 'Right': size[0], 'Top': size[1]}[face] / 2 + .03
        t.matrix_world = Matrix.LocRotScale(C @ (Vector(pos) + R @ (Vector(n) * half)), C @ R @ B, None)
        self.col.objects.link(t)
        return o

    def obstacle(self, x, z, w, d):
        """Invisible collision box, axis aligned, centre (x, z), size w along X and d along Z. 30 studs tall."""
        return self._add('box', 'Obstacle', (w, 30, d), (x, 15, z), (0, 0, 0), 'red', 'SmoothPlastic', 1, True, False, None, None, kind='obstacle')

    def spawn(self, name, x, z, y=.5, kind='spawn'):
        """Invisible marker. kind='spawn' for players, 'zombiespawn' for zombies."""
        return self._add('box', name, (4, 1, 4), (x, y, z), (0, 0, 0), 'green', 'SmoothPlastic', 1, False, False, None, None, kind=kind)

    def stud_grid(self, name, x0, x1, z0, z1, y, color, pitch=4, radius=1.2, height=.3, mat='Plastic', skip=None):
        """Big round studs on a flat top at height y, one per pitch cell. skip(x, z) -> True leaves a stud out."""
        nx, nz = int((x1 - x0) / pitch + 1e-6), int((z1 - z0) / pitch + 1e-6)
        for i in range(nx):
            for j in range(nz):
                x, z = x0 + pitch * (i + .5), z0 + pitch * (j + .5)
                if skip and skip(x, z):
                    continue
                self.cyl(name, radius, height, (x, y + height / 2, z), color=color(x, z) if callable(color) else color, mat=mat, shadow=False)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def bounds(o):
    """World bounds in Roblox axes: (min, max)."""
    p = [CI @ (o.matrix_world @ v.co) for v in o.data.vertices]
    return [min(q[i] for q in p) for i in range(3)], [max(q[i] for q in p) for i in range(3)]


def render(path, cam, target, res=(1280, 720), lens=35, ortho=None, samples=16):
    s = bpy.context.scene
    for n in ('_cam', '_sun'):
        if n in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[n])
    c = bpy.data.objects.new('_cam', bpy.data.cameras.new('_cam')); s.collection.objects.link(c)
    c.data.lens = lens; c.data.clip_end = 3000; c.data.clip_start = .5
    if ortho:
        c.data.type = 'ORTHO'; c.data.ortho_scale = ortho
    a, b = C @ Vector(cam), C @ Vector(target)
    c.location = a; c.rotation_euler = (b - a).to_track_quat('-Z', 'Y').to_euler()
    sun = bpy.data.objects.new('_sun', bpy.data.lights.new('_sun', 'SUN')); s.collection.objects.link(sun)
    sun.data.energy = 3; sun.data.angle = .05; sun.rotation_euler = Euler((math.radians(42), 0, math.radians(35)))
    w = s.world or bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True
    bg = next(x for x in w.node_tree.nodes if x.type == 'BACKGROUND')
    bg.inputs[0].default_value = (.42, .47, .55, 1); bg.inputs[1].default_value = .8
    for o in bpy.data.objects:
        if o.get('kind') in ('obstacle', 'spawn', 'zombiespawn'):
            o.hide_render = True
    import addon_utils; addon_utils.enable('cycles')
    s.camera = c; s.render.engine = 'CYCLES'; s.cycles.samples = samples; s.cycles.use_denoising = True
    s.cycles.max_bounces = 3
    s.view_settings.view_transform = 'Standard'
    s.render.resolution_x, s.render.resolution_y = res; s.render.resolution_percentage = 100
    s.render.filepath = path; s.render.image_settings.file_format = 'PNG'
    bpy.ops.render.render(write_still=True)
