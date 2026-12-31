"""Suburb (three abandoned family houses) and overgrown park with a dry fountain and a gazebo."""
import math, random

LEAF = ('#4c6a33', '#5b7a3a', '#3f5a2c')
AUTUMN = ('#a8692c', '#b9822f', '#8c5230')
BARK, DEAD = '#5a4532', '#7b6f62'


class Frame:
    """Local frame: origin (ox, oz), turned by yaw (multiple of 90). House fronts look to local -Z."""

    def __init__(self, k, ox, oz, yaw=0):
        self.k, self.ox, self.oz, self.yaw = k, ox, oz, yaw
        self.c, self.s = round(math.cos(math.radians(yaw))), round(math.sin(math.radians(yaw)))

    def p(self, p):
        x, y, z = p
        return self.ox + x * self.c + z * self.s, y, self.oz - x * self.s + z * self.c

    def r(self, rot): return rot[0], rot[1] + self.yaw, rot[2]

    def box(self, n, size, pos, rot=(0, 0, 0), **a): return self.k.box(n, size, self.p(pos), self.r(rot), **a)
    def wedge(self, n, size, pos, rot=(0, 0, 0), **a): return self.k.wedge(n, size, self.p(pos), self.r(rot), **a)
    def cyl(self, n, r, l, pos, axis='y', rot=(0, 0, 0), **a): return self.k.cyl(n, r, l, self.p(pos), axis, self.r(rot), **a)
    def sign(self, n, size, pos, text, rot=(0, 0, 0), **a): return self.k.sign(n, size, self.p(pos), text, rot=self.r(rot), **a)

    def obstacle(self, x, z, w, d):
        q = self.p((x, 0, z))
        self.k.obstacle(q[0], q[2], *((d, w) if self.s else (w, d)))

    def limb(self, n, a, b, r, **kw):
        d = [q - p for p, q in zip(a, b)]
        l = math.sqrt(sum(v * v for v in d))
        rot = (math.degrees(math.acos(d[1] / l)), math.degrees(math.atan2(d[0], d[2])), 0)
        return self.cyl(n, r, l, [(p + q) / 2 for p, q in zip(a, b)], 'y', rot, **kw)

    # ---- building blocks
    def tree(self, x, z, h=13, r=3.4, cols=LEAF, seed=0):
        R = random.Random(seed)
        self.limb('TreeTrunk', (x, 0, z), (x + R.uniform(-.5, .5), h * .62, z), .7, color=BARK, mat='Wood')
        blobs = [(0, .72, 0, 1.75), (.62, .6, .35, 1.25), (-.55, .56, .5, 1.2), (.05, .9, -.2, 1.2)]
        for i, (a, b, c, s) in enumerate(blobs):
            self.box('TreeLeaves', (r * s, r * s * .68, r * s), (x + a * r, h * b, z + c * r),
                     (R.uniform(-14, 14), R.uniform(0, 90), R.uniform(-14, 14)), color=cols[i % 3], mat='Grass')

    def dead_tree(self, x, z, h=13, r=3.2, seed=0):
        R = random.Random(seed)
        top = (x + R.uniform(-1, 1), h * .55, z + R.uniform(-1, 1))
        self.limb('DeadTree', (x, 0, z), top, .6, color=DEAD, mat='Wood')
        a0 = R.uniform(0, 6)
        for i in range(5):
            a, f = a0 + i * 2.4, (.97, .97, .95, .72, .6)[i]
            s = [p * f + q * (1 - f) for p, q in zip(top, (x, 0, z))]
            q = r * (.45, .75, 1, 1, .8)[i]
            e = (s[0] + math.cos(a) * q, h * (1, .92, .8, .62, .52)[i], s[2] + math.sin(a) * q)
            self.limb('DeadBranch', s, e, .4 if i < 3 else .27, color=DEAD, mat='Wood')

    def window(self, x, y, z, w, h, face, boards=1, lit=False, tilt=8):
        """face: 'f' front (-Z), 'b' back, 'l' -X, 'r' +X; the point lies on the wall."""
        nx, nz = {'f': (0, -1), 'b': (0, 1), 'l': (-1, 0), 'r': (1, 0)}[face]
        sz = lambda a, b, t: (a, b, t) if nz else (t, b, a)
        at = lambda o, dy=0: (x + nx * o, y + dy, z + nz * o)
        self.box('WindowFrame', sz(w + .8, h + .8, .3), at(.1), color='white')
        self.box('Window', sz(w, h, .3), at(.2), color='window_lit' if lit else 'window', mat='Neon' if lit else 'SmoothPlastic',
                 light=('window_lit', 14, 1.5) if lit else None)
        for i in range(boards):
            t = (tilt if i % 2 else -tilt * .6)
            self.box('WindowBoard', sz(w + 1.1, .8, .25), at(.45 + .08 * i, (i - (boards - 1) / 2) * h * .5),
                     (0, 0, t) if nz else (t, 0, 0), color='wood', mat='WoodPlanks')

    def gable(self, x, z, w, d, y, h, wall, col, dark, over=1, rows=2, sides=(-1, 1)):
        """Gable roof, ridge along X. Returns put(side, u, v, size, lift) that lays a box on the slope,
        u along the ridge from the middle, v down from the ridge."""
        a = math.atan2(h, d / 2); A = math.degrees(a)
        L = math.hypot(h, d / 2) + over

        def put(n, s, u, v, size, lift, yaw=0, **kw):
            pos = (x + u, y + h - v * math.sin(a) + lift * math.cos(a), z + s * (v * math.cos(a) + lift * math.sin(a)))
            if yaw:  # small turn inside the slope plane
                b = math.radians(yaw)
                m = (math.sin(b) * s * math.sin(a))
                return self.box(n, size, pos, (s * A, yaw * math.cos(a), math.degrees(m)), **kw)
            return self.box(n, size, pos, (s * A, 0, 0), **kw)
        for s in sides:
            self.wedge('Gable', (w, h, d / 2), (x, y + h / 2, z + s * d / 4), (0, 0 if s < 0 else 180, 0), color=wall)
            put('Roof', s, 0, L / 2, (w + 1.6, .6, L), .3, color=col, mat='Slate')
            for i in range(rows):
                put('RoofRow', s, 0, L * (i + 1) / (rows + .4), (w + 1.7, .25, .5), .62, color=dark, mat='Slate', shadow=False)
        self.box('RoofRidge', (w + 1.9, .7, 1.3), (x, y + h + .55, z), color=dark, mat='Slate')
        return put

    def fence(self, x0, z0, x1, z1, n, R, h=4.2, gap=()):
        for i in range(n):
            if i in gap:
                continue
            f = (i + .5) / n; l = math.hypot(x1 - x0, z1 - z0) / n
            hh = h + R.uniform(-.5, .4)
            along = abs(x1 - x0) > abs(z1 - z0)
            self.box('FencePanel', (l - .25, hh, .35) if along else (.35, hh, l - .25), (x0 + (x1 - x0) * f, hh / 2 + .1, z0 + (z1 - z0) * f),
                     (R.uniform(-5, 5), 0, 0) if along else (0, 0, R.uniform(-5, 5)),
                     color=R.choice(('#8b7a60', '#7a6a52', '#94856c')), mat='WoodPlanks')

    def shed(self, x, z, w=5.4, d=4.6, col='#7d4a3a', roof='metal'):
        self.box('Shed', (w, 5, d), (x, 2.5, z), color=col, mat='WoodPlanks')
        self.box('ShedDoor', (2.2, 3.8, .3), (x - .3, 2, z - d / 2 - .1), color='white', mat='WoodPlanks')
        self.box('ShedRoof', (w + 1.2, .4, d + 1.4), (x, 5.75, z), (13, 0, 0), color=roof, mat='CorrodedMetal')
        self.wedge('ShedRoofFill', (w, 1.1, d), (x, 5.5, z), (0, 180, 0), color=col, mat='WoodPlanks')

    def tufts(self, R, area, n, avoid=()):
        for _ in range(n):
            x, z = R.uniform(area[0], area[1]), R.uniform(area[2], area[3])
            if any(a <= x <= b and c <= z <= d for a, b, c, d in avoid):
                continue
            s = R.uniform(.7, 1.3)
            self.box('GrassTuft', (s, R.uniform(.6, 1.2), s), (x, .4, z), (R.uniform(-15, 15), R.uniform(0, 90), 12),
                     color=R.choice(('grass', 'grass_dry', '#6f7f42', 'ivy')), mat='Grass', shadow=False)


def slab(f, n, x0, x1, z0, z1, top, col, mat, yaw=0):
    f.box(n, (x1 - x0, .3, z1 - z0), ((x0 + x1) / 2, top - .15, (z0 + z1) / 2), (0, yaw, 0), color=col, mat=mat, shadow=False)


def house_cream(k):
    """Bungalow with a porch and a side garage; tarp on the roof."""
    R = random.Random(11); f = Frame(k, -60, 112)
    roof, dark, w = '#7a3f34', '#5d2f28', '#c2b08c'
    f.obstacle(0, 0, 20, 28)
    f.box('House', (13, 9, 12.5), (-3, 4.5, -3.2), color=w)
    f.box('HouseBase', (13.4, 1.2, 12.9), (-3, .6, -3.2), color='concrete_dark', mat='Concrete')
    put = f.gable(-3, -3.2, 13, 12.5, 9, 5.5, w, roof, dark)
    f.box('Garage', (6.4, 7, 10), (6.4, 3.5, -3.6), color=w)
    f.box('GarageRoof', (7.2, .6, 11), (6.4, 7.3, -3.6), color='roof', mat='Slate')
    f.box('GarageParapet', (7.2, .7, .5), (6.4, 7.9, -9), color='white')
    f.box('GarageDoor', (4.8, 4.6, .3), (6.4, 3.2, -8.7), (0, 0, 5), color='#8d9089', mat='Metal')
    f.box('GarageVoid', (5, 5.2, .2), (6.4, 2.6, -8.6), color='black')
    f.box('RoofHatch', (2.2, .7, 2.2), (5.2, 7.9, -1), color='metal', mat='Metal')
    f.cyl('RoofTire', 1, .6, (7.8, 7.9, -5.6), color='black')
    f.box('RoofIvy', (3, .25, 4), (8, 7.72, -.7), (0, 12, 0), color='ivy', mat='Grass')
    # porch
    f.box('Porch', (11.5, 1, 3.6), (-3, .5, -11.2), color='wood', mat='WoodPlanks')
    f.box('PorchStep', (3.4, .5, 1), (-3, .35, -13.4), color='wood_dark', mat='WoodPlanks')
    f.box('PorchRoof', (12.6, .45, 4.6), (-3, 7.3, -11.5), (-10, 0, 2), color=dark, mat='Slate')
    for x in (-8.4, -5, -1, 2.4):
        f.box('PorchPost', (.5, 5.8, .5), (x, 3.8, -12.7), color='white')
    f.box('Door', (2.4, 5, .3), (-3, 3.5, -9.55), color='red', mat='WoodPlanks')
    f.window(-6.8, 5, -9.45, 2.4, 2.8, 'f'); f.window(.8, 5, -9.45, 2.4, 2.8, 'f', 1)
    f.window(-9.5, 5, -3, 3, 2.8, 'l'); f.window(-6, 5, 3.05, 3, 2.6, 'b')
    # roof details
    put('RoofTarp', 1, -2.6, 3.6, (5, .2, 4.6), .85, 7, color='blue', mat='Fabric')
    for u in (-4.6, -.6):
        put('TarpPlank', 1, u, 3.6, (.4, .3, 5), 1.05, 7, color='wood', mat='Wood')
    put('RoofPatch', 1, 3.8, 5.6, (3, .2, 1.8), .72, color='ivy', mat='Grass')
    put('RoofPatch', -1, -3.5, 4, (3.4, .2, 2.4), .72, color='#94584a', mat='Slate')
    f.box('Chimney', (1.8, 5, 1.8), (1.4, 14, -4.6), color='brick', mat='Brick')
    f.box('ChimneyTop', (2.3, .5, 2.3), (1.4, 16.6, -4.6), color='concrete_dark', mat='Concrete')
    f.box('AntennaMast', (.2, 4.5, .2), (-8, 16.6, -3.2), (0, 0, 9), color='metal_dark', mat='Metal')
    for y, l in ((17.4, 3), (18.4, 2.2)):
        f.box('AntennaBar', (.15, .15, l), (-8.3, y, -3.2), color='metal_dark', mat='Metal')
    # back yard
    f.fence(-9.7, 3.5, -9.7, 13.6, 2, R); f.fence(9.7, 2, 9.7, 13.6, 2, R); f.fence(-9.7, 13.7, 9.7, 13.7, 5, R, gap=(1,))
    f.box('FallenPanel', (3.6, .3, 4), (-4, .5, 11.7), (4, 8, 0), color='#8b7a60', mat='WoodPlanks')
    f.shed(6.4, 10)
    f.tree(-6.6, 7.8, 13, 3.2, seed=3)
    f.cyl('KiddiePool', 2, .9, (0, .5, 7.2), color='#4f86a8'); f.cyl('PoolWater', 1.65, .1, (0, .95, 7.2), color='#56613a')


def house_blue(k):
    """Two storey house, cross gable, hole in the roof, one lit window."""
    R = random.Random(12); f = Frame(k, -26, 112)
    roof, dark, w = '#4b5058', '#383c43', 'plaster_blue'
    f.obstacle(0, 0, 20, 28)
    f.box('House', (17, 14, 12), (0, 7, -3.4), color=w)
    f.box('HouseBase', (17.4, 1.2, 12.4), (0, .6, -3.4), color='brick_dark', mat='Brick')
    f.box('HouseBand', (17.3, .5, 12.3), (0, 7.6, -3.4), color='white')
    put = f.gable(0, -3.4, 17, 12, 14, 5.6, w, roof, dark)
    # front bay with its own gable (turned frame, ridge along Z)
    g = Frame(k, f.ox + 4.4, f.oz - 8, 90)
    f.box('Bay', (6.6, 13.4, 3.4), (4.4, 6.7, -10.8), color='#7d95a0')
    g.gable(1, 0, 7.6, 6.6, 13.4, 3.6, '#7d95a0', roof, dark, .8, 1)
    f.window(4.4, 11, -12.5, 3, 3, 'f', 0, True); f.window(4.4, 4.2, -12.5, 3.6, 3.4, 'f', 2)
    # porch
    f.box('Porch', (9, 1, 3.6), (-3.9, .5, -11.2), color='concrete_dark', mat='Concrete')
    f.box('PorchRoof', (9.6, .5, 4.4), (-4, 7.6, -11.6), (-14, 0, -4), color=roof, mat='Slate')
    f.box('PorchPost', (.6, 6, .6), (-1, 4, -12.6), color='white'); f.box('PorchPost', (.6, 5.6, .6), (-7.9, 3.7, -12.6), (0, 0, 9), color='white')
    f.box('Door', (2.4, 5, .3), (-4, 3.5, -9.5), color='#c9a23a', mat='WoodPlanks')
    f.box('DoorBoard', (3.4, .8, .3), (-4, 4, -9.75), (0, 0, 24), color='wood', mat='WoodPlanks')
    f.window(-5, 11, -9.4, 3.2, 3, 'f', 1)
    for z in (-3.4,):
        f.window(-8.5, 11, z, 3, 2.8, 'l', 1)
    f.window(8.5, 11, -3, 3, 2.8, 'r', 1); f.window(-4.6, 11, 2.6, 3, 2.8, 'b', 2); f.window(4, 11, 2.6, 3, 2.8, 'b', 0)
    # hole with rafters on the back slope
    put('RoofHole', 1, 3.6, 4, (6, .16, 4.6), .62, color='black')
    put('RoofHole', 1, 5.6, 5.2, (4.4, .16, 3), .68, 24, color='black')
    for u in (1.7, 3.6, 5.5):
        put('Rafter', 1, u, 4.2, (.45, .35, 5.6), .85, color='wood', mat='Wood')
    put('RoofPlank', 1, 3, 5.6, (5, .3, .7), 1.1, 14, color='wood_dark', mat='Wood')
    put('RoofPatch', 1, -5, 5.4, (4.4, .2, 3), .75, color='ivy', mat='Grass')
    put('SkylightFrame', 1, -3.4, 2.4, (2.8, .4, 2.2), .8, color='white'); put('Skylight', 1, -3.4, 2.4, (2.1, .4, 1.6), .88, color='window')
    f.box('Chimney', (2, 7, 2), (-6.6, 18.4, -5.2), color='brick_dark', mat='Brick')
    f.box('ChimneyTop', (2.5, .5, 2.5), (-6.6, 22, -5.2), color='concrete_dark', mat='Concrete')
    f.box('WallIvy', (.35, 9, 5), (-8.7, 4.5, 0), (5, 0, 0), color='ivy', mat='Grass')
    f.box('WallIvy', (5, 6.4, .35), (5.6, 3.2, 2.75), (0, 0, 7), color='ivy', mat='Grass')
    # back yard: trampoline, washing line, dead tree
    f.fence(-9.7, 3, -9.7, 13.6, 2, R, gap=(0,)); f.fence(9.7, 3, 9.7, 13.6, 2, R); f.fence(-9.7, 13.7, 9.7, 13.7, 5, R)
    f.box('FallenPanel', (3.2, .3, 3.6), (-8, .5, 8.4), (0, 10, 4), color='#7a6a52', mat='WoodPlanks')
    f.cyl('TrampolineRim', 3, .5, (5, 1.9, 8.2), rot=(6, 0, 5), color='blue'); f.cyl('TrampolineNet', 2.5, .55, (5, 1.95, 8.2), rot=(6, 0, 5), color='black')
    f.cyl('TrampolineBase', 2.2, 1.6, (5, .8, 8.2), color='metal_dark', mat='Metal')
    f.dead_tree(-4, 9.4, 15, 3.6, seed=5)


def house_green(k):
    """Burnt house: half of the roof is gone, rooms are open from above."""
    R = random.Random(13); f = Frame(k, -112, 26, -90)
    roof, dark, w = '#5b4a3c', '#43362c', 'plaster_green'
    f.obstacle(0, 0, 20, 28)
    # closed half
    f.box('House', (9, 9, 13), (-4.6, 4.5, -3), color=w)
    put = f.gable(-4.6, -3, 9, 13, 9, 5.6, w, roof, dark)
    # open half
    f.box('BurntFloor', (9, .5, 13), (4.4, .45, -3), color='wood_dark', mat='WoodPlanks')
    f.box('BurntWall', (9.2, 6.6, .6), (4.5, 3.3, -9.2), color=w); f.box('BurntWall', (4, 3, .6), (1.9, 8, -9.2), color=w)
    f.box('BurntWall', (9.2, 8, .6), (4.5, 4, 3.2), color=w); f.box('BurntWall', (3.4, 1.8, .6), (1.8, 8.8, 3.2), color=w)
    f.box('BurntWall', (.6, 7.4, 5), (8.8, 3.7, -6.4), color=w); f.box('BurntWall', (.6, 4, 7), (8.8, 2, -.4), color=w)
    f.box('Soot', (.2, 7.5, 8), (.02, 5, -3), color='black')
    for z in (-8, -5.2, -2.2):
        f.box('CharredRafter', (9, .55, .55), (4.4, 9.4 - abs(z + 3) * .3, z), (0, R.uniform(-8, 8), R.uniform(-14, -4)), color='#2b2420', mat='Wood')
    f.box('FallenRoof', (6.4, .6, 5), (5.4, 2.9, -5.6), (24, 14, -16), color=roof, mat='Slate')
    f.box('Sofa', (3.4, 1.3, 1.6), (2.3, 1.2, 1.9), color='red', mat='Fabric'); f.box('SofaBack', (3.4, 1.6, .6), (2.3, 2, 2.6), color='red', mat='Fabric')
    f.box('Fridge', (1.8, 4.2, 1.8), (7.2, 2.6, 1.6), (0, 0, 8), color='white')
    for x, z, s in ((3, -2.2, 2), (5.6, -1.2, 1.5), (7.4, -2.6, 1.8), (1.6, -5, 1.5)):
        f.box('Rubble', (s, 1.1, s * .8), (x, 1, z), (12, R.uniform(0, 90), 10), color=R.choice(('concrete', 'brick', '#a89878')), mat='Concrete')
    # front
    f.box('Porch', (7, 1, 3.4), (-4.6, .5, -11.2), color='wood', mat='WoodPlanks')
    f.wedge('Awning', (7.6, 1.6, 4), (-4.6, 7.4, -11.4), color='#7d4a3a', mat='Slate')
    for x in (-7.8, -1.4):
        f.box('PorchPost', (.5, 5.8, .5), (x, 3.8, -12.8), color='white')
    f.box('Door', (2.4, 5, .3), (-3.2, 3.5, -9.6), color='#3b5f55', mat='WoodPlanks')
    f.window(-7, 5, -9.5, 2.4, 2.8, 'f'); f.window(-9.1, 5, -3, 4, 3, 'l', 2); f.window(-4.6, 5, 3.5, 3.4, 2.8, 'b', 0)
    f.window(6, 4, -9.5, 2.4, 2.6, 'f', 0)
    # roof details
    put('RoofPatch', 1, -1.6, 5, (4, .2, 3), .72, color='ivy', mat='Grass'); put('RoofBurn', 1, 3.6, 3.6, (2.4, .2, 6.4), .75, color='black')
    f.cyl('RoofVent', .45, 2, (-6.6, 13.6, -5), color='metal', mat='Metal')
    f.cyl('SatDish', 1.3, .3, (-7.6, 13.4, 0), 'z', (-35, 0, 0), color='white')
    # back yard: raised vegetable beds, shed
    f.fence(-9.7, 4, -9.7, 13.6, 2, R); f.fence(9.7, 4, 9.7, 13.6, 2, R); f.fence(-9.7, 13.7, 9.7, 13.7, 5, R, gap=(3,))
    f.shed(-6, 10.4, col='#5f6f78', roof='rust')
    f.box('PlantBed', (3.4, 1, 6), (1.2, .5, 9.4), color='wood', mat='WoodPlanks'); f.box('BedSoil', (2.7, .3, 5.3), (1.2, .95, 9.4), color='dirt', mat='Ground')
    f.tree(7, 8.6, 12, 2.7, AUTUMN, seed=8)


def bench(f, x, z, yaw=0):
    b = Frame(f.k, x, z, yaw)
    b.box('BenchSeat', (4.6, .35, 1.4), (0, 1.5, 0), color='wood', mat='WoodPlanks')
    b.box('BenchBack', (4.6, 1.2, .3), (0, 2.6, .8), (12, 0, 0), color='wood', mat='WoodPlanks')
    b.box('BenchLegs', (3.6, 1.35, .9), (0, .68, 0), color='metal_dark', mat='Metal')


def park(k):
    f = Frame(k, 0, 0)
    # dry fountain on a round plaza
    x, z = -108, 56
    f.cyl('FountainPlaza', 10, .3, (x, .07, z), color='#a39a86', mat='Cobblestone', shadow=False)
    f.cyl('FountainRing', 8.6, .3, (x, .12, z), color='#8b826f', mat='Cobblestone', shadow=False)
    f.cyl('FountainBasin', 6, 2, (x, 1, z), color='#b5aea0', mat='Marble')
    f.cyl('FountainInside', 5.2, .1, (x, 2.02, z), color='#5f5b50', mat='Concrete')
    f.box('FountainMoss', (4.4, .1, 2.6), (x + 1.8, 2.12, z + 2.6), (0, 30, 0), color='ivy', mat='Grass')
    f.cyl('FountainColumn', 1.1, 5, (x, 3.6, z), color='#a59d8c', mat='Marble')
    f.cyl('FountainBowl', 2.9, .8, (x, 5.6, z), rot=(5, 0, -4), color='#b5aea0', mat='Marble')
    f.cyl('FountainBowlIn', 2.4, .8, (x, 5.72, z), rot=(5, 0, -4), color='#5f5b50', mat='Concrete')
    f.cyl('FountainTop', .6, 2.4, (x, 7, z), color='#a59d8c', mat='Marble')
    f.box('FountainChunk', (2, 1.2, 1.4), (x - 3.4, 2.4, z + 1.6), (18, 30, 12), color='#b5aea0', mat='Marble')
    k.obstacle(x, z, 12, 12)
    # trees with a bench in the corners of the lot
    f.tree(-123.6, 67.4, 15, 3.9, seed=21); bench(f, -123.3, 63, 0); k.obstacle(-123.4, 65.6, 5.2, 7.2)
    f.dead_tree(-123.8, 45.6, 14, 3.4, seed=23); k.obstacle(-124, 45.6, 3, 3)
    f.tree(-99.6, 67.6, 13, 3, AUTUMN, seed=22); k.obstacle(-99.6, 67.6, 3, 3)


def corner(k):
    """Gazebo on an octagonal base, trees and benches around."""
    f = Frame(k, -112, 112)
    f.cyl('GazeboPath', 10.4, .3, (0, .14, 0), color='#a39a86', mat='Cobblestone', shadow=False)
    f.cyl('GazeboBase', 7, 1.2, (0, .6, 0), color='concrete', mat='Concrete')
    f.cyl('GazeboFloor', 6.5, .2, (0, 1.25, 0), color='wood', mat='WoodPlanks')
    f.box('GazeboStep', (4, .6, 1.4), (0, .4, -7.2), color='concrete_dark', mat='Concrete')
    for i in range(8):
        a = math.radians(22.5 + 45 * i); s, c = math.sin(a), math.cos(a)
        f.box('GazeboPost', (.6, 8, .6), (6 * s, 5.2, 6 * c), (0, 22.5 + 45 * i, 0), color='white')
        b = math.radians(45 * i)
        if i not in (4, 1, 3):
            f.box('GazeboRail', (4.4, .4, .3), (5.55 * math.sin(b), 3.9, 5.55 * math.cos(b)), (0, 45 * i, 0), color='white')
        # roof: eight sloping panels, one has slipped off
        if i == 1:
            continue
        T = 27
        f.box('GazeboRoof', (5.7, .4, 4.4), (5.6 * math.sin(b), 10.2, 5.6 * math.cos(b)), (T, 45 * i, 0), color='#5f7f6c' if i % 2 else '#4f6d5c', mat='WoodPlanks')
    for i in range(4):
        f.box('GazeboCrown', (3.3, .5, 8), (0, 11.6 + .06 * i, 0), (0, 45 * i, 0), color='#466152', mat='WoodPlanks')
    f.cyl('GazeboCap', 2.4, 1.2, (0, 12.4, 0), color='#5f7f6c', mat='WoodPlanks'); f.cyl('GazeboFinial', .5, 2, (0, 13.8, 0), color='#c9a23a', mat='Metal')
    f.box('GazeboLantern', (1, 1.3, 1), (0, 9.6, 0), color='window_lit', mat='Neon', light=('window_lit', 18, 1.5))
    f.box('RoofIvy', (3.6, .3, 3), (-5.4, 10.75, 0), (27, 270, 0), color='ivy', mat='Grass')
    f.box('FallenRoof', (5.4, .4, 4), (5.2, 3.2, 5.2), (52, 45, 0), color='#5f7f6c', mat='WoodPlanks')
    k.obstacle(-112, 112, 14, 14)
    w = Frame(k, 0, 0)
    w.tree(-123.6, 123.6, 15, 3.8, seed=31); k.obstacle(-124, 124, 4, 4)
    w.dead_tree(-123.6, 100.4, 13, 3.4, seed=32); k.obstacle(-124, 100, 4, 4)
    w.tree(-100, 100, 14, 3.6, AUTUMN, seed=33); k.obstacle(-100, 100, 4, 4)
    w.tree(-100.6, 124, 12, 3, seed=34); bench(w, -104.8, 124.6, 0); k.obstacle(-103.2, 124.3, 8.4, 3.4)
    w.sign('ParkSign', (5.4, 2.2, .4), (-116, 3.6, 104.2), 'CITY PARK', color='#3f5a3a', mat='Wood', rot=(0, 0, 4))
    for x in (-118, -114):
        w.box('SignPost', (.5, 4, .5), (x, 2, 104.4), color='wood_dark', mat='Wood')
    k.obstacle(-116, 104.4, 6, 1.2)


def build(k):
    f = Frame(k, 0, 0); R = random.Random(7)
    G = ('#66763f', 'Grass')
    slab(f, 'Lawn', -70, -16, 98, 126, .14, *G); slab(f, 'Lawn', -126, -98, 16, 70, .14, *G); slab(f, 'ParkLawn', -126, -98, 98, 126, .14, *G)
    # drive between the houses
    slab(f, 'Driveway', -47.4, -38.6, 98.2, 125.8, .19, 'concrete_dark', 'Concrete')
    slab(f, 'DriveCrack', -46, -40.5, 108, 113.6, .23, 'dirt', 'Ground', 20)
    slab(f, 'OilStain', -44.6, -41.2, 101, 104, .24, 'asphalt_dark', 'Asphalt', 35)
    f.box('FallenFence', (6, .35, 3.6), (-44, .5, 119.6), (3, 24, 0), color='#94856c', mat='WoodPlanks')
    f.cyl('Tire', 1.2, .7, (-40.6, .55, 116), color='black')
    slab(f, 'GrassPatch', -69, -51, 115, 125, .19, 'dirt', 'Grass'); slab(f, 'GrassPatch', -35, -17, 115, 125, .19, 'grass_dry', 'Grass')
    for i, (x, z, r, c) in enumerate(((-119, 41, 4, 'grass_dry'), (-115.4, 42.4, 2.6, 'grass_dry'), (-103, 40.6, 3.2, '#54672f'), (-122, 57, 3.6, 'grass_dry'), (-112, 67.6, 2, '#54672f'),
                                      (-122, 112, 3.4, 'grass_dry'), (-101, 110, 2.3, '#54672f'), (-113, 122.9, 2.8, 'grass_dry'))):
        f.cyl('GrassPatch', r, .1, (x, .15 + .035 * (i % 2), z), color=c, mat='Grass', shadow=False)
    house_cream(k); house_blue(k); house_green(k); park(k); corner(k)
    f.tufts(R, (-49.5, -36.5, 98.6, 125.4), 6)
    f.tufts(R, (-125.4, -98.6, 37, 69.4), 9, [(-119, -97, 45.6, 66.4)])
    f.tufts(R, (-125.4, -98.6, 98.6, 125.4), 10, [(-122.5, -101.5, 101.5, 122.5)])
