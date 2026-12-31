"""Inferno, south-east quarter: five lava pools with two flush stone bridges and the stepped fire temple."""
import math, random
from swarmkit import rot_matrix
from mathutils import Vector

ROCK, ROCK2, ROCK3 = '#565058', '#6c6268', '#443e46'          # basalt, lighter basalt, dark basalt
STONE, TRIM, DARK = '#75676b', '#a08a86', '#4c4147'           # temple blocks, ledges, recesses
RED, RED2 = '#93332a', '#6a2521'
LAVA, HOT, GOLD = '#d8480c', '#ff8a1f', '#ffc23a'
CRUST, CRUST2 = '#3a2c30', '#52393a'
IRON, IRON2 = '#3d383f', '#77696b'
PURPLE, PURPLE2, LILAC = '#7a3fd0', '#5c2ca6', '#c79aff'


def euler(R):
    """Inverse of rot_matrix (Ry * Rx * Rz), degrees."""
    x = math.asin(max(-1, min(1, -R[1][2])))
    return tuple(math.degrees(a) for a in (x, math.atan2(R[0][2], R[2][2]), math.atan2(R[1][0], R[1][1])))


class Frame:
    """Local axes: every part is given relative to pos / rot."""
    def __init__(s, k, pos, rot=(0, 0, 0)):
        s.k, s.p, s.R = k, Vector(pos), rot_matrix(rot)

    def at(s, p): return tuple(s.p + s.R @ Vector(p))
    def rot(s, r): return euler(s.R @ rot_matrix(r))
    def sub(s, p, r=(0, 0, 0)): return Frame(s.k, s.at(p), s.rot(r))
    def box(s, n, size, p, r=(0, 0, 0), **a): return s.k.box(n, size, s.at(p), s.rot(r), **a)
    def wedge(s, n, size, p, r=(0, 0, 0), **a): return s.k.wedge(n, size, s.at(p), s.rot(r), **a)
    def corner(s, n, size, p, r=(0, 0, 0), **a): return s.k.corner(n, size, s.at(p), s.rot(r), **a)
    def cyl(s, n, rad, l, p, axis='y', r=(0, 0, 0), **a): return s.k.cyl(n, rad, l, s.at(p), axis, s.rot(r), **a)


def build(k):
    rnd = random.Random(77)
    U = rnd.uniform

    # ---------- small pieces ----------
    def flame(x, y, z, s, yaw=0, n=3):
        """Low-poly flame of leaning shards."""
        for i, (h, c, w) in enumerate(((2.6, HOT, 1.0), (1.8, LAVA, .9), (1.5, GOLD, .6))[:n]):
            a = math.radians(yaw + 120 * i); d = .35 * s * (i > 0)
            k.corner('Flame', (w * s, h * s, w * s), (x + d * math.cos(a), y + h * s / 2, z + d * math.sin(a)), (0, yaw + 75 * i, 0),
                     color=c, mat='Neon', shadow=False)

    def spike(x, z, w, h, tilt=0, yaw=0, color=ROCK, y=0):
        """Pointed rock: block with a chisel tip."""
        f = Frame(k, (x, y, z), (tilt, yaw, 0)); b = h * .55; t = h - b
        f.box('Rock', (w, b + 1, w * .9), (0, b / 2 - .5, 0), color=color, mat='Slate')
        f.wedge('RockTip', (w, t, w * .9), (0, b + t / 2, 0), color=color, mat='Slate')

    def crystal(x, z, w, h, tilt, yaw, y=0, color=PURPLE):
        f = Frame(k, (x, y, z), (tilt, yaw, 0)); t = w * 1.25; b = h - t
        f.box('Crystal', (w, b + .8, w), (0, b / 2 - .4, 0), color=color, mat='SmoothPlastic')
        for s in (0, 180):
            f.wedge('CrystalTip', (w, t, w / 2), (0, b + t / 2, -w / 4 if s == 0 else w / 4), (0, s, 0), color=LILAC if s else '#a46df0', mat='SmoothPlastic')
        if w > 1.4:
            f.box('CrystalGlow', (w * .22, b * .7, .12), (0, b * .5, -w / 2 - .02), color=LILAC, mat='Neon', shadow=False)

    def crystals(x, z, s, n, light=None, y=0):
        k.box('CrystalBed', (3.4 * s, 1.2, 3 * s), (x, y + .4, z), (4, U(0, 90), 3), color=ROCK3, mat='Slate')
        crystal(x, z, 1.5 * s, 7.5 * s, 4, U(0, 360), y)
        for i in range(n):
            a = 360 * i / n + U(-15, 15); r = math.radians(a)
            crystal(x + math.sin(r) * 1.3 * s, z + math.cos(r) * 1.3 * s, U(.7, 1.05) * s, U(3, 5) * s, U(18, 34), a, y, PURPLE if i % 2 else PURPLE2)
        if light:
            k.ball('CrystalCore', .5 * s, (x, y + 1.6, z), color=LILAC, mat='Neon', shadow=False, light=('#9a5cff', 16, 1.6))

    def column(x, z, r, h, c=None):
        """Basalt column with a worn lighter cap."""
        c = c or rnd.choice((ROCK, ROCK, ROCK2, ROCK3)); yaw = U(0, 22)
        k.cyl('Basalt', r, h, (x, h / 2, z), rot=(0, yaw, 0), color=c, mat='Slate')
        if h > 6:
            k.cyl('BasaltCap', r * .86, .35, (x, h + .1, z), rot=(0, yaw, 0), color='#8a7d82', mat='Slate', shadow=False)

    def cage(x, z, yaw, h=13, reach=5.5, crystal_in=False):
        """Gallows post; the cage hangs reach studs along yaw (0 = +Z)."""
        f = Frame(k, (x, 0, z), (0, yaw, 0))
        f.box('PostFoot', (2.4, 2.2, 2.4), (0, 1.1, 0), color=ROCK2, mat='Slate')
        f.box('Post', (.9, h, .9), (0, h / 2, 0), color=IRON, mat='Metal')
        f.box('Arm', (.7, .7, reach + 2), (0, h - .3, reach / 2), color=IRON, mat='Metal')
        f.box('Brace', (.5, .5, 4), (0, h - 1.9, 1.5), (-45, 0, 0), color=IRON2, mat='Metal', shadow=False)
        f.corner('PostSpike', (.9, 1.6, .9), (0, h + .8, 0), color=IRON2, mat='Metal', shadow=False)
        top = h - 2.4
        for i in range(3):
            f.box('Chain', (.42, .7, .14), (0, h - .95 - .55 * i, reach), (0, 90 * (i % 2), 0), color=IRON2, mat='Metal', shadow=False)
        f.cyl('CageRoof', .7, .5, (0, top + .1, reach), color=RED, mat='Metal', shadow=False)
        f.cyl('CageRoof', 1.6, .4, (0, top - .3, reach), color=IRON, mat='Metal')
        for i in range(6):
            a = 2 * math.pi * i / 6
            f.cyl('Bar', .13, 4, (1.4 * math.sin(a), top - 2.4, reach + 1.4 * math.cos(a)), color=IRON2, mat='Metal', shadow=False)
        f.cyl('CageFloor', 1.65, .4, (0, top - 4.5, reach), color=IRON, mat='Metal')
        if crystal_in:
            f.box('Captive', (.9, 1.8, .9), (0, top - 3.1, reach), (20, 45, 12), color=LILAC, mat='Neon', shadow=False)

    def geyser(x, z, s=1, fx=None):
        for i, (r, h) in enumerate(((3.6, .35), (2.6, .75), (1.7, 1.2))):
            k.cyl('Geyser', r * s, h, (x + U(-.2, .2), h / 2, z + U(-.2, .2)), color=(ROCK3, CRUST2, ROCK2)[i], mat='Slate', shadow=i > 0)
        k.cyl('GeyserHeat', 1.1 * s, .1, (x, 1.23, z), color=HOT, mat='Neon', shadow=False, fx=fx)
        k.cyl('GeyserHole', .75 * s, .1, (x, 1.29, z), color=CRUST, shadow=False)

    # ---------- lava pools ----------
    def pool(x0, x1, z0, z1, bridge='', skip=(), light=False, fx=None, plates=9):
        """Rounded pool in a raised crust rim. bridge: side(s) 'n','s','e','w' that end in a straight parapet."""
        cx, cz, w, d, R = (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, 6
        k.obstacle(cx, cz, w, d)
        # lava bed: cross of two boxes and round corners, all below the rim
        i = 1.6
        k.box('Lava', (w - 2 * i, .9, d - 2 * R), (cx, .45, cz), color=LAVA, mat='Neon', shadow=False,
              light=('#ff6a1a', 30, 2) if light else None, fx=fx)
        k.box('Lava', (w - 2 * R, .87, d - 2 * i), (cx, .435, cz), color=LAVA, mat='Neon', shadow=False)
        near = lambda sx, sz: (sx < 0 and 'w' in bridge) or (sx > 0 and 'e' in bridge) or (sz < 0 and 'n' in bridge) or (sz > 0 and 's' in bridge)
        for sx in (-1, 1):
            for sz in (-1, 1):
                if near(sx, sz):
                    k.box('Lava', (R - i, .84, R - i), (cx + sx * (w / 2 - (R + i) / 2), .42, cz + sz * (d / 2 - (R + i) / 2)), color=LAVA, mat='Neon', shadow=False)
                else:
                    k.cyl('Lava', R - i, .84, (cx + sx * (w / 2 - R), .42, cz + sz * (d / 2 - R)), color=LAVA, mat='Neon', shadow=False)
        # drifting crust plates with a hot edge, bright streaks between them
        nx = 3 if w >= d else 2; nz = max(2, math.ceil(plates / nx))
        for a in range(nx):
            for b in range(nz):
                px = x0 + 4 + (w - 8) * (a + .5) / nx + U(-.7, .7); pz = z0 + 4 + (d - 8) * (b + .5) / nz + U(-.7, .7)
                sx, sz, yaw = (w - 8) / nx * U(.62, .82), (d - 8) / nz * U(.62, .82), U(-25, 25)
                k.box('CrustEdge', (sx + .7, .1, sz + .7), (px, .92, pz), (0, yaw, 0), color=HOT, mat='Neon', shadow=False)
                k.box('Crust', (sx, .3, sz), (px, .98 + .01 * a, pz), (0, yaw, 0), color=CRUST, mat='Slate', shadow=False)
                if (a + b) % 2: k.box('Crust', (sx * .75, .3, sz * .8), (px + U(-.6, .6), 1.09 + .01 * b, pz + U(-.6, .6)), (0, yaw + U(25, 50), 0), color=CRUST2, mat='Slate', shadow=False)
        # rim: rock wedges round the outline, tall side to the lava
        pts, rim, r = [], [], R
        def arc(ax, az, a0):
            return [(ax + r * math.cos(math.radians(a0 + t)), az + r * math.sin(math.radians(a0 + t))) for t in (0, 45, 90)]
        cor = [arc(x1 - r, z0 + r, -90), arc(x1 - r, z1 - r, 0), arc(x0 + r, z1 - r, 90), arc(x0 + r, z0 + r, 180)]
        sq = [(1, -1, x1, z0), (1, 1, x1, z1), (-1, 1, x0, z1), (-1, -1, x0, z0)]
        side = 'eswn'
        for j in range(4):
            sx, sz, qx, qz = sq[j]
            c = [(qx, qz)] * 1 if near(sx, sz) else cor[j]
            pts.append(c)
        for j in range(4):
            segs = list(zip(pts[j][:-1], pts[j][1:]))
            a, b = pts[j][-1], pts[(j + 1) % 4][0]
            if side[j] not in bridge:
                L = math.dist(a, b); n = max(1, round(L / 5))
                P = [(a[0] + (b[0] - a[0]) * t / n, a[1] + (b[1] - a[1]) * t / n) for t in range(n + 1)]
                segs += zip(P[:-1], P[1:])
            for p, q in segs:
                L = math.dist(p, q); mx, mz = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
                ux, uz = (q[0] - p[0]) / L, (q[1] - p[1]) / L; ix, iz = -uz, ux        # inward normal
                yaw = math.degrees(math.atan2(ix, iz)); h = U(1.9, 3.3); t = U(2.9, 3.6)
                k.wedge('Rim', (L + 1.0, h, t), (mx + ix * t / 2, h / 2 - .02, mz + iz * t / 2), (U(-3, 3), yaw + U(-5, 5), U(-4, 4)),
                        color=rnd.choice((ROCK, ROCK, ROCK2, ROCK3)), mat='Slate')
                rim.append((mx + ix * 1.9, mz + iz * 1.9, yaw))
        for x, z, yaw in rim[1::4]:                           # boulders break the rim line
            s = U(1.8, 2.5)
            k.box('Boulder', (s * 1.3, s * 1.9, s), (x, s * .75, z), (U(-14, 14), yaw + U(20, 60), U(-14, 14)), color=rnd.choice((ROCK, ROCK3)), mat='Slate')
        # parapets of the bridge sides
        for s in bridge:
            sx, sz = dict(e=(1, 0), w=(-1, 0), n=(0, -1), s=(0, 1))[s]
            f = Frame(k, (cx + sx * w / 2, 0, cz + sz * d / 2), (0, dict(n=0, w=90, s=180, e=270)[s], 0)); L = w if sz else d
            f.box('Parapet', (L - 4, 1.2, 1.5), (0, .6, .85), color=STONE, mat='Slate')
            f.box('ParapetRail', (L - 4, .55, 1.9), (0, 3.1, .85), color=TRIM, mat='Slate')
            n = int((L - 5) / 3.3)
            for a in range(n):
                f.box('Baluster', (1.2, 1.7, .9), ((a - (n - 1) / 2) * 3.3, 2, .85), color=RED if a % 2 else STONE, mat='Slate', shadow=False)
            for e in (-1, 1):
                p = f.sub((e * (L / 2 - 1.45), 0, 1.45))
                p.box('Pier', (2.8, 1.1, 2.8), (0, .55, 0), color=DARK, mat='Slate')
                p.box('Pier', (2.2, 5.2, 2.2), (0, 3.4, 0), color=STONE, mat='Slate')
                p.box('PierRune', (.5, 2.2, 2.3), (0, 3.6, 0), color=HOT, mat='Neon', shadow=False)
                p.box('PierCap', (2.8, .7, 2.8), (0, 6.2, 0), color=TRIM, mat='Slate')
                p.cyl('PierBowl', 1.15, .8, (0, 6.95, 0), color=IRON, mat='Metal')
                q = p.at((0, 7.3, 0)); flame(q[0], q[1], q[2], .95, U(0, 90), 2)

    def deck(x0, x1, z0, z1, axis):
        """Flush bridge deck: worn slabs, curbs and two glowing joints. axis = walking direction."""
        cx, cz = (x0 + x1) / 2, (z0 + z1) / 2; L, W = (z1 - z0, x1 - x0) if axis == 'z' else (x1 - x0, z1 - z0)
        f = Frame(k, (cx, 0, cz), (0, 0 if axis == 'z' else 90, 0))
        f.box('DeckBed', (W, .1, L + 5), (0, .06, 0), color=CRUST, shadow=False)
        n = round((L + 4) / 4); s = (L + 4) / n
        for a in range(n):
            z = (a + .5) * s - (L + 4) / 2; cut = (.36, .64, .5)[a % 3] * W + U(-.4, .4)
            for lo, hi in ((.5, cut), (cut, W - .5)):
                f.box('DeckSlab', (hi - lo - .3, .14, s - .3), ((lo + hi) / 2 - W / 2, .14 + U(0, .02), z), (0, U(-1, 1), 0),
                      color=rnd.choice((STONE, STONE, '#85767a', '#65585e')), mat='Slate', shadow=False)
        for z in (-L / 2 + 1, L / 2 - 1):
            f.box('DeckHeat', (W - 1.4, .1, .22), (0, .24, z), color=HOT, mat='Neon', shadow=False)

    pool(30, 50, 42, 64, 'e', light=True, plates=8)
    pool(64, 84, 42, 64, 'w', light=True, plates=8, fx='embers')
    deck(50, 64, 42, 64, 'z')
    pool(24, 44, 84, 110, light=True, plates=8, fx='embers')
    pool(102, 120, 20, 38, 's', plates=6)
    pool(102, 120, 52, 68, 'n', plates=6)
    deck(102, 120, 38, 52, 'x')

    # basalt organ pipes growing out of the pool corners
    def pipes(x, z, sx, sz, n, m, hi):
        """L-shaped organ of columns in the pool corner (x, z); sx, sz point into the pool."""
        for i in range(n):
            column(x + sx * (1.5 + 2 * i), z + sz * (1.5 + (i % 2) * 1.2), U(1.25, 1.5), hi * (1 - .8 * i / n) * U(.88, 1.1))
        for i in range(1, m):
            column(x + sx * (1.5 + (i % 2) * 1.2), z + sz * (1.5 + 2.1 * i), U(1.2, 1.45), hi * (.8 - .7 * i / m) * U(.88, 1.1))
    pipes(30, 64, 1, -1, 5, 4, 15)
    pipes(84, 42, -1, 1, 5, 4, 14)
    pipes(24, 110, 1, -1, 5, 5, 18)
    pipes(120, 20, -1, 1, 5, 4, 19)
    pipes(120, 68, -1, -1, 4, 3, 11)

    cage(33, 45, 45, 13); cage(80.4, 61, 225, 14, crystal_in=True)
    cage(41.4, 87, -45, 14); cage(105, 65, 135, 12.5, 5)
    crystals(28, 88, .8, 5); crystals(105, 24, .8, 5)

    # ---------- free-standing groups ----------
    k.obstacle(77, 20.5, 10, 9)                       # crystal outcrop at the northern square
    crystals(77.4, 20.6, 1.45, 7, light=True)
    for x, z, r, h in ((73.4, 17.8, 1.35, 8), (73.4, 20.6, 1.3, 5.2), (75.4, 23.6, 1.3, 3.4), (80.6, 17.4, 1.3, 6), (80.7, 23.6, 1.2, 3.8), (76, 17.3, 1.2, 4)):
        column(x, z, r, h)
    k.obstacle(63, 112, 10, 12)                       # basalt stack in the southern square
    for i in range(4):
        for j in range(5):
            x, z = 59.4 + 2.35 * i + (j % 2) * .5, 107.4 + 2.3 * j; e = math.hypot(x - 63.4, z - 112)
            if e < 5.6:
                column(x, z, 1.42, max(2.4, 18 - 3.1 * e) * U(.86, 1.14))
    k.box('LavaVein', (.5, 6, .3), (61.6, 4, 106.3), (0, 0, 8), color=HOT, mat='Neon', shadow=False)

    geyser(22, 34, 1.1, 'smoke'); geyser(93, 72, 1, 'smoke'); geyser(54, 124, .9)
    # low rubble at the feet of rims
    for x, z in ((27.8, 47), (29, 65.6), (52, 67), (86, 60), (85.6, 45), (45.8, 104), (22.4, 90), (100.2, 26), (100, 63), (56, 118), (70, 108), (122, 60), (70.4, 24)):
        for _ in range(1):
            s = U(.8, 1.35)
            k.box('Rubble', (s * 1.3, s * .9, s), (x + U(-1.2, 1.2), s * .35, z + U(-1.2, 1.2)), (U(-15, 15), U(0, 90), U(-15, 15)), color=rnd.choice((ROCK, ROCK2, ROCK3)), mat='Slate', shadow=False)

    # ---------- temple ----------
    CX = CZ = 103
    k.obstacle(103, 103, 34, 34); k.obstacle(84, 103, 4, 15.2); k.obstacle(103, 84, 15.2, 4)
    tiers = ((17, 0, 6), (13, 6, 12), (9, 12, 18))
    for h, a, b in tiers:
        k.box('Tier', (2 * h - 1.8, b - a, 2 * h - 1.8), (CX, (a + b) / 2, CZ), color=STONE, mat='Plastic', tex='tiles')
        k.box('TierFoot', (2 * h - .5, 1, 2 * h - .5), (CX, a + .5, CZ), color=DARK, mat='Slate')
        k.box('TierBand', (2 * h - 1, .7, 2 * h - 1), (CX, b - 1.15, CZ), color=RED, mat='Slate')
        k.box('TierLedge', (2 * h, .8, 2 * h), (CX, b - .4 + .02, CZ), color=TRIM, mat='Slate')
    for face, yaw in enumerate((0, 90, 180, 270)):            # local front = -Z: north, west, south, east
        f = Frame(k, (CX, 0, CZ), (0, yaw, 0)); front = yaw < 180
        for ti, (h, a, b) in enumerate(tiers):
            xs = {17: (7.7, 11.6, 15.4), 13: (7.7, 11.4), 9: (7.6,)}[h]
            xs = [s * x for x in xs for s in (-1, 1)]
            if ti == 2: xs = []
            for x in xs:
                f.box('Pilaster', (1.3, 3.9, .8), (x, a + 2.75, -h + .7), color=TRIM if ti == 0 else '#8d7a7a', mat='Slate', shadow=False)
            if ti < 2:
                ps = [s * x for x in ((9.65, 13.5) if ti == 0 else (9.55,)) for s in (-1, 1)] if front else [0]
                for x in ps:
                    f.box('Panel', (1.7 if x else 11, 2.9, .3), (x, a + 2.7, -h + .85), color=RED2, mat='Slate', shadow=False)
                    if front or x == 0:                       # glowing rune diamond
                        f.box('Rune', (.85, .85, .2), (x, a + 2.8, -h + .65), (0, 0, 45), color=HOT, mat='Neon', shadow=False)
        if front:
            sl = math.degrees(math.atan2(18, 12)); Ls = math.hypot(12, 18)
            for i in range(12):
                f.box('Step', (10, 1.5, 3), (0, 1.5 * i + .75, -21 + i + 1.5), color=STONE if i % 2 else '#85767a', mat='Slate')
            for s in (-1, 1):
                for n, (h, a, b) in enumerate(tiers):
                    f.wedge('StairSide', (1.5, 6, 4), (s * 5.75, a + 3, -h - 2), color=DARK, mat='Slate')
                f.box('StairRail', (1.9, .9, Ls - 1.6), (s * 5.75, 9.4, -15.2), (-sl, 0, 0), color=TRIM, mat='Slate')
                p = f.sub((s * 6.1, 0, -19.6))
                p.box('Plinth', (2.7, 1.2, 2.7), (0, .6, 0), color=DARK, mat='Slate')
                p.box('Plinth', (2.1, 3.6, 2.1), (0, 3, 0), color=STONE, mat='Slate')
                p.box('PlinthBand', (2.2, .6, 2.2), (0, 3.9, 0), color=RED, mat='Slate', shadow=False)
                p.box('PlinthCap', (2.7, .6, 2.7), (0, 5, 0), color=TRIM, mat='Slate')
                p.cyl('Brazier', 1.25, .9, (0, 5.7, 0), color=IRON, mat='Metal')
                q = p.at((0, 6.1, 0)); flame(q[0], q[1], q[2], 1.25, 40 * s)
            # lava runs from the bowl down the middle of the stairs
            f.box('Channel', (3, 1, Ls - .4), (0, 9.5, -15.3), (-sl, 0, 0), color=DARK, mat='Slate')
            f.box('LavaRun', (1.5, .3, Ls - .5), (0, 9.85, -15.6), (-sl, 0, 0), color=LAVA, mat='Neon', shadow=False)
            f.box('LavaRunHot', (.5, .3, Ls - .5), (.2, 9.93, -15.66), (-sl, 0, 0), color=GOLD, mat='Neon', shadow=False)
            f.box('LavaRunTop', (1.5, .3, 6), (0, 18.15, -7), color=LAVA, mat='Neon', shadow=False)
            f.box('Forecourt', (18, .12, 7), (0, .1, -24.2), color=DARK, mat='Slate', shadow=False)
            for i in range(5):
                f.box('ForecourtSlab', (3.2, .12, 6.2), ((i - 2) * 3.5, .17, -24.2), color=STONE if i % 2 else '#85767a', mat='Slate', shadow=False)
    # fire bowl held by four claws; the north-west claw is broken
    for r, a, b, c in ((4, 18, 19.2, DARK), (2.4, 19, 23, STONE), (2.8, 20.6, 21.4, RED), (3.4, 22.6, 24, IRON), (4.6, 23.8, 25.4, IRON), (5.4, 25.2, 26.6, IRON), (5.8, 26.4, 27.2, TRIM)):
        k.cyl('FireBowl', r, b - a, (CX, (a + b) / 2, CZ), color=c, mat='Metal' if c == IRON else 'Slate')
    k.cyl('FireBowlLava', 5, .3, (CX, 27.2, CZ), color=LAVA, mat='Neon', shadow=False, light=('#ff7a2a', 50, 3), fx=['fire', 'embers'])
    for i in range(7):
        a = math.radians(360 / 6 * i); d = 2.6 if i < 6 else 0; h = 13 if i == 6 else 6 + 2.4 * (i % 3)
        k.corner('BowlFlame', (2.6, h, 2.6), (CX + d * math.cos(a), 27 + h / 2, CZ + d * math.sin(a)), (0, 45 * i + 20, 0), color=(HOT, LAVA, GOLD)[i % 3] if i < 6 else HOT, mat='Neon', shadow=False)
    for yaw in (45, 135, 225, 315):
        broken = yaw == 45                                    # local -Z turned by 45 points to the north-west
        f = Frame(k, (CX, 18, CZ), (0, yaw, 0)); z, y = -9.6, 0
        for i, (w, L, t) in enumerate(((3.4, 7, 18), (2.9, 7, 4), (2.3, 6.5, -14), (1.7, 5.5, -34))):
            if broken and i > 1: break
            L = 3.6 if broken and i else L; a = math.radians(t)
            dz, dy = -math.sin(a) * L, math.cos(a) * L
            f.box('Claw', (w, L + .7, w), (0, y + dy / 2, z + dz / 2), (-t, 0, 0), color=ROCK3 if i % 2 else ROCK, mat='Slate')
            if not (broken and i):
                f.box('ClawBand', (w + .4, .7, w + .4), (0, y + dy * .92, z + dz * .92), (-t, 0, 0), color=RED if i % 2 else TRIM, mat='Slate', shadow=False)
            y += dy; z += dz
        if broken:
            f.wedge('ClawBreak', (2.9, 2, 2.9), (0, y + .8, z), (-4, 180, 0), color=ROCK, mat='Slate')
        else:
            f.wedge('ClawTip', (1.4, 6, 1.4), (0, y + 1.9, z + 1.75), (46, 0, 0), color=ROCK2, mat='Slate')
    # fallen blocks on the ledges
    for x, y, z, s in ((90, 6, 90, 2.6), (92.3, 6, 88.4, 1.7), (87.8, 6, 92.2, 1.5), (92.6, 12, 93.2, 1.8), (118, 6, 88.4, 2), (88, 6, 117.6, 2.3), (90.6, 6, 118.2, 1.5), (117.7, 6, 118, 2.4)):
        k.box('FallenBlock', (s * 1.4, s, s), (x, y + s * .45, z), (U(-14, 14), U(0, 90), U(-14, 14)), color=rnd.choice((STONE, TRIM, ROCK2)), mat='Slate')
