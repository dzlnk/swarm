"""Police station (helipad, crashed helicopter, garage) with a small neon diner across the yard."""
import math, random
from mathutils import Vector
from swarmkit import rot_matrix


class Group:
    """Places parts in a local frame that is turned as a whole."""
    def __init__(self, k, pos, rot):
        self.k, self.p, self.R = k, Vector(pos), rot_matrix(rot)

    def _t(self, pos, rot):
        e = (self.R @ rot_matrix(rot)).to_euler('ZXY')
        return tuple(self.p + self.R @ Vector(pos)), tuple(math.degrees(a) for a in e)

    def box(self, n, size, pos, rot=(0, 0, 0), **kw):
        p, r = self._t(pos, rot); return self.k.box(n, size, p, r, **kw)

    def wedge(self, n, size, pos, rot=(0, 0, 0), **kw):
        p, r = self._t(pos, rot); return self.k.wedge(n, size, p, r, **kw)

    def cyl(self, n, rad, length, pos, axis='y', rot=(0, 0, 0), **kw):
        p, r = self._t(pos, rot); return self.k.cyl(n, rad, length, p, axis, r, **kw)


def police_car(k, pos, rot):
    """Length along local Z, nose at -Z."""
    g = Group(k, pos, rot)
    g.box('CarBody', (5, 1.5, 11), (0, 1.55, 0), color='white', mat='Metal')
    g.box('CarHood', (4.7, .3, 3.2), (0, 2.42, -3.7), color='blue', mat='Metal')
    g.box('CarTrunk', (4.7, .3, 2), (0, 2.42, 4.3), color='blue', mat='Metal')
    g.box('CarStripe', (5.12, .5, 9), (0, 1.75, 0), color='blue')
    g.box('CarGlass', (4.4, 1.3, 5), (0, 2.95, .6), color='window', mat='Glass')
    g.box('CarRoof', (4.5, .3, 3.6), (0, 3.7, .7), color='white', mat='Metal')
    g.box('CarSirenRed', (1.6, .5, .7), (-.95, 4.1, .4), color='red', mat='Plastic')
    g.box('CarSirenBlue', (1.6, .5, .7), (.95, 4.1, .4), color='neon_blue', mat='Plastic')
    for z in (-3.5, 3.5):
        g.cyl('CarWheels', .95, 5.3, (0, .95, z), 'x', color='black')
    for z in (-5.55, 5.55):
        g.box('CarBumper', (4.8, .5, .3), (0, 1.1, z), color='metal_dark')


def helicopter(k, pos, rot):
    """Nose at local -Z, tail at +Z."""
    g = Group(k, pos, rot)
    g.box('HeliCabin', (4.2, 3.4, 5.6), (0, 0, 0), color='white', mat='Metal')
    g.wedge('HeliNose', (4, 3, 2.6), (0, -.2, -4.1), color='window', mat='Glass')
    g.box('HeliStripe', (4.35, .9, 5.7), (0, -.6, 0), color='blue')
    g.box('HeliDoorGlass', (4.4, 1.2, 2), (0, .8, -1.5), color='window', mat='Glass')
    g.box('HeliEngine', (2.6, 1.1, 3.8), (0, 2.2, .5), color='metal_dark', mat='Metal')
    g.box('HeliTail', (1.3, 1.3, 7.4), (0, .8, 6.4), color='white', mat='Metal')
    g.box('HeliTailBand', (1.42, 1.42, 1.4), (0, .8, 6.6), color='blue')
    g.box('HeliFin', (.4, 3.2, 1.6), (0, 2.3, 9.6), (-18, 0, 0), color='yellow')
    g.box('HeliStabilizer', (4.4, .25, 1.1), (0, 1, 8.7), color='white')
    g.cyl('HeliMast', .3, 1.2, (0, 3.2, 0), color='black')
    g.cyl('HeliHub', .7, .35, (0, 3.8, 0), color='metal')
    g.box('HeliRotor', (.8, .18, 7.6), (0, 3.9, 4), (3, 28, 0), color='black')
    g.box('HeliRotor', (.8, .18, 7.2), (0, 3.7, -3.4), (3, 62, 0), color='black')
    g.box('HeliRotorBent', (.8, .18, 4), (-2, 3.7, 0), (0, 80, 0), color='black')
    for s in (-1, 1):
        g.box('HeliSkid', (.3, .3, 6.5), (s * 2, -2.2, 0), color='metal_dark')


def parapet(k, x0, x1, z0, z1, y, h, t, color, sides='NSWE'):
    cx, cz, w, d = (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0
    if 'N' in sides: k.box('Parapet', (w + .4, h, t), (cx, y + h / 2, z0 + t / 2 - .2), color=color, mat='Concrete')
    if 'S' in sides: k.box('Parapet', (w + .4, h, t), (cx, y + h / 2, z1 - t / 2 + .2), color=color, mat='Concrete')
    if 'W' in sides: k.box('Parapet', (t, h, d - 2 * t + .4), (x0 + t / 2 - .2, y + h / 2, cz), color=color, mat='Concrete')
    if 'E' in sides: k.box('Parapet', (t, h, d - 2 * t + .4), (x1 - t / 2 + .2, y + h / 2, cz), color=color, mat='Concrete')


def ac_unit(k, x, y, z, w=3, d=2.6):
    k.box('AC', (w, 1.8, d), (x, y + .9, z), color='metal', mat='Metal')
    k.cyl('ACFan', min(w, d) * .37, .15, (x, y + 1.86, z), color='black')


def ground(k, r):
    k.box('Lawn', (54, .3, 54), (43, -.05, -43), color='grass', mat='Grass', shadow=False)
    k.box('YardAsphalt', (42, .3, 20), (49, 0, -38), color='asphalt', mat='Asphalt', shadow=False)
    k.box('CarPark', (13.5, .3, 11.6), (35, 0, -21.9), color='asphalt', mat='Asphalt', shadow=False)
    k.box('EntrancePath', (6, .3, 28), (21, 0, -36), color='sidewalk', mat='Pavement', shadow=False)
    k.box('EntrancePath', (4, .3, 5), (26, 0, -41), color='sidewalk', mat='Pavement', shadow=False)
    for x in (53.2, 58.2, 63.2, 68.2):
        k.box('ParkingLine', (.4, .1, 9), (x, .15, -42.5), color='paint', shadow=False)
    for i in range(5):   # keep clear hatching in front of the garage
        k.box('YardHatch', (.6, .1, 5), (35 + i * 3, .15, -36.5), (0, 40, 0), color='hazard', shadow=False)
    k.cyl('OilStain', 1.9, .1, (60.5, .16, -36), color='asphalt_dark', shadow=False)
    k.cyl('OilStain', 1.1, .1, (64.4, .16, -34.4), color='asphalt_dark', shadow=False)
    for a in ((50.5, -33, 7, 25), (53, -36, 5, -35), (66, -32, 5, 65)):
        k.box('YardCrack', (.35, .1, a[2]), (a[0], .16, a[1]), (0, a[3], 0), color='black', shadow=False)
    for i in range(9):
        x, z = r.choice(((r.uniform(17, 19), r.uniform(-54, -18)), (r.uniform(25, 29), r.uniform(-36, -28.5)),
                         (r.uniform(50, 69), r.uniform(-31, -28.8))))
        s = r.uniform(.7, 1.4)
        k.wedge('GrassTuft', (s * 1.3, s, s * 1.3), (x, s / 2, z), (0, r.uniform(0, 360), 0), color=r.choice(('ivy', 'grass_dry', 'grass')), shadow=False)
    for x, z, a in ((52, -31.4, 90), (54.4, -30.6, 0), (30, -33, 0)):   # traffic cones
        k.box('Cone', (1.1, .15, 1.1), (x, .24, z), (0, 20, 0), color='orange', shadow=False)
        k.cyl('Cone', .32, 1.1, (x, .75, z), color='orange')
    for x, z in ((56, -39), (24, -31), (38, -40), (22, -48)):
        k.box('Paper', (.8, .06, 1.1), (x, .25, z), (0, r.uniform(0, 90), 0), color='paint', shadow=False)


def station(k, r):
    W, B = 'plaster_blue', 'blue'
    # two storeys; the south-west corner of the upper one has fallen down
    k.box('StationGround', (28, 8, 22), (40, 4, -59), color=W, mat='Concrete')
    k.box('StationUpper', (20, 7, 22), (44, 11.5, -59), color=W, mat='Concrete')
    k.box('StationUpper', (8, 7, 14), (30, 11.5, -63), color=W, mat='Concrete')
    k.box('StationBand', (28.4, .9, 22.4), (40, 7.6, -59), color=B)
    k.box('StationPlinth', (28.5, 1.4, 22.5), (40, .7, -59), color='concrete_dark', mat='Concrete')
    k.box('StationRoof', (19.6, .2, 21.6), (44, 15.1, -59), color='roof', mat='Slate')
    k.box('StationRoof', (7.6, .2, 13.6), (30, 15.1, -63), color='roof', mat='Slate')
    parapet(k, 34, 54, -70, -48, 15, 1.3, .8, 'white', 'SE')
    k.box('Parapet', (28.4, 1.3, .8), (40, 15.65, -69.8), color='white', mat='Concrete')
    k.box('Parapet', (.8, 1.3, 12.6), (26.2, 15.65, -63.1), color='white', mat='Concrete')
    k.box('ParapetBroken', (2.8, 1, .8), (28.6, 15.5, -56.2), (0, 0, -12), color='white', mat='Concrete')
    # open corner: office floor, wall stubs, rubble
    k.box('OfficeFloor', (7.6, .2, 7.6), (30, 8.15, -52), color='wood', mat='WoodPlanks')
    k.box('OfficeWall', (.3, 6, 7), (33.8, 11.2, -51.6), color='plaster', mat='Concrete')
    k.box('OfficeWall', (7, 6, .3), (30, 11.2, -55.8), color='plaster', mat='Concrete')
    for x, z, w, d, h in ((26.4, -54.6, .8, 2.4, 4.6), (26.4, -52.4, .8, 2, 2.6), (26.4, -49.8, .8, 2.4, 1.2),
                          (33.2, -48.4, 1.6, .8, 4), (31.4, -48.4, 2, .8, 2)):
        k.box('WallStub', (w, h, d), (x, 8 + h / 2, z), color=W, mat='Concrete')
    k.box('OfficeDesk', (3, 1.4, 1.6), (31.2, 8.9, -53.6), (0, 12, 0), color='wood_dark', mat='Wood')
    k.box('OfficeCabinet', (1.4, 3, 1.4), (28.2, 9.7, -54.6), color='metal', mat='Metal')
    for x, z, a in ((29, -50, 25), (31.5, -50.6, -30)):
        k.box('FallenBeam', (.6, .6, 6), (x, 9.3, z), (22, a, 0), color='rust', mat='CorrodedMetal')
    for i in range(7):
        s = r.uniform(.8, 1.9)
        k.box('Rubble', (s, s * .7, s * 1.2), (r.uniform(27.5, 32.5), 8.3 + s * .3, r.uniform(-52, -49)), (r.uniform(-25, 25), r.uniform(0, 90), r.uniform(-25, 25)), color=r.choice((W, 'concrete', 'white')), mat='Concrete')
    for i in range(7):   # fallen on the ground, low
        s = r.uniform(.6, 1.1)
        k.box('Rubble', (s * 1.3, s, s), (r.uniform(23.5, 25.4), s * .35, r.uniform(-55, -47)), (r.uniform(-20, 20), r.uniform(0, 90), 0), color=r.choice((W, 'concrete')), mat='Concrete', shadow=False)
    # helipad
    k.cyl('HelipadBase', 9.2, 1, (44, 15.6, -58.9), color='metal_dark', mat='Concrete')
    k.cyl('HelipadRing', 8.7, .1, (44, 16.13, -58.9), color='hazard', shadow=False)
    k.cyl('HelipadTop', 7.9, .1, (44, 16.19, -58.9), color='asphalt', mat='Asphalt', shadow=False)
    for s in (-1, 1):
        k.box('HelipadH', (1.5, .1, 8.4), (44 + s * 2.6, 16.26, -58.9), color='white', shadow=False)
    k.box('HelipadH', (3.7, .1, 1.5), (44, 16.26, -58.9), color='white', shadow=False)
    for i in range(6):
        a = math.radians(30 + 60 * i)
        k.cyl('HelipadLight', .3, .5, (44 + 8.9 * math.cos(a), 16.35, -58.9 + 8.9 * math.sin(a)), color='neon_blue' if i % 3 else 'black', mat='Neon' if i % 3 else 'Plastic', shadow=False)
    # stair house, mast, AC on the west wing
    k.box('StairHouse', (6, 3.6, 5), (30, 16.9, -66.2), color='concrete', mat='Concrete')
    k.box('StairHouseRoof', (6.6, .4, 5.6), (30, 18.9, -66.2), color=B)
    k.box('StairHouseDoor', (2, 2.8, .25), (31, 16.6, -63.6), color='metal_dark', mat='Metal')
    k.cyl('RadioMast', .22, 6.6, (28.3, 22.4, -67.3), color='red', mat='Metal')
    for y, w in ((21.6, 2.6), (23, 2), (24.4, 1.4)):
        k.box('RadioMastBar', (w, .2, .2), (28.3, y, -67.3), (0, 35, 0), color='white', mat='Metal')
    k.cyl('SatDish', 1.4, .3, (31.8, 20.6, -66), rot=(50, 25, 0), color='white')
    k.cyl('SatDishPole', .15, 1.3, (31.8, 19.7, -66), color='metal_dark')
    ac_unit(k, 28.8, 15.2, -59.6)
    k.box('Vent', (1.4, 1.4, 1.4), (32.4, 15.9, -60.6), color='metal', mat='Metal')
    # facade signs
    k.sign('PoliceSign', (17, 3.4, .5), (44, 12.6, -47.75), 'POLICE', 'Back', color='#21466f', light=('neon_blue', 24, 2))
    for y in (10.75, 14.45):
        k.box('PoliceSignTrim', (17.4, .3, .7), (44, y, -47.7), color='neon_blue', mat='Neon', shadow=False)
    k.sign('PoliceSignWest', (.5, 2.8, 11), (25.75, 12.4, -63), 'POLICE', 'Left', color='#21466f')
    # windows
    for x in (36.5, 40.2, 47.8, 51.5):
        k.box('Window', (2.6, 1.6, .3), (x, 9.4, -47.95), color='window_lit' if x == 51.5 else 'window', mat='Neon' if x == 51.5 else 'Glass')
    for x in (30, 50.5):
        k.box('Window', (4.6, 2.8, .3), (x, 4.4, -47.95), color='window', mat='Glass')
        for j, a in enumerate((8, -6)):
            k.box('WindowBoard', (5.4, .8, .2), (x, 3.7 + j * 1.4, -47.7), (0, 0, a), color='wood', mat='WoodPlanks')
    for z in (-62, -57, -52):
        k.box('Window', (.3, 2.8, 3), (25.95, 4.4, z), color='window', mat='Glass')
    k.box('WindowBoard', (.2, .8, 3.8), (25.7, 4.2, -52), (10, 0, 0), color='wood', mat='WoodPlanks')
    k.box('WindowBoard', (.2, .8, 3.8), (25.7, 4.6, -62), (-8, 0, 0), color='wood', mat='WoodPlanks')
    for y, xs in ((4.4, (31, 39, 47)), (11.4, (31, 39, 47))):
        for x in xs:
            k.box('Window', (5, 2.4, .3), (x, y, -70 - .05), color='window', mat='Glass')
    k.box('Window', (.3, 2.2, 12), (54.05, 12.2, -59), color='window', mat='Glass')
    # entrance, canopy
    k.box('EntranceDoor', (5.6, 5.4, .3), (40, 2.7, -47.75), color='window', mat='Glass')
    for i, a in enumerate((7, -9, 4)):
        k.box('DoorBoard', (6.6, .9, .25), (40, 1.8 + i * 1.5, -47.45), (0, 0, a), color='wood', mat='WoodPlanks')
    k.box('Canopy', (10, .6, 3.8), (40, 6.4, -46.1), color=B)
    k.box('CanopyTrim', (6, .12, 2), (40, 6.76, -46.1), color='white')
    for s in (-1, 1):
        k.box('CanopyPost', (.5, 6.2, .5), (40 + s * 4.5, 3.1, -44.7), color='white')
    # sandbags in a U round the entrance
    for lay in range(3):
        for i in range(7 - lay % 2):
            x = 32 + lay % 2 * 1.3 + i * 2.6
            if lay == 2 and i in (2, 3): continue
            k.box('Sandbag', (2.5, .85, 1.3), (x, .45 + lay * .82, -44.75 + r.uniform(-.1, .1)), (0, r.uniform(-7, 7), 0), color=r.choice(('plaster', '#a89768', '#9c8c60')), mat='Fabric')
    for x in (31.9, 48.2):
        for lay in range(2):
            k.box('Sandbag', (1.3, .85, 2.3), (x, .45 + lay * .82, -46.6), color='#a89768', mat='Fabric')
    k.box('BarricadeRail', (7, .7, .3), (45, 3, -44.6), (0, 0, 7), color='hazard')
    k.box('BarricadeRail', (3.4, .72, .32), (45, 3.05, -44.6), (0, 0, 7), color='black')
    k.box('IvyWall', (.35, 6.4, 5), (25.85, 3.2, -67), color='ivy', mat='LeafyGrass')
    k.box('IvyWall', (.45, 3, 3.4), (25.85, 7.8, -66), color='ivy', mat='LeafyGrass')
    k.box('IvyRoof', (3, .5, 4), (27, 15.7, -62.2), (0, 8, 0), color='ivy', mat='LeafyGrass')


def garage(k, r):
    k.box('Garage', (16, 9, 22), (62, 4.5, -59), color='concrete', mat='Concrete')
    k.box('GarageRoof', (15.6, .2, 21.6), (62, 9.1, -59), color='concrete_dark', mat='Concrete')
    parapet(k, 54.6, 69.8, -69.8, -48, 9, 1, .7, 'white', 'NSE')
    k.box('GarageBand', (15.6, .7, .3), (62.1, 8.4, -47.75), color='blue')
    for i, x in enumerate((58, 66)):
        k.box('GarageFrame', (6.8, 6.8, .3), (x, 3.4, -47.95), color='metal_dark')
        open_ = 2.6 if i else 0
        k.box('GarageDoor', (6, 6.2 - open_, .3), (x, 3.1 + open_ / 2, -47.7), color='blue', mat='Metal')
        for y in (3.2, 4.4, 5.5):
            k.box('GarageDoorSlat', (6, .14, .2), (x, y, -47.55), color='#26435f', shadow=False)
    for x, t in ((58, 'UNIT 1'), (66, 'UNIT 2')):
        k.sign('GarageNumber', (3.4, 1, .25), (x, 7.4, -47.7), t, 'Back', color='white', text_color='blue')
    for z in (-65, -53):
        k.box('Window', (.3, 2, 5), (70 - .05, 5.5, z), color='window', mat='Glass')
    # hole with the crashed helicopter
    k.box('RoofHole', (9, .1, 8.5), (60.6, 9.24, -58.5), (0, 14, 0), color='black', shadow=False)
    for i in range(9):
        a = i * .7; s = r.uniform(1, 2)
        k.box('RoofDebris', (s, .5, s * 1.3), (60.8 + 4.9 * math.cos(a), 9.5, -58.4 + 5 * math.sin(a)), (r.uniform(-25, 25), r.uniform(0, 90), r.uniform(-20, 20)), color=r.choice(('white', 'concrete', 'rust')), mat='Concrete')
    helicopter(k, (59.8, 11.4, -59), (-13, 58, 10))
    ac_unit(k, 66.5, 9.2, -67)
    ac_unit(k, 67.4, 9.2, -51, 2.6, 2.6)


def diner(k, r):
    cz, S, C = -22, 'white', 'red'
    def slab(name, y, h, rad, color, mat='SmoothPlastic', **kw):   # rounded ends: box plus two cylinders
        k.box(name, (16, h, rad * 2), (56, y, cz), color=color, mat=mat, **kw)
        for x in (48, 64):
            k.cyl(name, rad - .01, h - .02, (x, y, cz), color=color, mat=mat, **kw)
    slab('DinerBase', 1.2, 2.4, 5.6, C)
    slab('DinerGlass', 4, 3.2, 5.4, 'window', 'Glass')
    slab('DinerWall', 6.4, 1.6, 5.6, 'metal', 'Metal')
    slab('DinerNeonBand', 6.4, .35, 5.75, 'neon_red', 'Neon', shadow=False)
    slab('DinerEaves', 7.5, .6, 6, C)
    slab('DinerRoof', 8.1, .6, 5.3, S)
    k.box('DinerRoofTop', (15.8, .6, 7), (56, 8.7, cz), color='metal', mat='Metal')
    for x in (50, 53.2, 58.8, 62):
        for s in (-1, 1):
            k.box('DinerPillar', (.5, 3.2, .4), (x, 4, cz + s * 5.45), color='metal', mat='Metal')
    for s, x in ((1, 60.4), (-1, 51.6), (1, 51.6)):
        lit = s == 1 and x > 60
        k.box('DinerWindowLit' if lit else 'DinerWindowBoard', (2.4, 2.4, .25), (x, 4, cz + s * 5.45), (0, 0, 0 if lit else 5), color='window_lit' if lit else 'wood', mat='Neon' if lit else 'WoodPlanks', light=('window_lit', 14, 1.2) if lit else None)
    # door to the main road, striped awnings
    k.box('DinerDoor', (3, 5.2, .3), (56, 2.6, cz + 5.55), color='metal_dark', mat='Metal')
    for s in (-1, 1):
        for i in range(6):
            if s == 1 and i == 4: continue
            k.box('DinerAwning', (1.98, .22, 1.7), (51 + i * 2, 5.75, cz + s * 5.95 - s * .85 + s * .75), (s * 20, 0, 0), color=C if i % 2 else S, mat='Fabric')
    k.box('DinerAwningFallen', (1.9, .2, 2), (59.2, 4.9, cz + 5.4), (62, 0, 10), color=S, mat='Fabric')
    # roof sign on legs, readable from both sides
    for x in (50.5, 61.5):
        k.box('NeonSignLeg', (.4, 5, .4), (x, 11, cz), color='metal_dark', mat='Metal')
    k.sign('DinerSign', (13, 4, .4), (56, 12.2, cz + .25), 'DINER', 'Back', color='#3a1518', text_color='neon_orange', light=('neon_red', 26, 2.5))
    k.sign('DinerSignNorth', (13, 4, .4), (56, 12.2, cz - .25), 'DINER', 'Front', color='#3a1518', text_color='neon_orange')
    for y in (10.1, 14.3):
        k.box('NeonTube', (13.6, .3, 1), (56, y, cz), color='neon_red', mat='Neon', shadow=False)
    for x in (49.35, 62.65):
        k.box('NeonTube', (.3, 4.5, 1), (x, 12.2, cz), color='neon_blue', mat='Neon', shadow=False)
    k.sign('DinerOpenSign', (5, 1.3, .4), (56, 15.2, cz), 'OPEN 24H', 'Back', color='black', text_color='neon_green')
    # giant coffee cup on the west end
    k.cyl('CoffeeCup', 1.9, 3, (46.4, 10.1, cz), color='white')
    k.cyl('CoffeeCupBand', 1.95, .7, (46.4, 10.1, cz), color='red')
    k.cyl('CoffeeTop', 1.55, .1, (46.4, 11.62, cz), color='wood_dark', shadow=False)
    k.box('CoffeeHandle', (1.3, .5, .5), (44.1, 10.9, cz), color='white')
    k.box('CoffeeHandle', (1.3, .5, .5), (44.1, 9.4, cz), color='white')
    k.box('CoffeeHandle', (.5, 2, .5), (43.5, 10.15, cz), color='white')
    ac_unit(k, 65.6, 8.4, -23.6, 2.8, 2.6)
    k.cyl('DinerChimney', .6, 2.4, (66.4, 9.4, -19.8), color='metal_dark', mat='Metal')
    k.box('DinerTarp', (4.4, .15, 5), (59.8, 9.1, -24), (0, 14, 4), color='blue', mat='Fabric')
    k.box('DinerIvy', (3, .4, 3.6), (62.6, 8.65, -18.2), (0, 20, 0), color='ivy', mat='LeafyGrass')
    # bins in the corners that the round ends leave free
    k.box('Dumpster', (3, 2.6, 2), (68.3, 1.4, -27), color='green', mat='Metal')
    k.box('DumpsterLid', (3.2, .2, 2.1), (68.3, 2.9, -27), (12, 0, 0), color='metal_dark')
    k.box('Crate', (1.9, 1.9, 1.9), (69, .95, -17.1), color='wood', mat='WoodPlanks')
    k.cyl('Barrel', .95, 2.6, (43.2, 1.3, -27), color='rust', mat='CorrodedMetal')
    for x, y, z in ((42.9, .6, -17), (44.2, .55, -16.7)):
        k.box('TrashBag', (1.4, 1.1, 1.2), (x, y, z), (8, 30, 6), color='black')


def build(k):
    r = random.Random(77)
    ground(k, r); station(k, r); garage(k, r); diner(k, r)
    police_car(k, (22.6, 0, -63), (0, 4, 0))
    police_car(k, (35.8, .15, -24), (0, 94, 0))
    k.obstacle(48, -59, 44, 22)       # station and garage
    k.obstacle(40, -46, 18, 4)        # entrance with sandbags
    k.obstacle(22.75, -63, 6.5, 13)   # police car on the west side
    k.obstacle(56, -22, 28, 12)       # diner
    k.obstacle(36, -24, 12, 7)        # police car beside the diner
