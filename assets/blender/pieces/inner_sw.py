"""Abandoned hospital with an ambulance bay, a roof helipad and a quarantine camp in the yard."""
import math, random

WALL, WALL2, TEAL, TEAL_D, CROSS = '#dcddd4', '#c4c8c0', '#4f918c', '#35645f', '#3fa564'
TENT, TENT2 = '#e2dfcf', '#b9bfa8'
H, HB = 15, 10  # main block, west wing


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
    for i in range(6):
        flat('ParkingLine', .35, 7, -50.5 + i * 3.6, 42.5, .17, 'paint')
    flat('ParkingLine', 18.4, .35, -41.5, 38.7, .21, 'paint')
    for i in range(5):  # keep-clear hatch in front of the bay
        flat('BayHatch', .5, 5.4, -30 + i * 2.6, 42.2, .17, 'hazard', 35)
    for z in (39.6, 44.8):
        flat('BayHatch', 14.4, .35, -24.4, z, .21, 'hazard')
    cross(-24.5, .18, 20.6, 5.5, .07, 'y', 'BayPaintCross')
    for x, z, w, d, a in ((-46, 58, 7, 5, 20), (-24, 49, 6, 3.6, -15)):
        flat('Patch', w, d, x, z, .24, 'asphalt_dark', a, 'Asphalt')
    for x, z, w, d, a in ((-49, 66, 5, 6.5, 8), (-18.4, 48, 3.6, 7, 0), (-37, 68, 5, 2.8, 5), (-18.2, 18.6, 3.6, 4, 0)):
        flat('Weeds', w, d, x, z, .30, R.choice(('grass', 'grass_dry')), a, 'Grass')
    for x, z in ((-50, 67), (-17.6, 49), (-17.7, 17.8)):
        k.wedge('GrassTuft', (1.4, 1.1, .5), (x, .7, z), (0, R.uniform(0, 180), 0), 'grass', 'Grass', shadow=False)
    for _ in range(7):
        flat('Paper', .9, .6, R.uniform(-50, -36), R.uniform(46, 68), .36, 'white', R.uniform(0, 180))

    # ---------------------------------------------------------------- main block x -70..-32, z 16..38
    k.box('HospitalMain', (38, H, 22), (-51, H / 2, 27), color=WALL, mat='Concrete')
    k.box('HospitalRoof', (37, .2, 21), (-51, H + .1, 27), color='roof', mat='Concrete')
    for z in (16.4, 37.6):
        k.box('Parapet', (38.4, 1.3, .9), (-51, H + .55, z), color=TEAL)
    for x in (-69.6, -32.4):
        k.box('Parapet', (.9, 1.2, 20.4), (x, H + .5, 27), color=TEAL)

    def strips(n, x0, x1, z, sgn, ys, step=3.8):
        for y in ys:
            k.box('WindowStrip', (x1 - x0, 2.3, .25), ((x0 + x1) / 2, y, z + sgn * .1), color='window', mat='Glass')
        m = round((x1 - x0) / step)
        for i in range(m + 1):
            k.box('WallFin', (.7, ys[-1] - ys[0] + 3.4, .5), (x0 + (x1 - x0) * i / m, (ys[0] + ys[-1]) / 2, z + sgn * .15), color=WALL2)

    def strips_x(x, z0, z1, sgn, ys, step=3.8):
        for y in ys:
            k.box('WindowStrip', (.25, 2.3, z1 - z0), (x + sgn * .1, y, (z0 + z1) / 2), color='window', mat='Glass')
        m = round((z1 - z0) / step)
        for i in range(m + 1):
            k.box('WallFin', (.5, ys[-1] - ys[0] + 3.4, .7), (x + sgn * .15, (ys[0] + ys[-1]) / 2, z0 + (z1 - z0) * i / m), color=WALL2)

    Y3 = (2.9, 7.7, 12.5)
    strips('N', -69, -58.4, 16, -1, Y3, 5.3); strips('N', -43.6, -33, 16, -1, Y3, 5.3)
    strips('S', -51, -33, 38, 1, Y3, 4.5); strips('S', -69, -53, 38, 1, Y3[2:], 5.4)
    strips_x(-32, 17, 25, 1, Y3); strips_x(-32, 26, 37, 1, Y3[1:], 5.5)
    strips_x(-70, 17, 37, -1, Y3, 6.7)
    # lit windows and boards
    k.box('LitWindow', (3, 2.2, .3), (-39.75, 7.7, 38.15), color='window_lit', mat='Neon', light=('window_lit', 14, 1.2))
    k.box('LitWindow', (3, 2.2, .3), (-61.05, 12.5, 15.85), color='window_lit', mat='Neon')
    for x, y, a in ((-49, 2.9, 8), (-45.6, 2.7, -6), (-41.8, 3.2, 12), (-34.8, 12.6, -12)):
        k.box('Board', (4, .8, .2), (x, y, 38.45), (0, 0, a), R.choice(('wood', 'wood_dark')), 'WoodPlanks')
    for x, y, a in ((-66, 2.9, 9), (-62.5, 2.7, -8), (-41, 3, 10), (-37, 2.8, -7), (-41, 7.6, -14)):
        k.box('Board', (4, .8, .2), (x, y, 15.55), (0, 0, a), R.choice(('wood', 'wood_dark')), 'WoodPlanks')
    # north entrance
    k.box('EntranceBlock', (14, 14.4, .8), (-51, 7.2, 15.8), color=TEAL_D)
    k.sign('HospitalSignNorth', (13, 3.2, .4), (-51, 12, 15.3), 'HOSPITAL', 'Front', color='white', text_color=TEAL_D)
    k.box('EntranceGlass', (8, 4.4, .3), (-51, 2.2, 15.42), color='window', mat='Glass')
    k.box('EntranceBoard', (8.6, 1, .5), (-51, 2.8, 15.42), (0, 0, 7), 'wood', 'WoodPlanks')
    k.box('EntranceBoard', (8.6, 1, .6), (-51, 1.6, 15.42), (0, 0, -5), 'wood_dark', 'WoodPlanks')
    k.box('EntranceCanopy', (13, .6, 3.4), (-51, 5.7, 14.2), (-5, 0, 0), WALL)
    k.box('EntranceCanopyTrim', (13.2, .8, .3), (-51, 5.55, 12.45), color=CROSS)
    cross(-51, 8.4, 15.3, 2.8, .3)

    # roof of the main block
    r = H + .2
    k.cyl('HelipadBase', 8.9, 1.2, (-59.6, r + .6, 27), color='concrete_dark', mat='Concrete')
    k.cyl('HelipadRing', 8.1, .1, (-59.6, r + 1.25, 27), color='hazard', shadow=False)
    k.cyl('HelipadTop', 7.4, .1, (-59.6, r + 1.32, 27), color=TEAL_D, shadow=False)
    for dx in (-2.3, 2.3):
        flat('HelipadH', 1.5, 8, -59.6 + dx, 27, r + 1.43, 'white')
    flat('HelipadH', 3.1, 1.5, -59.6, 27, r + 1.43, 'white')
    for i in range(6):
        a = math.radians(60 * i)
        k.box('HelipadLamp', (.5, .4, .5), (-59.6 + 8.5 * math.cos(a), r + 1.4, 27 + 8.5 * math.sin(a)), color='neon_orange' if i % 4 else 'black', mat='Neon' if i % 4 else 'SmoothPlastic', shadow=False)
    k.cyl('WindsockPole', .12, 5, (-68.4, r + 2.5, 18), color='metal')
    k.cyl('Windsock', .45, 2.4, (-67, r + 4.6, 18), 'x', (0, 0, -12), 'orange', 'Fabric')

    k.box('StairTower', (10, 5, 8), (-43, r + 2.5, 21.4), color=WALL, mat='Concrete')
    k.box('StairTowerCap', (10.6, .6, 8.6), (-43, r + 5.2, 21.4), color=TEAL)
    k.box('StairDoor', (2, 3.4, .2), (-45.8, r + 1.7, 25.5), color='metal_dark', mat='Metal')
    k.box('TowerWindow', (4, 1.6, .2), (-41.4, r + 2.8, 25.5), color='window', mat='Glass')
    k.box('CrossFoot', (3, .5, 1.6), (-43, 20.8, 21.4), color='metal_dark')
    for d in ((1.7, 5, 1), (5, 1.7, 1.15)):  # the big landmark
        k.box('RoofCross', d, (-43, 23.45, 21.4), color='#45c878', mat='Neon', light=('neon_green', 24, 1.4) if d[0] < 2 else None)
    # south roof sign
    k.sign('HospitalSignSouth', (17, 3.3, .5), (-44.4, 15.9, 38.3), 'HOSPITAL', 'Back', (0, 0, -1.5), TEAL_D, 'white')

    def ac(x, y, z, w=3, d=2.6, h=1.7):
        k.box('ACUnit', (w, h, d), (x, y + h / 2, z), color='metal', mat='Metal')
        k.cyl('ACFan', min(w, d) * .38, .12, (x, y + h + .06, z), color='black', shadow=False)

    ac(-47.4, r, 29.6); ac(-47.4, r, 33.6)
    k.box('Duct', (6, .9, .9), (-43, r + .8, 29.6), color='metal', mat='Metal')
    k.box('Duct', (.9, .9, 5), (-40.4, r + .7, 32), color='metal', mat='Metal')
    # roof hole with bent slab, tarp
    k.box('RoofHole', (5.4, .1, 6), (-36, r + .05, 31.4), (0, 10, 0), 'black', shadow=False)
    for x, z, w, d, a in ((-38.6, 31.6, .9, 5.6, (0, 14, 9)), (-36.2, 28.4, 4.6, .9, (8, 4, 0)), (-34, 32.4, 1, 4.6, (0, -8, -11))):
        k.box('RoofHoleEdge', (w, .5, d), (x, r + .3, z), a, 'concrete', 'Concrete')
    for a in (18, -24):
        k.box('RoofBeam', (.5, .4, 6.8), (-36 + a / 24, r + .5, 31.6), (0, a, 0), 'wood_dark', 'Wood')
    k.cyl('WaterTank', 1.9, 3.4, (-35.2, r + 2.4, 21), color=WALL2, mat='Metal')
    k.cyl('WaterTankLid', 2.05, .4, (-35.2, r + 4.2, 21), color='rust', mat='CorrodedMetal')
    k.box('WaterTankStand', (3, .7, 3), (-35.2, r + .35, 21), color='metal_dark')

    # ---------------------------------------------------------------- west wing x -70..-52, z 38..56, corner collapsed
    k.box('WingWest', (12, HB, 18), (-64, HB / 2, 47), color=WALL, mat='Concrete')
    k.box('WingEast', (6, HB, 11), (-55, HB / 2, 43.5), color=WALL, mat='Concrete')
    k.box('WingCornerFloor', (6, 5, 7), (-55, 2.5, 52.5), color=WALL2, mat='Concrete')
    k.box('WingRoofWest', (11.4, .2, 16.8), (-64, HB + .1, 47.2), color='roof', mat='Concrete')
    k.box('WingRoofEast', (5.4, .2, 10), (-55.6, HB + .1, 43.7), color='roof', mat='Concrete')
    k.box('Parapet', (.9, 1.2, 17.4), (-69.65, HB + .5, 47.2), color=TEAL)
    k.box('Parapet', (11.16, 1.3, .9), (-64.58, HB + .55, 55.67), color=TEAL)
    k.box('Parapet', (.9, 1.2, 9.7), (-52.33, HB + .5, 43.2), color=TEAL)
    k.box('BrokenParapet', (.8, 1, 3), (-58.6, HB + .3, 52.6), (12, 6, 0), TEAL)
    Y2 = (2.9, 7.7)
    strips('S', -69, -59, 56, 1, Y2, 5); strips_x(-52, 39, 48.4, 1, Y2, 4.7); strips_x(-70, 39, 55, -1, Y2, 8)
    k.box('Board', (.2, .8, 3.8), (-51.55, 2.9, 43), (10, 0, 0), 'wood', 'WoodPlanks')
    k.box('Board', (.2, .8, 3.8), (-51.55, 7.6, 46), (-12, 0, 0), 'wood_dark', 'WoodPlanks')
    # the opened ward
    k.box('WardTiles', (5.6, .1, 6.4), (-55, 5.05, 52.3), color='#8fb5ae', shadow=False)
    k.box('WardWall', (.12, 4.6, 6.8), (-57.92, 7.5, 52.5), color='#7fa8a1')
    k.box('WardWall', (5.8, 4.6, .12), (-55, 7.5, 49.08), color='#7fa8a1')
    k.box('WardStub', (.8, 2.8, 2.4), (-52.4, 6.4, 50.2), color=WALL)
    k.wedge('WardStub', (.8, 1.8, 2), (-52.4, 5.9, 52.4), (0, 180, 0), WALL)
    k.box('WardStub', (2, 1.6, .8), (-57, 5.8, 55.6), color=WALL)
    k.box('HangingSlab', (4.6, .5, 3), (-56, 8.9, 50.6), (24, 0, -6), 'concrete_dark', 'Concrete')
    k.box('WardBed', (2, .7, 3.8), (-56.2, 5.9, 52.6), (0, 8, 0), 'white')
    k.box('WardBedBlanket', (2.1, .2, 2.2), (-56.1, 6.35, 53.3), (0, 8, 0), 'plaster_blue', 'Fabric')
    k.box('WardCurtain', (.2, 3, 2.4), (-54, 6.8, 50.6), (0, 12, 0), CROSS, 'Fabric')
    for x, z in ((-57, 49.6), (-54.6, 49.4)):
        k.cyl('Rebar', .1, 2.4, (x, HB - .2, z), 'z', (R.uniform(0, 25), R.uniform(-25, 25), 0), 'rust', 'CorrodedMetal', shadow=False)
    for x, z, s in ((-56.4, 57.6, 2.4), (-53.6, 58, 2), (-55, 59.8, 1.5), (-57.8, 59, 1.3), (-54.8, 57.2, 2.6)):
        k.box('Rubble', (s * 1.3, s * .8, s), (x, s * .32, z), (R.uniform(-25, 25), R.uniform(0, 90), R.uniform(-25, 25)), R.choice((WALL2, 'concrete', TEAL)), 'Concrete')
    for x, z, s in ((-50.6, 55, 1), (-49.6, 52.6, .7)):
        k.box('RubbleSmall', (s * 1.2, s * .7, s), (x, s * .3, z), (12, R.uniform(0, 90), 10), 'concrete', 'Concrete')
    # wing roof
    w = HB + .2
    k.sign('RoofHelp', (9.4, .12, 4.4), (-64, w + .06, 51.3), 'HELP', 'Top', color='roof', text_color='white')
    ac(-66.6, w, 41.4); ac(-62.6, w, 41.4)
    k.box('Skylight', (3.4, .7, 5.4), (-56, w + .35, 43), color=TEAL_D)
    k.box('SkylightGlass', (2.8, .2, 4.8), (-56, w + .75, 43), color='#6e9aa3', mat='Glass')
    k.box('SkylightBar', (2.9, .15, .3), (-56, w + .9, 43), color='white')
    k.box('RoofTarp', (4.4, .2, 3.2), (-59.6, w + .45, 47.4), (0, 14, 5), 'blue', 'Fabric')
    for x, z in ((-68, 45.6),):
        k.cyl('Vent', .4, 1.4, (x, w + .7, z), color='metal_dark', mat='Metal')
    # ivy
    for x, y, z, sx, sy, sz in ((-68.8, 9.6, 56.3, 2.4, 3.6, .5), (-67.4, 5, 56.3, 5, 7, .4), (-66.8, HB + 1.2, 55.5, 5.6, .4, 1.5),
                                (-51.7, 7, 40, .5, 7, 2.6), (-52.3, HB + 1.2, 41.6, 1.5, .4, 5),
                                (-33.6, 10, 38.3, 2.6, 10, .5), (-34.4, H + 1.3, 37.5, 4.6, .4, 1.5), (-31.7, 11.5, 36.6, .5, 7.5, 2.6),
                                (-69, 8, 15.7, 2, 14, .4), (-68, H + 1.3, 16.5, 4, .4, 1.5)):
        k.box('Ivy', (sx, sy, sz), (x, y, z), color=R.choice(('ivy', '#4a6a33')), mat='LeafyGrass')
    k.obstacle(-51, 27, 38, 22)
    # wing + fenced compound behind it are one closed block, x -70..-52, z 38..70
    k.obstacle(-61, 54, 18, 32)

    # ---------------------------------------------------------------- ambulance bay, east side
    k.box('BayCanopy', (7.6, .7, 11.9), (-28.2, 6.6, 32), color=WALL)
    k.box('BayCanopyRoof', (6.6, .1, 11), (-28.4, 7, 32), color='roof', shadow=False)
    k.sign('EmergencySign', (.5, 1.5, 11.6), (-24.2, 7.1, 32), 'EMERGENCY', 'Right', color='red', text_color='white')
    k.box('BayCanopyTrim', (7.4, 1.1, .3), (-28.2, 6.7, 38.05), color='red')
    for z in (26.7, 37.3):
        k.box('BayPillar', (.9, 6.3, .9), (-25.2, 3.15, z), color=TEAL)
    k.box('BayDoor', (.3, 4.8, 6), (-31.8, 2.4, 32), color='window', mat='Glass')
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
    cross(ax - .2, 5.55, az, 3, .16, 'y', 'AmbulanceCross')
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
            for e in ((-1, 1) if mark else ()):  # coloured hem on both ends
                k.box('TentTrim', (.7, .16, math.hypot(rise, dz / 2 + .4)), (x + e * (lx / 2 - .1), .2 + wall + rise / 2, z + s * (dz / 4 + .2)), (s * ang, 0, 0), CROSS, 'Fabric', shadow=False)
            if s > 0 or back:
                for d in ((.8, .16, 2.4), (2.4, .2, .8)):
                    k.box('TentCross', d, (x, .2 + wall + rise / 2, z + s * (dz / 4 + .2)), (s * ang, 0, 0), CROSS, 'Fabric', shadow=False)

    tent(-28, 58, 11, 7, TENT, back=False)
    tent(-29.6, 65.6, 8, 6, TENT2, mark=False, back=False)
    for x, c in ((-33.7, 'black'),):
        k.box('TentDoor', (.2, 2.4, 2.4), (x, 1.3, 58), color=c, shadow=False)
    k.box('TentTunnel', (3, 2.5, 2.4), (-29.6, 1.35, 62.2), color='yellow', mat='Fabric')

    def fence(x0, z0, x1, z1, n, h=3.8, first=0):
        L = math.hypot(x1 - x0, z1 - z0); yaw = math.degrees(math.atan2(-(z1 - z0), x1 - x0)); c = ((x0 + x1) / 2, (z0 + z1) / 2)
        k.box('FenceMesh', (L, h - .5, .12), (c[0], h / 2 + .1, c[1]), (0, yaw, 0), 'metal', 'Metal', .55, shadow=False)
        k.box('FenceRail', (L, .2, .25), (c[0], h, c[1]), (0, yaw, 0), 'metal', 'Metal')
        for i in range(first, n + 1):
            k.box('FencePost', (.35, h + .3, .35), (x0 + (x1 - x0) * i / n, (h + .3) / 2, z0 + (z1 - z0) * i / n), color='metal_dark', mat='Metal')

    fence(-33.8, 69.7, -20.2, 69.7, 3); fence(-20.2, 69.7, -20.2, 62.4, 2, first=1)
    k.sign('QuarantineSign', (7.6, 1.9, .2), (-27, 2.6, 69.88), 'QUARANTINE', 'Back', color='hazard', text_color='black')
    k.sign('QuarantineSignNorth', (6.4, 1.6, .2), (-28, 1.9, 54.4), 'QUARANTINE', 'Front', color='hazard', text_color='black')
    for i in range(3):
        k.cyl('SandbagRow', .5, 4, (-32 + i * 4.2, .5, 54.5 if i != 1 else 54.7), 'x', color='plaster', mat='Fabric')
    for x, z, s, c in ((-22, 64, 2, 'wood'), (-22.2, 66.4, 1.8, 'green'), (-21.8, 63.8, 1.2, 'white')):
        k.box('SupplyCrate', (s, s * .8, s), (x, s * .4 + (1.6 if s < 1.5 else .12), z), (0, 10 * s, 0), c, 'WoodPlanks' if c == 'wood' else 'SmoothPlastic')
    for x, z in ((-23.6, 68.4), (-21.6, 68.5)):
        k.cyl('BioBarrel', .75, 2.2, (x, 1.2, z), color='hazard', mat='Metal')
    k.obstacle(-27, 62, 14, 16)

    # ---------------------------------------------------------------- closed compound x -70..-52, z 56..70
    fence(-69.7, 69.7, -52.3, 69.7, 3); fence(-69.7, 69.7, -69.7, 56.6, 2, first=1); fence(-52.3, 69.7, -52.3, 60.8, 2, first=1)
    k.box('FenceDown', (3.6, .15, 3.4), (-54, 1.7, 61.8), (24, 10, 0), 'metal', 'Metal', .4)
    k.sign('KeepOutSign', (5, 1.7, .2), (-61, 2.5, 69.88), 'KEEP OUT', 'Back', color='red', text_color='white')
    k.sign('KeepOutSignEast', (.2, 1.6, 4.4), (-52.12, 2.5, 66), 'KEEP OUT', 'Right', color='red', text_color='white')
    tent(-64.6, 64.6, 7.4, 6, TENT, mark=False, back=False)
    k.box('Generator', (3.6, 2, 2), (-57.4, 1.12, 67.4), color='orange', mat='Metal')
    k.box('GeneratorGrille', (2.4, .1, 1.4), (-57.4, 2.17, 67.4), color='black', shadow=False)
    k.box('LightTowerPole', (.4, 7.6, .4), (-54.6, 3.9, 67.6), color='metal_dark', mat='Metal')
    k.box('LightTowerHead', (3, 1.1, .5), (-54.6, 7.9, 67.4), (-25, 25, 0), 'window_lit', 'Neon', light=('window_lit', 26, 1.5))
    k.box('LightTowerFoot', (2, .5, 2), (-54.6, .37, 67.6), color='hazard')
    for x, z in ((-58.4, 63.4), (-56.8, 64.4), (-58.2, 65)):
        k.cyl('BioBarrel', .75, 2.2, (x, 1.2, z), color='hazard', mat='Metal')
    for x, z, s in ((-67.6, 59.2, 1.6), (-65.9, 58.7, 1.8), (-64.2, 59.3, 1.5)):
        k.box('TrashBag', (s, s * .7, s), (x, s * .35 + .1, z), (8, R.uniform(0, 90), 6), 'black', 'Plastic')
    k.wedge('GrassTuft', (2, 1.4, .7), (-61, .8, 60.6), (0, 30, 0), 'grass_dry', 'Grass')

    # ---------------------------------------------------------------- low yard clutter (walk over)
    k.box('Stretcher', (4.4, .3, 1.8), (-41.5, 1, 45.4), (0, 24, 4), 'white', 'Fabric')
    k.box('StretcherFrame', (4, .6, .3), (-41.5, .5, 45.4), (0, 24, 0), 'metal', 'Metal')
    k.box('Mattress', (3.8, .5, 2), (-44.6, .55, 62.4), (0, -30, 0), 'plaster_blue', 'Fabric')
    for x, z, t in ((-38, 55, 0), (-38.4, 61, 90), (-20, 41.2, 0)):
        k.box('ConeBase', (1, .12, 1), (x, .3, z), color='black', shadow=False)
        k.cyl('Cone', .3, 1.1, (x + (.5 if t else 0), .9 if not t else .62, z), 'x' if t else 'y', color='orange')
