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
            k.ball('Weeds', R.uniform(.7, 1.15), (x, base, z), R.choice(['grass', 'grass_dry', 'ivy']), 'LeafyGrass', shadow=False)

    def onwall(n, face, p, u, y, w, h, t=.25, out=0, rot=0, **o):
        s = 1 if face in 'SE' else -1
        q = p + s * (out + t / 2 - .02)
        if face in 'NS':
            return k.box(n, (w, h, t), (u, y, q), (0, 0, rot), **o)
        return k.box(n, (t, h, w), (q, y, u), (rot, 0, 0), **o)

    def slab(n, b, y0, y1, o, color, mat='SmoothPlastic', **kw):
        bx(n, b[0] - o, b[1] + o, y0, y1, b[2] - o, b[3] + o, color, mat, **kw)

    def block(b, levels, top, wall, mat, pier, stone, frame, bays, corners, sub=2, rails=(.5,)):
        """Dark core behind piers and storey slabs: every window is a real recess. bays = {face: [(u, width)]}."""
        x0, x1, z0, z1 = b
        slab('Glass', b, .1, top - .2, -.75, 'window')
        slab('Plinth', b, 0, levels[0][0] - .35, .2, stone, 'Concrete')
        for i, (s, h) in enumerate(levels):
            slab('Sill', b, s - .35, s, .32, 'concrete', 'Concrete')
            slab('Wall', b, h, levels[i + 1][0] - .35 if i + 1 < len(levels) else top, -.14, wall, mat)
            for t in rails if i == 0 else ():
                slab('WindowRail', b, s + (h - s) * t, s + (h - s) * t + .25, -.6, frame, shadow=False)
        for n in corners:
            x, z = x0 if 'W' in n else x1, z0 if 'N' in n else z1
            k.box('Pier', (1.6, top, 1.6), (x + math.copysign(.8, (x0 + x1) / 2 - x), top / 2, z + math.copysign(.8, (z0 + z1) / 2 - z)), color=pier, mat=mat)
        for f, ws in bays.items():
            p = {'N': z0, 'S': z1, 'W': x0, 'E': x1}[f]
            for (u0, w0), (u1, w1) in zip(ws, ws[1:]):
                a, c = u0 + w0 / 2, u1 - w1 / 2
                onwall('Pier', f, p, (a + c) / 2, top / 2, c - a, top, .8, -.8, color=pier, mat=mat)
            for u, w in ws:
                for i in range(1, sub + 1):
                    onwall('Mullion', f, p, u - w / 2 + w * i / (sub + 1), top / 2, .22, top - 1, .3, -.72, color=frame, shadow=False)

    def boards(f, p, u, y, w, h, n=2):
        for i in range(n):
            onwall('Board', f, p, u, y + (i - (n - 1) / 2) * h / n, w + 1, .9, .18, .02 + .12 * (i % 2), R.uniform(-12, 12), color=R.choice(['wood', '#8a6a48', 'wood_dark']), mat='Wood')

    T = dict(bx=bx, flat=flat, on_slope=on_slope, rubble=rubble, tufts=tufts, onwall=onwall, slab=slab, block=block, boards=boards)
    factory(k, **T)
    warehouse(k, **T)
    depot(k, R, bx, flat, rubble, tufts)


def factory(k, bx, flat, on_slope, rubble, tufts, onwall, slab, block, boards):
    # lot x -74..-12, z -130..-94; hall x -70..-34, z -126..-102, south-west corner collapsed
    BR, PIER, FR = 'brick', 'brick_dark', '#5d7f78'
    E = 15  # eaves
    bx('FactoryYard', -69.9, -16, -.1, .15, -125.9, -98, 'concrete_dark', 'Concrete')
    LV = [(2.4, 8.6), (10.6, 13.4)]
    block((-61, -34, -126, -102), LV, E, BR, 'Brick', PIER, 'concrete_dark', FR,
          dict(S=[(-56.3, 6), (-47.5, 7.4), (-38.7, 6)], N=[(-56.3, 6), (-47.5, 7.4), (-38.7, 6)], E=[(-114, 15), (-104.6, 0.1)][:1]), ('SW', 'SE', 'NE'), rails=(.36, .7))
    block((-70, -60.4, -126, -111), LV, E, BR, 'Brick', PIER, 'concrete_dark', FR,
          dict(W=[(-122, 5), (-115, 5)], N=[(-65, 6.4)]), ('NW', 'SW'), sub=1, rails=(.5,))
    k.obstacle(-52, -114, 36, 24)
    slab('Gutter', (-61, -34, -126, -102), E, E + .5, .5, 'metal_dark', 'Metal')
    slab('Gutter', (-70, -61.6, -126, -111), E, E + .45, .5, 'metal_dark', 'Metal')

    # sawtooth roof: tall glazed faces look east
    for i in range(4):
        x0 = -70 + 9 * i; x1 = x0 + 9
        z0, z1 = -126.1, (-111 if i == 0 else -101.9)
        zc, w = (z0 + z1) / 2, z1 - z0
        k.wedge('SawtoothRoof', (w, 6, 9), ((x0 + x1) / 2, E + 3.4, zc), (0, 90, 0), ['#55504b', '#4a4744', '#57504a', '#4a4744'][i], 'CorrodedMetal')
        bx('SawtoothGlass', x1, x1 + .25, E + 1.4, E + 5.8, z0 + .8, z1 - .8, 'window', 'Glass')
        on_slope('RidgeCap', (x0, E + .4), (x1, E + 6.4), .95, zc, 1.2, w + .8, .4, 'rust', 'CorrodedMetal')
    # lit bay, broken glass boarded up
    onwall('LitPane', 'S', -102, -38.7, 12, 5.6, 2.8, .15, -.72, color='window_lit', mat='Neon', shadow=False, light=('window_lit', 16, 1.2))
    boards('S', -102, -56.3, 5.6, 6, 5.4, 3)
    boards('N', -126, -47.5, 5.4, 7.4, 4.4)

    # collapsed corner x -70..-61, z -111..-102
    bx('RuinFloor', -70, -61, 0, .5, -111, -102, '#4d4a46', 'Concrete')
    for x0, x1, h, z0, z1 in ((-70, -68.9, 11, -111, -108.6), (-70, -69, 6.4, -108.6, -105), (-70, -68.8, 3, -105, -102),
                              (-68.8, -66, 2.2, -103, -102), (-63.6, -61, 8, -103, -102)):
        bx('RuinWall', x0, x1, 0, h, z0, z1, BR, 'Brick')
    bx('RuinFloorUpper', -69, -61.2, 9, 9.7, -111, -108.4, '#a39c8e', 'Concrete')
    k.box('RuinSlabTorn', (4.4, .6, 2.6), (-63.8, 9.1, -107.4), (16, 6, 0), '#a39c8e', 'Concrete')
    k.box('FallenBeam', (.7, .7, 12.5), (-65.5, 6, -106.6), (45, 12, 0), 'rust', 'CorrodedMetal')
    k.box('FallenBeam', (.7, .7, 9), (-63.3, 4.4, -107), (30, -20, 0), 'rust', 'CorrodedMetal')
    k.box('FallenRoof', (6, .3, 6), (-65.5, 2.4, -107.6), (22, 14, 6), 'roof', 'CorrodedMetal')
    rubble('Rubble', -68, -62, -108, -103, .7, 4, ['brick', 'brick_dark', 'concrete'], (1.2, 2.6))
    rubble('Rubble', -69, -62, -101, -99, .2, 2, ['brick', 'brick_dark'], (.7, 1.4))

    # gate with a half open shutter
    onwall('GateFrame', 'S', -102, -47.5, 4.8, 8.6, 9.6, .75, -.3, color='concrete', mat='Concrete')
    onwall('GateDark', 'S', -102, -47.5, 4.2, 7, 8.1, .1, .4, color='black', shadow=False)
    for i in range(2):
        onwall('GateShutter', 'S', -102, -47.5, 7.3 - i * 2, 7, 1.9, .2, .48, color='metal' if i != 1 else '#6f7478', mat='CorrodedMetal')
    k.box('GateAwning', (9.4, .35, 2), (-47.5, 9.9, -101.1), (14, 0, 0), 'red', 'CorrodedMetal')
    k.sign('FactorySign', (13.4, 2.7, .4), (-47.5, 15.8, -101.3), 'IRON WORKS', 'Back', (0, 0, -1.5), 'black', 'orange')
    # pipes along the walls
    k.cyl('WallPipe', .35, 14.6, (-34.9, 7.4, -101.7), color='rust', mat='CorrodedMetal')
    k.cyl('WallPipe', .4, 14.6, (-70.3, 7.4, -118.5), color='metal_dark', mat='Metal')
    # ivy: ragged clumps of different height
    for f, p, u, h, g in (('N', -126, -61, 14, 1), ('S', -102, -60.4, 13, -1)):
        for d, w, q, o, c in ((0, 2, 1, .1, 'ivy'), (1.5, 2, .64, .16, '#4a6632'), (-1.5, 1.7, .4, .13, 'ivy')):
            onwall('WallIvy', f, p, u + d * g, h * q / 2, w, h * q, .4, o, 2 * g, color=c, mat='LeafyGrass')
    # skip and crates by the wall
    k.obstacle(-56.5, -100, 9, 4)
    bx('Skip', -60.4, -55, .5, 2.9, -101.1, -98.5, 'green', 'CorrodedMetal')
    bx('SkipRim', -60.8, -54.6, 2.7, 3.1, -101.4, -98.2, '#2f5a3a', 'Metal')
    for x in (-59.2, -56.2):
        bx('SkipRib', x - .2, x + .2, .2, 2.8, -98.55, -98.25, '#2f5a3a', 'Metal')
    bx('SkipLoad', -60.3, -55.1, 3, 3.45, -100.9, -98.7, 'dirt', 'Ground')
    k.box('SkipPlank', (.8, .3, 5), (-58, 3.9, -99.6), (-14, 35, 0), 'wood', 'Wood')
    k.box('Crate', (2.2, 2.2, 2.2), (-53.3, 1.25, -99.6), (0, 8, 0), 'wood', 'WoodPlanks')

    # boiler house and the two tall chimneys
    block((-34.4, -26, -126, -111), [(3, 8.4)], 11, 'brick_dark', 'Brick', 'brick', 'concrete_dark', FR,
          dict(E=[(-122, 5), (-115, 5)]), ('NE', 'SE'), sub=1)
    slab('BoilerCornice', (-34, -26, -126, -111), 11, 12, .5, 'concrete_dark', 'Concrete')
    k.obstacle(-30, -118.5, 8, 15)
    onwall('BoilerWindow', 'E', -26, -115, 5.7, 4.8, 5.2, .15, -.72, color='window_lit', mat='Neon', shadow=False)
    onwall('BoilerDoorFrame', 'S', -111, -30, 3.6, 4.6, 7.2, .65, -.2, color='concrete', mat='Concrete')
    onwall('BoilerDoor', 'S', -111, -30, 3.2, 3.4, 6, .2, .4, color='rust', mat='CorrodedMetal')
    k.sign('KeepOutSign', (2.4, 1.2, .1), (-30, 4.4, -110.33), 'KEEP OUT', 'Back', (0, 0, 5), 'hazard', 'black')
    for z, top in ((-122.4, 46), (-116.4, 34)):
        k.box('ChimneyBase', (5, 3.4, 5), (-30, 13.6, z), color='brick_dark', mat='Brick')
        a, b = 15.3, (top + 15.3) / 2
        k.cyl('ChimneyLow', 2, b - a, (-30, (a + b) / 2, z), color='brick', mat='Brick')
        k.cyl('ChimneyTop', 1.6, top - b, (-30, (b + top) / 2, z), color='brick', mat='Brick')
        k.cyl('ChimneyRing', 2.25, .6, (-30, b, z), color='metal_dark', mat='Metal')
        k.cyl('ChimneyBand', 1.72, 2, (-30, top - 4, z), color='white', mat='Concrete')
        if top > 40:
            k.cyl('ChimneyLip', 2, .9, (-30, top - .3, z), color='brick_dark', mat='Brick')
    for a in (10, 170):
        k.box('ChimneyBroken', (1.4, 2.2 + a / 200, .7), (-30 + 1.2 * math.sin(math.radians(a)), 34.4, -116.4 + 1.2 * math.cos(math.radians(a))), (0, a, 8), 'brick', 'Brick')

    # coal bunker with rail spur and wagon
    k.obstacle(-22, -119, 8, 14)
    bx('BunkerWall', -26, -18, 0, 4.2, -126, -125.2, 'concrete', 'Concrete')
    bx('BunkerWall', -18.8, -18, 0, 4.2, -125.2, -118, 'concrete', 'Concrete')
    k.wedge('CoalHeap', (7.2, 3.8, 6.5), (-22.4, 2, -122), (0, 180, 0), 'black', 'Slate')
    for x in (-23.6, -20.4):
        bx('Rail', x - .15, x + .15, .3, .55, -118, -98.5, 'rust', 'CorrodedMetal', shadow=False)
    for i in range(4):
        bx('Sleeper', -24.8, -19.2, .1, .3, -110.6 + i * 3.2, -109.5 + i * 3.2, 'wood_dark', 'Wood', shadow=False)
    bx('Wagon', -24.6, -19.4, 1.7, 4.4, -117.6, -112.4, 'rust', 'CorrodedMetal')
    bx('WagonRim', -24.8, -19.2, 4.2, 4.6, -117.8, -112.2, 'metal_dark', 'Metal')
    for x in (-23.6, -20.4):
        bx('WagonRib', x - .2, x + .2, 1.5, 4.4, -112.5, -112.2, 'metal_dark', 'Metal', shadow=False)
    k.box('WagonLoad', (3.8, 1.2, 3.8), (-22, 4.5, -115), (6, 20, -5), 'black', 'Slate')
    for z in (-116.4, -113.6):
        k.cyl('WagonAxle', .8, 4.6, (-22, 1.1, z), axis='x', color='metal_dark', mat='Metal')
    tufts([(-33, -109.8), (-17.4, -100), (-42, -99.1)])


def warehouse(k, bx, flat, on_slope, rubble, tufts, onwall, slab, block, boards):
    # lot x -130..-94, z -74..-12; hall x -126..-110, z -70..-34, docks on the east side
    B, STEEL = (-126, -110, -70, -34), '#c0662a'
    bx('DepotYard', -125.9, -98, -.1, .15, -69.9, -16, 'asphalt', 'Asphalt')
    # cladding between steel columns, clerestory strip under the roof
    slab('Glass', B, .1, 13.8, -.75, 'window')
    slab('Plinth', B, 0, 2.6, .15, 'concrete_dark', 'Concrete')
    slab('Cladding', B, 2.6, 10, -.2, 'plaster_blue', 'CorrodedMetal')
    slab('CladdingRail', B, 6.2, 6.6, -.02, '#55696f', 'Metal')
    slab('ClerestorySill', B, 10, 10.4, .15, 'metal_dark', 'Metal')
    slab('Eaves', B, 12.6, 14, .1, STEEL, 'Metal')
    for z in (-69.6, -61, -52, -43, -34.4):
        for f, p in (('W', -126), ('E', -110)):
            onwall('Column', f, p, z, 7, .8, 14, .9, -.7, color=STEEL, mat='Metal')
    for x in (-120.6, -115.4):
        onwall('Column', 'N', -70, x, 7, .8, 14, .9, -.7, color=STEEL, mat='Metal')
    k.obstacle(-116.5, -52, 19, 36)
    k.wedge('WarehouseRoof', (37, 4.4, 8.6), (-122.3, 16.2, -52), (0, 90, 0), '#8a8d8c', 'Metal')
    k.wedge('WarehouseRoof', (37, 4.4, 8.6), (-113.7, 16.2, -52), (0, -90, 0), '#808483', 'Metal')
    bx('RoofRidge', -118.7, -117.3, 18.1, 18.8, -70.9, -33.1, 'metal_dark', 'Metal')
    eave, top = (-109.4, 14), (-118, 18.4)
    on_slope('RoofHole', eave, top, .5, -47.8, 6.4, 6.6, .1, 'black', lift=.1)
    for z in (-49.4, -46.2):
        on_slope('RoofRafter', eave, top, .5, z, 6.6, .35, .3, 'rust', 'CorrodedMetal', lift=.2)
    on_slope('RoofSheet', eave, top, .2, -44.6, 3.6, 3, .15, 'metal', 'CorrodedMetal', lift=.6, twist=28)
    for z in (-60,):
        k.cyl('RidgeVent', 1, 2, (-118, 19.4, z), color='metal', mat='Metal')
        k.cyl('RidgeVentCap', 1.5, .4, (-118, 20.6, z), color='rust', mat='CorrodedMetal')
    # billboard on the roof, readable from both sides
    k.sign('RoofSign', (13, 4.4, .4), (-118, 23.2, -36), 'DEPOT 7', 'Back', (0, 0, 2), 'orange', 'white')
    for x in (-122, -114):
        bx('SignPost', x - .25, x + .25, 15, 25, -36.7, -36.25, 'metal_dark', 'Metal')
    k.sign('GableSign', (9.4, 2, .3), (-118, 15.6, -70.75), 'DEPOT 7', 'Front', (0, 0, 0), 'orange', 'white')
    # north gable: roller door, side door
    onwall('RollerFrame', 'N', -70, -118, 4.3, 5, 8.4, .5, -.3, color='hazard', mat='Metal')
    for i in range(2):
        onwall('RollerDoor', 'N', -70, -118, 2.1 + i * 3.8, 4, 3.7, .2, .2, color='metal' if i % 2 else '#6f7478', mat='CorrodedMetal')
    onwall('SideDoor', 'N', -70, -123.4, 3, 2.6, 5.6, .3, .05, color='#7a2a24', mat='Metal')
    boards('N', -70, -112.8, 6.4, 3.4, 3)
    # west side: ivy, pipe, painted number
    k.sign('WallNumber', (.12, 3.4, 7), (-126, 8, -56.5), '07', 'Left', (0, 0, 0), '#5d747b', 'white')
    for u, h, g in ((-36.6, 12, 1), (-62, 9, -1)):
        for d, w, q, o, c in ((0, 2.4, 1, .1, 'ivy'), (1.7, 2.2, .55, .16, '#4a6632')):
            onwall('WallIvy', 'W', -126, u + d * g, h * q / 2, w, h * q, .4, o, 2 * g, color=c, mat='LeafyGrass')
    # docks
    bx('DockPlatform', -110, -107, 0, 2.4, -70, -34, 'concrete', 'Concrete')
    bx('DockEdge', -107.3, -106.7, 1.9, 2.6, -70, -34, 'hazard')
    for i, z in enumerate((-65.3, -56.5, -47.5, -38.7)):
        onwall('DockFrame', 'E', -110, z, 5.4, 6.6, 6.2, .4, -.15, color='concrete_dark', mat='Metal')
        onwall('DockDoor', 'E', -110, z, 5 if i != 1 else 7.4, 5.4, 5.2 if i != 1 else 1, .2, .16, color='metal', mat='CorrodedMetal')
        if i == 1:
            onwall('DockDark', 'E', -110, z, 4.9, 5.4, 5, .1, .16, color='black', shadow=False)
        k.box('DockAwning', (3.2, .3, 7), (-108.7, 9.1, z), (0, 0, -14), 'red' if i % 2 else 'metal_dark', 'CorrodedMetal')
    boards('E', -109.6, -47.5, 5, 5.4, 3.4)
    for z, c in ((-60.8, 'wood'), (-43, 'wood_dark')):
        k.box('DockCrate', (2, 2, 2), (-108.7, 3.4, z), (0, 14, 0), c, 'WoodPlanks')

    # two trailers backed onto the docks
    for z, c, col in ((-66.5, 'white', 'red'), (-37.5, 'blue', 'white')):
        k.obstacle(-102.5, z, 9, 7)
        bx('Trailer', -106.4, -98.6, 2.4, 9, z - 2.8, z + 2.8, c, 'Metal')
        bx('TrailerStripe', -106.3, -98.7, 5, 6, z - 2.9, z + 2.9, col)
        for x in (-106.2, -98.8):
            bx('TrailerFrame', x - .25, x + .25, 2.3, 9.15, z - 2.95, z + 2.95, 'metal', 'Metal')
        bx('TrailerDoorBar', -98.5, -98.3, 2.8, 8.6, z - .3, z + .3, 'metal_dark', 'Metal', shadow=False)
        bx('TrailerBumper', -98.9, -98.3, 1.4, 2.1, z - 2.7, z + 2.7, 'hazard')
        bx('TrailerChassis', -106, -98.6, 1.5, 2.4, z - 2, z + 2, 'metal_dark', 'Metal')
        for x in (-103.4, -101):
            k.cyl('TrailerWheels', 1.1, 5.5, (x, 1.15, z), axis='z', color='#232427')

    # container stack against the south wall
    k.obstacle(-118, -29.5, 16, 9)

    def container(x, y, z, l, c, yaw=0, n=5):
        """Container along X, 4.2 wide, 4.4 high, with corrugation ribs and door bars on the east end."""
        a = math.radians(yaw)
        k.box('Container', (l, 4.3, 4), (x, y + 2.2, z), (0, yaw, 0), c, 'CorrodedMetal')
        for i in range(n):
            d = (i / (n - 1) - .5) * (l - .3)
            e = .1 if i in (0, n - 1) else 0
            k.box('ContainerRib', (.45, 4.3 + e, 4.25 + e), (x + math.cos(a) * d, y + 2.2, z - math.sin(a) * d), (0, yaw, 0), c, 'Metal')
        for s in (-1, 1) if n > 2 else ():
            d = l / 2 + .05
            k.box('ContainerBar', (.15, 3.8, .2), (x + math.cos(a) * d + math.sin(a) * s, y + 2.2, z - math.sin(a) * d + math.cos(a) * s), (0, yaw, 0), 'metal', 'Metal', shadow=False)
    container(-118, .15, -31.7, 15.4, 'red', n=2)
    container(-118, .15, -27.2, 15.4, 'green')
    container(-119.8, 4.7, -31, 11.6, 'orange', 3, n=2)
    container(-116.5, 4.7, -27.4, 11.6, 'blue', -5)
    # yard south: bay lines, pallets, puddle
    for z in (-57, -47):
        bx('BayLine', -106.4, -98.4, .15, .19, z - .2, z + .2, 'hazard', shadow=False)
    flat('Puddle', -114, -20.5, 7, 4, 15, .21, '#2b3a42', 'Glass')
    for x, z, a in ((-106, -22, 20), (-119, -18.6, 65)):
        k.box('Pallet', (3.4, .5, 2.6), (x, .4, z), (0, a, 0), 'wood', 'WoodPlanks')
    tufts([(-109, -24.4), (-125, -23.6), (-99.2, -17.4)])


def depot(k, R, bx, flat, rubble, tufts):
    # corner lot -130..-94 both ways: tank row in the north, horizontal tanks west, open yard south-east
    bx('TankYard', -125.9, -98.1, -.1, .15, -125.9, -98, 'concrete_dark', 'Concrete')
    k.obstacle(-112, -119, 28, 14)
    k.obstacle(-119, -106.5, 14, 11)
    bx('BundFloor', -125.6, -98.4, .15, .4, -125.6, -112.4, '#57544e', 'Concrete')
    for a in ((-126, -98, -126, -125.2), (-111.6, -98, -112.8, -112), (-126, -125.2, -125.2, -101), (-98.8, -98, -125.2, -112.8)):
        bx('BundWall', a[0], a[1], 0, 2.4, a[2], a[3], 'concrete', 'Concrete')

    # big standing tanks
    for x, z, r, h, c, band in ((-118.4, -118.6, 6.2, 17, 'white', 'red'), (-104.6, -119, 5.2, 11, 'metal', 'orange')):
        k.cyl('FuelTank', r, h, (x, .4 + h / 2, z), color=c, mat='Metal')
        k.cyl('TankBand', r + .12, 1.8, (x, h - 2, z), color=band, mat='Metal')
        for y in (h * .45,):
            k.cyl('TankHoop', r + .16, .35, (x, y, z), color='metal_dark', mat='Metal')
        k.cyl('TankRim', r + .25, .4, (x, h + .4, z), color='metal_dark', mat='Metal')
        k.cyl('TankRoof', r * .72, .7, (x, h + .9, z), color=c, mat='Metal')
        for i in range(4):  # railing on the side of the streets
            a = math.radians(-60 + 60 * i)
            bx('TankRailPost', x + r * math.sin(a) - .12, x + r * math.sin(a) + .12, h + .5, h + 2.1, z + r * math.cos(a) - .12, z + r * math.cos(a) + .12, 'hazard')
            if i < 3:
                a, d = math.radians(60 * i - 30), r * math.cos(math.radians(30))
                k.box('TankRail', (r, .2, .2), (x + d * math.sin(a), h + 2.1, z + d * math.cos(a)), (0, 60 * i - 30, 0), 'hazard')
    # stair winding up the white tank
    for i in range(8):
        a = 8 + i * 17
        s, c = math.sin(math.radians(a)), math.cos(math.radians(a))
        k.box('TankStep', (2.3, .3, 1.6), (-118.4 + 6.9 * s, 1.6 + i * 2, -118.6 + 6.9 * c), (0, a, 0), 'metal_dark', 'DiamondPlate')
    k.sign('DangerSign', (9, 2.8, .3), (-104.6, 4.2, -111.85), 'DANGER FUEL', 'Back', (0, 0, 2), 'hazard', 'black')

    for x in (-107.6, -101.6):
        bx('SignPost', x - .2, x + .2, 0, 5.6, -112.3, -112, 'metal_dark', 'Metal')
    # tank ladder
    for x in (-105.3, -103.9):
        bx('TankLadder', x - .1, x + .1, .6, 13, -113.65, -113.45, 'hazard', 'Metal')
    for i in range(4):
        bx('TankRung', -105.3, -103.9, 6.4 + i * 1.6, 6.6 + i * 1.6, -113.62, -113.48, 'hazard', 'Metal', shadow=False)
    # flare stack, landmark of the corner
    fx, fz = -111.7, -123.4
    k.cyl('Stack', .8, 40, (fx, 23, fz), color='metal', mat='Metal')
    for y in (28, 34, 40):
        k.cyl('StackBand', .88, 3, (fx, y, fz), color='red', mat='Metal')
    for y in (19, 37):
        k.cyl('StackPlatform', 1.7, .3, (fx, y, fz), color='metal_dark', mat='DiamondPlate')
    k.cyl('StackTip', 1.1, 1.6, (fx, 43.4, fz), color='rust', mat='CorrodedMetal')
    k.ball('StackBeacon', .5, (fx, 45, fz), color='neon_red', mat='Neon', light=('neon_red', 24, 1.5))

    # lying tanks on cradles
    for z, c in ((-108.4, 'red'), (-103.6, 'white')):
        k.cyl('LyingTank', 2, 9.6, (-119.6, 3.3, z), axis='x', color=c, mat='Metal')
        for x in (-122.4, -116.8):
            bx('Cradle', x - .5, x + .5, 0, 2.2, z - 1.9, z + 1.9, 'concrete', 'Concrete')
        k.cyl('TankStrap', 2.08, .4, (-119.6, 3.3, z), axis='x', color='metal_dark', mat='Metal')
    for z in (-108.4, -103.6):
        k.cyl('GaugeCap', 1.3, .5, (-114.65, 3.3, z), axis='x', color='hazard', mat='Metal')

    # pipes: from the big tanks to the pump
    for z, y, c in ((-111.2, 4.4, 'orange'), (-110.4, 5.4, 'metal')):
        k.cyl('Pipe', .35, 12, (-118, y + 2.2, z), axis='x', color=c, mat='Metal')
        k.cyl('Pipe', .35, y + 1.9, (-112.3, (y + 2.2) / 2 + .15, z), color=c, mat='Metal')
    k.cyl('Pipe', .5, 9, (-111.8, 6, -119), axis='x', color='orange', mat='Metal')
    k.cyl('Pipe', .4, 7, (-111.6, 2, -115.4), axis='z', color='metal', mat='Metal')
    k.cyl('Valve', 1, .25, (-111.6, 3.2, -114), color='red', mat='Metal')
    bx('PumpBox', -114.4, -112.2, .1, 4, -108.6, -104.6, 'green', 'Metal')
    bx('PumpBoxRoof', -114.6, -112.05, 4, 4.3, -108.9, -104.3, 'metal_dark', 'Metal')
    bx('PumpLamp', -112.2, -112, 2.6, 3.2, -107.4, -105.8, 'neon_red', 'Neon', light=None)
    for x, z, c in ((-113.4, -102.6, 'blue'), (-115.2, -101.8, 'rust')):
        k.cyl('Barrel', .9, 2.6, (x, 1.45, z), color=c, mat='CorrodedMetal')

    # open yard: spill, hose, markings, fallen fence
    k.cyl('FuelSpill', 4, .06, (-105, .19, -108), color='#23211f', mat='Glass', shadow=False)
    k.box('FallenFence', (5.4, .15, 3.4), (-101.4, .45, -101.6), (4, 62, 0), 'metal', 'Metal', shadow=False)
    tufts([(-110.6, -102.4), (-99.4, -110.6), (-118, -99.6)])
