"""Lava Golem: a volcano that got up. Basalt columns and slabs over a molten body, crater on its back, furnace face between the shoulders."""
import kit
from kit import *
from sdf import _len
from bossrig import Rig, solve, euler
_cn = kit.corner_normals; kit.corner_normals = lambda s, v, f, angle=20: _cn(s, v, f, 20)          # broken rock: keep facets hard

m = Monster('LavaGolem', 19, dict(rock='#69565c', rock2='#836d69', rock3='#4f3f47', ash='#b39a8d', molten='#f0560f', hot='#ffb52e', crust='#7a2412', gem='#9a4bff', gem2='#c99bff', soot='#241a1f', vein='#ff7a1e', brick='#9c8780', brick2='#7d6964', cloth='#b3202b', cloth2='#6d1220', gold='#f2b134'))
RNG = np.random.default_rng(7); TONES = ['rock', 'rock2', 'rock3', 'rock', 'rock2']

def poly(N, D, c, r):
    """Convex chunk: inside all planes P.n < d (around c)."""
    N, D, c = v3(N), v3(D), v3(c); return Shape(lambda P: ((P - c) @ N.T - D).max(1), c - v3(r), c + v3(r))
def rock(c, r, seed, n=15, rough=.2):
    """Broken boulder: random facets around an ellipsoid r = (rx, ry, rz)."""
    g = np.random.default_rng(seed); i = np.arange(n) + .5; ph = np.arccos(1 - 2 * i / n); th = np.pi * (1 + 5 ** .5) * i
    N = np.stack([np.cos(th) * np.sin(ph), np.cos(ph), np.sin(th) * np.sin(ph)], 1) @ rotm(g.uniform(0, 360, 3)).T + g.normal(0, .13, (n, 3)); N /= _len(N)[:, None]
    r = np.array(r, float); D = _len(N * r) * g.uniform(1 - rough, 1.0, n); return poly(N, D, c, r * 1.35)
def column(a, b, r, seed, taper=.85, tilt=.25):
    """Basalt column from a to b: hexagon section, broken slanted top."""
    g = np.random.default_rng(seed); a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); u = (b - a) / L; x = np.cross(u, (0, 0, 1) if abs(u[2]) < .8 else (1, 0, 0)); x /= np.linalg.norm(x); z = np.cross(u, x)
    an = np.radians(np.arange(6) * 60 + g.uniform(0, 60) + g.uniform(-7, 7, 6)); k = r * (1 - taper) / L; N, D = [], []
    for q in an:
        s = x * np.cos(q) + z * np.sin(q) + u * k; l = np.linalg.norm(s); N.append(s / l); D.append(r * g.uniform(.9, 1.06) / l + (a @ s) / l)
    t = u + x * g.uniform(-tilt, tilt) + z * g.uniform(-tilt, tilt); t /= np.linalg.norm(t); N += [t, -u]; D += [b @ t, -(a @ u)]
    lo, hi = np.minimum(a, b) - r * 1.2, np.maximum(a, b) + r * 1.2; N, D = v3(N), v3(D); return Shape(lambda P: (P @ N.T - D).max(1), lo, hi)
def tone(): return TONES[RNG.integers(len(TONES))]
def finish(s, core, seed, f=.8):
    """Hot veins on the molten core only, a few thin glowing cracks and ash on the rock."""
    on = lambda P: clamp(.5 - (core(P) - .06) / .05, 0, 1); k, n, k2, a = cracks(f, .16, seed), noise(.35, 1, seed + 1), cracks(f * .55, .05, seed + 2), noise(.6, 2, seed + 3)
    s.paint(lambda P: on(P) * k(P), 'hot'); off = lambda P: 1 - on(P)
    s.paint(lambda P: off(P) * clamp(a(P) * 1.2 - .1, 0, 1), 'ash', amount=.45); s.paint(lambda P: off(P) * k2(P) * clamp(n(P) * 6 - .3, 0, 1), 'vein')

# --- hips: molten joint in a girdle of slabs
t = m.seg('Torso', None, (0, 7.7, .3), 900)
hip = egg((0, 8.2, .3), (2.5, 1.7, 1.9)); t.add(hip, 'molten'); finish(t, hip, 3)
for i, (c, r) in enumerate([((0, 7.7, -1.35), (1.25, 1.5, .75)), ((2.0, 8.35, -.9), (1.15, 1.05, .9)), ((-2.0, 8.3, -.95), (1.2, .95, .9)), ((2.45, 8.1, .9), (.9, 1.2, 1.1)), ((-2.4, 8.2, .9), (.95, 1.1, 1.1)), ((.7, 7.9, 1.9), (1.2, 1.3, .8)), ((-1.0, 8.0, 1.85), (1.1, 1.4, .8))]):
    t.add(rock(c, r, 20 + i), tone(), 0)
for i, (x, y) in enumerate(((-.75, 5.9), (0, 5.2), (.8, 6.1))): t.add(column((x, 8, -1.6), (x * 1.05, y, -1.75), .52, 30 + i, .8), ['rock3', 'rock2', 'rock'][i])

# --- chest: the mountain
c = m.seg('Chest', 'Torso', (0, 9.2, .5), 4900)
CX, CZ = .3, 1.6
body = union(egg((0, 12.5, .2), (4.5, 3.3, 2.9)), cone((.1, 12.6, 1.2), (CX, 16.9, CZ), 3.7, 1.7, .2), k=.5)
c.add(body, 'molten')
SL = [((2.15, 13.2, -2.45), (2.0, 1.5, 1.0)), ((-2.15, 13.1, -2.45), (2.05, 1.6, 1.0)), ((1.3, 10.9, -2.15), (1.2, .9, .8)), ((-1.35, 10.8, -2.15), (1.25, .95, .8)), ((3.5, 11.4, -1.1), (1.0, 1.2, 1.2)), ((-3.5, 11.3, -1.1), (1.0, 1.25, 1.2)),
    ((4.3, 13.4, .4), (1.2, 1.7, 1.9)), ((-4.3, 13.2, .4), (1.2, 1.8, 1.9)), ((3.3, 11.2, 1.5), (1.4, 1.5, 1.5)), ((-3.3, 11.1, 1.5), (1.4, 1.5, 1.5)), ((1.25, 10.9, 2.6), (1.5, 1.5, 1.0)), ((-1.5, 11.1, 2.6), (1.5, 1.7, 1.0)), ((0, 9.7, -1.8), (.8, .6, .7)),
    ((.1, 9.6, 2.2), (1.3, .9, .8)), ((2.5, 12.3, 3.3), (1.7, 1.6, 1.4)), ((-2.3, 12.6, 3.4), (1.7, 1.5, 1.5)), ((.2, 11.9, 4.2), (1.5, 1.6, 1.0)), ((3.9, 12.6, 2.5), (1.1, 1.5, 1.2)), ((-3.9, 12.9, 2.6), (1.1, 1.4, 1.2))]
for i, (p, r) in enumerate(SL): c.add(rock(p, r, 40 + i, 16, .14), tone(), 0)
# cone: steep basalt columns to the rim, a stepped causeway below. Notches at the front let the lava run out.
for i in range(12):
    a = math.radians(i * 30 + 12); s, k = math.sin(a), -math.cos(a); top = [17.0, 18.2, 17.2, 18.7, 17.5, 19.0, 17.8, 18.8, 17.4, 18.5, 18.9, 16.4][i]
    c.add(column((CX + s * 3.45, 11.8 + .9 * ((i * 5) % 3), CZ + k * 3.15), (CX + s * 1.95, top, CZ + k * 1.9), 1.12, 60 + i, .66, .4), TONES[i % 5], 0)
for i in range(11):
    a = math.radians(i * 32 + 32); s, k = math.sin(a), -math.cos(a); c.add(column((CX + s * 3.95, 11.6 + .8 * ((i * 2) % 3), CZ + k * 3.25), (CX + s * 3.05, 14.9 + 1.3 * ((i * 7) % 5) / 4, CZ + k * 2.75), .95, 80 + i, .72, .45), TONES[(i * 3) % 5], 0)
c.cut(cone((CX, 15.9, CZ), (CX, 19.6, CZ), .9, 1.9, .05), 'crust'); finish(c, body, 5, .6)
for i, (p, q, r) in enumerate([((-3.3, 14.3, 1.0), (-5.2, 17.6, 1.9), .5), ((-3.0, 14.4, 2.0), (-4.0, 18.2, 3.0), .42), ((-3.7, 13.8, .4), (-5.9, 16.0, .6), .36), ((-3.2, 14, 2.6), (-5.2, 16.4, 3.7), .34)]):   # purple crystals on one shoulder
    p, q = np.array(p), np.array(q); c.add(column(p, q, r, 100 + i, .8, .1), 'gem', 0).add(cone(tuple(q - .1 * (q - p)), tuple(q + .22 * (q - p)), r * .8, .02, .01), 'gem2', 0); c.paint(cap(tuple(p), tuple(q), r * 1.25), 'gem', .05)

# --- head: small furnace under a heavy stone brow
h = m.seg('Head', 'Chest', (0, 13.0, -2.3), 1900)
h.add(egg((0, 13.6, -3.1), (1.5, 1.35, 1.3)), 'soot')
h.add(rock((0, 14.75, -3.1), (1.75, .8, 1.5), 5, 14, .1), 'rock2')
for f in (1, -1):
    h.add(poly([(0, 1, 0), (0, -1, 0), (0, 0, -1), (0, 0, 1), (1, 0, 0), (-1, 0, 0), (.5 * f, .25, -.83)], (.36, .34, .55, .9, .95, .95, .75), (0, 0, 0), (1, .4, .9)).rot(-8, 0, 20 * f).move(.85 * f, 14.32, -4.05), 'rock', 0)      # brow slabs, angry V
    h.add(rock((1.45 * f, 13.2, -3.5), (.62, .95, .95), 8 + f, 12, .12), 'rock3')              # cheeks
    h.add(column((1.1 * f, 14.9, -3.3), (2.0 * f, 16.4, -3.9), .42, 12 + f, .35, .1), 'rock3')  # stub horns
h.add(rock((0, 13.55, -4.25), (.36, .5, .42), 3, 10, .1), 'rock2')                           # nose
h.cut(box((0, 12.75, -4.0), (2.1, .95, 1.9), .1), 'soot')
for i, x in enumerate((-.72, -.26, .24, .7)): h.add(column((x, 13.45, -4.12), (x * .95, 12.72 - .1 * (i % 2), -4.2), .22, 15 + i, .55, .1), 'ash')
j = m.seg('Jaw', 'Head', (0, 13.0, -2.7), 650)
j.add(poly([(0, 1, 0), (0, -1, .15), (0, 0, -1), (0, 0, 1), (1, -.25, -.1), (-1, -.25, -.1), (.7, 0, -.7), (-.7, 0, -.7), (0, -.7, -.7)], (.42, .7, 1.25, 1.2, 1.45, 1.45, 1.65, 1.65, 1.1), (0, 12.05, -3.45), (1.8, 1, 1.5)), 'rock2')
j.add(rock((0, 11.55, -4.5), (.8, .55, .55), 33, 12, .1), 'rock')
for f in (1, -1): j.add(rock((1.35 * f, 12.0, -3.9), (.5, .62, .8), 34 + f, 12, .1), 'rock3')
for i, x in enumerate((-.95, -.48, .02, .5, .96)): j.add(column((x, 12.3, -4.3 + abs(x) * .25), (x, 13.0 + (.18 if i % 2 else 0), -4.38 + abs(x) * .25), .24, 25 + i, .5, .1), 'ash')
j.cut(box((0, 12.7, -3.2), (1.7, .7, 1.4), .1), 'crust')

# --- arms: boulders on molten joints
def arm(d, f):
    X = lambda x, y, z: (x * f, y, z); q = 200 if f > 0 else 300
    a = m.seg('Arm' + d, 'Chest', X(4.6, 13.7, 0), 1000 if f > 0 else 700, atlas=1)
    core = tube([X(4.6, 13.7, 0), X(5.2, 11.9, 0), X(5.4, 10.2, 0)], [1.25, 1.1, 1.0]); a.add(core, 'molten')
    for i, (p, r) in enumerate([((5.6, 14.5, 0), (2.1, 1.55, 2.1)), ((6.5, 12.9, -.2), (1.1, 1.3, 1.5)), ((5.2, 12.4, -1.1), (.95, 1.15, .75)), ((5.3, 12.2, 1.15), (1.0, 1.2, .75)), ((6.25, 11.4, .1), (.6, .75, .95)), ((4.45, 11.7, 0), (.5, .9, .8))]): a.add(rock(X(*p), r, q + i, 15, .13), tone())
    finish(a, core, 7, .9)
    if f > 0:                                                                                   # a watchtower it tore out of the fortress still stands on its shoulder
        T = lambda sh: sh.rot(-4, 0, -14, (6.0, 15.2, .2)); tx, tz = 6.0, .2; T0 = T; T = lambda sh: T0(sh.move(-6, -15, -.2).scale(1.22).move(6, 15, .2))
        a.add(T(cone((tx, 14.8, tz), (tx, 17.6, tz), 1.0, .86, .03)), 'brick').add(T(cone((tx, 17.5, tz), (tx, 17.95, tz), .92, 1.16, .03)), 'brick2')
        a.add(T(around(box((tx, 18.2, tz - .95), (.42, .6, .3), .03), 7, (tx, 0, tz)).cut(half((1, .6, .3), 16.0), .01)), 'brick'); a.cut(T(cyl((tx, 17.7, tz), (tx, 19, tz), .74)), 'soot')
        for w in (-65, 25, 115): a.cut(T(box((tx, 16.6, tz - .95), (.3, .62, .5), .1).rot(0, w, 0, (tx, 0, tz))), 'hot', .01)
        a.paint(lambda P: stripes(1.9, 'y', .16)(P) * T(cone((tx, 14.6, tz), (tx, 17.5, tz), 1.1, 1.0)).f(P).__lt__(.05), 'brick2')
        a.add(T(prism([(5.55, 17.4), (6.5, 17.4), (6.5, 15.0), (6.27, 15.35), (6.03, 14.8), (5.8, 15.3), (5.55, 15.0)], -1.02, -.82, .02)), 'cloth', .01).add(T(box((6.02, 17.42, -.95), (1.2, .14, .2), .04)), 'gold'); a.paint(T(box((6.02, 16.5, -1.05), (.42, .42, .1), .01).rot(0, 0, 45, (6.02, 16.5, -1.05))), 'gold', .02)
    b = m.seg('Fore' + d, 'Arm' + d, X(5.4, 10.2, 0), 1550, atlas=1)
    core = cap(X(5.4, 9.8, 0), X(5.3, 5.2, -.2), 1.0, 1.0); b.add(core, 'molten')
    if f > 0:                                                                                   # right: one enormous boulder
        for i, (p, r) in enumerate([((6.0, 7.8, -.1), (1.45, 1.75, 2.0)), ((4.65, 7.9, -.3), (1.05, 1.5, 1.6)), ((5.4, 7.7, 1.3), (1.5, 1.6, .95)), ((5.3, 7.5, -1.6), (1.4, 1.4, .85))]): b.add(rock(X(*p), r, q + 40 + i, 16, .14), ['rock', 'rock3', 'rock2', 'rock2'][i])
    else:                                                                                       # left: gauntlet of columns
        for i in range(9):
            w = math.radians(i * 40); x, z = math.sin(w), math.cos(w); b.add(column(X(5.35 + x * 1.35, 5.9, -.2 + z * 1.45), X(5.4 + x * 1.75, 8.9 + 1.0 * ((i * 5) % 4) / 3, -.1 + z * 1.85), .6, q + 50 + i, 1.1, .5), TONES[i % 5])
    for i, w in enumerate((20, 95, 170, 245, 320)): b.add(rock(X(5.4 + 1.15 * math.sin(math.radians(w)), 9.75 + .2 * (i % 2), 1.15 * math.cos(math.radians(w))), (.55, .5, .55), q + 95 + i, 11, .1), TONES[i])
    b.add(rock(X(5.2, 4.95, -.15), (1.5, 1.05, 1.65), q + 60, 14, .1), 'rock')
    for i, z in enumerate((-1.35, -.47, .42, 1.25)):                                              # knuckles and curled fingers
        b.add(rock(X(5.9, 4.45, z), (.82, .8, .52), q + 62 + i, 12, .08), TONES[i]).add(rock(X(5.5, 3.45, z), (.7, .62, .49), q + 70 + i, 11, .08), TONES[i + 1]).add(rock(X(4.6, 3.6, z), (.55, .55, .46), q + 80 + i, 11, .08), 'rock3')
    b.add(rock(X(4.4, 4.6, -1.5), (.6, .9, .6), q + 90, 11, .1), 'rock2'); finish(b, core, 9, .8)
    g = m.seg('Glow' + d, 'Fore' + d, X(5.4, 10.2, 0), 300, glow='#ff6a1a'); g.add(cap(X(5.4, 10.2, 0), X(5.3, 5.4, -.2), 1.22, 1.3), 'hot').add(egg(X(5.35, 4.15, -.05), (.95, .75, 1.45)), 'hot', .1)
arm('R', 1); arm('L', -1)

# --- legs: short pillars
def leg(d, f):
    X = lambda x, y, z: (x * f, y, z); q = 400 if f > 0 else 500
    a = m.seg('Leg' + d, 'Torso', X(1.9, 7.7, .3), 560, atlas=1); core = cap(X(1.9, 7.6, .3), X(2.15, 5.0, .1), 1.25, 1.0); a.add(core, 'molten')
    for i, (p, r) in enumerate([((2.15, 6.4, -.85), (1.0, 1.35, .7)), ((2.95, 6.5, .4), (.65, 1.4, 1.1)), ((2.0, 6.3, 1.3), (1.0, 1.4, .65)), ((1.15, 6.0, .2), (.45, 1.1, .9))]): a.add(rock(X(*p), r, q + i, 14, .12), tone())
    finish(a, core, 11, .9)
    b = m.seg('Shin' + d, 'Leg' + d, X(2.15, 4.6, .1), 640, atlas=1); core = cap(X(2.15, 4.3, .1), X(2.2, 1.6, .3), .9, .9); b.add(core, 'molten'); g = m.seg('Knee' + d, 'Shin' + d, X(2.15, 4.6, .1), 200, glow='#ff6a1a'); g.add(cap(X(2.15, 4.6, .1), X(2.2, 1.9, .3), 1.12, 1.12), 'hot')
    b.add(rock(X(2.15, 4.75, -.95), (.85, .9, .55), q + 10, 12, .1), 'rock2')
    for i in range(7):
        w = math.radians(i * 360 / 7 + 10); x, z = math.sin(w), -math.cos(w); b.add(column(X(2.2 + x * 1.15, 1.2, .3 + z * 1.15), X(2.2 + x * 1.12, 3.5 + .8 * ((i * 3) % 4) / 3, .25 + z * 1.12), .56, q + 20 + i, .9, .4), TONES[(i + 1) % 5])
    finish(b, core, 12, .9)
    o = m.seg('Foot' + d, 'Shin' + d, X(2.2, 1.35, .3), 440, atlas=1)
    o.add(rock(X(2.2, 1.0, .35), (1.5, 1.1, 1.6), q + 30, 16, .06).meet(half((0, -1, 0), 0), .01), 'rock3')
    for i, (x, z, r) in enumerate(((1.25, -1.2, .62), (2.2, -1.5, .72), (3.15, -1.15, .62))): o.add(rock(X(x, .55, z), (r, .75, 1.05), q + 32 + i, 13, .06).meet(half((0, -1, 0), 0), .01), TONES[i])
leg('R', 1); leg('L', -1)

# --- lava light
g = m.seg('Core', 'Chest', (0, 12.4, .3), 700, glow='#ff6a1a'); g.add(body.grow(.07), 'hot')
g = m.seg('Crater', 'Chest', (CX, 16.9, CZ), 520, glow='#ffc22e'); g.add(egg((CX, 17.1, CZ), (1.6, .7, 1.6)), 'hot')
g.add(curve([(CX - .3, 17.4, CZ - 1.2), (CX - .5, 17.0, CZ - 2.2), (CX - .7, 15.6, CZ - 2.9), (CX - .7, 14.6, CZ - 3.6)], [.6, .5, .42, .25], 8), 'hot', .1)
g = m.seg('Face', 'Head', (0, 13.6, -3.4), 420, glow='#ffd23a')
for f in (1, -1): g.add(poly([(0, 1, 0), (0, -1, 0), (0, 0, -1), (0, 0, 1), (1, 0, 0), (-1, 0, 0), (.6 * f, -.8, 0)], (.17, .2, .2, .3, .42, .42, .36), (0, 0, 0), (.5, .3, .4)).rot(0, 0, 20 * f).move(.72 * f, 13.72, -4.28), 'hot')
g.add(egg((0, 12.85, -3.5), (1.05, .6, .8)), 'hot')
g.add(curve([(0, 14.6, -4.62), (.12, 15.0, -4.5), (-.1, 15.35, -4.1), (.05, 15.55, -3.6)], [.12, .2, .2, .1], 6), 'hot')
# --- rocks circling the crater, held up by heat
for d, L in (('R', [((6.6, 16.2, 4.0), .75), ((5.0, 18.2, 4.4), .45), ((8.2, 15.2, 2.7), .4), ((8.6, 17.4, 2.4), .3)]), ('L', [((-6.6, 16.0, 2.0), .5), ((-7.0, 14.3, 2.8), .7), ((-6.1, 17.6, 3.3), .35)])):
    s = m.seg('Rocks' + d, 'Chest', tuple(np.mean([p for p, _ in L], 0)), 230, atlas=1)
    for i, (p, r) in enumerate(L): s.add(rock(p, (r, r * 1.15, r), 600 + i + ord(d), 12, .12), TONES[i]); s.paint(cracks(1.0, .12, 14), 'vein')

# --- clips ------------------------------------------------------------------------------------------
from bossrig import gait, merge, unit
N = dict(T='Torso', C='Chest', H='Head', J='Jaw', AR='ArmR', AL='ArmL', FR='ForeR', FL='ForeL', R='@R', L='@L', RR='RocksR', RL='RocksL', K='Crater', E='Face', O='Core')
def P(**k): return {N[a]: tuple(v) for a, v in k.items()}
IDLE = P(T=(-7, 6, 0, 0, -.75, .3), C=(-7, 4, 0), H=(10, -6, 0), J=(-4, 0, 0), AR=(16, 0, 11), AL=(24, 0, -12), FR=(26, 0, -4), FL=(20, 0, 6), R=(.5, 0, .5, 0, -12, 0), L=(-.5, 0, -.7, 0, 10, 0), RR=(0, 0, 0), RL=(0, 0, 0), K=(0, 0, 0), E=(0, 0, 0), O=(0, 0, 0))
rig = Rig(m, sole=(-2.6, 1.7), wrist=(5.35, 2.85, -.1), base=IDLE)
def fists(p, r=None, l=None, pole=(.8, .2, 1)):
    """Put the fist bottoms on world points."""
    p = {**p}
    for d, t in (('R', r), ('L', l)):
        if t is not None: p['Arm' + d], p['Fore' + d] = rig.reach(p, d, t, pole)
    return p
LAG = dict(Head=.07, ForeR=.10, ForeL=.13, RocksR=.22, RocksL=.27, Jaw=.03); SH = lambda t0, t1, a=1., hz=22: (t0, t1, hz, True, dict(Torso=(1.2 * a, .5 * a, 1.0 * a, .10 * a, .12 * a, 0), Chest=(1.2 * a, 0, 1.0 * a), Head=(2 * a, 1 * a, 1 * a)))
TREM = lambda t0, t1, a=1.: (t0, t1, 24, False, dict(Chest=(.7 * a, .5 * a, .6 * a), Head=(1.0 * a, 1.0 * a, 1.0 * a), Jaw=(2.5 * a, 0, 0), ArmR=(1.2 * a, 0, 1.2 * a), ArmL=(1.2 * a, 0, 1.2 * a), RocksR=(9 * a, 9 * a, 9 * a, .15 * a, .15 * a, .15 * a), RocksL=(9 * a, 9 * a, 9 * a, .15 * a, .15 * a, .15 * a)))

rig.clip('idle', 3.2, [(0, 'spline', IDLE),
    (.9, 'spline', P(T=(-6, 5, 1.2, .12, -.62, .3), C=(-4, 2, 1), H=(7, -2, 2), J=(-9, 0, 0), AR=(14, 0, 14), AL=(21, 0, -15), FR=(28, 0, -4), FL=(24, 0, 6), RR=(0, 40, 14, .1, .5, 0), RL=(12, -30, 0, 0, -.3, .1), K=(0, 0, 0, 0, .3, 0))),
    (2.1, 'spline', P(T=(-8, 7, -1.2, -.12, -.92, .3), C=(-9, 5, -1), H=(12, -12, -2), J=(-3, 0, 0), AR=(19, 0, 9), AL=(27, 0, -10), FR=(23, 0, -4), FL=(17, 0, 6), RR=(10, 10, -10, 0, -.4, .1), RL=(-10, 25, 12, -.1, .4, 0), K=(0, 0, 0, 0, -.25, 0))),
    (3.2, 'spline', IDLE)], loop=True, lag=dict(Head=.12, ArmR=.1, ArmL=.16, ForeR=.24, ForeL=.3))

W = 1.7; G = gait(rig, W, 7.5, duty=.6, lift=1.5, wide=.25, splay=8, roll=34, strike=14, z0=.1)
w0 = P(T=(-9, 11, -2, -.15, -1.15, 0), C=(-8, -19, 3), H=(12, 8, -1), J=(-10, 0, 0), AR=(-14, 0, 5), AL=(42, 0, -3), FR=(18, 0, 0), FL=(34, 0, 0), RR=(0, 0, 0, 0, -.2, 0), RL=(0, 0, 0, 0, .3, 0))
rig.clip('walk', W, merge(G, [(0, 'spline', w0),
    (.13 * W, 'spline', P(T=(-12, 8, 3, .35, -1.45, 0), C=(-10, -13, -4), H=(15, 5, 2), J=(-4, 0, 0), RR=(0, 0, 0, 0, -.5, 0))),
    (.32 * W, 'spline', P(T=(-8, 0, 4, .62, -.72, 0), C=(-7, 0, -6), H=(10, 0, 2), AR=(12, 0, 6), AL=(14, 0, -5), FR=(26, 0, 0), FL=(24, 0, 0), RR=(0, 60, 0, 0, .4, 0))),
    (.5 * W, 'spline', P(T=(-9, -11, 2, .1, -1.15, 0), C=(-8, 17, -2), H=(12, -8, 1), J=(-9, 0, 0), AR=(36, 0, 3), AL=(-10, 0, -5), FR=(32, 0, 0), FL=(16, 0, 0), RL=(0, 0, 0, 0, -.4, 0))),
    (.63 * W, 'spline', P(T=(-13, -8, -4, -.4, -1.5, 0), C=(-11, 11, 5), H=(17, -5, -3), J=(-4, 0, 0))),
    (.82 * W, 'spline', P(T=(-8, 0, -4, -.68, -.75, 0), C=(-7, 0, 6), H=(10, 0, -2), AR=(8, 0, 5), AL=(18, 0, -5), FR=(24, 0, 0), FL=(28, 0, 0), RR=(0, 180, 0, 0, .3, 0), RL=(0, 120, 0, 0, .5, 0))),
    (W, 'spline', {**w0, 'RocksR': (0, 360, 0, 0, -.2, 0), 'RocksL': (0, 360, 0, 0, .3, 0)})]), loop=True, events={'step': .03, 'step2': .5 * W + .03}, lag=dict(Head=.05, ForeR=.10, ForeL=.10, ArmR=.04, ArmL=.04), fps=24)

# quick backhand with the right boulder
rig.clip('attack', 1.0, [
    (.36, 'out', P(T=(-2, -24, -2, .5, -1.0, .8), C=(2, -30, -5), H=(4, 34, 0), J=(-18, 0, 0), AR=(-20, 0, 66), AL=(48, 0, -10), FR=(62, 0, 0), FL=(40, 0, 0), RR=(0, 60, 0, .3, .5, .6))),
    (.44, 'smooth', P(T=(-2, -26, -2, .52, -1.0, .85), C=(3, -32, -5), AR=(-22, 0, 68))),
    (.56, 'in', P(T=(-16, 20, 2, -.3, -1.7, -1.0), C=(-14, 26, 4), H=(18, -30, 0), J=(-4, 0, 0), AR=(74, 30, 26), AL=(-14, 0, -26), FR=(16, 0, 0), FL=(24, 0, 0), RR=(0, 160, 0, -.4, -.3, -.6))),
    (.68, 'out', P(T=(-17, 26, 3, -.4, -1.8, -1.1), C=(-15, 34, 5), H=(18, -36, 0), AR=(66, 52, 22), AL=(-18, 0, -28))),
    (1.0, 'smooth', {**IDLE, 'RocksR': (0, 360, 0)})], events={'hit': .54}, lag=dict(ForeR=.03, ForeL=.05), shake=[SH(.56, .8, .8)])
rig.clip('hit', .3, [(.08, 'out', P(T=(3, 2, 2, 0, -.7, .55), C=(5, 8, 3), H=(20, -12, 5), J=(-16, 0, 0), AR=(4, 0, 22), AL=(10, 0, -26), RR=(20, 0, 20, .4, .3, .5), RL=(0, 30, 20, -.4, .3, .5))), (.3, 'smooth', IDLE)])

ROAR0 = P(T=(-22, 0, 0, 0, -2.3, .6), C=(-26, 0, 0), H=(-14, 0, 0), J=(0, 0, 0), AR=(34, 0, -8), AL=(38, 0, 8), FR=(74, 0, 0), FL=(70, 0, 0), RR=(0, 60, 0, -1.2, -1.8, -.6), RL=(0, -60, 0, 1.2, -1.6, -.6), K=(0, 0, 0, 0, -1.6, 0))
ROAR1 = P(T=(9, -4, 0, 0, -.35, -.3), C=(17, -4, 2), H=(20, 4, -4), J=(-34, 0, 0), AR=(-24, 0, 66), AL=(-18, 0, -74), FR=(48, 0, 0), FL=(40, 0, 0), RR=(0, 240, 30, 1.6, 2.4, .4), RL=(30, -240, 0, -1.6, 2.6, .4), K=(0, 0, 0, 0, 1.0, 0))
ROAR2 = P(T=(5, 5, 1, 0, -.5, -.3), C=(12, 6, -3), H=(24, -10, 6), J=(-38, 0, 0), AR=(-16, 0, 58), AL=(-10, 0, -64), FR=(56, 0, 0), FL=(50, 0, 0), RR=(0, 330, 0, 1.2, 1.8, 0), RL=(0, -330, 20, -1.2, 2.0, 0), K=(0, 0, 0, 0, .7, 0))
END = {**IDLE, 'RocksR': (0, 360, 0), 'RocksL': (0, -360, 0)}
rig.clip('roar', 2.0, [(.45, 'out', ROAR0), (.52, 'smooth', ROAR0), (.68, 'back', ROAR1), (1.35, 'smooth', ROAR2), (2.0, 'smooth', END)], events={'roar': .62}, lag=dict(ForeR=.05, ForeL=.07, RocksR=.1, RocksL=.12), shake=[TREM(.7, 1.45)])

UP = P(T=(8, 0, 0, 0, -.4, .5), C=(18, 0, 0), H=(4, 0, 0), J=(-26, 0, 0), AR=(158, 0, 12), AL=(152, 0, -14), FR=(38, 0, 0), FL=(44, 0, 0), RR=(0, 120, 0, .2, 2.6, 0), RL=(0, -100, 0, -.2, 2.9, 0), K=(0, 0, 0, 0, .6, 0))
DOWN = fists(P(T=(-36, 0, 0, 0, -3.0, .6), C=(-24, 0, 0), H=(38, 0, 0), J=(-6, 0, 0), RR=(0, 200, 0, .4, -2.2, -1), RL=(0, -200, 0, -.4, -2.2, -1), K=(0, 0, 0, 0, -.6, 0), R=IDLE['@R'], L=IDLE['@L']), (3.6, .6, -8.6), (-3.4, .6, -8.9))
REB = fists({**DOWN, **P(T=(-33, 0, 2, 0, -2.75, .6), C=(-20, 2, 1), H=(34, 0, 3), RR=(0, 220, 0, .8, 1.8, -.4), RL=(0, -220, 0, -.8, 2.2, -.4), K=(0, 0, 0, 0, 1.2, 0))}, (3.6, .6, -8.6), (-3.4, .6, -8.9))
PULL = P(T=(-24, 3, 0, 0, -1.8, .5), C=(-16, 2, 0), H=(24, -3, 0), J=(-4, 0, 0), AR=(52, 0, 22), AL=(48, 0, -20), FR=(30, 0, 0), FL=(38, 0, 0), RR=(0, 300, 0, .4, .6, 0), RL=(0, -300, 0, -.4, .4, 0), K=(0, 0, 0))
rig.clip('slam', 2.2, [(.25, 'smooth', P(T=(-14, 0, 0, 0, -1.7, .5), C=(-16, 0, 0), H=(10, 0, 0), AR=(-6, 0, 22), AL=(0, 0, -24), FR=(40, 0, 0), FL=(40, 0, 0))), (.85, 'out', UP), (.97, 'smooth', {**UP, **P(T=(10, 0, 0, 0, -.3, .6), C=(20, 0, 0))}), (1.12, 'in', DOWN), (1.26, 'out', REB), (1.5, 'smooth', REB), (1.8, 'smooth', PULL), (2.2, 'smooth', END)],
    events={'hit': 1.12}, lag=dict(RocksR=.12, RocksL=.15), shake=[SH(1.13, 1.5, 1.2)])

# shoulder first: digs in, then thunders forward
RUSH = P(T=(-34, -14, 4, 0, -2.0, -.8), C=(-20, -26, 6), H=(42, 30, 0), J=(-30, 0, 0), AR=(38, 0, 26), AL=(-62, 0, -26), FR=(74, 0, 0), FL=(14, 0, 0), R=(.4, .9, -4.4, 10, 0, 0), L=(-.4, .0, 3.4, -38, 0, 0), RR=(0, 0, 0, 0, .4, 2.6), RL=(0, 0, 0, 0, .8, 3.0), K=(0, 0, 0, 0, .7, .3))
rig.clip('charge', 1.4, [(.3, 'smooth', P(T=(-4, -8, 0, 0, -.8, 1.2), C=(4, -8, 0), H=(4, 14, 0), J=(-20, 0, 0), AR=(20, 0, 40), AL=(20, 0, -40), FR=(60, 0, 0), FL=(60, 0, 0), R=(.5, 1.5, -1.0, 0, -12, 0))),
    (.42, 'in', P(R=(.5, 0, -1.2, 0, -12, 0))), (.75, 'out', P(T=(-26, -16, 3, 0, -2.6, 2.0), C=(-24, -22, 4), H=(34, 30, 0), J=(-8, 0, 0), AR=(30, 0, 14), AL=(-58, 0, -24), FR=(84, 0, 0), FL=(30, 0, 0), R=(.5, 0, -1.2, 0, -12, 0), L=(-.5, 0, 1.6, -12, 10, 0), RR=(0, 0, 0, 0, -.6, -.8), RL=(0, 0, 0, 0, -.6, -.8))),
    (.95, 'smooth', P(T=(-28, -18, 3, 0, -2.75, 2.3), C=(-26, -24, 4), R=(.5, 0, -1.2, 0, -12, 0), L=(-.5, 0, 1.6, -12, 10, 0))), (1.1, 'in', RUSH), (1.22, 'out', {**RUSH, **P(T=(-37, -16, 4, 0, -2.1, -1.0))}), (1.4, 'smooth', RUSH)], events={'step': .42, 'hit': 1.0}, shake=[SH(.43, .7, .6), TREM(.76, .95, .8)])

# bends down and lets the mountain erupt
rig.clip('rain', 2.2, [(.55, 'out', {**ROAR0, **P(T=(-24, 0, 0, 0, -2.6, .6), C=(-30, 0, 0), AR=(44, 0, 10), AL=(48, 0, -10), RR=(0, 120, 0, -1.6, .4, -.4), RL=(0, -120, 0, 1.6, .6, -.4))}), (.92, 'smooth', {**ROAR0, **P(T=(-26, 0, 0, 0, -2.8, .6), C=(-34, 0, 0), AR=(48, 0, 14), AL=(52, 0, -14), K=(0, 0, 0, 0, -2.2, 0), RR=(0, 180, 0, -1.8, 1.2, 0), RL=(0, -180, 0, 1.8, 1.4, 0))}),
    (1.08, 'back', P(T=(-6, 0, 0, 0, -.2, .2), C=(2, 0, 0), H=(30, 0, 0), J=(-36, 0, 0), AR=(136, 0, 40), AL=(130, 0, -44), FR=(22, 0, 0), FL=(28, 0, 0), RR=(0, 260, 40, 1.4, 5.5, 0), RL=(40, -260, 0, -1.4, 6.0, 0), K=(0, 0, 0, 0, 1.9, 0))),
    (1.6, 'smooth', P(T=(-5, 4, 1, 0, -.4, .2), C=(3, 4, -2), H=(32, -8, 3), J=(-30, 0, 0), AR=(128, 0, 50), AL=(134, 0, -48), FR=(30, 0, 0), FL=(24, 0, 0), RR=(0, 320, 0, .8, 3, 0), RL=(0, -320, 0, -.8, 3.4, 0), K=(0, 0, 0, 0, 1.0, 0))), (2.2, 'smooth', END)], events={'hit': 1.05}, lag=dict(ForeR=.05, ForeL=.08), shake=[TREM(.5, .92, .8), TREM(1.1, 1.7)])
# stirs the ground and lifts it
S0 = fists(P(T=(-34, 8, -3, 0, -2.8, .6), C=(-22, 6, 0), H=(30, -8, 0), J=(-6, 0, 0), RR=(0, 100, 0, .2, -1.6, -.6), RL=(0, -100, 0, -.2, -1.6, -.6), K=(0, 0, 0, 0, -.8, 0), R=IDLE['@R'], L=IDLE['@L']), (5.6, .7, -7.2), (-5.0, .7, -7.8), (1, .2, .8))
rig.clip('summon', 2.2, [(.5, 'smooth', S0), (.85, 'smooth', fists({**S0, **P(T=(-35, 4, 2, 0, -2.9, .6))}, (4.4, .7, -8.4), (-4.2, .7, -8.2), (1, .2, .8))),
    (1.15, 'back', P(T=(4, 0, 0, 0, -.3, .3), C=(12, 0, 0), H=(16, 0, 0), J=(-30, 0, 0), AR=(84, 0, 46), AL=(88, 0, -50), FR=(52, 0, 0), FL=(56, 0, 0), RR=(0, 220, 0, .6, 3.4, -1), RL=(0, -220, 0, -.6, 3.6, -1), K=(0, 0, 0, 0, .9, 0))), (1.6, 'smooth', P(T=(2, 3, 1, 0, -.5, .3), C=(9, 3, 0), H=(17, -6, 0), J=(-22, 0, 0), AR=(92, 0, 42), AL=(94, 0, -46), FR=(56, 0, 0), FL=(58, 0, 0))), (2.2, 'smooth', END)], events={'hit': 1.1}, shake=[TREM(.5, .85, .8), TREM(1.2, 1.65, .7)])

# --- pieces moved in world space: assembly (intro) and collapse (death)
from scipy.spatial.transform import Rotation as Ro, Slerp
BODY = [n for n in m.segs if not m.segs[n].glow]
def scatter(pose, away, w):
    """away[seg] = (pivot position, orientation) in the world; w[seg] = 1 fully in place, 0 fully away. Returns a pose."""
    A = m.world({b: v for b, v in pose.items() if b[0] != '@'}); out = {}; G = {}
    for n, s in m.segs.items():
        R, T = A[n]; p = s.pivot.astype(float); pw = R @ p + T; k = w.get(n, 1)
        if n in away and k < 1:
            q, o = away[n][:2]; e = k * k * (3 - 2 * k); up = away[n][2] if len(away[n]) > 2 else 0; R0 = rotm(o).astype(float)
            R = Slerp([0, 1], Ro.from_matrix([R0, R]))(e).as_matrix(); pw = np.array(q, float) * (1 - e) + pw * e + np.array([0, up * math.sin(math.pi * e), 0])
        elif s.parent in G and s.parent is not None and w.get(s.parent, 1) < 1:                    # rides along with its parent
            v = np.asarray(pose.get(n, np.zeros(6)), float); PR, PT = G[s.parent]; R = PR @ rotm(v[:3]); pw = PR @ (p + v[3:6]) + PT
        G[n] = (R, pw - R @ p)
    last = scatter.last
    for n, s in m.segs.items():
        R, T = G[n]; p = s.pivot.astype(float); pw = R @ p + T
        if s.parent is None: L, off = R, pw - p
        else: PR, PT = G[s.parent]; L, off = PR.T @ R, PR.T @ (pw - PT) - p
        e = euler(L, last.get(n)); last[n] = e; out[n] = np.r_[e, off]
    return out
scatter.last = {}
HEAP = dict(Chest=((.4, -2.6, 1.2), (6, 20, 7)), Torso=((0, -7, 1), (0, 0, 0)), Head=((3.2, 1.2, -5.8), (-20, 40, 100), 5), Jaw=((-2.6, .5, -7.4), (10, 60, 175), 5),
    ArmR=((6.2, 1.9, -1.6), (70, -30, 40), 3), ArmL=((-7.0, 1.6, 2.4), (100, 30, 20), 3), ForeR=((7.4, 1.8, 4.6), (90, 40, 0), 3), ForeL=((-5.6, 1.7, -2.6), (90, -70, 0), 3),
    LegR=((4.4, 1.2, 6.0), (90, 20, 0), 1), LegL=((-4.6, 1.2, 5.2), (90, -50, 0), 1), ShinR=((2.8, 1.3, -4.4), (90, 80, 0), 1), ShinL=((-3.2, 1.3, -4.9), (90, 120, 30), 1), FootR=((6.6, .9, -4.6), (0, 40, 0), 1.5), FootL=((-7.2, .9, -3.0), (0, -70, 0), 1.5),
    RocksR=((4.6, .4, -7.0), (0, 0, 60), 4), RocksL=((-7.6, .3, 1.0), (0, 50, 0), 4))
WHEN = dict(FootR=(.95, 1.3), FootL=(1.02, 1.4), ShinR=(1.05, 1.45), ShinL=(1.14, 1.54), LegR=(1.18, 1.6), LegL=(1.25, 1.68), Torso=(1.2, 1.75), Chest=(.8, 1.85), ArmR=(1.45, 1.92), ArmL=(1.55, 2.02), ForeR=(1.68, 2.12), ForeL=(1.78, 2.22), Head=(1.9, 2.3), Jaw=(2.02, 2.42), RocksR=(2.0, 2.6), RocksL=(1.9, 2.55))
STAND = P(T=(-20, 6, 0, 0, -2.4, .6), C=(-24, 4, 0), H=(-22, -4, 0), J=(0, 0, 0), AR=(30, 0, 8), AL=(34, 0, -8), FR=(18, 0, 0), FL=(16, 0, 0), R=IDLE['@R'], L=IDLE['@L'], K=(0, 0, 0, 0, -2.4, 0), E=(0, 0, 0, 0, 0, 1.1), O=(0, 0, 0), RR=(0, 0, 0), RL=(0, 0, 0))
def assemble(t, pose):
    if t >= 2.62: return pose
    w = {n: min(1, max(0, (t - a) / (b - a))) for n, (a, b) in WHEN.items()}; w = {n: x ** 1.35 for n, x in w.items()}
    r = min(1, max(0, (t - .55) / .3)) * .10; rng = np.random.default_rng(int(t * 1000))                     # the heap trembles before it moves
    away = {n: (np.array(v[0]) + (rng.uniform(-r, r, 3) if w[n] == 0 else 0), v[1], *v[2:]) for n, v in HEAP.items()}; pose = dict(pose)
    dark = 1 - min(1, max(0, (t - .3) / .55)) ** 2                                               # lava light rises inside the stones
    out = scatter(pose, away, w)
    for g in ('Core', 'GlowR', 'GlowL', 'KneeR', 'KneeL'):
        R, T = m.world(out)[m.segs[g].parent]; out[g] = np.r_[0, 0, 0, R.T @ np.array([0, -9 * dark, 0])]
    if t < 2.3: R, T = m.world(out)['Head']; out['Face'] = np.r_[0, 0, 0, R.T @ np.array([0, -14, 0])]
    return out
C0 = P(T=(-25, 0, 0, 0, -3.0, .9), C=(-32, 0, 0), H=(-26, 0, 0), J=(0, 0, 0), AR=(44, 0, -14), AL=(48, 0, 16), FR=(82, 0, 0), FL=(78, 0, 0), RR=(0, 90, 0, -1.5, -2.2, -.8), RL=(0, -90, 0, 1.5, -2, -.8), K=(0, 0, 0, 0, -3.0, 0), E=(0, 0, 0))
BIG = {**ROAR1, **P(T=(12, 0, 0, 0, -.1, -.3), C=(22, 0, 0), AR=(-20, 0, 92), AL=(-14, 0, -98), FR=(36, 0, 0), FL=(30, 0, 0), RR=(0, 250, 40, 2.4, 4.5, .4), RL=(40, -250, 0, -2.4, 4.8, .4), K=(0, 0, 0, 0, 1.9, 0))}
HERO = P(T=(-5, 14, 0, .2, -.7, .2), C=(3, 10, 0), H=(2, -20, 0), J=(-12, 0, 0), AR=(8, 0, 28), AL=(30, 0, -26), FR=(48, 0, 0), FL=(58, 0, 0), RR=(0, 350, 0, .3, .5, 0), RL=(0, -350, 0, -.3, .6, 0), K=(0, 0, 0, 0, .3, 0))
rig.base = STAND
rig.clip('intro', 7.0, [(.8, 'smooth', {**STAND, **P(T=(-24, 6, 0, 0, -3.3, .6))}), (1.8, 'smooth', {**STAND, **P(T=(-24, 6, 0, 0, -3.3, .6))}), (2.45, 'smooth', {**STAND, **P(T=(-12, 2, 0, 0, -1.5, .5), C=(-14, 0, 0))}), (2.55, 'smooth', P(E=(0, 0, 0, 0, 0, 1.1))),
    (2.9, 'out', C0), (3.2, 'linear', C0), (3.33, 'back', BIG), (3.8, 'smooth', {**ROAR2, **P(AR=(-12, 0, 80), AL=(-6, 0, -86), K=(0, 0, 0, 0, 1.6, 0))}), (4.2, 'smooth', {**BIG, **P(AR=(-10, 0, 70), AL=(-6, 0, -74), J=(-24, 0, 0), RR=(0, 300, 0, 1, 2, 0), RL=(0, -300, 0, -1, 2, 0), K=(0, 0, 0, 0, .8, 0))}),
    (4.75, 'smooth', UP), (4.86, 'smooth', {**UP, **P(T=(12, 0, 0, 0, -.2, .6), C=(22, 0, 0))}), (5.0, 'in', DOWN), (5.14, 'out', REB), (5.6, 'smooth', REB), (6.15, 'smooth', HERO), (6.7, 'smooth', {**HERO, **P(T=(-6, 12, 0, .2, -.8, .2), H=(4, -18, 0))}), (7.0, 'smooth', END)],
    events={'rise': .8, 'step': 1.3, 'land': 1.75, 'burst': 3.2, 'roar': 3.35, 'signature': 5.0}, shake=[TREM(2.9, 3.2, .5), TREM(3.36, 4.2, 1.1), SH(5.01, 5.6, 1.4)], dense=assemble)
rig.base = IDLE
# the fire goes out, joints let go, the pieces drop
FALL = dict(Head=((.8, 1.3, -8.0), (-30, 60, 80), 1.5), Jaw=((-1.6, .6, -8.6), (20, -40, 170), 1), ArmR=((7.2, 1.7, -2.2), (80, -40, 30), 0), ArmL=((-7.4, 1.6, -1.0), (80, 40, -30), 0), ForeR=((8.2, 1.7, -4.4), (90, 60, 0), 0), ForeL=((-8.0, 1.6, -4.0), (90, -40, 0), 0), RocksR=((8.6, .4, 2.0), (90, 0, 60), 0), RocksL=((-8.8, .3, 1.0), (0, 90, 50), 0),
    Chest=((.3, -1.0, -1.8), (-26, 12, 10), 0), Torso=((0, 1.6, 1.2), (-30, 20, 0), 0), LegR=((3.4, 1.4, 1.6), (70, -40, 0), 0), LegL=((-3.2, 1.4, 1.8), (70, 50, 0), 0), ShinR=((3.0, 1.4, 3.4), (80, 60, 0), 0), ShinL=((-3.4, 1.3, 3.6), (80, -70, 0), 0))
FW = dict(ArmR=(1.0, 1.5), ForeR=(.95, 1.45), ArmL=(1.12, 1.6), ForeL=(1.08, 1.55), Head=(1.3, 1.75), Jaw=(1.25, 1.72), Chest=(1.1, 1.55), Torso=(1.1, 1.5), LegR=(1.1, 1.45), LegL=(1.14, 1.5), ShinR=(1.1, 1.45), ShinL=(1.12, 1.5), RocksR=(.85, 1.3), RocksL=(.9, 1.35))
def collapse(t, pose):
    pose = dict(pose); w = {n: 1 - min(1, max(0, (t - a) / (b - a))) ** 2 for n, (a, b) in FW.items()}; 
    def inv(e): return .5 - math.sin(math.asin(1 - 2 * min(1, max(0, e))) / 3)                      # undo the smoothstep inside scatter: free fall
    k = max(0, (t - 1.75) / 1.25); sink = 10.5 * k ** 2.2
    out = scatter(pose, FALL, {n: inv(x) for n, x in w.items()}); out['Torso'] = out['Torso'] - np.array([0, 0, 0, 0, sink, 0])
    for g in ('Core', 'GlowR', 'GlowL', 'KneeR', 'KneeL'):
        R, T = m.world(out)[m.segs[g].parent]; d = min(1, max(0, (t - 1.3) / .7)); out[g] = np.r_[0, 0, 0, R.T @ np.array([0, -4.5 * d, 0])]
    return out
scatter.last = {}
rig.clip('death', 3.0, [(.14, 'out', P(T=(6, 8, 3, .2, -.5, .8), C=(12, 10, 4), H=(28, -14, 8), J=(-34, 0, 0), AR=(10, 0, 50), AL=(20, 0, -56), FR=(40, 0, 0), FL=(40, 0, 0), RR=(0, 60, 40, 1, 1, .5), RL=(40, 60, 0, -1, 1, .5), K=(0, 0, 0, 0, 1.6, 0))),
    (.6, 'smooth', P(T=(-14, -6, -5, -.4, -1.9, .4), C=(-10, -8, -6), H=(6, 10, -10), J=(-20, 0, 0), AR=(26, 0, 30), AL=(40, 0, -18), RR=(0, 90, 40, .4, -.5, .5), K=(0, 0, 0, 0, .4, 0))),
    (.95, 'smooth', P(T=(-4, 4, 4, .3, -1.4, .3), C=(8, 6, 4), H=(26, 0, 8), J=(-36, 0, 0), AR=(16, 0, 46), AL=(18, 0, -50), K=(0, 0, 0, 0, 1.2, 0))), (1.3, 'in', P(T=(-10, 4, 4, .3, -2.0, .3), H=(0, 0, 0), K=(0, 0, 0, 0, -1.5, 0), E=(0, 0, 0, 0, 0, 1.1))), (3.0, 'smooth', P(K=(0, 0, 0, 0, -4, 0), E=(0, 0, 0, 0, 0, 1.1)))],
    events={'fall': 1.5}, shake=[TREM(.62, 1.0, 1.3)], dense=collapse, fps=18)

if __name__ == '__main__': main(m)
