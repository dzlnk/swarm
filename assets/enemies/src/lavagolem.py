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

exec(open(os.path.join(HERE, 'lavagolem_anim.py')).read()) if os.path.exists(os.path.join(HERE, 'lavagolem_anim.py')) else None
if __name__ == '__main__':
    if not m.clips: m.clip('idle', 1, [(0, 'spline', {'Torso': (0, 0, 0)})])
    main(m)
