"""Helpers shared by icewitch.py and iceking.py: ice crystals, folded cloth, and a clip baker with
IK (planted feet, hands on a weapon), world-aligned props and simulated cloth. Clips are sampled, solved, thinned out
to linear keys and passed to Monster.clip, so the output format is the normal one."""
from kit import *
from sdf import _len, F

# --- shapes -----------------------------------------------------------------------------------
def shard(a, b, r, sides=6, belly=.3, foot=.55, tip=.0, flat=1., turn=0.):
    """Faceted ice crystal from base a to tip b, widest (r) at `belly` of its length."""
    a, b = v3(a), v3(b); L = float(_len(b - a)); u = (b - a) / L
    h = v3((1, 0, 0)) if abs(u[0]) < .8 else v3((0, 0, 1)); e1 = np.cross(u, h); e1 /= np.linalg.norm(e1); e2 = np.cross(u, e1)
    an = np.radians(np.arange(sides) * 360 / sides + turn); s1 = r * (1 - tip) / (L * (1 - belly)); s2 = r * (1 - foot) / (L * belly)
    n1, n2 = 1 / math.sqrt(1 + s1 * s1), 1 / math.sqrt(1 + s2 * s2)
    def f(P):
        q = P - a; y = q @ u; x, z = (q @ e1) / flat, q @ e2; p = np.max([x * math.cos(t) + z * math.sin(t) for t in an], 0)
        return (np.max([(p - r + s1 * (y - belly * L)) * n1, (p - r + s2 * (belly * L - y)) * n2, -y, y - L], 0) * min(1, flat)).astype(F)
    m = r * max(1, flat) * 1.16; return Shape(f, np.minimum(a, b) - m, np.maximum(a, b) + m)

def tri(x): return np.abs((x % 1.) * 2 - 1)          # 0..1 triangle wave
class Cloth:
    """Body-of-revolution cloth with folds. ys/rs: radius profile; th = 0 is the front (-Z), 90 the right side (+X)."""
    def __init__(c, ys, rs, zs=1., n=9, amp=(0, .2), seed=0, cz=0.):
        c.ys, c.rs, c.zs, c.n, c.amp, c.seed, c.cz = ys, rs, zs, n, amp, seed, cz
    def polar(c, P):
        x, z = P[:, 0], (P[:, 2] - c.cz) / c.zs; return np.degrees(np.arctan2(x, -z)), np.sqrt(x * x + z * z)
    def R(c, th, y):
        k = clamp((c.ys[-1] - y) / (c.ys[-1] - c.ys[0]), 0, 1); a = np.radians(th)
        w = np.cos(c.n * a + 1.1 * np.sin(2 * a + c.seed) + c.seed)
        return np.interp(y, c.ys, c.rs) + (c.amp[0] + (c.amp[1] - c.amp[0]) * k) * (w - .35 * np.cos(2 * c.n * a + c.seed * 2))
    def hem(c, th, y0, jag, teeth): return y0 + jag * (tri(th * teeth / 360 + .13 * c.seed) + .45 * tri(th * teeth * 2.37 / 360 + .4))
    def solid(c, y0, jag=0, teeth=9):
        def f(P):
            th, r = c.polar(P); d = (r - c.R(th, P[:, 1])) * .72 * min(1, c.zs); return smax(smax(d, c.hem(th, y0, jag, teeth) - P[:, 1], .05), P[:, 1] - c.ys[-1], .05).astype(F)
        m = max(c.rs) + abs(c.amp[1]) * 1.5; return Shape(f, (-m, y0, c.cz - m * c.zs), (m, c.ys[-1], c.cz + m * c.zs))
    def edge(c, th0, hw, y0, jag, teeth, spike=0):
        """distance (studs, + inside) to the panel's outline. hw: [(y, half angle)...]; spike: lower in the middle."""
        hy, hv = zip(*sorted(hw))
        def g(P):
            th, r = c.polar(P); t = (th - th0 + 180) % 360 - 180; y = P[:, 1]; w = np.interp(y, hy, hv)
            return np.minimum((w - np.abs(t)) * r * .01745, (y - c.hem(th, y0, jag, teeth) - spike * clamp(np.abs(t) / np.maximum(w, 1), 0, 1) ** 1.5) * .8)
        return g
    def panel(c, th0, hw, y0, off=.2, thick=.22, jag=.6, teeth=20, spike=0):
        g = c.edge(th0, hw, y0, jag, teeth, spike)
        def f(P):
            th, r = c.polar(P); d = (np.abs(r - c.R(th, P[:, 1]) - off) - thick / 2) * .72 * min(1, c.zs); return smax(smax(d, -g(P), .06), P[:, 1] - c.ys[-1], .06).astype(F)
        m = max(c.rs) + abs(c.amp[1]) * 1.5 + off + thick; mx = max(h for _, h in hw); a = np.radians(np.linspace(th0 - mx, th0 + mx, 25)); xs = np.r_[np.sin(a) * m, np.sin(a) * min(c.rs) * .5]; zz = np.r_[-np.cos(a) * m, -np.cos(a) * min(c.rs) * .5] * c.zs + c.cz
        return Shape(f, (xs.min() - .1, y0, zz.min() - .1), (xs.max() + .1, c.ys[-1], zz.max() + .1))

def band(g, a, b, soft=.04): return lambda P: clamp((g(P) - a) / soft + .5, 0, 1) * clamp((b - g(P)) / soft + .5, 0, 1)

# --- maths ------------------------------------------------------------------------------------
def euler(R):
    x = math.asin(max(-1, min(1, -R[1, 2])))
    if abs(R[1, 2]) > .99999: return np.degrees([x, math.atan2(-R[2, 0], R[0, 0]), 0.])
    return np.degrees([x, math.atan2(R[0, 2], R[2, 2]), math.atan2(R[1, 0], R[1, 1])])
def near(e, p):
    """Euler angles equal to e, closest to p."""
    best = None
    for c in (e, np.array([180 - e[0], e[1] + 180, e[2] + 180])):
        c = c + np.round((p - c) / 360) * 360; d = np.abs(c - p).sum()
        if best is None or d < best[0] - 1e-6: best = (d, c)
    return best[1]
def unit(a): return a / max(np.linalg.norm(a), 1e-9)
def frame(d, p):
    d = unit(d); p = unit(p - d * (p @ d)); return np.stack([d, p, np.cross(d, p)], 1)
def minrot(a, b):
    a, b = unit(a), unit(b); v = np.cross(a, b); c = a @ b
    if c < -.999: return np.eye(3)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / (1 + c)
R3 = lambda e: rotm(e).astype(float)

class Solver:
    """Access to one frame: s.pose (seg -> 6), s.aux ('@name' tracks), s.t."""
    def __init__(s, m, pose, aux, t): s.m, s.pose, s.aux, s.t = m, pose, aux, t
    def W(s): return s.m.world(s.pose)
    def at(s, seg, p): R, T = s.W()[seg]; return R @ np.asarray(p, float) + T
    def turn(s, seg, Rw):
        """Give seg the world rotation Rw (matrix), keeping its joint."""
        P = s.m.segs[seg].parent; e = euler(s.W()[P][0].T @ Rw); v = s.pose[seg].copy(); v[:3] = e; s.pose[seg] = v
    def reach(s, up, low, end, target, pole, rest=(0, 0, -1)):
        """Two-bone IK: point `end` (rest pose, on low) goes to world `target`; the joint bends towards `pole` (world)."""
        m = s.m; W = s.W(); R, T = W[m.segs[up].parent]; a0, b0, e0 = (np.asarray(x, float) for x in (m.segs[up].pivot, m.segs[low].pivot, end))
        H = R @ (a0 + s.pose[up][3:6]) + T; l1, l2 = np.linalg.norm(b0 - a0), np.linalg.norm(e0 - b0); D = np.asarray(target, float) - H
        L = min(max(np.linalg.norm(D), abs(l1 - l2) + .05), (l1 + l2) * .9985); d = unit(D); pole = np.asarray(pole, float); q = unit(pole - d * (pole @ d))
        c = (l1 * l1 + L * L - l2 * l2) / (2 * l1 * L); K = H + d * l1 * c + q * l1 * math.sqrt(max(0, 1 - c * c)); E = H + d * L; rest = np.asarray(rest, float)
        s.turn(up, frame(K - H, q) @ frame(b0 - a0, rest).T); s.turn(low, frame(E - K, q) @ frame(e0 - b0, rest).T); return np.linalg.norm(D) - L

class Baker:
    """dyn: [dict(seg, tip, k (stiffness), g (gravity), c (damping), lim=(rx0, rx1, rz limit, ry limit))] simulated in this order."""
    def __init__(b, m, base, solve=None, dyn=(), fps=30): b.m, b.base, b.solve, b.dyn, b.fps, b.idle = m, base, solve or (lambda s: None), list(dyn), fps, None
    def clip(b, name, dur, keys, loop=False, events=None, hold=False, tol=.35):
        m = b.m; tr = {}
        for t, e, p in sorted(keys, key=lambda k: k[0]):
            for n, v in p.items(): assert n[0] == '@' or n in m.segs, (name, n); tr.setdefault(n, []).append((t, e, np.array(tuple(v) + (0,) * (6 - len(v)), float)))
        ts = np.arange(int(round(dur * b.fps)) + 1) / b.fps; ts = np.r_[ts[ts < dur - 1e-3], dur]
        ex = [t for t, _, _ in keys if np.abs(ts - t).min() > .008]; ts = np.unique(np.round(np.r_[ts, ex], 4)); n = len(ts); fr = []; prev = None
        for t in ts:
            aux = {}; pose = {k: np.array(tuple(v) + (0,) * (6 - len(v)), float) for k, v in b.base.items() if k[0] != '@'}
            for k in m.segs: pose.setdefault(k, np.zeros(6))
            for k, v in b.base.items():
                if k[0] == '@': aux[k] = np.array(tuple(v) + (0,) * (6 - len(v)), float)
            for k, ks in tr.items(): (aux if k[0] == '@' else pose)[k] = np.array(sample(ks, t, dur, loop), float)
            S = Solver(m, pose, aux, t); S.dur, S.loop, S.name = dur, loop, name; b.solve(S); fr.append((pose, aux))
        b.sim(ts, fr, loop)
        if not loop and b.idle:
            for d in b.dyn:
                k = d['seg']
                for i, t in enumerate(ts):
                    w = max(1 - t / .15, 0 if hold else 1 - (dur - t) / .4, 0); w = w * w * (3 - 2 * w); fr[i][0][k] = fr[i][0][k] * (1 - w) + b.idle[k] * w
        out = {}
        for k in m.segs:
            a = np.array([f[0][k] for f in fr])
            if k in tr and not any(k == q for q in b.touched): pass
            for i in range(1, n):
                if np.abs(a[i, :3] - a[i - 1, :3]).max() > 100 and k not in b.spin: a[i, :3] = near(a[i, :3], a[i - 1, :3])
                elif k in b.touched: a[i, :3] = near(a[i, :3], a[i - 1, :3])
            out[k] = b.thin(ts, a, tol if m.segs[k].parent else .12)
        if name == 'idle': b.idle = {k: np.array(v) for k, v in fr[0][0].items()}
        ref = b.idle
        if not loop and ref:
            for w, f in (('start', fr[0]),) + ((() if hold else (('end', fr[-1]),))):
                bad = {k: np.round(np.abs(R3(f[0][k][:3]) - R3(ref[k][:3])).max() + np.abs(f[0][k][3:] - ref[k][3:]).max(), 2) for k in m.segs}; bad = {k: float(v) for k, v in bad.items() if v > .06}
                if bad: print('  !', name, w, 'differs from idle:', bad)
        ks = [(float(t), 'linear', {k: tuple(float(x) for x in v)}) for k, l in out.items() for t, v in l]; m.clip(name, dur, ks, loop, events)
    touched, spin = (), ()
    def thin(b, ts, a, tol):
        scale = np.array([1, 1, 1, 12, 12, 12.]); keep = {0, len(ts) - 1}; st = [(0, len(ts) - 1)]
        while st:
            i, j = st.pop()
            if j - i < 2: continue
            x = ((ts[i + 1:j] - ts[i]) / (ts[j] - ts[i]))[:, None]; e = (np.abs(a[i] + (a[j] - a[i]) * x - a[i + 1:j]) * scale).max(1); k = int(e.argmax())
            if e[k] > tol: keep.add(i + 1 + k); st += [(i, i + 1 + k), (i + 1 + k, j)]
        r = sorted(keep)
        if len(r) == 2 and np.abs(a[r[0]] - a[r[1]]).max() < 1e-6: r = r[:1]
        return [(ts[i], a[i]) for i in r]
    def sim(b, ts, fr, loop):
        m = b.m; n = len(ts)
        for d in b.dyn:
            k = d['seg']; s = m.segs[k]; pv = s.pivot.astype(float); tip = np.asarray(d['tip'], float); L = np.linalg.norm(tip - pv); x = v = None; prev = None
            order = list(range(n)); order = (order[:-1] * 3 + order) if loop else [0] * 25 + order
            for q, i in enumerate(order):
                pose, aux = fr[i]; base = pose.get('_' + k)
                if base is None: base = pose['_' + k] = pose[k].copy()
                sub = {}; c = s.parent; chain = []
                while c: chain.append(c); c = m.segs[c].parent
                R, T = np.eye(3), np.zeros(3)
                for c in chain[::-1]:
                    pc = m.segs[c].pivot.astype(float); r = R3(pose[c][:3]); T = R @ (pc + pose[c][3:6] - r @ pc) + T; R = R @ r
                J = R @ (pv + base[3:6]) + T; Rb = R @ R3(base[:3]); tgt = J + Rb @ (tip - pv)
                if x is None: x, v = tgt.copy(), np.zeros(3)
                dt = 1 / b.fps if q == 0 or i == 0 else max(ts[i] - ts[i - 1], 1e-3)
                wind = aux.get('@Wind', np.zeros(6))[:3] * d.get('wind', 1); h = dt / 4; xo = x.copy(); J0 = prev if prev is not None and not (not loop and q <= 25) else J
                for u in range(4):
                    Ju = J0 + (J - J0) * (u + 1) / 4; acc = d.get('k', 30) * (Ju + tgt - J - x) + np.array([0, -d.get('g', 25), 0]) + wind - d.get('c', 5) * v
                    v = v + acc * h; xn = x + v * h; xn = Ju + unit(xn - Ju) * L; v = (xn - x) / h; x = xn; sp = np.linalg.norm(v); v = v * min(1, 60 / max(sp, 1e-6))
                prev = J
                Rw = minrot(tgt - J, x - J) @ Rb; e = near(euler(R.T @ Rw), base[:3]); lo, hi, z, y = d.get('lim', (-60, 60, 40, 40)); z0, z1 = z if isinstance(z, tuple) else (-z, z); f = np.array([clamp(e[0], base[0] + lo, base[0] + hi), clamp(e[1], base[1] - y, base[1] + y), clamp(e[2], base[2] + z0, base[2] + z1)])
                if np.abs(f - e).max() > .5: x = J + R @ R3(f) @ (tip - pv)
                if q >= len(order) - n: d.setdefault('_o', {})[i] = np.r_[f, base[3:6]]
            for i in range(n): fr[i][0][k] = d['_o'][i]
            d['_o'] = {}
            if loop: fr[-1][0][k] = fr[0][0][k].copy()

def frames(m, clip, times, yaw=30, path=None, size=(260, 340), rows=1, **kw):
    """Chosen frames of a clip in rows -> preview/<key>_<clip>.png"""
    from PIL import Image
    im = [shot(m, m.pose(clip, t), yaw, size=size, **kw) for t in times]; c = math.ceil(len(im) / rows); im += [np.zeros_like(im[0])] * (c * rows - len(im))
    p = path or os.path.join(PREV, '%s_%s.png' % (m.key, clip)); Image.fromarray(np.vstack([np.hstack(im[i * c:i * c + c]) for i in range(rows)])).save(p); print(p); return p
def P6(d): return {k: np.array(tuple(v) + (0,) * (6 - len(v)), float) for k, v in d.items()}
