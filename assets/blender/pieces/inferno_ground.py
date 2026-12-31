"""Inferno arena base: basalt floor, slab roads, ritual circle, fortress border, volcano and demon skyline, spawns."""
import math, random
from mathutils import Matrix, Vector

LAVA, YEL, DEEP, PURPLE = '#ff6a1a', '#ffb52e', '#d8400f', '#a24dff'
ROCK, ROCK2, ROCK3 = '#4a4753', '#5b5764', '#726b77'          # basalt, dark to light
SLAB = ('#85797c', '#93868a', '#786d72', '#9c8e8e')            # road stone
WALL, TRIM, IRON, BLOOD = '#6a3a38', '#a08a88', '#29272f', '#9c2a22'
FAR = ('#46292f', '#543236', '#633a3a')                        # distance: warmer and flatter


def build(k):
    R = random.Random(666)
    k.box('Ground', (300, 4, 300), (0, -2, 0), color='#5d565e', mat='Slate', collide=True)
    roads(k, R)
    centre(k)
    ground(k, R)
    border(k, R)
    volcano(k, R)
    skyline(k, R)
    for i, (x, z) in enumerate(((-8, -8), (8, -8), (-8, 8), (8, 8))):
        k.spawn(f'Spawn{i + 1}', x, z)
    k.boss_spawn()
    zs = [(0, -62), (62, 0), (0, 62), (-62, 0), (0, -106), (106, 0), (0, 106), (-106, 0)]
    zs += [(a * 140, b * 140) for a in (-1, 1) for b in (-1, 1)] + [(72, -140), (140, 72), (-72, 140), (-140, -72)]
    for i, (x, z) in enumerate(zs):
        k.spawn(f'ZombieSpawn{i + 1}', x, z, kind='zombiespawn')


# ---------------------------------------------------------------- helpers
def flat(k, name, x, z, w, d, top, color, mat='SmoothPlastic', yaw=0):
    return k.box(name, (w, top + .1, d), (x, (top - .1) / 2, z), rot=(0, yaw, 0), color=color, mat=mat, shadow=False)


def euler(X, Y, Z):
    e = Matrix((X, Y, Z)).transposed().to_euler('ZXY')
    return tuple(math.degrees(v) for v in e)


def tri(k, name, a, b, c, color, mat='Slate', th=1.5):
    """Triangle abc from two wedges (thickness goes inwards, away from the winding normal)."""
    p = [Vector(a), Vector(b), Vector(c)]
    i = max(range(3), key=lambda i: (p[i] - p[(i + 1) % 3]).length)
    a, b, c = p[i], p[(i + 1) % 3], p[(i + 2) % 3]              # ab is the longest edge
    n = (b - a).cross(c - a).normalized()
    u = (b - a).normalized(); d = a + u * (c - a).dot(u)
    for e in (a, b):
        h, l = (c - d).length, (e - d).length
        if min(h, l) < .3:
            continue
        Y, Z = (c - d) / h, (d - e) / l
        k.wedge(name, (th, h, l), tuple((c + e) / 2 - n * th / 2), rot=euler(Y.cross(Z), Y, Z), color=color, mat=mat, shadow=False)


def strip(k, name, a, b, n, w, th, color, mat='Neon', lift=0):
    """Bar from a to b lying on a surface with normal n."""
    a, b, n = Vector(a), Vector(b), Vector(n)
    Z = (b - a).normalized(); X = n.cross(Z).normalized(); Y = Z.cross(X)
    k.box(name, (w, th, (b - a).length + w * .35), tuple((a + b) / 2 + Y * lift), rot=euler(X, Y, Z), color=color, mat=mat, shadow=False)


def spike(k, name, x, y, z, w, h, color, mat='Slate', yaw=0, jag=(1, 1, 1, 1)):
    """Four sided pyramid from corner wedges; jag scales the height of each quarter."""
    for i in range(4):
        a = math.radians(yaw + 90 * i); q = w / 4; H = h * jag[i]
        # the peak is at local (+q, -q), so the wedge centre sits at (-q, +q)
        k.corner(name, (w / 2, H, w / 2), (x - q * math.cos(a) + q * math.sin(a), y + H / 2, z + q * math.sin(a) + q * math.cos(a)),
                 rot=(0, yaw + 90 * i, 0), color=color, mat=mat, shadow=False)


# ---------------------------------------------------------------- floor
def roads(k, R):
    base = '#30262a'
    for s in (-1, 1):
        for ax in 'xz':
            def f(name, along, across, l, w, top, c, mat='Slate', yaw=0):
                x, z, a, b = (across, s * along, w, l) if ax == 'z' else (s * along, across, l, w)
                flat(k, name, x, z, a, b, top, c, mat, yaw)
            f('RoadBed', 81, 0, 106, 20, .05, base)
            for e in (-1, 1):
                f('RoadCurb', 81.7, e * 9.55, 104.6, .9, .28, '#8a716a')
            n, L = 8, 104 / 8
            for i in range(n):
                c = 30.2 + L * (i + .5)
                cut = R.choice((-3.2, 0, 3.2))
                for lo, hi in ((-8.9, cut), (cut, 8.9)):
                    f('RoadSlab', c, (lo + hi) / 2, L - .5, hi - lo - .45, R.choice((.13, .16, .19)), R.choice(SLAB), yaw=R.uniform(-.6, .6))
                if i % 3 == 1:   # embers glowing in the joint
                    f('EmberJoint', c + L / 2, R.uniform(-4, 4), .22, R.uniform(5, 9), .1, LAVA, 'Neon')
    # ring road
    for s in (-1, 1):
        for ax in 'xz':
            half = 146 if ax == 'x' else 134
            def f(name, along, across, l, w, top, c, mat='Slate'):
                x, z, a, b = (along, s * across, l, w) if ax == 'x' else (s * across, along, w, l)
                flat(k, name, x, z, a, b, top, c, mat)
            f('RingBed', 0, 140, half * 2, 12, .06, base)
            n = 12 if ax == 'x' else 11; L = 2 * half / n
            for i in range(n):
                f('RingSlab', -half + L * (i + .5), 140 + R.uniform(-.25, .25), L - .6, 10.6, R.choice((.12, .15, .18)), R.choice(SLAB[:3]))
                if i % 4 == 2:
                    f('EmberJoint', -half + L * i, 140 + R.uniform(-2, 2), .24, R.uniform(4, 7), .1, LAVA, 'Neon')


def centre(k):
    def disc(r, top, c, mat='Slate'):
        k.cyl('RitualDisc', r, top + .1, (0, (top - .1) / 2, 0), color=c, mat=mat, shadow=False)
    disc(30, .08, '#8a6f68'); disc(28.7, .11, LAVA, 'Neon'); disc(28.3, .14, '#4b3d40')
    disc(20.4, .17, DEEP, 'Neon'); disc(20, .2, '#695654')
    disc(7.5, .26, LAVA, 'Neon'); disc(7.2, .29, '#46404c')

    def bar(name, r0, r1, a, w, top, c, mat='Neon'):
        rad, m = math.radians(a), (r0 + r1) / 2
        flat(k, name, math.sin(rad) * m, math.cos(rad) * m, w, r1 - r0, top, c, mat, a)
    # eight pointed star: two squares made of lava lines
    for q in range(8):
        a = q * 45; rad = math.radians(a); m = 19 * math.cos(math.pi / 4)
        flat(k, 'StarLine', math.sin(rad) * m, math.cos(rad) * m, 2 * m, .4, .23 + (q % 2) * .02, LAVA, 'Neon', a)
        bar('Seam', 8, 13, a + 22.5, .35, .225, '#3a2e33', 'Slate')
        bar('CoreRay', 1.2 if q % 2 else 3.6, 6.2, a, .3, .32, PURPLE if q % 2 else LAVA, 'Neon')
    # rune plates in the outer band
    for i in range(12):
        a = i * 30 + 15; rad = math.radians(a)
        bar('RunePlate', 21.6, 27.2, a, 5.6, .17, '#85777a', 'Slate')
        ux, uz = (math.cos(rad), -math.sin(rad)), (math.sin(rad), math.cos(rad))
        glyph = (((-1, 0, .4, 3.6, 0), (.5, .9, 2.4, .4, 35), (.5, -.8, 2.4, .4, -35)),
                 ((0, 0, .4, 3.8, 0), (0, .7, 2.6, .4, 0)),
                 ((-.8, 0, .4, 3.4, 25), (.8, 0, .4, 3.4, -25)),
                 ((0, 1.3, 2.8, .4, 0), (0, -.3, .4, 2.8, 0), (0, -1.4, 1.8, .4, 20)))[i % 4]
        for j, (u, v, w, d, t) in enumerate(glyph):
            flat(k, 'Rune', math.sin(rad) * 24.4 + ux[0] * u + uz[0] * v, math.cos(rad) * 24.4 + ux[1] * u + uz[1] * v,
                 w, d, .21 + j * .015, PURPLE if i % 4 == 1 else LAVA, 'Neon', a + t)


def ground(k, R):
    # lava cracks: dark crust below, thin glowing line on top; they branch away from the roads
    starts = [(q, t) for q in ((-1, -1), (1, -1), (-1, 1), (1, 1)) for t in range(3)]
    for (sx, sz), t in starts:
        x, z, a = ((14, 40, 60), (44, 13, 25), (84, 128, 200))[t]
        x, z, a = x + R.uniform(-3, 6), z + R.uniform(-1, 4), a + R.uniform(-12, 12)
        w = R.uniform(.7, 1)
        for i in range(3):
            L = R.uniform(8, 13); r = math.radians(a)
            nx, nz = x + math.sin(r) * L, z + math.cos(r) * L
            mx, mz, yaw = sx * (x + nx) / 2, sz * (z + nz) / 2, math.degrees(math.atan2(sx * (nx - x), sz * (nz - z)))
            flat(k, 'Crust', mx, mz, w + 1.5, L + 1.3, .05 + (i % 2) * .012, '#2b2125', 'Slate', yaw)
            flat(k, 'LavaCrack', mx, mz, w * .62, L + .3, .1 + (i % 2) * .012, LAVA if i % 2 else DEEP, 'Neon', yaw)
            x, z, a, w = nx, nz, a + R.choice((-1, 1)) * R.uniform(20, 48), w * .82
    # ash drifts and scorch marks beside the roads
    for i in range(8):
        s, ax, u = R.choice((-1, 1)), i % 2, R.choice((-1, 1)) * R.uniform(36, 128)
        v = s * R.uniform(12.5, 14.5)
        x, z = (v, u) if ax else (u, v)
        r = R.uniform(1.6, 2.3)
        k.cyl('Ash' if i % 3 else 'Scorch', r, .13 + i * .002, (x, -.03, z), color='#786a69' if i % 3 else '#2a2023', mat='Sand', shadow=False)


# ---------------------------------------------------------------- border
def border(k, R):
    for x, z, w, d in ((0, -148, 300, 4), (0, 148, 300, 4), (-148, 0, 4, 292), (148, 0, 4, 292)):
        k.obstacle(x, z, w, d)
    for side in range(4):
        th = side * 90; c, s = round(math.cos(math.radians(th))), round(math.sin(math.radians(th)))
        half = 150 if side % 2 == 0 else 146.4

        def at(u, y, d): return (c * u + s * d, y, -s * u + c * d)
        def B(name, w, h, dp, u, y, d, col, mat='Slate', rot=(0, 0, 0), sh=False, **kw):
            k.box(name, (w, h, dp), at(u, y, d), rot=(rot[0], th + rot[1], rot[2]), color=col, mat=mat, shadow=sh, **kw)
        for e in (-1, 1):
            L = half - 10.5; m = e * (10.5 + L / 2)
            B('Rampart', L, 6.6, 2.4, m, 3.3, 148.6, WALL, 'Brick', sh=True)
            B('RampartFoot', L, 1.3, 1, m, .65, 146.95, ROCK3)
            B('RampartCoping', L, .8, 3, m, 7, 148.5, TRIM)
            u = 10.5
            for bay in (('col', 27), ('fall', 21), ('fence', 40), ('col', 47)):
                {'col': columns, 'fall': lavafall, 'fence': fence}[bay[0]](k, R, B, at, th, e, u, u + bay[1])
                u += bay[1]
        gate(k, B, at, th, side)
    # corner towers
    for a in (-1, 1):
        for b in (-1, 1):
            k.box('CornerTower', (5, 17, 5), (a * 148.7, 8.5, b * 148.7), color=WALL, mat='Brick')
            k.box('CornerCap', (6, 1, 6), (a * 149, 17.3, b * 149), color=TRIM, mat='Slate')
            spike(k, 'CornerSpike', a * 149, 17.8, b * 149, 4.2, 4.2, IRON, 'Metal')


def columns(k, R, B, at, th, e, u0, u1):
    n = 5 if u1 - u0 < 30 else 6; w = (u1 - u0) / n; hs = [10, 16, 20, 13, 8] if n == 5 else [9, 15, 12, 20, 17, 9]
    if R.random() < .5: hs.reverse()
    for i in range(n):
        h = hs[i] + R.uniform(-1.5, 1.5); d = 148.7 + (i % 2) * .7
        B('BasaltColumn', w + .9, h, 3.6, e * (u0 + w * (i + .5)), h / 2, d, (ROCK, ROCK3, ROCK2)[(i * 2 + n) % 3], 'Slate',
          (0, R.uniform(-9, 9), R.uniform(-2.5, 2.5)), True)
    B('EmberSeam', .3, R.uniform(4, 6), .3, e * (u0 + w * 2), 4.2, 146.75, LAVA, 'Neon', (0, 0, R.uniform(-6, 6)))


def lavafall(k, R, B, at, th, e, u0, u1):
    m = e * (u0 + u1) / 2
    for s, h in ((-1, 16), (1, 19)):
        B('FallRock', 5.5, h, 3.8, m + s * 6.6, h / 2, 148.7, ROCK2, rot=(0, s * 8, s * 3), sh=True)
    B('FallBack', 9, 14, 2, m, 7, 147.85, '#2a1a1d')
    B('FallLedge', 6.4, 1.3, 1.1, m + .8, 6.6, 146.75, ROCK3, rot=(0, 0, -5))
    B('FallLip', 9.5, 1.8, 3.8, m, 14.6, 148, ROCK3, rot=(0, 0, 3))
    for x, w, h, c in ((-2.5, 1.3, 12.8, DEEP), (-.3, 2, 13.4, LAVA), (2.2, 1, 12.6, DEEP)):
        B('LavaFall', w, h, .3, m + x, .8 + h / 2, 146.8, c, 'Neon')
    B('LavaPool', 8.4, .3, 1.1, m, .75, 146.6, YEL, 'Neon')
    B('PoolRim', 9.6, 1.1, .4, m, .55, 145.9, ROCK3)


def fence(k, R, B, at, th, e, u0, u1):
    n = 5; w = (u1 - u0) / n
    for i in range(n):
        u = e * (u0 + w * (i + .5))
        B('FencePost', .9, 13.6, .9, u, 6.8, 146.95, IRON, 'Metal')
        k.wedge('FenceTip', (.9, 2, .9), at(u, 14.6, 146.95), rot=(0, th + 90, 0), color=BLOOD, mat='Metal', shadow=False)
    m = e * (u0 + u1) / 2
    for y in (9, 12.4):
        B('FenceRail', u1 - u0, .4, .4, m, y, 147.2, IRON, 'Metal')
    for i in range(n - 1):   # chains hanging in a zigzag between the posts
        a = math.degrees(math.atan2(3, w)) * (1 if i % 2 else -1)
        B('Chain', math.hypot(w, 3), .32, .32, e * (u0 + w * (i + 1)), 10.7, 146.75, '#85706a', 'Metal', (0, 0, a))


def gate(k, B, at, th, side):
    """Sealed demon gate at the end of a main road."""
    for s in (-1, 1):
        B('GateTower', 4.4, 18, 4.4, s * 9.4, 9, 148.7, WALL, 'Brick', sh=True)
        B('GateFoot', 5.2, 2, 4.8, s * 9.4, 1, 148.5, ROCK3)
        B('GateBand', 5, .9, 4.9, s * 9.4, 11, 148.7, TRIM)
        B('GateCap', 5.4, 1, 5, s * 9.4, 18.3, 148.8, TRIM)
        k.wedge('GateHorn', (1.5, 3.4, 3.2), at(s * 9.4, 20.4, 148.8), rot=(0, th + s * 90, 0), color='#c9b299', mat='Slate', shadow=False)
        B('GateDoor', 7, 12, 1.2, s * 3.6, 6, 148.6, '#4a2526', 'WoodPlanks')
        B('GateEye', 1.9, .8, .3, s * 2.1, 14.4, 146.9, YEL, 'Neon', (0, 0, s * 22))
        B('GateSlit', .5, 5, .3, s * 9.4, 6.4, 146.4, LAVA, 'Neon')
        B('BannerCloth', 2.2, 5, .2, s * 9.4, 14.6, 146.35, BLOOD, 'Fabric')
    for y in (3, 9):
        B('DoorBand', 14.2, .7, .3, 0, y, 147.85, IRON, 'Metal')
    B('GateLintel', 15, 4.4, 3.2, 0, 14.2, 148.6, ROCK2, sh=True)
    B('GateCrown', 11, 1, 3.6, 0, 16.8, 148.6, TRIM)
    B('GateSeal', 3.4, 3.4, .5, 0, 6, 147.8, TRIM, 'Metal', (0, 0, 45))
    B('GateSealCore', 1.8, 1.8, .5, 0, 6, 147.6, PURPLE, 'Neon', (0, 0, 45), light=(LAVA, 34, 2.2),
      fx=dict(preset='embers', scale=1.3) if side in (1, 3) else None)
    for s in (-1, 0, 1):
        k.wedge('CrownSpike', (1.6, 3.6 if s == 0 else 2.6, 1.6), at(s * 3.6, 17.3 + (1.8 if s == 0 else 1.3), 148.8), rot=(0, th + (90 if s < 0 else -90), 0), color=IRON, mat='Metal', shadow=False)


# ---------------------------------------------------------------- beyond the wall (starts at y 4, hidden by the rampart)
def volcano(k, R):
    for x, z, w, d in ((0, -200.5, 498, 98), (0, 200.5, 498, 98), (-200.5, 0, 98, 303), (200.5, 0, 98, 303)):
        k.box('FarLand', (w, 1.4, d), (x, 4.8, z), color=FAR[0], mat='Slate', shadow=False)
    cx, cz, N = 0, -204, 8
    prof = ((1, 8.5), (.6, 38), (.33, 78), (.2, 112))
    ang = [math.radians(-112 + 224 * i / N) for i in range(N + 1)]
    ring = []
    for j, (r, y) in enumerate(prof):
        row = []
        for i, a in enumerate(ang):
            q = r * R.uniform(.9, 1.08) * (1 if j else 1)
            row.append(Vector((cx + math.sin(a) * 150 * q, y + (R.uniform(-5, 5) if j else 0), min(-151.5, cz + math.cos(a) * 50 * min(q, 1)))))
        ring.append(row)
    for j in range(3):
        for i in range(N):
            a, b, c, d = ring[j][i], ring[j][i + 1], ring[j + 1][i + 1], ring[j + 1][i]
            col = [FAR[(i + j) % 3], FAR[(i + j + 1) % 3]]
            tri(k, 'Volcano', a, b, c, col[0]); tri(k, 'Volcano', a, c, d, col[1])
    # lava streams run down the ridges between the facets
    def stream(i, j0, j1, w):
        for j in range(j0, j1, -1):
            p, q = ring[j][i], ring[j - 1][i].lerp(ring[j][i], 0 if j > 1 else .03)
            n = (q - p).cross(ring[j - 1][i + 1] - ring[j - 1][i - 1]).normalized()     # mean of the two facets
            strip(k, 'LavaCrust', p, q, n, w * 2.1, 2.2, '#2a191b', 'Slate')
            strip(k, 'LavaStream', p, q, n, w, 2.4, LAVA if j > 1 else DEEP, lift=.8)
            w *= 1.35
    stream(5, 3, 0, 3.2); stream(3, 3, 0, 2.6); stream(6, 2, 0, 1.8)
    top = ring[3]
    k.cyl('CraterGlow', 19, 3, (cx, 107, cz), color=LAVA, mat='Neon', shadow=False, light=(LAVA, 60, 3),
          fx=[dict(preset='smoke', scale=7, rate=5), dict(preset='embers', scale=5)])
    for i in range(0, N + 1, 1):
        p = top[i]
        k.box('CraterRim', (11, R.uniform(8, 13), 5), (p.x * .96, p.y + 1, cz + (p.z - cz) * .9), rot=(R.uniform(-8, 8), math.degrees(ang[i]), R.uniform(-14, 14)),
              color=FAR[i % 3], mat='Slate', shadow=False)


def skyline(k, R):
    # demon towers: tapering keeps with horns and lit windows
    for x, z, h, w in ((-206, -96, 78, 15), (204, -70, 92, 16), (-196, 60, 88, 16), (-84, 200, 84, 15), (78, 206, 96, 16)):
        y = 5
        a = math.degrees(math.atan2(-x, -z)); r = math.radians(a)     # local +Z faces the arena
        def T(name, s, u, yy, v, c, mat='Slate', rot=0, sh='box'):
            getattr(k, sh)(name, s, (x + math.cos(r) * u + math.sin(r) * v, yy, z - math.sin(r) * u + math.cos(r) * v), rot=(0, a + rot, 0), color=c, mat=mat, shadow=False)
        T('TowerBase', (w * 1.5, h * .3, w * 1.5), 0, y + h * .15, 0, FAR[1])
        T('TowerShaft', (w, h * .5, w), 0, y + h * .5, 0, FAR[2])
        T('TowerBalcony', (w * 1.45, 3, w * 1.45), 0, y + h * .73, 0, '#6a4540')
        T('TowerHead', (w * 1.15, h * .14, w * 1.15), 0, y + h * .8, 0, FAR[1])
        for s in (-1, 1):
            T('TowerHorn', (3, h * .15, w * .5), s * w * .5, y + h * .87 + h * .07, 0, FAR[0], rot=s * 90, sh='wedge')
            T('TowerWindow', (1.6, 6, .6), s * w * .24, y + h * .8, w * .58, YEL, 'Neon')
        T('TowerWindow', (1.8, 8, .6), 0, y + h * .56, w * .5, LAVA, 'Neon')
        T('TowerWindow', (1.8, 6, .6), -w * .22, y + h * .38, w * .5, PURPLE if x > 0 else LAVA, 'Neon')
        T('TowerDoorGlow', (4, 7, .6), w * .2, y + h * .2, w * .75, DEEP, 'Neon')
    # rock spires, tall and thin, in pairs
    for x, z, h, w in ((-168, -20, 44, 17), (-222, 12, 74, 26), (172, 14, 48, 18), (226, -8, 80, 28), (200, 110, 66, 26),
                       (0, 176, 38, 20), (-150, 190, 62, 26), (150, 186, 56, 24)):
        spike(k, 'Spire', x, 5, z, w, h, FAR[int(h) % 3], yaw=R.uniform(0, 360), jag=R.sample((1, .82, .62, .42), 4))
    # floating rocks
    for x, z, y, s in ((-172, 26, 58, 9), (178, -36, 64, 10), (-36, 178, 62, 9), (120, 172, 52, 8), (146, -170, 80, 11)):
        yaw = R.uniform(0, 90)
        k.box('FloatingRock', (s, s * .4, s), (x, y, z), rot=(0, yaw, 0), color=FAR[2], mat='Slate', shadow=False)
        k.box('FloatingRock', (s * .62, s * .7, s * .62), (x, y - s * .4, z), rot=(0, yaw + 30, 0), color=FAR[1], mat='Slate', shadow=False)
        k.box('FloatingGlow', (s * .3, .9, s * .3), (x, y - s * .85, z), rot=(0, yaw, 0), color=LAVA, mat='Neon', shadow=False)
