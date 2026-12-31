"""Skyline outside the City wall: three hazy layers of ruined towers, one landmark per side, hills and smoke."""
import math, random
from mathutils import Vector
from swarmkit import rot_matrix

# colours per layer, near to far: bodies, window bands, light trims
BODY = (('#84766a', '#7b6256', '#6f7276', '#8d7c66', '#75685f'), ('#a08f80', '#97877c', '#949088', '#a58f79'), ('#bda997', '#b8a595', '#c2ae9a'))
GLASS = ('#33383d', '#665f5c', '#9b8b80')
TRIM = ('#a09484', '#b3a292', '#cbb7a3')
STEEL = '#5b4c44'


class Side:
    """Local axes of one side: u to the right, v outward (150 = wall, 250 = end), y up. +Z local looks into the city."""
    def __init__(self, k, yaw):
        self.k, self.R = k, rot_matrix((0, yaw, 0))

    def _t(self, u, y, v, rot):
        e = (self.R @ rot_matrix(rot)).to_euler('ZXY')
        return tuple(self.R @ Vector((u, y, -v))), tuple(math.degrees(a) for a in e)

    def box(self, n, size, u, y, v, rot=(0, 0, 0), fn='box', color='concrete', **kw):
        p, r = self._t(u, y, v, rot)
        return getattr(self.k, fn)(n, size, p, r, color, shadow=False, **kw)

    def cyl(self, n, radius, length, u, y, v, axis='y', rot=(0, 0, 0), color='concrete', **kw):
        p, r = self._t(u, y, v, rot)
        return self.k.cyl(n, radius, length, p, axis, r, color, shadow=False, **kw)

    def beam(self, n, a, b, t, color=STEEL, **kw):
        """Bar of thickness t between two points (u, y, v)."""
        a, b = (Vector((p[0], p[1], -p[2])) for p in (a, b)); d = b - a
        yaw = math.degrees(math.atan2(-d.x, -d.z)); pitch = math.degrees(math.atan2(d.y, math.hypot(d.x, d.z)))
        m = (a + b) / 2
        return self.box(n, (t, t, d.length), m.x, m.y, -m.z, (pitch, yaw, 0), color=color, **kw)


def tower(s, R, L, u, v, w, d, h, kind='bands', top='broken', n=4, lit=False, col=None):
    """L = layer 0..2. Height h includes the top. Body starts below the ground."""
    c, g, t = col or R.choice(BODY[L]), GLASS[L], TRIM[L]
    e = {'none': 0, 'broken': .2, 'step': .22, 'flat': 0, 'jag': .16}[top] * h
    H = h - e
    s.box('SkyTower', (w, H + 4, d), u, H / 2 - 2, v, color=c, mat='Plastic' if L < 2 else 'SmoothPlastic', tex='tiles' if L < 2 else None)
    face = v - d / 2                                            # side that looks at the city
    if kind == 'bands' and L:                                   # two tall window strips
        for q in (-1, 1):
            s.box('SkyWindows', (w * .2, H - 22, .8), u + q * w * .22, H / 2 + 8, face, color=g)
    elif kind == 'bands':                                         # rows of windows round the whole tower
        y0 = 11
        for i in range(n):
            y = y0 + (H - y0 - 3) * (i + .5) / n
            s.box('SkyWindows', (w - 2.4, (H - y0) / n * .45, d + .6), u, y, v, color=g)
    elif kind == 'piers':                                       # glass front between vertical piers
        s.box('SkyWindows', (w - 2, H - 13, .8), u, H / 2 + 4, face, color=g)
        s.box('SkyPier', (1.8, H - 10, 1.4), u, H / 2 + 4, face - .3, color=t)
        for f in (.34, .66):
            s.box('SkyFloorBand', (w + .8, 2, d + 1.7), u, 9 + (H - 9) * f, v, color=t)
    if lit:
        for i in range(1):
            s.box('SkyLitWindow', (2.2, 1.7, .4), u + R.uniform(-.32, .32) * w, H * R.uniform(.55, .85), face - .35, color='#e8b566', mat='Neon')
    q = R.choice((-1, 1))
    if top == 'broken':                                         # one half still stands, the other slid away
        a = w * R.uniform(.34, .5)
        s.box('SkyRuin', (a, e * .62, d * .92), u + q * (w - a) / 2, H + e * .31, v, color=c)
        s.box('SkyRuinSlope', (d * .92, e * .38, a), u + q * (w - a) / 2, H + e * .81, v, (0, 90 * q, 0), 'wedge', color=c)
        if lit:
            s.box('SkyRuinSlope', (d * .8, e * .5, w - a), u - q * a / 2, H + e * .25, v, (0, 90 * q, 0), 'wedge', color=g)
    elif top == 'step':
        s.box('SkySetback', (w * .62, e, d * .66), u, H + e / 2, v, color=c)
    elif top == 'jag':
        s.box('SkyRuinSlope', (d, e, w), u, H + e / 2, v, (0, 90 * q, 0), 'wedge', color=c)
    elif top == 'flat':
        s.box('SkyCornice', (w + 1.2, 1.6, d + 1.2), u, H - .8, v, color=t)


def leaning_tower(s, u, v):
    """Glass tower that sank to one side and rests against its neighbour."""
    a, h = 11, 96
    A = math.radians(a)
    def at(du, y): return u + du * math.cos(A) - y * math.sin(A), y * math.cos(A) + du * math.sin(A) - 3
    def put(n, size, du, y, dv=0, **kw):
        x, yy = at(du, y); s.box(n, size, x, yy, v + dv, (0, 0, a), **kw)
    put('LeaningTower', (19, h, 17), 0, h / 2, color='#6d6a69', mat='Plastic', tex='tiles')
    for i in range(5):
        put('LeaningWindows', (16.6, 6.2, 17.7), 0, 20 + i * 15, color=GLASS[0])
    put('LeaningCrown', (20.4, 2, 18.4), 0, h - 6, color=TRIM[0])
    put('LeaningGash', (7.5, 11, 1), 6.1, 58, -8.6, color='#1f1c1b')


def highway(s, v):
    """Raised road that runs along the wall and broke in the middle."""
    y, c = 21, '#9a8d7f'
    for u0, u1 in ((-120, -24), (30, 128)):
        m, L = (u0 + u1) / 2, u1 - u0
        s.box('HighwayDeck', (L, 2.4, 15), m, y, v, color=c)
        s.box('HighwayRail', (L, 1.8, .7), m, y + 2, v - 7.3, color=TRIM[1])
        for i in range(2 if u0 < 0 else 1):
            s.box('HighwayPier', (5, 24, 6), u0 + (L * (i + .5) / 2 if u0 < 0 else 18), 8.4, v, color='#85786c')
    A = 27                                                      # fallen span
    s.box('HighwayFallen', (34, 2.4, 14.6), -9.5, 13.6, v, (0, 0, -A), color='#8f8275')
    s.k.sign('HighwaySign', (20, 7, .5), s._t(66, y + 7.5, v - 7.4, (0, 0, 0))[0], 'CITY CENTRE\nCLOSED', 'Front' if s.R[2][2] < 0 else 'Back', color='#3f5c49', text_color='#d8d5cb')
    for d in (-8, 8):
        s.box('HighwaySignPost', (.8, 9, .8), 66 + d, y + 5, v - 6.8, color=STEEL)


def crane(s, u, v, h, jib, col='#b58236'):
    q = 1 if jib > 0 else -1
    s.box('CraneMast', (3, h, 3), u, h / 2 - 2, v, color=col)
    s.box('CraneMastCore', (1.5, h - 8, 3.3), u, h / 2 - 2, v, color='#5b4430')
    s.box('CraneCab', (4.4, 4, 4.4), u + q * 1.2, h - .5, v, color='#6d6257')
    s.box('CraneJib', (abs(jib), 1.8, 1.8), u + jib / 2, h + 2.4, v, (0, 0, -4 * q), color=col)
    s.box('CraneTail', (14, 1.8, 1.8), u - q * 7, h + 3, v, color=col)
    s.box('CraneWeight', (4, 5, 3.4), u - q * 12, h + .6, v, color='#7d7368')
    s.box('CranePeak', (1.2, 11, 1.2), u, h + 7, v, color=col)
    s.beam('CraneTie', (u, h + 12, v), (u + jib * .7, h + 1.8 - jib * .7 * q * .05, v), .5)
    s.beam('CraneTie', (u, h + 12, v), (u - q * 12.5, h + 3.4, v), .5)
    s.box('CraneCable', (.35, 24, .35), u + jib * .8, h - 12.5, v, color=STEEL)
    s.box('CraneLoad', (7, 1.2, 1.6), u + jib * .8, h - 24.6, v, (0, 0, 13), color='#8c5230')


def mast(s, u, v, h):
    for a in range(3):
        x, z = 7 * math.sin(a * 2.0944), 7 * math.cos(a * 2.0944)
        s.beam('RadioLeg', (u + x, -2, v + z), (u + x * .12, h * .8, v + z * .12), 1.1, '#a4503c')
    for i, f in enumerate((.4,)):
        r = 14 * (1 - f * 1.08)
        s.box('RadioRing', (r, 1, r * .8), u, h * f, v - .4, color='#d0c2b0')
    s.cyl('RadioNeedle', .5, h * .26, u, h * .87, v, color='#d0c2b0')
    s.cyl('RadioDish', 3, 1, u - 2.6, h * .55, v - 3, 'z', (12, 0, 0), color='#c9bbaa')
    s.box('RadioLight', (1.3, 1.3, 1.3), u, h - .7, v, color='neon_red', mat='Neon')


def build(k):
    R = random.Random(77)
    N, E, S, W = (Side(k, a) for a in (0, -90, 180, 90))
    for x, z, w, d in ((0, -200, 500, 100), (0, 200, 500, 100), (-200, 0, 100, 300), (200, 0, 100, 300)):
        k.obstacle(x, z, w, d)
        k.box('OuterGround', (w, 2, d), (x, -1.4, z), color='#8a7560', mat='Ground', shadow=False)
    # -- north: leaning tower at the end of the avenue
    leaning_tower(N, 22, 176)
    for a in ((-20, 172, 26, 20, 52, 'piers', 'broken', 3, True), (-58, 168, 24, 18, 44, 'bands', 'jag', 3), (62, 170, 28, 20, 48, 'bands', 'broken', 3, True),
              (104, 166, 24, 18, 60, 'piers', 'step', 3)):
        tower(N, R, 0, *a)
    for a in ((-42, 202, 24, 20, 88, 'bands', 'step', 3), (82, 203, 26, 20, 84, 'bands', 'broken', 3)):
        tower(N, R, 1, *a)
    # -- south: broken highway
    highway(S, 168)
    for a in ((-6, 192, 26, 20, 66, 'piers', 'broken', 3, True), (-60, 190, 28, 18, 58, 'bands', 'broken', 3), (58, 192, 24, 20, 72, 'bands', 'step', 3, True)):
        tower(S, R, 0, *a)
    for a in ((-32, 212, 24, 16, 92, 'bands', 'jag', 3), (92, 208, 26, 20, 80, 'bands', 'broken', 3)):
        tower(S, R, 1, *a)
    # -- west: crane over an unfinished frame
    crane(W, 24, 172, 74, -44)
    for i in range(4):
        W.box('FrameFloor', (28, 1.4, 18), -14, 12 + i * 10, 174, (0, 0, 7 if i == 3 else 0), color=TRIM[0])
    for u in (-27, -14, -1):
        W.box('FrameColumn', (1.8, 45 if u < 0 else 34, 16), u, 19 if u < -1 else 14, 174, color=BODY[0][0])
    for a in ((-62, 170, 28, 20, 56, 'bands', 'broken', 3, True), (64, 170, 28, 20, 50, 'piers', 'broken', 3)):
        tower(W, R, 0, *a)
    for a in ((10, 206, 24, 20, 86, 'bands', 'broken', 3), (-94, 204, 26, 20, 82, 'bands', 'jag', 3)):
        tower(W, R, 1, *a)
    # -- east: radio mast and a water tower
    mast(E, 16, 172, 108)
    for a in ((-22, 172, 28, 20, 50, 'bands', 'broken', 3, True), (58, 170, 28, 20, 58, 'piers', 'broken', 3), (-68, 170, 24, 20, 66, 'bands', 'step', 3, True)):
        tower(E, R, 0, *a)
    for a in ((40, 204, 24, 20, 90, 'bands', 'broken', 3), (-46, 206, 24, 20, 78, 'bands', 'jag', 3)):
        tower(E, R, 1, *a)
    # -- corners, far layer and hills
    for s in (N, S):
        for q in (-1, 1):
            tower(s, R, 0, q * 166, 168, 26, 24, 54 + 10 * q, 'bands', 'broken', 2)
            tower(s, R, 1, q * 200, 200, 26, 26, 88 - 8 * q, 'none', 'step')
    for s in (N, E, S, W):
        us = [-104, -34, 42, 112] if s is not N else [-116, -60, -4, 100]
        for i, u in enumerate(us):
            h = R.uniform(84, 119)
            tower(s, R, 2, u + R.uniform(-5, 5), 236, R.uniform(19, 29), 14, h, 'none', ('jag', 'none', 'none', 'none')[i] if s in (E, W) else ('jag', 'none', 'none', 'jag')[i])
        q = 1 if s in (N, S) else -1                            # hills behind everything
        s.box('Hill', (5.5, 58, 150), q * 90, 27, 246.5, (0, 90 * q, 0), 'wedge', color='#b39d86')
    # -- smoke columns
    smoke = dict(preset='smoke', scale=3.2, rate=4, colors=('#4a4039', '#8d7c6e'))
    for s, u, y, v in ((N, -20, 50, 168), (E, -22, 48, 168), (S, -60, 56, 186), (W, -62, 54, 166)):
        s.box('SmokeSource', (4, 1, 4), u, y, v, color='#1f1c1b', alpha=1, fx=smoke)
