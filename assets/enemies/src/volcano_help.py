"""Helpers shared by the volcano bosses hellhound.py and reaper.py: fast shapes, rock, two-bone IK clips, checks."""
from kit import *
from kit import sample
from sdf import _len
import kit

def fast(sh, m=.35):
    """Skip a shape far from its box (speed only)."""
    lo, hi = sh.lo.copy(), sh.hi.copy()
    if (hi - lo).max() > 60: return sh
    def f(P):
        q = np.maximum(np.maximum(lo - P, P - hi), 0); b = _len(q); out = (b + .01).astype(F); near = b < m
        if near.any(): out[near] = sh.f(P[near])
        return out
    return Shape(f, lo, hi)
def boost(m):
    for s in m.segs.values(): s.ops = [(k, fast(sh, max(.35, r * 1.5)), c, r, x) for k, sh, c, r, x in s.ops]
def place(sh, s, piv): return (sh.scale(s) if s != 1 else sh).move(*piv)

def rock(c, size, seed=0, n=11, cutd=.80):
    """Faceted boulder."""
    r = np.random.RandomState(seed); c = v3(c); h = v3(size) / 2; N = r.normal(size=(n, 3)); N /= np.linalg.norm(N, axis=1)[:, None]
    D = [float(np.linalg.norm(h * a) * r.uniform(cutd - .08, cutd + .1)) for a in N]; e = egg(c, h * 1.1); N = N.astype(F)
    def f(P):
        d = e.f(P); q = P - c
        for a, b in zip(N, D): d = smax(d, q @ a - b, .03)
        return d
    return Shape(f, c - h * 1.1, c + h * 1.1)
def shard(a, b, w, seed=0, n=5, flat=1.):
    """Pointed crystal / horn-like rock from a to b, base radius w."""
    a, b = v3(a), v3(b); L = float(np.linalg.norm(b - a)); u = (b - a) / L; r = np.random.RandomState(seed)
    s = np.cross(u, (0, 0, 1) if abs(u[2]) < .9 else (1, 0, 0)); s /= np.linalg.norm(s); t = np.cross(u, s); A = np.arange(n) / n * 2 * np.pi + r.uniform(-.3, .3, n) + r.uniform(0, 6)
    al = math.atan2(w, L); N = np.array([(math.cos(x) * s + math.sin(x) * t) * math.cos(al) + u * math.sin(al) for x in A], F); W = r.uniform(.8, 1.1, n)
    def f(P):
        q = P - a; d = -(q @ u) - w * .5
        for m_, k in zip(N, W): d = smax(d, (q - b + a) @ m_ + (k - 1) * w * .35, .02)
        return d
    lo, hi = np.minimum(a - w * 1.5, b), np.maximum(a + w * 1.5, b); bx = box((lo + hi) / 2, hi - lo + .1, .01)
    return Shape(lambda P: np.maximum(f(P), bx.f(P)), lo - .05, hi + .05)
def flame(a, d, L, w, bend=.35, up=(0, 1, 0), n=5):
    """Flame-shaped spike: from a in direction d, tip curling towards up."""
    a, d, up = v3(a), v3(d), v3(up); d = d / np.linalg.norm(d); return curve([a, a + d * L * .38 - up * L * .06, a + d * L * .72 + up * L * bend * .35, a + d * L * .92 + up * L * bend], [w, w * .95, w * .5, .03], n)

# --- two-bone IK ---------------------------------------------------------------------------------
class Limb:
    """upper/lower segment names; joints at rest: h (hip), k (knee), a (end). The joint keeps bending the way the rest pose does.
    sole: rest points that must stay above the ground."""
    def __init__(s, up, lo, h, k, a, bend=1, sole=None):
        s.up, s.lo, s.h, s.k, s.a, s.bend, s.sole = up, lo, *(np.asarray(x, float) for x in (h, k, a)), bend, None if sole is None else np.asarray(sole, float)
        v1, v2 = s.k - s.h, s.a - s.k; s.bend = -1 if math.atan2(-v1[1] * v2[2] + v1[2] * v2[1], v1[1] * v2[1] + v1[2] * v2[2]) > 0 else 1     # keep the bend of the rest pose
    def solve(s, p):
        """p: target for the end in the parent's rest space -> (upper rx,ry,rz), (lower rx,0,0), error"""
        v1, v2 = s.k - s.h, s.a - s.k; d = np.asarray(p, float) - s.h; D = np.linalg.norm(d)
        # |v1 + Rx(t) v2|^2 = c0 + A cos t + B sin t
        A = 2 * (v1[1] * v2[1] + v1[2] * v2[2]); B = 2 * (-v1[1] * v2[2] + v1[2] * v2[1]); c0 = v1 @ v1 + v2 @ v2 + 2 * v1[0] * v2[0]
        R = math.hypot(A, B); ph = math.atan2(B, A); x = (D * D - c0) / R; err = 0
        cx = max(-.985, min(.9995, x)); t = ph + s.bend * math.acos(cx)
        t = (t + math.pi) % (2 * math.pi) - math.pi; w = v1 + rotm((math.degrees(t), 0, 0)).astype(float) @ v2
        d = d * np.linalg.norm(w) / max(D, 1e-6); err = abs(D - np.linalg.norm(w))
        r = math.hypot(w[0], w[1]); a0 = math.atan2(w[1], w[0]); ca = max(-1, min(1, d[0] / r)); cand = [math.acos(ca) - a0, -math.acos(ca) - a0]
        z = min(cand, key=lambda q: abs((q + math.pi) % (2 * math.pi) - math.pi)); z = (z + math.pi) % (2 * math.pi) - math.pi
        y1 = w[0] * math.sin(z) + w[1] * math.cos(z); rx = math.atan2(d[2], d[1]) - math.atan2(w[2], y1); rx = (rx + math.pi) % (2 * math.pi) - math.pi
        return (math.degrees(rx), 0., math.degrees(z)), (math.degrees(t), 0., 0.), err

def thin(ts, V, tol):
    """Drop samples that linear interpolation reproduces."""
    keep = [0, len(ts) - 1]
    def go(a, b):
        if b - a < 2: return
        w = ((np.array(ts[a + 1:b]) - ts[a]) / (ts[b] - ts[a]))[:, None]; e = np.abs(V[a + 1:b] - (V[a] * (1 - w) + V[b] * w)).max(1); i = int(e.argmax())
        if e[i] > tol: keep.append(a + 1 + i); go(a, a + 1 + i); go(a + 1 + i, b)
    go(0, len(ts) - 1); return sorted(keep)

def ik_clip(m, name, dur, keys, limbs, targets, loop=False, events=None, fps=30, tol=.5, space=None):
    """Like m.clip, but limbs = {id: Limb} follow targets = {id: [(t, ease, (x, y, z))] or function t -> (x, y, z)}.
    Targets are world points for the sole (y = height above the ground), or points of segment space[id]."""
    m.clip(name, dur, keys, loop, events); base = m.clips[name]; tr = m.tracks(name); space = space or {}
    ts = sorted({round(i / fps, 4) for i in range(int(dur * fps) + 1)} | {round(k[0], 4) for k in keys} | {dur}); rec = {i: [] for i in targets}; worst = 0, 0, ''
    for t in ts:
        W = m.world({b: sample(ks, t, dur, loop) for b, ks in tr.items()})
        for i, tg in targets.items():
            L = limbs[i]; par = m.segs[L.up].parent; R, T = W[par]; p = np.array(tg(t) if callable(tg) else sample([(a, e, np.array(v, float)) for a, e, v in tg], t, dur, loop), float)
            if i in space: sR, sT = W[space[i]]; p = sR @ p + sT
            want = p[1]; q = p.copy()
            for it in range(7 if L.sole is not None else 1):
                u, l, err = L.solve(R.T @ (q - T))
                if L.sole is None: break
                Ru = R @ rotm(u).astype(float); Rl = Ru @ rotm(l).astype(float); hw = R @ L.h + T; kw = hw + Ru @ (L.k - L.h); low = min((kw + Rl @ (s - L.k))[1] for s in L.sole)
                if abs(want - low) < .01: break
                q[1] += want - low
            if err > worst[0]: worst = err, t, i
            rec[i].append(np.r_[u, l])
    out = {}
    for i, r in rec.items():
        V = np.array(r)
        for c in range(6):
            V[:, c] = np.degrees(np.unwrap(np.radians(V[:, c])))
        for seg, X in ((limbs[i].up, V[:, :3]), (limbs[i].lo, V[:, 3:])): out[seg] = [(ts[j], 'linear', tuple(float(x) for x in X[j])) for j in thin(ts, X, tol)]
    base['keys'] = [(t, e, p) for t, e, p in keys] + [(t, e, {seg: v}) for seg, ks in out.items() for t, e, v in ks]
    if worst[0] > .15: print('  %s: %s cannot reach its target by %.2f at t=%.2f' % (name, worst[2], worst[0], worst[1]))

def check(m, soles=None, ground=-.15):
    """Prints the lowest point per clip and height at start, so sinking feet show up."""
    for n, c in m.clips.items():
        lo = []
        for t in np.linspace(0, c['dur'], 25):
            W = m.world(m.pose(n, t)); lo.append(min(((v @ W[s][0].T)[:, 1] + W[s][1][1]).min() for s, (v, f) in m.built['mesh'].items()))
        print('%8s lowest %s' % (n, ' '.join('%.1f' % x for x in lo)))

def big(m, name, pose, views, size=(700, 700)):
    from PIL import Image
    p = os.path.join(PREV, '%s_%s.png' % (m.key, name)); ims = [shot(m, pose, y, pi, size=size, zoom=z, center=c, bg=kw.get('bg', (.62, .66, .72))) for y, pi, z, c, *k in views for kw in [k[0] if k else {}]]
    Image.fromarray(np.hstack(ims)).save(p); return p
def six(p): return {k: np.array(tuple(v) + (0,) * (6 - len(v)), float) for k, v in p.items()}
def only(s, cols):
    """Mask: 1 where the surface belongs to an op of one of these colours (keeps paint off rocks, teeth, metal)."""
    def f(P):
        a = np.full(len(P), 9., F); b = a.copy()
        for kind, sh, c, k, _ in s.ops:
            if kind != 'add': continue
            e = sh(P)
            if c in cols: a = np.minimum(a, e)
            else: b = np.minimum(b, e)
        return clamp((b - np.maximum(a, 0)) * 40 + .2, 0, 1)
    return f
def tint(s, cols, mask, color, amount=1.): o = only(s, cols); s.paint(lambda P: clamp(mask(P), 0, 1) * o(P), color, amount=amount)
def anchor(piv, p, r, w):
    """Root key (rx, ry, rz, px, py, pz) that rotates by r and puts rest point p at world point w."""
    p, w, piv = (np.asarray(x, float) for x in (p, w, piv)); return tuple(r) + tuple(float(x) for x in w - piv - rotm(r).astype(float) @ (p - piv))
def tremble(t0, t1, pose, amp, hz=13, seed=0, drift=None):
    """Keys that shake `pose` between t0 and t1; amp = {seg: degrees}; drift = pose reached at t1 on top of it."""
    r = np.random.RandomState(seed); n = int((t1 - t0) * hz * 2); out = []
    for i in range(1, n + 1):
        x = i / n; f = min(1, 4 * (1 - x) + .15); d = {}
        for k, a in amp.items():
            v = np.array(tuple(pose[k]) + (0,) * (6 - len(pose[k])), float)
            if drift and k in drift: v = v + (np.array(tuple(drift[k]) + (0,) * (6 - len(drift[k])), float) - v) * x
            s = 1 if i % 2 else -1; v[:3] += s * a * f * np.array([1, r.uniform(-.6, .6), r.uniform(-.6, .6)]); v[4] += s * a * f * .012 * (k == 'Torso'); d[k] = tuple(v)
        out.append((round(t0 + (t1 - t0) * x, 4), 'linear', d))
    return out
def gait(home, stride, duty, phase, lift, T, lead=0.):
    """Foot path for a loop: straight back on the ground, a smooth arc through the air."""
    def f(t):
        p = (t / T + phase) % 1; m = stride / duty * (1 - duty); a, b = stride / 2, -stride / 2
        if p < duty: return home[0], home[1], home[2] - lead + b + stride * p / duty
        x = (p - duty) / (1 - duty); z = (2 * x ** 3 - 3 * x * x + 1) * a + (x ** 3 - 2 * x * x + x) * m + (3 * x * x - 2 * x ** 3) * b + (x ** 3 - x * x) * m
        return home[0], home[1] + lift * math.sin(math.pi * x) ** 1.3 * (1.15 - .3 * x), home[2] - lead + z
    return f
