"""Frost arena, north-east quarter: abandoned nordic mountain village.
Stave long hall, frozen fountain square, market square, five timber houses, watchtower, well, pines."""
import math, random
from mathutils import Vector
from swarmkit import rot_matrix

SNOW, SNOW2, ICE, DEEP, CYAN = '#e9f2fb', '#cfe0ef', '#9fdcf5', '#5fb4e0', '#4fe3ff'
DARK, WOOD, TRIM, SHINGLE = '#3a3034', '#6e5547', '#dfe8f0', '#3d4c60'
STONE, STONE2, NAVY, IRON, WARM = '#66758a', '#8496aa', '#274c86', '#2b323d', '#ffb45a'
PINE = '#2f5a5c'
RED, YEL = '#a8443c', '#d9a441'


class G:
    """Local frame: +Z is the front."""
    def __init__(self, k, x, z, yaw=0, y=0):
        self.k, self.p, self.R, self.yaw = k, Vector((x, y, z)), rot_matrix((0, yaw, 0)), yaw

    def _t(self, pos, rot):
        e = (self.R @ rot_matrix(rot)).to_euler('ZXY')
        return tuple(self.p + self.R @ Vector(pos)), tuple(math.degrees(a) for a in e)

    def box(self, n, s, pos, rot=(0, 0, 0), color=WOOD, **kw):
        p, r = self._t(pos, rot); return self.k.box(n, s, p, r, color=color, **kw)

    def wedge(self, n, s, pos, rot=(0, 0, 0), color=WOOD, **kw):
        p, r = self._t(pos, rot); return self.k.wedge(n, s, p, r, color=color, **kw)

    def corner(self, n, s, pos, rot=(0, 0, 0), color=WOOD, **kw):
        p, r = self._t(pos, rot); return self.k.corner(n, s, p, r, color=color, **kw)

    def cyl(self, n, rad, l, pos, axis='y', rot=(0, 0, 0), color=WOOD, **kw):
        p, r = self._t(pos, rot); return self.k.cyl(n, rad, l, p, axis, r, color=color, **kw)

    def ball(self, n, rad, pos, color=WOOD, **kw):
        return self.k.ball(n, rad, self._t(pos, (0, 0, 0))[0], color=color, **kw)

    def planks(self, n, s, pos, rot=(0, 0, 0), color=WOOD, **kw):
        return self.box(n, s, pos, rot, color, mat='Plastic', tex='planks', **kw)

    def pyramid(self, n, w, h, pos, color, d=None, **kw):
        """Four corner wedges, peak in the middle; pos = centre of the base."""
        x, y, z = pos; d = d or w
        for i, (sx, sz) in enumerate(((-1, 1), (1, 1), (1, -1), (-1, -1))):
            s = (w / 2, h, d / 2) if i % 2 == 0 else (d / 2, h, w / 2)
            self.corner(n, s, (x + sx * w / 4, y + h / 2, z + sz * d / 4), (0, 90 * i, 0), color, **kw)

    def gable(self, n, W, D, rise, y, x=0, z=0, color=WOOD, **kw):
        for s in (-1, 1):
            self.wedge(n, (D, rise, W / 2), (x + s * W / 4, y + rise / 2, z), (0, -90 * s, 0), color, **kw)

    def roof(self, W, D, rise, y, x=0, z=0, ov=2, oz=1.6, t=.7, snow=.8, horns=2.2, lobes=None, trim=TRIM, ends=(1, -1), rng=None):
        """Two steep slabs with thick snow, white barge boards crossing over the ridge."""
        a = math.atan2(rise, W / 2); run = math.hypot(rise, W / 2) + ov; deg = math.degrees(a)
        for s in (-1, 1):
            def at(l, up, zz=0):  # point at distance l down the slope, up above it
                return (x + s * (math.cos(a) * l + math.sin(a) * up), y + rise - math.sin(a) * l + math.cos(a) * up, z + zz)
            r = (0, 0, -s * deg)
            self.planks('RoofShingles', (run, t, D + 2 * oz), at(run / 2, t / 2), r, SHINGLE)
            L = run * (.62 if lobes else .92)
            self.box('RoofSnow', (L, snow, D + 2 * oz - .7), at(L / 2, t + snow / 2 - .05), r, SNOW)
            if lobes:
                e = -(D + 2 * oz - 1) / 2; w0 = (D + 2 * oz - 1) / lobes
                for i in range(lobes):
                    q = run * rng.uniform(.16, .37); w = w0 * rng.uniform(.8, .96)
                    self.box('RoofSnowLobe', (q + .6, snow - .12, w), at(L + q / 2 - .3, t + (snow - .12) / 2 - .05, e + w0 * (i + .5)), r, SNOW)
            for e in ends:
                self.box('BargeBoard', (run + horns, 1.15, .5), at(run / 2 - horns / 2, .35, e * (D / 2 + oz + .1 + .06 * s)), r, trim)
        self.cyl('RidgeSnow', .8, D + 2 * oz - .5, (x, y + rise + t + .35, z), 'z', color=SNOW)

    def drift(self, w, h, d, x, z, yaw):
        self.wedge('SnowDrift', (w, h, d), (x, h / 2, z), (0, yaw, 0), '#d3e0ee', mat='Sand', shadow=False)


def lantern(g, x, y, z, light=False, s=1.0):
    g.box('LanternGlow', (.8 * s, 1.1 * s, .8 * s), (x, y, z), color=WARM, mat='Neon', shadow=False, light=('#ff9a45', 22, 1.6) if light else None)
    g.box('LanternCap', (1.25 * s, .3, 1.25 * s), (x, y + .7 * s, z), color=IRON, shadow=False)


def lamp_post(k, x, z, yaw=0):
    g = G(k, x, z, yaw)
    g.box('LampFoot', (1.5, .8, 1.5), (0, .4, 0), color=STONE)
    g.box('LampPost', (.6, 9.6, .6), (0, 5.2, 0), color=DARK)
    g.box('LampArm', (.4, .4, 2.8), (0, 9.4, 1.1), color=DARK)
    g.box('LampSnow', (.95, .4, .95), (0, 10.2, 0), color=SNOW)
    lantern(g, 0, 8.2, 2.1)


def windows(g, axis, L, x, y, z, w, h, shut, lit=True, trim=TRIM, sill=True):
    """Pair of windows on opposite walls, made of parts that run through the house."""
    def b(n, along, up, thick, dy=0, off=0, **kw):
        s = (L + thick, up, along) if axis == 'x' else (along, up, L + thick)
        p = (x, y + dy, z + off) if axis == 'x' else (x + off, y + dy, z)
        g.box(n, s, p, shadow=False, **kw)
    b('WindowFrame', w + .9, h + .9, .5, color=trim)
    b('WindowGlass', w, h, .6, color='#ffc873' if lit else '#5b86ab')
    b('WindowBarV', .22, h, .75, color=trim)
    if sill:
        b('WindowBarH', w, .22, .8, dy=h * .1, color=trim)
        b('WindowSill', w + 1.5, .5, 1.6, dy=-h / 2 - .45, color=SNOW)
    if shut:
        b('Shutter', w * 2 + 1.2, h + .4, .4, color=shut)


def barrel(g, x, z, y=0, c=WOOD):
    g.cyl('Barrel', 1.15, 2.8, (x, y + 1.4, z), color=c)
    g.cyl('BarrelHoop', 1.24, 1.5, (x, y + 1.4, z), color=IRON, shadow=False)
    g.cyl('BarrelBand', 1.27, 1.0, (x, y + 1.4, z), color=c, shadow=False)
    g.cyl('BarrelSnow', 1.0, .35, (x, y + 2.9, z), color=SNOW, shadow=False)


def logs(g, x, z, L, n=3, axis='z'):
    """Triangular stack: n logs in the bottom row."""
    tones = ('#7d6250', '#6b5143', '#8a705d')
    c = 0
    for r in range(n):
        for i in range(n - r):
            o, y = (i - (n - r - 1) / 2) * 1.7, .85 + r * 1.45
            p = (x + o, y, z) if axis == 'z' else (x, y, z + o)
            g.cyl('Log', .85, L + (c % 3) * .3, p, axis, color=tones[c % 3])
            g.cyl('LogEnd', .62, L + (c % 3) * .3 + .1, p, axis, color='#c9a985', shadow=False); c += 1
    y = .85 + (n - 1) * 1.45 + .85
    g.box('LogSnow', (1.5, .45, L - .6) if axis == 'z' else (L - .6, .45, 1.5), (x, y, z), color=SNOW)


def house(k, x, z, yaw, OW, OD, side, col, shut, h=11, rise=12, door=RED, light=False, smoke=False, seed=1, lit=(1, 0), chim=1, back=True, ice=0):
    """OW x OD = footprint (obstacle) in the local frame; 3.6 wide side strip for props on the +x or -x side."""
    g, rng = G(k, x, z, yaw), random.Random(seed)
    W, D = OW - 5.2, OD - 5.4
    cx, cz = -side * (OW / 2 - .9 - W / 2), -OD / 2 + .9 + D / 2
    k.obstacle(x, z, *((OW, OD) if yaw % 180 == 0 else (OD, OW)))
    F = cz + D / 2
    g.box('Foundation', (W + 1.4, 1.8, D + 1.4), (cx, .9, cz), color=STONE, mat='Slate')
    g.planks('Walls', (W, h - 1.6, D), (cx, 1.6 + (h - 1.6) / 2, cz), color=col)
    g.gable('Gable', W, D, rise, h, cx, cz, col, mat='Plastic', tex='planks')
    g.box('TieBeam', (W + .9, .9, D + .9), (cx, h, cz), color=DARK)
    for sx in (-1, 1):
        for sz in (-1, 1):
            g.box('CornerPost', (1.3, h - 1.7, 1.3), (cx + sx * (W / 2 - .3), 1.7 + (h - 1.7) / 2, cz + sz * (D / 2 - .3)), color=DARK)
    g.box('WallStud', (W + .5, h - 2, .7), (cx, 1.8 + (h - 2) / 2, cz), color=DARK)
    # gable timbering, front and back at once
    g.box('KingPost', (.8, rise - 1, D + .6), (cx, h + rise / 2 - .5, cz), color=DARK)
    g.box('CollarBeam', (W * .5, .7, D + .7), (cx, h + rise * .5, cz), color=DARK)
    for s in (-1, 1):
        g.box('GableStrut', (.55, rise * .42, D + .5), (cx + s * W * .17, h + rise * .24, cz), (0, 0, s * 32), color=DARK)
    windows(g, 'z', D, cx, h + rise * .68, cz, 1.7, 2.2, None, sill=False)
    g.roof(W, D, rise, h, cx, cz, lobes=2, rng=rng, ends=(1, -1) if back else (1,), oz=1.4)
    for i in range(ice):
        q = rng.uniform(.9, 2.2)
        a = math.atan2(rise, W / 2)
        g.wedge('Icicle', (.3, q, .4), (cx - side * (W / 2 + 1.9 * math.cos(a)), h - 1.9 * math.sin(a) - q / 2 + .3, cz - D / 2 + (i + rng.uniform(.2, .8)) * D / ice), (180, rng.choice((0, 180)), 0), ICE, mat='Ice', shadow=False)
    for i, s in enumerate((-1, 1)):
        windows(g, 'x', W, cx, 6.6, cz + s * D * .25, 2.6, 3.2, shut, lit[i])
    # door and porch
    dx = cx + W * .16 * -side
    g.box('DoorFrame', (5.6, 9, .7), (dx, 6, F + .2), color=TRIM)
    g.planks('Door', (4.2, 7.8, .5), (dx, 5.6, F + .45), color=door)
    for y in (3.4, 7.6): g.box('DoorHinge', (3.4, .35, .2), (dx - .3, y, F + .75), color=IRON, shadow=False)
    g.ball('DoorKnob', .25, (dx + 1.5, 5.4, F + .8), color=YEL, shadow=False)
    wx = cx + W * .33 * side
    windows(g, 'z', D, wx, 6.6, cz, 2, 3, shut, lit[0])
    g.box('PorchDeck', (9.4, 1.5, 3.4), (dx, .75, F + 2), color=WOOD, mat='WoodPlanks')
    g.box('PorchStep', (5, .7, 1), (dx, .35, F + 4), color=STONE2)
    for s in (-1, 1):
        g.box('PorchPost', (.8, 9, .8), (dx + s * 4.1, 6, F + 3.1), color=DARK)
        g.box('PorchRail', (.4, .5, 2.4), (dx + s * 4.1, 4.2, F + 1.7), color=TRIM, shadow=False)
    g.box('PorchBeam', (9.6, .8, .8), (dx, 10.4, F + 3.1), color=DARK)
    g.roof(8.4, 3.4, 4.6, 10.6, dx, F + 1.7, ov=1.3, oz=.5, t=.45, snow=.6, horns=1.2, ends=(1,))
    lantern(g, dx + 2.9 * side, 8.6, F + 3.1, light, .9)
    # chimney
    c = (cx - side * W * .22, cz - D * .22)
    if chim:
        g.box('Chimney', (2.6, rise + 2, 2.6), (c[0], h + rise / 2 + 2, c[1]), color=STONE, mat='Cobblestone')
        g.box('ChimneyCap', (3.3, .8, 3.3), (c[0], h + rise + 3, c[1]), color=SNOW, fx='smoke' if smoke else None)
    # drifts against the walls
    g.drift(D * .5, 1.45, 2.6, cx - side * (W / 2 + 1.8), cz - D * .2, side * 90)
    if back: g.drift(W * .55, 1.45, 2.2, cx - W * .1, cz - D / 2 - 1.6, 0)
    return g, cx + side * (W / 2 + 2.6), cz, F


def pine(k, x, z, s=1.0, yaw=0):
    g = G(k, x, z, yaw)
    g.cyl('PineTrunk', .8 * s, 5 * s, (0, 2.5 * s, 0), color='#4a3a38')
    for w, h, y, sn in ((10, 9, 2.6, 0), (7.6, 8, 7.4, 0), (5, 8, 12.4, 1)):
        g.pyramid('PineTier', w * s, h * s, (0, y * s, 0), PINE)
        if sn: g.pyramid('PineSnow', w * .8 * s, h * .9 * s, (0, (y + h * .24) * s, 0), SNOW)


def dragon(g, x, y, z, d=1, s=1.0):
    """Carved head on the end of a ridge, looking along d*Z."""
    r = lambda a: (a * d, 0, 0)
    g.box('DragonNeck', (.9 * s, 4.2 * s, 1.3 * s), (x, y + 1.3 * s, z + .9 * d * s), r(32), color=DARK)
    g.box('DragonHead', (1.3 * s, 1.3 * s, 2.2 * s), (x, y + 3.3 * s, z + 2.6 * d * s), r(8), color=DARK)
    g.wedge('DragonSnout', (1.1 * s, 1 * s, 1.5 * s), (x, y + 2.95 * s, z + 4.3 * d * s), (0, 180 if d > 0 else 0, 0), color=DARK)
    g.box('DragonCrest', (.35 * s, 2 * s, .9 * s), (x, y + 4.2 * s, z + 1.5 * d * s), r(-35), color=TRIM)


def brazier(g, x, z, light=True):
    g.cyl('BrazierFoot', 1.3, 1, (x, .5, z), color=STONE)
    g.cyl('BrazierStem', .5, 3, (x, 2.4, z), color=IRON)
    g.cyl('BrazierBowl', 1.6, 1.1, (x, 4.3, z), color=IRON)
    g.cyl('BrazierCoals', 1.3, .3, (x, 4.85, z), color='#ff8a3a', mat='Neon', shadow=False, fx='fire', light=('#ff9a45', 30, 2) if light else None)


def hall(k, x, z):
    g = G(k, x, z)
    k.obstacle(x, z, 28, 40)
    z0, D = -3, 32          # body z -19..13
    F = z0 + D / 2
    col, col2 = '#5e4a42', '#4c5f7c'
    g.box('HallBase', (26.4, 2, D + 1), (0, 1, z0), color=STONE, mat='Slate')
    g.planks('HallAisles', (24.6, 8.4, D), (0, 6.2, z0), color=col)
    g.planks('HallNave', (16, 19, D), (0, 11.5, z0), color=col2)
    g.gable('HallGable', 16, D, 15, 21, 0, z0, col2, mat='Plastic', tex='planks')
    g.box('HallSill', (25.3, .8, D + .7), (0, 2.3, z0), color=DARK)
    g.box('HallBeam', (25.3, .8, D + .7), (0, 10, z0), color=DARK)
    g.box('NaveBeam', (17, 1, D + 1), (0, 21, z0), color=DARK)
    g.box('NaveBeam', (16.6, .7, D + .6), (0, 16, z0), color=DARK)
    for i in range(5):
        zz = z0 - D / 2 + .6 + i * (D - 1.2) / 4
        g.box('HallPost', (25.5, 8, 1.1), (0, 6.2, zz), color=DARK)
        g.box('NavePost', (16.8, 4.4, .8), (0, 18.6, zz), color=DARK)
        if i < 4:
            zm = zz + (D - 1.2) / 8
            windows(g, 'x', 24.6, 0, 6.4, zm, 2.4, 3.2, None, i % 2 == 0)
            g.box('ClerestoryGlass', (16.7, 1.8, 2.5), (0, 18.6, zm), color='#ffc873', shadow=False)
    # aisle roofs
    a = math.degrees(math.atan2(4.6, 6))
    for s in (-1, 1):
        g.wedge('AisleGable', (D, 4.6, 4.4), (s * 10.2, 12.6, z0), (0, -90 * s, 0), col, mat='Plastic', tex='planks')
        g.planks('AisleRoof', (8.4, .7, D + 2.4), (s * 10.9, 12.6, z0), (0, 0, -s * a), SHINGLE)
        g.box('AisleSnow', (7, .9, D + 1.6), (s * 10.8, 13.6, z0), (0, 0, -s * a), SNOW)
        for e in (1, -1):
            g.box('AisleBarge', (8.8, 1.1, .5), (s * 10.9, 12.9, z0 + e * (D / 2 + 1.4)), (0, 0, -s * a), TRIM)
        # front: banner and shields
        g.box('BannerRod', (4, .35, .35), (s * 5.2, 20, F + .9), color=IRON, shadow=False)
        g.box('Banner', (3.2, 6.4, .2), (s * 5.2, 16.7, F + .85), color=NAVY)
        g.wedge('BannerTip', (.2, 1.6, 1.6), (s * 5.2 - .8, 12.7, F + .85), (180, 90, 0), NAVY)
        g.wedge('BannerTip', (.2, 1.6, 1.6), (s * 5.2 + .8, 12.7, F + .85), (180, -90, 0), NAVY)
        for r in (0, 60, 120):
            g.box('BannerRune', (.35, 2.6, .12), (s * 5.2, 17, F + 1.02 + r * .0008), (0, 0, r), CYAN, shadow=False)
        g.cyl('ShieldRim', 1.75, .4, (s * 9.6, 6.6, F + .5), 'z', color=IRON)
        g.cyl('ShieldFace', 1.5, .5, (s * 9.6, 6.6, F + .55), 'z', color=NAVY if s < 0 else RED)
        g.box('ShieldBar', (2.9, .5, .2), (s * 9.6, 6.6, F + .85), (0, 0, 45), TRIM, shadow=False)
        g.box('ShieldBar', (2.9, .5, .16), (s * 9.6, 6.6, F + .85), (0, 0, -45), TRIM, shadow=False)
        g.ball('ShieldBoss', .55, (s * 9.6, 6.6, F + .85), color=YEL)
        brazier(g, s * 10.4, 17, s < 0)
        g.drift(12, 1.45, 2.2, s * 14, z0 - 6, -s * 90)
    # gable timbering
    g.box('HallKingPost', (1, 14, D + .8), (0, 28, z0), color=DARK)
    g.box('HallCollar', (8, .8, D + .9), (0, 28.4, z0), color=DARK)
    for s in (-1, 1): g.box('HallStrut', (.7, 7, D + .7), (s * 2.7, 24.8, z0), (0, 0, s * 33), color=DARK)
    g.roof(16, D, 15, 21, 0, z0, ov=2.2, oz=2, t=.8, snow=1, horns=2.6, lobes=4, rng=random.Random(4))
    dragon(g, 0, 36.4, F + 1.4, 1, 1.25); dragon(g, 0, 36.4, z0 - D / 2 - 1.4, -1, 1.25)
    # ridge turret
    g.planks('Turret', (6, 8, 6), (0, 37.5, z0 - 1), color=col)
    g.box('TurretBeam', (6.8, .7, 6.8), (0, 41.4, z0 - 1), color=TRIM)
    for w, l in ((2.4, 6.3), (6.3, 2.4)):
        g.box('TurretWindow', (w, 2.6, l), (0, 39, z0 - 1), color='#ffc873', shadow=False)
    g.pyramid('TurretRoof', 9, 13, (0, 41.7, z0 - 1), SHINGLE)
    g.pyramid('TurretSnow', 6.4, 10.4, (0, 44.9, z0 - 1), SNOW)
    g.cyl('TurretSpire', .25, 5, (0, 57, z0 - 1), color=IRON)
    # porch
    g.box('PorchDeck', (13, 2, 5.6), (0, 1, 15.8), color=WOOD, mat='WoodPlanks')
    for i in range(2): g.box('PorchStep', (9 + i * 1.6, 1.3 - i * .65, 1.1), (0, .65 - i * .325, 19 + i * .5), color=STONE2)
    for s in (-1, 1):
        for zz in (18, 14):
            g.box('PorchPost', (1.2, 10, 1.2), (s * 5.4, 7, zz), color=DARK)
        g.box('PorchRail', (.5, .6, 3.4), (s * 5.4, 5, 16), color=TRIM)
        lantern(g, s * 3.6, 9.9, 18)
    g.box('PorchBeam', (12.6, 1, 6), (0, 12.2, 16), color=DARK)
    g.gable('PorchGable', 11, 4.6, 7, 12.6, 0, 16, col)
    g.box('PorchKing', (.7, 6.4, .5), (0, 15.8, 18.4), color=TRIM)
    g.box('PorchStar', (3, .6, .5), (0, 15.6, 18.5), color=TRIM)
    g.roof(11, 5, 7, 12.7, 0, 16, ov=1.4, oz=.8, t=.55, snow=.7, horns=1.6, ends=(1,))
    dragon(g, 0, 20, 18.4, 1, .75)
    g.box('HallDoorFrame', (9, 9.4, .8), (0, 6.6, F + .2), color=TRIM)
    for s in (-1, 1):
        g.planks('HallDoor', (3.7, 8.6, .6), (s * 1.9, 6.2, F + .5), color='#7c4a3a')
        for y in (4, 8.4): g.box('HallHinge', (3, .4, .2), (s * 2.1, y, F + .85), color=IRON, shadow=False)
        g.cyl('HallRing', .55, .2, (s * .8, 6, F + .9), 'z', color=YEL, shadow=False)


def tower(k, x, z):
    g = G(k, x, z)
    k.obstacle(x, z, 14, 14)
    g.box('TowerBase', (13.6, 1.6, 13.6), (0, .8, 0), color=STONE, mat='Slate')
    g.box('TowerStone', (11.6, 9, 11.6), (0, 5.6, 0), color=STONE2, mat='Cobblestone')
    g.box('TowerStoneTrim', (12.6, .9, 12.6), (0, 10.4, 0), color=DARK)
    g.box('TowerLedgeSnow', (12.2, .5, 12.2), (0, 11, 0), color=SNOW)
    for i in range(4):
        q = G(k, x, z, i * 90)
        q.box('TowerQuoin', (1.7, 9, 1.7), (5.4, 5.6, 5.4), color=STONE)
        q.box('TowerLeg', (1.3, 15, 1.3), (4.1, 18, 4.1), (-5, 0, 5), color=DARK)
        for s in (-1, 1): q.box('TowerBrace', (.6, 14.4, .4), (0, 17.6, 4.1 + s * .16), (-5, 0, s * 34), color=WOOD)
        q.box('TowerRail', (11.6, .6, .5), (0, 29.2, 5.6), color=TRIM)
        q.planks('TowerParapet', (11, 1.9, .3), (0, 27.4, 5.5), color=NAVY if i % 2 else '#5e4a42')
        q.box('TowerPost', (.9, 9.6, .9), (5.4, 30.6, 5.4), color=DARK)
        q.box('TowerStrut', (.5, 3.4, .5), (3, 34, 5.4), (0, 0, -45), DARK, shadow=False)
    g.box('TowerDeck', (12.6, 1, 12.6), (0, 25.8, 0), color=WOOD, mat='WoodPlanks')
    g.box('TowerBeam', (12.4, .8, 12.4), (0, 35.2, 0), color=DARK)
    g.pyramid('TowerRoof', 15.4, 12, (0, 35.6, 0), SHINGLE)
    g.pyramid('TowerSnow', 11, 9.8, (0, 38.9, 0), SNOW)
    g.cyl('TowerSpire', .3, 5, (0, 50, 0), color=IRON)
    g.box('TowerFlag', (3.6, 1.8, .15), (1.9, 51, 0), color=CYAN)
    g.cyl('TowerBrazier', 1.7, 2.2, (0, 27.4, 0), color=IRON)
    g.cyl('TowerFire', 1.4, .3, (0, 28.6, 0), color='#ff8a3a', mat='Neon', fx='fire', light=('#ff9a45', 40, 2))
    g.box('TowerDoorFrame', (4.8, 7.8, .6), (0, 5.4, 6), color=TRIM)
    g.planks('TowerDoor', (3.6, 7, .5), (0, 5, 6.2), color=NAVY)
    for y in (3.4, 6.8): g.box('TowerHinge', (3, .35, .2), (0, y, 6.5), color=IRON, shadow=False)
    lantern(g, 3.9, 7.4, 6.5)
    g.drift(8, 1.45, 2.4, -7.2, 0, 90)


def fountain(k, x, z):
    g = G(k, x, z)
    k.obstacle(x, z, 14, 14)
    g.cyl('FountainStep', 9.4, .7, (0, .35, 0), color=STONE2)
    g.cyl('FountainWall', 7, 2.4, (0, 1.5, 0), color=STONE)
    g.cyl('FountainRim', 7.4, .6, (0, 2.8, 0), color=TRIM)
    g.cyl('FountainIce', 6.3, .25, (0, 3.05, 0), color=ICE, mat='Ice')
    for i in range(8):
        q = G(k, x, z, i * 45)
        q.box('FountainPier', (1.5, 3.4, 1.1), (0, 1.75, 6.9), color=STONE2)
        q.wedge('FrozenFall', (1.9, 4.4 - i % 2, 1.1), (0, 5 + (i % 2) / 2 - .1, 3.3), (0, 180, 0), ICE if i % 2 else DEEP, mat='Ice', alpha=.15)
    g.cyl('FountainStem', 1.7, 5, (0, 5.4, 0), color=STONE)
    g.cyl('FountainBowl', 4, 1, (0, 8, 0), color=STONE2)
    g.cyl('FountainBowlRim', 4.3, .4, (0, 8.6, 0), color=TRIM)
    g.cyl('FountainBowlIce', 3.8, .3, (0, 8.75, 0), color=ICE, mat='Ice', fx='sparkle')
    g.cyl('FountainNeck', 1, 4, (0, 10.6, 0), color=STONE)
    for i in range(4):
        q = G(k, x, z, i * 90 + 20)
        q.box('IceSplash', (.9, 5, .9), (0, 10.8, 1.7), (28, 0, 0), ICE, mat='Ice', alpha=.1)
    g.cyl('FountainTopBowl', 1.9, .7, (0, 12.8, 0), color=TRIM)
    g.pyramid('IceCrystal', 2.2, 6, (0, 13.1, 0), CYAN, mat='Ice')


def stall(k, x, z, yaw, c, goods, light=False, W=10):
    """10 x 7.4 market stall, counter towards +Z."""
    g = G(k, x, z, yaw)
    for sx in (-1, 1):
        g.box('StallPost', (.7, 10, .7), (sx * (W / 2 - .5), 5, 2.9), color=DARK)
        g.box('StallPost', (.7, 11.8, .7), (sx * (W / 2 - .5), 5.9, -3), color=DARK)
    g.planks('StallCounter', (W - .4, 3.2, 1.9), (0, 1.6, 2.5), color=WOOD)
    g.box('StallTop', (W + .4, .4, 2.7), (0, 3.4, 2.6), color=TRIM)
    g.planks('StallBack', (W - 1.4, 5, .4), (0, 2.7, -3), color=c)
    A = W * 1.12
    g.box('Awning', (A, .4, 8.4), (0, 11, .1), (16, 0, 0), TRIM)
    g.box('AwningFlap', (A - .1, 1.1, .25), (0, 9.4, 4.1), color=TRIM, shadow=False)
    for o in (-.36, 0, .36):
        g.box('AwningStripe', (A * .2, .5, 8.5), (o * A, 11, .1), (16, 0, 0), c)
        g.box('AwningFlap', (A * .2, 1.3, .35), (o * A, 9.35, 4.12), color=c, shadow=False)
    g.box('AwningSnow', (W * .95, .6, 4.6), (-.2, 11.9, -1.5), (16, 0, 0), SNOW)
    g.box('AwningSnow', (W * .4, .5, 2.4), (-W * .2, 10.98, 1.7), (16, 0, 0), SNOW)
    lantern(g, W / 2 - 1.7, 8.2, 3, light, .85)
    if goods == 'fish':
        for i in range(4):
            g.box('Fish', (.75, .4, 1.9), (-3 + i * 1.4, 3.85, 2.6), (0, 18, 0), '#8fb2c8' if i % 2 else '#6f94b4', shadow=False)
        g.box('IceCrate', (2.4, .7, 2), (3, 3.95, 2.6), color=ICE, mat='Ice')
    elif goods == 'pots':
        for i, q in enumerate((RED, YEL, NAVY, '#7c8fa3')):
            g.cyl('Pot', .65, 1.3 + i % 2 * .5, (-3.2 + i * 1.8, 4.25 + i % 2 * .25, 2.6), color=q)
            g.cyl('PotLid', .75, .25, (-3.2 + i * 1.8, 5 + i % 2 * .5, 2.6), color=TRIM, shadow=False)
    elif goods == 'cloth':
        for i, q in enumerate((NAVY, RED, '#c9b48f', CYAN)):
            g.cyl('ClothRoll', .6, 2.3, (-3 + i * 1.45, 4.2, 2.6), 'z', color=q)
        g.box('Fur', (3, 4, .3), (-1.6, 7.6, -2.6), color='#8a7362')
        g.box('Fur', (2.4, 3.4, .3), (1.8, 7.7, -2.6), color='#c6d2dc')
    else:
        for i in range(3):
            g.box('Crate', (2.1, 1, 1.9), (-3 + i * 2.5, 4.1, 2.6), color='#8a6c50')
            g.box('Apples', (1.7, .4, 1.5), (-3 + i * 2.5, 4.65, 2.6), color=(RED, '#c98b3a', '#7d9a5a')[i], shadow=False)


def sledge(k, x, z, yaw, load=True):
    g = G(k, x, z, yaw)
    for s in (-1, 1):
        g.box('SledgeRunner', (.35, .5, 9), (s * 1.8, .35, 0), color=IRON)
        g.box('SledgeCurl', (.35, 2.6, .5), (s * 1.8, 1.4, 4.9), (28, 0, 0), IRON)
        g.box('SledgeRail', (.4, .5, 7.6), (s * 2, 2.5, -.2), color=NAVY)
        for zz in (-2.8, 2.4): g.box('SledgeLeg', (.35, 1.4, .4), (s * 1.8, 1.2, zz), color=DARK, shadow=False)
    g.planks('SledgeBed', (3.9, .4, 8), (0, 1.9, -.2), color=WOOD)
    g.box('SledgeBar', (4.4, .4, .4), (0, 2.6, 5.4), color=DARK)
    if load:
        g.box('SledgeCrate', (2.8, 2.2, 2.8), (0, 3.2, -2.2), (0, 8, 0), '#8a6c50')
        g.box('SledgeCrateBand', (2.95, .4, 2.95), (0, 3.2, -2.2), (0, 8, 0), DARK, shadow=False)
        g.box('SledgeSack', (2.6, 1.5, 2), (.1, 2.8, 1), (0, -12, 6), '#b9a88c')
        g.box('SledgeSnow', (2.7, .4, 2.7), (0, 4.45, -2.2), (0, 8, 0), SNOW, shadow=False)


def well(k, x, z, yaw=0):
    g = G(k, x, z, yaw)
    g.cyl('WellStone', 3, 3, (0, 1.5, 0), color=STONE, mat='Cobblestone')
    g.cyl('WellRim', 3.3, .6, (0, 3.2, 0), color=STONE2)
    g.cyl('WellIce', 2.4, .2, (0, 3.45, 0), color=DEEP, mat='Ice')
    for s in (-1, 1): g.box('WellPost', (.7, 8, .7), (s * 2.7, 6, 0), color=DARK)
    g.cyl('WellRoller', .45, 5.4, (0, 7.4, 0), 'x', color=WOOD)
    g.box('WellRope', (.18, 2.4, .18), (0, 6.1, 0), color='#c9b48f', shadow=False)
    g.cyl('WellBucket', .75, 1.2, (0, 4.6, 0), color='#8a6c50')
    g.gable('WellGable', 6, 3.6, 3.2, 10, 0, 0, WOOD)
    g.roof(6, 3.6, 3.2, 10, 0, 0, ov=1, oz=.7, t=.4, snow=.5, horns=.9)


def build(k):
    rng = random.Random(21)
    # ---- fountain square
    k.box('SquarePaving', (43, .16, 43), (80, .1, -57), color='#93a5b8', mat='Plastic', tex='tiles', shadow=False)
    k.cyl('SquareRing', 15.5, .1, (80, .2, -57), color=SNOW2, shadow=False)
    k.cyl('SquareDisc', 14, .1, (80, .25, -57), color='#7f93aa', shadow=False)
    for s in (-1, 1):
        k.box('SquareEdge', (45.4, .24, 1.2), (80, .14, -57 + s * 22), color=STONE, shadow=False)
        k.box('SquareEdge', (1.2, .24, 42.8), (80 + s * 22.1, .14, -57), color=STONE, shadow=False)
    fountain(k, 80, -57)
    hall(k, 80, -106)
    for x, z, y in ((60, -37.4, 45), (100, -37.4, -45), (60, -76.6, 135), (100, -76.6, -135)): lamp_post(k, x, z, y)

    # ---- houses
    g, sx, cz, F = house(k, 31, -57, 0, 22, 22, 1, '#4c6b8c', TRIM, door=RED, light=True, smoke=True, seed=3, ice=6)
    logs(g, sx + .2, cz - 2, 9, 2)
    g, sx, cz, F = house(k, 47, -23, -90, 18, 26, -1, '#7a5648', NAVY, h=11, rise=11, door=NAVY, seed=5)
    barrel(g, sx, cz + 6)
    house(k, 122.6, -67, -90, 22, 20, 1, '#75604f', '#3f6d9c', door='#3f6d9c', light=True, seed=8, rise=13, back=False)
    house(k, 30, -120.4, 0, 24, 20, 1, '#6a5148', '#6f93b5', door=NAVY, seed=14, rise=13, back=False, ice=5)
    tower(k, 29, -89)

    # ---- woodcutters' yard with the well
    pine(k, 127, -124, 1.2, 10); pine(k, 116.5, -127.5, .95, 40); pine(k, 128.5, -110, .9, 25)
    logs(G(k, 113.5, -118), 0, 0, 9, 3)
    well(k, 116, -107, -60)
    k.obstacle(121.5, -117.5, 21, 29)

    # ---- market square
    k.box('MarketPaving', (38, .16, 21), (100, .1, -31.5), color='#a99a8e', mat='Plastic', tex='planks', shadow=False)
    stall(k, 81.5, -16, 180, NAVY, 'fish')
    stall(k, 93, -16, 180, RED, 'pots', True)
    k.obstacle(87.2, -16, 22.6, 8)
    stall(k, 118, -16, 180, '#3f8fb5', 'cloth')
    stall(k, 128, -29, -90, NAVY, 'food')
    k.obstacle(122, -16, 20, 8)
    k.obstacle(128, -27, 8, 14)
    sledge(k, 128, -16.6, 170)
