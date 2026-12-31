"""Export an edited .blend to Roblox:  blender -b map.blend --python export.py -- Map
(or: python export.py Map). Writes ../Map.rbxmx and Map.fbx. Run with Map or Lobby."""
import base64, math, os, struct, sys, json
from xml.sax.saxutils import escape
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy, swarmkit as sk
from mathutils import Vector

FACE = dict(Right=0, Top=1, Back=2, Left=3, Bottom=4, Front=5)
FOLDER = dict(obstacle='Obstacles', spawn='Spawns', zombiespawn='ZombieSpawns', bossspawn='Boss')


class Xml:
    def __init__(self): self.o, self.n = [], 0
    def open(self, cls, name, props=''):
        self.n += 1
        self.o.append(f'<Item class="{cls}" referent="RBX{self.n}"><Properties><string name="Name">{escape(name)}</string>{props}</Properties>')
    def close(self): self.o.append('</Item>')


def u8(c): return (0xFF << 24) | (c[0] << 16) | (c[1] << 8) | c[2]
def col3(n, c): return f'<Color3 name="{n}"><R>{c[0]/255:.4f}</R><G>{c[1]/255:.4f}</G><B>{c[2]/255:.4f}</B></Color3>'
def boolean(n, v): return f'<bool name="{n}">{"true" if v else "false"}</bool>'
def num(v):
    s = f'{v:.5f}'.rstrip('0').rstrip('.')
    return '0' if s in ('-0', '') else s


def particles(x, e):
    e = dict(preset=e) if isinstance(e, str) else e
    tx, cols, sz, tr, rate, life, speed, spread, glow, acc = sk.FX[e['preset']]
    cols, k = e.get('colors', cols), e.get('scale', 1)
    c = [sk.rgb(v) for v in cols]
    seq = ' '.join(f'{i} {v[0]/255:.3f} {v[1]/255:.3f} {v[2]/255:.3f} 0' for i, v in zip((0, 1), c))
    x.open('ParticleEmitter', e['preset'], f'<Content name="Texture"><url>{tx}</url></Content><ColorSequence name="Color">{seq} </ColorSequence>'
           f'<NumberSequence name="Size">0 {sz[0]*k} 0 1 {sz[1]*k} 0 </NumberSequence><NumberSequence name="Transparency">0 {tr[0]} 0 1 {tr[1]} 0 </NumberSequence>'
           f'<float name="Rate">{e.get("rate", rate)}</float><NumberRange name="Lifetime">{life[0]} {life[1]} </NumberRange>'
           f'<NumberRange name="Speed">{speed[0]} {speed[1]} </NumberRange><Vector2 name="SpreadAngle"><X>{spread}</X><Y>{spread}</Y></Vector2>'
           f'<float name="LightEmission">{glow}</float><Vector3 name="Acceleration"><X>{acc[0]}</X><Y>{acc[1]}</Y><Z>{acc[2]}</Z></Vector3>'
           '<NumberRange name="Rotation">0 360 </NumberRange>'); x.close()


def attributes(d):
    d = {k: v for k, v in d.items() if v}
    if not d: return ''
    b = struct.pack('<I', len(d)) + b''.join(struct.pack('<I', len(k)) + k.encode() + (
        b'\x02' + struct.pack('<I', len(v.encode())) + v.encode() if isinstance(v, str) else b'\x06' + struct.pack('<d', v)) for k, v in d.items())
    return f'<BinaryString name="AttributesSerialize">{base64.b64encode(b).decode()}</BinaryString>'


def grouped(x, objs, off=None):
    """Write parts inside their Model tree."""
    tree = {'parts': [], 'kids': {}}
    for o in objs:
        t = tree
        for g in json.loads(o.get('group', '[]')): t = t['kids'].setdefault(tuple(g), {'parts': [], 'kids': {}})
        t['parts'].append(o)
    def walk(t):
        for o in t['parts']: part(x, o, off)
        for (name, _, spin, bob), k in t['kids'].items():
            x.open('Model', name, attributes(dict(Spin=spin, Bob=bob))); walk(k); x.close()
    walk(tree)


def part(x, o, off=None):
    loc, q, s = o.matrix_world.decompose()
    p, R = sk.CI @ loc, sk.CI @ q.to_matrix() @ sk.C
    size = (abs(s.x), abs(s.z), abs(s.y))
    c, shape, kind = sk.rgb(o['color']), o['shape'], o['kind']
    cf = ''.join(f'<{t}>{num(v)}</{t}>' for t, v in zip(('X', 'Y', 'Z'), p))
    cf += ''.join(f'<R{i}{j}>{num(R[i][j])}</R{i}{j}>' for i in range(3) for j in range(3))
    if off: p = p + Vector(off)
    collide = bool(o['collide'])
    pr = (boolean('Anchored', True) + boolean('CanCollide', collide) + boolean('CanTouch', False) + boolean('CanQuery', collide)
          + boolean('CastShadow', o['shadow'] and o['alpha'] < 1) + f'<CoordinateFrame name="CFrame">{cf}</CoordinateFrame>'
          + f'<Color3uint8 name="Color3uint8">{u8(c)}</Color3uint8><token name="Material">{sk.MATERIALS[o["mat"]]}</token>'
          + f'<float name="Transparency">{num(o["alpha"])}</float>'
          + '<token name="TopSurface">0</token><token name="BottomSurface">0</token>'
          + '<Vector3 name="size">' + ''.join(f'<{t}>{num(v)}</{t}>' for t, v in zip('XYZ', size)) + '</Vector3>')
    if 'tex' in o: pr += f'<string name="MaterialVariantSerialized">{o["tex"].capitalize()}</string>'
    if 'attrs' in o: pr += attributes(json.loads(o['attrs']))
    if shape in ('box', 'cyl', 'ball'): pr += f'<token name="shape">{dict(ball=0, box=1, cyl=2)[shape]}</token>'
    x.open(dict(wedge='WedgePart', corner='CornerWedgePart').get(shape, 'Part'), o.name.split('.')[0], pr)
    if 'light' in o:
        l = json.loads(o['light'])
        x.open('PointLight', 'PointLight', col3('Color', sk.rgb(l['color'])) + f'<float name="Range">{l["range"]}</float><float name="Brightness">{l["brightness"]}</float>' + boolean('Shadows', False)); x.close()
    if 'fx' in o:
        fx = json.loads(o['fx'])
        for f in (fx if isinstance(fx, list) else [fx]): particles(x, f)
    if 'text' in o:
        t = json.loads(o['text'])
        x.open('SurfaceGui', 'SurfaceGui', f'<token name="Face">{FACE[t["face"]]}</token><token name="SizingMode">1</token><float name="PixelsPerStud">30</float><float name="LightInfluence">{0 if o["mat"] == "Neon" or "light" in o else 1}</float>')
        x.open('TextLabel', 'TextLabel', '<UDim2 name="Size"><XS>1</XS><XO>0</XO><YS>1</YS><YO>0</YO></UDim2><float name="BackgroundTransparency">1</float>'
               + col3('TextColor3', sk.rgb(t['color'])) + f'<string name="Text">{escape(t["text"])}</string>' + boolean('TextScaled', True) + '<token name="Font">19</token>')
        x.close(); x.close()
    x.close()


# file name -> (path under assets, origin added on export). The lobby is modelled at its final place.
OUT = dict(City=('arenas/City', (0, 0, 0)), Frost=('arenas/Frost', (1000, 0, 0)), Inferno=('arenas/Inferno', (2000, 0, 0)), Lobby=('Lobby', None))


def camera_heights(objs):
    """Obstacles over low cover get CameraHeight (studs), so the tall collision box does not pull the camera in."""
    solid = [sk.bounds(o) for o in objs if o.get('kind') == 'part' and o['alpha'] < 1 and not o['collide']]
    # thin posts and flat floors do not count as cover
    solid = [(a, b) for a, b in solid if (b[0] - a[0]) * (b[2] - a[2]) > 2 and b[1] > .5]
    for o in objs:
        if o.get('kind') != 'obstacle': continue
        lo, hi = sk.bounds(o)
        top = max((b[1] for a, b in solid if lo[0] - .5 <= (a[0] + b[0]) / 2 <= hi[0] + .5 and lo[2] - .5 <= (a[2] + b[2]) / 2 <= hi[2] + .5), default=30)
        if top < 12: o['attrs'] = json.dumps(dict(CameraHeight=math.ceil(top)))
        elif 'attrs' in o: del o['attrs']


def export(name, assets):
    bpy.context.view_layer.update()
    path, off = OUT[name]
    camera_heights(list(bpy.data.objects))
    x = Xml(); x.open('Folder', name); counts, ground = {}, []
    extra = {f: [] for f in FOLDER.values()}
    x.open('Folder', 'Visual')
    for c in bpy.context.scene.collection.children:
        vis = [o for o in c.objects if o.get('kind') == 'part']
        if name != 'Lobby':  # arenas keep their colliding floor apart from the visuals
            ground += [o for o in vis if o['collide']]; vis = [o for o in vis if not o['collide']]
        for o in c.objects:
            if o.get('kind') in FOLDER: extra[FOLDER[o['kind']]].append(o)
        x.open('Folder', c.name); grouped(x, vis, off); x.close(); counts[c.name] = len(vis)
    x.close()
    if ground:
        x.open('Folder', 'Ground'); grouped(x, ground, off); x.close(); counts['Ground'] = len(ground)
    for f, os_ in extra.items():
        if not os_: continue
        if f != 'Boss': x.open('Folder', f)
        for o in os_: part(x, o, off)
        if f != 'Boss': x.close()
        counts[f] = len(os_)
    x.close()
    p = os.path.join(assets, path + '.rbxmx'); os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('<roblox version="4">\n' + '\n'.join(x.o) + '\n</roblox>\n')
    print(name, sum(counts.values()), counts)


if __name__ == '__main__':
    n = sys.argv[-1]
    if not bpy.data.filepath: bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, n.lower() + '.blend'))
    export(n, os.path.dirname(HERE))
