"""outer_se: gas station + car workshop, school with basketball court, corner construction site."""
import random


def build(k):
    R = random.Random(2041)

    def B(name, x0, x1, y0, y1, z0, z1, color='concrete', mat='SmoothPlastic', **kw):
        return k.box(name, (x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), color=color, mat=mat, **kw)

    def solid(x0, x1, z0, z1):
        k.obstacle((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0)

    def parapet(name, x0, x1, z0, z1, y, color, h=1.1, t=.8, sides='NSWE'):
        """Rim around a flat roof whose top is y; reaches .25 outside the wall."""
        a, b, c, d = x0 - .25, x1 + .25, z0 - .25, z1 + .25
        if 'N' in sides: B(name, a, b, y - .6, y + h, c, c + t, color)
        if 'S' in sides: B(name, a, b, y - .6, y + h, d - t, d, color)
        if 'W' in sides: B(name, a, a + t, y - .6, y + h - .06, c + t, d - t, color)
        if 'E' in sides: B(name, b - t, b, y - .6, y + h - .06, c + t, d - t, color)

    def ac(x, z, y, s=2.4):
        k.box('ACUnit', (s, 1.6, s), (x, y + .8, z), color='metal')
        k.cyl('ACFan', s * .36, .16, (x, y + 1.66, z), color='black', shadow=False)

    def rubble(x, z, r, n, y=.1, colors=('concrete_dark', 'concrete'), s=(.7, 1.9)):
        for _ in range(n):
            a = R.uniform(*s)
            k.box('Rubble', (a, a * .6, a * R.uniform(.6, 1)), (x + R.uniform(-r, r), y + a * .22, z + R.uniform(-r, r)),
                  (R.uniform(-20, 20), R.uniform(0, 90), R.uniform(-20, 20)), color=R.choice(colors), mat='Concrete')

    def ivy(pts, y):
        for x, z, a, b, h in pts:
            k.box('Ivy', (a, h, b), (x, y, z), (0, 0, 0), color=R.choice(('ivy', 'grass', '#4a6a33')), mat='Grass')

    def tuft(x, z, y=.1):
        s = R.uniform(1.2, 2.2)
        k.box('Grass', (s, .9, s * .8), (x, y + .3, z), (R.uniform(-8, 8), R.uniform(0, 90), 0), color=R.choice(('grass', 'grass_dry')), mat='Grass', shadow=False)

    def tyres(x, z, n, y=.15):
        k.cyl('TyrePile', 1.35, n * .9, (x, y + n * .45, z), color='black', mat='Plastic')
        k.cyl('TyrePile', 1.5, .55, (x + .1, y + n * .9 - .45, z - .1), color='#2a2b2e', mat='Plastic')
        k.cyl('TyreHole', .72, .1, (x + .1, y + n * .9 - .14, z - .1), color='#08090a', shadow=False)

    # ------------------------------------------------ gas station, x 16..38
    B('StationYard', 16, 52, .02, .14, 98, 126, 'concrete_dark', 'Concrete', shadow=False)
    for x in (24, 41):
        B('YardSeam', x, x + .3, .1, .18, 103.4, 116.6, 'asphalt_dark', shadow=False)
    k.box('OilStain', (6, .05, 4), (29, .18, 109), (0, 25, 0), color='asphalt_dark', shadow=False)
    # pump island, canopy on posts
    solid(16, 38, 98, 103)
    B('PumpIsland', 16.2, 37.8, .1, .7, 98.2, 102.8, 'paint', 'Concrete')
    for x in (17.6, 36.6):
        B('IslandCurb', x - .7, x + .7, .1, .85, 98.1, 102.9, 'hazard')
    for x in (23, 33.5):
        B('CanopyPost', x - .6, x + .6, .7, 10, 99.9, 101.1, 'white')
    for i, x in enumerate((25.8, 30.6)):
        t = (0, 0, 0) if i == 0 else (0, 12, 9)
        k.box('Pump', (2, 4, 1.7), (x, 2.7, 100.5), t, color='red')
        k.box('PumpScreen', (1.4, 1.1, 1.95), (x - (.12 if i else 0), 3.6, 100.5), t, color='window')
    # canopy: deck in panels, two are missing, east end sags
    B('CanopyBeam', 19.2, 35, 9.5, 10.2, 98.1, 98.7, 'metal_dark', 'Metal')
    B('CanopyBeam', 19.2, 35, 9.5, 10.2, 102.6, 103.2, 'metal_dark', 'Metal')
    for x, sag in ((23.1, 3.95), (33.1, 1.96)):
        B('CanopyPanel', x - sag, x + sag, 10.2, 10.8, 95.4, 105.8, 'white')
    B('CanopyPanel', 27.2, 31, 10.2, 10.75, 95.4, 98.9, 'white')
    k.box('CanopyPanelLoose', (3.7, .4, 5), (29.2, 9.4, 104), (28, 6, 4), color='paint')
    k.box('CanopySagging', (4, .6, 10.2), (37, 9.75, 100.6), (0, 0, -16), color='paint')
    B('CanopyTrim', 19, 35.1, 9.7, 11.3, 95, 95.4, 'red')
    B('CanopyTrim', 19, 27.1, 9.7, 11.3, 105.8, 106.2, 'red')
    B('CanopyTrim', 31.2, 35.1, 9.7, 11.3, 105.8, 106.2, 'red')
    B('CanopyTrim', 18.7, 19.1, 9.7, 11.25, 95.4, 105.8, 'red')
    k.sign('CanopySign', (7, 1.4, .2), (23, 10.5, 106.35), 'GAS', 'Back', color='red', text_color='white')
    k.sign('CanopySign', (9, 1.4, .2), (27, 10.5, 94.85), 'GAS & GO', 'Front', color='red', text_color='white')
    B('CanopyLamp', 20.4, 21.8, 9.95, 10.2, 100, 101.4, 'window_lit', 'Neon', light=('window_lit', 16, 1))
    ivy([(20.4, 97, 2.6, 3.2, .5), (22, 98.6, 2.2, 1.8, .4)], 10.95)
    # price sign
    B('PriceSignPost', 17.2, 18, .7, 9.4, 100.1, 100.9, 'metal_dark', 'Metal')
    B('PriceSignFrame', 14.4, 18.4, 9, 17, 99.9, 101.1, 'metal_dark')
    for f, z in (('Front', 99.8), ('Back', 101.2)):
        k.sign('PriceSign', (3.6, 2, .2), (16.4, 15.8, z), 'GAS', f, color='red')
        k.sign('PriceSign', (3.6, 5, .2), (16.4, 12.1, z), '95 9.99\nDSL 8.49\nEMPTY', f, color='white', text_color='black')
    # shop
    solid(16, 38, 117, 126)
    B('GasShop', 16.3, 37.7, .1, 8, 117.3, 125.7, 'plaster')
    B('GasShopStripe', 16.15, 37.85, 6.2, 7, 117.15, 125.85, 'red')
    B('GasShopRoof', 16.4, 37.6, 7.9, 8.15, 117.4, 125.6, 'roof')
    parapet('GasShopParapet', 16.3, 37.7, 117.3, 125.7, 8, 'white')
    B('ShopWindow', 18, 26.5, 1.6, 5.4, 117.05, 117.35, 'window')
    B('ShopWindowLit', 32.5, 36.5, 1.6, 5.4, 117.05, 117.35, 'window_lit', 'Neon', light=('window_lit', 14, 1))
    B('ShopDoor', 28, 31, .1, 5.6, 117.05, 117.35, 'metal_dark')
    for a in (-14, 10):
        k.box('Board', (9, .8, .25), (22.2, 3.6 + a * .05, 116.95), (0, 0, a), color='wood', mat='WoodPlanks')
    B('ShopWindow', 18.5, 24, 2.4, 5, 125.65, 125.95, 'window')
    B('ShopBackDoor', 32, 35, .1, 5.6, 125.65, 125.95, 'rust')
    k.box('Board', (6.4, .8, .22), (21.2, 3.7, 126), (0, 0, 12), color='wood', mat='WoodPlanks')
    k.wedge('ShopAwning', (10, 1.4, 2.4), (22.2, 6.3, 116.1), color='red')
    ac(20, 121, 8.15); ac(23.4, 121, 8.15, 2)
    B('RoofHole', 29.5, 34.5, 8.12, 8.22, 119.4, 123.4, 'black', shadow=False)
    for x, z, a in ((29.8, 121, 8), (34.3, 122, -14), (32, 119.6, 84), (31.6, 123.4, 95)):
        k.box('RoofBreak', (1, .5, 4.4), (x, 8.35, z), (0, a, 6), color='concrete_dark', mat='Concrete')
    k.box('RoofBeam', (.4, .4, 5.4), (32.6, 8.5, 121.4), (6, 24, 0), color='wood', mat='Wood')
    k.cyl('RoofVent', .5, 1.6, (26.6, 8.9, 123.6), color='metal')
    ivy([(17.4, 124.6, 3, 2.8, .6), (19.2, 125.9, 4.4, .7, 3.4)], 8.5)

    # ------------------------------------------------ workshop, x 52..70 z 98..126
    solid(52, 70, 98, 126)
    B('GarageSlab', 52, 70, .02, .3, 98, 114, '#77746c', 'Concrete')
    B('GarageHall', 52.3, 69.7, .1, 9, 114, 125.7, 'plaster_blue')
    B('GarageRoof', 52.1, 69.9, 8.9, 9.3, 113.7, 125.9, 'metal', 'Metal')
    for i in range(3):     # sawtooth roof lights
        z = 116 + i * 3.8
        k.wedge('SawRoof', (12.4, 2.2, 3.6), (59.2, 10.35, z), color='rust' if i == 1 else 'metal_dark', mat='CorrodedMetal' if i == 1 else 'Metal')
        B('SawGlass', 53.6, 64.8, 9.6, 11.1, z + 1.75, z + 1.95, 'window_lit' if i == 2 else '#7fa0ab', 'Neon' if i == 2 else 'SmoothPlastic')
    ac(67.6, 116.6, 9.3, 2.6)
    k.cyl('GarageChimney', .7, 5, (67.6, 11.5, 120.4), color='rust', mat='CorrodedMetal')
    k.cyl('ChimneyCap', 1.1, .3, (67.6, 14.3, 120.4), color='metal_dark')
    k.box('Tarp', (4, .25, 3.4), (67.6, 9.5, 123.8), (3, 12, 2), color='blue', mat='Fabric')
    B('GarageWindow', 55, 64, 4, 7, 125.65, 126, 'window')
    B('GarageDoor', 65.4, 68.4, .3, 6, 125.7, 126, 'rust')
    B('GarageInner', 54, 68, .3, 6.6, 113.7, 114.05, '#26343b')
    k.box('RollDoor', (14.4, 2.6, .4), (61, 6.4, 113.5), (0, 0, -4), color='metal', mat='Metal')
    # open bay: walls partly standing, bare roof frame, car on a lift
    B('BayWall', 52.3, 53.2, .3, 7.6, 107.6, 114, 'plaster_blue')
    B('BayWall', 68.8, 69.7, .3, 5, 108.8, 114, 'plaster_blue')
    for x in (52.75, 69.25):
        B('BayPost', x - .5, x + .5, .3, 9, 103, 104, 'metal_dark', 'Metal')
        B('BayBeam', x - .35, x + .35, 8.3, 9, 104, 113.7, 'rust', 'CorrodedMetal')
    k.sign('GarageSign', (17.6, 2.4, .6), (61, 9.7, 103.4), 'AUTO REPAIR', 'Front', color='orange', text_color='black')
    k.sign('GarageRoofSign', (12, 2, .4), (59.2, 7.9, 126.05), 'AUTO REPAIR', 'Back', color='orange', text_color='black')
    for x in (57.2, 64.8):
        B('LiftPost', x - .5, x + .5, .3, 8, 111, 112, 'hazard')
        B('LiftArm', x - .3, x + .3, 3.8, 4.2, 106, 111, 'hazard')
    B('LiftBridge', 56.7, 65.3, 8, 8.5, 111.1, 111.9, 'hazard')
    B('LiftedCar', 55, 67, 4.6, 6.3, 105.6, 110.6, 'red')
    B('LiftedCarCabin', 57.6, 63.8, 6.3, 7.9, 106, 110.2, 'window')
    B('LiftedCarRoof', 58.1, 63.3, 7.9, 8.15, 106, 110.2, 'red')
    B('OpenHood', 64.4, 66.8, 6.25, 6.42, 106.2, 110, 'black', shadow=False)
    B('Engine', 64.9, 66.2, 6.3, 6.8, 107.2, 109, 'metal', 'Metal')
    for x, z in ((57.4, 105.7), (64.6, 105.7), (57.4, 110.5)):
        k.cyl('CarWheel', 1.1, .8, (x, 4.5, z), 'z', color='black')
    for x, z, n in ((53.8, 100, 5), (57, 99.8, 3), (55.4, 102.6, 4), (60, 100.4, 2)):
        tyres(x, z, n, .3)
    k.cyl('TyreLoose', 1.4, .9, (62.8, 1.55, 99.6), 'x', (0, 60, 14), color='black')
    for x, z, c in ((68.3, 99.7, 'rust'), (67.4, 102, 'blue')):
        k.cyl('OilDrum', 1, 3, (x, 1.8, z), color=c, mat='Metal')
    ivy([(68.8, 125.8, 3, .7, 6)], 6.4)

    # ------------------------------------------------ school, x 98..126 z 16..42
    solid(98, 126, 16, 30); solid(98, 112, 30, 42)
    BR, TR = 'brick', 'paint'
    B('SchoolMain', 98.3, 117, .1, 12, 16.3, 29.7, BR, 'Brick')
    B('SchoolWing', 98.3, 111.7, .1, 9, 29.7, 41.7, BR, 'Brick')
    B('SchoolBand', 98.1, 117.1, 5.9, 6.5, 16.1, 29.9, TR)
    B('SchoolRoof', 98.5, 116.8, 11.9, 12.15, 16.5, 29.5, 'roof')
    B('WingRoof', 98.5, 111.5, 8.9, 9.15, 29.9, 41.5, 'roof')
    parapet('SchoolParapet', 98.3, 117, 16.3, 29.7, 12, TR, sides='NSW')
    parapet('WingParapet', 98.3, 111.7, 29.9, 41.7, 9, TR, sides='SWE')
    for y, z0, z1 in ((1.8, 17.6, 21.2), (1.8, 25, 28.4), (6.9, 17.6, 28.4)):   # west front in window strips
        B('SchoolWindows', 97.98, 98.35, y, y + 2.7, z0, z1, 'window')
    B('SchoolWindowLit', 97.98, 98.35, 2.4, 5.6, 32, 35.6, 'window_lit', 'Neon', light=('window_lit', 14, 1))
    B('SchoolWindows', 97.98, 98.35, 2.4, 5.6, 37, 40.4, 'window')
    B('SchoolWindows', 111.65, 111.98, 2.6, 6, 31.5, 39.5, 'window')
    B('SchoolWindows', 112.6, 116.4, 7.4, 10.4, 29.65, 30, 'window')
    B('SchoolDoor', 113, 116, .1, 5, 29.65, 30, 'green')
    for y in (1.8, 7.4):
        B('SchoolWindows', 100.5, 114.5, y, y + 3, 16, 16.35, 'window')
    for z, a in ((33.8, 14), (38.6, -10), (19.5, -8)):
        k.box('Board', (.25, .8, 4.6), (97.85, 3.8, z), (a, 0, 0), color='wood', mat='WoodPlanks')
    B('SchoolPorch', 96.2, 98.3, 5.7, 6.3, 21, 25.2, TR)
    B('SchoolGate', 97.95, 98.35, .1, 5.2, 21.8, 24.4, 'green')
    k.sign('SchoolSign', (.4, 1.8, 10), (97.9, 10.7, 23.1), 'SCHOOL', 'Left', color='green', text_color='white')
    k.sign('SchoolSign', (7, 1.5, .3), (102.9, 10.1, 42.1), 'CITY SCHOOL', 'Back', color='green', text_color='white')
    k.sign('RoofHelp', (9.5, .08, 4), (104.6, 12.2, 26.4), 'HELP', 'Top', color='roof', text_color='white')
    # roof props
    k.cyl('BellTowerTank', 2.4, 3.6, (102.4, 15.6, 20), color='rust', mat='CorrodedMetal')
    k.cyl('TankLid', 2.7, .5, (102.4, 17.6, 20), color='metal_dark')
    B('TankStand', 100.6, 104.2, 12.1, 13.8, 18.2, 21.8, 'metal_dark')
    ac(107.4, 19, 12.15, 2.8); ac(110.8, 19, 12.15, 2.8)
    B('RoofDuct', 106.4, 112.4, 12.15, 13, 21, 22, 'metal', 'Metal')
    B('SkylightFrame', 101.4, 108.4, 9.1, 9.7, 32.6, 37.4, 'metal_dark')
    for x in (101.8, 105.1):
        B('SkylightGlass', x, x + 2.9, 9.6, 9.85, 33, 37, '#7fa0ab')
    k.cyl('Antenna', .12, 6, (113.4, 15.1, 27), color='metal_dark')
    k.box('AntennaBar', (2.6, .15, .15), (113.4, 17.4, 27), (0, 25, 0), color='metal_dark')
    ivy([(99.8, 40.3, 3.2, 3.2, .5)], 9.35)
    ivy([(100.2, 41.9, 3, .6, 5), (102.4, 41.85, 1.6, .5, 2.6), (98.1, 41, .7, 2, 3.2)], 6.6)
    # collapsed east end: open rooms
    B('RuinFloor', 117, 125.7, .1, .5, 16.3, 29.7, '#8f8672', 'Concrete')
    B('RuinUpperFloor', 117, 121.4, 5.8, 6.5, 16.6, 23.4, 'concrete', 'Concrete')
    k.box('RuinSlab', (6.4, .7, 6.6), (120.6, 3.4, 26.4), (0, 6, -34), color='concrete', mat='Concrete')
    for x0, x1, h in ((117, 119.6, 11), (119.6, 122.4, 8.2), (122.4, 125.7, 4.6)):
        B('RuinWall', x0, x1, .1, h, 16.3, 17.2, 'brick_dark', 'Brick')
    for z0, z1, h in ((17.2, 20.6, 5.6), (20.6, 24.4, 3), (27.4, 29.7, 4)):
        B('RuinWall', 124.8, 125.7, .1, h, z0, z1, 'brick_dark', 'Brick')
    B('RuinWall', 121.4, 124.8, .1, 2.2, 28.8, 29.7, 'brick_dark', 'Brick')
    B('Blackboard', 118.6, 123.4, 2.2, 4.4, 17.15, 17.4, '#2f4a3c')
    for i in (0, 3):
        B('Desk', 119 + (i % 2) * 3, 120.8 + (i % 2) * 3, 1.6, 1.9, 19 + (i // 2) * 2.4, 20.2 + (i // 2) * 2.4, 'wood', 'Wood')
    rubble(122, 26, 2.7, 5, .5, ('brick', 'brick_dark', 'concrete_dark'))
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
    B('HoopArm', 109.7, 110.3, 7.4, 7.9, 41.7, 43, 'metal_dark', 'Metal')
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
    B('BusRoofHole', 121.6, 124.6, 6.85, 6.97, 52, 55.4, 'black', shadow=False)
    k.box('BusTarp', (6, .25, 4), (123, 7.05, 57.4), (0, 8, 3), color='#5d6e4a', mat='Fabric')
    k.sign('BusSign', (3.6, .7, .2), (123, 6.2, 50.2), 'SCHOOL BUS', 'Front', color='black', text_color='yellow')
    for x, z in ((114.4, 33), (118, 36.4), (123, 32.6), (100.5, 43.4), (99.4, 56)):
        tuft(x, z)

    # ------------------------------------------------ construction site, x 98..126 z 98..126
    B('SiteGround', 98, 126, .02, .15, 98, 126, 'dirt', 'Ground', shadow=False)
    k.box('SiteTrack', (1.2, .05, 13), (100.6, .19, 108), (0, 8, 0), color='#463828', shadow=False)
    k.box('SiteTrack', (1.2, .05, 13), (103.8, .19, 108.4), (0, 8, 0), color='#463828', shadow=False)
    solid(106, 126, 100, 126); solid(98, 106, 117, 126)
    # frame: 3 x 3 columns, two floors, the south east bay has fallen in
    xs, zs = (110.6, 117.6, 124.6), (109.4, 116.8, 124.6)
    CC = 'concrete'
    for i, x in enumerate(xs):
        for j, z in enumerate(zs):
            h = 9 if (i, j) == (2, 2) else 17.4 if (i, j) in ((2, 1), (1, 2)) else 14.1
            B('FrameColumn', x - .8, x + .8, .1, h, z - .8, z + .8, CC, 'Concrete')
            if (i, j) in ((2, 2), (2, 1), (1, 2), (0, 0)):
                for a, b in ((-.4, -.4), (.4, .4)):
                    k.cyl('Rebar', .1, 2.6, (x + a, h + 1.2, z + b), rot=(a * 14, 0, b * 14), color='rust', shadow=False)
    B('FrameBase', 109.2, 125.8, .1, .6, 108, 125.8, 'concrete_dark', 'Concrete')
    B('FloorSlab', 109.4, 125.8, 6.6, 7.4, 108.2, 117.8, CC, 'Concrete')
    B('FloorSlab', 109.4, 118.8, 6.6, 7.36, 117.8, 125.8, CC, 'Concrete')
    B('RoofSlab', 109.4, 125.8, 14, 14.8, 108.2, 113.4, CC, 'Concrete')
    B('RoofSlab', 109.4, 116.6, 14, 14.76, 113.4, 125.8, CC, 'Concrete')
    B('EdgeBeam', 116.6, 125.4, 14.05, 14.7, 116.4, 117.2, 'concrete_dark', 'Concrete')
    k.box('FallenSlab', (6.6, .8, 8), (121.8, 3.6, 121.8), (38, 0, 0), color='#a8a498', mat='Concrete')
    rubble(121.4, 120.6, 2.6, 4, .6)
    B('BrickWall', 111.4, 116.8, 7.4, 10.8, 124.2, 125, BR, 'Brick')
    B('BrickWall', 111.4, 114, 10.8, 12.4, 124.2, 125, BR, 'Brick')
    B('BrickPallet', 111, 113.4, 14.8, 16.4, 110, 112, 'brick', 'Brick')
    B('PlankStack', 118.4, 123.6, 14.8, 15.5, 109.2, 111.4, 'wood', 'WoodPlanks')
    k.box('RoofTarp', (5, .25, 5.4), (113, 15, 120.6), (0, 14, 2), color='blue', mat='Fabric')
    # scaffolding on the west side
    for z in (108.6, 114, 119.4, 124.8):
        for x in (106.5, 108.9):
            k.cyl('ScaffoldPole', .18, 16.6, (x, 8.4, z), color='hazard' if x < 107 else 'metal', mat='Metal')
    for y, z0, z1 in ((4.6, 108.4, 125), (9.4, 108.4, 119.6), (14.2, 113.8, 125)):
        B('ScaffoldDeck', 106.4, 109, y, y + .3, z0, z1, 'wood', 'WoodPlanks')
        B('ScaffoldRail', 106.35, 106.6, y + 2, y + 2.25, z0, z1, 'hazard')
    k.box('ScaffoldBrace', (.2, .2, 7), (106.35, 7, 111.3), (40, 0, 0), color='metal')
    k.box('ScaffoldNet', (.15, 4.4, 5), (106.2, 11.8, 122), (0, 0, 3), color='green', mat='Fabric', alpha=.25)
    k.sign('SiteSign', (.3, 3, 5.4), (106.15, 6.6, 122), 'KEEP\nOUT', 'Left', color='hazard', text_color='black')
    # tower crane, jib along x over the site
    cx, cz, Y = 121.5, 103.6, 'hazard'
    B('CraneBase', cx - 2.6, cx + 2.6, .1, 1.6, cz - 2.6, cz + 2.6, 'concrete_dark', 'Concrete')
    for a in (-1, 1):
        for b in (-1, 1):
            B('CraneMast', cx + a - .22, cx + a + .22, 1.6, 20, cz + b - .22, cz + b + .22, Y)
    for i in range(5):
        y = 3.4 + i * 3.6
        s = 1 if i % 2 else -1
        k.box('CraneBrace', (.2, 4, .2), (cx, y, cz + 1), (0, 0, 31 * s), color=Y)
        k.box('CraneBrace', (.2, 4, .2), (cx - 1, y, cz), (31 * s, 0, 0), color=Y)
    B('CraneTurntable', cx - 1.5, cx + 1.5, 20, 20.7, cz - 1.5, cz + 1.5, 'metal_dark')
    B('CraneCab', cx - 1.2, cx + 1.2, 18, 20.2, cz + 1.4, cz + 3.6, 'white')
    B('CraneCabGlass', cx - 1.35, cx + .4, 18.8, 19.9, cz + 1.7, cz + 3.75, 'window')
    for b in (-.8, .8):
        B('CraneJib', 97, 129.2, 20.7, 21.1, cz + b - .2, cz + b + .2, Y)
    B('CraneJibTop', 98, 121, 22.3, 22.6, cz - .15, cz + .15, Y)
    for i in range(6):
        k.box('JibBrace', (.2, 2.5, .2), (100 + i * 3.7, 21.7, cz), (0, 0, 50 if i % 2 else -50), color=Y)
    B('CranePeak', cx - .3, cx + .3, 20.7, 25.6, cz - .3, cz + .3, Y)
    k.box('CraneTie', (12.4, .15, .15), (cx - 6, 23.9, cz), (0, 0, 14.5), color='metal_dark')
    k.box('CraneTie', (7.6, .15, .15), (cx + 3.4, 23.4, cz), (0, 0, -34), color='metal_dark')
    B('CraneWeight', 126.2, 129, 19.2, 21.6, cz - 1.3, cz + 1.3, 'concrete_dark', 'Concrete')
    B('CraneBeacon', cx - .4, cx + .4, 25.4, 25.9, cz - .4, cz + .4, 'neon_red', 'Neon', light=('neon_red', 18, 1.2))
    B('CraneCable', 109.9, 110.1, 9.8, 20.8, cz - .1, cz + .1, 'black')
    k.box('CraneLoad', (6, .9, .9), (110, 9.2, cz), (0, 25, 7), color='rust', mat='CorrodedMetal')
    # store north of the frame: pipes, container, mixer
    for x, y in ((107.4, 1.2), (109.4, 1.2), (108.4, 2.9)):
        k.cyl('ConcretePipe', 1, 6.4, (x, y, 103.6), 'z', color='concrete', mat='Concrete')
        k.cyl('PipeHole', .7, 6.5, (x, y, 103.6), 'z', color='black', shadow=False)
    B('SiteOffice', 111.2, 118, .1, 5.6, 100.4, 106, 'plaster_green')
    B('SiteOfficeRoof', 111, 118.2, 5.6, 6, 100.2, 106.2, 'metal', 'Metal')
    B('SiteOfficeWindow', 112.4, 115, 2.4, 4.4, 100.15, 100.5, 'window')
    k.box('SiteOfficeTarp', (4, .2, 4.4), (113.6, 6.15, 103), (0, 10, 2), color='orange', mat='Fabric')
    ac(116.7, 103.6, 6, 1.8)
    # excavator in the south west corner
    ex, ez = 102.4, 122.4
    for z in (-2, 2):
        B('ExcavatorTrack', ex - 3.4, ex + 3.4, .1, 1.7, ez + z - .8, ez + z + .8, 'black')
    k.box('ExcavatorBody', (5.4, 2.2, 4.4), (ex + .5, 3, ez), (0, 10, 0), color='orange')
    k.box('ExcavatorEngine', (2, 1.2, 3.8), (ex + 2, 4.6, ez - .3), (0, 10, 0), color='metal_dark')
    k.box('ExcavatorCab', (2.4, 2.8, 2), (ex - .6, 5.3, ez + 1.2), (0, 10, 0), color='window')
    k.box('ExcavatorCabRoof', (2.6, .3, 2.2), (ex - .6, 6.8, ez + 1.2), (0, 10, 0), color='orange')
    k.box('ExcavatorBoom', (1, 6, 1), (ex - 1.6, 5.6, ez - 1.9), (-32, 0, 14), color='orange')
    k.box('ExcavatorArm', (.8, 5, .8), (ex - 2.4, 5.4, ez - 4.2), (24, 0, 0), color='orange')
    k.box('ExcavatorBucket', (2.4, 1.8, 1.8), (ex - 2.4, 2.4, ez - 4.2), (20, 0, 0), color='metal_dark', mat='Metal')
    for x, z in ((99.2, 99.6), (99, 115.4)):
        k.cyl('TrafficCone', .45, 1.2, (x, .75, z), color='orange')
