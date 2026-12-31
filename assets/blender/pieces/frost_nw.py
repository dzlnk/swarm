"""Frost arena, north-west quarter: ruined ice castle. Gates E (z -78) and S (x -78) look at the giant frozen sword."""
import math, random
from mathutils import Matrix, Vector
from swarmkit import rot_matrix

ICE, ICE2, PALE, SNOW = '#a9cce2', '#8fb8d4', '#d3e7f3', '#f3f9ff'
SLATE, DARK, MID = '#56657a', '#364253', '#7489a0'
CYAN, DEEP, NAVY, CRY = '#4fe3ff', '#1f56b0', '#163a78', '#86d6f7'
WARM, STEEL, GOLD = '#ff9a3a', '#c4d6e6', '#d9b66a'
CX = CZ = -78


def build(k):
    rnd = random.Random(41)

    class F:
        """Local frame: u right, y up, v front (+Z at yaw 0)."""
        def __init__(s, x, z, yaw=0, y=0, M=None):
            s.o, s.M = Vector((x, y, z)), M or rot_matrix((0, yaw, 0))

        def at(s, u, y, v, rot=(0, 0, 0)):
            p = s.o + s.M @ Vector((u, y, v))
            return F(p.x, p.z, y=p.y, M=s.M @ rot_matrix(rot))

        def _p(s, pos, rot):
            e = (s.M @ rot_matrix(rot)).to_euler('ZXY')
            return dict(pos=tuple(s.o + s.M @ Vector(pos)), rot=tuple(math.degrees(a) for a in e))

        def box(s, n, size, pos, c, rot=(0, 0, 0), **kw):
            return k.box(n, size, color=c, **s._p(pos, rot), **kw)

        def wedge(s, n, size, pos, c, rot=(0, 0, 0), **kw):
            return k.wedge(n, size, color=c, **s._p(pos, rot), **kw)

        def corner(s, n, size, pos, c, rot=(0, 0, 0), **kw):
            return k.corner(n, size, color=c, **s._p(pos, rot), **kw)

        def cyl(s, n, r, h, pos, c, rot=(0, 0, 0), axis='y', **kw):
            return k.cyl(n, r, h, axis=axis, color=c, **s._p(pos, rot), **kw)

        def beam(s, n, a, b, w, c, **kw):
            a, b = Vector(a), Vector(b); y = (b - a).normalized(); x = y.cross(Vector((0, 0, 1))).normalized(); z = x.cross(y)
            g = F(0, 0); g.o = s.o + s.M @ ((a + b) / 2); g.M = s.M @ Matrix((x, y, z)).transposed()
            return g.box(n, (w, (b - a).length, w), (0, 0, 0), c, **kw)

        def obs(s, u, v, w, d):
            p = s.o + s.M @ Vector((u, 0, v)); q = s.M @ Vector((w, 0, d))
            k.obstacle(p.x, p.z, abs(q.x), abs(q.z))

    T = dict(mat='Plastic', tex='tiles')
    NS = dict(shadow=False)

    def pyr(f, n, w, h, pos, c, yaw=0, **kw):
        g = f.at(*pos, (0, yaw, 0))
        for i in range(4):
            a = math.radians(90 * i); x, z = -w / 4, w / 4
            g.corner(n, (w / 2, h, w / 2), (x * math.cos(a) + z * math.sin(a), h / 2, -x * math.sin(a) + z * math.cos(a)), c, (0, 90 * i, 0), **kw)

    def crystal(f, w, h, pos, rot, c=CRY, alpha=.15):
        """Chisel-tipped crystal; pos is the middle of its foot."""
        g = f.at(*pos, rot); t = w * 1.3
        g.box('Crystal', (w, h - t, w), (0, (h - t) / 2, 0), c, mat='Glass', alpha=alpha)
        g.wedge('CrystalTip', (w, t, w), (0, h - t / 2, 0), c, (0, rnd.choice((0, 90, 180, 270)), 0), mat='Glass', alpha=alpha)

    def shard(f, w, h, pos, rot, c=CRY, **kw):
        f.corner('Shard', (w, h, w), pos, c, rot, mat='Glass', alpha=.1, **NS, **kw)

    def icicles(f, u0, u1, y, v, n):
        for i in range(n):
            h = rnd.uniform(1, 3); u = u0 + (u1 - u0) * (i + rnd.uniform(.2, .8)) / n
            f.corner('Icicle', (.55, h, .55), (u, y - h / 2, v), PALE, (180, 90 * (i % 4), 0), mat='Glass', alpha=.1, **NS)

    def drift(f, u, v, w, h, d, yaw=0):
        """Snow bank whose tall side is at local -v, sloping to +v."""
        f.wedge('SnowDrift', (w, h, d), (u, h / 2, v), SNOW, (0, 180 + yaw, 0), **NS)

    def banner(f, u, y, v, w=3.4, h=8):
        f.cyl('BannerRod', .2, w + 1.2, (u, y, v + .45), GOLD, axis='x', **NS)
        f.box('BannerTrim', (w + .5, h, .16), (u, y - h / 2, v + .4), PALE, mat='Fabric', **NS)
        f.box('Banner', (w - .3, h - .1, .16), (u, y - h / 2, v + .52), DEEP, mat='Fabric', **NS)
        q = w * .7071
        f.box('BannerTail', (q, q, .12), (u, y - h, v + .46), DEEP, (0, 0, 45), mat='Fabric', **NS)
        for a in (30, 150):
            f.box('BannerCrest', (w * .55, .3, .14), (u, y - h * .45, v + .62), CYAN, (0, 0, a), **NS)
        f.box('BannerCrest', (.3, w * .55, .14), (u, y - h * .45, v + .62), CYAN, **NS)

    def window(f, u, y, v, w=1.6, h=4, lit=False):
        f.box('WindowFrame', (w + .9, h + .9, .5), (u, y, v), SLATE, **NS)
        f.box('Window', (w, h, .2), (u, y, v + .2), WARM if lit else NAVY, mat='Neon' if lit else 'SmoothPlastic', **NS)
        if lit:
            f.box('WindowSill', (w + 1.6, .5, 1), (u, y - h / 2 - .5, v + .1), SNOW, **NS)

    def brazier(f, u, v, y=0, light=False):
        f.cyl('BrazierFoot', .9, .5, (u, y + .25, v), DARK, mat='Metal')
        f.cyl('BrazierStem', .35, 3, (u, y + 1.8, v), DARK, mat='Metal')
        f.cyl('BrazierBowl', 1.3, .9, (u, y + 3.6, v), SLATE, mat='Metal')
        f.cyl('BrazierCoals', 1.05, .3, (u, y + 4.05, v), CYAN, mat='Neon', **NS,
              light=(CYAN, 20, 1.6) if light else None,
              fx=dict(preset='fire', colors=('#c8f6ff', '#2a8cff')) if light else None)
        pyr(f, 'BlueFlame', 1.5, 2.6, (u, y + 4.1, v), CYAN, 45 * light, mat='Glass', alpha=.35, **NS)

    def lantern(f, u, y, v):
        f.box('LanternArm', (.3, .3, 1.6), (u, y + 1, v + .6), DARK, **NS)
        f.box('Lantern', (.8, 1.1, .8), (u, y, v + 1.2), WARM, mat='Neon', **NS)
        f.box('LanternCap', (1.2, .3, 1.2), (u, y + .7, v + 1.2), DARK, **NS)

    # ---- curtain wall ----------------------------------------------------------------------------------------------
    def wall(f, u0, u1, h=14, deco='w'):
        f.obs((u0 + u1) / 2, 0, u1 - u0, 5.4)
        a, b = u0, u1
        L, m = b - a, (a + b) / 2
        f.box('WallPlinth', (u1 - u0, 2.6, 5.2), ((u0 + u1) / 2, 1.3, 0), SLATE, **T)
        f.box('IceWall', (L, h - 2.6, 4), (m, 2.6 + (h - 2.6) / 2, 0), ICE, **T)
        f.box('WallBand', (L + .1, .7, 4.7), (m, h - 4.2, 0), PALE)
        f.box('WallCornice', (L + .3, 1, 5.3), (m, h + .5, 0), SLATE)
        f.box('WallSnow', (L + .1, .4, 4.9), (m, h + 1.15, 0), SNOW, **NS)
        n = max(1, round(L / 6.6))
        for i in range(n):
            u = a + L * (i + .5) / n
            if rnd.random() < .12:
                continue
            f.box('Merlon', (3.6, 2.6, 4.2), (u, h + 2.6, 0), ICE2)
            f.box('MerlonSnow', (3.9, .5, 4.5), (u, h + 4.1, 0), SNOW, **NS)
        nb = max(1, round(L / 11))
        for i in range(nb + 1):
            u = a + 1.2 + (L - 2.4) * i / nb
            f.box('Buttress', (2.2, h - 5, 6.6), (u, (h - 5) / 2, 0), MID)
            f.box('ButtressSnow', (2.5, .5, 7), (u, h - 4.75, 0), SNOW, **NS)
        for i in range(nb):
            u = a + 1.2 + (L - 2.4) * (i + .5) / nb
            for s in (1, -1):
                g = f.at(u, 0, 0, (0, 0 if s > 0 else 180, 0))
                d = deco[(i * 2 + (s < 0)) % len(deco)] if deco else 'w'
                if d == 'b': banner(g, 0, h - 1, 2.35, 3, 6)
                elif d == 'w': window(g, 0, 6.2, 2.05, 1.4, 3.6)
                elif d == 'l': window(g, 0, 6.2, 2.05, 1.4, 3.6, True)
                if d == 'w': icicles(g, -3, 3, h, 2.4, 1)
                if d != '-' and rnd.random() < .5: drift(g, rnd.uniform(-1, 1), 3.4, rnd.uniform(5, 7.5), rnd.uniform(1, 1.45), 2.2)
    def stub(f, u0, u1, hs):
        """Broken end of a wall: steps of the given heights from u0 to u1."""
        f.obs((u0 + u1) / 2, 0, u1 - u0, 5.4); w = (u1 - u0) / len(hs)
        f.box('WallPlinth', (u1 - u0, 2.6, 5.2), ((u0 + u1) / 2, 1.3, 0), SLATE, **T)
        for j, h in enumerate(hs):
            f.box('BrokenWall', (w, h - 2.6, 4 - .1 * (j % 2)), (u0 + w * (j + .5), 2.6 + (h - 2.6) / 2, 0), (ICE, ICE2)[j % 2], **T)
            f.box('BrokenSnow', (w - .1, .5, 4.3), (u0 + w * (j + .5), h + .2, 0), SNOW, **NS)
        e = u0 if hs[0] < hs[-1] else u1
        f.box('Rubble', (2, 1.3, 2.4), (e, .6, 3.4), ICE2, (0, 25, 8), **NS)
        f.box('Rubble', (1.7, 1.1, 1.6), (e, .5, -3.6), ICE, (0, 50, 8), **NS)

    # ---- towers ----------------------------------------------------------------------------------------------------
    def round_tower(x, z, r, h, roof=None, face=0, win=3):
        f = F(x, z, face); N = 10 if r > 8 else 8
        f.obs(0, 0, 2 * r, 2 * r) if face % 90 == 0 else k.obstacle(x, z, 2 * r, 2 * r)
        f.cyl('TowerPlinth', r + .5, 3, (0, 1.5, 0), SLATE, **T)
        f.cyl('TowerPlinthTrim', r + .8, .6, (0, 3.2, 0), PALE)
        f.cyl('RoundTower', r - .4, h - 3, (0, 3 + (h - 3) / 2, 0), ICE, **T)
        for y in ([h * .36, h * .68] if h > 26 else [h * .5]):
            f.cyl('TowerRing', r - .05, .9, (0, y, 0), SLATE)
        f.cyl('TowerCollar', r + .9, 1.4, (0, h + .7, 0), SLATE)
        f.cyl('TowerCorbel', r + .3, 1.2, (0, h - .6, 0), MID, **NS)
        for i in range(N):
            a = 360 * i / N; g = f.at(0, 0, 0, (0, a, 0))
            if roof or i % 3:
                g.box('TowerMerlon', (2.4 * r / 7, 2.6, 1.3), (0, h + 2.7, r + .1), ICE2)
                if not roof: g.box('MerlonSnow', (2.6 * r / 7, .4, 1.5), (0, h + 4.2, r + .1), SNOW, **NS)
        for i in range(win):
            g = f.at(0, 0, 0, (0, (-50, 0, 50, 180)[i], 0))
            window(g, 0, h * (.52, .82, .52, .5)[i], r - .45, 1.6, 4.2, i == 1)
        if roof:
            w = r * 1.62
            f.cyl('RoofDrum', r - 1.4, 3, (0, h + 2.9, 0), ICE)
            for y in (0, 45)[:1 + (r > 5)]:
                pyr(f, 'TowerRoof', w, roof - y / 45 * .6, (0, h + 4, 0), DEEP if y else NAVY, y)
            f.cyl('RoofEave', r - .3, .6, (0, h + 4.1, 0), SNOW, **NS)
            pyr(f, 'RoofSnow', w * .42, roof * .42, (0, h + 4.2 + roof * .62, 0), SNOW, 22, **NS)
        else:  # broken open, crystals grow out
            for i in range(4):
                a = 90 * i + 20
                crystal(f.at(0, 0, 0, (0, a, 0)), 2.6 + i % 2, 8 + 3 * (i % 3), (0, h, 1.6), (18, 0, 0))
        return f

    def square_tower(f, w, h, roof=0, slit=True, lit=True):
        """Square tower (no obstacle of its own)."""
        f.box('TowerPlinth', (w + .9, 3, w + .9), (0, 1.5, 0), SLATE, **T)
        f.box('SquareTower', (w - .4, h - 3, w - .4), (0, 3 + (h - 3) / 2, 0), ICE, **T)
        for a in (-1, 1):
            for b in (-1, 1):
                f.box('TowerQuoin', (1.6, h - 3, 1.6), (a * (w / 2 - .5), 3 + (h - 3) / 2, b * (w / 2 - .5)), MID)
        f.box('TowerBand', (w + .5, .8, w + .5), (0, h * .56, 0), PALE)
        f.box('TowerCollar', (w + 1.8, 1.4, w + 1.8), (0, h + .7, 0), SLATE)
        f.box('TowerSnow', (w + 1.4, .4, w + 1.4), (0, h + 1.55, 0), SNOW, **NS)
        for a in (-1, 1):
            for b in (-1, 1):
                f.box('TowerMerlon', (2.4, 2.6, 2.4), (a * (w / 2 - .4), h + 2.9, b * (w / 2 - .4)), ICE2)
        if roof:
            f.box('RoofDrum', (w - 1.6, 2.4, w - 1.6), (0, h + 2.6, 0), ICE)
            pyr(f, 'TowerRoof', w + .4, roof, (0, h + 3.7, 0), DEEP)
            if w > 9: pyr(f, 'RoofSnow', (w + .4) * .42, roof * .42, (0, h + 3.7 + roof * .62, 0), SNOW, **NS)
        if slit:
            for a in (0, 180):
                window(f.at(0, 0, 0, (0, a, 0)), 0, h * .8, w / 2 - .25, 1.6, 4, lit and not a)

    def knight(f, u, v):
        """Frozen guardian, 14 high, both hands on a sword."""
        g = f.at(u, 0, v)
        g.box('StatuePlinth', (4.6, 2.2, 4), (0, 1.1, 0), DARK, **T)
        g.box('StatuePlinthTrim', (5, .5, 4.4), (0, 2.3, 0), PALE)
        for s in (-1, 1):
            g.box('KnightLeg', (1.2, 4, 1.4), (s * .8, 4.5, 0), SLATE)
            g.box('KnightShoulder', (1.7, 1.2, 2.1), (s * 1.95, 10.6, 0), PALE, (0, 0, -s * 10))
            g.beam('KnightArm', (s * 1.95, 10.2, .1), (s * .35, 8.1, 1.7), 1, MID)
        g.box('KnightSkirt', (3.1, 1.5, 1.9), (0, 6.6, 0), DEEP)
        g.box('KnightBody', (2.9, 3.6, 1.8), (0, 9, 0), ICE2)
        g.wedge('KnightCape', (3.4, 8, 1.6), (0, 6.6, -1.6), DEEP, (0, 0, 0), mat='Fabric')
        g.box('KnightHelm', (1.6, 1.9, 1.7), (0, 12, 0), PALE)
        g.box('KnightVisor', (1.2, .3, .1), (0, 12.1, .88), CYAN, mat='Neon', **NS)
        g.wedge('KnightCrest', (.35, 1.4, 2.2), (0, 13.6, -.1), DEEP, (0, 180, 0))
        g.box('KnightBlade', (.8, 5.4, .3), (0, 5.2, 1.7), STEEL, mat='Metal')
        g.box('KnightGuard', (2.6, .4, .5), (0, 8, 1.7), GOLD, mat='Metal')

    def gate(f, statues=True, light=False):
        """Gatehouse: opening 16 wide between two 8 x 8 turrets; outside = +v."""
        for s in (-1, 1):
            g = f.at(s * 12, 0, 0)
            f.obs(s * 12, 0, 8.4, 8.4)
            square_tower(g, 8, 22 if s < 0 else 25, 10, True, s < 0)
            banner(g, 0, 15, 3.85, 3.6, 7)
            lantern(f, s * 7.2, 7, 3.8)
            f.box('GateJamb', (1.2, 11, 5.4), (s * 7.9, 5.5, 0), SLATE)
            f.wedge('GateArch', (5, 3.4, 5), (s * 5, 11.9, 0), MID, (180, 90 * s, 0))
            if statues:
                knight(f, s * 11.6, 6.6)
                f.obs(s * 11.6, 6.6, 5, 4.8)
        f.box('GateLintel', (16.2, 4.6, 5), (0, 15.9, 0), ICE, **T)
        f.box('GateBand', (16.2, .8, 5.7), (0, 13.9, 0), PALE)
        f.box('GateCornice', (16.2, 1, 6), (0, 18.6, 0), SLATE)
        f.box('GateSnow', (16, .4, 5.5), (0, 19.2, 0), SNOW, **NS)
        for u in (-4.5, 0, 4.5):
            f.box('Merlon', (2.6, 2.4, 4.4), (u, 20.4, 0), ICE2)
        f.box('GateCrestPlate', (3.6, 3.6, 5.7), (0, 16.4, 0), DEEP, (0, 0, 45))
        for a in (0, 60, 120):
            f.box('GateCrest', (3.2, .34, 6), (0, 16.4, 0), CYAN, (0, 0, a), mat='Neon', **NS)
        icicles(f, -7.5, 7.5, 13.6, 2.5, 6)

    # ---- floor -----------------------------------------------------------------------------------------------------
    S = dict(mat='Plastic', tex='tiles', shadow=False)
    k.box('CourtFloor', (82, .1, 82), (-79, .1, -79), color='#9db4c8', **S)
    k.box('CourtRoadE', (58, .1, 12), (-49 + 1, .16, CZ), color='#71859a', **S)
    k.box('CourtRoadS', (12, .1, 58), (CX, .165 + .03, -48), color='#71859a', **S)
    k.cyl('CourtRing', 17, .1, (CX, .24, CZ), color=PALE, shadow=False)
    k.cyl('CourtRing', 15.8, .1, (CX, .28, CZ), color=SLATE, **S)
    k.cyl('CourtRing', 11, .1, (CX, .32, CZ), color=PALE, shadow=False)
    for i in range(8):
        a = math.radians(45 * i + 22.5)
        k.box('CourtRune', (.5, .1, 3), (CX + 13.4 * math.sin(a), .36, CZ + 13.4 * math.cos(a)), (0, 45 * i + 22.5, 0), color=CYAN, mat='Neon', shadow=False)

    # ---- walls, gates and towers -----------------------------------------------------------------------------------
    E, So, W, N = F(-34, CZ, 90), F(CX, -34, 0), F(-124, CZ, 270), F(CX, -124, 180)
    gate(E, light=True); gate(So)
    wall(E, 16.2, 39, deco='wbbl'); wall(E, -37, -16.2, deco='bwlb')      # u = -(z + 78)
    wall(So, -39, -16.2, deco='wbbw'); wall(So, 16.2, 37, deco='bwwb')
    wall(W, -32, -11.5, deco='-wbb'); stub(W, 11, 17, (12.5, 8.5, 5)); stub(W, 33, 36, (6, 10.5))
    wall(N, 13, 19, deco='-l'); stub(N, -18.5, -13, (6, 11.5))
    round_tower(-37, -37, 6.4, 24, face=45)
    round_tower(-121, -36.6, 6.6, 34, 15, face=135)
    round_tower(-117.5, -117.5, 11, 46, 19, face=45, win=3)
    round_tower(-101, -122, 4.6, 40, 13, face=0, win=2)
    f = F(-37, -121, 0); f.obs(0, 0, 11.6, 11.6); square_tower(f, 11, 32, 14)
    banner(f, 0, 22, 5.35, 4.4, 11); banner(f.at(0, 0, 0, (0, 90, 0)), 0, 22, 5.35, 4.4, 11)

    # ---- the sword -------------------------------------------------------------------------------------------------
    f = F(CX, CZ, 45)
    k.obstacle(CX, CZ, 13.6, 13.6)
    f.cyl('SwordStep', 8.6, .8, (0, .4, 0), SLATE, **T)
    f.cyl('SwordStep', 7.4, .8, (0, 1.2, 0), PALE)
    f.cyl('SwordStep', 6.6, .8, (0, 2, 0), MID, **T)
    f.cyl('SwordGlow', 6.7, .2, (0, 1.68, 0), CYAN, mat='Neon', **NS)
    g = f.at(0, 2, 0, (0, 0, 5))
    g.box('SwordBlade', (3.2, 25, 1), (0, 12.5, 0), STEEL, mat='Metal')
    for s in (-1, 1):
        g.box('SwordEdge', (1.3, 25, .5), (s * 2, 12.5, 0), SNOW, mat='Metal')
        g.box('SwordFuller', (.6, 19, .2), (0, 13, s * .52), CYAN, mat='Neon', **NS)
        g.box('SwordGuard', (6.4, 1.8, 2.2), (s * 3.4, 26 + .7, 0), DEEP, (0, 0, s * 13))
        g.box('SwordGuardTip', (1.8, 3.2, 2.6), (s * 6.9, 27.6, 0), GOLD, (0, 0, s * 13), mat='Metal')
        g.box('SwordGem', (1.7, 1.7, .5), (0, 26.6, s * 1.6), CYAN, (0, 0, 45), mat='Neon', **NS)
    g.box('SwordCollar', (4.2, 3, 2.9), (0, 26.6, 0), GOLD, mat='Metal')
    g.cyl('SwordGrip', .95, 9, (0, 32, 0), NAVY)
    for y in (29.6, 32, 34.4):
        g.cyl('SwordGripRing', 1.15, .5, (0, y, 0), GOLD, mat='Metal', **NS)
    k.ball('SwordPommel', 1.9, tuple(g.at(0, 37.6, 0).o), color=DEEP)
    for i in range(9):
        a = 40 * i + 8; big = i % 3
        crystal(F(CX, CZ, a), 2.7 - .4 * big, (12, 8.5, 6)[big], (0, 1.6, 2.6 + .8 * big), (14 + 11 * big, 0, 0), (CRY, PALE, CYAN)[big], .2)
    k.box('SwordLight', (1, 1, 1), (CX, 5, CZ), color=CYAN, alpha=1, shadow=False, light=(CYAN, 34, 2), fx='sparkle')

    # ---- throne under the rose window (north wall, faces south) ----------------------------------------------------
    f = F(CX, -123, 0)
    f.obs(0, 1.6, 26, 13.4)
    f.box('ApsePlinth', (26, 3, 6), (0, 1.5, -1.5), SLATE, **T)
    f.box('ApseWall', (21, 27, 4), (0, 16.5, -1.8), ICE, **T)
    for s in (-1, 1):
        g = f.at(s * 11.2, 0, -.6)
        g.box('ApsePillar', (3.6, 31, 5.4), (0, 15.5, 0), MID)
        g.box('ApsePillarBand', (4.1, .8, 5.9), (0, 12, 0), PALE)
        g.box('ApsePillarCap', (4.6, 1.2, 6.4), (0, 31.4, 0), SLATE)
        pyr(g, 'ApseSpire', 4.2, 9, (0, 32, 0), DEEP)
        f.wedge('ApseGable', (4, 10, 9.6), (s * 4.8, 35, -1.8), ICE, (0, -90 * s, 0))
        f.box('ApseGableSnow', (14.4, .8, 5), (s * 4.9, 35.4, -1.8), SNOW, (0, 0, -s * 46.2))
        banner(f, s * 7, 27, .3, 3.2, 13)
        brazier(f, s * 9.6, 5, 0, s > 0)
        f.box('ThroneArm', (1.1, 1.8, 4), (s * 2.5, 5.7, 3.2), SLATE)
        f.box('ThroneArmCap', (1.4, .4, 4.4), (s * 2.5, 6.8, 3.2), PALE)
        for j, (u, h) in enumerate(((2.3, 5), (3.6, 3.4))):
            shard(f, 1.5, h + 4, (s * u, 11 + h / 2, 1.6), (0, 180 if s < 0 else 90, 0))
    f.cyl('RoseFrame', 5, .8, (0, 23, .4), SLATE, axis='z')
    f.cyl('RoseRim', 4.5, .8, (0, 23, .5), PALE, axis='z')
    f.cyl('RoseGlass', 4, .8, (0, 23, .6), DEEP, axis='z', mat='Glass')
    for a in (0, 45, 90, 135):
        f.box('RoseTracery', (8, .4, .3), (0, 23, 1.1), PALE, (0, 0, a), **NS)
    f.cyl('RoseHeart', 1.2, .5, (0, 23, 1.2), CYAN, axis='z', mat='Neon', **NS)
    for i, (w, d) in enumerate(((17, 9), (13.6, 7.4), (10.4, 5.8))):
        f.box('ThroneStep', (w, 1, d), (0, .5 + i, 1.4 + d / 2), (SLATE, PALE, MID)[i], **(T if i != 1 else {}))
    f.box('ThroneCarpet', (3.6, .1, 5.7), (0, 3.06, 4.3), DEEP, mat='Fabric', **NS)
    f.box('ThroneSeat', (4.2, 1.8, 4), (0, 3.9, 3.2), DARK)
    f.box('ThroneCushion', (3.7, .4, 3.6), (0, 5, 3.4), DEEP, mat='Fabric')
    f.box('ThroneBack', (5.4, 11, 1.4), (0, 8.5, 1.2), SLATE)
    f.box('ThronePanel', (3.4, 8, .4), (0, 8.8, 2), CRY, mat='Glass', alpha=.1)
    pyr(f, 'ThroneCrown', 3.6, 6, (0, 14, 1.2), CRY, 45, mat='Glass', alpha=.1)

    # ---- crystals bursting through the west wall -------------------------------------------------------------------
    f = F(-122, CZ, 90)
    f.obs(0, 0, 23, 11)
    for u, v, w, h, rx, rz in ((0, -1, 5.5, 33, 10, -4), (-5, 0, 4.4, 25, 12, 16), (5, 0, 4.2, 22, 14, -18), (-8, 1, 3.2, 15, 16, 28), (8.2, 1, 3, 13, 18, -30),
                               (-2.4, 2.4, 3, 14, 27, 7), (3, 2.6, 2.6, 11, 30, -9), (0, -2.6, 4, 20, -18, 3), (-6, 3.2, 1.8, 7, 34, 14), (6.2, 2.8, 1.8, 6, 30, -14)):
        crystal(f, w, h, (u, 0, v), (rx, 0, rz), rnd.choice((CRY, CYAN, PALE)), .12)
    for i in range(4):
        f.box('BurstBrick', (3, 2.2, 2.6), (-9 + 6 * i, .9, 4 + (i % 2) * .5), (ICE, SLATE)[i % 2], (rnd.uniform(-15, 15), rnd.uniform(0, 80), 12), **T)
    k.box('BurstLight', (1, 1, 1), (-114, 5, CZ), color=CYAN, alpha=1, shadow=False, light=(DEEP, 30, 2.5), fx='wisps')

    # ---- frozen fountain in the south-west yard ---------------------------------------------------------------------
    f = F(-103, -59, 0)
    f.obs(0, 0, 8.6, 8.6)
    f.cyl('FountainStep', 5.4, .5, (0, .3, 0), PALE)
    f.cyl('FountainBasin', 4.4, 2.4, (0, 1.2, 0), SLATE, **T)
    f.cyl('FountainRim', 4.7, .5, (0, 2.5, 0), PALE)
    f.cyl('FountainIce', 3.9, .2, (0, 2.72, 0), CRY, mat='Ice')
    f.cyl('FountainColumn', .9, 5, (0, 5, 0), MID)
    f.cyl('FountainBowl', 2.5, .8, (0, 7.4, 0), SLATE)
    f.cyl('FountainBowlIce', 2.2, .3, (0, 7.75, 0), CRY, mat='Ice')
    for i in range(8):
        g = f.at(0, 0, 0, (0, 45 * i, 0)); h = 3.6 + (i % 3) * .5
        g.corner('FrozenWater', (1.3, h, 1.3), (0, 7.6 - h / 2, 2.35), CRY, (180, 45, 0), mat='Glass', alpha=.15, **NS)
    crystal(f, 1.6, 5.5, (0, 7.8, 0), (0, 20, 0)); crystal(f, 1.1, 3.6, (.7, 7.8, .5), (14, 0, -20), PALE)

    # ---- small ground detail: drifts, shards ------------------------------------------------------------------------
    for x, z, y in ((-28.6, -56, 90), (-28.6, -100, 90), (-55, -28.8, 0), (-101, -28.8, 0), (-46, -39.8, 180), (-39.8, -47, 270)):
        g = F(x, z, y)
        for j in range(2):
            h = rnd.uniform(1.6, 3)
            shard(g, 1.1, h, (j * 1.2 - 1.2, h / 2 - .1, rnd.uniform(-.4, .4)), (rnd.uniform(-8, 14), 90 * j, 0), (CRY, PALE, CYAN)[j])
