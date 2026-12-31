"""Helpers shared by the volcano fortress enemies (burned, imp, magmabrute, bomber): lava paint, neon cracks that
follow a surface, and a foot planter so that leaning / bobbing torsos keep their feet on the ground."""
from kit import *

def off(*shapes, d=.02):
    """Mask: 1 where the point is NOT on one of the shapes (keeps lava paint off armour, teeth...)."""
    return lambda P: np.min([clamp(s(P) / d - .5, 0, 1) for s in shapes], 0)
def masks(*f): return lambda P: np.prod([g(P) for g in f], 0)
def lava(seg, freq, width=.12, seed=0, where=None, deep='lava2', hot='lava', core=True):
    """Painted glowing cracks: wide dark orange halo, bright line, yellow heart."""
    w = where or (lambda P: 1.); n = noise(freq * .8, 1, seed + 3); lvl = lambda P: clamp(.75 + .9 * n(P), .0, 1.25)
    v = voronoi(freq, seed); line = lambda k: (lambda P: clamp((width * k * lvl(P) - v(P)[1]) / (width * .35), 0, 1) * w(P))
    seg.paint(line(1.9), deep, amount=.75); seg.paint(line(1.), hot)
    if core: seg.paint(line(.42), 'fire')
def snap(seg, pts, out=.0):
    """Move points onto the surface of a segment (its shapes so far)."""
    P = v3(pts)
    for _ in range(12): P = P - sdf_normal(seg.d, P, .01) * (seg.d(P) - out)[:, None] * .8
    return [tuple(p) for p in P]
def fissure(body, glow, pts, r, out=.0, sub=3, color='lava'):
    """Neon crack lying on `body` through pts (r: radius per point), jagged."""
    p = v3(pts); r = np.full(len(p), r, float) if np.isscalar(r) else np.asarray(r, float); q, rr = [], []
    for i in range(len(p) - 1):
        for j in range(sub): t = j / sub; q.append(p[i] + (p[i + 1] - p[i]) * t); rr.append(r[i] + (r[i + 1] - r[i]) * t)
    q.append(p[-1]); rr.append(r[-1]); glow.add(tube(snap(body, q, out), rr, k=.01), color, .01)

# --- feet -----------------------------------------------------------------------------------
def euler(R):
    return (math.degrees(math.asin(max(-1, min(1, -R[1, 2])))), math.degrees(math.atan2(R[0, 2], R[2, 2])), math.degrees(math.atan2(R[1, 0], R[1, 1])))
def plant(m, torso, leg, z=0., lift=0., x=0., yaw=0., roll=0., tip=0., heel=.3, toe=-.5, maxoff=9):
    """Leg pose (6 numbers) so that the foot is `z` studs in FRONT of the hip's rest spot, `lift` above the ground, x to the side.
    torso: its 6 numbers. tip: extra foot pitch. heel/toe: z of the sole ends in rest pose."""
    t = np.array(tuple(torso) + (0,) * (6 - len(torso)), float); H = m.segs['Torso'].pivot.astype(float); R = rotm(t[:3]).astype(float)
    pv = m.segs[leg].pivot.astype(float); hip = H + t[3:] + R @ (pv - H); goal = np.array([pv[0] + x, 0, pv[2] - z]); L = pv[1]
    a = math.degrees(math.atan2(-(goal[2] - hip[2]), max(hip[1], .2))) + tip; s = math.degrees(math.atan2(goal[0] - hip[0], max(hip[1], .2))) + roll
    W = rotm((a, yaw, s)).astype(float); sole = [np.array([0, -L, c - pv[2]]) for c in (heel, toe)]; pts = [W @ q for q in sole]
    ctr = W @ np.array([0, -L, 0]); want = np.array([goal[0], 0, goal[2]]); o = np.array([want[0] - ctr[0], lift - min(p[1] for p in pts), want[2] - ctr[2]]) - hip
    lo = R.T @ o; lo *= min(1, maxoff / max(np.linalg.norm(lo), 1e-6)); return tuple(euler(R.T @ W)) + tuple(lo)
def stride(u, S, lift, duty=.5, back=0.):
    """Foot path for phase u: on the ground from +S to -S at even speed for `duty` of the cycle, then a lifted swing. -> (z, lift)"""
    u %= 1
    if u < duty: return S * (1 - 2 * u / duty) - back, 0.
    x = (u - duty) / (1 - duty); return S * (-1 + 2 * (x * x * (3 - 2 * x))) - back, lift * math.sin(math.pi * x) ** .8
wave = lambda u, n=1, lag=0.: math.cos(2 * math.pi * (n * u - lag))
def report(m, clips=None):
    """Lowest point per frame, leg offsets out of the hip, height: to catch sinking or stretching."""
    for c in clips or m.clips:
        d = m.clips[c]['dur']; low, off_ = [], []
        for i in range(13):
            p = m.pose(c, d * i / 12); W = m.world(p); low.append(min((m.built['mesh'][n][0] @ W[n][0].T + W[n][1])[:, 1].min() for n in m.segs))
            off_.append(max(np.linalg.norm(p[l][3:]) if l in p else 0 for l in ('LegR', 'LegL')))
        print('%-7s low %s' % (c, ' '.join('%.2f' % x for x in low))); print('        leg %s' % ' '.join('%.2f' % x for x in off_))
def check(m):
    """kit's simplifier sometimes swallows part of a segment: compare the mesh box with the sculpt. Cure: change that segment's res."""
    for n, s in m.segs.items():
        lo, hi = s.bounds(); g = np.stack(np.meshgrid(*[np.linspace(a, b, 48) for a, b in zip(lo, hi)], indexing='ij'), -1).reshape(-1, 3).astype(F); q = g[s.d(g) < 0]; v = m.built['mesh'][n][0]
        e = max((v.min(0) - q.min(0)).max(), (q.max(0) - v.max(0)).max())
        if e > .012 * m.height: print('!! %s lost %.2f studs in meshing' % (n, e))
def run(m):
    """kit.main plus a dark-sky picture and the foot report. `anim report` prints numbers for all clips; clip:yaw picks a view."""
    a = sys.argv[1] if len(sys.argv) > 1 else 'draft'
    if a == 'anim': load(m)
    else: build(m, a == 'draft'); sheet(m)
    check(m)
    for c in sys.argv[2:]:
        if c == 'report': report(m); continue
        if c == 'face': sheet(m, os.path.join(PREV, m.key + '_zoom.png'), (20, -30, 75), size=(560, 620), zoom=1.9, center=(0, m.height * .66, 0), bg=(.13, .10, .13)); continue
        n, _, y = c.partition(':'); strip(m, n, yaw=float(y or 50), size=(230, 300) if m.height < 8 else (250, 300), **({'path': os.path.join(PREV, '%s_%s_%s.png' % (m.key, n, y))} if y else {}))
