"""Outer NE: downtown shops, old cinema, half-collapsed office block."""
import math, random


class Front:
    """Local frame: origin on the ground at the middle of the shop front, local +Z points at the street."""
    def __init__(s, k, ox, oz, yaw):
        s.k, s.ox, s.oz, s.yaw = k, ox, oz, yaw
        s.c, s.s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

    def _p(s, p):
        return (s.ox + p[0] * s.c + p[2] * s.s, p[1], s.oz - p[0] * s.s + p[2] * s.c)

    def _r(s, r):
        return (r[0], r[1] + s.yaw, r[2])

    def box(s, n, size, pos, rot=(0, 0, 0), **a): return s.k.box(n, size, s._p(pos), s._r(rot), **a)
    def wedge(s, n, size, pos, rot=(0, 0, 0), **a): return s.k.wedge(n, size, s._p(pos), s._r(rot), **a)
    def cyl(s, n, r, l, pos, axis='y', rot=(0, 0, 0), **a): return s.k.cyl(n, r, l, s._p(pos), axis, s._r(rot), **a)
    def sign(s, n, size, pos, text, **a): return s.k.sign(n, size, s._p(pos), text, face='Back', rot=(0, s.yaw, 0), **a)


def shop(f, w, d, h, wall, mat, name, sign_col, awn, trim='white', roof='flat', lit=None, sides=(-1, 1), torn=False, floors=1, text='white'):
    f.box('ShopBody', (w, h, d), (0, h / 2, -d / 2), color=wall, mat=mat)
    f.box('ShopGlass', (w - 1.6, 4, .3), (0, 2.4, .1), color='window', mat='Glass')
    f.sign('ShopSign', (w - .8, 1.9, .5), (0, 7.6, .25), name, color=sign_col, text_color=text)
    # striped awning; a torn one hangs down on one side
    tilt, y = ((24, 0, 7), 5.3) if torn else ((24, 0, 0), 5.6)
    f.box('Awning', (w - .5, .25, 3.3), (0, y, 1.7), tilt, color=awn, mat='Fabric')
    n = 2
    for i in range(n):
        if torn and i == n - 1:
            continue
        x = (i - (n - 1) / 2) * (w - .5) / n
        f.box('AwningStripe', ((w - .5) / 4.6, .37, 3.34), (x, y + (x * .12 if torn else 0), 1.7), tilt, color='white', mat='Fabric', shadow=False)
    # upper windows
    m = 2 if w < 11 else 3
    for fl in range(floors):
        yy = 10.8 + fl * 4.6
        for i in range(m):
            x = (i - (m - 1) / 2) * w / m
            on = lit == (fl, i)
            f.box('Window', (w / m - 1.6, 2.7, .3), (x, yy, .1), color='window_lit' if on else 'window',
                  mat='Neon' if on else 'SmoothPlastic', light=('window_lit', 14, 1.2) if on else None)
            if (i + fl + int(w)) % 2 and not on:
                f.box('Plank', (w / m - .9, .6, .2), (x, yy, .34), (0, 0, 14), color='wood', mat='WoodPlanks', shadow=False)
    if roof == 'flat':
        f.box('RoofTop', (w - 1.2, .2, d - 1.2), (0, h + .1, -d / 2), color='roof', mat='Slate')
        f.box('ParapetFront', (w, 1.8, .7), (0, h + .9, -.35), color=trim)
        f.box('ParapetBack', (w, .9, .6), (0, h + .45, -d + .3), color=wall, mat=mat)
        for sx in sides:
            f.box('ParapetSide', (.6, .9, d - 1.3), (sx * (w / 2 - .3), h + .45, -d / 2 - .05), color=wall, mat=mat)
    else:
        rh = 4.2
        f.wedge('GableBack', (w - .1, rh, d / 2 + .4), (0, h + rh / 2, -d * .75 - .2), color=roof, mat='Slate')
        f.wedge('GableFront', (w - .1, rh, d / 2 + .4), (0, h + rh / 2, -d * .25 + .2), (0, 180, 0), color=roof, mat='Slate')
        f.box('Ridge', (w, .5, .8), (0, h + rh, -d / 2), color='roof', mat='Slate')


def ac(k, x, y, z, rot=0):
    k.box('AC', (2.8, 1.7, 2.4), (x, y + .85, z), (0, rot, 0), color='metal', mat='Metal')
    k.cyl('ACFan', .85, .2, (x, y + 1.8, z), color='metal_dark', shadow=False)


def tank(k, x, y, z, r=2):
    for sx in (-1, 1):
        k.box('TankLegs', (.4, 1.8, 2 * r - .8), (x + sx * (r - .8), y + .9, z), color='metal_dark')
    k.cyl('WaterTank', r, 3, (x, y + 3.3, z), color='rust', mat='WoodPlanks')
    k.cyl('TankLid', r * .7, .5, (x, y + 5.05, z), color='metal_dark')


def antenna(k, x, y, z, h=4):
    k.box('AntennaMast', (.25, h, .25), (x, y + h / 2, z), (0, 0, 5), color='metal')
    for i in range(2):
        k.box('AntennaArm', (2.4 - i * .5, .15, .15), (x, y + h - .4 - i * .7, z), (0, 30, 5), color='metal', shadow=False)


def ivy(k, spots):
    for sz, p in spots:
        k.box('Ivy', sz, p, color='ivy', mat='LeafyGrass')


def scatter(k, R, x0, x1, z0, z1, n, cols, name='Rubble', mat='Concrete', big=1.3):
    for _ in range(n):
        s = R.uniform(.5, big)
        k.box(name, (s, s * .55, s * R.uniform(.7, 1.3)), (R.uniform(x0, x1), .12 + s * .2, R.uniform(z0, z1)),
              (R.uniform(-12, 12), R.uniform(0, 90), R.uniform(-12, 12)), color=R.choice(cols), mat=mat, shadow=False)


def shops_north(k, R):
    """x 16..43 terrace, passage 43..58, cafe 58..70. Fronts at z -98 look at the street z -84."""
    F = lambda x: Front(k, x, -98, 0)
    shop(F(20.5), 9, 24, 14, 'brick', 'Brick', 'BOOKS', 'green', 'green', sides=(-1,))
    shop(F(30), 10, 24, 17.5, 'plaster_blue', 'Concrete', 'PHARMACY', 'white', 'blue', roof='red', floors=2, lit=(1, 0), text='green')
    shop(F(39), 8, 24, 15.2, 'plaster', 'Concrete', 'BARBER', 'red', 'red', sides=(1,), torn=True, trim='concrete')
    shop(F(64), 12, 24, 14, 'plaster_green', 'Concrete', 'CAFE', 'orange', 'orange', floors=1)
    k.obstacle(29.5, -112, 27, 28)
    k.obstacle(64, -112, 12, 28)
    # pharmacy cross + barber pole
    k.box('NeonCross', (2.4, .8, .4), (25.9, 12.2, -97.1), color='neon_green', mat='Neon', light=('neon_green', 14, 1.5))
    k.box('NeonCross', (.8, 2.4, .5), (25.9, 12.2, -97.1), color='neon_green', mat='Neon')
    for i, c in enumerate(('red', 'white', 'blue')):
        k.cyl('BarberPole', .45, .7, (42.4, 9.6 + i * .7, -97.4), color=c)
    # BOOKS roof: skylight, AC, crates, tarp
    y = 14.2
    k.wedge('Skylight', (4, 1.8, 2.6), (20, y + .9, -110.3), color='window', mat='Glass')
    k.wedge('Skylight', (4, 1.8, 2.6), (20, y + .9, -107.7), (0, 180, 0), color='plaster_blue', mat='Glass')
    ac(k, 22, y, -117)
    k.box('Tarp', (4.6, .15, 5), (19.4, y + .55, -102.6), (0, 14, 5), color='blue', mat='Fabric')
    k.cyl('Vent', .5, 1.6, (18, y + .8, -116), color='metal')
    # PHARMACY gable: chimney, dormer, missing tiles
    k.box('Chimney', (1.8, 5, 1.8), (32.6, 20.6, -114.5), color='brick_dark', mat='Brick')
    for x, z, a in ((27.6, -103.2, 0), (31.6, -106.5, 20)):
        k.box('RoofHole', (2.6, .3, 2.4), (x, 17.5 + 4.2 * (-97.6 - z) / 12.4, z), (18.7, 0, 0), color='black')
    # BARBER roof: water tank, collapsed patch
    y = 15.4
    tank(k, 39, y, -115.5)
    k.box('RoofHole', (4.6, .15, 5), (39, y + .08, -105), (0, 12, 0), color='black', shadow=False)
    for i in range(3):
        k.box('RoofBeam', (5.6, .4, .5), (39, y + .3, -106.6 + i * 1.7), (0, R.uniform(-14, 14), R.uniform(-5, 5)), color='wood_dark', mat='Wood')
    antenna(k, 41, y, -110.2)
    # CAFE roof terrace: umbrellas, tables, AC, planter
    y = 14.2
    k.box('Deck', (9.6, .2, 9.6), (64, y + .1, -104.4), color='wood', mat='WoodPlanks')
    for x, z, c, t in ((61.5, -106.5, 'red', 0), (66.4, -102.6, 'yellow', 16)):
        k.cyl('Umbrella', 2.1, .3, (x, y + 3.3, z), rot=(t, 0, t), color=c, mat='Fabric')
        k.cyl('UmbrellaTop', 1.1, .35, (x, y + 3.6, z), rot=(t, 0, t), color='white', mat='Fabric', shadow=False)
        k.cyl('UmbrellaPole', .12, 3.3, (x, y + 1.6, z), rot=(t, 0, t), color='metal')
        k.cyl('Table', .9, .2, (x, y + 1.3, z), color='white')
    ac(k, 65, y, -117, 8)
    k.box('Planter', (9.6, 1, 1.2), (64, y + .5, -110.4), color='wood_dark', mat='Wood')
    ivy(k, [((9.8, .7, 1.5), (64, y + 1.3, -110.4)), ((.5, 9, 7), (57.9, 9.5, -117)), ((5, .4, 4), (61.2, y + .25, -119.3)),
            ((.5, 7, 5), (43.1, 11.5, -118.5)), ((.4, 11, 6), (15.9, 8.6, -103))])
    k.sign('CafeSideSign', (.3, 3, 8), (57.85, 9.5, -106), 'HOT COFFEE', face='Left', color='brick_dark', text_color='yellow')
    k.box('SideWindows', (.3, 2.6, 12), (15.9, 11, -114), color='window')
    k.box('SideWindows', (.3, 2.6, 12), (70.05, 10.8, -111), color='window')
    k.box('RearWindows', (24, 2.4, .3), (29.5, 9.4, -122.05), color='window')
    # backyards: lean-tos and dumpster behind the terrace
    for x, w, c in ((20.5, 8, 'rust'), (39, 7, 'metal')):
        k.box('Shed', (w, 5, 3.9), (x, 2.5, -124), color='concrete_dark', mat='Concrete')
        k.box('ShedRoof', (w + .4, .3, 4.6), (x, 5.5, -123.9), (-10, 0, 0), color=c, mat='CorrodedMetal')
    k.box('Dumpster', (5, 3, 3), (30, 1.6, -124), color='green', mat='Metal')
    k.box('DumpsterLid', (5.2, .25, 3.2), (30, 3.4, -124), (-10, 0, 0), color='metal_dark')
    k.box('Crates', (8, 3, 3), (64, 1.5, -124), color='wood', mat='WoodPlanks')
    # passage: paving, grass, string lights, litter
    k.box('Alley', (14.9, .16, 28), (50.5, .08, -112), color='concrete_dark', mat='Cobblestone')
    for x, z, w, d in ((46, -120, 5, 7), (55, -104, 4.5, 8), (47, -101.5, 3.5, 4)):
        k.box('Weeds', (w, .1, d), (x, .2, z), (0, R.uniform(-15, 15), 0), color='grass', mat='Grass', shadow=False)
    for z in (-104,):
        k.box('LightString', (15.2, .12, .12), (50.5, 9.6, z), color='black', shadow=False)
        for i in range(3):
            k.box('Bulb', (.5, .6, .5), (46.5 + i * 4, 9.3, z), color='yellow' if (i + z) % 3 else 'metal_dark', shadow=False)
    scatter(k, R, 45, 56, -123, -101, 3, ['brick', 'wood', 'concrete'])


def cinema(k, R):
    """x 98..126, z -40..-16. Front to the west (street x 84), long side to the south."""
    y0, z0, z1 = 0, -40, -16
    k.obstacle(112, -28, 28, 24)
    k.box('CinemaFoyer', (9, 13, 24), (102.5, 6.5, -28), color='plaster', mat='Concrete')
    # stepped front
    for w, h in ((24, 14.5), (15, 17.5), (7, 20.5)):
        k.box('CinemaFacade', (1.2 + (24 - w) * .03, h - 13, w), (98.7, (h + 13) / 2, -28), color='red' if w == 15 else 'plaster', mat='Concrete')
    for z in (-37.5, -18.5):
        k.box('FacadeFin', (.5, 14.5, 1.2), (97.8, 7.25, z), color='red')
    k.box('CinemaDoors', (.3, 5, 10), (97.9, 2.5, -28), color='window', mat='Glass')
    for z in (-31, -25):
        k.box('DoorBoards', (.3, .8, 5), (97.65, 2.8, z), (R.uniform(-15, 15), 0, 0), color='wood', mat='WoodPlanks', shadow=False)
    for z, c in ((-35.5, 'orange'), (-20.5, 'blue')):
        k.box('Poster', (.3, 3.6, 2.2), (97.75, 3, z), color=c, shadow=False)
    # marquee
    k.box('Marquee', (3.4, 2.8, 17), (96.1, 8.2, -28), color='red')
    k.box('MarqueeTop', (2.8, .2, 16), (96.1, 9.7, -28), color='roof')
    k.sign('MarqueeSign', (.3, 2, 15.6), (94.3, 8.2, -28), 'LAST SHOW TONIGHT', face='Left', color='white', text_color='black')
    k.sign('MarqueeSide', (2.8, 2, .3), (96.1, 8.2, -19.4), 'CLOSED', face='Back', color='white', text_color='red')
    k.box('MarqueeNeon', (3.7, .3, 17.4), (95.9, 6.75, -28), color='neon_orange', mat='Neon', light=('neon_orange', 20, 1.5))
    k.box('MarqueeNeon', (3.6, .25, 17.3), (95.9, 9.65, -28), color='neon_red', mat='Neon')
    # rooftop letters, one leaning
    for i, c in enumerate('CINEMA'):
        a = 24 if i == 4 else 0
        k.sign('CinemaLetter', (2.6, 3.2, .5), (99.3 + i * 2.9 + (0 if i < 3 else 0), 19.9 - (0.7 if a else 0), -15.95 - .6), c, face='Back', rot=(0, 0, a), color='red', text_color='yellow')
    k.box('LetterRail', (17.5, .4, .4), (106.6, 18.1, -16.7), color='metal_dark')
    for x in (100, 104.4):
        k.box('LetterPost', (.35, 5.4, .35), (x, 15.6, -16.9), color='metal_dark')
    # auditorium shell x 107..126, collapsed roof shows seats and screen
    H = 17
    for z in (-39.5, -16.5):
        k.box('CinemaWall', (19, H, 1), (116.5, H / 2, z), color='brick', mat='Brick')
    k.box('CinemaWall', (1, H, 22), (125.5, H / 2, -28), color='brick', mat='Brick')
    k.box('CinemaWall', (1, H - 13, 22), (107.5, 15, -28), color='brick', mat='Brick')
    k.box('Floor', (17.5, .3, 22), (116.5, 2.4, -28), color='#4a2a2a', mat='Fabric')
    k.box('ScreenFrame', (.4, 11, 18), (124.8, 9.6, -28), color='wood_dark')
    k.box('Screen', (.3, 9.4, 16), (124.5, 9.8, -28), color='white')
    for i in range(4):
        for z, d in ((-28, 17),):
            k.box('Seats', (1, 1.7, d), (111.5 + i * 2.3, 3.5 + (4 - i) * .4, z), (0, R.uniform(-3, 3), 0), color='red', mat='Fabric')
    k.box('AuditRoof', (18.8, .8, 5.6), (116.5, H - .1, -36.6), color='roof', mat='Slate')
    k.box('AuditRoof', (18.8, .8, 3), (116.5, H - .1, -18.1), color='roof', mat='Slate')
    k.box('AuditRoof', (4, .8, 14.3), (109.8, H - .1, -26.7), color='roof', mat='Slate')
    for x, z, w, d, a in ((113, -32.6, 3, 3, 8), (121.8, -33, 6, 2.6, -6), (122.6, -20.7, 4.2, 3, 7), (112.8, -25, 2.8, 4, 6)):
        k.box('RoofJag', (w, .5, d), (x, H - .3, z), (R.uniform(-8, 8), a, R.uniform(-8, 8)), color='concrete_dark', mat='Slate')
    for x in (114, 118, 122):
        k.box('Truss', (.45, .6, 17), (x, H - .5, -26.8), (R.choice((0, 0, 9)), 0, 0), color='rust', mat='CorrodedMetal')
    for x, z, w in ((116, -28, 4), (120, -25, 3)):
        k.box('FallenRoof', (w, .5, 4), (x, 5.8, z), (18, 30, -14), color='roof', mat='Slate')
    # roof kit
    k.box('FoyerRoof', (7.4, .2, 22.6), (103, 13.1, -28), color='roof', mat='Slate')
    k.box('ParapetN', (7.65, 1, .6), (103.16, 13.5, -39.7), color='plaster'); k.box('ParapetS', (7.65, 1, .6), (103.16, 13.5, -16.3), color='plaster')
    ac(k, 103.6, 13.2, -29.5)
    k.box('Projection', (4, 3.4, 5), (104.8, 14.8, -22.5), color='concrete', mat='Concrete')
    ac(k, 121, 17.3, -36.8); k.cyl('Vent', .8, 1.8, (113, 18.2, -37), color='metal')
    k.box('Duct', (6, 1, 1.2), (117, 17.8, -37.8), color='metal', mat='Metal')
    # south wall: posters, mural, ivy
    k.sign('NowShowing', (13, 2.2, .3), (115.5, 11.8, -15.9), 'NOW SHOWING', face='Back', color='brick_dark', text_color='yellow')
    for i, c in enumerate(('blue', 'yellow', 'green', 'plaster')):
        x = 110.6 + i * 3.6
        k.box('Poster', (2.5, 4, .3), (x, 6.6, -15.75), (0, 0, 6 if i == 3 else 0), color=c, shadow=False)
        k.box('PosterArt', (1.3, 1.6, .3), (x, 7, -15.6), (0, 0, 45 if i % 2 else 0), color=('white', 'red', 'black', 'orange')[i], shadow=False)
    ivy(k, [((3, 11, .5), (124.6, 12, -15.9)), ((4, .5, 5), (123.8, 17.35, -18.6)), ((.5, 12, 6), (126.1, 9, -34)), ((6, 8, .5), (118, 9, -40.1))])
    k.box('ExitDoor', (2.6, 4.6, .3), (103, 2.3, -15.9), color='metal_dark', mat='Metal')


def shops_east(k, R):
    """Two shops z -70..-56 with fronts to the west, open court z -56..-40."""
    F = lambda z: Front(k, 98, z, -90)
    shop(F(-66.5), 7, 26, 16, 'brick_dark', 'Brick', 'MUSIC', 'blue', 'yellow', roof='plaster_blue', floors=1, text='yellow')
    shop(F(-59.5), 7, 26, 13.6, 'white', 'Concrete', 'FLOWERS', 'green', 'red', trim='green', sides=(1,))
    k.obstacle(112, -63, 28, 14)
    k.box('Chimney', (1.6, 4.4, 1.6), (117, 19.8, -68), color='brick', mat='Brick')
    k.box('RoofPatch', (4.6, .2, 4), (105, 18.55, -66), (0, 0, 17.4), color='rust', mat='CorrodedMetal')
    k.box('RoofPatch', (3.4, .2, 3), (118.4, 18.05, -65.4), (0, 0, -17.4), color='metal', mat='CorrodedMetal')
    # greenhouse on the flower shop roof
    y = 13.8
    k.box('PlantBed', (8.4, 1.2, 3.8), (106, y + .6, -59.5), color='ivy', mat='LeafyGrass')
    k.box('Greenhouse', (9, 2.6, 4.4), (106, y + 1.3, -59.5), color='plaster_blue', mat='Glass', alpha=.6)
    for i in range(4):
        k.box('GreenhouseFrame', (.25, 2.8, 4.6), (101.6 + i * 2.95, y + 1.4, -59.5), color='white', shadow=False)
    ac(k, 114.5, y, -59.5)
    k.box('FlowerPot', (4.8, 1, 3.8), (119.2, y + .5, -59.5), color='brick')
    for x, c in ((117.6, 'red'), (119.2, 'yellow'), (120.8, 'orange')):
        k.box('Flowers', (1, .6, 3.4), (x, y + 1.2, -59.5), color=c, mat='LeafyGrass', shadow=False)
    k.box('Crates', (1.9, 2.6, 9), (125, 1.3, -63), color='wood', mat='WoodPlanks')
    k.sign('SideMural', (12, 4.4, .3), (111, 8.6, -55.9), 'FRESH FLOWERS', face='Back', color='plaster_green', text_color='white')
    ivy(k, [((5, 10, .5), (121, 7.5, -55.8)), ((4, 6, .5), (101.5, 10.2, -55.8))])
    # court
    k.box('Court', (28, .16, 15.9), (112, .08, -48), color='sidewalk', mat='Pavement')
    k.cyl('CourtRing', 5.4, .1, (112, .17, -48), color='brick', mat='Brick', shadow=False)
    k.cyl('CourtGrass', 4.4, .12, (112, .22, -48), color='grass', mat='Grass', shadow=False)
    for x, z in ((101.5, -52), (122, -44)):
        k.box('Weeds', (4.5, .1, 3.5), (x, .18, z), (0, 20, 0), color='grass_dry', mat='Grass', shadow=False)
    k.cyl('Stump', 1, 1, (112, .7, -48), color='wood_dark', mat='Wood')
    k.box('FallenBench', (4.4, .3, 1.3), (118.4, .5, -52), (0, 24, 10), color='wood', mat='WoodPlanks')


def office(k, R):
    """x 98..126, z -126..-98. Back half stands, front half has fallen towards the south-west."""
    k.obstacle(112, -112, 28, 28)
    k.box('OfficeBlock', (17, 24, 13), (117.5, 12, -119.5), color='concrete', mat='Concrete')
    k.box('OfficeLow', (11, 13, 13), (103.5, 6.5, -119.5), color='concrete', mat='Concrete')
    for x, h, d in ((107.5, 6.5, 11), (104.5, 3.6, 8), (101.5, 1.8, 6)):  # broken steps up to the tower
        k.box('BrokenWall', (3, h, d), (x, 13 + h / 2, -126 + d / 2 + .1), (0, 0, 0), color='concrete_dark', mat='Concrete')
    # cut open rooms on the south face
    cols = ['plaster_blue', 'plaster', 'plaster_green', '#a07a5a', 'white', '#8a5f5f']
    for fl in range(1, 4):
        for i in range(4 if fl > 1 else 6):
            x = 123.6 - i * 4.55
            if fl == 2 and i == 1:
                k.box('LitRoom', (4, 4.6, .3), (x, fl * 6 + 3.1, -112.9), color='window_lit', mat='Neon', light=('window_lit', 18, 1.4)); continue
            k.box('Room', (4, 4.6, .3), (x, fl * 6 + 3.1, -112.9), color=cols[(fl * 2 + i) % 6])
            if (i + fl) % 3 == 0:
                k.box('RoomDoor', (1.4, 3.4, .3), (x + .8, fl * 6 + 2.5, -112.75), color='wood_dark', shadow=False)
    # window bands on the outer faces
    for fl in range(4):
        y = fl * 6 + 3.6
        k.box('WindowBand', (.3, 2.6, 10.6), (126.02 - .05, y, -119.5), color='window')
        k.box('WindowBand', (15 if fl > 1 else 25, 2.6, .3), (117.5 if fl > 1 else 112, y, -125.95), color='window')
        if fl < 2:
            k.box('WindowBand', (.3, 2.6, 10.6), (98, y, -119.5), color='window')
    # broken floors reaching south, shorter the higher they are
    n, w = 5, 5.2
    ends = {1: [2, 6, 9.5, 12, 11], 2: [0, 0, 5, 9, 10.5], 3: [0, 0, 0, 5, 8]}
    for fl, e in ends.items():
        for i, L in enumerate(e):
            if L:
                x = 100.6 + i * w
                k.box('FloorSlab', (w - .02, .8, L), (x, fl * 6 - .1, -113 + L / 2), (0, 0, 0), color='concrete' if (i + fl) % 2 else '#8d8a82', mat='Concrete')
                k.box('Rebar', (.18, .18, 1.6), (x + R.uniform(-1.6, 1.6), fl * 6 - .1, -113 + L + .7), (R.uniform(-5, 30), R.uniform(-20, 20), 0), color='rust', shadow=False)
    for x, z, h in ((125.2, -102.6, 13), (120, -102.6, 11.5), (114.8, -102.6, 7.4), (109.6, -104.2, 5.8), (120, -108.2, 17.6)):
        k.box('Column', (1.1, h, 1.1), (x, h / 2, z), color='concrete_dark', mat='Concrete')
    # furniture on the open floors
    for x, y, z in ((117.5, 6.3, -106), (123, 12.3, -107), (123.4, 18.3, -109.4)):
        k.box('Desk', (3, 1.3, 1.5), (x, y + .65, z), (0, R.uniform(-30, 30), 0), color='wood', mat='Wood')
    k.box('Cabinet', (1.4, 3, 1.2), (118.4, 13.8, -111.6), color='metal'); k.box('Cabinet', (1.4, 3, 1.2), (121.6, 7.8, -111.4), color='green')
    # fallen slabs and rubble
    for s, p, r, c in (((10, .9, 8), (104.2, 4.4, -107.5), (30, 12, 10), 'concrete'), ((8, .8, 6), (113.5, 2.6, -101.2), (24, -14, -6), '#8d8a82'),
                       ((6.5, .8, 5), (103, 1.9, -101.8), (12, 35, -9), 'concrete_dark')):
        k.box('FallenSlab', s, p, r, color=c, mat='Concrete')
    for s, x, z, yaw in (((9, 4, 7), 103.5, -110, 200), ((8, 2.4, 5), 109.5, -103, 170), ((7, 2, 4.5), 119.5, -101, 185)):
        k.wedge('RubblePile', s, (x, s[1] / 2, z), (0, yaw, 0), color='concrete_dark', mat='Slate')
    for _ in range(8):
        s = R.uniform(1.2, 2.4)
        k.box('RubbleChunk', (s, s * .7, s * 1.1), (R.uniform(100, 124), s * .3, R.uniform(-107, -99.8)), (R.uniform(-25, 25), R.uniform(0, 90), R.uniform(-25, 25)),
              color=R.choice(['concrete', 'concrete_dark', 'brick', 'plaster']), mat='Concrete')
    k.sign('OfficeSign', (9, 2.2, .5), (120.6, 3.6, -98.9), 'OFFICES', face='Back', rot=(-16, 0, -11), color='blue', text_color='white')
    scatter(k, R, 97, 127, -97.2, -95.2, 3, ['concrete', 'brick'], big=1); scatter(k, R, 95.2, 97.2, -124, -99, 1, ['concrete', 'brick'], big=1)
    # tower roof
    y = 24
    k.box('RoofTop', (15.6, .2, 11.6), (117.5, y + .1, -119.5), color='roof', mat='Slate')
    for s, p in (((17, .9, .6), (117.5, y + .45, -125.7)), ((.6, .9, 11.8), (125.7, y + .45, -119.5)), ((.6, .9, 6), (109.3, y + .45, -122.4)), ((8, .9, .6), (121.4, y + .45, -113.3))):
        k.box('Parapet', s, p, color='concrete_dark', mat='Concrete')
    k.cyl('HelipadPad', 3.1, .12, (119.6, y + .29, -119.4), color='asphalt', shadow=False)
    k.sign('HelpSign', (4.4, .1, 2), (119.6, y + .4, -119.4), 'HELP', face='Top', color='asphalt', text_color='yellow')
    k.box('AC', (2.8, 1.6, 2.6), (112.4, y + 1, -122.4), color='metal', mat='Metal')
    k.box('RoofHole', (3.4, .1, 3), (111.6, y + .25, -115.6), (0, 20, 0), color='black', shadow=False)
    k.box('LowRoof', (8, .2, 5), (103.6, 13.1, -115.6), color='roof', mat='Slate')
    ivy(k, [((5, .6, 4), (123, 24.35, -123.6)), ((.5, 13, 5), (126 - .1, 17, -123)), ((5, 9, .5), (101, 9, -125.9))])


def build(k):
    R = random.Random(41)
    shops_north(k, R); shops_east(k, R); cinema(k, R); office(k, R)
