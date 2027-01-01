"""Animation helpers for bosses (butcher.py, mutant.py): planted feet and held props by two-bone IK, plus
simulated chains, tubes and flaps. Everything is baked into ordinary dense keys, so the rig format does not change.

Pseudo tracks used in the keys of bake_clip():
  legs/arms: name -> (rx, ry, rz, px, py, pz): WORLD orientation and offset of the end segment's pivot from its rest place.
  arms also need 'w:<name>': (weight,) 0 = normal FK keys, 1 = IK."""
import math
import numpy as np
from sdf import rotm
from kit import sample

def norm(a): return a / max(np.linalg.norm(a), 1e-9)
def euler(R, near=None):
    """Inverse of rotm, degrees, picking the solution closest to `near`."""
    x = math.asin(max(-1, min(1, -R[1, 2]))); y = math.atan2(R[0, 2], R[2, 2]); z = math.atan2(R[1, 0], R[1, 1]); e = np.degrees([x, y, z])
    if near is None: return e
    c = [e, np.array([180 - e[0], e[1] + 180, e[2] + 180])]; c = [near + (q - near + 180) % 360 - 180 for q in c]
    return min(c, key=lambda q: np.abs(q - near).sum())
def quat(R):
    K = np.array([[R[0, 0] - R[1, 1] - R[2, 2], 0, 0, 0], [R[0, 1] + R[1, 0], R[1, 1] - R[0, 0] - R[2, 2], 0, 0], [R[0, 2] + R[2, 0], R[1, 2] + R[2, 1], R[2, 2] - R[0, 0] - R[1, 1], 0],
        [R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1], R[0, 0] + R[1, 1] + R[2, 2]]]) / 3; w, v = np.linalg.eigh(K); return v[:, -1]
def unquat(q):
    x, y, z, w = q; return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
def mixR(A, B, w):
    if w <= 0: return A
    if w >= 1: return B
    a, b = quat(A), quat(B); b = b if a @ b > 0 else -b; t = math.acos(min(1, a @ b))
    return unquat(norm(a * (1 - w) + b * w)) if t < 1e-3 else unquat((a * math.sin((1 - w) * t) + b * math.sin(w * t)) / math.sin(t))
def swing(a, b):
    """Smallest rotation taking direction a to b."""
    a, b = norm(a), norm(b); v = np.cross(a, b); c = a @ b; K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K / max(1 + c, 1e-6)
def frame(d, ax):
    d = norm(d); ax = norm(ax - d * (ax @ d)); return np.stack([d, ax, np.cross(d, ax)], 1)

def solve(A0, B0, C0, A, C, pole0, pole):
    """Two-bone IK. Rest joints A0 B0 C0, posed root A, target C. Returns world rotations of both bones and how far the target is out of reach."""
    l1, l2 = np.linalg.norm(B0 - A0), np.linalg.norm(C0 - B0); t = C - A; L = np.linalg.norm(t); lim = (l1 + l2) * .999; miss = max(0, L - lim); L = min(max(L, abs(l1 - l2) + .05), lim)
    d = norm(t); p = norm(pole - d * (pole @ d)); c = (l1 * l1 + L * L - l2 * l2) / (2 * l1 * L); s = math.sqrt(max(0, 1 - c * c)); B = A + l1 * (c * d + s * p); ax = np.cross(d, p)
    d0 = norm(C0 - A0); ax0 = np.cross(d0, norm(pole0 - d0 * (pole0 @ d0))); E = A + d * L
    return frame(B - A, ax) @ frame(B0 - A0, ax0).T, frame(E - B, ax) @ frame(C0 - B0, ax0).T, miss

def bake_clip(m, name, dur, keys, limbs, loop=False, events=None, post=None, fps=20, quiet=False):
    """limbs: {pseudo: dict(bones=(upper, lower, end), pole=(x,y,z) world bend direction, arm=bool)}. post(m, frames, dt, loop) may add simulated bones.
    pole of an arm may be keyed with 'p:<name>' = (x, y, z)."""
    pseudo = {}; fk = []
    for t, e, p in keys:
        fk.append((t, e, {b: v for b, v in p.items() if b in m.segs}))
        for b, v in p.items():
            if b not in m.segs: assert b.split(':')[-1] in limbs, b; pseudo.setdefault(b, []).append((t, e, np.array(tuple(v) + (0,) * (6 - len(v)), float)))
    m.clip(name, dur, fk, loop, events); n = int(round(dur * fps)); ts = [dur * i / n for i in range(n + 1)]; P = lambda b: m.segs[b].pivot.astype(float)
    # clusters of keys around fast hits get extra samples
    for t, e, p in keys: ts.append(t)
    ts = sorted(set(round(t, 3) for t in ts)); ts = [t for i, t in enumerate(ts) if i == 0 or t - ts[i - 1] > .012]; ts[-1] = dur
    frames, last, miss = [], {}, {}
    for t in ts:
        pose = m.pose(name, t)
        for k, L in limbs.items():
            if k not in pseudo: continue
            u, l, e = L['bones']; w = sample(pseudo['w:' + k], t, dur, loop)[0] if L.get('arm') else 1.
            if w <= 0 and L.get('arm'):
                for b in (u, l, e): last[b] = pose.get(b, np.zeros(6))[:3]
                continue
            v = sample(pseudo[k], t, dur, loop); W = m.world(pose); par = m.segs[u].parent; PR, PT = W[par]; off = pose.get(u, np.zeros(6))[3:6]
            A = PR @ (P(u) + off) + PT; Rt = rotm(v[:3]).astype(float); pole = np.array(L['pole'], float)
            if 'p:' + k in pseudo: pole = sample(pseudo['p:' + k], t, dur, loop)[:3]
            elif not L.get('arm'): pole = rotm((0, v[1], 0)) @ pole
            R1, R2, ms = solve(P(u), P(l), P(e), A, P(e) + v[3:6], np.array(L.get('pole0', L['pole']), float), pole)
            if ms > .05 and w > .5: miss.setdefault(k, []).append((round(t, 2), round(ms, 2)))
            if w < 1: R1, R2, Rt = (mixR(W[b][0], r, w) for b, r in ((u, R1), (l, R2), (e, Rt)))
            for b, r in ((u, PR.T @ R1), (l, R1.T @ R2), (e, R2.T @ Rt)):
                o = pose.get(b, np.zeros(6))[3:6] if b == u else np.zeros(3); a = euler(r, last.get(b, np.zeros(3))); last[b] = a; pose[b] = np.r_[a, o]
        frames.append((t, pose))
    if post: post(m, frames, loop)
    dense = set(b for k, L in limbs.items() if k in pseudo for b in L['bones']) | set(getattr(m, 'simmed', ()))
    m.clip(name, dur, [(t, e, {b: v for b, v in p.items() if b not in dense}) for t, e, p in fk] + [(t, 'linear', {b: tuple(pose[b]) for b in dense if b in pose}) for t, pose in frames], loop, events)
    if not quiet:
        for k, v in miss.items(): print('  reach %s/%s: worst %.2f at %.2f, %d frames' % (name, k, *max((b, a) for a, b in v), len(v)))

def chain_sim(m, frames, loop, segs, tip, g=70., drag=1.6, floor=.4, bodies=(), fk=None, stiff=0., ref=None, tipr=0.):
    """Hang `segs` (each the child of the one before) from their parent like a chain; tip = rest position of the free end.
    bodies: (segment, centre, radius) spheres that push it out. fk(t) -> 0..1 weight of hand made keys. stiff pulls towards the rest shape (tubes, straps)."""
    piv = [m.segs[s].pivot.astype(float) for s in segs] + [np.array(tip, float)]; ln = [np.linalg.norm(piv[i + 1] - piv[i]) for i in range(len(segs))]; par = m.segs[segs[0]].parent
    Ws = [m.world(p) for _, p in frames]; T = [t for t, _ in frames]; pts = lambda W: [W[par][0] @ q + W[par][1] for q in piv]
    x = np.array(pts(Ws[0])); 
    if stiff == 0:
        for i in range(1, len(x)): x[i] = x[0] + (0, -sum(ln[:i]), 0)
    v = np.zeros_like(x); h = 1 / 240.; fl = np.full(len(x) - 1, floor); fl[-1] += tipr
    def step(W0, W1, n):
        nonlocal x, v
        for j in range(n):
            a = (j + 1) / n; root = (W0[par][0] @ piv[0] + W0[par][1]) * (1 - a) + (W1[par][0] @ piv[0] + W1[par][1]) * a
            v[:, 1] -= g * h; v *= math.exp(-drag * h); old = x.copy(); x = x + v * h; x[0] = root
            if stiff:
                tgt = np.array(pts(W1)); x[1:] += (tgt[1:] - x[1:]) * min(1, stiff * h)
            for _ in range(6):
                x[0] = root
                for i in range(1, len(x)):
                    d = x[i] - x[i - 1]; l = np.linalg.norm(d) + 1e-9; c = d * (1 - ln[i - 1] / l)
                    if i == 1: x[i] -= c
                    else: x[i] -= c * .5; x[i - 1] += c * .5
                for s, c, r in bodies:
                    q = W1[s][0] @ np.array(c, float) + W1[s][1]
                    for i in range(1, len(x)):
                        d = x[i] - q; l = np.linalg.norm(d)
                        if l < r: x[i] += d / max(l, 1e-6) * (r - l)
                x[1:, 1] = np.maximum(x[1:, 1], fl)
            for i in range(1, len(x)):                                  # exact lengths from the hand outwards
                d = x[i] - x[i - 1]; x[i] = x[i - 1] + d / (np.linalg.norm(d) + 1e-9) * ln[i - 1]
            v = (x - old) / h; v[1:][x[1:, 1] < floor + .05] *= .97
            sp = np.linalg.norm(v, axis=1); v *= np.minimum(1, 90 / np.maximum(sp, 1e-6))[:, None]
    
    if not loop and isinstance(ref, np.ndarray): x = ref - ref[0] + x[0]
    else: step(Ws[0], Ws[0], 480)
    out = []; x0 = None
    for rep in range(3 if loop else 1):
        out = [x.copy()]
        for i in range(1, len(frames)): step(Ws[i - 1], Ws[i], max(1, int(round((T[i] - T[i - 1]) / h)))); out.append(x.copy())
    n = len(out)
    if loop: gap = out[-1] - out[0]; out = [o - gap * (T[i] / T[-1]) for i, o in enumerate(out)]
    elif ref is not False:
        W0 = pts(Ws[-1]); s0 = out[0]; base = Ws[0][par]; end = Ws[-1][par]
        for i, o in enumerate(out):                                       # settle into the idle hang at the end
            a = min(1, max(0, (T[i] - T[-1] + .45) / .45)); a = a * a * (3 - 2 * a)
            if ref is not None: out[i] = o * (1 - a) + (ref - ref[0] + o[0]) * a
    last = {}
    for i, (t, pose) in enumerate(frames):
        W = Ws[i]; R = W[par][0]; o = out[i]; w = fk(t) if fk else 0
        for j, s in enumerate(segs):
            r0 = norm(piv[j + 1] - piv[j]); r = swing(r0, R.T @ norm(o[j + 1] - o[j])); hand = pose.get(s, np.zeros(6))
            if w > 0: r = mixR(r, rotm(hand[:3]).astype(float), w)
            a = euler(r, last.get(s, np.zeros(3))); last[s] = a; pose[s] = np.r_[a, 0, 0, 0]; R = R @ r
    return out[0]

def ground_check(m, names=None, tol=.25):
    """Lowest point of every segment over each clip; prints what goes under the floor."""
    B = m.built
    for n in names or m.clips:
        c = m.clips[n]; bad = {}
        for i in range(41):
            t = c['dur'] * i / 40; W = m.world(m.pose(n, t))
            for s, (v, f) in B['mesh'].items():
                R, T = W[s]; y = (v @ R[1]).min() + T[1]
                if y < -tol: a = bad.setdefault(s, [0, t, t]); a[2] = t; a[0] = min(a[0], y)
        print(n, {s: (round(float(a[0]), 2), round(a[1], 2), round(a[2], 2)) for s, a in bad.items()})

def film(m, clip, times, yaw=30, cols=6, size=(300, 360), path=None, **kw):
    """Frames in rows, with time stamps."""
    import os; from PIL import Image, ImageDraw; from kit import shot, PREV
    im = []
    for i, t in enumerate(times):
        a = Image.fromarray(shot(m, m.pose(clip, t), yaw[i] if isinstance(yaw, (list, tuple)) else yaw, size=size, **kw)); ImageDraw.Draw(a).text((6, 4), '%.2f' % t, fill=(255, 0, 0)); im.append(np.array(a))
    while len(im) % cols: im.append(np.zeros_like(im[0]))
    p = path or os.path.join(PREV, '%s_%s.png' % (m.key, clip)); Image.fromarray(np.vstack([np.hstack(im[i:i + cols]) for i in range(0, len(im), cols)])).save(p); return p
