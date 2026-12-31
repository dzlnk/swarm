"""Export an edited .blend to Roblox:  blender -b map.blend --python export.py -- Map
(or: python export.py Map). Writes ../Map.rbxmx and Map.fbx. Run with Map or Lobby."""
import os, sys, json
from xml.sax.saxutils import escape
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy, swarmkit as sk

FACE = dict(Right=0, Top=1, Back=2, Left=3, Bottom=4, Front=5)
FOLDER = dict(obstacle='Obstacles', spawn='Spawns', zombiespawn='ZombieSpawns')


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


def part(x, o):
    loc, q, s = o.matrix_world.decompose()
    p, R = sk.CI @ loc, sk.CI @ q.to_matrix() @ sk.C
    size = (abs(s.x), abs(s.z), abs(s.y))
    c, shape, kind = sk.rgb(o['color']), o['shape'], o['kind']
    cf = ''.join(f'<{t}>{num(v)}</{t}>' for t, v in zip(('X', 'Y', 'Z'), p))
    cf += ''.join(f'<R{i}{j}>{num(R[i][j])}</R{i}{j}>' for i in range(3) for j in range(3))
    collide = bool(o['collide'])
    pr = (boolean('Anchored', True) + boolean('CanCollide', collide) + boolean('CanTouch', False) + boolean('CanQuery', collide)
          + boolean('CastShadow', o['shadow'] and o['alpha'] < 1) + f'<CoordinateFrame name="CFrame">{cf}</CoordinateFrame>'
          + f'<Color3uint8 name="Color3uint8">{u8(c)}</Color3uint8><token name="Material">{sk.MATERIALS[o["mat"]]}</token>'
          + f'<float name="Transparency">{num(o["alpha"])}</float>'
          + '<token name="TopSurface">0</token><token name="BottomSurface">0</token>'
          + '<Vector3 name="size">' + ''.join(f'<{t}>{num(v)}</{t}>' for t, v in zip('XYZ', size)) + '</Vector3>')
    if shape != 'wedge': pr += f'<token name="shape">{2 if shape == "cyl" else 1}</token>'
    x.open('WedgePart' if shape == 'wedge' else 'Part', o.name.split('.')[0], pr)
    if 'light' in o:
        l = json.loads(o['light'])
        x.open('PointLight', 'PointLight', col3('Color', sk.rgb(l['color'])) + f'<float name="Range">{l["range"]}</float><float name="Brightness">{l["brightness"]}</float>' + boolean('Shadows', False)); x.close()
    if 'text' in o:
        t = json.loads(o['text'])
        x.open('SurfaceGui', 'SurfaceGui', f'<token name="Face">{FACE[t["face"]]}</token><token name="SizingMode">1</token><float name="PixelsPerStud">30</float><float name="LightInfluence">{0 if o["mat"] == "Neon" or "light" in o else 1}</float>')
        x.open('TextLabel', 'TextLabel', '<UDim2 name="Size"><XS>1</XS><XO>0</XO><YS>1</YS><YO>0</YO></UDim2><float name="BackgroundTransparency">1</float>'
               + col3('TextColor3', sk.rgb(t['color'])) + f'<string name="Text">{escape(t["text"])}</string>' + boolean('TextScaled', True) + '<token name="Font">19</token>')
        x.close(); x.close()
    x.close()


def export(name, out):
    bpy.context.view_layer.update()
    x = Xml(); x.open('Folder', name); counts = {}
    extra = {f: [] for f in FOLDER.values()}
    for c in bpy.context.scene.collection.children:
        vis = []
        for o in c.objects:
            k = o.get('kind')
            if k == 'part': vis.append(o)
            elif k in FOLDER: extra[FOLDER[k]].append(o)
        x.open('Folder', c.name)
        for o in vis: part(x, o)
        x.close(); counts[c.name] = len(vis)
    for f, os_ in extra.items():
        if os_:
            x.open('Folder', f)
            for o in os_: part(x, o)
            x.close(); counts[f] = len(os_)
    x.close()
    with open(os.path.join(out, name + '.rbxmx'), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write('<roblox version="4">\n' + '\n'.join(x.o) + '\n</roblox>\n')
    for o in bpy.data.objects:
        o.select_set(o.get('kind') == 'part')
    bpy.ops.export_scene.fbx(filepath=os.path.join(HERE, name + '.fbx'), use_selection=True, object_types={'MESH'}, bake_anim=False, add_leaf_bones=False)
    print(name, sum(counts.values()), counts)


if __name__ == '__main__':
    n = sys.argv[-1]
    if not bpy.data.filepath: bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, n.lower() + '.blend'))
    export(n, os.path.dirname(HERE))
