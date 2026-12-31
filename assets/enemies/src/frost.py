"""Helpers for the frost bosses (yeti.py, wendigo.py): fast fur tufts and an IK clip baker.

Fur: scatter() finds roots on a body shape, Fur() is one Shape with hundreds of flattened, curved tufts.
Mover: clips keyed with world-space feet and hands. It solves the limbs with two-bone IK, adds lag, tremble and
swinging cloth, and writes plain linear keys through Monster.clip, thinned so that the data stays small."""
import numpy as np, numba as nb, math
from sdf import *
from sdf import F
import kit
from kit import sample, EASES

# --- fur ------------------------------------------------------------------------------------
@nb.njit(cache=True, fastmath=True)
def _fur(P, S, R, N, C, B, flat, out, idx, tt):
    for i in range(len(P)):
        best = 1e9; bi = 0; bt = 0.
        for j in range(len(S)):
            dx = P[i, 0] - C[j, 0]; dy = P[i, 1] - C[j, 1]; dz = P[i, 2] - C[j, 2]
            lb = math.sqrt(dx * dx + dy * dy + dz * dz) - B[j]
            if lb * .7 > best: continue
            nx, ny, nz = N[j, 0], N[j, 1], N[j, 2]; g = (flat - 1) * (dx * nx + dy * ny + dz * nz); dx += g * nx; dy += g * ny; dz += g * nz
            for k in range(S.shape[1] - 1):
                ax = S[j, k, 0]; ay = S[j, k, 1]; az = S[j, k, 2]; bx = S[j, k + 1, 0] - ax; by = S[j, k + 1, 1] - ay; bz = S[j, k + 1, 2] - az
                qx, qy, qz = dx - ax, dy - ay, dz - az; t = (qx * bx + qy * by + qz * bz) / (bx * bx + by * by + bz * bz + 1e-9); t = min(1., max(0., t))
                qx -= t * bx; qy -= t * by; qz -= t * bz; d = (math.sqrt(qx * qx + qy * qy + qz * qz) - (R[j, k] + (R[j, k + 1] - R[j, k]) * t)) * .7
                if d < best: best = d; bi = j; bt = (k + t) / (S.shape[1] - 1)
        out[i] = best; idx[i] = bi; tt[i] = bt

PROF = (.72, 1., .82, .46, .05)
class Fur(Shape):
    """A (n,3) roots, U directions, N outward normals, L lengths, W half widths, tone 0..1 per tuft (0 dark, 1 light)."""
    def __init__(s, A, U, N, L, W, tone, bend=.18, flat=1.7, prof=PROF):
        A, U, N = (np.asarray(x, float) for x in (A, U, N)); L, W, tone = (np.broadcast_to(np.asarray(x, float), (len(A),)).copy() for x in (L, W, tone)); s.tone = tone; s.flat = flat
        t = np.linspace(0, 1, len(prof)); N2 = N - (N * U).sum(1)[:, None] * U; N2 /= np.linalg.norm(N2, axis=1)[:, None]
        Q = A[:, None] + U[:, None] * (L[:, None] * t)[..., None] + N2[:, None] * (bend * L[:, None] * t ** 2)[..., None]
        R = W[:, None] * np.asarray(prof); C = Q[:, len(t) // 2]; B = (np.linalg.norm(Q - C[:, None], axis=2) + R).max(1)
        rel = Q - C[:, None]; rel = rel + ((flat - 1) * (rel * N2[:, None]).sum(-1))[..., None] * N2[:, None]
        s.a = [x.astype(np.float64) for x in (rel, R, N2, C, B)]; e = R[..., None]
        Shape.__init__(s, lambda P: s.q(P)[0], (Q - e).min((0, 1)), (Q + e).max((0, 1)))
    def q(s, P):
        n = len(P); o, i, t = np.empty(n), np.empty(n, np.int64), np.empty(n); _fur(P.astype(np.float64), *s.a, s.flat, o, i, t); return o.astype(F), i, t
    def light(s, lo=.62, hi=1.05, tip=.55):
        """Paint masks: 1 where the tuft is light (tone plus tip)."""
        def f(P):
            d, i, t = s.q(P); return clamp((s.tone[i] + tip * (t - .5) - lo) / (hi - lo), 0, 1) * (d < .06)
        return f
    def dark(s, lo=.45, hi=.0, tip=.55):
        def f(P):
            d, i, t = s.q(P); return clamp((lo - s.tone[i] - tip * (t - .5)) / (lo - hi), 0, 1) * (d < .06)
        return f

def ray(body, O, D, r=8., n=160):
    """Outermost surface point of body from O along D (both (n,3)); None rows are NaN."""
    ts = np.linspace(0, r, n); P = (O[:, None] + D[:, None] * ts[None, :, None]).reshape(-1, 3).astype(F); d = body(P).reshape(len(O), n)
    ins = d < 0; last = np.where(ins.any(1), n - 1 - ins[:, ::-1].argmax(1), -1); t = np.where(last >= 0, ts[np.maximum(last, 0)], np.nan); H = O + D * t[:, None]
    e = .06; q = np.nan_to_num(H).astype(F); nn = np.stack([body(q + v3(a) * e) - body(q - v3(a) * e) for a in ((1, 0, 0), (0, 1, 0), (0, 0, 1))], 1); return H, nn / np.maximum(np.linalg.norm(nn, axis=1), 1e-6)[:, None]

def scatter(body, a, b, rows, per, down=(0, -1, 0), start=0, sweep=360, lift=.25, sink=.12, L=1., W=.35, tone=lambda u, ang: .5, jit=.18, seed=1, keep=None, droop=.0):
    """Rows of tufts around the axis a->b. angle 0 = front (-Z), 90 = its right (+X). tone, L, W may be functions of (u, angle)."""
    g = np.random.default_rng(seed); a, b = np.asarray(a, float), np.asarray(b, float); ax = (b - a) / np.linalg.norm(b - a)
    f0 = np.array([0, 0, -1.]) if abs(ax[2]) < .9 else np.array([0, 1., 0]); f0 = f0 - (f0 @ ax) * ax; f0 /= np.linalg.norm(f0); r0 = np.cross(ax, f0); r0 *= 1 if r0[0] >= 0 else -1
    O, D, us, an = [], [], [], []
    for i in range(rows):
        u = i / max(rows - 1, 1); n = per(u) if callable(per) else per
        for k in range(int(n)):
            full = sweep >= 360; an_ = start + sweep * ((k + .5 * (i % 2)) / n if full else (k + .5) / n) + g.uniform(-.5, .5) * jit * sweep / n
            c = math.radians(an_); O.append(a + (b - a) * (u + g.uniform(-.3, .3) * jit / max(rows - 1, 1))); D.append(f0 * math.cos(c) + r0 * math.sin(c)); us.append(u); an.append((an_ + 180) % 360 - 180)
    H, N = ray(body, np.array(O), np.array(D)); us, an = np.array(us), np.array(an); ok = ~np.isnan(H[:, 0])
    if keep: ok &= np.array([bool(keep(p, x, y)) for p, x, y in zip(np.nan_to_num(H), us, an)])
    H, N, us, an = H[ok], N[ok], us[ok], an[ok]; dn = np.asarray(down, float); T = dn - (N @ dn)[:, None] * N; T = T / np.maximum(np.linalg.norm(T, axis=1), .15)[:, None]
    T = T + g.normal(0, jit * .6, T.shape); U = T + N * lift + dn * droop; U /= np.linalg.norm(U, axis=1)[:, None]
    ev = lambda f: np.array([f(x, y) for x, y in zip(us, an)], float) if callable(f) else np.full(len(us), float(f))
    k = g.uniform(1 - jit, 1 + jit, len(us)); return dict(A=H - N * sink, U=U, N=N, L=ev(L) * k, W=ev(W) * g.uniform(1 - jit * .6, 1 + jit * .6, len(us)), tone=ev(tone) + g.uniform(-.12, .12, len(us)))
def fur(*sc, bend=.18, flat=1.7, clear=None):
    """clear: a Shape; tufts whose middle is buried in it are dropped."""
    a = [np.concatenate([s[k] for s in sc]) for k in ('A', 'U', 'N', 'L', 'W', 'tone')]
    if clear is not None: ok = np.all([clear((a[0] + a[1] * a[3][:, None] * t).astype(F)) > -.02 for t in (.3, .6, .95)], 0); a = [x[ok] for x in a]
    return Fur(*a, bend=bend, flat=flat)

# --- animation ------------------------------------------------------------------------------
def nrm(v): return v / max(np.linalg.norm(v), 1e-9)
def frame(u, pole):
    u = nrm(u); p = nrm(pole - (pole @ u) * u); return np.stack([u, p, np.cross(u, p)], 1)
def euler(R, near=None):
    x = math.asin(max(-1, min(1, -R[1, 2]))); y = math.atan2(R[0, 2], R[2, 2]); z = math.atan2(R[1, 0], R[1, 1]); a = np.degrees([x, y, z])
    if near is None: return a
    c = []
    for e in (a, np.array([180 - a[0], a[1] + 180, a[2] + 180])): c.append(near + (e - near + 180) % 360 - 180)
    return min(c, key=lambda e: np.abs(e - near).sum())
def slerp(A, B, w):
    if w <= 0: return A
    if w >= 1: return B
    D = A.T @ B; an = math.acos(max(-1, min(1, (np.trace(D) - 1) / 2)))
    if an < 1e-5: return A
    k = np.array([D[2, 1] - D[1, 2], D[0, 2] - D[2, 0], D[1, 0] - D[0, 1]]) / (2 * math.sin(an) + 1e-9); k = nrm(k); K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]); t = an * w
    return A @ (np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K)

class Mover:
    def __init__(s, m, limbs, idle, lag=None, cloth=None, tips=None):
        """limbs: channel -> (upper, lower, end segment, rest end point, pole). Channel value: (x, y, z, rx, ry, rz, w): world
        position of the end joint, world rotation of the end segment, w = 1 fully planted, 0 = plain joint rotations.
        tips: arm channel -> (segment, [rest points]) that are kept above the ground, also with plain joint rotations.
        cloth: segment -> dict(tip=rest point, stiff, damp, grav). idle: full pose with all channels."""
        s.m, s.limbs, s.idle, s.lag, s.cloth = m, limbs, idle, lag or {}, cloth or {}; s.err = {}; s.tips = tips or {}
    def full(s, p):
        return {k: np.array(tuple(v) + (0,) * ((7 if k in s.limbs else 6) - len(v)), float) for k, v in p.items()}
    def chan(s, keys, dur, loop, base):
        tr = {c: [] for c in s.idle}
        for t, e, p in sorted(keys, key=lambda k: k[0]):
            for c, v in s.full(p).items(): tr.setdefault(c, []).append((t, e, v))
        idle = s.full(base)
        for c in tr:
            if not tr[c]: tr[c] = [(0, 'linear', idle[c])]
            elif tr[c][0][0] > 1e-6: tr[c].insert(0, (0, 'linear', idle.get(c, tr[c][0][2] * 0)))
        return tr
    def solve(s, P):
        """channels -> plain segment pose"""
        m = s.m; pose = {k: v[:6].copy() for k, v in P.items() if k in m.segs}; W = {}
        def world(n):
            if n in W: return W[n]
            g = m.segs[n]; v = pose.get(n, np.zeros(6)); R = rotm(v[:3]).astype(float); p = g.pivot.astype(float); l = (R, p + v[3:6] - R @ p)
            if g.parent is not None: A, T = world(g.parent); l = (A @ l[0], A @ l[1] + T)
            W[n] = l; return l
        if 'look' in P and P['look'][3] > 0:                    # world orientation of the head: (rx, ry, rz, weight)
            x = P['look']; A, T = world(m.segs['Head'].parent); h = pose.setdefault('Head', np.zeros(6)); h[:3] = euler(slerp(rotm(h[:3]).astype(float), A.T @ rotm(x[:3]).astype(float), min(1, x[3])), s.last.get('Head')); W.pop('Head', None)
        for c, (up, lo, end, e0, pole) in s.limbs.items():
            x = P[c]; w = min(1, max(0, x[6]))
            if w <= 0: continue
            p0, p1, e0 = (np.asarray(q, float) for q in (m.segs[up].pivot, m.segs[lo].pivot, e0)); A, T = world(m.segs[up].parent); pole = nrm(np.asarray(pole, float))
            if c + '_pole' in P: pole = nrm(P[c + '_pole'][:3] + 1e-6)
            tgt = A.T @ (x[:3] - T); off = pose.get(up, np.zeros(6))[3:6]; h = p0 + off; a, b = np.linalg.norm(p1 - p0), np.linalg.norm(e0 - p1); D = tgt - h; d = np.linalg.norm(D); dd = min(max(d, abs(a - b) + .05), (a + b) * .999)
            if w > .95: s.err[c] = max(s.err.get(c, (0, 0)), (round(float(d - dd), 2), round(s.t, 2)), key=lambda e: abs(e[0]))
            u = nrm(D); q = nrm(pole - (pole @ u) * u); ca = (a * a + dd * dd - b * b) / (2 * a * dd); K = h + a * (ca * u + math.sqrt(max(0, 1 - ca * ca)) * q); E = h + u * dd
            pr = nrm(np.asarray(s.limbs[c][4], float)); Ru = frame(K - h, q if d > 1e-3 else pole) @ frame(p1 - p0, pr).T; Rl = frame(E - K, q) @ frame(e0 - p1, pr).T
            fu = rotm(pose.get(up, np.zeros(6))[:3]).astype(float); fl = rotm(pose.get(lo, np.zeros(6))[:3]).astype(float); fe = rotm(pose.get(end, np.zeros(6))[:3]).astype(float)
            Lu = slerp(fu, Ru, w); Ll = slerp(fl, Ru.T @ Rl, w)
            Le = slerp(fe, (A @ Lu @ Ll).T @ rotm(x[3:6]).astype(float), w * (1 - min(1, max(0, P[c + '_free'][0])) if c + '_free' in P else w))
            for n, R in ((up, Lu), (lo, Ll), (end, Le)):
                v = pose.setdefault(n, np.zeros(6)); v[:3] = euler(R, s.last.get(n))
        for c, (seg, pts) in s.tips.items() if s.floor else ():
            up, lo, end, e0, pole = s.limbs[c]; p0, p1, e0 = (np.asarray(q, float) for q in (m.segs[up].pivot, m.segs[lo].pivot, e0)); pr = nrm(np.asarray(pole, float))
            for _ in range(3):
                W.clear(); R, T = world(seg); lo_y = min((R @ np.asarray(q, float) + T)[1] for q in pts)
                if lo_y >= -.02: break
                A, TA = world(m.segs[up].parent); RL, TL = world(lo); RE, _t = world(end); wr = A.T @ (RL @ e0 + TL + (0, -lo_y, 0) - TA); K0 = A.T @ (RL @ p1 + TL - TA); h = p0 + pose.get(up, np.zeros(6))[3:6]
                a, b = np.linalg.norm(p1 - p0), np.linalg.norm(e0 - p1); D = wr - h; dd = min(max(np.linalg.norm(D), abs(a - b) + .05), (a + b) * .999); u = nrm(D); q = K0 - h; q = nrm(q - (q @ u) * u); ca = (a * a + dd * dd - b * b) / (2 * a * dd)
                K = h + a * (ca * u + math.sqrt(max(0, 1 - ca * ca)) * q); E = h + u * dd; Ru = frame(K - h, q) @ frame(p1 - p0, pr).T; Rl = frame(E - K, q) @ frame(e0 - p1, pr).T
                for n, X in ((up, Ru), (lo, Ru.T @ Rl), (end, (A @ Rl).T @ RE)): v = pose.setdefault(n, np.zeros(6)); v[:3] = euler(X, s.last.get(n))
        for n in pose: s.last[n] = pose[n][:3].copy()
        return pose
    def swing(s, seq, dt, loop):
        """Cloth: each tip is a damped pendulum dragged by its joint."""
        m = s.m
        for n, c in s.cloth.items():
            g = m.segs[n]; p = g.pivot.astype(float); r = np.asarray(c['tip'], float) - p; L = np.linalg.norm(r); x = v = None; passes = 3 if loop else 1; last = np.zeros(3)
            W = [m.world({k: q for k, q in f.items() if k != n}) for f in seq]
            for q in range(passes):
                for i, f in enumerate(seq):
                    A, T = W[i][g.parent]; J = A @ p + T; rest = J + A @ r
                    if x is None: x = rest.copy(); v = np.zeros(3)
                    sub = 4; h = dt / sub
                    for _ in range(sub):
                        v = v + h * (c.get('stiff', 60) * (rest - x) + np.array([0, -c.get('grav', 40), 0]) - c.get('damp', 6) * v); x = x + h * v; d = J + nrm(x - J) * L; v = v + (d - x) / h * .5; x = d
                    if abs(np.linalg.norm(v)) > 80: v *= 80 / np.linalg.norm(v)
                    k = 1. if loop else min(1, (len(seq) - 1 - i) * dt / .35) if c.get('settle', True) else 1.
                    d1 = nrm(A.T @ (x - J)); d0 = nrm(r); an = math.acos(max(-1, min(1, d0 @ d1))) * k; mx = math.radians(c.get('max', 60)); an = min(an, mx); axv = np.cross(d0, d1)
                    if np.linalg.norm(axv) < 1e-6: R = np.eye(3)
                    else:
                        z = nrm(axv); K = np.array([[0, -z[2], z[1]], [z[2], 0, -z[0]], [-z[1], z[0], 0]]); R = np.eye(3) + math.sin(an) * K + (1 - math.cos(an)) * K @ K
                    last = euler(R, last)
                    if 'rx' in c: last[0] = min(c['rx'][1], max(c['rx'][0], last[0]))
                    if q == passes - 1: f[n] = np.r_[last, 0, 0, 0]
    def clip(s, name, dur, keys, loop=False, events=None, shake=(), base=None, end=True, fps=30, tol=(.45, .025), floor=99., lag=1.):
        """keys as in Monster.clip but with limb channels. Missing channels hold the idle pose; end=True returns to idle.
        shake: [(t0, t1, degrees, Hz, segments)]. floor: time until which hands are kept above the ground."""
        m = s.m; base = {**s.idle, **(base or {})}; keys = list(keys)
        if end and not loop: keys.append((dur, 'smooth', s.idle))
        tr = s.chan(keys, dur, loop, base); n = int(round(dur * fps)); ts = np.linspace(0, dur, n + 1); s.err = {}; s.last = {}; seq = []
        for t in ts:
            s.t = float(t); s.floor = s.t <= floor
            P = {}
            for c, ks in tr.items():
                l = s.lag.get(c, 0) * lag
                if loop: u = (t - l) % dur if not (t >= dur - 1e-9 and l == 0) else dur
                else: u = max(0, t - l * min(1, (dur - t) / (3 * l))) if l else t
                P[c] = sample(ks, u, dur, loop).copy()
            for t0, t1, amp, hz, segs in shake:
                if t0 <= t <= t1:
                    e = min(1, (t - t0) / .12) * min(1, (t1 - t) / .25)
                    for i, c in enumerate(segs): P[c][:3] += e * amp * np.array([math.sin(t * hz * 6.28 + i), .6 * math.sin(t * hz * 5.1 + 2 * i), .7 * math.sin(t * hz * 7.3 + 3 * i)])
            seq.append(s.solve(P))
        s.swing(seq, dur / n, loop)
        if loop:
            for c in seq[-1]: seq[-1][c] = np.r_[euler(rotm(seq[0][c][:3]).astype(float), seq[-1][c][:3]), seq[0][c][3:6]]
        out = []; cnt = 0
        for c in seq[0]:
            V = np.array([f[c] for f in seq]); keep = [0, n]
            def rec(a, b):
                if b - a < 2: return
                x = (ts[a:b + 1] - ts[a])[:, None] / (ts[b] - ts[a]); e = np.abs(V[a:b + 1] - V[a] - (V[b] - V[a]) * x) / np.array([tol[0]] * 3 + [tol[1]] * 3); k = e.max(1)
                if k.max() > 1: i = a + int(k.argmax()); keep.append(i); rec(a, i); rec(i, b)
            rec(0, n); keep = sorted(set(keep)); cnt += len(keep)
            if len(keep) == 2 and np.abs(V[0] - V[-1]).max() < 1e-3: keep = [0]
            for i in keep: out.append((float(round(ts[i], 4)), 'linear', {c: tuple(np.round(V[i], 2))}))
        m.clip(name, dur, out, loop, events); bad = {k: v for k, v in s.err.items() if abs(v[0]) > .06}
        if bad: print('   %s: out of reach' % name, bad)
        return cnt

def audit(m, clips=None, fps=15):
    """Lowest point per clip (and the part), widest x at ground level (below 8 studs)."""
    for n in clips or m.clips:
        c = m.clips[n]; lo = (9, '', 0); wd = 0; sunk = []
        for t in np.arange(0, c['dur'] + 1e-6, 1 / fps):
            W = m.world(m.pose(n, t)); fr = 9
            for k, (v, f) in m.built['mesh'].items():
                R, T = W[k]; q = v @ R.T + T; y = q[:, 1].min(); lo = min(lo, (round(float(y), 2), k, round(float(t), 2))); fr = min(fr, y)
                g = q[(q[:, 1] < 8) & (q[:, 1] > 0)]; wd = max(wd, np.abs(g[:, 0]).max() if len(g) else 0)
            if fr < -.35: sunk.append(round(float(t), 2))
        print('   %-7s low %s  half width %.1f  under ground at %s' % (n, lo, wd, sunk[:12]))

def floaters(m, gap=.03):
    """Loose mesh islands that touch no other part of the model in the rest pose."""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    isl = []
    for n, (v, f) in m.built['mesh'].items():
        k, l = connected_components(coo_matrix((np.ones(len(f) * 2), (np.r_[f[:, 0], f[:, 1]], np.r_[f[:, 1], f[:, 2]])), shape=(len(v),) * 2), directed=False); c = np.bincount(l)
        for i in range(k):
            if c[i] < c.max() or m.segs[n].glow: isl.append((n, v[l == i]))
    for n, v in isl:
        near = [o for o in m.segs if o != n]; d = min(float(m.segs[o].d(v.astype(F)).min()) for o in near)
        if d > gap: print('   loose: %s %d verts at %s, gap %.2f' % (n, len(v), np.round(v.mean(0), 2), d))
        elif not m.segs[n].glow: print('   island: %s %d verts at %s (touches others)' % (n, len(v), np.round(v.mean(0), 2)))

def _polygonize(s, draft=False, base=kit.polygonize):
    """kit.polygonize without the few-vertex shards that simplification leaves behind."""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    v, f = base(s, draft); k, l = connected_components(coo_matrix((np.ones(len(f) * 2), (np.r_[f[:, 0], f[:, 1]], np.r_[f[:, 1], f[:, 2]])), shape=(len(v),) * 2), directed=False)
    c = np.bincount(l[f[:, 0]], minlength=k); f = f[c[l[f[:, 0]]] >= 12]; u, i = np.unique(f, return_inverse=True); return v[u], i.reshape(-1, 3).astype(np.int32)
kit.polygonize = _polygonize
