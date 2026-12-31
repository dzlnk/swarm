"""outer_se: gas station + car workshop, school with basketball court, corner construction site."""


def build(k):
    LIT = '#e0ad5e'

    def B(name, x0, x1, y0, y1, z0, z1, color='concrete', mat='SmoothPlastic', **kw):
        return k.box(name, (x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), color=color, mat=mat, **kw)

    def solid(x0, x1, z0, z1):
        k.obstacle((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0)

    def face(side, plane):
        """f(name, u0, u1, y0, y1, out0, out1, color, mat, tilt): box on a wall, out = studs in front of the wall."""
        s = 1 if side in 'ES' else -1

        def f(name, u0, u1, y0, y1, o0, o1, color, mat='SmoothPlastic', tilt=0, **kw):
            o, c, u = plane + s * (o0 + o1) / 2, (y0 + y1) / 2, (u0 + u1) / 2
            if side in 'EW':
                return k.box(name, (o1 - o0, y1 - y0, u1 - u0), (o, c, u), (tilt, 0, 0), color, mat, **kw)
            return k.box(name, (u1 - u0, y1 - y0, o1 - o0), (u, c, o), (0, 0, tilt), color, mat, **kw)
        return f

    def strip(f, u0, u1, y0, y1, n, lit=(), sill=True, frame='paint'):
        """Row of n panes in one frame, with a sill."""
        f('WindowFrame', u0 - .3, u1 + .3, y0 - .3, y1 + .3, -.1, .16, frame)
        w = (u1 - u0 + .25) / n
        for i in range(n):
            f('WindowPane', u0 + i * w, u0 + (i + 1) * w - .25, y0, y1, 0, .24, LIT if i in lit else 'window', 'SmoothPlastic' if i in lit else 'Glass', shadow=False)
        if sill:
            f('WindowSill', u0 - .55, u1 + .55, y0 - .65, y0 - .25, -.1, .5, 'concrete', 'Concrete')

    def board(f, u0, u1, y, t):
        f('Board', u0, u1, y, y + .8, .3, .5, 'wood' if t > 0 else '#8d6c47', 'WoodPlanks', t)

    # ------------------------------------------------ gas station, x 16..38
    B('StationYard', 16, 70, .02, .14, 98, 126, 'concrete_dark', 'Concrete', shadow=False)
    solid(16, 38, 98, 103)
    B('PumpIsland', 16.2, 37.8, .1, .7, 98.2, 102.8, 'paint', 'Concrete')
    for x in (17.6, 36.6):
        B('IslandCurb', x - .7, x + .7, .1, .85, 98.1, 102.9, 'hazard')
    for x in (21.6, 33.8):
        B('CanopyPost', x - .6, x + .6, .7, 11.6, 99.9, 101.1, 'white')
        B('CanopyPostBand', x - .7, x + .7, .7, 3, 99.8, 101.2, 'red')
    for i, x in enumerate((25.2, 30.2)):
        t = (0, 0, 0) if i == 0 else (0, 12, 9)
        k.box('Pump', (2, 4.4, 1.6), (x, 3.1, 100.5), t, color='red')
        k.box('PumpTop', (2.4, .9, 1.9), (x - i * .4, 5.7, 100.5), t, color='white')
        k.box('PumpScreen', (1.5, 1.2, 1.8), (x - i * .14, 4.1, 100.5), t, color='window')
        k.box('PumpNozzle', (.4, 1.6, .6), (x + 1.15 - i * .1, 3.4, 100.2), (12, 0, 0), color='black', shadow=False)
    k.cyl('PumpHose', .1, 3.4, (27.6, 1.1, 99.4), 'x', (0, 24, -10), 'black', shadow=False)
    # canopy: lit underside, white and red fascia, east end sags
    B('CanopyDeck', 19.2, 35, 12.4, 13, 95.4, 105.8, 'paint')
    B('CanopyTrim', 18.8, 35.2, 11.8, 13.6, 95, 95.4, 'red')
    B('CanopyTrim', 18.8, 35.2, 11.8, 13.6, 105.8, 106.2, 'red')
    B('CanopyTrim', 18.7, 19.2, 11.8, 13.6, 95.3, 105.9, 'red')
    B('CanopyEdge', 18.5, 35.3, 13.6, 14, 94.8, 106.4, 'white')
    k.box('CanopySagging', (4.4, .6, 10.2), (37, 12, 100.6), (0, 0, -20), color='paint')
    k.box('CanopySagTrim', (4.4, 1.6, .4), (37, 12, 95.4), (0, 0, -20), color='red')
    k.sign('CanopySign', (7, 1.4, .2), (27, 12.7, 106.35), 'GAS', 'Back', color='red', text_color='white')
    k.sign('CanopySign', (9, 1.4, .2), (27, 12.7, 94.85), 'GAS & GO', 'Front', color='red', text_color='white')
    B('CanopyLamp', 26, 29.4, 12.2, 12.42, 100, 101.2, 'window_lit', 'Neon', light=('window_lit', 20, 1.2))
    # price sign
    B('PriceSignPost', 16.7, 17.9, .7, 22, 100, 101, 'metal_dark', 'Metal')
    B('PriceSignFrame', 14.2, 18.6, 11.6, 22.2, 99.8, 101.2, 'metal_dark')
    for f, z in (('Front', 99.7), ('Back', 101.3)):
        k.sign('PriceSign', (3.8, 3, .2), (16.4, 20.3, z), 'GAS', f, color='red')
        k.sign('PriceSign', (3.8, 6.2, .2), (16.4, 15.3, z), '95 9.99\nDSL 8.49\nEMPTY', f, color='white', text_color='black')
    # shop: front wall z 118.6 so that the things in front of it stay inside the obstacle
    solid(16, 38, 117, 126)
    W = 'plaster'
    B('GasShop', 16.6, 37.4, .1, 10, 118.6, 125.4, W, 'Concrete')
    B('GasShopPlinth', 16.35, 37.65, .1, 1.5, 118.35, 125.65, 'brick_dark', 'Brick')
    B('GasShopStripe', 16.4, 37.6, 7.6, 8.7, 118.4, 125.6, 'red')
    B('GasShopCornice', 16.1, 37.9, 9.7, 10.4, 118.1, 125.9, 'white', 'Concrete')
    for x in (16.8, 27, 37.2):
        B('GasShopPilaster', x - .55, x + .55, 1.5, 9.7, 118.3, 125.7, 'brick', 'Brick')
    f = face('N', 118.6)
    strip(f, 18.4, 25.4, 2.4, 6.4, 2)
    board(f, 17.9, 25.9, 4, -9)
    strip(f, 32.8, 36, 2.4, 6.4, 1, lit=(0,))
    for x in (33.4, 34.9):
        f('WindowGoods', x - .5, x + .5, 2.5, 4.2 + (x > 34) * .7, .2, .32, 'red' if x < 34 else 'green', shadow=False)
    f('ShopDoorFrame', 27.9, 31.9, .1, 7.2, -.1, .4, 'white')
    f('ShopDoor', 28.3, 31.5, .2, 6.8, .3, .48, '#a9c9d2', 'Glass')
    k.wedge('ShopAwning', (8.6, 1.3, 1.5), (21.9, 7.7, 117.7), color='red')
    k.sign('ShopSign', (8, 2.6, .5), (29.9, 11.6, 118), 'SHOP', 'Front', (0, 0, 3), 'red', 'white')
    # ice chest and gas bottles
    B('IceChest', 32.4, 36.4, .1, 2.2, 117.1, 118.3, 'white')
    k.sign('IceSign', (3.4, 1.2, .1), (34.4, 1.2, 117.03), 'ICE', 'Front', color='blue', text_color='white')
    for x in (18, 19.4):
        k.cyl('GasBottle', .6, 2.2, (x, 1.2, 117.7), color='orange' if x < 19 else 'blue')
    # back and west side
    f = face('S', 125.4)
    strip(f, 29, 34.6, 3, 6, 2, sill=False)
    f('BackDoor', 19.7, 23.3, .2, 6.7, .3, .5, 'rust', 'CorrodedMetal')
    k.sign('NoGas', (.2, 3, 4.8), (16.4, 4.6, 122), 'NO GAS', 'Left', (4, 0, 0), 'yellow', 'black')
    face('E', 37.4)('Ivy', 119.4, 122.4, .3, 7, .1, .5, 'ivy', 'LeafyGrass')

    # ------------------------------------------------ workshop, x 52..70 z 98..126
    solid(52, 70, 98, 126)
    BL, TR = 'plaster_blue', 'paint'
    B('GarageSlab', 52, 70, .02, .3, 98, 114, '#77746c', 'Concrete')
    B('GarageHall', 52.4, 69.6, .1, 10, 114, 125.5, BL, 'Concrete')
    B('GaragePlinth', 52.15, 69.85, .1, 1.6, 114.3, 125.75, 'concrete_dark', 'Concrete')
    B('GarageStripe', 52.2, 69.8, 7.9, 8.8, 114.2, 125.7, 'orange')
    B('GarageCornice', 51.9, 70.1, 9.8, 10.5, 113.6, 126, TR, 'Concrete')
    for i in range(3):     # sawtooth roof
        k.wedge('SawRoof', (16.4, 2.6, 3.7), (61, 11.8, 115.8 + i * 3.8), color='rust' if i == 1 else 'metal_dark', mat='CorrodedMetal' if i == 1 else 'Metal')
    k.cyl('GarageChimney', .7, 8, (67.4, 14.4, 120.4), color='rust', mat='CorrodedMetal')
    k.cyl('ChimneyCap', 1.1, .3, (67.4, 18.5, 120.4), color='metal_dark')
    for z in (114.65, 124.9):
        B('GaragePilaster', 52.1, 69.9, 1.6, 9.8, z - .52, z + .52, TR, 'Concrete')
    for side, plane in (('W', 52.4), ('E', 69.6)):
        f = face(side, plane)
        strip(f, 117, 123, 3.2, 6.6, 2, lit=(1,) if side == 'W' else (), sill=False, frame='metal_dark')
        if side == 'W':
            board(f, 116.6, 121, 4.4, 9)
    f = face('S', 125.5)
    strip(f, 54, 62.4, 3.2, 6.4, 2, sill=False, frame='metal_dark')
    f('GarageDoor', 65, 68.2, .2, 6.8, .3, .46, 'rust', 'CorrodedMetal')
    B('GarageInner', 54, 68, .3, 7, 113.7, 114.05, '#26343b')
    k.box('RollDoor', (14.4, 2.6, .4), (61, 6.8, 113.5), (0, 0, -4), color='metal', mat='Metal')
    # open bay: walls partly standing, bare roof frame, car on a lift
    B('BayWall', 52.4, 53.2, .3, 7.6, 107.6, 114, BL, 'Concrete')
    k.sign('TyreSign', (.2, 3, 4.6), (52.28, 4.6, 110.8), 'TYRES', 'Left', (4, 0, 0), 'yellow', 'black')
    for x in (52.75, 69.25):
        B('BayPost', x - .5, x + .5, .3, 9.8, 103, 104, 'metal_dark', 'Metal')
        B('BayBeam', x - .35, x + .35, 9, 9.7, 104, 113.7, 'rust', 'CorrodedMetal')
    B('SignFrame', 51.9, 70.1, 9.7, 12.7, 103.2, 103.8, 'metal_dark', 'Metal')
    k.sign('GarageSign', (17.4, 2.4, .3), (61, 11.2, 103.1), 'AUTO REPAIR', 'Front', color='orange', text_color='black')
    k.sign('GarageRoofSign', (12, 2, .4), (60, 11.6, 126), 'AUTO REPAIR', 'Back', color='orange', text_color='black')
    for x in (57.2, 64.8):
        B('LiftPost', x - .5, x + .5, .3, 8, 111, 112, 'hazard')
    B('LiftedCar', 55, 67, 4.6, 6.2, 105.6, 110.6, 'red')
    B('LiftedCarCabin', 56.6, 62.4, 6.2, 7.7, 106, 110.2, 'window', 'Glass')
    k.wedge('LiftedCarScreen', (4.2, 1.5, 2), (63.4, 6.95, 108.1), (0, -90, 0), 'window', 'Glass')
    B('LiftedCarRoof', 56.6, 62.6, 7.7, 7.95, 105.9, 110.3, 'red')
    for x in (57.4, 64.6):
        k.cyl('CarWheel', 1.1, 5.3, (x, 4.5, 108.1), 'z', color='black')
        k.cyl('CarHub', .55, 5.4, (x, 4.5, 108.1), 'z', color='metal', shadow=False)
    for x, z, n in ((53.8, 100, 4), (57, 99.8, 2)):
        for i in range(n):
            k.cyl('Tyre', 1.45 if i % 2 else 1.3, .85, (x + i % 2 * .12, .75 + i * .87, z), color='#2a2b2e' if i % 2 else 'black', mat='Plastic')
    for x, z, c in ((68.3, 99.7, 'rust'), (67.4, 102, 'blue')):
        k.cyl('OilDrum', 1, 3, (x, 1.8, z), color=c, mat='Metal')

    # ------------------------------------------------ school, x 98..126 z 16..42
    solid(98, 126, 16, 30); solid(98, 112, 30, 42)
    BR = 'brick'
    B('SchoolMain', 99, 117, .1, 14, 16.8, 29.7, BR, 'Brick')
    B('SchoolWing', 99, 111.4, .1, 9, 29.7, 41.3, BR, 'Brick')
    B('SchoolPad', 98, 126, .02, .09, 16, 42, 'concrete_dark', 'Concrete', shadow=False)
    B('SchoolPlinth', 98.7, 117, .1, 1.7, 16.5, 30, 'concrete', 'Concrete')
    B('SchoolPlinth', 98.7, 111.7, .1, 1.7, 30, 41.6, 'concrete', 'Concrete')
    B('SchoolBand', 98.75, 117.05, 6.7, 7.3, 16.55, 29.95, TR, 'Concrete')
    B('SchoolCornice', 98.4, 117.3, 13.7, 14.5, 16.2, 30.3, TR, 'Concrete')
    B('SchoolParapet', 98.8, 116.9, 14.5, 15.7, 16.6, 29.9, 'brick_dark', 'Brick')
    B('WingCornice', 98.4, 112, 8.7, 9.5, 30.3, 41.9, TR, 'Concrete')
    # clock tower over the entrance
    B('Tower', 98.6, 103.4, .1, 21, 20.6, 25.6, BR, 'Brick')
    B('TowerCornice', 98.1, 103.9, 21, 21.8, 20.1, 26.1, TR, 'Concrete')
    B('Belfry', 99, 103.2, 21.8, 25, 21, 25.2, TR)
    B('BelfryOpening', 98.9, 103.3, 22.4, 24.6, 21.9, 24.3, 'window', shadow=False)
    B('BelfryOpening', 99.9, 102.3, 22.4, 24.6, 20.9, 25.3, 'window', shadow=False)
    B('BelfryCornice', 98.4, 103.6, 25, 25.6, 20.5, 25.7, TR, 'Concrete')
    for a, sx, sz in ((0, -1, 1), (90, 1, 1), (180, 1, -1), (270, -1, -1)):   # four corners make a pyramid roof
        k.corner('TowerRoof', (2.5, 4.4, 2.5), (101 + sx * 1.25, 27.8, 23.1 + sz * 1.25), (0, a, 0), 'plaster_green', 'Slate')
    k.cyl('TowerClock', 1.5, .3, (98.5, 18.6, 23.1), 'x', color=TR)
    f = face('W', 98.6)
    f('ClockHand', 23, 23.2, 18.5, 19.8, .1, .26, 'black', shadow=False)
    strip(f, 21.8, 24.4, 9.4, 12, 1, sill=False)
    # entrance: steps, columns, canopy, double door
    B('SchoolStep', 96.9, 98.7, .1, .5, 19.6, 26.6, 'concrete', 'Concrete')
    f('SchoolDoorFrame', 20.9, 25.3, .9, 7.4, -.1, .3, TR)
    for z0, z1 in ((21.3, 23), (23.2, 24.9)):
        f('SchoolDoor', z0, z1, .9, 5.7, .2, .42, 'green')
    f('SchoolDoorGlass', 21.7, 24.5, 3.3, 5.1, .1, .48, 'window', 'Glass', shadow=False)
    f('SchoolTransom', 21.3, 24.9, 6, 7, .2, .38, LIT)
    for z in (20.4, 25.8):
        k.cyl('SchoolColumn', .4, 7.1, (97.9, 4.05, z), color=TR)
    B('SchoolPorch', 97.2, 98.7, 7.6, 8.4, 19.6, 26.6, TR, 'Concrete')
    k.sign('SchoolSign', (.4, 1.8, 8), (98.4, 14.9, 23.1), 'SCHOOL', 'Left', color='green', text_color='white', light=('window_lit', 14, 1))
    f = face('W', 99)
    for u, n in ((17.4, 1), (26.6, 1)):
        for y in (2.6, 8.8):
            strip(f, u, u + 2.6, y, y + 3.4, n, sill=y < 8)
    board(f, 16.9, 20.4, 3.8, 10)
    strip(f, 31.4, 40, 2.8, 6.4, 3, lit=(0,))
    f = face('N', 16.8)
    for y in (2.6, 8.8):
        strip(f, 100.6, 115.4, y, y + 3.4, 3, lit=(2,) if y > 8 else (), sill=y < 8)
    f = face('S', 41.3)
    strip(f, 104.4, 110, 2.8, 6.4, 2)
    k.sign('SchoolSign', (8, 1.5, .3), (105, 10.2, 41.9), 'CITY SCHOOL', 'Back', color='green', text_color='white')
    for x0, x1, y0, y1, o, c in ((99.2, 101.2, .2, 8.2, .5, 'ivy'), (100.6, 102.8, .2, 4.6, .6, '#4c6b35')):
        f('Ivy', x0, x1, y0, y1, 0, o, c, 'LeafyGrass')
    strip(face('E', 111.4), 32, 40, 2.8, 6.4, 2)
    f = face('S', 29.7)
    strip(f, 112.8, 116.2, 8.8, 12.2, 1, sill=False)
    f('SideDoor', 112.8, 116.2, .2, 6.2, .3, .48, 'green')
    # collapsed east end: open rooms
    B('RuinFloor', 117, 125.6, .1, .5, 16.95, 29.6, '#8f8672', 'Concrete')
    B('RuinUpperFloor', 117.05, 121.4, 6.5, 7.2, 16.95, 23.4, 'concrete', 'Concrete')
    B('RuinRoom', 116.9, 117.12, .5, 13, 17.4, 29, 'plaster_green', 'Concrete')
    k.box('RuinSlab', (6.4, .7, 6.6), (120.6, 3.4, 26.4), (0, 6, -34), color='concrete', mat='Concrete')
    for x0, x1, h in ((117, 119.6, 12.6), (119.6, 122.4, 9), (122.4, 125.7, 4.6)):
        B('RuinWall', x0, x1, .1, h, 16.8, 17.6, BR, 'Brick')
    for z0, z1, h in ((17.6, 20.6, 5.6), (20.6, 24.4, 3), (27.4, 29.7, 4)):
        B('RuinWall', 124.8, 125.7, .1, h, z0, z1, 'brick_dark', 'Brick')
    B('Blackboard', 118.6, 123.4, 2.2, 4.4, 17.55, 17.8, '#2f4a3c')
    k.sign('ClassBoard', (.2, 3, 6), (117.25, 10, 23.6), 'CLASS 2B', 'Right', color='#2f4a3c', text_color='white')
    # yard and basketball court
    B('SchoolYard', 112, 126, .02, .13, 30, 44.6, 'grass_dry', 'Grass', shadow=False)
    B('SchoolYard', 98, 112, .02, .13, 42, 44.6, 'grass_dry', 'Grass', shadow=False)
    B('Court', 98, 126, .02, .14, 44.6, 70, '#7d4a38', 'Concrete', shadow=False)
    B('CourtInner', 101, 119, .1, .22, 46, 68.6, '#476074', 'Concrete', shadow=False)
    LN = dict(color='white', shadow=False)
    B('CourtLine', 100.7, 119.3, .06, .18, 45.7, 68.9, **LN)
    B('CourtLine', 101, 119, .15, .26, 57.15, 57.45, **LN)
    k.cyl('CourtCircle', 3, .06, (110, .27, 57.3), color='white', shadow=False)
    k.cyl('CourtCircle', 2.7, .06, (110, .31, 57.3), color='#7d4a38', shadow=False)
    for z0, z1, zl in ((46.3, 52.4, 52.4), (62.2, 68.3, 61.9)):
        B('CourtKey', 107, 113, .12, .26, z0, z1, '#7d4a38', shadow=False)
        B('CourtLine', 107, 113, .12, .26, zl, zl + .3, **LN)
    solid(109, 111, 68, 70)
    B('HoopPost', 109.6, 110.4, .1, 9, 69, 69.8, 'metal_dark', 'Metal')
    B('HoopArm', 109.7, 110.3, 8.2, 8.7, 67.2, 69, 'metal_dark', 'Metal')
    B('HoopArm', 109.7, 110.3, 7.4, 7.9, 41.2, 43, 'metal_dark', 'Metal')
    for z, y, s, r in ((67, 8.8, -1, 14), (43.2, 7.8, 1, 0)):
        k.box('Backboard', (5, 3.4, .3), (110, y, z), (0, 0, r), color='white')
        k.box('BackboardMark', (1.8, 1.3, .2), (110, y - .5, z + s * .1), (0, 0, r), color='red')
        k.cyl('HoopRim', .95, .2, (110 + r * .06, y - 1.2, z + s * 1.2), color='orange', rot=(0, 0, r))
    k.cyl('Basketball', .6, .9, (116, .65, 50), color='orange')
    # abandoned school bus
    solid(120, 126, 50, 68)
    YB = '#d99a26'
    B('SchoolBus', 120.4, 125.6, 1.2, 6.4, 50.3, 64.6, YB)
    B('BusHood', 120.8, 125.2, 1.2, 4, 64.6, 67.8, YB)
    B('BusRoof', 120.7, 125.3, 6.4, 6.9, 50.6, 64.3, '#e6dfc8')
    B('BusWindows', 120.25, 125.75, 4, 5.7, 51.2, 63.6, 'window')
    B('BusStripe', 120.2, 125.8, 2.8, 3.15, 50.4, 64.5, 'black')
    B('BusWindshield', 121, 125, 4.2, 6, 64.5, 64.8, 'window')
    B('BusBumper', 120.6, 125.4, 1, 1.8, 67.5, 68, 'metal_dark')
    for z in (53.4, 65.6):
        k.cyl('BusWheel', 1.2, 5.6, (123, 1.25, z), 'x', color='black')
        k.cyl('BusHub', .6, 5.7, (123, 1.25, z), 'x', color='metal', shadow=False)
    for z in (54, 56.8, 59.6):
        B('BusPillar', 120.2, 125.8, 3.95, 5.75, z - .2, z + .2, YB)
    B('BusGrille', 121.6, 124.4, 2.1, 3.4, 67.7, 67.95, 'black')
    for x in (121.1, 124.9):
        k.cyl('BusLamp', .4, .3, (x, 2.8, 67.8), 'z', color='paint', shadow=False)
    k.sign('BusSign', (3.6, .7, .2), (123, 6.2, 50.2), 'SCHOOL BUS', 'Front', color='black', text_color='yellow')

    # ------------------------------------------------ construction site, x 98..126 z 98..126
    B('SiteGround', 98, 126, .02, .15, 98, 126, 'dirt', 'Ground', shadow=False)
    solid(106, 126, 100, 126); solid(98, 106, 117, 126)
    # frame: 3 x 3 columns, four floors, stepping down to the fallen south east bay
    xs, zs = (110.6, 117.6, 124.6), (109.4, 116.8, 124.6)
    CC, F = 'concrete', 7.2
    top = {(0, 0): 4, (1, 0): 4, (2, 0): 3, (0, 1): 4, (1, 1): 4, (2, 1): 2, (0, 2): 3, (1, 2): 2, (2, 2): 1}
    for (i, j), n in top.items():
        x, z, h = xs[i], zs[j], n * F + (2.4 if n < 4 else 0)
        B('FrameColumn', x - .8, x + .8, .1, h, z - .8, z + .8, CC, 'Concrete')
        if n < 4:
            a = .4 if i > j else -.4
            k.cyl('Rebar', .14, 2.8, (x + a, h + 1.2, z + a), rot=(a * 20, 0, a * 20), color='rust', shadow=False)
    B('FrameBase', 109.2, 125.8, .1, .6, 108, 125.8, 'concrete_dark', 'Concrete')
    for n, x1, z1, x2, z2 in ((1, 125.8, 117.8, 118.8, 125.8), (2, 125.8, 117.8, 118.8, 125.8), (3, 125.8, 113.4, 118.6, 125.6), (4, 118.6, 117.8, 0, 0)):
        B('FloorSlab', 109.4, x1, n * F - .8, n * F, 108.2, z1, CC, 'Concrete')
        if x2:
            B('FloorSlab', 109.4, x2, n * F - .8, n * F - .04, z1, z2, CC, 'Concrete')
    k.box('FallenSlab', (6.6, .8, 8), (121.8, 3.6, 121.8), (38, 0, 0), color='#a8a498', mat='Concrete')
    # brick infill, tarps and stores on the floors
    for x0, x1, y0, y1, z0, z1 in ((111.4, 116.8, 7.2, 11.6, 124.2, 125), (111.4, 114.4, 14.4, 19.6, 108.9, 109.7),
                                   (110.2, 111, 21.6, 26, 110.2, 116)):
        B('BrickWall', x0, x1, y0, y1, z0, z1, BR, 'Brick')
    k.box('FloorTarp', (.2, 6, 6.4), (125.9, 11, 113), (0, 0, 3), color='blue', mat='Fabric')
    # scaffolding on the west side
    for z in (108.6, 114, 119.4, 124.8):
        for x in (106.5, 108.9):
            h = 24 if z < 118 else 17.4
            k.cyl('ScaffoldPole', .18, h, (x, h / 2 + .1, z), color='hazard' if x < 107 else 'metal', mat='Metal')
    for y, z0, z1 in ((4.8, 108.4, 125), (10.4, 108.4, 119.6), (15.6, 113.8, 125), (21, 108.4, 114.4)):
        B('ScaffoldDeck', 106.4, 109, y, y + .3, z0, z1, 'wood', 'WoodPlanks')
        B('ScaffoldRail', 106.35, 106.6, y + 2, y + 2.25, z0, z1, 'hazard')
    for y, z, a in ((7.8, 111.3, 45),):
        k.box('ScaffoldBrace', (.2, .2, 7.6), (106.4, y, z), (a, 0, 0), color='metal')
    k.box('ScaffoldNet', (.15, 5, 5.2), (106.2, 13, 122), (0, 0, 2), color='green', mat='Fabric', alpha=.25)
    k.sign('SiteSign', (.3, 3, 5.4), (106.15, 6.6, 122), 'KEEP\nOUT', 'Left', color='hazard', text_color='black')
    # tower crane, jib along x over the site
    cx, cz, Y, T = 121.5, 103.6, 'hazard', 37
    B('CraneBase', cx - 2.6, cx + 2.6, .1, 1.6, cz - 2.6, cz + 2.6, 'concrete_dark', 'Concrete')
    for a in (-1.1, 1.1):
        for b in (-1.1, 1.1):
            B('CraneMast', cx + a - .24, cx + a + .24, 1.6, T, cz + b - .24, cz + b + .24, Y)
    for i in range(5):
        y, s = 5.2 + i * 7, 1 if i % 2 else -1
        k.box('CraneBrace', (.26, 7.4, .26), (cx, y, cz + 1.1 * s), (0, 0, 17.5 * s), color=Y)
        k.box('CraneBrace', (.26, 7.4, .26), (cx - 1.1 * s, y, cz), (17.5 * s, 0, 0), color=Y)
    B('CraneTurntable', cx - 1.7, cx + 1.7, T, T + .9, cz - 1.7, cz + 1.7, 'metal_dark')
    B('CraneCab', cx - 1.3, cx + 1.3, T - 2.6, T + .4, cz + 1.5, cz + 4, 'white')
    B('CraneCabGlass', cx - 1.45, cx + .4, T - 1.6, T, cz + 1.9, cz + 4.15, 'window')
    for b in (-.9, .9):
        B('CraneJib', 97, 129.2, T + .9, T + 1.4, cz + b - .22, cz + b + .22, Y)
    B('CraneJibTop', 98, 121, T + 3, T + 3.35, cz - .17, cz + .17, Y)
    for i in range(5):
        k.box('JibBrace', (.24, 4.6, .24), (100 + i * 4.2, T + 2.1, cz), (0, 0, 66 if i % 2 else -66), color=Y)
    B('CranePeak', cx - .4, cx + .4, T + .9, T + 9, cz - .4, cz + .4, Y)
    k.box('CraneTie', (17.4, .18, .18), (cx - 8.4, T + 5.9, cz), (0, 0, 17), color='metal_dark')
    k.box('CraneTie', (8.6, .18, .18), (cx + 3.4, T + 5.2, cz), (0, 0, -51), color='metal_dark')
    B('CraneWeight', 126, 129, T - 1.4, T + 1.8, cz - 1.5, cz + 1.5, 'concrete_dark', 'Concrete')
    B('CraneBeacon', cx - .45, cx + .45, T + 9, T + 9.7, cz - .45, cz + .45, 'neon_red', 'Neon', light=('neon_red', 24, 1.4))
    B('CraneCable', 109.88, 110.12, 15, T + 1, cz - .12, cz + .12, 'black')
    B('CraneHook', 109.6, 110.4, 14.2, 15.2, cz - .4, cz + .4, 'hazard')
    k.box('CraneLoad', (7, 1.1, 1.1), (110, 13.4, cz), (0, 25, 7), color='rust', mat='CorrodedMetal')
    # store north of the frame: pipes and office
    for x, y in ((107.4, 1.2), (109.4, 1.2), (108.4, 2.9)):
        k.cyl('ConcretePipe', 1, 6.4, (x, y, 103.6), 'z', color='concrete', mat='Concrete')
        k.cyl('PipeHole', .7, 6.5, (x, y, 103.6), 'z', color='black', shadow=False)
    B('SiteOffice', 111.2, 118, .5, 7, 100.8, 106, 'plaster_green', 'Metal')
    B('SiteOfficeRoof', 110.9, 118.3, 6.8, 7.4, 100.4, 106.3, TR, 'Metal')
    f = face('N', 100.8)
    strip(f, 111.9, 114.3, 3.2, 5.4, 1, lit=(0,), sill=False)
    f('OfficeDoor', 115, 117.3, .8, 6.1, 0, .25, 'orange', 'Metal')
    # excavator in the south west corner
    ex, ez = 102.4, 122.4
    for z in (-2, 2):
        B('ExcavatorTrack', ex - 3.4, ex + 3.4, .1, 1.7, ez + z - .8, ez + z + .8, 'black')
    k.box('ExcavatorBody', (5.4, 2.2, 4.4), (ex + .5, 3, ez), (0, 10, 0), color='orange')
    k.box('ExcavatorEngine', (2, 1.2, 3.8), (ex + 2, 4.6, ez - .3), (0, 10, 0), color='metal_dark')
    k.box('ExcavatorCab', (2.4, 2.8, 2), (ex - .6, 5.3, ez + 1.2), (0, 10, 0), color='window')
    k.box('ExcavatorBoom', (1, 6.4, 1), (ex - 1.6, 5.8, ez - 1.9), (-32, 0, 14), color='orange')
    k.box('ExcavatorArm', (.8, 5.2, .8), (ex - 2.4, 5.6, ez - 4), (24, 0, 0), color='orange')
    k.box('ExcavatorBucket', (2.4, 1.8, 1.8), (ex - 2.4, 2.4, ez - 4.4), (20, 0, 0), color='metal_dark', mat='Metal')
