"""Animation helper for LavaGolem and Overlord: planted feet and reaching hands (two-bone IK), lag and trembling.
Everything is written out as ordinary kit clips. Leg chain: Leg{R,L} (hip) > Shin{R,L} (knee) > Foot{R,L} (ankle)."""
import math, zlib
import numpy as np
from sdf import rotm

def euler(R, near=None):
    x = math.asin(max(-1, min(1, -R[1, 2])))
    y, z = (math.atan2(R[0, 2], R[2, 2]), math.atan2(R[1, 0], R[1, 1])) if math.cos(x) > 1e-4 else (math.atan2(-R[2, 0], R[0, 0]), 0)
    e = np.degrees([x, y, z]); near = np.zeros(3) if near is None else np.asarray(near[:3], float); best = None
    for c in (e, np.array([180 - e[0], e[1] + 180, e[2] + 180])):
        c = c - 360 * np.round((c - near) / 360); q = np.abs(c - near).sum()
        if best is None or q < best[0] - 1e-6: best = (q, c)
    return best[1]
unit = lambda a: a / max(np.linalg.norm(a), 1e-9)
def solve(PR, PT, p0, p1, p2, target, pole, knee):
    """World rotations of both bones so that p2 lands on target; middle joint points to pole. -> R1, R2, miss"""
    h = PR @ p0 + PT; L1, L2 = np.linalg.norm(p1 - p0), np.linalg.norm(p2 - p1); D = target - h; d = np.linalg.norm(D); dc = min(max(d, abs(L1 - L2) * 1.02 + .05), (L1 + L2) * .9995)
    u = unit(D); a = (L1 * L1 + dc * dc - L2 * L2) / (2 * dc); hh = math.sqrt(max(L1 * L1 - a * a, 0)); q = unit(pole - (pole @ u) * u); k = h + u * a + q * hh; e = h + u * dc
    xw = unit(np.cross(u, q if knee else -q))
    def R(rest, now):
        r = unit(rest); n = unit(now); xr = unit(np.array([1., 0, 0]) - r[0] * r); x = unit(xw - (xw @ n) * n)
        return np.stack([n, x, np.cross(n, x)], 1) @ np.stack([r, xr, np.cross(r, xr)], 1).T
    return R(p1 - p0, k - h), R(p2 - p1, e - k), abs(d - dc)

class Rig:
    def __init__(s, m, sole, wrist, base):
        """sole = (z of toe, z of heel) relative to the ankle; wrist = rest position of the right hand (x, y, z);
        base = idle pose used as first and last key. '@R' / '@L' in keys = foot target: (dx, dy, dz, rx, ry, rz), world, relative to rest."""
        s.m, s.sole, s.wrist, s.base = m, sole, np.array(wrist, float), base; s.p = {n: g.pivot.astype(float) for n, g in m.segs.items()}
    def reach(s, pose, side, target, pole=(.5, -.4, 1), near=None):
        """Arm and Fore angles that put the hand on a world point, for a pose dict holding Torso, Chest."""
        W = s.m.world({k: np.array(tuple(v) + (0,) * (6 - len(v)), float) for k, v in pose.items() if k[0] != '@'}); par = s.m.segs['Arm' + side].parent; f = np.array([1 if side == 'R' else -1, 1, 1.])
        pole = np.array(pole, float) * f; PR, PT = W[par]; R1, R2, miss = solve(PR, PT, s.p['Arm' + side], s.p['Fore' + side], s.wrist * f, np.array(target, float), pole, False)
        if miss > .3: print('  reach %s short by %.1f' % (side, miss))
        a = euler(PR.T @ R1, near or (60, 0, 0)); b = euler(R1.T @ R2, (40, 0, 0)); return tuple(a), tuple(b)
    def hold(s, pose, prop, parent, orient):
        """Local angles that give a hand-held prop (child of parent) a world orientation (rx, ry, rz)."""
        W = s.m.world({k: np.array(tuple(v) + (0,) * (6 - len(v)), float) for k, v in pose.items() if k[0] != '@'}); return tuple(euler(W[parent][0].T @ rotm(orient)))
    def clip(s, name, dur, keys, loop=False, events=None, lag=None, shake=(), fps=30, dense=None, only=None, quat=(), unroll=()):
        """lag = {seg: seconds later}; shake = [(t0, t1, hz, decay, {seg: amplitudes})]; dense = f(t, pose) -> pose, sampled at fps."""
        m = s.m; zero = (0,) * 6
        if not loop: keys = [(0, 'spline', {**{n: zero for n in ('@R', '@L')}, **s.base})] + [k for k in keys]
        tr = {}
        for t, e, p in sorted(keys, key=lambda k: k[0]):
            for b, v in p.items():
                l = tr.setdefault(b, []); v = np.array(tuple(v) + (0,) * (6 - len(v)), float)
                if l and abs(l[-1][0] - t) < 1e-6: l[-1] = (t, e, v)
                else: l.append((t, e, v))
        from kit import sample, EASES
        for b in unroll:                                                                        # nearest equivalent angles from key to key
            for i in range(1, len(tr.get(b, []))): t, e, v = tr[b][i]; tr[b][i] = (t, e, np.r_[euler(rotm(v[:3]).astype(float), tr[b][i - 1][2]), v[3:]])
        for b in quat:                                                                          # shortest-arc turning instead of angle by angle
            ks = tr.get(b, [])
            if len(ks) < 2: continue
            from scipy.spatial.transform import Rotation as Ro, Slerp
            l = [(0, 'spline', ks[0][2])]
            for (t0, _, a), (t1, e, c) in zip(ks, ks[1:]):
                n = max(1, round((t1 - t0) * 20)); sl = Slerp([0, 1], Ro.from_matrix([rotm(a[:3]), rotm(c[:3])]))
                for i in range(1, n + 1): x = EASES['smooth' if e == 'spline' else e](i / n); l.append((t0 + (t1 - t0) * i / n, 'linear', np.r_[euler(sl(min(1, max(0, x))).as_matrix(), l[-1][2]), a[3:] + (c[3:] - a[3:]) * x]))
            tr[b] = l
        for b in ('@R', '@L'): tr.setdefault(b, [(0, 'spline', np.zeros(6))])
        for b, d in (lag or {}).items():
            if b not in tr or len(tr[b]) < 2: continue
            ks = tr[b]
            if loop: tr[b] = [(0, 'spline', sample(ks, dur - d, dur, True))] + [(t + d, e, v) for t, e, v in ks if t + d < dur - .02] + [(dur, 'spline', sample(ks, dur - d, dur, True))]
            else: tr[b] = [ks[0]] + [(min(t + d, dur - .06 * (len(ks) - 1 - i) if ks[-1][0] >= dur - .01 else t + d), e, v) for i, (t, e, v) in enumerate(ks[1:-1], 1)] + [ks[-1]]
        for n, (t0, t1, hz, dec, amp) in enumerate(shake):
            ts = np.arange(t0, t1, 1 / hz)
            for b, a in amp.items():
                ks = tr.setdefault(b, [(0, 'spline', np.array(tuple(s.base.get(b, zero)) + (0,) * (6 - len(s.base.get(b, zero))), float))]); rng = np.random.default_rng(zlib.crc32(b.encode()) + n); a = np.array(tuple(a) + (0,) * (6 - len(a)), float); new = []; sg = 1
                for t in ts:
                    env = (1 - (t - t0) / (t1 - t0)) ** 1.5 if dec else min(1, (t - t0) * 6, (t1 - t) * 4); sg = -sg
                    new.append((t, 'smooth', sample(ks, t, dur, loop) + a * env * sg * rng.uniform(.5, 1, 6)))
                new.append((t1, 'smooth', sample(ks, t1, dur, loop))); tr[b] = [k for k in ks if k[0] < t0 - .01] + new + [k for k in ks if k[0] > t1 + .01]
        grid = sorted({round(float(t), 3) for t in list(np.arange(0, dur, 1 / fps)) + [dur] + [k[0] for b in ('Torso', '@R', '@L') if b in tr for k in tr[b]]})
        grid = [g for i, g in enumerate(grid) if i == 0 or i == len(grid) - 1 or g - grid[i - 1] > .012]
        legs = {l + d: [] for l in ('Leg', 'Shin', 'Foot') for d in 'RL'}; full = {}; worst = 0
        for t in grid:
            pose = {b: sample(ks, t, dur, loop) for b, ks in tr.items()}
            if dense: pose = dense(t, pose)
            W = m.world({b: v for b, v in pose.items() if b[0] != '@'}); root = m.segs['LegR'].parent; PR, PT = W[root]
            for d in 'RL':
                if '@' + d not in pose: continue
                v = pose['@' + d]; f = -1 if d == 'L' else 1; R = rotm(v[3:6]).astype(float); an = s.p['Foot' + d]
                low = min((R @ np.array([x, -an[1], z]))[1] for z in s.sole for x in (-.8, .8)); tgt = an + v[:3] + np.array([0, max(0, -an[1] - low), 0])
                pole = unit(PR @ np.array([.12 * f, 0, -1.]) + R @ np.array([.12 * f, 0, -1.])); R1, R2, miss = solve(PR, PT, s.p['Leg' + d], s.p['Shin' + d], an, tgt, pole, True); worst = max(worst, miss)
                for b, L in (('Leg', PR.T @ R1), ('Shin', R1.T @ R2), ('Foot', R2.T @ R)):
                    l = legs[b + d]; l.append((t, 'spline', np.r_[euler(L, l[-1][2] if l else None), 0, 0, 0]))
            if dense:
                for b, v in pose.items():
                    if b[0] != '@' and b not in legs and (only is None or b in only): full.setdefault(b, []).append((t, 'spline', v))
        for b, l in legs.items(): tr[b] = thin(l, dur, loop)
        for b, l in full.items(): tr[b] = thin(l, dur, loop)
        if worst > .15: print('  %s: foot out of reach by %.2f' % (name, worst))
        out = {}
        for b, ks in tr.items():
            if b[0] != '@':
                for t, e, v in ks: out.setdefault((round(t, 4), e), {})[b] = tuple(v)
        m.clip(name, dur, [(min(t, dur), e, p) for (t, e), p in sorted(out.items(), key=lambda k: k[0])], loop, events)

def thin(l, dur, loop, tol=.35):
    """Drop keys that spline interpolation reproduces anyway."""
    from kit import sample
    ks = list(l); W = np.array([1, 1, 1, 12, 12, 12.]); i = 1
    while i < len(ks) - 1:
        t = ks[:i] + ks[i + 1:]; a, b = max(0, i - 2), min(len(ks) - 1, i + 2); T0, T1 = ks[a][0], ks[b][0]
        if all((np.abs(sample(t, q[0], dur, loop) - q[2]) * W).max() < tol for q in l if T0 <= q[0] <= T1): ks = t
        else: i += 1
    return ks

def gait(rig, T, speed, duty=.6, lift=1.2, wide=0, splay=6, roll=30, strike=12, z0=0, n=20):
    """Foot keys for a walk with no sliding: planted feet move back at exactly the walking speed, rolling over heel and toe. R lands at t = 0."""
    out = []; D = speed * T * duty
    def foot(d, ph):
        f = 1 if d == 'R' else -1; ay = rig.p['Foot' + d][1]; ph %= 1; toe, heel = (np.array([0, -ay, z]) for z in rig.sole)
        def ground(q):
            z = -D / 2 + D * q + z0; a = strike * (1 - q / .18) if q < .18 else -roll * ((q - .6) / .4) ** 1.4 if q > .6 else 0; piv = heel if a > 0 else toe
            v = np.array([0, 0, z]) + piv - rotm((a, 0, 0)).astype(float) @ piv; return v, a
        if ph <= duty: v, a = ground(ph / duty)
        else:
            q = (ph - duty) / (1 - duty); (v0, a0), (v1, a1) = ground(1.), ground(0.); e = q * q * (3 - 2 * q); v = v0 + (v1 - v0) * e; v[1] += lift * math.sin(math.pi * q) ** 1.2; a = a0 + (a1 - a0) * min(1, q * 1.25) ** 1.3
        return (wide * f, v[1], v[2], a, -splay * f, 0)
    for i in range(n + 1): out.append((round(T * i / n, 4), 'linear', {'@R': foot('R', i / n if i < n else 0), '@L': foot('L', (i / n if i < n else 0) + .5)}))
    return out
def merge(*lists): return sorted((k for l in lists for k in l), key=lambda k: k[0])
