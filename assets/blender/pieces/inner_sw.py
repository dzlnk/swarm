"""Abandoned hospital with an ambulance bay, a crashed helicopter and a quarantine camp in the yard."""
import math, random

WALL, WALL2, TEAL, TEAL_D, CROSS = '#dcddd4', '#c4c8c0', '#4f918c', '#35645f', '#3fa564'
TENT, TENT2 = '#e2dfcf', '#b9bfa8'
PLINTH, WALL_B, FRAME, GLASS = '#7c8480', '#a9bdb6', '#e6e5dc', '#30505c'
H, HB, T = 15, 10, 25  # east block, west wing, west tower


def build(k):
    R = random.Random(41)
    flat = lambda n, w, d, x, z, y, c, yaw=0, mat='SmoothPlastic': k.box(n, (w, .06, d), (x, y - .03, z), (0, yaw, 0), c, mat, shadow=False)

    def cross(x, y, z, s, t, face='z', n='HospitalCross', mat='SmoothPlastic'):
        """Green cross, s = arm length, t = thickness. face z / x = standing, y = lying."""
        a = s * .34
        dims = {'z': ((a, s, t), (s, a, t * 1.2)), 'x': ((t, s, a), (t * 1.2, a, s)), 'y': ((a, t, s), (s, t * 1.2, a))}[face]
        for d in dims:
            k.box(n, d, (x, y, z), color=CROSS, mat=mat)

    # ---------------------------------------------------------------- ground
    k.box('YardAsphalt', (36, .12, 32), (-34, .06, 54), color='asphalt', mat='Asphalt', shadow=False)
    k.box('BayAsphalt', (16, .12, 22), (-24, .06, 27), color='asphalt', mat='Asphalt', shadow=False)
    k.box('CompoundGrass', (18, .12, 14), (-61, .06, 63), color='grass', mat='Grass', shadow=False)
    for i in range(5):
        flat('ParkingLine', .35, 7, -50.5 + i * 4.5, 42.5, .17, 'paint')
    flat('ParkingLine', 18.4, .35, -41.5, 38.9, .21, 'paint')
    for i in range(4):  # keep-clear hatch in front of the bay
        flat('BayHatch', .5, 5.4, -30 + i * 2.6, 42.2, .17, 'hazard', 35)
    cross(-24.5, .18, 20.6, 5.5, .07, 'y', 'BayPaintCross')
    for x, z, w, d, a in ((-46, 58, 7, 5, 20),):
        flat('Patch', w, d, x, z, .24, 'asphalt_dark', a, 'Asphalt')
    for x, z, w, d, a in ((-49, 66, 5, 6.5, 8), (-18.4, 48, 3.6, 7, 0), (-18.2, 18.6, 3.6, 4, 0)):
        k.cyl('Weeds', (w + d) / 4, .08, (x, .27, z), color=R.choice(('grass', 'grass_dry')), mat='Grass', shadow=False)
    for _ in range(3):
        flat('Paper', .9, .6, R.uniform(-50, -36), R.uniform(46, 68), .36, 'white', R.uniform(0, 180))

    # ---------------------------------------------------------------- building kit
    # A block is a glass body with a spandrel slab and a sill slab round every storey; facade() adds the
    # piers and mullions, so every window is framed. Depths are measured from the wall plane inwards.
    F = 5  # storey height

    def block(n, x0, x1, z0, z1, floors):
        def slab(name, y, h, o, c, mat='SmoothPlastic', **kw):
            k.box(name, (x1 - x0 - 2 * o, h, z1 - z0 - 2 * o), ((x0 + x1) / 2, y, (z0 + z1) / 2), color=c, mat=mat, **kw)
        slab(n, floors * F / 2, floors * F - .2, .75, GLASS)
        for f in range(floors + 1):
            lo, hi = max(0, f * F - .75), f * F + 1.15 if f < floors else f * F
            slab('Spandrel' if f else 'Plinth', (lo + hi) / 2, hi - lo, .4 if f else .1, (WALL if f % 2 else WALL_B) if f else PLINTH, 'Concrete')
            if f < floors:
                slab('WindowSill', hi + .12, .26, .15 if f else 0, 'white', shadow=False)

    def facade(face, wall, a0, a1, y0, floors, bays, panes=()):
        """face 'n' -Z, 's' +Z, 'w' -X, 'e' +X; the wall plane is the outermost line (sills touch it)."""
        zf, sg = face in 'ns', 1 if face in 'se' else -1

        def bx(n, a, y, w, h, o, t, c, mat='SmoothPlastic', tilt=0, **kw):  # o = front of the part, behind the wall plane
            p = wall - sg * (o + t / 2)
            return k.box(n, (w, h, t) if zf else (t, h, w), (a, y, p) if zf else (p, y, a), ((0, 0, tilt) if zf else (tilt, 0, 0)), c, mat, **kw)

        W, top = a1 - a0, y0 + floors * F
        b = W / bays
        for i in range(1, bays):
            bx('Pier', a0 + b * i, (y0 + top) / 2, .9, floors * F, .22, .7, WALL2)
        for i in range(bays):
            bx('Mullion', a0 + b * (i + .5), (y0 + top) / 2, .3, floors * F - .5, .55, .4, FRAME, shadow=False)
        for i, f, kind in panes:  # i = half bays from a0
            a, y, w = a0 + b / 2 * (i + .5), y0 + f * F + 2.78, b / 2 - .35
            if kind == 'lit':
                bx('LitWindow', a, y, w, 3.1, .68, .1, '#d9974a', 'Neon', shadow=False, light=('window_lit', 14, 1.1) if i == 1 else None)
            elif kind == 'blind':
                bx('WindowBlind', a, y + .75, w, 1.6, .66, .1, '#b9b8a4', 'Fabric', shadow=False)
            elif kind == 'curtain':
                bx('TornCurtain', a - w * .2, y + .1, w * .5, 2.9, .5, .1, CROSS if f % 2 else '#c9c3ad', 'Fabric', tilt=5, shadow=False)
            elif kind == 'board':
                for q, t in ((-.75, 9), (.6, -7)):
                    bx('WindowBoard', a, y + q, w + .9, .75, .08 if q < 0 else .12, .2, 'wood' if q < 0 else 'wood_dark', 'WoodPlanks', tilt=t)
            else:  # broken: black hole with two shards of glass left in the frame
                bx('BrokenPane', a, y, w, 3.1, .7, .08, '#0d1012', shadow=False)
                h, s = (1.9, 1) if i % 2 else (2.4, -1)
                p, q = wall - sg * .62, a + s * w * .23
                r = (0, 90 * s, 0) if zf else (0, 0 if s > 0 else 180, 0)
                k.wedge('GlassShard', (.08, h, w * .54), (q, y - 1.5 + h / 2, p) if zf else (p, y - 1.5 + h / 2, q), r, '#8fb4bd', 'Glass', shadow=False)

    def column(x, z, h, y0=0, s=1.62):
        k.box('CornerColumn', (s, h - y0, s), (x, (h + y0) / 2, z), color=WALL, mat='Concrete')

    def crown(x0, x1, z0, z1, y):
        """Roof slab with a light trim below it: hides the top of the facades."""
        k.box('RoofTrim', (x1 - x0 + .2, .5, z1 - z0 + .2), ((x0 + x1) / 2, y + .2, (z0 + z1) / 2), color='white')
        k.box('RoofCrown', (x1 - x0 + .9, 1.3, z1 - z0 + .9), ((x0 + x1) / 2, y + 1.1, (z0 + z1) / 2), color=TEAL)

    # ---------------------------------------------------------------- main block x -70..-32, z 16..38
    # west tower 5 storeys, east block 3 storeys, entrance core between them
    block('HospitalTower', -70, -52, 16, 38, 5); block('HospitalEast', -54, -32, 16, 38, 3)
    crown(-70, -52, 16, 38, T); crown(-52.3, -32, 16, 38, H)
    for x, z in ((-69.25, 16.75), (-69.25, 37.25), (-52.75, 37.25)):
        column(x, z, T)
    for x, z in ((-32.75, 16.75), (-32.75, 37.25)):
        column(x, z, H)
    facade('n', 16, -68.5, -56, 0, 5, 2, ((0, 0, 'board'), (1, 1, 'broken'), (3, 2, 'lit'), (2, 1, 'blind')))
    facade('n', 16, -46, -33.5, 0, 3, 2, ((0, 0, 'broken'), (2, 0, 'board'), (1, 1, 'curtain'), (3, 2, 'blind')))
    facade('w', -70, 17.5, 36.5, 0, 5, 3, ((0, 0, 'board'), (3, 0, 'broken'), (4, 1, 'blind'), (1, 2, 'lit')))
    facade('s', 38, -68.5, -53.5, 10, 3, 3, ((2, 0, 'broken'),))
    facade('s', 38, -52, -33.5, 0, 3, 3, ((0, 0, 'board'), (2, 0, 'broken'), (1, 1, 'lit'), (4, 1, 'broken')))
    facade('e', -32, 17.5, 36.5, 0, 3, 3, ((0, 0, 'broken'), (1, 1, 'board'), (3, 1, 'blind'), (4, 2, 'broken')))
    facade('e', -52, 27, 36.5, H + 1.7, 1, 2)

    # entrance core x -56..-46: the landmark
    C = 34
    k.box('EntranceCore', (10, C, 11), (-51, C / 2, 21.2), color=TEAL_D)
    k.box('CoreCrown', (11, 1.2, 12), (-51, C + .4, 21.2), color=WALL)
    for x in (-55.7, -46.3):
        k.box('CoreFin', (.9, C, .9), (x, C / 2, 15.65), color=WALL)
    k.box('EntranceVoid', (7.6, 8, .2), (-51, 4, 15.65), color='#10181a')
    for x in (-54.9, -47.1):
        k.box('EntranceJamb', (.6, 8.3, .7), (x, 4.15, 15.4), color='white')
    k.box('EntranceHeader', (8.4, .7, .8), (-51, 8.45, 15.4), color='white')
    k.box('EntranceTransom', (7.4, .4, .5), (-51, 6.4, 15.4), color=FRAME)
    k.box('EntranceFanlight', (7.4, 1.5, .15), (-51, 7.35, 15.5), color=GLASS, mat='Glass')
    for x, s, yaw in ((-53.2, 1, 0), (-49.2, -1, 12)):  # sliding doors, the right one hangs loose
        k.box('EntranceDoor', (3.1, 6, .15), (x, 3.1, 15.42), (0, yaw, 0), GLASS, 'Glass')
        k.box('EntranceDoorRail', (3.3, .8, .3), (x, .5, 15.42), (0, yaw, 0), 'white')
        k.box('EntranceDoorStile', (.3, 6.2, .3), (x + s * 1.5, 3.1, 15.3 + (.3 if yaw else 0)), color='white')
    k.box('EntranceBoard', (4.6, .9, .25), (-53, 3.9, 15.05), (0, 0, 8), 'wood', 'WoodPlanks')
    k.box('EntranceBoard', (4.6, .9, .25), (-52.9, 2.3, 15.05), (0, 0, -6), 'wood_dark', 'WoodPlanks')
    k.box('EntranceStep', (9.6, .3, 2.2), (-51, .2, 14.7), color='concrete', mat='Concrete')
    k.box('EntranceCanopy', (13, .9, 3.6), (-51, 10.4, 14), color=WALL)
    k.box('EntranceCanopyTrim', (13.3, .5, 3.7), (-51, 11.05, 14), color=CROSS)
    k.box('EntranceLamp', (6, .15, 1), (-51, 9.9, 13.8), color='#f2b95c', mat='Neon', light=('window_lit', 18, 1.2), shadow=False)
    k.sign('HospitalSignNorth', (14, 3.4, .5), (-51, 13.5, 14.9), 'HOSPITAL', 'Front', color='white', text_color=TEAL_D)
    cross(-51, 19.2, 15.4, 5.2, .5)
    k.box('CoreGlass', (5, 9.6, .3), (-51, 28, 15.65), color=GLASS, mat='Glass')
    for y in (23.1, 28, 32.9):
        k.box('CoreGlassBar', (5.6, .4, .5), (-51, y, 15.55), color='white', shadow=False)
    k.box('CoreGlassMullion', (.4, 9.6, .4), (-51, 28, 15.55), color='white', shadow=False)
    k.box('CoreGlassEast', (.3, 6, 3), (-45.95, 21.8, 20), color=GLASS, mat='Glass')
    k.box('CoreGlassEastBar', (.5, .4, 3.4), (-45.9, 21.8, 20), color='white', shadow=False)
    cross(-45.95, 30, 20.6, 4.4, .4, 'x')
    cross(-51, 30, 26.75, 5, .4)
    for y in (17.6, 26):
        k.box('CoreBand', (10.5, .8, 10.4), (-51, y, 21.7), color=WALL2)
    k.box('CrossFoot', (3, 1, 3), (-51, C + 1.4, 21.2), color='metal_dark')
    for i, d in enumerate(((1.9, 7.4, 1.9), (7.4, 1.9, 1.2), (1.2, 1.9, 7.4))):
        k.box('RoofCross', d, (-51, C + 5.6, 21.2), color='#45c878', mat='Neon', light=('neon_green', 30, 1.4) if i == 0 else None)
    # skyline of the tower
    k.cyl('WaterTank', 2.6, 4.2, (-64, T + 5.2, 32), color=WALL2, mat='Metal')
    k.cyl('WaterTankLid', 2.8, .5, (-64, T + 7.4, 32), color='rust', mat='CorrodedMetal')
    k.box('WaterTankStand', (3.4, 2.4, 3.4), (-64, T + 2.4, 32), color='metal_dark')
    k.box('AntennaMast', (.35, 11, .35), (-66.5, T + 7, 20), color='metal_dark', mat='Metal')
    k.ball('AntennaLamp', .4, (-66.5, T + 12.7, 20), color='neon_red', mat='Neon')
    # south roof sign
    k.sign('HospitalSignSouth', (17, 3.3, .5), (-42.8, H + 3.7, 37.6), 'HOSPITAL', 'Back', (0, 0, -1.5), TEAL_D, 'white')
    for x in (-49, -36.6):
        k.box('SignLeg', (.4, 3, .4), (x, H + 2.9, 37), color='metal_dark', mat='Metal')
    k.sign('HelpSheet', (5.4, 3.2, .15), (-42.7, 6.3, 38.15), 'HELP US', 'Back', (0, 0, 4), '#d5d0bd', 'red', 'Fabric')
    # crashed helicopter on the east block
    hx, hy, hz = -37.4, H + 4.1, 24
    k.box('HeliBody', (6.4, 3.4, 3.4), (hx, hy, hz), (0, 14, -10), '#c8693a')
    k.box('HeliNose', (2.4, 2.2, 3), (hx + 4, hy - 1.1, hz - 1), (0, 14, -10), GLASS, 'Glass')
    k.box('HeliTail', (7, 1, 1), (hx - 5.6, hy + 2, hz + 1.4), (0, 14, -16), '#c8693a')
    k.box('HeliFin', (1.4, 3, .4), (hx - 8.8, hy + 4, hz + 2.2), (0, 14, -30), 'white')
    k.box('HeliBlade', (13, .2, .9), (hx - .2, hy + 2.8, hz), (0, 62, 12), 'black')
    k.box('HeliBlade', (6, .2, .9), (hx + 2, hy + 2.6, hz - 1.6), (0, -30, -22), 'black', fx='smoke')

    # ---------------------------------------------------------------- west wing x -70..-52, z 38..56, corner collapsed
    block('WingWest', -70, -58, 37, 56, 2); block('WingEast', -59, -52, 37, 49, 2)
    k.box('WingCornerFloor', (6, 5, 7), (-55, 2.5, 52.5), color=WALL2, mat='Concrete')
    k.box('WardPlinth', (6.2, 1.2, 7.2), (-54.9, .6, 52.5), color=PLINTH, mat='Concrete')
    crown(-70, -58, 38, 56, HB)
    k.box('RoofCrown', (6.2, 1.3, 10.6), (-55.2, HB + 1.05, 43.1), color=TEAL)
    for x, z in ((-69.25, 55.25), (-58.6, 55.25), (-52.7, 48.3)):
        column(x, z, HB)
    facade('s', 56, -68.5, -59.3, 0, 2, 2, ((0, 0, 'board'), (3, 0, 'broken'), (2, 1, 'blind')))
    facade('e', -52, 38, 47.6, 0, 2, 2, ((2, 0, 'board'), (1, 1, 'curtain')))
    facade('w', -70, 38, 54.5, 0, 2, 3, ((1, 0, 'broken'), (2, 1, 'blind')))
    # the opened ward
    k.box('WardTiles', (5.6, .1, 6.4), (-55, 5.05, 52.3), color='#8fb5ae', shadow=False)
    k.box('WardWall', (.12, 4.6, 6.4), (-57.88, 7.5, 52.3), color='#7fa8a1')
    k.box('WardWall', (5.4, 4.6, .12), (-55.4, 7.5, 49.08), color='#7fa8a1')
    k.wedge('WardStub', (.8, 1.8, 3), (-52.4, 5.9, 50.7), (0, 180, 0), WALL)
    k.box('WardStub', (2, 1.6, .8), (-56.8, 5.8, 55.6), color=WALL)
    k.box('HangingSlab', (4.6, .5, 3), (-55.6, 9.2, 50.4), (24, 0, -6), 'concrete_dark', 'Concrete')
    k.box('WardBed', (2, .7, 3.8), (-56.2, 5.9, 52.6), (0, 8, 0), 'white')
    k.box('WardCurtain', (.2, 3, 2.4), (-54, 6.8, 50.8), (0, 12, 0), CROSS, 'Fabric')
    for x, z, s in ((-56.4, 57.6, 2.4), (-53.6, 58, 2), (-55, 59.8, 1.5), (-54.8, 57.2, 2.6)):
        k.box('Rubble', (s * 1.3, s * .8, s), (x, s * .32, z), (R.uniform(-25, 25), R.uniform(0, 90), R.uniform(-25, 25)), R.choice((WALL2, 'concrete', TEAL)), 'Concrete')
    # ivy
    for x, y, z, sx, sy, sz in ((-68.6, 6, 56.1, 2.6, 12, .5), (-66.9, 8.6, 56.05, 3, 6, .4), (-33.4, 8, 38.1, 2.6, 16.5, .5), (-35, 12.6, 38.05, 2.6, 7, .4),
                                (-31.9, 11.5, 36.4, .5, 9.5, 2.6), (-69, 8.5, 15.9, 2.4, 17, .5), (-67, 4, 15.95, 2.4, 8, .4)):
        k.box('Ivy', (sx, sy, sz), (x, y, z), color=R.choice(('ivy', '#4a6a33')), mat='LeafyGrass')
    k.obstacle(-51, 27, 38, 22)
    # wing + fenced compound behind it are one closed block, x -70..-52, z 38..70
    k.obstacle(-61, 54, 18, 32)

    # ---------------------------------------------------------------- ambulance bay, east side
    k.box('BayCanopy', (7.6, .7, 11.9), (-28.2, 6.6, 32), color=WALL)
    k.sign('EmergencySign', (.5, 1.5, 11.6), (-24.2, 7.1, 32), 'EMERGENCY', 'Right', color='red', text_color='white')
    k.box('BayCanopyTrim', (7.4, 1.1, .3), (-28.2, 6.7, 38.05), color='red')
    for z in (26.7, 37.3):
        k.box('BayPillar', (.9, 6.3, .9), (-25.2, 3.15, z), color=TEAL)
    k.box('BayDoor', (.4, 5.2, 6), (-32, 2.6, 32), color='#10181a')
    k.box('BayDoorHeader', (.7, .6, 7), (-31.8, 5.4, 32), color='white')
    for z in (28.8, 35.2):
        k.box('BayDoorJamb', (.7, 5.2, .5), (-31.8, 2.6, z), color='white')
    k.box('BayLamp', (.8, .3, 5), (-28.4, 6.15, 32), color='neon_red', mat='Neon', light=('neon_red', 16, 1.2))
    # ambulance, nose to the east
    ax, az = -21.6, 32
    k.box('AmbulanceBody', (6.4, 4.4, 5), (ax - 1.3, 3.3, az), color='white')
    k.box('AmbulanceCab', (2, 3.1, 4.8), (ax + 2.9, 2.6, az), color='white')
    k.wedge('AmbulanceWindshield', (4.4, 1.7, 1.2), (ax + 3.6 + .9, 3.3, az), (0, -90, 0), 'window', 'Glass')
    k.box('AmbulanceNose', (1.4, 1.5, 4.8), (ax + 4, 1.75, az), color='white')
    k.box('AmbulanceStripe', (6.5, .7, 5.12), (ax - 1.3, 2.4, az), color=CROSS)
    k.box('AmbulanceBumper', (.4, .6, 5), (ax + 4.56, 1.1, az), color='metal_dark')
    k.box('AmbulanceLightbar', (.9, .5, 4), (ax + 2.6, 4.4, az), color='neon_red', mat='Neon')
    k.box('AmbulanceLightbarBlue', (.95, .55, 1.9), (ax + 2.6, 4.4, az + 1.1), color='neon_blue', mat='Neon')
    for sg, f in ((1, 'Back'), (-1, 'Front')):
        k.sign('AmbulanceText', (5, 1.1, .1), (ax - 1.2, 4.3, az + sg * 2.54), 'AMBULANCE', f, color='white', text_color='red')
    for x in (-2.8, 3.1):
        for z in (-2.3, 2.3):
            k.cyl('AmbulanceWheel', .85, .6, (ax + x, .97 if (x, z) != (3.1, 2.3) else .75, az + z), 'z', color='black')
    k.obstacle(-28.2, 32, 7.6, 12); k.obstacle(-20.7, 32, 7.4, 6)

    # ---------------------------------------------------------------- quarantine tents x -34..-20, z 54..70
    def tent(x, z, lx, dz, col, wall=2.6, rise=2.4, mark=True, back=True):
        """Ridge along X."""
        k.box('TentBody', (lx, wall, dz), (x, .12 + wall / 2, z), color=col, mat='Fabric')
        ang = math.degrees(math.atan2(rise, dz / 2 + .4))
        for yaw, s in ((180, 1), (0, -1)):
            k.wedge('TentRoof', (lx + .6, rise, dz / 2 + .4), (x, .12 + wall + rise / 2, z + s * (dz / 4 + .2)), (0, yaw, 0), col, 'Fabric')

    for w, t, l in ((.8, .16, 2.4), (2.4, .2, .8)):
        k.box('TentCross', (w, t, l), (-29.6, 4.05, 67.35), (35.2, 0, 0), CROSS, 'Fabric', shadow=False)
    tent(-28, 58, 11, 7, TENT, back=False)
    tent(-29.6, 65.6, 8, 6, TENT2, mark=False, back=False)
    for x, c in ((-33.7, 'black'),):
        k.box('TentDoor', (.2, 2.4, 2.4), (x, 1.3, 58), color=c, shadow=False)

    def fence(x0, z0, x1, z1, n, h=3.8, first=0):
        L = math.hypot(x1 - x0, z1 - z0); yaw = math.degrees(math.atan2(-(z1 - z0), x1 - x0)); c = ((x0 + x1) / 2, (z0 + z1) / 2)
        k.box('FenceMesh', (L, h - .5, .12), (c[0], h / 2 + .1, c[1]), (0, yaw, 0), 'metal', 'Metal', .55, shadow=False)
        k.box('FenceRail', (L, .2, .25), (c[0], h, c[1]), (0, yaw, 0), 'metal', 'Metal')
        for i in range(first, n + 1):
            k.box('FencePost', (.35, h + .3, .35), (x0 + (x1 - x0) * i / n, (h + .3) / 2, z0 + (z1 - z0) * i / n), color='metal_dark', mat='Metal')

    fence(-33.8, 69.7, -20.2, 69.7, 2); fence(-20.2, 69.7, -20.2, 62.4, 2, first=1)
    k.sign('QuarantineSign', (7.6, 1.9, .2), (-27, 2.6, 69.88), 'QUARANTINE', 'Back', color='hazard', text_color='black')
    k.sign('QuarantineSignNorth', (6.4, 1.6, .2), (-28, 1.9, 54.4), 'QUARANTINE', 'Front', color='hazard', text_color='black')
    for i in range(3):
        k.cyl('SandbagRow', .5, 4, (-32 + i * 4.2, .5, 54.5 if i != 1 else 54.7), 'x', color='plaster', mat='Fabric')
    for x, z, s, c in ((-22, 64, 2, 'wood'), (-21.8, 63.8, 1.2, 'white')):
        k.box('SupplyCrate', (s, s * .8, s), (x, s * .4 + (1.6 if s < 1.5 else .12), z), (0, 10 * s, 0), c, 'WoodPlanks' if c == 'wood' else 'SmoothPlastic')
    for x, z in ((-21.6, 68.5),):
        k.cyl('BioBarrel', .75, 2.2, (x, 1.2, z), color='hazard', mat='Metal')
    k.obstacle(-27, 62, 14, 16)

    # ---------------------------------------------------------------- closed compound x -70..-52, z 56..70
    fence(-69.7, 69.7, -52.3, 69.7, 2); fence(-69.7, 69.7, -69.7, 56.6, 2, first=1); fence(-52.3, 69.7, -52.3, 60.8, 1, first=1)
    k.box('FenceDown', (3.6, .15, 3.4), (-54, 1.7, 61.8), (24, 10, 0), 'metal', 'Metal', .4)
    k.sign('KeepOutSign', (5, 1.7, .2), (-61, 2.5, 69.88), 'KEEP OUT', 'Back', color='red', text_color='white')
    k.sign('KeepOutSignEast', (.2, 1.6, 4.4), (-52.12, 2.5, 66), 'KEEP OUT', 'Right', color='red', text_color='white')
    tent(-64.6, 64.6, 7.4, 6, TENT, mark=False, back=False)
    k.box('Generator', (3.6, 2, 2), (-57.4, 1.12, 67.4), color='orange', mat='Metal')
    k.box('LightTowerPole', (.4, 7.6, .4), (-54.6, 3.9, 67.6), color='metal_dark', mat='Metal')
    k.box('LightTowerHead', (3, 1.1, .5), (-54.6, 7.9, 67.4), (-25, 25, 0), 'window_lit', 'Neon', light=('window_lit', 26, 1.5))
    for x, z in ((-58.4, 63.4), (-56.8, 64.4), (-58.2, 65)):
        k.cyl('BioBarrel', .75, 2.2, (x, 1.2, z), color='hazard', mat='Metal')
    k.wedge('GrassTuft', (2, 1.4, .7), (-61, .8, 60.6), (0, 30, 0), 'grass_dry', 'Grass')

    # ---------------------------------------------------------------- low yard clutter (walk over)
    k.box('Stretcher', (4.4, .3, 1.8), (-41.5, 1, 45.4), (0, 24, 4), 'white', 'Fabric')
    k.box('StretcherFrame', (4, .6, .3), (-41.5, .5, 45.4), (0, 24, 0), 'metal', 'Metal')
    k.box('Mattress', (3.8, .5, 2), (-44.6, .55, 62.4), (0, -30, 0), 'plaster_blue', 'Fabric')
    for x, z, t in ((-38, 55, 0), (-20, 41.2, 0)):
        k.box('ConeBase', (1, .12, 1), (x, .3, z), color='black', shadow=False)
        k.cyl('Cone', .3, 1.1, (x + (.5 if t else 0), .9 if not t else .62, z), 'x' if t else 'y', color='orange')
