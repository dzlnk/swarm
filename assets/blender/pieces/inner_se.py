"""Looted supermarket with an upper storey (north half) and its car park (south half). Lot x 12..74, z 12..74."""
import math, random

FLOOR, ROOF = .2, 13  # shop floor top, roof top
GLASS = dict(color='#a9c9d2', mat='Glass', alpha=.45)
TRIM, WALL = 'white', 'plaster'


def build(k):
    R = random.Random(77)
    surfaces(k, R)
    shell(k, R)
    storey(k, R)
    front(k, R)
    inside(k, R)
    north(k, R)
    east(k, R)
    west(k, R)
    car_park(k, R)
    k.obstacle(48, 29, 44, 26)        # shop with its back yard, x 26..70 z 16..42
    k.obstacle(21.5, 28.5, 9, 7)      # crashed car, x 17..26
    k.obstacle(32, 63.25, 30, 12.5)   # pylon, two cars, cart shelter, x 17..47 z 57..69.5
    k.obstacle(65.5, 63.25, 9, 12.5)  # last car and lamp, x 61..70


def at(x, z, yaw):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return lambda dx, y, dz: (x + dx * c + dz * s, y, z - dx * s + dz * c)


def box(k, name, x0, x1, y0, y1, z0, z1, color, mat='SmoothPlastic', **kw):
    return k.box(name, (x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), color=color, mat=mat, **kw)


def wall_face(k, side, plane):
    """f(name, u0, u1, y0, y1, out0, out1, color, mat, tilt=0): box on a wall; out = studs in front of the wall plane."""
    s = 1 if side in 'ES' else -1

    def f(name, u0, u1, y0, y1, o0, o1, color, mat='SmoothPlastic', tilt=0, **kw):
        c, o, u = (y0 + y1) / 2, plane + s * (o0 + o1) / 2, (u0 + u1) / 2
        if side in 'EW':
            return k.box(name, (o1 - o0, y1 - y0, u1 - u0), (o, c, u), (tilt, 0, 0), color, mat, **kw)
        return k.box(name, (u1 - u0, y1 - y0, o1 - o0), (u, c, o), (0, 0, tilt), color, mat, **kw)
    return f


def window(f, u, y, w, h, pane='window', mat='Glass', boards=()):
    """Framed window, centre u, bottom y."""
    f('WindowFrame', u - w / 2 - .35, u + w / 2 + .35, y - .1, y + h + .2, -.1, .16, TRIM)
    f('WindowPane', u - w / 2, u + w / 2, y, y + h, 0, .24, pane, mat, shadow=False)
    f('WindowMullion', u - .12, u + .12, y, y + h, .1, .34, TRIM, shadow=False)
    f('WindowSill', u - w / 2 - .6, u + w / 2 + .6, y - .5, y - .05, -.1, .6, 'concrete', 'Concrete')
    f('WindowLintel', u - w / 2 - .6, u + w / 2 + .6, y + h + .15, y + h + .8, -.1, .42, 'brick', 'Brick')
    for yy, t in boards:
        f('Board', u - w / 2 - .5, u + w / 2 + .5, y + yy, y + yy + .85, .36, .58, 'wood' if t > 0 else '#8d6c47', 'WoodPlanks', t)


def window3(f, u, y, w, h, lit=False):
    f('WindowFrame', u - w / 2 - .4, u + w / 2 + .4, y - .5, y + h + .4, -.1, .3, TRIM)
    for a in (-1, 1):
        c = u + a * (w / 4 + .06)
        f('WindowPane', c - w / 4 + .06, c + w / 4 - .06, y, y + h, 0, .38, '#e0ad5e' if lit else 'window', 'SmoothPlastic' if lit else 'Glass', shadow=False)


def damage(f, u, y, s=1.0):
    """Plaster gone, bricks showing, with a crack above."""
    f('BareBrick', u - 1.5 * s, u + 1.2 * s, y, y + 1.7 * s, -.1, .07, 'brick', 'Brick', 7, shadow=False)
    f('BareBrick', u - .7 * s, u + 1.9 * s, y + .9 * s, y + 2.5 * s, -.1, .1, '#96584a', 'Brick', -11, shadow=False)
    f('Crack', u + .7 * s, u + .82 * s, y + 2.2 * s, y + 4.6 * s, -.1, .05, '#5c5444', tilt=-18, shadow=False)


def pipe(k, x, z, y1):
    k.cyl('DownPipe', .26, y1 - .4, (x, y1 / 2 + .2, z), color='metal_dark', mat='Metal')


def car(k, x, z, yaw, color, flat=False, hood=False, pitch=0):
    """Hatchback, nose to local -Z, 11.4 x 5.4 x 4.7."""
    p, r, y = at(x, z, yaw), (pitch, yaw, 0), (-.35 if flat else 0)
    b = lambda n, s, o, c, m='SmoothPlastic', rr=r, a=0: k.box(n, s, p(o[0], o[1] + y - o[2] * math.sin(math.radians(pitch)), o[2]), rr, c, m, a)
    b('CarBody', (5.2, 1.6, 11), (0, 1.75, 0), color)
    b('CarGlass', (4.5, 1.35, 4.5), (0, 3.2, 1.6), 'window', 'Glass')
    k.wedge('CarWindshield', (4.4, 1.35, 1.8), p(0, 3.2 + y + 1.5 * math.sin(math.radians(pitch)), -1.5), r, 'window', 'Glass')
    b('CarRoof', (4.7, .3, 4.6), (0, 4, 1.3), color)
    b('CarBumper', (5.4, .6, 11.6), (0, 1.2, 0), 'metal_dark')
    b('CarLamps', (4.6, .4, .12), (0, 2.05, -5.55), 'paint')
    b('CarLamps', (4.6, .4, .12), (0, 2.05, 5.55), 'red')
    for dz in (-3.5, 3.5):
        k.cyl('CarWheels', 1.0, 5.7, p(0, 1.0 + y * .6, dz), 'x', (0, yaw, 0), 'black')
        k.cyl('CarHubs', .5, 5.8, p(0, 1.0 + y * .6, dz), 'x', (0, yaw, 0), 'metal', shadow=False)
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
    for x in (30, 54, 61):   # faded bays
        k.box('BayLine', (.4, .06, 11), (x, .17, 63), color=R.choice(('paint', '#8f8d84')), **f)
    for i in (0, 1, 2, 4):
        k.box('Crossing', (1.3, .06, 7.5 - (i % 3)), (43.2 + i * 2.1, .17, 50.5), color='#aaa798', **f)
    k.box('FireLane', (15, .06, .5), (34, .17, 46.6), color='#a88d35', **f)


def shell(k, R):
    M = 'Concrete'
    # north wall z 18..19, broken towards the west corner
    box(k, 'Wall', 36, 68, 0, 12, 18, 19, WALL, M)
    for x, w, h in ((34.5, 3, 9.2), (31.5, 3, 5.6), (28.5, 3, 3)):
        k.box('BrokenWall', (w, h, 1), (x, h / 2, 18.5), color=WALL, mat=M)
        k.box('BrokenWallCore', (w * .7, .7, .7), (x - .2, h + .3, 18.5), (0, 0, 9), 'brick', 'Brick')
    # west wall x 26..27, hole where the car went in (z 25..32)
    box(k, 'Wall', 26, 27, 0, 12, 33, 41, WALL, M)
    for z, d, h in ((32.4, 1.2, 8.2), (24, 2, 1.8), (21.5, 3, 4.4), (18.9, 1.8, 6)):
        k.box('BrokenWall', (1, h, d), (26.5, h / 2, z), color=WALL, mat=M)
        if d > 2:
            k.box('BrokenWallCore', (.7, .7, d * .7), (26.5, h + .3, z), (8, 0, 0), 'brick', 'Brick')
    box(k, 'Wall', 67, 68, 0, 12, 19, 41, WALL, M)
    # roof slab round the collapsed corner (x 26..36, z 18..30)
    box(k, 'Roof', 26.2, 67.8, 12, 13, 30, 41.6, '#66625c', M)
    box(k, 'Roof', 36, 67.8, 12, 13, 18.2, 30, '#66625c', M)
    # cornice and parapet, one step out, with a cap
    for x0, x1, z0, z1 in ((36.5, 68.4, 17.6, 18.6), (67.4, 68.4, 18.6, 41.4), (25.6, 26.6, 31, 41.4)):
        box(k, 'Cornice', x0, x1, 11.7, 12.5, z0, z1, TRIM, M)
        w = x1 - x0 < z1 - z0
        box(k, 'Parapet', x0 + (.25 if w else 0), x1 - (.25 if w else .3), 12.5, 14.1, z0 + (0 if w else .25), z1 - (0 if w else .1), WALL, M)
        box(k, 'ParapetCap', x0, x1 + .05, 14.1, 14.5, z0 - .05, z1, TRIM, M)
    # torn edge of the collapsed corner
    for x, z, a, b, r in ((35.3, 21, 2.6, 4, 14), (35.4, 27, 3, 4, -8), (30.6, 29.6, 5, 2, 9)):
        k.box('RoofEdge', (a, .7, b), (x, 12.45, z), (0, r, 0), 'concrete_dark', M)
    for i, (z, L) in enumerate(((21.3, 6), (25.6, 8.5))):
        k.box('RoofBeam', (L, .6, .5), (36 - L / 2, 11.2 - i * .4, z), (0, 0, 5 + 5 * i), 'rust', 'CorrodedMetal')
    k.box('FallenSlab', (8, .8, 7), (31.8, 5.6, 22.4), (12, 8, 38), '#66625c', M)


def storey(k, R):
    """Offices above the shop, x 50..67 z 19..32, and a water tank: the silhouette from afar."""
    y, h = 13, 8.6
    box(k, 'Office', 50, 67, y, y + h, 19, 32, 'brick', 'Brick')
    box(k, 'OfficeCornice', 49.5, 67.5, y + h, y + h + .7, 18.5, 32.5, TRIM, 'Concrete')
    box(k, 'OfficeParapet', 49.85, 67.15, y + h + .7, y + h + 1.7, 18.85, 32.15, 'brick_dark', 'Brick')
    for side, plane, us, lit in (('E', 67, (22.2, 28.8), 1), ('N', 19, (54.4, 62.6), 5), ('S', 32, (63.4,), 0)):
        f = wall_face(k, side, plane)
        for i, u in enumerate(us):
            window3(f, u, y + 2.7, 3.4, 3.7, i == lit)
    # water tank on legs
    for x in (53, 57.4):
        for z in (22, 26.4):
            k.cyl('TankLeg', .25, 6, (x, 26, z), color='metal_dark', mat='Metal')
    box(k, 'TankDeck', 51.9, 58.5, 28.6, 29.1, 20.9, 27.5, 'wood_dark', 'WoodPlanks')
    k.cyl('WaterTank', 3, 6, (55.2, 32.1, 24.2), color='wood', mat='WoodPlanks')
    for yy in (32,):
        k.cyl('TankHoop', 3.12, .3, (55.2, yy, 24.2), color='metal_dark', mat='Metal')
    for i, r in enumerate((3.4, 1.9)):
        k.cyl('TankLid', r, .7, (55.2, 35.4 + i * .65, 24.2), color='rust', mat='CorrodedMetal')


def front(k, R):
    f = wall_face(k, 'S', 42)
    f('FrontWall', 25.9, 68.1, 9, 14.1, -1, 0, WALL, 'Concrete')
    f('FrontCornice', 25.6, 68.4, 12.6, 13.4, -1, .4, TRIM, 'Concrete')
    f('FrontCap', 25.55, 68.45, 14.1, 14.6, -1.2, .35, TRIM, 'Concrete')
    # raised gable that carries the sign
    f('Gable', 33.5, 60.5, 10.4, 17.6, -1.3, .5, 'brick', 'Brick')
    f('GableCap', 33.1, 60.9, 17.6, 18.3, -1.6, .8, TRIM, 'Concrete')
    f('GableTop', 40, 54, 18.3, 20.2, -1.2, .4, 'brick', 'Brick')
    f('GableTopCap', 39.6, 54.4, 20.2, 20.8, -1.5, .7, TRIM, 'Concrete')
    k.cyl('GableClock', .85, .4, (47, 19.2, 42.45), 'z', color='white')
    f('MarketSignFrame', 34.7, 59.3, 11.5, 16.7, .4, .72, 'metal_dark', 'Metal', 1.5)
    k.sign('MarketSign', (23.6, 4.2, .4), (47, 14.1, 42.8), 'MARKET', 'Back', (0, 0, 1.5), 'red', 'white', light=('neon_red', 16, 1))
    # piers and four shop windows with shelves behind
    for x in (26.7, 33.5, 40.5, 53.5, 60.5, 67.3):
        f('FrontPier', x - .75, x + .75, 0, 9, -1.1, .25, 'brick', 'Brick')
    goods = ('red', 'yellow', 'blue', 'green', 'orange', 'white')
    for i, (a, b) in enumerate(((27.5, 32.75), (34.25, 39.75), (54.25, 59.75), (61.25, 66.5))):
        c = (a + b) / 2
        f('WindowBase', a, b, .1, 1.5, -.9, -.05, 'brick_dark', 'Brick')
        f('ShopMullion', c - .13, c + .13, 1.8, 9, -.65, -.25, 'metal_dark', 'Metal')
        if i == 1:
            f('ShopPane', a, b, 1.5, 9, -.9, -.7, 'window', 'Glass')
        else:            # shelf unit in the window
            f('ShelfBack', a, b, 1.5, 7.4, -3.1, -2.9, '#c9bfa4')
            for j, y in enumerate((1.9, 4.6)):
                f('Shelf', a, b, y - .15, y + .1, -2.9, -1.3, 'metal', 'Metal')
                w, g = R.uniform(1.5, 2.6), (i + j * 2) % 6
                f('Goods', a + .2, a + .2 + w, y + .1, y + R.uniform(1.4, 2.2), -2.7, -1.5, goods[g], shadow=False)
                f('Goods', a + w + .7, a + w + R.uniform(1.6, 2.4), y + .1, y + R.uniform(.9, 1.6), -2.6, -1.6, goods[g - 2], shadow=False)
        if i == 1:
            for y, r in ((2.6, 4), (5, -6)):
                f('Board', a - .5, b + .5, y, y + 1, .28, .5, R.choice(('wood', '#8d6c47')), 'WoodPlanks', r)
        else:            # glass left in the frame
            k.wedge('Shard', (.12, 2.8 + i % 2, 2), (a + 1, 3.2, 41.55), (0, 270, 0), **GLASS)
    # doors: frame, one leaf off its rail
    f('DoorHeader', 41.2, 52.8, 7.8, 9, -.8, .15, 'metal_dark', 'Metal')
    k.sign('DoorSign', (4.4, .8, .15), (47, 8.4, 42.25), 'WELCOME', 'Back', color='metal_dark', text_color='window_lit')
    for x in (41.5, 44.6, 52.5):
        f('DoorPost', x - .2, x + .2, .3, 7.8, -.7, -.2, 'metal', 'Metal')
    f('DoorLeaf', 41.7, 44.4, .5, 7.7, -.5, -.35, GLASS['color'], 'Glass', alpha=.45)
    f('DoorBar', 41.7, 44.4, 3.6, 3.95, -.55, -.2, 'red')
    k.box('DoorLeaf', (2.8, 7.2, .2), (51, 3.7, 40.9), (-12, 0, -7), **GLASS)
    # short striped awnings, clear of the camera
    for x0, x1 in ((26, 33.4), (33.8, 40.4), (53.6, 60.4), (60.8, 68)):
        k.box('Awning', (x1 - x0, .2, 1.9), ((x0 + x1) / 2, 9.6, 42.85), (32, 0, 0), 'white', 'Fabric')
        for i in (1, 3):
            w = (x1 - x0) / 5
            k.box('AwningStripe', (w, .2, 2), (x0 + w * (i + .5), 9.66, 42.87), (32, 0, 0), 'red', 'Fabric')
    # loot dropped at the doors
    for x, zz, s, c in ((40.9, 43.4, 1.1, 'wood'), (53.2, 43.5, 1.2, '#a08058')):
        k.box('Carton', (s * 1.3, s, s), (x, .15 + s / 2, zz), (0, x * 31 % 90, 0), c)


def inside(k, R):
    box(k, 'ShopFloor', 27, 67, .05, .35, 19, 41, '#8d877a', 'Concrete')
    # cold shelves on the back wall, straight behind the doors
    box(k, 'Cooler', 40, 55, .35, 8, 19.1, 20.6, 'metal_dark', 'Metal')
    box(k, 'CoolerLight', 40.4, 54.6, 7.1, 7.5, 20.5, 20.8, '#bfe6ff', 'Neon', light=('#bfe6ff', 18, 1.4))
    for i, (y, x, w) in enumerate(((1.6, 40.8, 6), (1.6, 48.2, 5), (4.2, 42, 4.4), (4.2, 48, 6))):
        if i % 2 == 0:
            box(k, 'CoolerShelf', 40.3, 54.7, y - .2, y, 20.5, 21.2, 'metal', 'Metal')
        box(k, 'Goods', x, x + w, y, y + 1.3 + i % 2 * .4, 20.62, 21.1, ('blue', 'orange', 'white', 'green')[i], shadow=False)
    for x in (42.4, 51.6):
        box(k, 'ShelfRow', x - .8, x + .8, .35, 5.6, 23.5, 34, '#8f9494', 'Metal')
        box(k, 'GoodsRow', x - 1, x + 1, 3.2, 4.6, 25, 33, 'orange' if x < 45 else 'yellow')
    k.box('ShelfFallen', (1.8, 4.6, 8), (33, 2, 28), (0, 14, 62), '#8f9494', 'Metal')
    k.box('GoodsFallen', (2, 1, 7), (33.4, 2.7, 28), (0, 14, 62), 'red')
    box(k, 'Checkout', 45.4, 47.4, .35, 3.2, 33.6, 38.4, 'green')
    k.box('ShopLamp', (6, .3, .8), (47, 10.6, 30), (0, 0, 9), 'window_lit', 'Neon', light=('window_lit', 26, 1.8))


def north(k, R):
    """Delivery side towards the main road, z 16..18."""
    f = wall_face(k, 'N', 18)
    f('Plinth', 36, 68.3, .1, 1.7, -.1, .35, 'brick_dark', 'Brick')
    f('Stripe', 36.4, 68, 9.6, 10.9, -.1, .14, 'red')
    for x in (37.2, 45.6, 55.4, 67.5):
        f('Pilaster', x - .7, x + .7, 1.7, 11.7, -.1, .3, 'brick', 'Brick')
    window(f, 41.4, 4.2, 4, 3.2, boards=((1.1, -7),))
    # loading door with frame, hazard edge and lamp
    f('DockFrame', 56.6, 65.8, .1, 8.6, -.1, .5, 'concrete', 'Concrete')
    f('Shutter', 57.4, 65, .3, 7.8, .4, .62, 'metal', 'Metal')
    for y in (1.8, 4.8, 6.4):
        f('ShutterRib', 57.4, 65, y, y + .22, .5, .78, 'metal_dark', 'Metal', shadow=False)
    f('DockEdge', 56.5, 65.9, .1, .7, .3, 1.1, 'hazard', 'Concrete')
    f('ShutterBoard', 57, 65.4, 3.5, 4.4, .8, 1, 'wood', 'WoodPlanks', 13)
    k.sign('KeepOut', (5, 1.8, .2), (61.2, 6.2, 17.05), 'KEEP OUT', 'Front', (0, 0, -4), 'yellow', 'black')
    # staff door with step, canopy and lamp
    f('DoorFrame', 46.9, 50.9, .1, 7.7, -.1, .4, TRIM)
    f('StaffDoor', 47.4, 50.4, .3, 7.2, .3, .52, 'green', 'Metal')
    f('DoorWindow', 48.2, 49.6, 4.6, 6.2, .4, .6, 'window', 'Glass', shadow=False)
    f('DoorStep', 46.6, 51.2, .1, .5, .3, 1.7, 'concrete', 'Concrete')
    f('DoorCanopy', 46.4, 51.4, 8, 8.4, -.1, 1.6, 'metal_dark', 'Metal')
    # posters, bare bricks, pipe, meter
    k.sign('Missing', (1.7, 2.2, .1), (52.6, 5.4, 17.92), 'MISSING', 'Front', (0, 0, 5), 'paint', 'black')
    k.sign('Poster', (1.7, 2.4, .1), (54, 4.7, 17.9), 'SAFE\nZONE\n>>', 'Front', (0, 0, -4), 'orange', 'black')
    pipe(k, 66.4, 17.5, 11.7)
    # dumpster, sacks, pallets
    box(k, 'Dumpster', 38.6, 44, .4, 3, 16.1, 17.6, 'green', 'Metal')
    k.box('DumpsterLid', (5.6, .2, 1.6), (41.3, 3.75, 17), (-22, 0, 0), 'black')
    k.box('Pallets', (3, 1.4, 1.4), (33.6, .85, 17.1), (0, 4, 0), 'wood', 'WoodPlanks')


def east(k, R):
    """Side street, x 68..70."""
    f = wall_face(k, 'E', 68)
    f('Plinth', 18, 41, .1, 1.7, -.1, .35, 'brick_dark', 'Brick')
    f('Stripe', 18, 41, 9.6, 10.9, -.1, .14, 'red')
    for z in (18.6, 26.2, 33.8, 41.2):
        f('Pilaster', z - .7, z + .7, 1.7, 11.7, -.1, .3, 'brick', 'Brick')
    window(f, 22.4, 3.6, 4, 4, boards=((1.4, 8),))
    # painted advert between the windows
    f('AdvertFrame', 27.1, 32.9, 3, 8.8, -.1, .24, 'metal_dark', 'Metal')
    k.sign('Advert', (.2, 5, 5), (68.3, 5.9, 30), 'OPEN\n24/7', 'Right', color='#2f5d6b', text_color='yellow')
    # vending machine, bench, planter with a climbing plant
    f('Vending', 35.6, 38.4, .15, 6.4, .5, 1.9, 'blue')
    f('VendingGlass', 35.9, 37.5, 1.8, 5, 1.8, 1.98, '#d9a44e', 'Neon', shadow=False, light=('window_lit', 14, 1))
    k.sign('VendingSign', (.2, .9, 2.4), (69.9, 5.7, 37), 'DRINKS', 'Right', color='red')
    k.sign('Poster', (.1, 2.6, 2), (68.1, 6, 39.4), 'STAY\nAWAY', 'Right', (4, 0, 0), 'orange', 'black')
    f('Bench', 27.4, 32.6, 1.3, 1.6, .6, 1.9, 'wood', 'WoodPlanks')
    f('BenchLegs', 28, 32, .1, 1.3, .8, 1.6, 'metal_dark', 'Metal')
    f('Planter', 19.4, 25.4, .1, 1.4, .5, 1.9, 'concrete', 'Concrete')
    for z, y, w, h in ((20.4, 1.9, 1.7, 1.5), (22.3, 1.7, 1.5, 1), (24.3, 2, 1.8, 1.7)):
        k.box('Bush', (1.4, h, w), (69.1, y, z), (6, 8, 0), R.choice(('ivy', '#4c6b35')), 'LeafyGrass')
    for z, y, w, h in ((25.6, 3.8, 1.3, 3.4), (26.3, 6.6, 1.1, 3), (25.7, 8.8, 2.2, 1.7)):
        f('Ivy', z - w / 2, z + w / 2, y - h / 2, y + h / 2, .1, .55, R.choice(('ivy', '#4c6b35')), 'LeafyGrass')
    pipe(k, 68.6, 33.8, 11.7)


def west(k, R):
    f = wall_face(k, 'W', 26)
    f('Plinth', 33, 41, .1, 1.7, -.1, .35, 'brick_dark', 'Brick')
    f('Stripe', 33, 41, 9.6, 10.9, -.1, .14, 'red')
    f('Pilaster', 40.2, 41.6, 1.7, 11.7, -.1, .3, 'brick', 'Brick')
    f('SaleFrame', 33.7, 39.8, 4.9, 8.7, -.1, .2, 'metal_dark', 'Metal', 3)
    k.sign('WallSale', (.2, 3.2, 5.5), (25.75, 6.8, 36.75), 'SALE', 'Left', (3, 0, 0), 'yellow', 'red')
    damage(f, 35, 1.9, .9)
    k.sign('Poster', (.1, 2, 1.6), (25.9, 3.3, 38.6), 'STAY\nINSIDE', 'Left', (-4, 0, 0), 'paint', 'black')
    # crashed car in the hole, with rubble
    car(k, 24, 28.5, -90, 'yellow', hood=True)
    for i in range(5):
        s = R.uniform(.8, 1.9)
        k.box('Rubble', (s * 1.4, s, s), (R.uniform(27.5, 34), .3 + s / 2, R.uniform(20, 31)), (R.uniform(-20, 20), R.uniform(0, 90), R.uniform(-20, 20)),
              R.choice((WALL, 'concrete_dark', 'brick')), 'Concrete')
    for x, z, s in ((23.6, 24.2, .8), (24.8, 33.4, .9)):
        k.box('Rubble', (s * 1.4, s, s), (x, .15 + s / 2, z), (0, x * 40 % 90, 8), WALL, 'Concrete')


def car_park(k, R):
    # pylon sign in an overgrown planter, x 17..21.5
    k.box('Planter', (4.4, 1.3, 12), (19.3, .75, 63.2), color='concrete', mat='Concrete')
    k.box('PlanterSoil', (3.6, .3, 11.2), (19.3, 1.4, 63.2), color='grass', mat='Grass')
    for x, z, s in ((19, 58.8, 2.4), (18.6, 67.2, 2.6), (20.1, 65.4, 1.8)):
        k.box('Bush', (s, s * .9, s), (x, 1.5 + s * .4, z), (0, x * 53 % 90, 6), 'ivy' if s > 2 else 'grass', 'LeafyGrass')
    k.box('PylonPost', (.8, 17, .8), (17.9, 8.6, 62.6), color='metal_dark', mat='Metal')
    k.box('PylonPost', (.8, 17, .8), (20.6, 8.6, 62.6), color='metal_dark', mat='Metal')
    k.sign('PylonSign', (6.4, 4.4, .8), (19.3, 17.4, 63.5), 'FRESH\nFOOD', 'Back', (0, 0, -3), 'green', 'white')
    k.box('PylonBoard', (5.4, 1.8, .7), (19.3, 13.7, 63.45), (0, 0, -12), 'yellow')
    # cars
    car(k, 26.2, 63, 4, 'blue', flat=True)
    car(k, 34, 63.4, 176, 'red')
    car(k, 65, 63.2, -9, 'white', hood=True)
    # cart shelter x 38.5..46.5
    for x in (39, 46):
        for z in (58.4, 67.6):
            k.box('ShelterPost', (.4, 6.4, .4), (x, 3.3, z), color='metal_dark', mat='Metal')
    k.box('ShelterRail', (.3, .4, 9.2), (39, 2.6, 63), color='orange')
    k.box('ShelterRail', (.3, .4, 9.2), (46, 2.6, 63), color='orange')
    for z in (59.6, 62.8):
        k.box('ShelterRoof', (8.6, .25, 3), (42.5, 6.7, z), (0, 0, 5), '#9fc3c4', 'Glass', .35)
        k.box('ShelterRib', (8.8, .35, .35), (42.5, 6.6, z + 1.65), (0, 0, 5), 'orange', 'Metal')
    k.box('ShelterRoofFallen', (7.4, .25, 3), (43.4, 3.6, 66.2), (0, 0, 38), '#9fc3c4', 'Glass', .35)
    for z in (59.6, 61.6):
        cart(k, 41, z, 0)
    cart(k, 44.2, 60.6, 12)
    # lamps
    lamp(k, 69, 68, -1, light=('window_lit', 24, 1.4))
    # a cone on the open bays
    k.cyl('Cone', .4, 1.2, (55.4, .6, 61), rot=(0, 0, 90), color='orange')
