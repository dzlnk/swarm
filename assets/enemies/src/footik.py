"""Foot planting for walk/run/attack clips (used by runner, brute, spitter).
plant(m, dur, keys, feet, n) samples the sparse body keys and returns them plus dense leg keys, so that the feet stay
exactly where feet(name, t) -> (x, y, z, yaw) puts them, whatever the torso does. y = height of the lowest sole point."""
import numpy as np, math
from kit import rotm, sample

def euler(R):
    """Rotation matrix -> fromOrientation degrees."""
    return np.degrees([math.asin(max(-1, min(1, -R[1, 2]))), math.atan2(R[0, 2], R[2, 2]), math.atan2(R[1, 0], R[1, 1])])

def merge(keys):
    tr = {}
    for t, e, p in sorted(keys, key=lambda k: k[0]):
        for b, v in p.items(): tr.setdefault(b, []).append((t, e, np.array(tuple(v) + (0,) * (6 - len(v)), float)))
    return tr

def plant(m, dur, keys, feet, legs, n=12, loop=False, root='Torso', t0=0., t1=None):
    """legs = {'LegR': dict(sole=[points of the sole, rest pose; the first is the target point], shin='ShinR' or None)}"""
    tr = merge(keys); out = list(keys); piv = lambda b: m.segs[b].pivot.astype(float); t1 = dur if t1 is None else t1
    for i in range(n + 1):
        t = t0 + (t1 - t0) * i / max(n, 1); v = sample(tr[root], t, dur, loop); RT = rotm(v[:3]).astype(float); pose = {}
        at = lambda p: RT @ (p - piv(root)) + piv(root) + v[3:6]
        for name, L in legs.items():
            r = feet(name, t)
            if r is None: continue
            x, y, z, yaw = r[:4]; want = r[4] if len(r) > 4 else 0; hip0 = piv(name); sole = [np.array(p, float) for p in L['sole']]; shin = L.get('shin'); hip = at(hip0); Y = rotm((0, yaw, 0)).astype(float); ty = y
            for _ in range(8):
                F = np.array([x, ty, z]); d = Y.T @ (F - hip)
                end = sole[0]; k0 = piv(shin) if shin else None
                b0 = math.atan2(end[0] - hip0[0], hip0[1] - end[1]); b = math.asin(max(-1, min(1, d[0] / np.linalg.norm(d)))) - b0
                a = math.atan2(-d[2], -d[1]); flex = 0
                if shin:
                    l1 = np.linalg.norm((k0 - hip0)[1:]); l2 = np.linalg.norm((end - k0)[1:]); D = min(math.hypot(d[1], d[2]), (l1 + l2) * .999); D = max(D, abs(l1 - l2) * 1.02)
                    A = math.acos((l1 * l1 + D * D - l2 * l2) / (2 * l1 * D)); K = math.pi - math.acos(max(-1, min(1, (l1 * l1 + l2 * l2 - D * D) / (2 * l1 * l2))))
                    a10 = math.atan2(-(k0 - hip0)[2], -(k0 - hip0)[1]); a20 = math.atan2(-(end - k0)[2], -(end - k0)[1])
                    th = a + A - a10; flex = -(K + a10 - a20) * -1; sh = (a + A - K) - a20; flex = th - sh
                else: th = a - math.atan2(-(end - hip0)[2], -(end - hip0)[1])
                Rw = Y @ rotm((math.degrees(th), 0, math.degrees(b))).astype(float); Rs = rotm((-math.degrees(flex), 0, 0)).astype(float)
                pt = lambda p: hip + Rw @ ((Rs @ (p - k0) + k0 if shin else p) - hip0)
                off = F - pt(end); low = min((pt(p) + off)[1] for p in sole)
                if abs(low - y) < .002: break
                ty += y - low
            mx = L.get('reach', .25); ln = np.linalg.norm(off); off = off * min(1, mx / max(ln, 1e-9))
            loc = euler(RT.T @ Rw); o = RT.T @ off; pose[name] = tuple(np.round([*loc, *o], 3))
            if shin: pose[shin] = (round(-math.degrees(flex), 2), 0, 0)
        if pose: out.append((round(t, 4), 'spline', pose))
    return sorted(out, key=lambda k: k[0])

def gait(dur, speed, stance, lift, phase, x, z0=0., back=0., yaw=0.):
    """One foot of a walk/run. On the ground for `stance` (share of the cycle) moving back at `speed`, then swings forward."""
    S = speed * dur * stance
    def f(t):
        u = (t / dur + phase) % 1.
        if u < stance: return (x, 0., z0 - S / 2 + S * u / stance, yaw)
        w = (u - stance) / (1 - stance); s = 1 - stance
        # hermite in z: leaves and lands with ground speed
        a, b, ma = z0 + S / 2, z0 - S / 2, S / stance * s * .55
        z = (2 * w**3 - 3 * w * w + 1) * a + (w**3 - 2 * w * w + w) * ma + (3 * w * w - 2 * w**3) * b + (w**3 - w * w) * ma
        return (x, lift * math.sin(math.pi * w ** (.8 if back else 1)) ** 1.3 , z, yaw)
    return f

def only(s, mask, *cols):
    """Limit a paint to the parts of segment s that were added in one of these colours (spots on skin, not on clothes)."""
    from kit import clamp, Shape
    def f(P):
        other = [o[1] for o in s.ops if o[0] == 'add' and o[2] not in cols]
        w = clamp(.5 - mask(P) / .03, 0, 1) if isinstance(mask, Shape) else mask(P)
        for o in other: w = w * (o(P) > .02)
        return w
    return f
