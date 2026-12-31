"""Ground slab, sidewalks, road paint, centre compass, perimeter barricade and spawns."""
import math, random
import lots

QUADS = (lots.NW, lots.NE, lots.SW, lots.SE)


def build(k):
    R = random.Random(41)
    k.box('Ground', (300, 4, 300), (0, -2, 0), color='asphalt', mat='Asphalt', collide=True)
    sidewalks(k, R)
    used = []
    paint(k, R, used)
    centre(k)
    decay(k, R, used)
    k.boss_spawn()
    walls(k, R)
    pts = [(-8, -8), (8, -8), (-8, 8), (8, 8)]
    for i, (x, z) in enumerate(pts):
        k.spawn('Spawn%d' % (i + 1), x, z)
    zs = [(a * 84, b * 84) for a, b in QUADS] + [(0, -84), (0, 84), (-84, 0), (84, 0)]
    zs += [(a * 138, b * 138) for a, b in QUADS] + [(0, -138), (0, 138), (-138, 0), (138, 0)]
    for i, (x, z) in enumerate(zs):
        k.spawn('ZombieSpawn%d' % (i + 1), x, z, kind='zombiespawn')


def flat(k, name, x, z, w, d, top, color, mat='SmoothPlastic', yaw=0, alpha=0):
    """Thin plate with its top at `top`, sunk into the slab."""
    return k.box(name, (w, top + .1, d), (x, (top - .1) / 2, z), rot=(0, yaw, 0), color=color, mat=mat, alpha=alpha, shadow=False)


# ---------------------------------------------------------------- sidewalks
def sidewalks(k, R):
    C, W = .6, 4
    alln = [l for q in QUADS for l in lots.inner(q) + lots.outer(q)]
    for i, (x0, x1, z0, z1) in enumerate(alln):
        cx, cz, w, d = (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0
        for s, e in ((-1, z0), (1, z1)):
            flat(k, 'Curb', cx, e - s * C / 2, w, C, .26, '#b5b1a5', 'Concrete')
            flat(k, 'Sidewalk', cx, e - s * (C + W) / 2, w - 2 * C, W - C, .12, 'sidewalk', 'Pavement')
        for s, e in ((-1, x0), (1, x1)):
            flat(k, 'Curb', e - s * C / 2, cz, C, d - 2 * C, .26, '#b5b1a5', 'Concrete')
            flat(k, 'Sidewalk', e - s * (C + W) / 2, cz, W - C, d - 2 * W, .12, 'sidewalk', 'Pavement')
        if i % 4 > 1:
            continue
        # one broken or replaced slab per lot
        t = R.uniform(.2, .8)
        c, L = R.choice(['concrete_dark', '#77756e', '#9b978b', 'grass']), R.uniform(3, 6)
        if R.random() < .5:
            flat(k, 'SidewalkPatch', x0 + w * t, R.choice((z0 + 2.3, z1 - 2.3)), L, 2.6, .17, c, 'Grass' if c == 'grass' else 'Concrete')
        else:
            flat(k, 'SidewalkPatch', R.choice((x0 + 2.3, x1 - 2.3)), z0 + d * t, 2.6, L, .17, c, 'Grass' if c == 'grass' else 'Concrete')


# ---------------------------------------------------------------- road paint
def paint(k, R, used):
    def p(name, x, z, w, d, color='paint', yaw=0):
        flat(k, name, x, z, w, d, .06, color, yaw=yaw)
        used.append((x - w / 2 - .4, x + w / 2 + .4, z - d / 2 - .4, z + d / 2 + .4))

    def along(ax, u, v, lu, lv, name, color='paint', yaw=0):
        """ax 'x': road runs along X, u is along the road, v across."""
        p(name, *((u, v, lu, lv) if ax == 'x' else (v, u, lv, lu)), color, yaw)

    def dashes(ax, v, us, color='paint', wd=.6):
        for u in us:
            along(ax, u, v, R.choice((3.5, 5, 6, 6)), wd, 'RoadDash', color, R.uniform(-1, 1))

    def crosswalk(ax, u, v, width, n):
        for i in range(n):
            L = R.choice((5, 5, 5, 3.4, 4.2))
            along(ax, u + R.choice((-1, 1)) * (5 - L) / 2, v - width / 2 + width * (i + .5) / n, L, width / n * .5, 'Crosswalk')

    for ax in 'xz':
        for s in (-1, 1):
            dashes(ax, 0, [s * u for u in (38, 50, 104, 118)], 'yellow')
            crosswalk(ax, s * 20.5, 0, 22, 4)          # round the centre
            crosswalk(ax, s * 70, 0, 22, 4)            # inner road meets the 84 road
            along(ax, s * 65.5, s * -6, .9, 10.5, 'StopLine')
            along(ax, s * 25.5, s * 6, .9, 10.5, 'StopLine')
            dashes(ax, s * 84, (-113, -50, 50, 113))
            crosswalk(ax, -s * 70, s * 84, 18, 4)
            dashes(ax, s * 138, (-60, 60), wd=.5)
    # painted cry for help, readable from the game camera
    k.sign('HelpPaint', (15, .12, 6), (0, 0, 32), 'HELP', face='Top', color='asphalt', text_color='red', mat='Asphalt')
    used.append((-8, 8, 28.5, 35.5))


# ---------------------------------------------------------------- centre: worn compass inside the crossing
def centre(k):
    def disc(r, top, c, mat='SmoothPlastic'):
        k.cyl('CentreRing', r, top + .1, (0, (top - .1) / 2, 0), color=c, mat=mat, shadow=False)
    disc(16, .03, 'paint')
    disc(15.1, .07, 'asphalt_dark', 'Asphalt')
    disc(9.4, .11, 'yellow')
    disc(8.7, .15, '#55575c', 'Concrete')

    def ray(yaw, length, half, top, c1, c2):
        # two flat right triangles, light and dark half of a compass point
        a = math.radians(yaw)
        for s, c in ((1, c1), (-1, c2)):
            # wedge: thickness = X, right angle at (-Y, +Z); laid flat, long leg along the ray
            t = top + .1
            fx, fz = -math.sin(a), -math.cos(a)            # ray direction (yaw 0 = north)
            rx, rz = math.cos(a), -math.sin(a)             # right of the ray
            x, z = fx * length / 2 + rx * s * half / 2, fz * length / 2 + rz * s * half / 2
            k.wedge('CompassPoint', (t, half, length), (x, (top - .1) / 2, z), rot=(0, yaw, -90 * s), color=c, shadow=False)
    for i in range(4):
        ray(45 + 90 * i, 10.5, 2.2, .19, '#7f8285', 'metal_dark')
    for i in range(4):
        ray(90 * i, 14.2, 2.7, .24, 'white' if i else 'red', '#8d8a80' if i else '#6f2a24')
    k.cyl('CompassHub', 1.7, .4, (0, .09, 0), color='metal_dark', mat='DiamondPlate', shadow=False)
    k.cyl('CompassHub', .8, .4, (0, .13, 0), color='rust', mat='CorrodedMetal', shadow=False)
    # worn off paint on the ring
    for a, l, w in ((20, 3.4, 1.3), (158, 2.6, 1.3), (238, 4.2, 1.2)):
        r = math.radians(a)
        flat(k, 'PaintWear', 15.5 * math.sin(r), 15.5 * math.cos(r), l, w, .11, 'asphalt', 'Asphalt', yaw=a)
    for a, l in ((197, 3.4),):
        r = math.radians(a)
        flat(k, 'PaintWear', 9.05 * math.sin(r), 9.05 * math.cos(r), l, 1, .19, '#4a4c51', 'Concrete', yaw=a)


# ---------------------------------------------------------------- cracks, patches, puddles ...
def decay(k, R, used):
    def road_point():
        t = R.random()
        ax = R.random() < .5
        u = R.uniform(-140, 140)
        if t < .4: v = R.uniform(-9, 9)
        elif t < .72: v = R.choice((-84, 84)) + R.uniform(-7, 7)
        else: v = R.choice((-138, 138)) + R.uniform(-5, 5)
        return (u, v) if ax else (v, u)

    def on_road(x, z, r):
        a, b = abs(x), abs(z)
        def road(q): return q < 12 - r or 74 + r < q < 94 - r or 130 + r < q < 146 - r
        return (road(a) or road(b)) and max(a, b) < 145 - r and not (a < 25 and b < 25)

    def place(r):
        for _ in range(4000):
            x, z = road_point()
            if on_road(x, z, r) and not any(a < x + r and x - r < b and c < z + r and z - r < d for a, b, c, d in used):
                used.append((x - r, x + r, z - r, z + r))
                return x, z
        raise RuntimeError('no room for a decal of radius %s' % r)

    for i in range(6):                                          # tar and repair patches
        x, z = place(3.6)
        w, d = R.uniform(3.5, 6), R.uniform(2.5, 4.5)
        flat(k, 'RoadPatch', x, z, w, d, .04, R.choice(('asphalt_dark', '#474a50', '#50525a')), 'Asphalt', yaw=R.choice((0, 0, 90, 8)))
    for i in range(6):                                           # puddles from two discs
        x, z = place(4)
        for r, dx, dz, t in ((R.uniform(1.9, 2.5), -.8, -.4, .03), (R.uniform(1.2, 1.7), 1.6, .9, .06)):
            k.cyl('Puddle', r, t + .1, (x + dx, (t - .1) / 2, z + dz), color='#47535c', mat='Glass', alpha=.15, shadow=False)
    for i in range(6):
        x, z = place(1.5)
        k.cyl('Manhole', 1.3, .15, (x, -.025, z), color='#5c5f63', mat='DiamondPlate', shadow=False)
    for i in range(7):                                           # zigzag cracks with a grass tuft
        x, z = place(3.6)
        yaw = R.uniform(0, 180)
        px, pz = x - 2.8 * math.sin(math.radians(yaw)), z - 2.8 * math.cos(math.radians(yaw))
        for j in range(2):
            y = yaw + (28, -34)[j]
            L = R.uniform(2.6, 3.3)
            a = math.radians(y)
            qx, qz = px + L * math.sin(a), pz + L * math.cos(a)
            flat(k, 'Crack', (px + qx) / 2, (pz + qz) / 2, .38 - .07 * j, L + .15, .04 + .005 * j, 'black', yaw=y)
            px, pz = qx, qz
            if j == 0:
                k.wedge('GrassTuft', (.9, .7, 1), (px, .3, pz), rot=(0, y + 20, 0), color=R.choice(('grass', 'grass_dry')), mat='Grass', shadow=False)
    for i in range(4):                                           # leaf litter
        x, z = place(1.6)
        flat(k, 'Leaves', x, z, R.uniform(1.2, 2.4), R.uniform(.8, 1.4), .05, R.choice(('#8a6a35', '#77512b', 'grass_dry')), 'Grass', yaw=R.uniform(0, 90))


# ---------------------------------------------------------------- perimeter
def walls(k, R):
    GRAFFITI[:] = [('TURN BACK', '#d8432f'), ('THEY HEAR\nYOU', 'white'), ('RUN!', '#f0c63c'), ('NO HOPE', '#d8432f'), ('STAY LOUD\nSTAY ALIVE', '#8fd0d8'), ('THEY COME\nIN WAVES', '#d8432f'), ('HELP US', 'white'), ('WE HELD\nTHE LINE', '#f0c63c')]
    for x, z, w, d in ((0, -148, 300, 4), (0, 148, 300, 4), (-148, 0, 4, 292), (148, 0, 4, 292)):
        k.obstacle(x, z, w, d)
    for a, b in QUADS:                                           # corner towers
        k.box('WallTower', (4, 12.6, 4), (a * 148, 6.3, b * 148), color='concrete_dark', mat='Concrete')
        k.box('WallTowerCap', (3.6, 1, 3.6), (a * 148, 13.1, b * 148), color='hazard', mat='Metal')
    plans = {
        'N': 'CTKSBWPCFTK', 'S': 'KSTCFWBTPCK',
        'W': 'TCPKFWTCSKC', 'E': 'SKCFTCWKPTS'}
    width = dict(C=24, T=30, K=20, S=22, B=30, W=20, P=22, F=26)
    for side, plan in plans.items():
        s = -1 if side in 'NW' else 1
        ns = side in 'NS'
        face = dict(N='Back', S='Front', W='Right', E='Left')[side]

        def b(name, du, h, dv, u, y, v, roll=0, fn=k.box, **kw):
            """u along the wall, v from the inner face (0) to the outer face (4)."""
            q = s * (146 + v)
            if ns: return fn(name, (du, h, dv), (u, y, q), rot=(0, 0, roll), **kw)
            return fn(name, (dv, h, du), (q, y, u), rot=(roll, 0, 0), **kw)

        f = 292 / sum(width[c] for c in plan)
        u0 = -146
        for i, c in enumerate(plan):
            w = width[c] * f
            u = u0 + w / 2
            u0 += w
            segment(b, R, c, w, u, i, face, k)
            if i % 2 == 0 and i < len(plan) - 1:                 # steel post over every second joint
                b('WallPost', 1.3, 12.2, 2.6, u0, 6.1, 1.6, color='#5a4032', mat='CorrodedMetal')
        b('WallFooting', 292, 1.1 if ns else 1.04, 2, 0, .55 if ns else .52, .5, color='#77736b', mat='Concrete')


GRAFFITI = []


def segment(b, R, c, w, u, i, face, k):
    if c == 'C':      # shipping container, sometimes a second one on top
        col = R.choice(('#7d4436', '#3f5d73', '#5d6b4a', '#8a6a33'))
        b('WallContainer', w, 8.4, 3.6, u, 4.2, 2, color=col, mat='DiamondPlate')
        if i % 2 == 0:
            b('WallContainerRail', w - .4, .5, 3.8, u, 8.3, 2, color='rust', mat='CorrodedMetal')
        else:
            b('WallContainer', w * .62, 5, 3.2, u - w * .12, 11.05, 2, color=R.choice(('#6b6f72', '#86503a', '#4d6a5c')), mat='DiamondPlate')
    elif c == 'T':    # tall concrete slabs of uneven height
        for j, h in enumerate(R.sample((9.2, 10.4, 11.4), 2)):
            b('WallConcrete', w / 2 - .25, h, 1.8, u + (j - .5) * w / 2, h / 2, 2 + .15 * j, color=R.choice(('concrete', '#8f8c84', '#a39f95')), mat='Concrete')
        t = GRAFFITI.pop(0)
        b('WallGraffiti', w * .46, 4.6, .2, u - w * .24, 5, 1.05, fn=lambda n, size, pos, rot, **kw: k.sign(n, size, pos, t[0], face=face, rot=rot, **kw), color='#8f8c84', text_color=t[1], mat='Concrete')
    elif c == 'K':    # low barriers with sheet metal behind them
        b('WallBarrier', w, 3.4, 1.6, u, 1.7, 1, color='#a39f95', mat='Concrete')
        b('WallBarrierStripe', w * .8, .9, .3, u, 2.2, .15 + .01, color='hazard')
        b('WallSheet', w, 9.6, .5, u, 4.8, 2.7, color='metal', mat='Metal')
        b('WallSheetPatch', w * .4, 6, .3, u + w * .2, 7.2, 2.2, roll=5, color='rust', mat='CorrodedMetal')
    elif c == 'S':    # sheet metal patchwork with a beam
        for j, h in enumerate((10, 8.8)):
            b('WallSheet', w / 2 + .3, h, .5, u + (j - .5) * w / 2, h / 2, 1.8 + .6 * j, color=('rust', 'metal_dark')[(i + j) % 2], mat='CorrodedMetal' if (i + j) % 2 == 0 else 'Metal')
        b('WallBeam', w * .96, .7, .6, u, 6.6, 1.1, roll=-3, color='wood', mat='Wood')
    elif c == 'W':    # planks nailed on posts
        b('WallWood', w, 7.6, .6, u, 3.8, 2, color='wood_dark', mat='WoodPlanks')
        for j, y in enumerate((3.6, 8.2)):
            b('WallPlank', w * (.94, .86, .9)[j], 1.5, .4, u + (j - .5) * .8, y, 1.4, roll=(2, -3, 1.5)[j], color=('wood', '#8d6d49', 'wood')[j], mat='WoodPlanks')
    elif c == 'B':    # dead bus parked across
        b('WallBus', w - .6, 6.6, 3.7, u, 4.7, 2, color='#a8853a' if face == 'Back' else '#4f7278', mat='Metal')
        b('WallBusWindows', w - 4, 2, 3.95, u, 5.8, 2, color='window')
        b('WallBusSkirt', w - 1.4, 1.5, 3.4, u, .75, 2, color='black')
        b('WallBusRoof', w - 2, .5, 3, u, 8.2, 2, color='white', mat='Metal')
        b('WallSheet', w * .5, 2.4, .4, u + 2, 9.6, 2.6, roll=2, color='rust', mat='CorrodedMetal')
    elif c == 'F':    # chain link on barriers
        b('WallBarrier', w, 4, 2, u, 2, 1.8, color='concrete', mat='Concrete')
        b('WallFence', w, 6, .2, u, 7, 1.8, color='metal', mat='Metal', alpha=.45)
        b('WallFenceRail', w, .4, .4, u, 10, 1.8, color='metal_dark', mat='Metal')
        for j in (-1, 1):
            b('WallFencePost', .5, 6.4, .5, u + j * (w / 2 - .4), 7, 1.8, color='metal_dark', mat='Metal')
    elif c == 'P':    # watch post on a concrete base
        b('WallConcrete', w, 7, 2.4, u, 3.5, 2.4, color='concrete_dark', mat='Concrete')
        b('WatchFloor', 9.6, 1.2, 4, u, 7.5, 2, color='wood', mat='WoodPlanks')
        b('WatchRail', 9, 1.6, .3, u, 9, .2, color='wood_dark', mat='WoodPlanks')
        for j in (-1, 1):
            b('WatchPost', .5, 5.4, 3, u + j * 4, 10.7, 2, color='wood_dark', mat='Wood')
        b('WatchRoof', 10, .5, 4, u, 13.6, 2, color='#4f6a78', mat='CorrodedMetal')
        # sign hangs on the base, facing the city
        q = (w * .55, 3, .3)
        b('WallSign', *q, u, 4.4, .9, fn=lambda n, size, pos, rot, **kw: k.sign(n, size, pos, 'KEEP OUT' if i % 2 else 'NO EXIT', face=face, rot=rot, **kw), color='red', text_color='white')
