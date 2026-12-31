"""Lobby centre: spawn plaza with the hero statue, boss trophy hall (east), leaderboards, daily chest,
training yard and inventory stall (south)."""
import math, random
from lobbystyle import *

DARK, DARK_B, DARK_C = '#3a3350', '#463d61', '#544a74'      # boss hall stone
INK, CRIMSON, CRIMSON_D = '#241f35', '#c4283a', '#8e1a2c'
BONE, BONE_D = '#f3ead2', '#cfc09c'


class F:
    """Local frame: origin (x, y, z), turned by yaw; the front of a prop looks to local +Z."""
    def __init__(s, k, x, z, yaw=0, y=0, sc=1):
        s.k, s.x, s.y, s.z, s.yaw, s.sc = k, x, y, z, yaw, sc

    def at(s, p):
        a = math.radians(s.yaw); x, y, z = (v * s.sc for v in p)
        return (s.x + x * math.cos(a) + z * math.sin(a), s.y + y, s.z - x * math.sin(a) + z * math.cos(a))

    def _q(s, size, q):
        q['rot'] = tuple(a + b for a, b in zip(q.get('rot', (0, 0, 0)), (0, s.yaw, 0)))
        m = q.setdefault('mat', 'Plastic'); big = sorted(size)[1]
        if m == 'Plastic' and 'tex' not in q and big >= 1.9: q['tex'] = 'studs'
        if max(size) < 2.5: q.setdefault('shadow', False)
        return tuple(v * s.sc for v in size), q

    def box(s, n, size, p, c, **q):
        size, q = s._q(size, q); return s.k.box(n, size, s.at(p), color=c, **q)

    def wedge(s, n, size, p, c, **q):
        size, q = s._q(size, q); return s.k.wedge(n, size, s.at(p), color=c, **q)

    def corner(s, n, size, p, c, **q):
        size, q = s._q(size, q); return s.k.corner(n, size, s.at(p), color=c, **q)

    def cyl(s, n, r, l, p, c, axis='y', **q):
        _, q = s._q((r * 2, r * 2, l), q); return s.k.cyl(n, r * s.sc, l * s.sc, s.at(p), axis=axis, color=c, **q)

    def ball(s, n, r, p, c, **q):
        q.setdefault('mat', 'Plastic'); return s.k.ball(n, r * s.sc, s.at(p), color=c, **q)

    def sign(s, n, size, p, t, c, tc='#ffffff', **q):
        return s.k.sign(n, tuple(v * s.sc for v in size), s.at(p), t, face='Back', rot=(0, s.yaw, 0), color=c, text_color=tc, mat='Plastic', **q)

    def pyramid(s, n, w, h, p, c, up=1, **q):
        """Four-sided spike, base centre at p, 4 parts."""
        for i, (x, z) in enumerate(((-1, 1), (1, 1), (1, -1), (-1, -1))):
            if up > 0: rot = (0, 90 * i, 0)
            else: rot = (180, 90 * i + 90, 0)
            s.corner(n, (w / 2, h, w / 2), (p[0] + x * w / 4, p[1] + up * h / 2, p[2] + z * w / 4), c, rot=rot, **dict(q))


def pad(k, f, panel, z, glow=GOLD, c=NAVY, y=.3):
    f.box('PadGlow', (9, .6, 9), (0, .3, z), glow, mat='Neon', shadow=False)
    f.box('Pad', (8, .4, 8), (0, .5, z), c, attrs={'Panel': panel}, collide=True)
    f.box('PadInlay', (3.4, .2, 3.4), (0, .66, z), glow, rot=(0, 45, 0), shadow=False, tex=None)
    p = f.at((0, 0, z)); k.zone(p[0], p[2], 9, 9)


# ------------------------------------------------------------------ plaza
def disc(k, name, rows, top, h, col, cx=0, cz=600, **q):
    """Blocky circle of merged rows: [(half depth, half width)...] from the middle outwards."""
    z0 = 0
    for hd, hw in rows:
        if z0 == 0:
            k.box(name, (hw * 2, h, hd * 2), (cx, top - h / 2, cz), color=col, **P, **q)
        else:
            for s in (-1, 1):
                k.box(name, (hw * 2, h, hd - z0), (cx, top - h / 2, cz + s * (hd + z0) / 2), color=col, **P, **q)
        z0 = hd


def plaza(k):
    disc(k, 'PlazaEdge', [(7, 19), (11, 17), (15, 13), (19, 7)], .16, .16, STONE_EDGE, shadow=False)
    R = [(6, 18), (10, 16), (14, 12), (18, 6)]
    disc(k, 'PlazaBase', R, .24, .2, STONE_B, collide=True, shadow=False)
    for i, (x, z) in enumerate(((-12, -4), (-4, -12), (4, -12), (12, -4), (12, 4), (4, 12), (-4, 12), (-12, 4))):
        k.box('PlazaTile', (7.4, .2, 7.4), (x, .2, 600 + z), color=(STONE_A, STONE_C)[i % 2], shadow=False, **P)
    f = F(k, 0, 600)
    # landmark base: stepped, 10 across
    for r_, y0, y1, c in ((5, .1, .9, STONE_EDGE), (4.5, .5, 1.5, STONE_C)):
        f.cyl('StatueStep', r_, y1 - y0, (0, (y0 + y1) / 2, 0), c, collide=True)
    f.box('Pedestal', (6, 2, 6), (0, 2.4, 0), NAVY, collide=True)
    f.box('PedestalFoot', (6.6, .5, 6.6), (0, 1.7, 0), GOLD_DARK)
    f.box('PedestalCap', (6.8, .6, 6.8), (0, 3.5, 0), GOLD, collide=True)
    for yaw in (0, 180):
        F(k, 0, 600, yaw).sign('Plaque', (4.6, 1.1, .3), (0, 2.55, 3.05), 'SWARM', NAVY_DARK, '#ffd95a')
    statue(k)
    # four garden corners on the diagonals
    for n, (sx, sz) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        yaw = {(-1, -1): 45, (1, -1): -45, (1, 1): -135, (-1, 1): 135}[(sx, sz)]
        g = F(k, sx * 15.2, 600 + sz * 15.2, yaw)
        g.box('Planter', (11, 1.5, 3), (0, .75, -1.8), STONE_A, collide=True)
        g.box('PlanterRim', (11.6, .4, 3.6), (0, 1.55, -1.8), STONE_EDGE)
        g.box('PlanterBush', (10.4, 1, 2.4), (0, 2.1, -1.8), (GRASS_A, GRASS_B)[n % 2])
        r = random.Random(n)
        for i in range(3):
            h = r.uniform(.1, .4); c = (PINK, WHITE, GOLD, PURPLE, RED)[(i + n) % 5]
            g.box('Flower', (1.5, .7, 1.5), (-4 + i * 4, 2.5 + h, -1.8 + (-.5, .6)[i % 2]), c, rot=(0, r.uniform(0, 60), 0))
        g.box('BenchSeat', (6.4, .5, 1.9), (0, 1.9, 1), WOOD, collide=True)
        g.box('BenchBack', (6.4, 1.5, .4), (0, 3, .05), WOOD_LIGHT, tex=None)
        g.box('BenchLeg', (4.6, 1.7, .8), (0, .85, .8), NAVY, tex=None)
        for s in ((-1, 1) if sz > 0 else (1, -1))[:1]:
            lamp(g, s * 6.8, -1.8, n < 0)


def lamp(g, x, z, lit=False):
    g.box('LampFoot', (1.8, .9, 1.8), (x, .45, z), STONE_EDGE, collide=True)
    g.box('LampPost', (.8, 8.4, .8), (x, 5, z), NAVY_DARK)
    g.box('LampGlass', (1.4, 1.7, 1.4), (x, 9.3, z), '#ffe6a0', mat='Neon', light=('#ffdf9a', 18, 1) if lit else None)
    g.box('LampRoof', (2.4, .5, 2.4), (x, 10.4, z), NAVY)


def statue(k):
    f = F(k, 0, 600, 0, 3.8); G, D, L = GOLD, GOLD_DARK, '#ffe07a'
    Z1, Z2 = '#7fa06a', '#6a8a58'
    with k.group('HeroStatue'):
        # beaten zombie across the pedestal
        f.box('ZombieBody', (2.9, 1.2, 1.9), (.1, .6, 1.3), '#5b6f8c', collide=True)
        f.box('ZombieHead', (1.5, 1.5, 1.5), (-2.15, .75, 1.35), Z1, rot=(0, 12, 8))
        for z in (1.1, 1.7): f.box('ZombieEye', (.3, .34, .1), (-2.4 + (z - 1.1), .95, 2.14), INK, rot=(0, 12, 45))
        f.box('ZombieArm', (.8, .8, 2.3), (-.8, .4, 2.5), Z2, rot=(0, -14, 0))
        f.box('ZombieLeg', (2, .9, .85), (2.35, .45, 1.75), '#4a4458', rot=(0, 8, 0))
        f.box('ZombieLeg', (1.8, .9, .85), (2.2, .45, .75), '#4a4458', rot=(0, -10, 0))
        # hero
        f.box('HeroLeg', (1.2, 3, 1.3), (.85, 1.5, -.6), D, collide=True)
        f.box('HeroLeg', (1.2, 1.7, 1.3), (-.65, 2.55, 0), D, rot=(-30, 0, 0))
        f.box('HeroShin', (1.15, 1.5, 1.2), (-.65, 1.75, .75), D)
        f.box('HeroBoot', (1.4, .6, 1.8), (-.65, 1.45, 1), G)
        f.box('HeroBoot', (1.4, .6, 1.7), (.85, .3, -.52), G)
        f.box('HeroBody', (2.7, 2.6, 1.5), (.1, 4.8, -.5), G)
        f.box('HeroChest', (2.1, 1.5, .4), (.1, 5.2, .3), L)
        f.box('HeroGem', (.7, .7, .2), (.1, 5.3, .52), TEAL, mat='Neon', rot=(0, 0, 45))
        f.box('HeroHead', (1.6, 1.5, 1.5), (.1, 6.9, -.5), L)
        f.box('HeroHelm', (1.9, .8, 1.8), (.1, 7.6, -.55), G)
        for s in (-1, 1):
            f.box('HeroEye', (.25, .4, .1), (.1 + s * .36, 6.9, .28), INK)
            f.box('HeroPauldron', (1.4, .9, 1.8), (.1 + s * 1.85, 6.1, -.5), G, rot=(0, 0, s * -14))
        f.box('HeroCrest', (.5, 1.1, 2.4), (.1, 8.3, -.7), CRIMSON)
        f.box('HeroCape', (2.8, 4.6, .35), (.1, 3.7, -1.75), CRIMSON, rot=(14, 0, 0))
        f.box('HeroArm', (.95, 2.6, .95), (-1.95, 4.7, -.1), D, rot=(-25, 0, -8))
        f.box('HeroShield', (2.4, 2.8, .45), (-2.4, 4.1, .85), NAVY, rot=(0, -18, 0))
        f.box('HeroShieldRim', (2.8, 3.2, .3), (-2.36, 4.1, .72), G, rot=(0, -18, 0))
        f.box('HeroShieldGem', (1, 1, .2), (-2.5, 4.1, 1.12), G, rot=(0, -18, 45))
        # raised arm and sword (leans a little outwards)
        a = -8; v = lambda t: (2 + t * math.sin(math.radians(-a)), 6.2 + t * math.cos(math.radians(a)), -.4)
        f.box('HeroArm', (.95, 2.9, .95), v(1.3), D, rot=(0, 0, a))
        f.box('SwordGuard', (2.8, .5, .8), v(3.4), G, rot=(0, 0, a))
        f.box('SwordBlade', (1.05, 4.8, .35), v(6), '#eef6ff', rot=(0, 0, a))
        f.box('SwordTip', (.74, .74, .33), v(8.4), '#eef6ff', rot=(0, 0, a + 45))
    c = F(k, 0, 600, 0, 17.4)
    with k.group('PlazaCrystal', spin=30, bob=.7):
        c.pyramid('Crystal', 2.8, 2.6, (0, .6, 0), '#ffd23f')
        c.box('CrystalCore', (2.8, 1.2, 2.8), (0, 0, 0), '#ffe68a', mat='Neon', tex=None, fx='sparkle')
        c.pyramid('Crystal', 2.8, 2.6, (0, -.6, 0), '#ffb92e', up=-1)
        for s in (-1, 1):
            c.box('CrystalShard', (.6, 1.6, .6), (s * 2.7, 0, 0), '#fff2b8', rot=(0, 45, 0))
            c.box('CrystalShard', (.6, 1.6, .6), (0, 0, s * 2.7), '#fff2b8', rot=(0, 45, 0))


# ------------------------------------------------------------------ boss hall
def boss_hall(k):
    with k.group('BossHall'):
        f = F(k, 57, 574)
        f.box('HallEdge', (62, .4, 36), (0, .2, 0), INK, collide=True)
        f.box('HallFloor', (60, .3, 34), (0, .35, 0), DARK, collide=True)
        for i in range(8):
            for j in (1, 3):
                if (i + j // 2) % 2 == 0: f.box('HallTile', (7.1, .2, 8.1), (-26.2 + i * 7.5, .46, -12.7 + j * 8.5), (DARK_B, DARK_C)[(i // 2 + j) % 2], shadow=False)
        f.box('CarpetTrim', (9.4, .2, 18.2), (0, .54, 8.7), GOLD, shadow=False)
        f.box('CarpetTrim', (56, .2, 6.2), (0, .52, 3), GOLD, shadow=False)
        f.box('Carpet', (55, .2, 5.2), (0, .59, 3), CRIMSON, shadow=False)
        f.box('Carpet', (8.4, .2, 17.6), (0, .63, 8.9), CRIMSON, shadow=False)
        # back wall with four framed bays
        f.box('HallWall', (59, 15, 2), (0, 7.7, -16.6), DARK, collide=True)
        f.box('HallSkirt', (59.4, 2, 2.8), (0, 1.4, -16.4), INK, collide=True)
        f.box('HallBeam', (61, 2, 4), (0, 15.8, -15.8), DARK_C)
        f.box('HallBeamTrim', (61.4, .6, 4.4), (0, 14.7, -15.7), GOLD_DARK)
        f.box('HallCornice', (61.8, .7, 4.4), (0, 17.1, -15.7), INK)
        tint = ('#3d6b4c', '#3c6a96', '#8a3a24', '#6d3a94')
        for i, x in enumerate((-21, -7, 7, 21)):
            f.box('BayPanel', (10.4, 11.6, .5), (x, 8.3, -15.3), tint[i])
        for i, x in enumerate((-28, -14, 0, 14, 28)):
            f.box('ColumnBase', (3.9, 1.6, 4), (x, 1.2, -13.6), INK, collide=True)
            f.cyl('Column', 1.35, 12, (x, 8, -13.6), DARK_C, collide=True)
            f.box('ColumnCap', (3.6, 1.2, 3.8), (x, 14, -13.7), GOLD_DARK)
            f.box('Banner', (2.3, 6.6, .25), (x, 9.6, -12.1), CRIMSON)
            f.box('BannerTail', (1.62, 1.62, .23), (x, 6.3, -12.11), CRIMSON, rot=(0, 0, 45))
            f.box('BannerMark', (1.1, 1.1, .2), (x, 10.2, -11.92), GOLD, rot=(0, 0, 45))
            if i % 2 == 0: f.box('FinialBlock', (3, 1.6 + i % 2 * -.4 + (i == 2), 3), (x, 18.1, -15.6), DARK_C)
            if i % 2 == 0: f.box('FinialGem', (1.9, 1.9, 1), (x, 19.9 + (i == 2) * .5, -15.6), GOLD, rot=(0, 0, 45), tex=None)
        # low side and front walls
        for s in (-1, 1):
            f.box('LowWall', (1.6, 2.4, 26), (s * 29.6, 1.5, 1.4), DARK_C, collide=True)
            f.box('LowWallCap', (2.2, .5, 26.4), (s * 29.7, 2.9, 1.4), INK)
            f.box('LowWall', (15.4, 2.4, 1.6), (s * 21.2, 1.5, 15.6), DARK_C, collide=True)
            f.box('LowWallCap', (15.8, .5, 2.2), (s * 21.2, 2.92, 15.6), INK)
            f.box('CornerPost', (3, 4.4, 3), (s * 29, 2.4, 15.6), DARK, collide=True)
            # brazier on the front wall
            x = s * 21.2
            f.box('BrazierFoot', (2.6, 3.4, 2.6), (x, 1.9, 15.6), DARK, collide=True)
            f.cyl('BrazierBowl', 1.9, 1.1, (x, 4.1, 15.6), INK)
            f.box('Coals', (1.7, .8, 1.7), (x, 4.9, 15.6), '#ff7a22', mat='Neon', rot=(0, 30, 0), fx='fire', light=('#ff9040', 20, 1.6))
            # arch pillar
            x = s * 10.5
            f.box('ArchBase', (4.4, 2, 4), (x, 1.4, 15.4), INK, collide=True)
            f.box('ArchPillar', (3, 11.4, 2.8), (x, 7, 15.4), DARK_C, collide=True)
            f.box('ArchInset', (1.6, 7.6, .4), (x, 7, 16.75), CRIMSON_D)
            f.box('ArchGem', (1, 1, .3), (x, 7.6, 16.95), GOLD, rot=(0, 0, 45))
            f.box('ArchCollar', (3.8, .9, 3.6), (x, 12.4, 15.4), GOLD_DARK)
            f.wedge('ArchBrace', (2.6, 3, 3.4), (s * 7.4, 11.4, 15.4), DARK_C, rot=(180, s * 90 + 180, 0))
        f.box('ArchBeam', (26, 3.6, 3), (0, 14.7, 15.4), DARK)
        f.box('ArchBeamTrim', (26.8, .6, 3.7), (0, 16.4, 15.4), INK)
        f.box('SignFrame', (17.4, 4, .6), (0, 14.6, 16.9), GOLD)
        f.sign('Sign', (16.2, 3, .4), (0, 14.6, 17.15), 'BOSSES', CRIMSON_D, '#ffe9a8')
        skull(F(k, 57, 589.4, 0, 16.7))
    for i, (x, fn) in enumerate(((36, brute), (50, frost), (64, magma), (78, queen))):
        with k.group(f'BossStand{i + 1}'):
            g = F(k, x, 567.6)
            g.cyl('StandFoot', 5.1, .9, (0, .8, 0), INK, collide=True)
            g.cyl('StandTrim', 4.75, .4, (0, 1.95, 0), GOLD)
            g.cyl('Stand', 4.5, 2, (0, 1.5, 0), DARK_C, collide=True)
            g.sign('Plaque', (5, 1, .3), (0, 1.55, 4.75), f'WAVE {25 * (i + 1)}', INK, '#ffe9a8')
            fn(F(k, x, 567.4, 0, 2.5))


def skull(f):
    f.box('SkullCranium', (6, 3.6, 4), (0, 3.6, 0), BONE)
    f.box('SkullTop', (4.6, .8, 3.2), (0, 5.7, 0), BONE)
    f.box('SkullCheek', (4.2, 1.8, 3.4), (0, 1.2, .2), BONE_D)
    for s in (-1, 1):
        f.box('SkullSocket', (1.6, 1.6, .3), (s * 1.45, 3.2, 1.95), INK, rot=(0, 0, s * 8))
        f.box('SkullEye', (.6, .6, .2), (s * 1.4, 3.1, 2.12), '#ff4a3a', mat='Neon', rot=(0, 0, 45))
        horn(f, s, 3, 4.4, 0, BONE_D, ((1.6, 2.2, 60), (1.25, 2.1, 25), (.8, 2, 0)))
    f.box('SkullNose', (.7, .8, .3), (0, 1.95, 1.9), INK, rot=(0, 0, 45))
    for i in range(4): f.box('SkullTooth', (.75, .9, .5), (-1.35 + i * .9, .6, 1.85), BONE)


def horn(f, s, x, y, z, c, segs, tip=None, tilt=0):
    """Chain of boxes: (thickness, length, angle from vertical) going outwards on side s."""
    for i, (w, l, a) in enumerate(segs):
        dx, dy = math.sin(math.radians(a)), math.cos(math.radians(a))
        f.box('Horn', (w, l + w * .3, w), (s * (x + dx * l / 2), y + dy * l / 2, z), tip if tip and i == len(segs) - 1 else c, rot=(0, 0, -s * a), tex=None)
        x, y = x + dx * l * .92, y + dy * l * .92


def brute(f):
    A, B, C_ = '#8fa886', '#748c6e', '#a9bf9d'
    f.box('Chest', (5.4, 1.8, 3.2), (0, .9, -.2), B, collide=True)
    f.box('ChestPlate', (3.4, 1.2, .5), (0, .8, 1.55), A)
    f.box('Head', (3.8, 3.2, 3.2), (0, 3.5, .1), A, collide=True)
    f.box('HeadTop', (3, .8, 2.6), (0, 5.3, 0), C_)
    f.box('Brow', (4.2, .8, .9), (0, 4.4, 1.7), B)
    f.box('Jaw', (4.4, 1.3, 3.5), (0, 2.2, .5), C_)
    f.box('Mouth', (3.2, .3, .2), (0, 2.75, 2.2), INK)
    f.box('Nose', (1.1, .9, .7), (0, 3.6, 1.9), C_)
    for s in (-1, 1):
        f.box('Shoulder', (2.4, 2.2, 3), (s * 2.9, 1.1, -.2), A, rot=(0, 0, -s * 10))
        f.box('ShoulderSpike', (1, 1.6, 1), (-3.2, 2.7, -.2), BONE_D, rot=(0, 45, 14)) if s < 0 else f.box('Strap', (.7, 2.5, 3.3), (2.3, 1.2, -.1), WOOD_DARK, tex=None)
        f.box('Eye', (.7, .45, .2), (s * 1.05, 3.85, 1.75), '#ffd23f', mat='Neon')
        f.box('Tusk', (.6, 1.25, .6), (s * 1.75, 2.75, 2.35), BONE, rot=(0, 0, s * 8))
        horn(f, s, 1.5, 5, 0, BONE_D, ((1.2, 1.5, 65), (.9, 1.6, 10)), BONE)


def frost(f):
    A, B, C_, ICE = '#a8c6de', '#86a8c6', '#cfe4f3', '#8fe6ff'
    f.box('Chest', (6, 2, 3.2), (0, 1, -.2), B, collide=True)
    f.box('Head', (3, 3.2, 2.8), (0, 3.5, 0), A, collide=True)
    f.box('Hood', (3.8, 3.6, 2.2), (0, 3.7, -.7), B)
    f.box('Brow', (3.2, .6, .6), (0, 4.4, 1.4), C_)
    f.box('Nose', (.6, 1.1, .6), (0, 3.7, 1.55), C_)
    for i, (x, h) in enumerate(((-1.2, 1.6), (-.6, 2.2), (0, 2.8), (.6, 2.2), (1.2, 1.6))):
        f.box('Beard', (.68, h, .7), (x, 3.1 + .06 * (i % 2) - h / 2, 1.45 + .03 * (i % 2)), (C_, WHITE)[i % 2])
    f.box('CrownBand', (4, .7, 3.2), (0, 5.4, -.3), GOLD)
    for x, h in ((-1.5, 1.6), (0, 2.6), (1.5, 1.6)):
        f.box('CrownIce', (.8, h, .8), (x, 5.7 + h / 2 - .1, .4), ICE, rot=(0, 45, -x * 6))
    for s in (-1, 1):
        f.box('Eye', (.6, .35, .2), (s * .8, 3.9, 1.42), '#5fe4ff', mat='Neon', rot=(0, 0, s * 12))
        f.box('Pauldron', (2.2, 1, 3.4), (s * 2.7, 2.3, -.2), C_, rot=(0, 0, -s * 12))
        f.box('IceShard', (.9, 2.6, .9), (s * 3, 3.6, -.6), ICE, rot=(0, 45, -s * 18))


def magma(f):
    A, B, C_, HOT = '#6b5358', '#523e45', '#866a6b', '#ff7a22'
    f.box('Chest', (5.6, 1.9, 3.2), (0, .95, -.2), B, collide=True)
    f.box('Crack', (.35, 1.5, .2), (.5, .95, 1.45), HOT, mat='Neon', rot=(0, 0, 25))
    f.box('Head', (3.4, 2.8, 3), (0, 3.7, 0), A, collide=True)
    f.box('Snout', (2.2, 1.4, 1.3), (0, 3.1, 1.8), C_)
    f.box('Jaw', (2.8, .8, 2.6), (0, 2, 1), B, rot=(8, 0, 0))
    f.box('MouthGlow', (1.9, .35, .9), (0, 2.42, 1.85), HOT, mat='Neon')
    for s in (-1, 1):
        f.box('Shoulder', (2.2, 2.1, 3), (s * 2.9, 1.1, -.2), A, rot=(0, 0, -s * 14))
        f.box('Brow', (1.8, .7, .8), (s * .9, 4.5, 1.5), B, rot=(0, 0, s * 20))
        f.box('Eye', (.75, .4, .2), (s * .95, 4, 1.52), '#ffc83a', mat='Neon', rot=(0, 0, s * 18))
        f.box('Fang', (.4, .9, .4), (s * .8, 2.3, 2.3), BONE)
        horn(f, s, 1.3, 4.7, -.2, '#3a2c33', ((1.4, 1.5, 70), (1.2, 1.6, 20), (.8, 1.9, -30)), HOT)
    f.box('Crest', (.8, 1.2, 2.6), (0, 5.3, -.3), C_)


def queen(f):
    A, B, C_, EYE = '#9a80c0', '#7a629e', '#b9a2d8', '#8dff5a'
    f.box('Chest', (4.6, 1.8, 3), (0, .9, -.2), B, collide=True)
    f.box('ChestPlate', (2.8, 1.5, .5), (0, 1, 1.4), C_)
    f.box('Neck', (1.8, 1.2, 1.8), (0, 2.2, 0), B)
    f.box('Head', (3.2, 2.2, 2.8), (0, 3.6, .2), A, collide=True)
    f.box('HeadDome', (2.6, 1.3, 2.8), (0, 5.1, -.4), C_)
    f.box('Face', (1.8, 1.4, .6), (0, 3, 1.7), C_)
    f.box('CollarMid', (2.4, 5.4, .5), (0, 3.6, -1.5), B)
    for s in (-1, 1):
        f.box('Collar', (1.7, 5.2, .45), (s * 1.9, 3.5, -1.42), A, rot=(0, 0, -s * 22))
        f.box('Shoulder', (2, 1.4, 2.4), (s * 2.6, 1, 0), C_, rot=(0, 0, -s * 18))
        for x, y, w in ((.95, 4.1, .85), (1.3, 3.2, .5)):
            f.box('Eye', (w, w, .3), (s * x, y, 1.6), EYE, mat='Neon', rot=(0, 0, 45))
        f.box('Mandible', (.6, 1.5, .7), (s * 1.15, 2.2, 1.9), BONE, rot=(0, 0, s * -12))
        f.box('MandibleTip', (.45, .9, .55), (s * .85, 1.4, 2.05), BONE, rot=(0, 0, s * 40))
        horn(f, s, .7, 5.6, .3, B, ((.4, 1.3, 25), (.35, 1.2, 60)), EYE)


# ------------------------------------------------------------------ south strip
def south_floor(k):
    k.box('SouthEdge', (68, .16, 33), (0, .08, 672.5), color=STONE_EDGE, shadow=False, **P)
    k.box('SouthBase', (66, .2, 31), (0, .14, 672.5), color=STONE_B, collide=True, shadow=False, **P)
    for i in range(8):
        for j in range(2):
            if (i + j) % 2 == 0: k.box('SouthTile', (7.8, .2, 7.3), (-28.7 + i * 8.2, .2, 660.8 + j * 7.8), color=(STONE_A, STONE_C)[(i // 2 + j) % 2], shadow=False, **P)


def leaderboard(k, x, yaw, title, key, col):
    with k.group('Leaderboard' + key):
        f = F(k, x, 676, 180 + yaw)
        f.box('Step', (21, .9, 7), (0, .55, 0), STONE_EDGE, collide=True)
        f.box('Step', (19.4, .8, 5.4), (0, 1.2, 0), STONE_A, collide=True)
        f.box('Back', (17, 19, 1), (0, 11, -.6), WOOD_DARK, collide=True)
        for s in (-1, 1):
            f.box('FramePost', (2.2, 20, 2.4), (s * 8.4, 11.4, 0), WOOD, collide=True)
            f.box('PostFoot', (3, 1.6, 3.2), (s * 8.4, 2.2, 0), GOLD_DARK)
            f.box('PostCap', (3, 1, 3.2), (s * 8.4, 21.7, 0), GOLD)
            f.box('Trim', (.5, 16.8, .6), (s * 7.1, 12, .55), GOLD)
        f.box('FrameBottom', (15, 1.6, 2), (0, 2.8, 0), WOOD)
        f.box('Trim', (14.7, .5, .6), (0, 3.8, .55), GOLD); f.box('Trim', (14.7, .5, .6), (0, 20.2, .55), GOLD)
        f.box('Screen', (14, 16, .4), (0, 12, .3), '#1b2140', tex=None, rot=(0, 180, 0), attrs={'Board': key})
        f.box('HeadFrame', (16.6, 4.6, 1.6), (0, 22.8, .2), GOLD)
        f.sign('Sign', (15.2, 3.4, .4), (0, 22.8, 1), title, col)
        e = F(k, *f.at((0, 0, .2))[::2], 180 + yaw, 25.1)
        if key == 'Waves':  # trophy cup
            e.box('CupFoot', (3, .8, 1.8), (0, .4, 0), GOLD_DARK); e.box('CupStem', (.9, 1.2, .9), (0, 1.2, 0), GOLD)
            e.box('Cup', (3.2, 2.4, 2), (0, 2.9, 0), GOLD); e.box('CupRim', (3.8, .5, 2.5), (0, 4.2, 0), '#ffe07a')
            for s in (-1, 1): e.box('CupHandle', (.9, 1.5, .5), (s * 2, 3.1, 0), GOLD_DARK)
            e.box('CupStar', (1, 1, .2), (0, 2.9, 1.05), WHITE, rot=(0, 0, 45))
        else:  # crossed swords
            for s in (-1, 1):
                q = lambda t, z: (s * (-2.7 + t * .707), .2 + t * .707, z)
                e.box('CrossBlade', (.9, 5, .3), q(3.6, s * .2), '#c4d6e6', rot=(0, 0, -s * 45))
                e.box('CrossGuard', (2.1, .5, .6), q(1.3, s * .2), GOLD, rot=(0, 0, -s * 45))


def daily(k):
    with k.group('DailyChest'):
        f = F(k, 0, 680, 180)
        f.box('Plinth', (17, .9, 10.4), (0, .6, 0), STONE_EDGE, collide=True)
        f.box('Plinth', (15.6, .8, 9), (0, 1.3, 0), STONE_C, collide=True)
        c = F(k, 0, 680, 180, 1.7); W2 = '#b5623a'
        c.box('ChestBody', (11, 4.6, 6.6), (0, 2.3, 0), W2, tex='planks', collide=True)
        for x in (-5.2, 5.2): c.box('ChestBand', (1.2, 4.9, 7.1), (x, 2.35, 0), GOLD)
        for y in (.5, 4.5):
            c.box('ChestRim', (11.5, .8, .5), (0, y, 3.4), GOLD_DARK)
        for x in (-2.7, 2.7): c.box('ChestStrap', (.8, 3.4, .4), (x, 2.5, 3.28), GOLD)
        c.box('Lock', (2.2, 2.4, .7), (0, 3.4, 3.7), GOLD); c.box('LockHole', (.6, 1, .2), (0, 3.3, 4.08), INK)
        # lid, hinge at the back top edge, opened by t degrees
        t = math.radians(-68)
        def lid(n, size, y, z, col, x=0, **q):
            z += 3.3; c.box(n, size, (x, 4.7 + y * math.cos(t) - z * math.sin(t), -3.3 + y * math.sin(t) + z * math.cos(t)), col, rot=(-68, 0, 0), **q)
        lid('Lid', (11, 1.6, 6.6), .8, 0, W2, tex='planks'); lid('Lid', (10.8, 1, 4.6), 2, 0, WOOD, tex='planks')
        lid('LidInside', (9.4, .3, 5.2), -.05, 0, '#4a2616', tex=None)
        for x in (-5.2, 5.2): lid('LidBand', (1.2, 2, 7), .85, 0, GOLD, x)
        lid('LidRim', (11.5, .8, .5), .34, 3.4, GOLD_DARK)
        # treasure
        c.box('Gold', (9.4, 1, 5), (0, 5.1, .1), GOLD, fx='sparkle', light=('#ffd45a', 16, 1.6))
        c.box('Gold', (6.4, 1, 3.6), (-.4, 5.9, -.2), '#ffd95a', rot=(0, 6, 0)); c.box('Gold', (3.2, .9, 2.2), (-.6, 6.7, -.4), GOLD, rot=(0, -12, 0))
        r = random.Random(4)
        for i, (x, y, z) in enumerate(((-3.6, 5.9, 1.4), (3.4, 5.9, 1.2), (1.6, 6.5, 1.5), (-1.8, 6.6, 1.2), (3.6, 6, -1.2), (.4, 7.4, -.3))):
            c.cyl('Coin', .85, .3, (x, y, z), ('#ffe07a', GOLD_DARK)[i % 2], axis='z', rot=(r.uniform(-50, -15), r.uniform(-40, 40), 0), tex=None)
        for x, y, z, col in ((-2.4, 6.5, 2, RED), (2.6, 6.4, .3, TEAL), (.2, 5.9, 2.2, PURPLE)):
            c.box('Gem', (1.1, 1.1, 1.1), (x, y, z), col, rot=(-35.26, 20, 45))
        for x, z, n in ((-7, 6.2, 3), (6.8, 6.2, 2)):
            f.cyl('CoinStack', .9, .4 * n, (x, .28 + .2 * n, z), GOLD, tex=None)
        # sign on two posts behind the lid
        for s in (-1, 1):
            f.box('SignPost', (1.4, 14.6, 1.4), (s * 7, 8.8, -3.8), WOOD_DARK, collide=True); f.box('SignPostCap', (2, .7, 2), (s * 7, 16.3, -3.8), GOLD)
        f.box('SignFrame', (13, 4.6, 1), (0, 14.4, -3.5), GOLD); f.sign('Sign', (11.8, 3.4, .4), (0, 14.4, -2.9), 'DAILY', RED)
        pad(k, f, 'Daily', 11.6)


def dummy(k, x, z, yaw, col):
    f = F(k, x, z, yaw)
    f.box('DummyFoot', (3.4, .6, 3.4), (0, .5, 0), WOOD_DARK, rot=(0, 45, 0))
    f.box('DummyPost', (.9, 3, .9), (0, 2, 0), WOOD, collide=True)
    f.box('DummyBody', (2.8, 3.2, 1.9), (0, 4.4, 0), '#ecc56a', collide=True)
    f.box('DummyArms', (6.4, .9, .9), (0, 5.2, -.1), WOOD)
    f.box('DummyHead', (1.9, 1.8, 1.8), (0, 7, 0), '#f3d68a')
    f.box('DummyHelm', (2.2, .8, 2.1), (0, 7.9, 0), col)
    for s in (-1, 1): f.box('DummyEye', (.5, .22, .1), (s * .42, 7, .93), INK, rot=(0, 0, 45 * s))
    for r_, d, c in ((1.2, .1, RED), (.7, .18, WHITE), (.3, .26, RED)): f.cyl('Target', r_, .3, (0, 4.7, .9 + d), c, axis='z', tex=None, shadow=False)


def training(k):
    with k.group('TrainingYard'):
        f = F(k, -62, 672)
        f.box('YardEdge', (42, .2, 32), (0, .1, 0), DIRT_B, shadow=False)
        f.box('YardSand', (40, .2, 30), (0, .18, 0), '#f0cf8e', shadow=False, collide=True)
        for i, x in enumerate((-12, 0, 12)):
            f.box('YardMat', (8, .2, 9), (x, .24, 5), (RED, BLUE, GREEN)[i], shadow=False)
            dummy(k, -62 + x, 680, 180, (RED, BLUE, GREEN)[i])
        for x in (-82, -68.7, -55.3, -42): f.box('FencePost', (1.8, 4.8, 1.8), (x + 62, 2.4, 15.8), WOOD_DARK, tex='studs')
        for x in (-82, -42): f.box('FencePost', (1.8, 4.8, 1.8), (x + 62, 2.4, -11.5), WOOD_DARK, tex='studs')
        for h in (1.5, 3.4):
            f.box('FenceRail', (40, 1, .7), (0, h, 15.8), WOOD)
            for x in (-20, 20): f.box('FenceRail', (.7, 1, 27), (x, h, 2), WOOD)
        for size, p in (((41, 9, 1), (0, 4.5, 15.8)), ((1, 9, 28), (-20, 4.5, 2)), ((1, 9, 28), (20, 4.5, 2))):
            f.box('FenceBlock', size, p, WOOD, alpha=1, collide=True, tex=None, shadow=False)
        # weapon rack
        g = F(k, -79.4, 670, 90)
        for s in (-1, 1): g.box('RackPost', (.8, 4.4, .8), (s * 3.6, 2.4, 0), WOOD_DARK, collide=True)
        for y in (1.6, 4): g.box('RackBar', (7.8, .6, .6), (0, y, .2), WOOD)
        for i, x in enumerate((-2.2, 0, 2.2)):
            g.box('RackBlade', (.7, 3.4, .25), (x, 3.9, .6), '#dfe9f2', rot=(-6, 0, 0))
            g.box('RackGuard', (1.7, .4, .6), (x, 2.1, .75), (GOLD, TEAL, GOLD)[i])
        # the sign stands west of the entrance and looks at the arriving player
        b = F(k, -73, 658.6, 180)
        for s in (-1, 1): b.box('BoardLeg', (1, 3.4, .8), (s * 3.6, 1.7, 0), WOOD_DARK, collide=True)
        b.box('BoardFrame', (13, 4.4, 1), (0, 5.4, 0), WOOD, collide=True)
        b.sign('Sign', (11.6, 3, .4), (0, 5.4, .5), 'TRAINING', NAVY)


def inventory(k):
    with k.group('Inventory'):
        f = F(k, 60, 679, 180)
        f.box('Deck', (26, .8, 15), (0, .4, 0), STONE_EDGE, collide=True)
        f.box('Deck', (24.6, .4, 13.6), (0, .8, 0), WOOD_LIGHT, tex='planks', collide=True)
        f.box('Wall', (23, 13, 1), (0, 7.2, -6), '#5f83d8', tex='planks', collide=True)
        for s in (-1, 1):
            f.box('Post', (1.6, 14.4, 1.6), (s * 11.4, 8, -5.6), WOOD_DARK, collide=True)
            f.box('Post', (1.6, 12.6, 1.6), (s * 11.4, 7, 5), WOOD_DARK, collide=True)
            f.box('PostFoot', (2.4, 1.4, 2.4), (s * 11.4, 1.6, 5), GOLD_DARK)
        f.box('Beam', (25.4, 1.2, 1.4), (0, 13.3, 5), WOOD_DARK)
        for i in range(5):  # striped awning
            x = -10.4 + i * 5.2; c = (BLUE, WHITE)[i % 2]
            f.box('Awning', (5.2, .7, 14.6), (x, 14.9, 0), c, rot=(9, 0, 0))
            f.box('AwningDrip', (5.2, 1.9 if i % 2 else 2.4, .5), (x, 12.95 if i % 2 else 12.7, 7.1), c)
        f.box('SignFrame', (17.6, 4.6, 1), (0, 16.8, 6), GOLD); f.sign('Sign', (16.4, 3.4, .4), (0, 16.8, 6.6), 'INVENTORY', NAVY)
        # giant backpack
        f.box('PackStand', (9, .8, 7), (0, 1.3, -.6), NAVY, collide=True)
        p = F(k, *f.at((0, 0, -.8))[::2], 180, 1.7); R1, R2, R3 = '#f0562f', '#a83218', '#ff9a4d'
        p.box('PackBody', (6.4, 7, 3.6), (0, 3.5, 0), R1, collide=True)
        p.box('PackFlap', (6.8, 2.6, 4), (0, 6.3, .15), R3); p.box('PackFlapEdge', (6.9, .5, 4.15), (0, 5, .15), R2, tex=None)
        p.box('PackPocket', (4.6, 2.8, 1.2), (0, 1.9, 2.2), R3); p.box('PocketFlap', (4.9, .9, 1.45), (0, 3.2, 2.2), R2)
        p.box('PocketClasp', (.9, 1.1, .3), (0, 2.8, 2.95), GOLD)
        for s in (-1, 1):
            p.box('PackStrap', (.8, 4, .3), (s * 1.9, 5, 2.2), WOOD_DARK); p.box('PackBuckle', (1.2, .9, .35), (s * 1.9, 4.5, 2.32), GOLD)
            p.box('SidePocket', (1.2, 2.8, 2.4), (s * 3.6, 1.7, .1), R2)
        p.box('PackHandle', (2.2, 1.3, .6), (0, 8.4, -1), WOOD_DARK)
        p.cyl('Bedroll', 1.05, 7.2, (0, 8.5, .6), TEAL, axis='x', light=('#fff0d0', 16, .9))
        for s in (-1, 1): p.cyl('BedrollStrap', 1.1, .5, (s * 2, 8.5, .6), WOOD_DARK, axis='x', tex=None)
        # goods at both sides
        f.box('Crate', (4, 4, 4), (-8, 3, -2.6), WOOD, tex='planks', collide=True)
        f.box('Helmet', (2.2, 1.8, 2.2), (-8, 5.9, -2.6), '#b9c6d4'); f.box('HelmetVisor', (1.7, .4, .2), (-8, 6.1, -1.45), INK); f.box('HelmetCrest', (.5, .9, 2), (-8, 7.4, -2.6), RED)
        f.box('Crate', (3, 3, 3), (-8.6, 2.5, 1.8), WOOD_LIGHT, tex='planks', rot=(0, 14, 0), collide=True)
        f.box('PotionShelf', (5, 3, 3), (7.6, 2.5, -3), WOOD, tex='planks', collide=True); f.box('CrateLid', (5.4, .5, 3.4), (7.6, 4.2, -3), WOOD_DARK)
        for x, c in ((6.1, RED), (7.6, GREEN), (9.1, PURPLE)):
            f.box('Potion', (1.2, 1.4, 1.2), (x, 5.15, -2.8), c); f.box('PotionNeck', (.6, .7, .6), (x, 6.2, -2.8), WHITE)
        pad(k, f, 'Inventory', 13, TEAL)


def build(k):
    plaza(k)
    for n, x, z in ((1, -8, 612), (2, 8, 612), (3, -14, 604), (4, 14, 604)): k.spawn(f'Spawn{n}', x, z)
    boss_hall(k)
    south_floor(k)
    leaderboard(k, -22, -12, 'TOP WAVES', 'Waves', BLUE)
    leaderboard(k, 22, 12, 'TOP KILLS', 'Kills', RED)
    daily(k); training(k); inventory(k)
