"""Looted supermarket (north half) and its car park (south half). Lot x 12..74, z 12..74."""
import math, random

FLOOR, ROOF = .2, 13  # shop floor top, roof top


def build(k):
    R = random.Random(77)
    surfaces(k, R)
    shell(k, R)
    roof(k, R)
    front(k, R)
    inside(k, R)
    sides(k, R)
    car_park(k, R)
    k.obstacle(48, 29, 44, 26)        # shop with its back yard, x 26..70 z 16..42
    k.obstacle(21.5, 28.5, 9, 7)      # crashed car, x 17..26
    k.obstacle(32, 63.25, 30, 12.5)   # pylon, two cars, cart shelter, x 17..47 z 57..69.5
    k.obstacle(65.5, 63.25, 9, 12.5)  # last car and lamp, x 61..70


def at(x, z, yaw):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return lambda dx, y, dz: (x + dx * c + dz * s, y, z - dx * s + dz * c)


def tuft(k, x, z, s=1, y=.1, color='grass'):
    k.wedge('Weeds', (.5 * s, 1.1 * s, 1.1 * s), (x, y + .5 * s, z), (0, x * 47 % 360, 0), color, 'Grass', shadow=False)


def car(k, x, z, yaw, color, flat=False, hood=False, pitch=0):
    """Hatchback, nose to local -Z, 11.4 x 5.4 x 4.7."""
    p, r, y = at(x, z, yaw), (pitch, yaw, 0), (-.35 if flat else 0)
    b = lambda n, s, o, c, m='SmoothPlastic', rr=r, a=0: k.box(n, s, p(o[0], o[1] + y - o[2] * math.sin(math.radians(pitch)), o[2]), rr, c, m, a)
    b('CarBody', (5.2, 1.6, 11), (0, 1.75, 0), color)
    b('CarGlass', (4.5, 1.35, 5.6), (0, 3.2, 1.1), 'window', 'Glass')
    b('CarRoof', (4.7, .3, 4.6), (0, 4, 1.3), color)
    b('CarPillar', (4.7, 1.3, .35), (0, 3.2, 1.2), color)
    b('CarBumper', (5.4, .6, 11.6), (0, 1.2, 0), 'metal_dark')
    b('CarLamps', (4.6, .4, .12), (0, 2.05, -5.55), 'paint')
    b('CarLamps', (4.6, .4, .12), (0, 2.05, 5.55), 'red')
    for dz in (-3.5, 3.5):
        k.cyl('CarWheels', 1.0, 5.7, p(0, 1.0 + y * .6, dz), 'x', (0, yaw, 0), 'black')
    if hood:
        b('CarEngine', (3.6, .12, 2.6), (0, 2.6, -3.8), 'black')
        b('CarHood', (4.6, .2, 3.2), (0, 3.6, -2.9), color, rr=(48, yaw, 0))
    else:
        b('CarHood', (4.4, .16, 2.9), (0, 2.6, -3.7), color)


def cart(k, x, z, yaw, y=0):
    p = at(x, z, yaw)
    k.box('CartBasket', (1.9, 1.3, 2.7), p(0, y + 2, 0), (0, yaw, 0), 'metal', 'Metal', .25)
    k.box('CartHandle', (2.1, .25, .25), p(0, y + 2.9, 1.6), (0, yaw, 0), 'red')


def lamp(k, x, z, dx, lean=0, light=None):
    k.box('LampFoot', (1.3, .9, 1.3), (x, .55, z), color='hazard', mat='Concrete')
    k.cyl('LampPole', .28, 15, (x + 7.5 * math.sin(math.radians(-lean)), 7.7, z), rot=(0, 0, lean), color='metal_dark', mat='Metal')
    tx = x + 15 * math.sin(math.radians(-lean))
    k.box('LampArm', (3.4, .3, .3), (tx + dx * 1.5, 15.1, z), (0, 0, lean), 'metal_dark', 'Metal')
    k.box('LampHead', (2, .4, 1.1), (tx + dx * 3, 14.9, z), (0, 0, lean), 'window_lit' if light else 'metal',
          'Neon' if light else 'Metal', light=light)


def surfaces(k, R):
    k.box('CarPark', (54, .3, 27), (43, 0, 56.5), color='asphalt', mat='Asphalt')
    k.box('Forecourt', (10, .3, 27), (21, 0, 29.5), color='concrete', mat='Pavement')
    k.box('BackYard', (44, .3, 27), (48, -.02, 29.5), color='concrete_dark', mat='Concrete')
    f = dict(shadow=False)
    # faded bays, x 22..70 z 57..69
    for x in (22, 30, 38, 47, 54, 61, 69.5):
        n = 2 if x in (30, 54) else 1
        for i in range(n):
            L = 12 / n - (1.2 if n == 2 else 0)
            k.box('BayLine', (.4, .06, L), (x, .17, 57 + 12 / n * (i + .5)), color=R.choice(('paint', '#8f8d84')), **f)
    # crossing in front of the doors
    for i in range(6):
        if i != 3:
            k.box('Crossing', (1.3, .06, 7.5 - (i % 3)), (43.2 + i * 2.1, .17, 50.5), color='#aaa798', **f)
    k.box('FireLane', (15, .06, .5), (34, .17, 46.6), color='#a88d35', **f)
    k.box('FireLane', (11, .06, .5), (62, .17, 46.6), color='#a88d35', **f)
    k.sign('SlowPaint', (6, .06, 3), (27, .17, 50.8), 'SLOW', 'Top', color='asphalt', text_color='#a09d90', mat='Asphalt')
    for x, z, a, b, r in ((57.5, 63, 4.5, 3.4, 20), (36, 53.5, 5, 2.2, -12), (64, 51.5, 4, 3, 35), (51, 67, 3, 2, 10)):
        k.box('Pothole', (a, .05, b), (x, .17, z), (0, r, 0), 'asphalt_dark', 'Asphalt', **f)
    for x, z, a, b, r in ((57.8, 63.2, 2.6, 1.8, 40), (20, 53, 4, 3, 15), (49.5, 60, 1.2, 6, 25), (66, 46, 3.5, 1.8, 5),
                          (18.6, 20, 3, 5, 10), (23, 39, 4, 2.6, -20)):
        k.box('Overgrowth', (a, .08, b), (x, .22, z), (0, r, 0), R.choice(('grass', 'grass_dry')), 'Grass', **f)
        tuft(k, x + .3, z - .2, 1.1, color=R.choice(('grass', 'ivy')))


def shell(k, R):
    W = 'plaster'
    # north wall z 18..19, broken towards the west corner
    k.box('Wall', (32, 12, 1), (52, 6, 18.5), color=W, mat='Concrete')
    for x, w, h in ((34.5, 3, 9.2), (31.5, 3, 5.6), (28.5, 3, 3)):
        k.box('BrokenWall', (w, h, 1), (x, h / 2, 18.5), color=W, mat='Concrete')
        k.box('BrokenWallCore', (w * .7, .7, .7), (x - .2, h + .3, 18.5), (0, 0, 9), 'brick', 'Brick')
    # west wall x 26..27, hole where the car went in (z 25..32)
    k.box('Wall', (1, 12, 8), (26.5, 6, 37), color=W, mat='Concrete')
    for z, d, h in ((32.4, 1.2, 8.2), (24, 2, 1.8), (21.5, 3, 4.4), (18.9, 1.8, 6)):
        k.box('BrokenWall', (1, h, d), (26.5, h / 2, z), color=W, mat='Concrete')
        k.box('BrokenWallCore', (.7, .7, d * .7), (26.5, h + .3, z), (8, 0, 0), 'brick', 'Brick')
    k.box('Wall', (1, 12, 22), (67.5, 6, 30), color=W, mat='Concrete')
    # red stripe round the building
    k.box('WallStripe', (.3, 1.4, 9), (25.9, 10.2, 37.5), color='red')
    k.box('WallStripe', (.3, 1.4, 23), (68.1, 10.2, 30.5), color='red')
    k.box('WallStripe', (32, 1.4, .3), (52, 10.2, 17.9), color='red')


def roof(k, R):
    y = ROOF - .5
    # slabs around the skylight (x 44..58, z 24..32) and the collapsed corner (x 26..36, z 18..30)
    for x0, x1, z0, z1 in ((26.1, 67.9, 32, 41.8), (26.1, 36, 30, 32), (36, 44, 18.1, 32), (44, 58, 18.1, 24), (58, 67.9, 18.1, 32)):
        k.box('Roof', (x1 - x0, 1, z1 - z0), ((x0 + x1) / 2, y, (z0 + z1) / 2), color='#66625c', mat='Concrete')
    # parapet
    P = 'white'
    k.box('Parapet', (.9, 1.3, 11), (26.45, ROOF + .65, 36.5), color=P, mat='Concrete')
    k.box('Parapet', (.9, 1.3, 23), (67.55, ROOF + .65, 29.5), color=P, mat='Concrete')
    k.box('Parapet', (28, 1.3, .9), (53.1, ROOF + .65, 18.45), color=P, mat='Concrete')
    k.box('Parapet', (3, .7, .9), (37.4, ROOF + .35, 18.45), (0, 0, 7), P, 'Concrete')
    # torn edge of the collapsed corner
    for x, z, a, b, r in ((35.4, 20.5, 2.6, 2.4, 14), (35.2, 24.4, 3.4, 2, -10), (35.5, 28, 2.4, 2.6, 22), (32, 29.6, 3, 2, 12), (28.6, 29.4, 2.6, 2.6, -15)):
        k.box('RoofEdge', (a, .7, b), (x, y - .05, z), (0, r, 0), 'concrete_dark', 'Concrete')
    for i, (z, L) in enumerate(((21.3, 6), (25.6, 8.5))):
        k.box('RoofBeam', (L, .6, .5), (36 - L / 2, 11.2 - i * .4, z), (0, 0, 5 + 5 * i), 'rust', 'CorrodedMetal')
    k.box('FallenSlab', (8, .8, 7), (31.8, 5.6, 22.4), (12, 8, 38), '#66625c', 'Concrete')
    # skylight: curb, bars, few panes left
    for x, z, a, b in ((51, 23.75, 15, .6), (51, 32.25, 15, .6), (43.75, 28, .6, 9), (58.25, 28, .6, 9)):
        k.box('SkylightCurb', (a, 1, b), (x, ROOF + .5, z), color='metal_dark', mat='Metal')
    for x in (47.5, 51, 54.5):
        k.box('SkylightBar', (.3, .3, 8), (x, ROOF + .9, 28), color='metal', mat='Metal')
    k.box('SkylightBar', (14, .3, .3), (51, ROOF + .92, 28), color='metal', mat='Metal')
    for x, z in ((45.75, 26), (56.25, 30), (56.25, 26)):
        k.box('SkylightGlass', (3.2, .15, 3.7), (x, ROOF + .85, z), color='#a9c9d2', mat='Glass', alpha=.45)
    k.wedge('SkylightShard', (.15, 2.4, 2.8), (49.2, ROOF + .85, 31), (0, 0, 90), '#a9c9d2', 'Glass', .4)
    k.wedge('SkylightShard', (.15, 2, 2.6), (52.6, ROOF + .85, 25.3), (0, 180, 90), '#a9c9d2', 'Glass', .4)
    # machines
    for x, z, w, d in ((62.8, 22.6, 6, 4.6), (39.8, 22.4, 4.6, 4.6)):
        k.box('ACUnit', (w, 2.6, d), (x, ROOF + 1.5, z), color='#a9aaa4', mat='Metal')
        k.cyl('ACFan', 1.6, .3, (x, ROOF + 2.9, z), color='metal_dark', mat='Metal')
        k.box('ACGrille', (w * .8, 1.5, .2), (x, ROOF + 1.6, z + d / 2 + .1), color='black')
    k.box('Duct', (1.8, 1.4, 9), (64.4, ROOF + .9, 29.4), color='metal', mat='Metal')
    k.box('Duct', (1.8, 2.2, 2), (64.4, ROOF + 1.1, 34.8), color='metal', mat='Metal')
    k.box('DuctBand', (2, 1.6, .3), (64.4, ROOF + .9, 31.6), color='rust', mat='CorrodedMetal')
    for x, z in ((49, 21), (52, 21), (41, 29.6)):
        k.cyl('Vent', .6, 1.8, (x, ROOF + .9, z), color='metal', mat='Metal')
        k.cyl('VentCap', .95, .35, (x, ROOF + 1.95, z), color='rust', mat='CorrodedMetal')
    # survivors' camp and rescue message
    k.sign('RoofHelp', (13, .08, 5.2), (49.5, ROOF + .06, 36.4), 'HELP', 'Top', color='#66625c', text_color='white', mat='Concrete')
    k.box('Tarp', (6.6, .15, 5), (32.4, ROOF + 2.2, 35.6), (14, 6, 0), 'blue', 'Fabric')
    for x, z, h in ((29.6, 33.4, 2.9), (35.6, 33.2, 2.9), (30, 37.7, 1.7), (35.7, 37.6, 1.7)):
        k.box('TarpPole', (.25, h, .25), (x, ROOF + h / 2, z), color='wood', mat='Wood')
    k.box('Mattress', (4.4, .5, 2.2), (32.6, ROOF + .3, 36), (0, 8, 0), 'paint', 'Fabric')
    k.box('CampCrate', (1.6, 1.5, 1.6), (38.4, ROOF + .75, 35), (0, 20, 0), 'wood', 'WoodPlanks')
    k.box('CampCrate', (1.3, 1.2, 1.3), (38.9, ROOF + .6, 37.2), (0, -12, 0), 'orange')
    k.cyl('Antenna', .14, 7, (61, ROOF + 3.5, 37.6), rot=(0, 0, 7), color='metal', mat='Metal')
    k.box('AntennaBar', (3.6, .18, .18), (60.4, ROOF + 6, 37.6), (0, 25, 7), 'metal', 'Metal')
    k.box('AntennaBar', (2.4, .18, .18), (60.6, ROOF + 4.8, 37.6), (0, 25, 7), 'metal', 'Metal')
    # stains, patches, ivy
    for x, z, a, b, r, c in ((60, 34.6, 5, 4, 12, '#4f4c48'), (42.2, 26, 3, 3.6, 8, '#76726a'), (56, 21, 5, 2.4, -6, '#55524d')):
        k.box('RoofPatch', (a, .08, b), (x, ROOF + .05, z), (0, r, 0), c, 'Concrete', shadow=False)
    for x, z, a, b, r in ((66, 40, 3.4, 4.4, 8), (64, 40.4, 3.6, 2.6, 30), (66, 36.6, 2.2, 4, -9)):
        k.box('RoofIvy', (a, .5, b), (x, ROOF + .2 + a * .05, z), (0, r, 0), 'ivy' if a > 3.5 else '#4c6b35', 'LeafyGrass')


def front(k, R):
    z = 41.5
    k.box('FrontWall', (42.2, 5.4, 1), (47, 11.3, z), color='plaster', mat='Concrete')
    k.box('FrontCap', (42.6, .5, 1.6), (47, 14.2, z), color='white', mat='Concrete')
    piers = (26.7, 33.5, 40.5, 53.5, 60.5, 67.3)
    for x in piers:
        k.box('FrontPier', (1.5, 8.6, 1.2), (x, 4.3, z), color='brick', mat='Brick')
    bays = [(27.5, 32.75), (34.25, 39.75), (54.25, 59.75), (61.25, 66.5)]
    glass = dict(color='#a9c9d2', mat='Glass', alpha=.45)
    for i, (a, b) in enumerate(bays):
        c, w = (a + b) / 2, b - a
        k.box('WindowSill', (w, 1.5, .9), (c, .75, z), color='brick_dark', mat='Brick')
        if i in (0, 3):  # shattered: shards in the frame
            k.wedge('Shard', (.2, 3.4, 2.2), (a + 1.1, 3.2, z), (0, 270, 0), **glass)
            k.wedge('Shard', (.2, 4.6, 1.8), (b - .9, 3.8, z), (0, 90, 0), **glass)
            k.wedge('Shard', (.2, 2.2, 2.6), (c - .5, 7.5, z), (0, 270, 180), **glass)
        else:            # boarded, crooked
            k.box('WindowDark', (w, 7, .2), (c, 5, z - .3), color='window')
            for y, r in ((2.8, 3), (4.9, -5), (7, 4)):
                k.box('Board', (w + .8, 1.2, .3), (c, y, z + .75), (0, 0, r), R.choice(('wood', '#8d6c47')), 'WoodPlanks')
    # doors: frame, one leaf off its rail
    k.box('DoorHeader', (11.5, .8, .8), (47, 8.2, z), color='metal_dark', mat='Metal')
    k.box('DoorLeaf', (2.8, 7.4, .25), (42.8, 3.9, z), color='#a9c9d2', mat='Glass', alpha=.45)
    k.box('DoorLeaf', (2.8, 7.4, .25), (50.6, 3.7, z - 1.2), (-14, 0, -7), '#a9c9d2', 'Glass', .45)
    k.box('DoorPost', (.4, 7.8, .5), (44.4, 4, z), color='metal_dark', mat='Metal')
    # striped awning, one stripe torn down, one missing
    for x0, x1 in ((26, 38), (41, 56), (59, 68)):
        k.box('Awning', (x1 - x0, .25, 4.6), ((x0 + x1) / 2, 9, 44), (22, 0, 0), 'white', 'Fabric')
        k.box('AwningEdge', (x1 - x0, .7, .2), ((x0 + x1) / 2, 7.8, 46.1), color='white', mat='Fabric')
    for x in (30.5, 36.5, 42.5, 48.5, 54.5, 60.5, 66.5):
        k.box('AwningStripe', (3, .25, 4.7), (x, 9.08, 44.03), (22, 0, 0), 'red', 'Fabric')
    k.box('AwningTorn', (2.8, .25, 4.2), (39.4, 7.3, 42.7), (76, 0, 6), 'red', 'Fabric')
    # big sign
    k.box('MarketSignBack', (25, 4.8, .5), (47, 12.6, 42.4), (0, 0, 1.5), 'white', 'Metal')
    k.sign('MarketSign', (24, 4, .5), (47, 12.6, 42.75), 'MARKET', 'Back', (0, 0, 1.5), 'red', 'white', light=('neon_red', 16, 1))
    # loot dropped at the doors
    for x, zz, s, c in ((41.4, 43.4, 1.1, 'wood'), (52.6, 43.6, 1.2, '#a08058'), (54.4, 43.2, .9, 'wood'), (48.6, 45, .6, 'yellow'), (45.6, 47.3, .6, 'blue')):
        k.box('Carton', (s * 1.3, s, s), (x, .15 + s / 2, zz), (0, x * 31 % 90, 0), c)


def inside(k, R):
    k.box('ShopFloor', (40, .3, 22), (47, FLOOR, 30), color='#77736a', mat='Concrete')
    goods = ('red', 'yellow', 'blue', 'green', 'orange', 'white')
    for i, x in enumerate((40, 46, 51, 56, 62)):
        k.box('ShelfRow', (1.8, 5, 12), (x, 2.8, 27), color='#8f9494', mat='Metal')
        if 0 < i < 4:
            for j in range(3):
                h = R.uniform(.7, 1.3)
                k.box('Goods', (1.4, h, R.uniform(1.2, 2.2)), (x, 5.3 + h / 2, 24.8 + j * 2.6), color=goods[(i * 2 + j) % 6])
    k.box('ShelfFallen', (1.8, 4.6, 8), (33, 2, 28), (0, 14, 62), '#8f9494', 'Metal')
    for x in (37, 57):
        k.box('Checkout', (2, 2.8, 5), (x, 1.7, 37), color='green')
    k.box('ShopLamp', (6, .3, .8), (51, 10.6, 28), (0, 0, 9), 'window_lit', 'Neon', light=('window_lit', 22, 1.6))


def sides(k, R):
    # crashed car in the west wall, with rubble
    car(k, 24, 28.5, -90, 'yellow', hood=True)
    for i in range(8):
        s = R.uniform(.7, 1.9)
        x, z = R.uniform(27.5, 34), R.uniform(20, 31)
        k.box('Rubble', (s * 1.4, s, s), (x, .3 + s / 2, z), (R.uniform(-20, 20), R.uniform(0, 90), R.uniform(-20, 20)),
              R.choice(('plaster', 'concrete_dark', 'brick')), 'Concrete')
    for x, z, s in ((23.6, 24.2, .8), (24.8, 33.4, .9), (22.2, 33.6, .5)):
        k.box('Rubble', (s * 1.4, s, s), (x, .15 + s / 2, z), (0, x * 40 % 90, 8), 'plaster', 'Concrete')
    # back yard, z 16..18
    for x, c in ((44, 'green'), (50.4, 'blue')):
        k.box('Dumpster', (5.4, 3, 1.7), (x, 1.75, 17), color=c, mat='Metal')
        k.box('DumpsterLid', (5.6, .3, 1.8), (x, 3.45, 17), (8 if x < 45 else 0, 0, 0), 'black')
    k.box('Shutter', (7, 7, .3), (60, 3.8, 17.9), color='metal', mat='Metal')
    k.box('ShutterBoard', (7.6, 1, .3), (60, 4.4, 17.6), (0, 0, 14), 'wood', 'WoodPlanks')
    k.sign('KeepOut', (5, 1.8, .2), (60, 6.2, 17.55), 'KEEP OUT', 'Front', (0, 0, -4), 'yellow', 'black')
    k.box('Pallets', (3, 1.4, 1.6), (39, .9, 17.1), (0, 4, 0), 'wood', 'WoodPlanks')
    # ivy: east wall and north-east corner
    for x, y, z, a, b, c in ((68.2, 5, 37, .7, 9.6, 6), (68.4, 3.4, 31.4, .8, 6.6, 6), (68.2, 6.8, 25, .6, 5, 4), (64.8, 4, 17.8, 4, 8, .6)):
        k.box('WallIvy', (a, b, c), (x, y, z), color=R.choice(('ivy', '#4c6b35')), mat='LeafyGrass')
    k.box('Hedge', (1.5, 2.2, 20), (69.2, 1.2, 29), color='grass', mat='LeafyGrass')
    k.box('Hedge', (1.4, 1.2, 7), (69.2, 2.8, 24), (0, 3, 0), 'ivy', 'LeafyGrass')
    k.sign('WallSale', (.2, 3, 7), (25.75, 6.6, 37.5), 'SALE', 'Left', (3, 0, 0), 'yellow', 'red')


def car_park(k, R):
    # pylon sign in an overgrown planter, x 17..21.5
    k.box('Planter', (4.4, 1.3, 12), (19.3, .75, 63.2), color='concrete', mat='Concrete')
    k.box('PlanterSoil', (3.6, .3, 11.2), (19.3, 1.4, 63.2), color='grass', mat='Grass')
    for x, z, s in ((19, 58.8, 2.4), (20, 61, 1.7), (18.6, 67.4, 2.6), (20.1, 65.6, 1.8)):
        k.box('Bush', (s, s * .9, s), (x, 1.5 + s * .4, z), (0, x * 53 % 90, 6), 'ivy' if s > 2 else 'grass', 'LeafyGrass')
    k.box('PylonPost', (.8, 17, .8), (17.9, 8.6, 62.6), color='metal_dark', mat='Metal')
    k.box('PylonPost', (.8, 17, .8), (20.6, 8.6, 62.6), color='metal_dark', mat='Metal')
    k.sign('PylonSign', (6.4, 4.4, .8), (19.3, 17.4, 63.5), 'FRESH\nFOOD', 'Back', (0, 0, -3), 'green', 'white')
    k.box('PylonBoard', (5.4, 1.8, .7), (19.3, 13.7, 63.45), (0, 0, -12), 'yellow')
    # cars
    car(k, 26.2, 63, 4, 'blue', flat=True)
    car(k, 34, 63.4, 176, 'red')
    car(k, 65, 63.2, -9, 'white', hood=True)
    k.box('CarIvy', (3.4, .35, 3), (34.6, 4.2, 62), (0, 20, 0), 'ivy', 'LeafyGrass')
    k.box('CarIvy', (2.2, .5, 2.6), (35.6, 2.7, 66.8), (0, -10, 0), '#4c6b35', 'LeafyGrass')
    # cart shelter x 38.5..46.5
    for x in (39, 46):
        for z in (58.4, 67.6):
            k.box('ShelterPost', (.4, 6.4, .4), (x, 3.3, z), color='metal_dark', mat='Metal')
    k.box('ShelterRail', (.3, .4, 9.2), (39, 2.6, 63), color='orange')
    k.box('ShelterRail', (.3, .4, 9.2), (46, 2.6, 63), color='orange')
    for i, z in enumerate((59.6, 62.8, 66.4)):
        if i < 2:
            k.box('ShelterRoof', (8.6, .25, 3), (42.5, 6.7, z), (0, 0, 5), '#9fc3c4', 'Glass', .35)
        k.box('ShelterRib', (8.8, .35, .35), (42.5, 6.6, z + 1.65 if i < 2 else 67.6), (0, 0, 5), 'orange', 'Metal')
    k.box('ShelterRoofFallen', (7.4, .25, 3), (43.4, 3.6, 66.2), (0, 0, 38), '#9fc3c4', 'Glass', .35)
    for z in (59.4, 61.2, 63):
        cart(k, 41, z, 0)
    cart(k, 44.2, 60.6, 12)
    # lamps
    lamp(k, 69, 68, -1, light=('window_lit', 24, 1.4))
    lamp(k, 22.3, 57.8, 1, lean=-7)
    # cones and litter on the open bays
    for x, z in ((55.4, 61), (59.6, 64.8), (56.4, 66)):
        k.cyl('Cone', .4, 1.2, (x, .75, z), rot=(0, 0, 90 if x > 59 else 0), color='orange')
    for i in range(4):
        k.box('Litter', (.9, .05, .6), (R.uniform(20, 67), .23, R.uniform(47, 56)), (0, R.uniform(0, 90), 0), R.choice(('white', 'paint', '#a08058')), shadow=False)
