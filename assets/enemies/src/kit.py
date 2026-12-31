"""Monster kit: sculpt segments with SDFs, get low-poly meshes, baked textures, previews and clips.
See README.md. Coordinates are Roblox studs in the rest pose (feet at Y = 0, facing -Z, right hand +X)."""
import json, math, os, sys, time
import numpy as np, numba as nb
from sdf import *
from sdf import _len, F

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, '..', 'out'); PREV = os.path.join(HERE, '..', 'preview')

def rgb(c):
    """'#rrggbb' -> 0..1 sRGB."""
    c = c.lstrip('#'); return np.array([int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)], F)

class Seg:
    def __init__(s, name, parent, pivot, tris, res, glow, atlas):
        s.name, s.parent, s.pivot, s.tris, s.res, s.glow, s.atlas = name, parent, v3(pivot), tris, res, glow, atlas
        s.ops, s.paints = [], []
    def add(s, shape, color, k=.0, mix=False, shine=0.):
        """Union. k = blend radius (studs); mix=True also blends the colour across the seam."""
        s.ops.append(('add', shape, color, k, mix)); return s
    def cut(s, shape, color=None, k=.03):
        """Carve; color paints the carved surface (mouth, eye socket, wound)."""
        s.ops.append(('cut', shape, color, k, False)); return s
    def paint(s, mask, color, soft=.03, amount=1.):
        """Colour only. mask = Shape (painted inside it, soft edge in studs) or pattern function P -> 0..1."""
        s.paints.append((mask, color, soft, amount)); return s
    def bounds(s):
        a = [o[1] for o in s.ops if o[0] == 'add']; return np.min([x.lo for x in a], 0) - .15, np.max([x.hi for x in a], 0) + .15
    def d(s, P):
        out = None
        for kind, sh, _, k, _ in s.ops:
            e = sh(P)
            out = e if out is None else smin(out, e, k) if kind == 'add' else smax(out, -e, k)
        return out.astype(F)
    def color(s, P, pal):
        col = d = None
        for kind, sh, c, k, mix in s.ops:
            e = sh(P)
            if d is None: d = e; col = np.tile(rgb(pal.get(c, c)), (len(P), 1)); continue
            if kind == 'add':
                w = clamp(.5 + .5 * (d - e) / max(k, 1e-3), 0, 1) if mix else clamp(.5 + (d - e) / .012, 0, 1); d = smin(d, e, k)
            else:
                w = clamp(.5 + (e * -1 - d) / .012, 0, 1); d = smax(d, -e, k)
            if c is not None: col = col * (1 - w[:, None]) + rgb(pal.get(c, c)) * w[:, None]
        for m, c, soft, amt in s.paints:
            w = clamp(.5 - m(P) / max(soft, 1e-3), 0, 1) if isinstance(m, Shape) else clamp(m(P), 0, 1)
            w = (w * amt)[:, None]; col = col * (1 - w) + rgb(pal.get(c, c)) * w
        return col

class Monster:
    def __init__(m, key, height, palette, atlas=1024, variants=None, neon_light=None):
        """palette: name -> '#hex'. variants: {'Name': {palette overrides}} bakes extra textures on the same mesh."""
        m.key, m.height, m.pal, m.atlas, m.variants, m.segs, m.clips = key, height, palette, atlas, variants or {}, {}, {}
    def seg(m, name, parent, pivot, tris=400, res=None, glow=None, atlas=0):
        """pivot = joint position (rest pose). parent=None for the root segment (Torso/Hips).
        glow='#hex' makes a flat Neon part (eyes, lava, magic); it has no texture. atlas: texture page for big bosses."""
        s = Seg(name, parent, pivot, tris, res or m.height / 220, glow, atlas); m.segs[name] = s; return s
    def mirror(m, seg, name, parent=None):
        """Right-side segment -> left-side copy (X mirrored), e.g. m.mirror(armR, 'ArmL')."""
        s = Seg(name, parent or seg.parent, seg.pivot * v3((-1, 1, 1)), seg.tris, seg.res, seg.glow, seg.atlas)
        s.ops = [(k, sh.flip(), c, r, x) for k, sh, c, r, x in seg.ops]
        fl = lambda f: (f.flip() if isinstance(f, Shape) else (lambda P: f(P * v3((-1, 1, 1)))))
        s.paints = [(fl(a), b, c, d) for a, b, c, d in seg.paints]; m.segs[name] = s; return s
    # clips ------------------------------------------------------------------------------------
    def clip(m, name, dur, keys, loop=False, events=None):
        """keys = [(time, ease, {seg: (rx, ry, rz) or (rx, ry, rz, px, py, pz)}), ...]. Degrees / studs, relative to
        the rest pose, in the parent's space, Orientation order. Each segment only needs keys where it changes.
        ease describes how the pose is REACHED: 'spline' 'linear' 'smooth' 'in' 'out' 'back' 'bounce' 'hold'.
        events = {name: time} (hit, step, roar...). A looping clip should end with the same pose as it starts."""
        for t, e, p in keys:
            assert e in EASES or e == 'spline', e; assert 0 <= t <= dur + 1e-6, (name, t)
            for b in p: assert b in m.segs, (name, b)
        m.clips[name] = dict(dur=dur, loop=loop, keys=keys, events=events or {})
    def tracks(m, clip):
        c = m.clips[clip]; tr = {}
        for t, e, p in sorted(c['keys'], key=lambda k: k[0]):
            for b, v in p.items(): tr.setdefault(b, []).append((t, e, np.array(tuple(v) + (0,) * (6 - len(v)), float)))
        return tr
    def pose(m, clip, t):
        c = m.clips[clip]; out = {}
        for b, ks in m.tracks(clip).items(): out[b] = sample(ks, t, c['dur'], c['loop'])
        return out
    def world(m, pose):
        """seg -> (R, T) with x_world = R @ x_rest + T."""
        W = {}
        def go(n):
            if n in W: return W[n]
            s = m.segs[n]; v = pose.get(n, np.zeros(6)); R = rotm(v[:3]).astype(float); p = s.pivot.astype(float)
            l = (R, p + v[3:6] - R @ p)
            if s.parent is not None:
                PR, PT = go(s.parent); l = (PR @ l[0], PR @ l[1] + PT)
            W[n] = l; return l
        for n in m.segs: go(n)
        return W

EASES = dict(linear=lambda x: x, smooth=lambda x: x * x * (3 - 2 * x), **{'in': lambda x: x ** 3}, out=lambda x: 1 - (1 - x) ** 3,
    back=lambda x: 1 + 2.7 * (x - 1) ** 3 + 1.7 * (x - 1) ** 2, hold=lambda x: 0. if x < 1 else 1.,
    bounce=lambda x: 1 - (1 - x) ** 2 * abs(math.cos(x * math.pi * 2.5)))
def sample(ks, t, dur, loop):
    if t <= ks[0][0] or len(ks) == 1:
        if t >= ks[0][0] or not loop: return ks[0][2]
        return ks[0][2]
    if t >= ks[-1][0]: return ks[-1][2]
    i = next(i for i in range(len(ks) - 1) if t < ks[i + 1][0]); (t0, _, a), (t1, e, b) = ks[i], ks[i + 1]; x = (t - t0) / (t1 - t0)
    if e != 'spline': return a + (b - a) * EASES[e](x)
    n = len(ks)
    if i > 0: tp, p = ks[i - 1][0], ks[i - 1][2]
    elif loop: tp, p = ks[n - 2][0] - dur, ks[n - 2][2]
    else: tp, p = t0, a
    if i + 2 < n: tq, q = ks[i + 2][0], ks[i + 2][2]
    elif loop: tq, q = ks[1][0] + dur, ks[1][2]
    else: tq, q = t1, b
    h = t1 - t0; ma, mb = (b - p) / (t1 - tp) * h, (q - a) / (tq - t0) * h; x2, x3 = x * x, x ** 3
    return (2 * x3 - 3 * x2 + 1) * a + (x3 - 2 * x2 + x) * ma + (3 * x2 - 2 * x3) * b + (x3 - x2) * mb

# --- meshing ----------------------------------------------------------------------------------
def polygonize(s, draft=False):
    from skimage.measure import marching_cubes; import fast_simplification
    res = s.res * (2 if draft else 1); lo, hi = s.bounds(); lo = lo - 2.37137 * res; B = 8
    n = np.ceil((hi - lo) / res / B).astype(int) + 1; g = np.stack(np.meshgrid(*[np.arange(k) for k in n], indexing='ij'), -1).reshape(-1, 3)
    d = s.d((lo + (g + .5) * B * res).astype(F)); vol = np.full(tuple(n * B), 1., F)
    near = np.abs(d) < B * res * 1.9 + .12; inside = (d < 0) & ~near
    for b in g[inside]: vol[tuple(slice(x * B, x * B + B) for x in b)] = -1
    off = np.stack(np.meshgrid(*[np.arange(B)] * 3, indexing='ij'), -1).reshape(-1, 3); G = g[near]
    for i in range(0, len(G), 400):
        q = (G[i:i + 400, None] * B + off).reshape(-1, 3); vol[q[:, 0], q[:, 1], q[:, 2]] = s.d((lo + q * res).astype(F))
    v, f, _, _ = marching_cubes(vol, 0.); v = lo + v * res; f = f[:, ::-1].astype(np.int32)
    v, f = biggest(v.astype(F), f)
    for agg in (3, 6, 9, 10):
        if len(f) > s.tris * 1.05: v, f = fast_simplification.simplify(v.astype(F), f.astype(np.int32), target_count=s.tris, agg=agg)
    v = v.astype(F); e = res * .5
    for _ in range(2):
        dd = s.d(v); nn = sdf_normal(s.d, v, e); v = v - nn * clamp(dd, -2 * res, 2 * res)[:, None] * .8
    a = v[f]; ar = _len(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])); f = f[ar > 1e-7]
    a = v[f]; vol6 = (a[:, 0] * np.cross(a[:, 1], a[:, 2])).sum()
    if vol6 < 0: f = f[:, ::-1]
    return v, f

def biggest(v, f):
    """Drop stray specks under 0.3% of the faces."""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    k, l = connected_components(coo_matrix((np.ones(len(f) * 2), (np.r_[f[:, 0], f[:, 1]], np.r_[f[:, 1], f[:, 2]])), shape=(len(v),) * 2), directed=False)
    c = np.bincount(l[f[:, 0]], minlength=k); f = f[c[l[f[:, 0]]] > .003 * len(f)]
    u, i = np.unique(f, return_inverse=True); return v[u], i.reshape(-1, 3).astype(np.int32)

def sdf_normal(d, P, e):
    n = np.stack([d(P + v3(a) * e) - d(P - v3(a) * e) for a in ((1, 0, 0), (0, 1, 0), (0, 0, 1))], 1); return n / np.maximum(_len(n), 1e-6)[:, None]

def corner_normals(s, v, f, angle=48):
    """Smooth normals, but keep hard edges where the face turns away from the smooth normal."""
    a = v[f]; fn = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]); ln = _len(fn); vn = np.zeros_like(v)
    for i in range(3): np.add.at(vn, f[:, i], fn)
    vn /= np.maximum(_len(vn), 1e-9)[:, None]; fu = fn / np.maximum(ln, 1e-9)[:, None]; cn = vn[f]
    c = (cn * fu[:, None]).sum(-1); return np.where((c < math.cos(math.radians(angle)))[..., None], fu[:, None], cn).astype(F)

def unwrap(meshes, margin):
    """One shared UV page for several segments -> list of (faces, 3, 2)."""
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True); allv, allf, off = [], [], 0
    for v, f in meshes: allv.append(v); allf.append(f + off); off += len(v)
    V, Fc = np.vstack(allv), np.vstack(allf); me = bpy.data.meshes.new('m'); me.from_pydata([(x, -z, y) for x, y, z in V.tolist()], [], Fc.tolist())
    assert len(me.polygons) == len(Fc); o = bpy.data.objects.new('m', me); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=margin, area_weight=.3, scale_to_bounds=False); bpy.ops.object.mode_set(mode='OBJECT')
    uv = np.empty(len(me.loops) * 2, F); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 3, 2); out = []; i = 0
    for v, f in meshes: out.append(uv[i:i + len(f)]); i += len(f)
    return out

@nb.njit(cache=True)
def _raster_uv(uv, tri, N, P, I, sid):
    for t in range(len(uv)):
        x0, y0, x1, y1, x2, y2 = uv[t, 0, 0] * N, uv[t, 0, 1] * N, uv[t, 1, 0] * N, uv[t, 1, 1] * N, uv[t, 2, 0] * N, uv[t, 2, 1] * N
        D = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(D) < 1e-9: continue
        for y in range(max(0, int(min(y0, y1, y2) - 1)), min(N, int(max(y0, y1, y2) + 2))):
            for x in range(max(0, int(min(x0, x1, x2) - 1)), min(N, int(max(x0, x1, x2) + 2))):
                a = ((y1 - y2) * (x + .5 - x2) + (x2 - x1) * (y + .5 - y2)) / D; b = ((y2 - y0) * (x + .5 - x2) + (x0 - x2) * (y + .5 - y2)) / D; c = 1 - a - b
                if a >= -.02 and b >= -.02 and c >= -.02:
                    for k in range(3): P[y, x, k] = a * tri[t, 0, k] + b * tri[t, 1, k] + c * tri[t, 2, k]
                    I[y, x] = sid

def bake(m, names, meshes, uvs, N, pal, body, ao=1.):
    """Texture page: palette colour x ambient occlusion x soft top light, lighter edges, darker creases."""
    P = np.zeros((N, N, 3), F); I = np.full((N, N), -1, np.int32)
    for i, (v, f) in enumerate(meshes): _raster_uv(uvs[i].astype(np.float64), v[f].astype(np.float64), N, P, I, i)
    img = np.zeros((N, N, 3), F); H = m.height
    for i, n in enumerate(names):
        s = m.segs[n]; sel = I == i; Q = P[sel]; out = np.empty_like(Q)
        for j in range(0, len(Q), 60000):
            q = Q[j:j + 60000]; e = max(s.res * .8, .006); nn = sdf_normal(s.d, q, e); q = q - nn * s.d(q)[:, None]
            c = s.color(q, pal); a = np.zeros(len(q), F); w = 0
            for k, h in enumerate((.012, .03, .06, .1)):
                r = h * H; g = .8 ** k; near = [x for x in body if (x.lohi[0] < q.max(0) + r).all() and (x.lohi[1] > q.min(0) - r).all()]
                d = s.d(q + nn * r); 
                for x in near:
                    if x is not s: d = np.minimum(d, x.d(q + nn * r) + .25 * r)
                a += g * clamp(1 - np.maximum(d, 0) / r, 0, 1); w += g
            o = 1 - .62 * ao * clamp(a / w * 1.25, 0, 1)
            r = .011 * H; lap = sum(s.d(q + v3(x) * r * sg) for x in ((1, 0, 0), (0, 1, 0), (0, 0, 1)) for sg in (1, -1)) / (6 * r)
            edge = clamp(lap * 2.2 - .12, 0, 1); cav = clamp(-lap * 2.4 - .08, 0, 1)
            top = .90 + .14 * nn[:, 1] + .05 * clamp(q[:, 1] / H, 0, 1)
            shade = (o * top)[:, None]; tint = 1 - (1 - o)[:, None] * v3((.10, .06, -.10))        # shadows go cool
            c = c * shade * tint; c = c + (1 - c) * (edge * .22)[:, None]; c = c * (1 - .35 * cav)[:, None]; out[j:j + 60000] = c
        img[sel] = out
    mask = I >= 0
    from scipy.ndimage import distance_transform_edt
    idx = distance_transform_edt(~mask, return_distances=False, return_indices=True); return clamp(img[idx[0], idx[1]], 0, 1)

def build(m, draft=False):
    """Mesh + bake everything into out/<key>/. Returns the built data used by preview()."""
    t = time.time(); d = os.path.join(OUT, m.key); os.makedirs(d, exist_ok=True); B = dict(mesh={}, uv={}, nrm={}, tex={})
    for n, s in m.segs.items():
        s.lohi = s.bounds(); B['mesh'][n] = polygonize(s, draft); B['nrm'][n] = corner_normals(s, *B['mesh'][n])
    pages = sorted({s.atlas for s in m.segs.values() if not s.glow}); body = [s for s in m.segs.values() if not s.glow]; N = m.atlas // (2 if draft else 1)
    from PIL import Image
    for a in pages:
        names = [n for n, s in m.segs.items() if not s.glow and s.atlas == a]; ms = [B['mesh'][n] for n in names]
        for n, u in zip(names, unwrap(ms, 4 / N)): B['uv'][n] = u
        for vname, over in {'': {}, **({} if draft else m.variants)}.items():
            img = bake(m, names, ms, [B['uv'][n] for n in names], N, {**m.pal, **over}, body); B['tex'][vname, a] = img
            Image.fromarray((img[::-1] * 255 + .5).astype(np.uint8)).save(os.path.join(d, 'tex%s%s.png' % (a, '_' + vname if vname else '')))
    import pickle; B['meta'] = {n: dict(parent=s.parent, pivot=s.pivot, glow=s.glow, atlas=s.atlas) for n, s in m.segs.items()}
    pickle.dump(B, open(os.path.join(d, 'build.pkl'), 'wb')); m.built = B
    tri = {n: len(x[1]) for n, x in B['mesh'].items()}; hi = max(x[0][:, 1].max() for x in B['mesh'].values()); lo = min(x[0][:, 1].min() for x in B['mesh'].values())
    print('%s: %d parts, %d tris, y %.2f..%.2f (height %.1f), %.0fs' % (m.key, len(tri), sum(tri.values()), lo, hi, m.height, time.time() - t)); print('  ', tri)
    export_clips(m, d); return B

def export_clips(m, d):
    cl = {n: dict(dur=c['dur'], loop=c['loop'], events=c['events'], tracks={b: [[round(t, 3), e, [round(float(x), 2) for x in v]] for t, e, v in ks] for b, ks in m.tracks(n).items()}) for n, c in m.clips.items()}
    json.dump(dict(key=m.key, height=m.height, segs=[dict(name=n, parent=s.parent, pivot=[round(float(x), 4) for x in s.pivot], glow=s.glow, atlas=s.atlas) for n, s in m.segs.items()],
        clips=cl, variants=sorted(m.variants)), open(os.path.join(d, 'rig.json'), 'w'))

def load(m):
    """Reuse the last build (for animation work without rebuilding)."""
    import pickle; m.built = pickle.load(open(os.path.join(OUT, m.key, 'build.pkl'), 'rb')); export_clips(m, os.path.join(OUT, m.key)); return m.built

# --- preview renderer ---------------------------------------------------------------------------
@nb.njit(cache=True, fastmath=True)
def _raster(S, Z, UV, NR, tex, flat, use, img, zb, nb_, H, W):
    N = tex.shape[0]
    for t in range(len(S)):
        x0, y0, x1, y1, x2, y2 = S[t, 0, 0], S[t, 0, 1], S[t, 1, 0], S[t, 1, 1], S[t, 2, 0], S[t, 2, 1]; D = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(D) < 1e-9: continue
        for y in range(max(0, int(min(y0, y1, y2))), min(H, int(max(y0, y1, y2)) + 2)):
            for x in range(max(0, int(min(x0, x1, x2))), min(W, int(max(x0, x1, x2)) + 2)):
                a = ((y1 - y2) * (x - x2) + (x2 - x1) * (y - y2)) / D; b = ((y2 - y0) * (x - x2) + (x0 - x2) * (y - y2)) / D; c = 1 - a - b
                if a < 0 or b < 0 or c < 0: continue
                z = a * Z[t, 0] + b * Z[t, 1] + c * Z[t, 2]
                if z >= zb[y, x]: continue
                zb[y, x] = z
                for k in range(3): nb_[y, x, k] = a * NR[t, 0, k] + b * NR[t, 1, k] + c * NR[t, 2, k]
                if use:
                    u = min(N - 1, max(0, int((a * UV[t, 0, 0] + b * UV[t, 1, 0] + c * UV[t, 2, 0]) * N))); v = min(N - 1, max(0, int((a * UV[t, 0, 1] + b * UV[t, 1, 1] + c * UV[t, 2, 1]) * N)))
                    for k in range(3): img[y, x, k] = tex[v, u, k]
                    img[y, x, 3] = 0
                else:
                    for k in range(3): img[y, x, k] = flat[k]
                    img[y, x, 3] = 1

def shot(m, pose=None, yaw=30, pitch=8, size=(420, 520), variant='', zoom=1., center=None, bg=(.62, .66, .72), ss=2, items=None):
    """Render one view -> uint8 image. yaw 0 looks at the face, 90 at its right side... Lighting is close to Roblox."""
    B = m.built; W, H = size[0] * ss, size[1] * ss; img = np.zeros((H, W, 4), F); img[..., :3] = bg; zb = np.full((H, W), 1e9, F); nr = np.zeros((H, W, 3), F)
    Rc = (rotm((pitch, 0, 0)) @ rotm((0, 180 - yaw, 0))).astype(F); c = v3(center or (0, m.height * .5, 0)); sc = H / (m.height * 1.25) * zoom; Wd = m.world(pose or {})
    g = m.height * 1.2; gv = v3([(-g, 0, -g), (g, 0, -g), (g, 0, g), (-g, 0, g)]); draw = [(gv, np.array([[0, 2, 1], [0, 3, 2]]), None, np.tile(v3((0, 1, 0)), (2, 3, 1)), None, (.45, .47, .5), v3(np.eye(3)), v3((0, 0, 0)))]
    for n, (v, f) in B['mesh'].items():
        s = m.segs[n]; R, T = Wd[n]; draw.append((v, f, B['uv'].get(n), B['nrm'][n], B['tex'].get((variant, s.atlas), B['tex'].get(('', s.atlas))) if not s.glow else None, rgb(s.glow) if s.glow else None, v3(R), v3(T)))
    dist = m.height * 4
    for v, f, uv, nm, tex, flat, R, T in draw:
        w = (v @ R.T + T - c) @ Rc.T; zz = dist - w[:, 2]; k = dist / np.maximum(zz, .1); S = np.stack([W / 2 + w[:, 0] * sc * k, H / 2 - w[:, 1] * sc * k], 1)
        _raster(S[f].astype(np.float64), zz[f].astype(np.float64), (uv if uv is not None else np.zeros((len(f), 3, 2), F)).astype(np.float64), (nm @ R.T).astype(np.float64), (tex if tex is not None else np.zeros((1, 1, 3), F)).astype(F), v3(flat if flat is not None else (0, 0, 0)), tex is not None, img, zb, nr, H, W)
    nn = nr / np.maximum(_len(nr), 1e-6)[..., None]; L = v3(rotm((0, 180 - yaw, 0)).T @ v3((-.45, .75, .5))); L /= np.linalg.norm(L); hit = zb < 1e8
    lam = clamp(nn @ L, 0, 1); view = v3(Rc.T @ v3((0, 0, 1))); rim = (1 - clamp(nn @ view, 0, 1)) ** 3; li = (.50 + .62 * lam)[..., None] * v3((1.0, .98, .95)) + (.16 * rim)[..., None]
    out = np.where((hit & (img[..., 3] < .5))[..., None], img[..., :3] * li, img[..., :3]); out = clamp(out, 0, 1).reshape(H // ss, ss, W // ss, ss, 3).mean((1, 3)); return (out * 255).astype(np.uint8)

def sheet(m, path=None, yaws=(25, 90, 180, -35), pose=None, size=(420, 520), **kw):
    """Turnaround picture -> preview/<key>.png"""
    from PIL import Image
    p = path or os.path.join(PREV, m.key + '.png'); os.makedirs(os.path.dirname(p), exist_ok=True); Image.fromarray(np.hstack([shot(m, pose, y, size=size, **kw) for y in yaws])).save(p); return p

def strip(m, clip, n=8, yaw=50, size=(230, 300), path=None, times=None, **kw):
    """Frames of one clip in a row -> preview/<key>_<clip>.png. Times are printed."""
    from PIL import Image
    d = m.clips[clip]['dur']; ts = times or [d * i / (n if m.clips[clip]['loop'] else n - 1) for i in range(n)]
    p = path or os.path.join(PREV, '%s_%s.png' % (m.key, clip)); Image.fromarray(np.hstack([shot(m, m.pose(clip, t), yaw, size=size, **kw) for t in ts])).save(p); print(clip, [round(t, 2) for t in ts], p); return p

def main(m):
    """python walker.py [draft|build|anim] [clip ...]"""
    a = sys.argv[1] if len(sys.argv) > 1 else 'draft'
    if a == 'anim': load(m)
    else: build(m, a == 'draft')
    if a != 'anim': print(sheet(m))
    for c in sys.argv[2:]: strip(m, c)
