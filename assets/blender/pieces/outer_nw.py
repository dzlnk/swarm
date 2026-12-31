"""Outer north-west lots: brick iron works, warehouse with docks and containers, fuel depot."""
import math
import random


def build(k):
    R = random.Random(41)

    def bx(n, x0, x1, y0, y1, z0, z1, color='concrete', mat='SmoothPlastic', **o):
        """Box from its extents."""
        return k.box(n, (x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), color=color, mat=mat, **o)

    def flat(n, x, z, w, d, yaw, top, color, mat='SmoothPlastic', h=.05):
        k.box(n, (w, h, d), (x, top - h / 2, z), (0, yaw, 0), color, mat, shadow=False)

    def on_slope(n, eave, ridge, t, z, l, w, th, color, mat='SmoothPlastic', lift=0, twist=0, **o):
        """Slab lying on a roof plane that runs in X from eave (x, y) to ridge (x, y); t = 0..1 up the slope."""
        (x0, y0), (x1, y1) = eave, ridge
        a = math.atan((y1 - y0) / (x1 - x0)); h = th / 2 + lift
        k.box(n, (l, th, w), (x0 + (x1 - x0) * t - math.sin(a) * h, y0 + (y1 - y0) * t + math.cos(a) * h, z),
              (0, twist, math.degrees(a)), color, mat, **o)

    def rubble(n, x0, x1, z0, z1, y, count, colors, s=(.8, 2)):
        for _ in range(count):
            w = R.uniform(*s)
            k.box(n, (w, w * .55, w * .8), (R.uniform(x0, x1), y + w * .2, R.uniform(z0, z1)),
                  (R.uniform(-20, 20), R.uniform(0, 90), R.uniform(-20, 20)), R.choice(colors), 'Concrete')

    def tufts(spots, base=.15):
        for x, z in spots:
            s = R.uniform(1.2, 2.4)
            k.box('Weeds', (s, .5, s * .8), (x, base + .2, z), (0, R.uniform(0, 90), 0), R.choice(['grass', 'grass_dry', 'ivy']), 'Grass', shadow=False)

    factory(k, bx, flat, on_slope, rubble, tufts)
    warehouse(k, R, bx, flat, on_slope, rubble, tufts)
    depot(k, R, bx, flat, rubble, tufts)


def factory(k, bx, flat, on_slope, rubble, tufts):
    # lot x -74..-12, z -130..-94; hall x -70..-34, z -126..-102, south-west corner collapsed
    bx('FactoryYard', -69.9, -16, -.1, .15, -125.9, -98, 'concrete_dark', 'Concrete')
    bx('FactoryHall', -61, -34, 0, 12, -126, -102, 'brick', 'Brick')
    bx('FactoryHallWest', -70, -61, 0, 12, -126, -111, 'brick', 'Brick')
    bx('FactoryPlinth', -61.2, -33.8, 0, 1.6, -126.3, -101.6, 'brick_dark', 'Brick')
    bx('FactoryPlinth', -70.2, -61.2, 0, 1.6, -126.3, -110.8, 'brick_dark', 'Brick')
    k.obstacle(-52, -114, 36, 24)

    # sawtooth roof: tall glazed faces look east
    for i in range(4):
        x0 = -70 + 9 * i; x1 = x0 + 9
        z0, z1 = -126.5, (-111 if i == 0 else -101.5)
        e, r = (x0, 12), (x1, 17); zc = (z0 + z1) / 2; w = z1 - z0
        k.wedge('SawtoothRoof', (w, 5, 9), ((x0 + x1) / 2, 14.5, zc), (0, 90, 0), ['#55504b', '#4a4744', '#57504a', '#4a4744'][i], 'CorrodedMetal')
        bx('SawtoothGlass', x1, x1 + .25, 13, 16.4, z0 + .8, z1 - .8, 'window', 'Glass')
        for j in (1, 2):
            z = z0 + w * j / 3
            bx('GlassBar', x1 + .1, x1 + .4, 12.8, 16.5, z - .2, z + .2, 'metal_dark', 'Metal', shadow=False)
        on_slope('RidgeCap', e, r, .96, zc, 1, w + .3, .35, 'rust', 'CorrodedMetal')
        for j in range(3):
            on_slope('RoofSeam', e, r, .47, z0 + w * (j + .5) / 3, 8.6, .3, .2, 'metal_dark', 'Metal', shadow=False)
    # panes: one lit, some boarded
    bx('LitPane', -42.9, -42.6, 13.2, 16.2, -113.4, -108.4, 'window_lit', 'Neon', light=('window_lit', 16, 1.2))
    k.box('RoofBoard', (.2, 1, 6), (-33.55, 14.8, -121), (14, 0, 0), 'wood', 'WoodPlanks')
    k.box('RoofBoard', (.2, 1, 6), (-33.5, 14.6, -121), (-18, 0, 0), 'wood_dark', 'WoodPlanks')
    # roof damage and patches
    e3, r3 = (-52, 12), (-43, 17)
    on_slope('RoofHole', e3, r3, .42, -106.3, 5, 5.6, .1, 'black', lift=.24)
    for z in (-108, -106, -104.4):
        on_slope('RoofRafter', e3, r3, .42, z, 5.4, .35, .3, 'rust', 'CorrodedMetal', lift=.34)
    on_slope('RoofSheet', e3, r3, .15, -103.6, 3, 3.6, .15, 'metal', 'CorrodedMetal', lift=.5, twist=24)
    on_slope('RoofTarp', (-61, 12), (-52, 17), .5, -119.5, 6, 7, .15, 'blue', 'Fabric', lift=.22, twist=4)
    on_slope('RoofPatch', (-43, 12), (-34, 17), .4, -118, 4, 4.4, .15, 'rust', 'CorrodedMetal', lift=.22, twist=-6)
    on_slope('RoofIvy', (-43, 12), (-34, 17), .3, -104, 5, 4.6, .3, 'ivy', 'LeafyGrass', lift=.1)
    on_slope('RoofIvy', (-70, 12), (-61, 17), .3, -123.6, 5, 5, .3, 'ivy', 'LeafyGrass', lift=.1)
    for x, z in ((-57, -108), (-48, -122)):
        k.cyl('RoofVent', .9, 2.4, (x, 15.2, z), color='metal', mat='Metal')
        k.cyl('RoofVentCap', 1.3, .4, (x, 16.6, z), color='rust', mat='CorrodedMetal')

    # collapsed corner x -70..-61, z -111..-102
    bx('RuinFloor', -70, -61, 0, .5, -111, -102, '#4d4a46', 'Concrete')
    bx('RuinDark', -69, -61.4, .5, 10.5, -111, -110.65, 'black')
    for x0, x1, h, z0, z1 in ((-70, -69, 8.5, -111, -108), (-70, -69, 5.5, -108, -105), (-70, -69, 3, -105, -102),
                              (-69, -66.5, 2.2, -103, -102), (-63.5, -61, 6.5, -103, -102)):
        bx('RuinWall', x0, x1, 0, h, z0, z1, 'brick', 'Brick')
    k.box('FallenBeam', (.7, .7, 10.5), (-65.5, 5.4, -106.5), (38, 12, 0), 'rust', 'CorrodedMetal')
    k.box('FallenBeam', (.7, .7, 9), (-63.3, 4.4, -107), (30, -20, 0), 'rust', 'CorrodedMetal')
    k.box('FallenRoof', (6, .3, 6), (-65.5, 2.4, -107.6), (22, 14, 6), 'roof', 'CorrodedMetal')
    rubble('Rubble', -68, -62, -108, -103, .7, 7, ['brick', 'brick_dark', 'concrete'], (1.2, 2.4))
    rubble('Rubble', -69, -62, -101, -99, .2, 4, ['brick', 'brick_dark'], (.7, 1.4))

    # south front: pilasters, windows, gate
    for x in (-60.6, -52, -43, -34.4):
        bx('Pilaster', x - .6, x + .6, 0, 12.4, -102, -101.3, 'brick_dark', 'Brick')
    for c in (-56.5, -38.7):
        bx('Window', c - 2.9, c + 2.9, 3.6, 9.6, -102, -101.75, 'window', 'Glass')
        bx('WindowBar', c - 2.9, c + 2.9, 6.5, 6.9, -101.75, -101.55, 'metal_dark', shadow=False)
        bx('WindowSill', c - 3.2, c + 3.2, 3.1, 3.6, -102, -101.3, 'concrete', 'Concrete')
    for y, a in ((5, 8), (7.8, -11)):
        k.box('Boards', (6.6, 1, .2), (-56.5, y, -101.45), (0, 0, a), 'wood', 'WoodPlanks')
    bx('GateFrame', -51.2, -43.8, 0, 8.8, -102, -101.6, 'concrete', 'Concrete')
    bx('GateDark', -50.4, -44.6, 0, 8, -101.7, -101.5, 'black')
    bx('GateShutter', -50.4, -44.6, 3.6, 8, -101.6, -101.3, 'metal', 'CorrodedMetal')
    k.box('GateAwning', (8, .3, 3), (-47.5, 9.4, -100.2), (16, 0, 0), 'red', 'CorrodedMetal')
    k.sign('FactorySign', (13, 2.2, .4), (-47.5, 11.4, -101.2), 'IRON WORKS', 'Back', (0, 0, -2.5), 'black', 'orange')
    # north side
    for c in (-58.5, -41.5):
        bx('Window', c - 6.4, c + 6.4, 3.6, 9.6, -126.25, -126, 'window', 'Glass')
        bx('WindowBar', c - 6.4, c + 6.4, 6.5, 6.9, -126.4, -126.2, 'metal_dark', shadow=False)
    k.box('Boards', (6.6, 1, .2), (-47.5, 7.8, -126.5), (0, 0, 9), 'wood', 'WoodPlanks')
    bx('WallIvy', -70.4, -67.2, 0, 11, -126.45, -122, 'ivy', 'LeafyGrass')
    bx('WallIvy', -67.2, -65.6, 0, 6.5, -126.6, -126, '#4a6632', 'LeafyGrass')
    bx('WallIvy', -35.6, -33.6, 0, 12.6, -102.4, -101.1, 'ivy', 'LeafyGrass')
    bx('WallIvy', -34, -33.5, 0, 7.5, -106.5, -102.4, '#4a6632', 'LeafyGrass')
    # skip and crates by the wall
    k.obstacle(-56.5, -100, 9, 4)
    bx('Skip', -60.8, -54.6, .3, 3.2, -101.2, -98.2, 'green', 'CorrodedMetal')
    bx('SkipLoad', -60.3, -55.1, 3, 3.5, -100.8, -98.6, 'dirt', 'Ground')
    k.box('SkipPlank', (.8, .3, 5), (-58, 3.9, -99.6), (-14, 35, 0), 'wood', 'Wood')
    k.box('Crate', (2.2, 2.2, 2.2), (-53.3, 1.25, -99.6), (0, 8, 0), 'wood', 'WoodPlanks')

    # boiler house and chimneys
    bx('BoilerHouse', -34, -26, 0, 9, -126, -111, 'brick_dark', 'Brick')
    bx('BoilerRoof', -34, -26.5, 9, 9.25, -125.5, -111.5, 'roof', 'Concrete')
    bx('BoilerParapet', -26.6, -25.7, 8.6, 10, -126.3, -110.7, 'concrete_dark', 'Concrete')
    bx('BoilerParapet', -34, -26.6, 8.6, 10, -111.6, -110.7, 'concrete_dark', 'Concrete')
    bx('BoilerParapet', -34, -26.6, 8.6, 10, -126.3, -125.4, 'concrete_dark', 'Concrete')
    k.obstacle(-30, -118.5, 8, 15)
    bx('BoilerWindow', -26, -25.75, 3.4, 6.6, -116.2, -112.4, 'window_lit', 'Neon')
    bx('BoilerDoor', -31.6, -28.4, 0, 6, -111, -110.75, 'rust', 'CorrodedMetal')
    for z, top in ((-122.6, 25.4), (-116.8, 21)):
        bx('ChimneyBase', -32.4, -27.6, 9, 11.2, z - 2.4, z + 2.4, 'brick_dark', 'Brick')
        k.cyl('ChimneyLow', 2, 7, (-30, 14.7, z), color='brick', mat='Brick')
        k.cyl('ChimneyTop', 1.65, top - 18.2, (-30, 9.1 + top / 2, z), color='brick', mat='Brick')
        k.cyl('ChimneyRing', 2.2, .5, (-30, 18.2, z), color='metal_dark', mat='Metal')
        k.cyl('ChimneyBand', 1.75, 1.4, (-30, top - 2, z), color='white', mat='Concrete')
        k.cyl('ChimneyMouth', 1.35, .1, (-30, top + .05, z), color='black', shadow=False)
        if top > 22:
            k.cyl('ChimneyLip', 1.95, .6, (-30, top - .35, z), color='brick_dark', mat='Brick')
    for a in (10, 95, 200):
        k.box('ChimneyBroken', (1.2, 1.5, .7), (-30 + 1.2 * math.sin(math.radians(a)), 21.3, -116.8 + 1.2 * math.cos(math.radians(a))), (0, a, 8), 'brick', 'Brick')
    k.box('ACUnit', (2.2, 1.6, 1.8), (-28.3, 10, -113), (0, 6, 0), 'metal', 'Metal')

    # coal bunker with rail spur and wagon
    k.obstacle(-22, -119, 8, 14)
    bx('BunkerWall', -26, -18, 0, 3.6, -126, -125.2, 'concrete', 'Concrete')
    bx('BunkerWall', -18.8, -18, 0, 3.6, -125.2, -118, 'concrete', 'Concrete')
    k.wedge('CoalHeap', (7.2, 3.4, 6.5), (-22.4, 1.8, -122), (0, 180, 0), 'black', 'Slate')
    k.box('CoalLump', (3.4, 2, 3), (-23, 2.6, -123.2), (20, 30, 10), 'asphalt_dark', 'Slate')
    for x in (-23.6, -20.4):
        bx('Rail', x - .15, x + .15, .3, .55, -118, -98.5, 'rust', 'CorrodedMetal', shadow=False)
    for i in range(5):
        bx('Sleeper', -24.8, -19.2, .1, .3, -111 + i * 2.6, -110.1 + i * 2.6, 'wood_dark', 'Wood', shadow=False)
    bx('Wagon', -24.6, -19.4, 1.4, 4, -117.6, -112.4, 'rust', 'CorrodedMetal')
    bx('WagonLoad', -24.1, -19.9, 3.9, 4.3, -117.1, -112.9, 'black', 'Slate')
    for z in (-116.4, -113.6):
        k.cyl('WagonAxle', .8, 4.6, (-22, 1.1, z), axis='x', color='metal_dark', mat='Metal')
    flat('OilStain', -30.5, -105, 5, 4, 20, .21, 'asphalt_dark')
    tufts([(-33, -109.8), (-17.4, -100), (-27.5, -100), (-43, -99.1), (-17.2, -114)])


def warehouse(k, R, bx, flat, on_slope, rubble, tufts):
    # lot x -130..-94, z -74..-12; hall x -126..-110, z -70..-34, docks on the east side
    bx('DepotYard', -125.9, -98, -.1, .15, -69.9, -16, 'asphalt', 'Asphalt')
    bx('WarehouseHall', -126, -110, 0, 10, -70, -34, 'plaster_blue', 'Concrete')
    bx('WarehouseStripe', -126.15, -109.85, 7.6, 8.8, -70.15, -33.85, 'orange')
    k.obstacle(-116.5, -52, 19, 36)
    W, E, top = (-126.6, 10), (-109.4, 10), (-118, 13.6)
    k.wedge('WarehouseRoof', (37.4, 3.6, 8.6), (-122.3, 11.8, -52), (0, 90, 0), '#8a8d8c', 'Metal')
    k.wedge('WarehouseRoof', (37.4, 3.6, 8.6), (-113.7, 11.8, -52), (0, -90, 0), '#808483', 'Metal')
    bx('RoofRidge', -118.7, -117.3, 13.1, 13.8, -71, -33, 'metal_dark', 'Metal')
    for i in range(5):
        for eave in (W, E):
            on_slope('RoofRib', eave, top, .47, -69 + i * 8.5, 8.6, .3, .2, 'metal_dark', 'Metal', shadow=False)
    for i in (0, 1, 3):
        on_slope('Skylight', E, top, .55, -64.75 + i * 8.5, 4.4, 2.6, .25, 'window', 'Glass')
    on_slope('SkylightLit', W, top, .55, -56.25, 4.4, 2.6, .25, 'window_lit', 'Neon')
    on_slope('Skylight', W, top, .55, -64.75, 4.4, 2.6, .25, 'window', 'Glass')
    on_slope('RoofRust', W, top, .4, -37.5, 5.5, 4, .1, 'rust', 'CorrodedMetal', lift=.04)
    on_slope('RoofRust', E, top, .25, -60.4, 4, 3.4, .1, 'rust', 'CorrodedMetal', lift=.04)
    # hole in the roof
    on_slope('RoofHole', E, top, .5, -47.8, 6.4, 6.6, .1, 'black', lift=.24)
    for z in (-49.8, -47.6, -45.6):
        on_slope('RoofRafter', E, top, .5, z, 6.6, .35, .3, 'rust', 'CorrodedMetal', lift=.3)
    on_slope('RoofSheet', E, top, .2, -44.6, 3.6, 3, .15, 'metal', 'CorrodedMetal', lift=.6, twist=28)
    on_slope('RoofTarp', W, top, .5, -46.7, 7, 6, .15, 'green', 'Fabric', lift=.24, twist=-5)
    for z in (-64, -50):
        k.cyl('RidgeVent', 1, 1.5, (-118, 14.4, z), color='metal', mat='Metal')
        k.cyl('RidgeVentCap', 1.4, .4, (-118, 15.3, z), color='rust', mat='CorrodedMetal')
    k.sign('RoofSign', (9, 3, .4), (-118, 16.2, -35.2), 'DEPOT 7', 'Back', (0, 0, 3), 'orange', 'white')
    for x in (-121, -115):
        bx('SignPost', x - .2, x + .2, 11.5, 15.5, -35.8, -35.4, 'metal_dark', 'Metal')
    # docks
    bx('DockPlatform', -110, -107, 0, 2.4, -70, -34, 'concrete', 'Concrete')
    bx('DockEdge', -107.2, -106.8, 1.7, 2.6, -70, -34, 'hazard')
    for i, z in enumerate((-66.5, -57, -47.5, -37.5)):
        bx('DockDoor', -110, -109.75, 2.4, 7.2, z - 2.6, z + 2.6, 'metal' if i != 1 else 'black', 'CorrodedMetal')
        k.box('DockAwning', (3.4, .3, 6.4), (-108.6, 7.9, z), (0, 0, -14), 'red' if i % 2 else 'metal_dark', 'CorrodedMetal')
    k.box('Boards', (.2, .9, 6), (-109.55, 4.6, -47.5), (12, 0, 0), 'wood', 'WoodPlanks')
    k.box('Boards', (.2, .9, 6), (-109.5, 4.8, -47.5), (-15, 0, 0), 'wood_dark', 'WoodPlanks')
    for z, c in ((-60.8, 'wood'), (-43, 'wood_dark')):
        k.box('DockCrate', (2, 2, 2), (-108.7, 3.4, z), (0, 14, 0), c, 'WoodPlanks')
    # west side windows and ivy
    bx('WindowStrip', -126.25, -126, 4.4, 6.6, -66, -40, 'window', 'Glass')
    for z in (-59.5, -53, -46.5):
        bx('WindowBar', -126.4, -126.2, 4.3, 6.7, z - .3, z + .3, 'metal_dark', shadow=False)
    bx('WallIvy', -126.55, -126, 0, 9.6, -37, -33.6, 'ivy', 'LeafyGrass')
    bx('WallIvy', -126.45, -126, 0, 5, -39.6, -37, '#4a6632', 'LeafyGrass')

    # two trailers backed onto the docks
    for z, c, col in ((-66.5, 'white', 'red'), (-37.5, 'blue', 'white')):
        k.obstacle(-102.5, z, 9, 7)
        bx('Trailer', -106.6, -98.4, 2.2, 8, z - 2.8, z + 2.8, c, 'Metal')
        bx('TrailerStripe', -106.4, -98.6, 4.6, 5.6, z - 2.9, z + 2.9, col)
        bx('TrailerChassis', -106, -98.6, 1.5, 2.2, z - 2, z + 2, 'metal_dark', 'Metal')
        for x in (-105, -102.8):
            k.cyl('TrailerWheels', 1, 5.4, (x, 1.05, z), axis='z', color='black')
        for x in (-102.5,):
            bx('TrailerRoofRib', x - .15, x + .15, 8, 8.2, z - 2.8, z + 2.8, 'metal_dark', 'Metal', shadow=False)

    # container stack against the south wall
    k.obstacle(-118, -29.5, 16, 9)

    def container(x, y, z, l, c, yaw=0):
        """Container along X, 4.2 wide, 4.4 high, with roof ribs and a door frame."""
        a = math.radians(yaw)
        k.box('Container', (l, 4.4, 4.2), (x, y + 2.2, z), (0, yaw, 0), c, 'CorrodedMetal')
        for t in (-.5, 0, .5):
            d = t * (l - .2)
            k.box('ContainerRib', (.4, 4.6, 4.4), (x + math.cos(a) * d, y + 2.2, z - math.sin(a) * d), (0, yaw, 0), c, 'Metal')
    container(-118, .15, -31.7, 15.4, 'red')
    container(-118, .15, -27.2, 15.4, 'green')
    container(-119.8, 4.8, -31, 11.6, 'orange', 3)
    container(-116.5, 4.8, -27.4, 11.6, 'blue', -5)
    flat('ContainerTarp', -121.5, -31.2, 5, 4.8, 3, 9.75, 'plaster', 'Fabric', h=.25)
    # yard south: bay lines, pallets, puddle
    for z in (-57, -47):
        bx('BayLine', -106.6, -98.4, .15, .19, z - .2, z + .2, 'hazard', shadow=False)
    for x in (-107, -101):
        bx('BayLine', x - .2, x + .2, .15, .19, -30, -20, 'paint', shadow=False)
    flat('Puddle', -114, -20.5, 7, 4, 15, .21, '#2b3a42', 'Glass')
    flat('OilStain', -102, -52, 4.5, 3.4, 30, .21, 'black')
    flat('AsphaltPatch', -122, -20, 5, 5, 6, .2, 'asphalt_dark', 'Asphalt')
    for x, z, a in ((-106, -22, 20), (-119, -18.6, 65)):
        k.box('Pallet', (3.4, .5, 2.6), (x, .4, z), (0, a, 0), 'wood', 'WoodPlanks')
    tufts([(-109, -25), (-125, -23.6), (-99.2, -17.4), (-99.2, -45), (-105.6, -61)])


def depot(k, R, bx, flat, rubble, tufts):
    # corner lot -130..-94 both ways: tank row in the north, horizontal tanks west, open yard south-east
    bx('TankYard', -125.9, -98.1, -.1, .15, -125.9, -98, 'concrete_dark', 'Concrete')
    k.obstacle(-112, -119, 28, 14)
    k.obstacle(-119, -106.5, 14, 11)
    bx('BundFloor', -125.6, -98.4, .15, .4, -125.6, -112.4, '#57544e', 'Concrete')
    for a in ((-126, -98, -126, -125.2), (-111.6, -98, -112.8, -112), (-126, -125.2, -125.2, -101), (-98.8, -98, -125.2, -112.8)):
        bx('BundWall', a[0], a[1], 0, 2.4, a[2], a[3], 'concrete', 'Concrete')
    bx('BundStripe', -111.4, -98.2, 2.4, 2.5, -112.7, -112.1, 'hazard', shadow=False)

    # big standing tanks
    for x, z, r, h, c, band in ((-118.4, -118.6, 6.2, 12, 'white', 'red'), (-104.6, -119, 5.2, 9, 'metal', 'orange')):
        k.cyl('FuelTank', r, h, (x, .4 + h / 2, z), color=c, mat='Metal')
        k.cyl('TankBand', r + .12, 1.4, (x, h - 1.6, z), color=band, mat='Metal')
        k.cyl('TankRim', r + .25, .4, (x, h + .4, z), color='metal_dark', mat='Metal')
        k.cyl('TankRoof', r * .72, .7, (x, h + .9, z), color=c, mat='Metal')
        k.cyl('TankRoofTop', r * .4, .6, (x, h + 1.5, z), color='rust', mat='CorrodedMetal')
        for i in range(6):
            a = math.radians(60 * i)
            bx('TankRailPost', x + r * math.sin(a) - .12, x + r * math.sin(a) + .12, h + .5, h + 2.1, z + r * math.cos(a) - .12, z + r * math.cos(a) + .12, 'hazard')
        for i in range(6):
            if (r, i) in ((6.2, 1), (5.2, 0)):  # broken railing
                continue
            a = math.radians(60 * i + 30); d = r * math.cos(math.radians(30))
            k.box('TankRail', (2 * r * math.sin(math.radians(30)), .2, .2), (x + d * math.sin(a), h + 2.1, z + d * math.cos(a)), (0, 60 * i + 30, 0), 'hazard')
    # stair winding up the white tank
    for i in range(10):
        a = 10 + i * 11
        s, c = math.sin(math.radians(a)), math.cos(math.radians(a))
        k.box('TankStep', (1.9, .3, 1.5), (-118.4 + 6.9 * s, 1.2 + i * 1.2, -118.6 + 6.9 * c), (0, a, 0), 'metal_dark', 'DiamondPlate')
    # hole punched into the grey tank roof
    k.box('TankHole', (3.2, .9, 2.6), (-103, 9.88, -116.2), (0, 30, 0), 'black')
    k.box('TankTornPlate', (3, .15, 2), (-102.2, 11, -114.9), (-50, 30, 0), 'metal', 'CorrodedMetal')
    k.sign('DangerSign', (8, 2.4, .3), (-104.6, 3.4, -111.85), 'DANGER FUEL', 'Back', (0, 0, 2), 'hazard', 'black')

    # lying tanks on cradles
    for z, c in ((-108.4, 'red'), (-103.6, 'white')):
        k.cyl('LyingTank', 2, 9.6, (-119.6, 3.3, z), axis='x', color=c, mat='Metal')
        for x in (-124.5, -114.7):
            k.cyl('LyingTankCap', 1.6, .7, (x, 3.3, z), axis='x', color='metal_dark', mat='Metal')
        for x in (-122.4, -116.8):
            bx('Cradle', x - .5, x + .5, 0, 2.2, z - 1.9, z + 1.9, 'concrete', 'Concrete')
            k.cyl('TankStrap', 2.08, .4, (x, 3.3, z), axis='x', color='metal_dark', mat='Metal')
        k.cyl('TankDome', .7, .8, (-119.6, 5.6, z), color='rust', mat='CorrodedMetal')
    # catwalk between them
    bx('Catwalk', -124, -115, 5.2, 5.4, -106.7, -105.3, 'metal', 'DiamondPlate')

    # pipes: from the big tanks to the pump
    for z, y, c in ((-111.2, 4.4, 'orange'), (-110.4, 5.4, 'metal')):
        k.cyl('Pipe', .35, 12, (-118, y + 2.2, z), axis='x', color=c, mat='Metal')
        k.cyl('Pipe', .35, y + 1.9, (-112.3, (y + 2.2) / 2 + .15, z), color=c, mat='Metal')
    k.cyl('Pipe', .5, 9, (-111.8, 6, -119), axis='x', color='orange', mat='Metal')
    k.cyl('PipeFlange', .8, .5, (-111.8, 6, -119), axis='x', color='rust', mat='CorrodedMetal')
    k.cyl('Pipe', .4, 7, (-111.6, 2, -115.4), axis='z', color='metal', mat='Metal')
    k.cyl('Valve', 1, .25, (-111.6, 3.2, -114), color='red', mat='Metal')
    bx('PumpBox', -114.4, -112.2, .1, 4, -108.6, -104.6, 'green', 'Metal')
    bx('PumpBoxRoof', -114.6, -112.05, 4, 4.3, -108.9, -104.3, 'metal_dark', 'Metal')
    bx('PumpLamp', -112.2, -112, 2.6, 3.2, -107.4, -105.8, 'neon_red', 'Neon', light=('neon_red', 14, 1.5))
    for x, z, c in ((-113.4, -102.6, 'blue'), (-115.2, -101.8, 'rust')):
        k.cyl('Barrel', .9, 2.6, (x, 1.45, z), color=c, mat='CorrodedMetal')

    # open yard: spill, hose, markings, fallen fence
    k.cyl('FuelSpill', 4, .06, (-105, .19, -108), color='#23211f', mat='Glass', shadow=False)
    k.cyl('FuelSpill', 2.6, .06, (-102, .23, -105), color='#23211f', mat='Glass', shadow=False)
    for i in range(3):
        flat('HazardStripe', -110 + i * 2.6, -99.4, 1.2, 1.6, 30, .2, 'hazard')
    k.box('FallenFence', (5.4, .15, 3.4), (-101.4, .45, -101.6), (4, 62, 0), 'metal', 'Metal', shadow=False)
    tufts([(-110.6, -102.4), (-99.4, -110.6), (-125, -99.2), (-118, -99.2)])
