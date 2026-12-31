"""Helpers shared by the two city bosses (plague.py, titan.py): cloth and polar shapes, and baked secondary motion.
clip(): author sparse keys, then leg/arm IK ('@Foot' targets), world-space aims and spring-hung parts are baked to
ordinary per-segment linear keys, so the game needs nothing new."""
from kit import *
from scipy.spatial.transform import Rotation as Ro, Slerp

# --- shapes ------------------------------------------------------------------------------------
def _h(k, s=0): return np.modf(np.abs(np.sin(k * 12.9898 + s * 78.233) * 43758.5453))[0]
def polar(sh, n, start=0., sx=1., sz=1., jitter=0., seed=0, half=360.):
    """n copies of sh (modelled at the front, -Z) round the Y axis, elliptic if sx/sz differ. Cheap."""
    sec = 2 * math.pi / n; R = float(max(np.abs(sh.lo[[0, 2]]).max(), np.abs(sh.hi[[0, 2]]).max())) * 1.1
    def f(P):
        x, z = P[:, 0] / sx, P[:, 2] / sz; a = np.arctan2(x, -z) - math.radians(start); k0 = np.floor(a / sec); d = None
        for o in (0, 1):
            k = np.mod(k0 + o, n); b = (k0 + o) * sec + math.radians(start); c, s = np.cos(b), np.sin(b)
            q = np.stack([x * c + z * s, P[:, 1] + jitter * (_h(k, seed) - .5), -x * s + z * c], 1).astype(F); e = sh.f(q) * min(sx, sz, 1)
            if half < 360: e = np.where(np.abs((np.degrees(b) + 180) % 360 - 180) <= half, e, 9.)
            d = e if d is None else np.minimum(d, e)
        return d.astype(F)
    return Shape(f, (-R * sx, sh.lo[1] - jitter, -R * sz), (R * sx, sh.hi[1] + jitter, R * sz))
def coat(a0, half, ytop, ybot, R0, R1, th=.17, folds=9, fold=.16, phase=0., teeth=11, jag=1., seed=0, sz=.86, pw=1.25, c=(0, 0), ragged=.06, taper=0.):
    """Piece of a flared, folded, torn cloth cone. a0/half: centre angle and half width in degrees, 0 = front, + = right."""
    A, Hf = math.radians(a0), math.radians(half); RM = max(R0, R1) + fold + th
    def g(P):
        x, z = P[:, 0] - c[0], (P[:, 2] - c[1]) / sz; a = np.arctan2(x, -z); da = np.mod(a - A + np.pi, 2 * np.pi) - np.pi
        u = clamp((ytop - P[:, 1]) / (ytop - ybot), 0, 1.15); R = R0 + (R1 - R0) * u ** pw + fold * u * np.cos(folds * a + phase); return np.sqrt(x * x + z * z), a, da, u, R
    def f(P):
        r, a, da, u, R = g(P); q = da * teeth; k = np.floor(q); tri = np.abs(q - k - .5) * 2; hem = ybot + jag * (tri * (.35 + .65 * _h(k, seed)) + .35 * _h(k, seed + 3) - .2)
        e = np.maximum(np.maximum((np.abs(da) - Hf * (1 - taper * u) - ragged * np.sin(P[:, 1] * 5.1 + seed)) * np.minimum(r, RM), (hem - P[:, 1]) * .6), P[:, 1] - ytop)
        return (smax(np.abs(r - R) - th / 2, e, .05) * .78).astype(F)
    s = Shape(f, (c[0] - RM, ybot - jag * .3, c[1] - RM * sz), (c[0] + RM, ytop, c[1] + RM * sz))
    # tight box for the wedge
    an = np.radians(np.linspace(a0 - half - 5, a0 + half + 5, 40)); X = np.r_[np.sin(an) * RM, np.sin(an) * min(R0, R1) * .85]; Z = -np.r_[np.cos(an) * RM, np.cos(an) * min(R0, R1) * .85] * sz
    s.lo[[0, 2]] = X.min() + c[0] - .1, Z.min() + c[1] - .1; s.hi[[0, 2]] = X.max() + c[0] + .1, Z.max() + c[1] + .1
    s.inner = lambda P: (lambda t: clamp((t[4] - t[0]) * 40, 0, 1))(g(P)); s.hem = lambda P, w=.25: clamp((g(P)[3] - 1 + w) * 6, 0, 1); return s

# --- motion ------------------------------------------------------------------------------------
def euler(R):
    x = math.asin(max(-1, min(1, -R[1, 2]))); y = math.atan2(R[0, 2], R[2, 2]); z = math.atan2(R[1, 0], R[1, 1]); return np.degrees([x, y, z])
def near(e, p):
    """Same rotation, angles closest to the previous frame."""
    best = None
    for c in (e, np.array([180 - e[0], e[1] + 180, e[2] + 180])):
        c = c + 360 * np.round((p - c) / 360)
        if best is None or np.abs(c - p).sum() < np.abs(best - p).sum(): best = c
    return best
def _n(v): return v / max(np.linalg.norm(v), 1e-9)
def _basis(d, pole):
    y = _n(d); x = _n(np.cross(y, pole)); return np.stack([x, y, np.cross(x, y)], 1)
def align(a, b):
    a, b = _n(a), _n(b); c = np.cross(a, b); s = np.linalg.norm(c); return np.eye(3) if s < 1e-8 else Ro.from_rotvec(c / s * math.atan2(s, a @ b)).as_matrix()
def _mix(A, B, w): return A if w <= 0 else B if w >= 1 else Slerp([0, 1], Ro.from_matrix(np.stack([A, B])))(w).as_matrix()

class Motion:
    """limbs: {'@FootR': (upper, lower, end or None, tip point if no end, pole)}; target key = (x, y, z, rx, ry, weight), offsets from the rest point.
    aims: {'@Staff': 'Staff'} world orientation (rx, ry, rz, 0, 0, weight). springs: {seg: (tip vector, Hz, damping, gravity 0..1, max angle)}."""
    FPS = 60
    def __init__(s, m, limbs=None, aims=None, springs=None, held=None):
        """held: {seg: (limb target, pre-rotation)}: a prop that is parented to the body but follows the grip point of that limb."""
        s.held = held or {}; cache = {}; raw = m.tracks
        m.tracks = lambda c: cache[c] if c in cache else cache.setdefault(c, raw(c))
        s.m, s.limbs, s.aims, s.springs, s.ref = m, limbs or {}, aims or {}, springs or {}, None
    def clip(s, name, dur, keys, loop=False, events=None, free=(False, False)):
        m = s.m; tr = {}
        for t, e, p in sorted(keys, key=lambda k: k[0]):
            for b, v in p.items():
                assert b in m.segs or b[0] == '@', (name, b); v = tuple(v) + (0,) * (6 - len(v)); tr.setdefault(b, []).append((t, e, np.array(v, float)))
        n = max(2, round(dur * s.FPS)); ts = [dur * i / n for i in range(n + 1)]; P = []; prev = {}; s.want = getattr(s, 'want', {}); s.want[name] = {}
        for t in ts:
            pose = {b: sample(k, t, dur, loop).copy() for b, k in tr.items() if b[0] != '@'}
            for tg, (up, lo, end, tip, pole) in s.limbs.items():
                if tg not in tr: continue
                v = sample(tr[tg], t, dur, loop); w = v[5]
                if w <= 0: continue
                W = m.world(pose); seg = m.segs; PR, PT = W[seg[up].parent]; hip = seg[up].pivot.astype(float); kn = seg[lo].pivot.astype(float); an = (seg[end].pivot if end else v3(tip)).astype(float)
                ho = PR @ hip + PT + PR @ pose.get(up, np.zeros(6))[3:]; tar = an + v[:3]; a, b = np.linalg.norm(kn - hip), np.linalg.norm(an - kn); D = tar - ho; L = min(max(np.linalg.norm(D), abs(a - b) + .05), a + b - .01); D = _n(D)
                yw = rotm((0, v[4], 0)).astype(float); pl = yw @ np.array(pole, float); pp = _n(pl - D * (pl @ D)); ca = (a * a + L * L - b * b) / (2 * a * L); K = ho + D * a * ca + pp * a * math.sqrt(max(0, 1 - ca * ca)); T = ho + D * L
                pr = np.array(pole, float); Ru = _basis(K - ho, pl) @ _basis(kn - hip, pr).T; Rl = _basis(T - K, pl) @ _basis(an - kn, pr).T
                Ru = _mix(W[up][0], Ru, w); Rl = _mix(W[lo][0], Rl, w); s._set(pose, up, PR.T @ Ru, prev); s._set(pose, lo, Ru.T @ Rl, prev)
                if end: s._set(pose, end, Rl.T @ _mix(W[end][0], rotm((v[3], v[4], 0)).astype(float), w), prev)
            for tg, sg in s.aims.items():
                if tg not in tr: continue
                v = sample(tr[tg], t, dur, loop); W = m.world(pose); PR, PT = W[m.segs[sg].parent]; G = rotm(v[:3]).astype(float)
                if sg in s.held:
                    lb, pre = s.held[sg]; lo, tip = s.limbs[lb][1], np.array(s.limbs[lb][3], float); G = G @ rotm(pre).astype(float); g = W[lo][0] @ tip + W[lo][1]
                    pose[sg] = np.r_[0, 0, 0, PR.T @ (g - PT) - m.segs[sg].pivot]
                s._set(pose, sg, PR.T @ _mix(W[sg][0], G, 1 if sg in s.held else v[5]), prev)
            P.append(pose)
        baked = {b for tg in tr if tg in s.limbs for b in s.limbs[tg][:3] if b} | {s.aims[tg] for tg in tr if tg in s.aims}
        # springs, parents first (dict order)
        for sg, (vec, hz, damp, grav, lim, *fl) in s.springs.items():
            S = m.segs[sg]; vec = np.array(vec, float); ln = np.linalg.norm(vec); x = vel = None; dt = dur / n; sub = max(2, round(160 * dt)); om = 2 * math.pi * hz; tw = []; base = []
            for pose in P:
                PR, PT = m.world(pose)[S.parent]; a = pose.get(sg, np.zeros(6)); piv = PR @ (S.pivot + a[3:]) + PT; d = PR @ rotm(a[:3]).astype(float) @ vec; tw.append((PR, piv, d, a))
            idx = list(range(n)) * 3 + list(range(n + 1)) if loop else list(range(n + 1)); res = [None] * (n + 1)
            pv = None
            for j, i in enumerate(idx):
                PR, piv, d, a = tw[i]; goal = piv + _n(d * (1 - grav) + np.array([0, -ln, 0]) * grav) * ln
                if x is None: x, vel = goal.copy(), np.zeros(3)
                elif np.linalg.norm(goal - pg) > ln * 1.2: x += goal - pg
                h = dt / sub
                for q in range(sub):
                    g = pg + (goal - pg) * (q + 1) / sub if j else goal
                    vel += (om * om * (g - x) - 2 * damp * om * vel) * h; x = x + vel * h
                pg = goal; u = _n(x - piv); dd = _n(d); ang = math.degrees(math.acos(max(-1, min(1, u @ dd))))
                if ang > lim: u = _n(_mix(np.eye(3), align(dd, u), lim / ang) @ dd)
                if fl and piv[1] > -1 and piv[1] + u[1] * ln < fl[0]:                    # lies on the ground instead of sinking in
                    y = max(-1, min(1, (fl[0] - piv[1]) / ln)); q = np.array((u[0], 0, u[2])); q = _n(q if np.linalg.norm(q) > .05 else np.array((.4, 0, -1.))); u = q * math.sqrt(1 - y * y); u[1] = y; x = piv + u * ln; vel *= .9
                res[i] = PR.T @ align(dd, u) @ PR @ rotm(a[:3]).astype(float)
            for i, pose in enumerate(P): s._set(pose, sg, res[i], prev, first=i == 0)
            baked.add(sg)
        if s.ref is None: s.ref = {b: v.copy() for b, v in P[0].items()}
        elif not loop:
            for i, t in enumerate(ts):
                for go, w in ((not free[0], 1 - t / .15), (not free[1], 1 - (dur - t) / .3)):
                    if go and w > 0:
                        w = w * w * (3 - 2 * w)
                        for b in baked: r = s.ref.get(b, np.zeros(6)); P[i][b] = P[i][b] + (np.r_[near(r[:3], P[i][b][:3]), r[3:]] - P[i][b]) * w
        if loop:
            for b in baked: P[-1][b] = P[0][b].copy()
        out = [k for k in ((t, e, {b: v for b, v in p.items() if b[0] != '@' and b not in baked}) for t, e, p in keys) if k[2]]
        fr = {}
        for b in baked:
            A = np.array([p.get(b, np.zeros(6)) for p in P]); keep = s._rdp(np.array(ts), A)
            for i in keep: fr.setdefault(i, {})[b] = tuple(np.round(A[i], 3))
        out += [(ts[i], 'linear', p) for i, p in sorted(fr.items())]; m.clip(name, dur, sorted(out, key=lambda k: k[0]), loop, events)
    def _set(s, pose, b, R, prev, first=False):
        o = pose.get(b, np.zeros(6)); e = near(euler(R), np.zeros(3) if first or b not in prev else prev[b]); prev[b] = e; pose[b] = np.r_[e, o[3:]]
    def _rdp(s, t, A, tol=.35):
        W = np.array([1, 1, 1, 25, 25, 25.]); keep = {0, len(t) - 1}; st = [(0, len(t) - 1)]
        while st:
            i, j = st.pop()
            if j - i < 2: continue
            u = ((t[i + 1:j] - t[i]) / (t[j] - t[i]))[:, None]; e = (np.abs(A[i] + (A[j] - A[i]) * u - A[i + 1:j]) * W).max(1); k = int(e.argmax())
            if e[k] > tol: k += i + 1; keep.add(k); st += [(i, k), (k, j)]
        return sorted(keep)
def low(m, clip, n=60):
    """Lowest point per frame, to check that nothing sinks: prints (time, seg, y)."""
    d = m.clips[clip]['dur']; out = []
    for i in range(n + 1):
        W = m.world(m.pose(clip, d * i / n)); y, b = min(((v @ W[k][0].T + W[k][1])[:, 1].min(), k) for k, (v, f) in m.built['mesh'].items()); out.append((round(d * i / n, 2), b, round(float(y), 2)))
    return out
def xf(seg, s=(1, 1, 1), about=(0, 0, 0), t=(0, 0, 0)):
    """Scale a finished segment about a point, then move it (shapes, paint and pivot)."""
    s = v3((s,) * 3 if np.isscalar(s) else s); c = v3(about); t = v3(t); ms = float(s.min()); inv = lambda P: ((P - c - t) / s + c).astype(F)
    def sh(o): return Shape(lambda P: o.f(inv(P)) * ms, (o.lo - c) * s + c + t, (o.hi - c) * s + c + t)
    seg.ops = [(k, sh(o), a, r * ms, x) for k, o, a, r, x in seg.ops]
    seg.paints = [((sh(a) if isinstance(a, Shape) else (lambda P, a=a: a(inv(P)))), b, d, e) for a, b, d, e in seg.paints]; seg.pivot = (seg.pivot - c) * s + c + t
def look(m, name, views, size=(420, 520)):
    """views: list of dict(pose, yaw, pitch, zoom, center) side by side -> preview/<name>.png"""
    from PIL import Image
    p = os.path.join(PREV, name + '.png'); Image.fromarray(np.hstack([shot(m, size=size, **v) for v in views])).save(p); return p
def shake(t0, t1, base, amp, step=.05, seed=1, fade=.5):
    """Keys that tremble round a pose. amp: {seg: (rx, ry, rz[, px, py, pz])}; fade: strength left at the end."""
    r = np.random.RandomState(seed); n = round((t1 - t0) / step); out = []
    for i in range(1, n + 1):
        k = (1 - (1 - fade) * i / n) * (-1) ** i; q = {}
        for b, a in amp.items():
            v = np.array(tuple(base[b]) + (0,) * (6 - len(base[b])), float); v[:len(a)] += np.array(a) * k * r.uniform(.5, 1, len(a)); q[b] = tuple(v)
        out.append((t0 + (t1 - t0) * i / n, 'smooth', q))
    return out
def grid(m, clip, times, cols=6, yaw=20, size=(330, 330), path=None, **kw):
    """Big frames in rows -> preview/<key>_<clip>.png"""
    from PIL import Image
    f = [shot(m, m.pose(clip, t), yaw, size=size, **kw) for t in times]; f += [np.zeros_like(f[0])] * (-len(f) % cols)
    p = path or os.path.join(PREV, '%s_%s.png' % (m.key, clip)); Image.fromarray(np.vstack([np.hstack(f[i:i + cols]) for i in range(0, len(f), cols)])).save(p); return p
def montage(m, clips, n=7, yaw=45, size=(230, 250), path=None, **kw):
    """One row per clip, one picture."""
    from PIL import Image
    rows = [np.hstack([shot(m, m.pose(c, m.clips[c]['dur'] * i / (n - 1)), yaw, size=size, **kw) for i in range(n)]) for c in clips]; p = path or os.path.join(PREV, m.key + '_clips.png'); Image.fromarray(np.vstack(rows)).save(p); return p
def audit(m):
    """Lowest point after the start of every clip."""
    for c in m.clips: L = low(m, c, 24); q = min(L, key=lambda x: x[2]); print('  %-7s lowest %s, first/last %s %s' % (c, q, L[0][2], L[-1][2]))

def slab(c, size, rot=(0, 0, 0), seed=0, chip=.5, r=.12, rough=.12, n=4):
    """Broken concrete or road slab: box with chipped corners and rough faces."""
    R = np.random.RandomState(seed); c = v3(c); h = v3(size) / 2; b = box(c, size, r).displace(noise(1.1, 2, seed), rough); cr = R.permutation(8)[:n]
    for i in cr:
        s = v3([1 if i >> k & 1 else -1 for k in range(3)]); nn = s * v3(R.uniform(.35, 1, 3)); nn /= np.linalg.norm(nn); d0 = float((c + s * h) @ nn) - chip * R.uniform(.5, 1.3) * float(min(h)) ** .5; b = b.cut(Shape(lambda P, nn=nn, d0=d0: d0 - P @ nn, b.lo, b.hi), .04)
    return b.rot(*rot, about=c)
def onto(d, pts, axis=2, start=-9., out=.0):
    """Project points along an axis onto the surface of d (for glowing cracks)."""
    P = v3(pts).copy(); s = -1. if start > 0 else 1.; P[:, axis] = start
    for _ in range(90): P[:, axis] += s * np.maximum(np.minimum(d(P), .5) * .7, .004) * (d(P) > .004)
    P[:, axis] -= s * out; return [tuple(x) for x in P.tolist()]
