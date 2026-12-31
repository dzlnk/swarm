"""Frost arena: snow slab, roads, ritual circle, border, mountains, castle, frozen waterfall, harbour, aurora, spawns."""
import math, random

SNOW, SNOW2, SNOW3 = '#dbe7f3', '#c6d6e7', '#b2c5da'
ICE, ICE2, ICE3 = '#9fd3ee', '#74b4dc', '#3f7fb5'
SLATE, SLATE2, SLATE3 = '#6d7f94', '#566779', '#414f61'
DEEP, CYAN, WARM = '#1d3f73', '#4fe3ff', '#ffc070'
WOOD, WOOD2 = '#6b5442', '#4e3c30'
SIDES = dict(N=0, E=-90, S=180, W=90)


class Side:
    """Local frame of one side: u along the border, r distance from the centre outwards, y up."""
    def __init__(s, k, name):
        s.k, s.a = k, SIDES[name]
        s.c, s.s = round(math.cos(math.radians(s.a))), round(math.sin(math.radians(s.a)))

    def p(s, u, y, r):
        return (u * s.c - r * s.s, y, -u * s.s - r * s.c)

    def do(s, f, name, size, u, y, r, rot=(0, 0, 0), **kw):
        return getattr(s.k, f)(name, size, s.p(u, y, r), rot=(rot[0], rot[1] + s.a, rot[2]), **kw)

    def box(s, *a, **kw): return s.do('box', *a, **kw)
    def wedge(s, *a, **kw): return s.do('wedge', *a, **kw)
    def corner(s, *a, **kw): return s.do('corner', *a, **kw)
    def cyl(s, name, rad, ln, u, y, r, **kw): return s.k.cyl(name, rad, ln, s.p(u, y, r), **kw)

    def flat(s, name, w, d, u, r, top, color, mat='SmoothPlastic', yaw=0, **kw):
        return s.box(name, (w, top + .1, d), u, (top - .1) / 2, r, rot=(0, yaw, 0), color=color, mat=mat, shadow=False, **kw)


def pyramid(k, name, x, z, y, ext, h, cols, mat='Slate', yaw=0, shadow=False, front=None):
    """Four corner wedges round one peak at (x, z); ext = (-x, +x, -z, +z) half extents.
    front='N'.. : scenery on that side of the arena, only the two halves that face the arena are made."""
    xn, xp, zn, zp = ext
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    for i, (dx, dz, sz, a) in enumerate(((-xn, zp, (xn, h, zp), 0), (xp, zp, (zp, h, xp), 90),
                                         (xp, -zn, (xp, h, zn), 180), (-xn, -zn, (zn, h, xn), 270))):
        if front and dict(N=dz < 0, S=dz > 0, E=dx > 0, W=dx < 0)[front]:
            continue
        ox, oz = dx / 2, dz / 2
        k.corner(name, sz, (x + ox * c + oz * s, y + h / 2, z - ox * s + oz * c), rot=(0, a + yaw, 0),
                 color=cols[i % len(cols)], mat=mat, shadow=shadow)


def build(k):
    R = random.Random(77)
    k.box('Ground', (300, 4, 300), (0, -2, 0), color='#c3d3e4', mat='Sand', collide=True)
    S = {n: Side(k, n) for n in SIDES}
    for i, n in enumerate('NESW'):
        s = S[n]
        # land outside, a little lower than the arena
        s.box('OuterSnow', (500 if n in 'NS' else 300, 3, 100), 0, -1.8, 200, color=SNOW2, mat='Sand', shadow=False)
        road(s, R)
        ring(s, R, n in 'NS')
        border(s, R, i)
        gate(s, R, n)
        if n in 'NS': k.obstacle(0, s.p(0, 0, 198)[2], 500, 104)
        else: k.obstacle(s.p(0, 0, 198)[0], 0, 104, 292)
    circle(k)
    corners(k, R)
    mountains(k, R)
    castle(S['N'])
    waterfall(S['E'], R)
    harbour(S['S'], R)
    aurora(k)
    spawns(k)


# ---------------------------------------------------------------- floor
def road(s, R):
    s.flat('Road', 20, 105, 0, 81.5, .06, SNOW3, 'Sand')
    s.flat('RoadLane', 12.5, 105, R.uniform(-.8, .8), 81.5, .1, '#a3b7cd', 'Sand')
    r = 34
    while r < 131:
        w, d = R.uniform(3.4, 6), R.uniform(3, 5)
        s.flat('Flagstone', w, d, R.uniform(-5.4, 5.4), r + d / 2, .16, R.choice((SLATE, '#7d8fa5', '#8c9db1')), 'Slate', R.uniform(-9, 9))
        r += d + R.uniform(2, 6.5)
    for e in (-1, 1):
        r = 36 + R.uniform(0, 4)
        for _ in range(3):
            L = R.uniform(14, 20)
            s.box('RoadEdge', (1.1, .7, L), e * 9.35, .3, r + L / 2, color=R.choice((SLATE2, SLATE)), mat='Slate', shadow=False)
            r += L + R.uniform(8, 13)
    for j in range(2):
        r = (R.uniform(42, 62), R.uniform(100, 126))[j]; u = R.uniform(-5, 5); rad = R.uniform(2.6, 4)
        s.cyl('IceSheet', rad, .3, u, .05, r, color=ICE2, mat='Ice', shadow=False)
        s.cyl('IceSheet', rad * .72, .3, u + .5, .09, r + .6, color=ICE, mat='Ice', shadow=False)
        s.flat('Crack', .22, rad * 1.5, u, r, .28, SNOW, yaw=R.uniform(0, 180))
    r, u = R.uniform(48, 95), R.uniform(-5, 5)
    for j in range(4):
        s.flat('Footprint', .75, 1.3, u + (j % 2) * 1.4, r + j * 2.1, .2, '#8ea5bf', yaw=8)


def ring(s, R, full):
    L = 292 if full else 268
    s.flat('RingRoad', L, 12, 0, 140, .06, SNOW3, 'Sand')
    s.flat('RingLane', 284 if full else 276, 6.5, 0, 140, .1, '#a3b7cd', 'Sand') if full else \
        s.flat('RingLane', 273, 6.5, 0, 140, .13, '#a3b7cd', 'Sand')
    for i in range(4):
        u = -108 + i * 72 + R.uniform(-9, 9); w = R.uniform(4, 7)
        s.flat('Flagstone', w, R.uniform(3, 4.6), u, 140 + R.uniform(-2.5, 2.5), .18, R.choice((SLATE, '#7d8fa5')), 'Slate', R.uniform(-8, 8))
    # drifts blown against the wall, low enough to walk over
    for i in range(3):
        u = (-108, 48, 106)[i] + R.uniform(-6, 6)
        s.wedge('Drift', (R.uniform(15, 26), R.uniform(.9, 1.4), R.uniform(3, 4.4)), u, .5, 144.3, rot=(0, 180, 0), color=SNOW, mat='Sand', shadow=False)


def circle(k):
    """Boss arena: flat rings of stone and ice, twelve runes, an eight pointed star."""
    for rad, top, c, m in ((30, .1, SLATE3, 'Slate'), (29.2, .14, '#8496ab', 'Slate'), (25.4, .18, SLATE3, 'Slate'), (24.9, .22, ICE3, 'Ice'),
                           (19.4, .26, SLATE3, 'Slate'), (18.9, .3, '#93a5b9', 'Slate'), (8.6, .41, SLATE3, 'Slate'), (8.1, .45, ICE2, 'Ice')):
        k.cyl('RitualDisc', rad, .4, (0, top - .2, 0), color=c, mat=m, shadow=False)
    f = lambda name, w, d, rad, a, top, c, m='SmoothPlastic', off=0, yaw=0: k.box(
        name, (w, .3, d), (math.sin(a) * rad + math.cos(a) * off, top - .15, -math.cos(a) * rad + math.sin(a) * off),
        rot=(0, -math.degrees(a) + yaw, 0), color=c, mat=m, shadow=False)
    for i in range(12):
        a = math.radians(30 * i + 15)
        f('RitualJoint', .35, 3.7, 27.3, a, .19, SLATE3)
        f('RitualSpoke', 1.1, 5.4, 22.15, a, .27, SLATE2, 'Slate')
        b = math.radians(30 * i)
        f('Rune', .4, 3, 22.2, b, .28, CYAN, 'Neon')
        v = i % 4
        f('Rune', .4, 1.9, 22.2 + (.7, -.7, .8, 0)[v], b, .31, CYAN, 'Neon', (.6, -.6, 0, .75)[v], (45, 45, 90, -40)[v])
    # star: two squares inscribed in the inner disc
    for i in range(8):
        a = math.radians(45 * i)
        f('Star', 25.6, .7, 12.5, a, .36 + .03 * (i % 2), DEEP, 'SmoothPlastic')
    for i in range(8):
        f('Ember', .9, .9, 15.6, math.radians(45 * i + 22.5), .46, CYAN, 'Neon', yaw=45)
    k.cyl('RitualCore', 3.4, .4, (0, .29, 0), color=SLATE3, mat='Slate', shadow=False)
    k.box('RitualHeart', (2.6, .3, 2.6), (0, .39, 0), rot=(0, 45, 0), color=CYAN, mat='Neon', shadow=False, light=(CYAN, 26, 1.2))


# ---------------------------------------------------------------- border, 146..150
def border(s, R, i):
    order = ('ice', 'palisade', 'rock', 'palisade', 'rock', 'ice'), ('rock', 'ice', 'palisade', 'ice', 'palisade', 'rock')
    for j, t in enumerate(order[i % 2]):
        u = (-124, -80, -36, 36, 80, 124)[j]
        dict(ice=ice_wall, palisade=palisade, rock=rock_wall)[t](s, R, u)


def ice_wall(s, R, u):
    s.box('WallBase', (44, 3, 4), u, 1.5, 148, color=SLATE2, mat='Slate')
    for j in range(3):
        h = R.uniform(11.5, 15)
        s.box('IceBlock', (12.4, h, 3), u - 14.7 + 14.7 * j, 3 + h / 2, 148.2 + R.uniform(-.3, .3), color=(ICE, ICE2, '#8cc6e8')[j], mat='Ice')
        s.box('IceSnow', (12.8, 1, 3.8), u - 14.7 + 14.7 * j, 3.4 + h, 148.2, color=SNOW, mat='Sand')
    for j in (-1, 1):
        s.box('WallPier', (3, 17, 4.6), u + 7.35 * j, 8.5, 147.9, color=SLATE, mat='Slate')
        s.box('PierCap', (4, 1.2, 5.4), u + 7.35 * j, 17.4, 147.9, color=SNOW, mat='Sand')
    for j, y in ((-1, 9), (1, 7.5)):
        s.box('IceShine', (.9, R.uniform(7, 10), .2), u + 14 * j + R.uniform(-3, 3), y, 146.5, rot=(0, 0, 32), color='#d9f3fc', shadow=False)
    s.box('IceGlow', (.4, 7, .3), u + R.uniform(-3, 3), 8, 146.3, rot=(0, 0, 14), color=CYAN, mat='Neon', shadow=False)


def palisade(s, R, u):
    s.box('PalisadeWall', (44, 11, 1.4), u, 5.5, 148.4, color=WOOD, mat='Plastic', tex='planks')
    for j in range(5):
        h, x = R.uniform(12.5, 16), u - 18 + 9 * j
        s.cyl('PalisadeLog', 1.35, h, x, h / 2, 147.4, color=(WOOD2, '#5b4738')[j % 2], mat='Wood')
        s.cyl('LogSnow', 1.5, .8, x, h + .3, 147.4, color=SNOW, mat='Sand', shadow=False)
    for y in (3.2, 8.8):
        s.box('PalisadeBeam', (44, 1, .7), u, y, 145.9, color='#7c6250', mat='Wood')
    s.box('PalisadeSnow', (43.8, .9, 2.2), u, 11.3, 148.6, color=SNOW, mat='Sand')
    s.box('Lantern', (1, 1.5, 1), u + 4.5 * R.choice((-1, 1)), 7, 145.9, color=WARM, mat='Neon', shadow=False)


def rock_wall(s, R, u):
    for j in range(4):
        w, h = R.uniform(12, 15), R.uniform(11, 18.5)
        x = u - 16 + 10.7 * j
        s.box('Rock', (w, h, 4.4), x, h / 2 - .3, 148.6, rot=(0, R.uniform(-6, 6), 0), color=(SLATE, SLATE2, '#788a9f')[j % 3], mat='Slate')
        s.box('RockSnow', (w * .94, 1.1, 4.6), x, h, 148.5, rot=(0, R.uniform(-4, 4), 0), color=SNOW, mat='Sand')
        if j % 2: continue
        f = R.uniform(.45, .7)
        s.wedge('RockFoot', (w * .7, h * f, 1.8), x + R.uniform(-1, 1), h * f / 2, 145.9, rot=(0, 180 + R.uniform(-5, 5), 0), color=('#8c9eb3', SNOW2)[j // 2], mat=('Slate', 'Sand')[j // 2])


def gate(s, R, n):
    """Frozen gate that closes every main road: focal point at the end of the street."""
    for e in (-1, 1):
        s.box('GatePier', (6, 19, 5), 10.6 * e, 9.5, 148.2, color=SLATE, mat='Slate')
        s.box('GatePlinth', (7, 2.6, 5.8), 10.6 * e, 1.3, 148.1, color=SLATE3, mat='Slate')
        s.box('GateSnow', (6.8, .9, 5.8), 10.6 * e, 19.4, 148.2, color=SNOW, mat='Sand')
        s.box('Banner', (3, 8.5, .25), 10.6 * e, 11.6, 145.55, color=DEEP, mat='Fabric', shadow=False)
        s.box('BannerRune', (1.1, 1.1, .2), 10.6 * e, 12.6, 145.4, rot=(0, 0, 45), color=CYAN, mat='Neon', shadow=False)
        s.box('GateLamp', (1, 1.6, 1), 7.1 * e, 8, 146.1, color=WARM, mat='Neon', shadow=False,
              light=(WARM, 22, 1.4) if e > 0 else None)
    s.box('GateLintel', (15.6, 5, 4.4), 0, 16.5, 148.3, color=SLATE2, mat='Slate')
    s.box('GateLintelSnow', (15.6, .9, 5), 0, 19.2, 148.2, color=SNOW, mat='Sand')
    s.box('GateIce', (15.4, 14, 1.2), 0, 7, 149, color=ICE3, mat='Ice')
    for x in (-3.4, 3.4):
        s.box('GateBar', (.8, 14, .6), x, 7, 148, color='#2f3947', mat='Metal')
    for y in (4, 10):
        s.box('GateBar', (15.4, .8, .5), 0, y, 147.7, color='#2f3947', mat='Metal')
    for x, h in ((-6, 3.4), (-3, 2.2), (2.4, 4), (5.8, 2.6)):
        s.box('Icicle', (.7, h, .7), x, 14 - h / 2, 146.6, rot=(0, 45, 0), color='#cdeefb', mat='Ice', shadow=False)


def corners(k, R):
    for a in (-1, 1):
        for b in (-1, 1):
            x, z = 151 * a, 151 * b
            k.box('Tower', (10, 24, 10), (x, 12, z), color=SLATE, mat='Slate')
            k.box('TowerPlinth', (11.4, 3, 11.4), (x, 1.5, z), color=SLATE3, mat='Slate')
            k.box('TowerBand', (11, 1.2, 11), (x, 13, z), color=SLATE3, mat='Slate')
            k.box('TowerTop', (12.4, 2.4, 12.4), (x, 25.2, z), color=SLATE2, mat='Slate')
            pyramid(k, 'TowerRoof', x, z, 26.4, (7, 7, 7, 7), 15, (DEEP, '#27508c'), 'SmoothPlastic')
            k.box('TowerWindow', (.4, 4, 1.8), (x - 5.05 * a, 18, z), color=WARM, mat='Neon', shadow=False)
            k.box('TowerWindow', (1.8, 4, .4), (x, 18, z - 5.05 * b), color=WARM, mat='Neon', shadow=False)


# ---------------------------------------------------------------- beyond the border
def mountains(k, R):
    def peak(side, x, z, h, w, far, cap=.42):
        e = [w * R.uniform(.8, 1.15) for _ in range(4)]
        yaw = R.uniform(-14, 14)
        # stay between the border and the edge of the world
        g = 1.27
        lim = lambda v, sgn: max(6, (248 - sgn * v) / g)
        e = [min(e[0], lim(x, -1)), min(e[1], lim(x, 1)), min(e[2], lim(z, -1)), min(e[3], lim(z, 1))]
        if side in 'EW': i = 0 if x > 0 else 1; e[i] = min(e[i], (abs(x) - 156) / 1.2)
        else: i = 2 if z > 0 else 3; e[i] = min(e[i], (abs(z) - 156) / 1.2)
        cols = ('#8fa6bf', '#7b93ae', '#8299b3', '#9ab0c7') if far else (SLATE, SLATE2, '#62748a', '#788ba1')
        pyramid(k, 'Mountain', x, z, -1, e, h, cols, 'Slate', yaw, front=side)
        if cap:
            q = [v * (cap + .03) for v in e]
            pyramid(k, 'SnowCap', x, z, h - 1 - h * cap, q, h * cap + .8, (SNOW, SNOW2, SNOW2, '#e6eef7'), 'Sand', yaw, front=side)

    # far range: high peaks; low where a landmark stands
    for side in 'NESW':
        s = Side(k, side)
        for u in (-203, -140, -82, 72, 128, 186):
            u += R.uniform(-8, 8)
            h = R.uniform(84, 122) if abs(u) > 80 else R.uniform(66, 84)
            x, _, z = s.p(u, 0, R.uniform(205, 212))
            peak(side, x, z, h, R.uniform(38, 48), True)
    peak('W', -207, 4, 124, 46, True, .5)  # the great peak at the end of the west road
    # near range
    for side in 'NESW':
        s = Side(k, side)
        for i, u in enumerate((-112, -62, 88)):
            if u == -62 and side in 'NE': continue  # hidden by the castle and the waterfall
            x, _, z = s.p(u + R.uniform(-9, 9), 0, R.uniform(176, 182))
            peak(side, x, z, R.uniform(40, 60), R.uniform(24, 31), False, .36 if i % 2 else 0)
    # pines right behind the wall
    for side in 'NESW':
        s = Side(k, side)
        for u in (-94, -45, 53):
            u += R.uniform(-4, 4); h = R.uniform(27, 38); r = R.uniform(155, 160)
            for t, (y, hh, w) in enumerate(((h * .2, h * .5, 6.5), (h * .5, h * .5, 4.6))):
                for e in (0, 180):  # gable of two wedges: a triangle seen from the arena
                    s.wedge('Pine', (3 + t, hh, w), u + (w / 2 if e else -w / 2), y + hh / 2, r, rot=(0, 90 + e, 0),
                            color=('#2f5560', '#3d6a74')[t], mat='Fabric', shadow=False)


def castle(s):
    """Ice castle at the end of the north road."""
    B = lambda n, sz, u, y, r, c, m='Slate', **kw: s.box(n, sz, u, y, r, color=c, mat=m, shadow=False, **kw)
    B('CastleRock', (110, 26, 40), 0, 12, 194, SLATE2)
    B('CastleRockSnow', (106, 3, 38), 0, 26, 194, SNOW2, 'Sand')
    B('CastleWall', (78, 18, 6), 0, 36, 184, '#8fb6d6', 'SmoothPlastic')
    B('CastleWallTrim', (80, 2, 7.4), 0, 45.6, 184, SNOW, 'SmoothPlastic')
    for i in range(7):
        B('Merlon', (4, 3.4, 7), -30 + 10 * i, 48, 184, '#a8cbe4', 'SmoothPlastic')
    B('CastleGate', (12, 13, 1), 0, 34, 180.8, DEEP, 'SmoothPlastic')
    B('CastleGateGlow', (6, 9, .6), 0, 32.6, 180.3, WARM, 'Neon')
    for u, r, w, top in ((0, 200, 20, 92), (-20, 194, 13, 72), (21, 196, 13, 79), (-39, 184, 14, 58), (39, 184, 14, 61)):
        c = '#9cc3e0' if u else '#b3d4ea'
        B('CastleTower', (w, top - 24, w), u, (top + 24) / 2, r, c, 'SmoothPlastic')
        B('TowerCrown', (w + 3.4, 4, w + 3.4), u, top, r, SNOW, 'SmoothPlastic')
        B('TowerBand', (w + 1.6, 1.6, w + 1.6), u, top - 15, r, '#6f9cc4', 'SmoothPlastic')
        x, _, z = s.p(u, 0, r)
        rw = w / 2 + 2.4
        pyramid(s.k, 'CastleRoof', x, z, top + 2, (rw,) * 4, w * 1.75, ('#24508f', '#2c60a8', DEEP, '#2c60a8'), 'SmoothPlastic', front='N')
        for d in ((-w * .22, w * .22) if w > 13.5 else (0,)):
            B('CastleWindow', (w * .15, 5.5, .6), u + d, top - 7.5, r - w / 2 - .2, WARM, 'Neon')


def waterfall(s, R):
    """Giant frozen waterfall at the end of the east road."""
    B = lambda n, sz, u, y, r, c, m='Slate', **kw: s.box(n, sz, u, y, r, color=c, mat=m, shadow=False, **kw)
    B('FallCliff', (76, 88, 30), 0, 43, 208, SLATE2)
    for e, h, w in ((-1, 98, 24), (1, 92, 28)):
        B('FallShoulder', (12, h, 40), e * 36, h / 2 - 1, 203, SLATE, rot=(0, 6 * e, 0))
        B('FallShoulderSnow', (14, 4, 42), e * 36, h, 203, SNOW, 'Sand', rot=(0, 6 * e, 0))
        for g, hh, rr, c in ((w, h * .88, 204, '#788ba1'), (w * .8, h * .55, 196, SLATE2)):  # flanks fall away from the ice
            s.wedge('FallFlank', (34, hh, g), e * (41 + g / 2), hh / 2 - 1, rr, rot=(0, -90 * e, 0), color=c, mat='Slate', shadow=False)
        for v, rr, hh, ww in ((36, 184, h * .72, 17), (50, 182, h * .5, 19)):
            x, _, z = s.p(e * v, 0, rr)
            pyramid(s.k, 'FallRock', x, z, -1, (24, 20, ww, ww), hh, (SLATE, SLATE2), 'Slate', 5 * e, front='E')
            pyramid(s.k, 'FallRockSnow', x, z, hh * .68 - 1, (8.4, 7, ww * .35, ww * .35), hh * .32 + .8, (SNOW, SNOW2), 'Sand', 5 * e, front='E')
    B('FallLip', (62, 6, 30), 0, 88, 201, SNOW, 'Sand')
    for i in range(13):
        u = -27 + 4.5 * i
        m = 1 - abs(i - 6) / 9
        h = 56 + 30 * m + R.uniform(-5, 2)
        B('FallIce', (R.uniform(4.4, 6.2), h, 6), u, 88 - h / 2, 189 - 5 * m + R.uniform(-1.6, 1.6), (ICE, '#c4e8f7', ICE2, '#aedcf2')[i % 4], 'Ice')
    for u, h in ((-20, 26), (-6, 34), (9, 30), (22, 24)):
        x, _, z = s.p(u, 0, 178)
        pyramid(s.k, 'FallSplash', x, z, 0, (9, 9, 9, 9), h, ('#c4e8f7', ICE), 'Ice', 12, front='E')
    B('FallMist', (30, 1, 4), 0, 24, 172, SNOW, 'Sand', fx='fog')


def harbour(s, R):
    """Frozen harbour behind the south gate: lighthouse and two ships caught in the ice."""
    B = lambda n, sz, u, y, r, c, m='SmoothPlastic', **kw: s.box(n, sz, u, y, r, color=c, mat=m, shadow=False, **kw)
    C = lambda n, rad, ln, u, y, r, c, m='SmoothPlastic': s.cyl(n, rad, ln, u, y, r, color=c, mat=m, shadow=False)
    B('HarbourIce', (110, .8, 60), 0, .2, 184, ICE2, 'Ice')
    B('LighthouseRock', (26, 18, 22), 34, 9, 190, SLATE2, 'Slate', rot=(0, 12, 0))
    for i, (rad, c) in enumerate(((8, '#cfdcea'), (7.2, DEEP), (6.4, '#cfdcea'), (5.6, DEEP))):
        C('Lighthouse', rad, 13, 34, 24 + 13 * i, 190, c)
    C('LighthouseDeck', 8, 1.8, 34, 71, 190, SLATE3, 'Slate')
    C('LighthouseLamp', 4, 7, 34, 75, 190, WARM, 'Neon')
    C('LighthouseCap', 6.4, 1.6, 34, 79, 190, SLATE3, 'Slate')
    x, _, z = s.p(34, 0, 190)
    pyramid(s.k, 'LighthouseRoof', x, z, 79.8, (5.4,) * 4, 8, (DEEP, '#27508c'), 'SmoothPlastic', front='S')
    for u, r, t, m in ((-34, 172, 5, 1), (-2, 182, -6, .85)):
        B('ShipHull', (34 * m, 13, 11), u, 6, r, WOOD2, 'WoodPlanks', rot=(0, 0, t))
        B('ShipRail', (35 * m, 1.4, 12), u, 13, r, '#7c6250', 'Wood', rot=(0, 0, t))
        for d, h in ((-9 * m, 46 * m), (6 * m, 56 * m)):
            B('Mast', (1.6, h, 1.6), u + d, 10 + h / 2, r, WOOD, 'Wood', rot=(0, 0, t))
            for q, w in ((.55, 19), (.85, 13)):
                B('Yard', (w * m, 1.1, 1.1), u + d - math.sin(math.radians(t)) * h * (q - .5), 10 + h * q, r - 1.2, WOOD2, 'Wood', rot=(0, 0, t))
            B('Sail', (15 * m, h * .27, .5), u + d - math.sin(math.radians(t)) * h * .2, 10 + h * .7, r - 1, '#b9c8d8', 'Fabric', rot=(0, 0, t))


def aurora(k):
    """Two thin ribbons; every piece is tilted so that its ends meet the next one."""
    for a0, a1, y, amp, h, c, c2 in ((-74, -14, 101, 6, 9, '#58f0c8', CYAN), (192, 256, 98, 7, 10, CYAN, '#7f9dff')):
        N, pts = 10, []
        for i in range(N + 1):
            t = i / N; a = math.radians(a0 + (a1 - a0) * t); q = 226 + 8 * math.sin(t * 8)
            pts.append((math.sin(a) * q, y + amp * math.sin(t * 7) + 8 * t, -math.cos(a) * q))
        for i in range(N):
            (x0, y0, z0), (x1, y1, z1) = pts[i], pts[i + 1]
            L = math.hypot(x1 - x0, z1 - z0)
            k.box('Aurora', (math.hypot(L, y1 - y0) + .6, h * (.45 + math.sin(math.pi * (i + .5) / N) * .6), .3),
                  ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2),
                  rot=(0, -math.degrees(math.atan2(z1 - z0, x1 - x0)), math.degrees(math.atan2(y1 - y0, L))),
                  color=c if i < N * .5 else c2, mat='Neon', alpha=.8, shadow=False)


def spawns(k):
    for i, (x, z) in enumerate(((-8, -8), (8, -8), (-8, 8), (8, 8))):
        k.spawn('Spawn%d' % (i + 1), x, z)
    k.boss_spawn()
    zs = [(0, -62), (0, 62), (-62, 0), (62, 0), (0, -104), (0, 104), (-104, 0), (104, 0)]
    zs += [(a * 140, b * 140) for a in (-1, 1) for b in (-1, 1)] + [(0, -140), (0, 140), (-140, 0), (140, 0)]
    for i, (x, z) in enumerate(zs):
        k.spawn('ZombieSpawn%d' % (i + 1), x, z, kind='zombiespawn')
