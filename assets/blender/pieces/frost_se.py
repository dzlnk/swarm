"""Frost arena, south-east: crashed research station, frozen beast, rock arches, crystals, base camp."""
import math, random
from mathutils import Vector
import swarmkit as sk

SNOW, SHADE, SLATE, SLATE2, SLATE3 = '#f1f7ff', '#cfe2f4', '#66768a', '#4d5b6d', '#8495a8'
ICE, CYAN, DEEP = '#a5def7', '#4fe3ff', '#1f5fa6'
PINE, PINE2, BARK = '#2c625c', '#3b7a6d', '#5a4638'
WHITE, GREY, DARK, RED, RED2, WARM = '#e2eaf1', '#8d9baa', '#2b3643', '#cc4238', '#96302c', '#ffb052'
FUR, FUR2, FUR3, TUSK = '#8a5638', '#5f3a2a', '#ab7450', '#f3e7cf'


class Frame:
    """Local coordinates (Y up) placed at pos and turned by rot; children keep their own rot."""
    def __init__(s, k, pos, rot=(0, 0, 0)):
        s.k, s.p, s.R = k, Vector(pos), sk.rot_matrix(rot)

    def at(s, pos, rot=(0, 0, 0)):
        e = (s.R @ sk.rot_matrix(rot)).to_euler('ZXY')
        return tuple(s.p + s.R @ Vector(pos)), tuple(math.degrees(a) for a in e)

    def box(s, n, size, pos, rot=(0, 0, 0), **o): return s.k.box(n, size, *s.at(pos, rot), **o)
    def wedge(s, n, size, pos, rot=(0, 0, 0), **o): return s.k.wedge(n, size, *s.at(pos, rot), **o)
    def corner(s, n, size, pos, rot=(0, 0, 0), **o): return s.k.corner(n, size, *s.at(pos, rot), **o)

    def cyl(s, n, r, l, pos, axis='y', rot=(0, 0, 0), **o):
        p, q = s.at(pos, rot); return s.k.cyl(n, r, l, p, axis, q, **o)

    def ball(s, n, r, pos, **o): return s.k.ball(n, r, s.at(pos)[0], **o)

    def pyr(s, n, w, h, pos, yaw=0, **o):
        """Four sided pyramid, base centre at pos."""
        for i in range(4):
            a = math.radians(yaw + 90 * i); x, z = -w / 4, w / 4
            s.corner(n, (w / 2, h, w / 2), (pos[0] + x * math.cos(a) + z * math.sin(a), pos[1] + h / 2,
                     pos[2] - x * math.sin(a) + z * math.cos(a)), (0, yaw + 90 * i, 0), **o)


def build(k):
    R = random.Random(41)
    W = Frame(k, (0, 0, 0))
    mound = lambda x, z, r, h, c=SNOW: k.ball('Snow', r, (x, h - r, z), color=c, shadow=False)

    def tree(x, z, h, tiers=3, snow=2, yaw=None):
        yaw = R.uniform(-7, 7) if yaw is None else yaw
        c = R.choice((PINE, PINE2)); w = h * .41
        k.cyl('Trunk', h * .035 + .3, h * .4, (x, h * .2, z), color=BARK)
        y = h * .18
        for i in range(tiers):
            ww, hh = w * (1 - .24 * i), h * (.42 - .035 * i)
            yy = h - hh if i == tiers - 1 else y
            W.pyr('Pine', ww, hh, (x, yy, z), yaw + 45 * i, color=c)
            if i >= tiers - snow:
                W.pyr('PineSnow', ww * .66, hh * .66 + .35, (x, yy + hh * .34, z), yaw + 45 * i, color=SNOW, shadow=False)
            y += hh * .58

    def rock(x, z, w, h, d, yaw, c=SLATE, cap=True):
        k.box('Rock', (w, h, d), (x, h / 2 - .1, z), (R.uniform(-5, 5), yaw, R.uniform(-5, 5)), color=c)
        if cap: k.box('RockSnow', (w * .86, .8, d * .86), (x, h + .12, z), (0, yaw + 6, 0), color=SNOW, shadow=False)

    def crystal(x, z, w, h, tilt=0, yaw=0, y=-.4, light=None, fx=None, big=True):
        """Ice shard: clear shell, thin glowing core, pointed tip. Leans by tilt towards yaw."""
        f = Frame(k, (x, y, z), (tilt, yaw, 0)); tip = w * 1.25; s = h - tip
        f.box('Crystal', (w, s, w), (0, s / 2, 0), (0, 45, 0), color=ICE, mat='Glass', alpha=.25, light=light, fx=fx)
        if big:
            if w > 5: f.box('CrystalEdge', (w * .84, s * .8, w * .84), (0, s * .4, 0), color='#63bdec', mat='Glass', alpha=.12)
            f.pyr('CrystalTip', w, tip, (0, s, 0), 45, color='#c9f0ff', mat='Glass', alpha=.15)
            f.box('CrystalCore', (w * .28, h * .8, w * .28), (0, h * .45, 0), (0, 45, 0), color=CYAN, mat='Neon', shadow=False)
        else:
            f.corner('CrystalTip', (w, tip * 1.2, w), (0, s + tip * .6, 0), (0, 45, 0), color='#7fe4ff', mat='Glass', alpha=.1)

    def lamp(x, z, h=8, c=WARM, light=None):
        k.box('LampPost', (.5, h, .5), (x, h / 2, z), color=DARK)
        k.box('LampArm', (1.5, .3, 1.5), (x, h + .15, z), color=SNOW, shadow=False)
        k.box('LampGlow', (.9, 1, .9), (x, h - .6, z), color=c, mat='Neon', shadow=False, light=light)

    # ---------------------------------------------------------------- frozen beast (focal point)
    k.obstacle(61, 60, 30, 20)
    B = Frame(k, (62, 0, 60))
    # body, facing west
    B.box('BeastBody', (12, 8, 7.4), (1.5, 9.2, 0), color=FUR)
    B.box('BeastRump', (4, 6.6, 6.4), (8.4, 8.4, 0), (0, 0, -12), color=FUR)
    B.box('BeastHump', (7, 3.4, 5.6), (-1.6, 13.8, 0), (0, 0, 10), color=FUR3)
    B.box('BeastBack', (7, 2, 5), (5, 13, 0), (0, 0, -16), color=FUR3)
    for x in (-3, 7):
        for z in (-2.3, 2.3):
            B.box('BeastLeg', (2.9, 6, 2.6), (x + z * .2, 3.4, z), color=FUR2)
            B.box('BeastFoot', (3.3, 1, 3), (x + z * .2 - .2, .8, z), color='#38241e')
    for s in (-1, 1):
        for i in range(5):  # shaggy skirt
            B.wedge('BeastFur', (2.5, 3, .7), (-3.4 + i * 2.5, 5 - (i % 2) * .4, s * 3.75), (180, 0 if s > 0 else 180, 0), color=(FUR2, FUR)[i % 2], shadow=False)
        B.box('BeastEar', (.6, 3.6, 2.8), (-5.6, 11.6, s * 3.9), (0, s * 28, 0), color=FUR2)
        B.box('BeastEye', (.25, .8, .9), (-9.15, 11.7, s * 1.6), color=CYAN, mat='Neon', shadow=False)
        B.box('BeastBrow', (.6, .5, 1.5), (-9.25, 12.35, s * 1.6), (-s * 16, 0, 0), color=FUR2, shadow=False)
        for dz, sc in ((2.3, 1), (1.2, .62)):  # four tusks
            px, py, a = -8.4, 8.3, -35
            for j in range(4):
                l = (2.6, 2.6, 2.3, 1.9)[j] * sc
                dx, dy = -math.cos(math.radians(a)) * l, math.sin(math.radians(a)) * l
                B.box('BeastTusk', (l + .35, (1.15 - .22 * j) * sc + .1, (1.15 - .22 * j) * sc + .1), (px + dx / 2, py + dy / 2, s * (dz + .15 * j)), (0, 0, -a), color=TUSK)
                px += dx; py += dy; a += 34
    B.box('BeastHead', (5, 5.6, 5), (-6.7, 11, 0), color=FUR)
    B.box('BeastCrown', (3.6, 2, 3.8), (-6.4, 14.4, 0), (0, 0, 8), color=FUR3)
    px, py = -9.4, 9.6
    for j, a in enumerate((80, 84, 74, 50, 10, -30)):  # trunk
        l = 1.75; dx, dy = -math.cos(math.radians(a)) * l, -math.sin(math.radians(a)) * l
        B.box('BeastTrunk', (l + .4, 1.9 - .2 * j, 1.9 - .2 * j), (px + dx / 2, py + dy / 2, 0), (0, 0, a), color=(FUR, FUR2)[j % 2])
        px += dx; py += dy
    for i, (x, h) in enumerate(((-4, 4.5), (-1, 7), (2, 6), (5, 4.4))):  # crystal spines break through the ice
        B.pyr('BeastSpine', 1.9, h, (x, 14.6 - i * .5, 0), 45, color='#7fe4ff', mat='Glass', alpha=.08)
    # ice block with cut edges
    ice = dict(color=ICE, mat='Glass')
    B.box('IceBlock', (18, 16.6, 15), (3, 8.4, 0), (0, 2, 0), color='#8fd6fa', alpha=.7)
    B.box('IceCollar', (3.4, 12.4, 13.4), (-6.6, 6.2, 0), (0, -3, 4), color='#8fd6fa', alpha=.72)
    for x, z, w, h, d, y in ((-9.6, -6.6, 3.4, 4.6, 3.2, 24), (11.6, -5, 5, 10, 4.6, -9), (-9.4, 6.4, 4.4, 8, 4, 8), (11.2, 6, 6, 7.5, 5.4, 20)):
        B.box('IceChunk', (w, h, d), (x, h / 2, z), (3, y, -3), color='#8ed0f2', mat='Glass', alpha=.3)
        B.box('IceChunkSnow', (w * .85, .7, d * .85), (x, h + .3, z), (3, y, -3), color=SNOW, shadow=False)
    for x, z, w, d, y in ((-2.4, -4.4, 6, 5, 8), (8, 3.4, 7, 6, -10), (-2, 5, 7, 4, -4), (7.5, -5, 6, 4, 6)):
        B.box('IceSnow', (w, 1, d), (x, 16.95 + R.uniform(0, .3), z), (0, y, 0), color=SNOW)
    for i in range(8):
        x = -5.4 + i * 2.3; h = R.uniform(1.6, 4)
        B.corner('Icicle', (.9, h, .7), (x, 16.6 - h / 2, -7.75), (180, 0, 0), color='#dff5ff', mat='Glass', alpha=.1, shadow=False)
    for x, z, r, h in ((-9, -9, 7, 1.8), (-1, -9, 6, 1.5), (7, -9.2, 7, 1.9), (13, 0, 7, 2.2), (-13, 2, 6, 1.9), (0, 9, 7, 1.9), (9, 9, 6, 1.6)):
        mound(62 + x, 60 + z, r, h, SHADE if x % 2 else SNOW)
    # dig site: scaffold tower and work light on the east end
    for x in (12.2, 14.2):
        for z in (-9, -5.4): B.box('Scaffold', (.35, 14, .35), (x, 7, z), color=RED)
    for y in (5, 10.4):
        B.box('ScaffoldDeck', (2.9, .35, 4.6), (13.2, y, -7.2), color='#a98256', mat='WoodPlanks')
        B.box('ScaffoldRail', (.2, .25, 4), (14.2, y + 2.2, -7.2), color=RED, shadow=False)
    B.box('ScaffoldBrace', (.2, 6, .2), (13.2, 2.6, -9.1), (0, 0, 24), color=GREY, shadow=False)
    B.box('WorkLamp', (.6, 1.3, 1.6), (11.9, 13.6, -8.3), (0, 40, 12), color=WARM, mat='Neon', shadow=False, light=(WARM, 24, 1.2), fx='fog')

    # ---------------------------------------------------------------- research station
    k.obstacle(107, 35, 38, 26)
    D = Frame(k, (101.5, 0, 35))

    def dome(f, r, ribs, c, skip=()):
        f.cyl('DomeBase', r + .7, 1.6, (0, .8, 0), color=DARK)
        f.cyl('DomeRing', r + .35, .7, (0, 1.95, 0), color=RED)
        f.ball('Dome', r, (0, 0, 0), color=c)
        n = 4
        for i in range(ribs):
            if i in skip: continue
            a = 360 / ribs * i; g = Frame(k, f.p, (0, a, 0))
            for j in range(n):
                t = math.radians(8 + (j + .5) * 66 / n); l = r * math.radians(66 / n) * 1.06
                g.box('DomeRib', (.7, l, .8), (r * math.cos(t), r * math.sin(t), 0), (0, 0, math.degrees(t)), color=GREY, shadow=False)
        f.cyl('DomeCap', r * .36, .8, (0, r * .985, 0), color=RED)
        f.cyl('DomeCapSnow', r * .3, .5, (0, r * .985 + .6, 0), color=SNOW, shadow=False)

    dome(D, 11.6, 8, WHITE)
    for a in (22.5, 67.5, 112.5, 247.5, 292.5, 337.5, 157.5, 202.5):  # framed windows between ribs
        g = Frame(k, D.p, (0, a, 0)); t = math.radians(27)
        lit = a in (112.5, 202.5, 247.5, 292.5)
        g.box('WindowFrame', (.7, 3.8, 5), (11.55 * math.cos(t), 11.55 * math.sin(t), 0), (0, 0, 27), color=DARK, shadow=False)
        g.box('Window', (.8, 2.9, 4.1), (11.68 * math.cos(t), 11.68 * math.sin(t), 0), (0, 0, 27), color=WARM if lit else '#36607f', mat='Neon' if lit else 'Glass', shadow=False)
        g.box('WindowBar', (.9, 2.9, .3), (11.75 * math.cos(t), 11.75 * math.sin(t), 0), (0, 0, 27), color=DARK, shadow=False)
    # airlock, facing west
    D.box('Airlock', (6, 8.6, 8), (-10.2, 4.3, 0), color=WHITE)
    D.box('AirlockRoof', (6.8, .8, 9), (-10.2, 8.9, 0), color=RED)
    D.box('AirlockSnow', (6, .7, 8), (-10, 9.6, 0), color=SNOW)
    for z in (-3.2, 3.2): D.box('AirlockPost', (.7, 8.5, 1), (-13.1, 4.25, z), color=RED)
    D.box('AirlockHead', (.7, 1.1, 5.4), (-13.1, 7.9, 0), color=DARK)
    for z in (-1.35, 1.35):
        D.box('AirlockDoor', (.4, 7.2, 2.6), (-13.15, 3.7, z), color='#5f7488')
        D.box('AirlockGlass', (.2, 1.6, 1.4), (-13.4, 5.6, z), color=CYAN, mat='Neon', shadow=False)
        D.box('AirlockStripe', (.2, .7, 2.6), (-13.4, 2.6, z), color='hazard', shadow=False)
    k.sign('StationSign', (.4, 1.6, 7.4), (88.1, 10.4, 35), 'FROST LAB 7', 'Left', color=DARK, text_color='#bff2ff')
    # tunnel to the broken dome
    D.cyl('Tunnel', 3.6, 9, (13, 3.4, -2), 'x', color=WHITE)
    for x in (12, 14.6): D.cyl('TunnelRing', 3.95, .8, (x, 3.4, -2), 'x', color=RED)
    E2 = Frame(k, (119.6, 0, 33)); dome(E2, 5.8, 6, '#c3d0dc', skip=(1, 4))
    # crash hole: torn plates and crystals growing out of the small dome
    for a, t, s in ((40, 30, 3.4), (75, 50, 2.8), (110, 34, 3), (75, 18, 3.2)):
        g = Frame(k, E2.p, (0, a - 165, 0)); t = math.radians(t)
        g.box('TornPlate', (.4, s, s), (6.1 * math.cos(t), 6.1 * math.sin(t), 0), (18, 0, math.degrees(t) - 24), color=GREY, mat='Metal')
    crystal(120.4, 37.2, 2.6, 12, 18, 10); crystal(117.4, 38.6, 1.9, 7.5, 22, -30, big=False); crystal(123.6, 37, 1.9, 8, 20, 60, big=False)
    crystal(121.8, 42, 2.2, 7, 14, 20, big=False)
    # south apron: crates, fuel tanks, generator fill the corners of the block
    for x, h in ((91.2, 6), (95.2, 5)):
        k.cyl('Tank', 1.7, h, (x, h / 2 + .4, 45.4), color=RED if h > 5 else WHITE)
        for y in (1.2, h - .4): k.cyl('TankBand', 1.82, .4, (x, y, 45.4), color=DARK, shadow=False)
        k.cyl('TankSnow', 1.5, .5, (x, h + .6, 45.4), color=SNOW, shadow=False)
    k.box('TankPipe', (4, .5, .5), (93.2, 3.4, 45.9), color=GREY, shadow=False)

    def crate(x, z, s, yaw, c, y=0):
        k.box('Crate', (s, s, s), (x, y + s / 2, z), (0, yaw, 0), color=c)
        for q in (.14, .86): k.box('CrateBand', (s + .24, .45, s + .24), (x, y + s * q, z), (0, yaw, 0), color=DARK, shadow=False)
    crate(108.4, 45.6, 3.6, 8, '#3f7fb4'); crate(112.6, 45.2, 3, -12, RED); crate(109.2, 45.6, 2.4, 25, WHITE, 3.6)
    k.box('Generator', (5, 4.4, 3.4), (117, 2.4, 46), color='hazard')
    for i in range(4): k.box('GeneratorVent', (.5, 2.6, .2), (115.4 + i * 1.05, 2.5, 47.75), color=DARK, shadow=False)
    k.box('GeneratorTop', (5.4, .5, 3.8), (117, 4.8, 46), color=DARK)
    k.cyl('Exhaust', .5, 2.4, (118.6, 6, 46), color=GREY, fx='smoke')
    # north side and corners
    crate(91.4, 25.4, 3.6, 6, '#3f7fb4'); crate(95.4, 24.4, 2.8, -14, WHITE)
    # antenna mast behind the domes, bent by the crash
    M = Frame(k, (115.5, 0, 25.6))
    M.box('MastFoot', (5.4, 1.4, 5.4), (0, .7, 0), color=DARK)
    for sx in (-1, 1):
        for sz in (-1, 1): M.box('MastLeg', (.5, 34, .5), (sx * 1.35, 17.5, sz * 1.35), (-sz * 1.7, 0, sx * 1.7), color=RED)
    for i in range(6):
        y, w = 4 + i * 5.4, 4.3 - i * .36
        M.box('MastRing', (w, .4, w), (0, y, 0), color=WHITE, shadow=False)
        for z in (-1, 1): M.box('MastBrace', (.25, 6, .25), (0, y + 2.7, z * (w / 2 - .25)), (0, 0, z * (34 - i * 2)), color=GREY, shadow=False)
    T = Frame(k, (115.5, 34.4, 25.6), (0, 0, 16))
    T.box('MastTop', (1, 16, 1), (0, 7.4, 0), color=RED); T.box('MastTopBand', (1.2, 2.4, 1.2), (0, 9, 0), color=WHITE)
    for y, l in ((5, 7), (8.6, 5.4), (12, 3.6)): T.box('Aerial', (l, .35, .35), (0, y, 0), color=GREY)
    T.box('MastLight', (1.5, 1.3, 1.5), (0, 15.8, 0), color='#ff4a3a', mat='Neon', shadow=False, light=('#ff4a3a', 30, 2))
    for i, r in enumerate((3.4, 2.5, 1.5)): Frame(k, (113, 24, 27.3), (-28, 40, 0)).cyl('Dish', r, .5, (0, 0, -.45 * i), 'z', color=(WHITE, GREY, RED)[i])
    for x, z in ((89.4, 29.4), (89.4, 41.4)):
        k.box('Beacon', (.7, 4.6, .7), (x, 2.3, z), color=DARK); k.box('BeaconLight', (.9, .8, .9), (x, 5, z), color='#ff5a42', mat='Neon', shadow=False)
    for x, z, r, h in ((103, 47, 7, 1.7), (99.5, 24, 8, 2), (107, 24, 7, 1.8), (124, 25, 7, 2.4), (124.4, 46, 5, 1.8), (90, 48, 5, 1.2)): mound(x, z, r, h)

    # ---------------------------------------------------------------- containers
    k.obstacle(55, 25, 22, 11)

    def container(f, c, c2, text, flip):
        L, H, Z = 19, 7.6, 7.6
        f.box('Container', (L, H, Z), (0, H / 2, 0), color=c)
        for x in (-1, 1):
            for z in (-1, 1): f.box('ContainerPost', (.8, H + .3, .8), (x * L / 2, H / 2, z * Z / 2), color=c2)
        for z in (-1, 1):
            for y in (.35, H - .3): f.box('ContainerBeam', (L, .7, .5), (0, y, z * (Z / 2 + .1)), color=c2, shadow=False)
            for i in range(6): f.box('ContainerRib', (1.1, H - 1.4, .35), (-7.5 + i * 3, H / 2, z * (Z / 2 + .1)), color=c2 if i % 2 else c, shadow=False)
        f.box('ContainerDoor', (.3, H - 1.6, Z - 1.4), (-L / 2 - .1, H / 2, 0), color=c2, shadow=False)
        for z in (-1.8, -.6, .6, 1.8): f.box('ContainerBar', (.25, H - 1.6, .22), (-L / 2 - .35, H / 2, z), color=GREY, shadow=False)
        f.box('ContainerEnd', (.3, H - 1.8, Z - 1.6), (L / 2 + .05, H / 2, 0), color=c2, shadow=False)
        f.box('ContainerEndBar', (.3, 1.3, Z - .8), (L / 2 + .25, H / 2, 0), color=WHITE, shadow=False)
        p, q = f.at((1, H / 2, Z / 2 + .45), (0, 0, 0))
        k.sign('ContainerSign', (8, 2.6, .2), p, text, 'Back', q, color=WHITE, text_color=c2)
        f.box('ContainerSnow', (L - 1, .9, Z - .8), (.3, H + .45, 0), color=SNOW)
        f.box('ContainerDrift', (L * .55, .7, Z - 2), (-2, H + 1.2, .4), (0, 5, 0), color=SHADE, shadow=False)
    container(Frame(k, (55, 0, 24.6), (0, 1, 0)), RED, RED2, 'SUPPLY 04', 0)
    container(Frame(k, (56, 8.45, 24.8), (0, -7, 0)), '#3f86bd', '#285d8c', 'FROST LAB', 0)
    for x, z in ((46.2, 29.6), (63.6, 29.7)):
        k.cyl('Barrel', 1, 2.8, (x, 1.4, z), color='hazard'); k.cyl('BarrelBand', 1.08, .3, (x, 1.9, z), color=DARK, shadow=False)
    for x, z, r, h in ((52, 30.2, 6, 1.4), (60, 19.4, 6, 1.5), (47, 20, 6, 1.6)): mound(x, z, r, h)

    # ---------------------------------------------------------------- rock arches (one shared pillar)
    def pillar(x, z, w, d):
        k.box('ArchRock', (w * .92, 8, d * .92), (x, 4, z), (0, 4, 0), color=SLATE2)
        k.box('ArchRock', (w * .8, 9, d * .8), (x, 11.5, z), (3, -8, 3), color=SLATE)
        k.box('ArchStrata', (w * .97, 1.1, d * .97), (x, 2.6, z), (0, 4, 0), color=SLATE3, shadow=False)
        k.box('ArchStrata', (w * .9, .9, d * .9), (x, 8, z), (2, -3, 2), color=SNOW, shadow=False)
        for a in range(4):
            q = math.radians(a * 90 + 20)
            k.box('ArchRock', (3.6, 6 + a * 1.7, 3.2), (x + math.cos(q) * w * .36, 3 + a * .8, z + math.sin(q) * d * .36), (4, a * 31, -5), color=(SLATE3, SLATE, SLATE2, SLATE)[a])
            k.box('ArchLedgeSnow', (3.2, .6, 2.8), (x + math.cos(q) * w * .37, 6.3 + a * 1.65, z + math.sin(q) * d * .37), (4, a * 31, -5), color=SNOW, shadow=False)
        mound(x - w * .3, z + d * .4, 5, 1.6); mound(x + w * .35, z - d * .35, 5, 1.4, SHADE)

    def arch(x0, z0, x1, z1):
        L = math.hypot(x1 - x0, z1 - z0); yaw = -math.degrees(math.atan2(z1 - z0, x1 - x0))
        f = Frame(k, ((x0 + x1) / 2, 0, (z0 + z1) / 2), (0, yaw, 0)); n = 7
        for i in range(n):
            t = math.pi * (1 - (i + .5) / n); a = L / 2 * math.cos(t); y = 14.4 + 6 * math.sin(t)
            sl = math.degrees(math.atan2(6 * math.cos(t), L / 2 * math.sin(t))) * .75
            s = (6.4, 5.4, 4.8, 4.4, 4.9, 5.6, 6.6)[i]
            f.box('ArchStone', (L / n * (1.5 if i in (0, 6) else 1.85), s, s + 1.2 + (i % 2) * .5), (a, y, 0), (R.uniform(-6, 6), R.uniform(-7, 7), sl), color=(SLATE, SLATE3, SLATE2)[i % 3])
            f.box('ArchSnow', (L / n * 1.45, .9, s + .2), (a - math.sin(math.radians(sl)) * (s / 2 + .3), y + math.cos(math.radians(sl)) * (s / 2 + .3), 0), (0, 0, sl), color=SNOW, shadow=False)
            if 1 <= i <= 5:
                h = R.uniform(1.4, 2.8)
                f.corner('Icicle', (.8, h, .8), (a, y - s / 2 - h / 2 + .4, R.uniform(-1.6, 1.6)), (180, i * 40, 0), color='#c9f0ff', mat='Glass', alpha=.1, shadow=False)
    k.obstacle(97, 67, 10, 10); k.obstacle(97, 95, 10, 10); k.obstacle(123, 74, 10, 20)
    pillar(97, 67, 10, 10); pillar(97, 95, 10, 10); pillar(123, 68.6, 10, 9)
    arch(97, 69, 97, 93); arch(99.5, 67, 121, 68)
    tree(123.2, 79, 21); 

    # ---------------------------------------------------------------- crystal fields
    k.obstacle(29, 91, 18, 18)
    crystal(29, 91, 6.4, 38, 4, 20, light=(CYAN, 40, 1.6), fx='sparkle')
    crystal(24.6, 94, 4.4, 24, 13, -60); crystal(34, 94, 4.2, 21, 14, 70); crystal(27, 85.6, 3.6, 16, 14, 170); crystal(34.4, 87, 3, 12, 16, 120)
    for x, z, h, t, y in ((22.6, 88, 7, 16, -100), (37, 90.4, 6, 16, 80), (29.6, 98, 8, 14, 0), (22.4, 98.4, 5, 14, -40), (31, 83.4, 5, 12, 170)): crystal(x, z, 1.9, h, t, y, big=False)
    for x, z, w, h, y in ((25, 84.4, 4.6, 2.6, 20), (36, 97.6, 4, 3, 40), (22.6, 92, 3.4, 2.2, 10)): rock(x, z, w, h, w * .8, y, SLATE2)
    for x, z in ((33, 99), (26, 99.4), (37.4, 85)): mound(x, z, 5, 1.6)
    k.obstacle(122, 122, 16, 16)
    crystal(122, 122.6, 7, 46, 4, -40, light=(CYAN, 40, 1.6), fx='sparkle')
    crystal(117.2, 119.6, 4.6, 26, 12, -140); crystal(126.4, 118.4, 3.8, 20, 11, 130); crystal(118.8, 127, 3.4, 17, 9, -30)
    for x, z, h, t, y in ((122, 115.6, 8, 14, 180), (115.4, 124.6, 6, 14, -90), (127, 126.6, 7, 10, 40)): crystal(x, z, 2, h, t, y, big=False)
    rock(115.8, 116, 3.6, 2.6, 3, 30, SLATE2); rock(127.6, 122.6, 3.4, 4, 4, 12, SLATE)
    for x, z in ((118.6, 115), (125, 129)): mound(x, z, 4.6, 1.5)

    # ---------------------------------------------------------------- base camp
    k.obstacle(62, 104.5, 5, 5)
    for i in range(8):
        a = math.radians(i * 45); k.box('FireStone', (1.5, 1.1, 1.2), (62 + 2 * math.cos(a), .5, 104.5 + 2 * math.sin(a)), (0, -i * 45 + 90, 0), color=(SLATE, SLATE3)[i % 2])
    for i in range(3): k.cyl('FireLog', .38, 3.4, (62, 1.2, 104.5), 'x', (0, i * 60, 24), color=BARK)
    k.box('Embers', (1.6, .5, 1.6), (62, .5, 104.5), color='#ff8a2a', mat='Neon', shadow=False, light=('#ff9a3a', 34, 2.2), fx=['fire'])
    k.cyl('MeltedSnow', 6.4, .12, (62, .06, 104.5), color='#a9bccd', shadow=False)
    for x, z, y in ((54.6, 104, 84), (69.4, 105, 97), (62, 111.8, 3)):
        k.cyl('LogSeat', .7, 5.6, (x, .7, z), 'x', (0, y, 0), color='#7a5c44')
        k.box('LogSeatSnow', (4, .14, .7), (x, 1.4, z), (0, y, 0), color=SNOW, shadow=False)
    k.obstacle(63, 125.5, 26, 9)

    def tent(x, z, yaw, c, c2):
        f = Frame(k, (x, 0, z), (0, yaw, 0)); H, HW, L = 7.4, 4.3, 7.6
        a = math.degrees(math.atan2(HW, H)); s = math.hypot(H, HW)
        for q in (-1, 1):
            f.box('Tent', (.35, s + .5, L), (q * HW / 2, H / 2, 0), (0, 0, q * a), color=c)
            f.box('TentStripe', (.42, s * .16, L + .1), (q * HW * .84, H * .16, 0), (0, 0, q * a), color=c2, shadow=False)
            f.box('TentSnow', (.5, s * .36, L * .94), (q * (HW * .2 + .16), H * .82, 0), (0, 0, q * a), color=SNOW, shadow=False)
            f.box('TentPole', (.35, s + 2.2, .35), (q * HW / 2 - q * .3, H / 2 + .6, -L / 2 - .12), (0, 0, q * a), color=BARK)
            f.wedge('TentBack', (.3, H - .4, HW - .3), (q * (HW - .3) / 2, (H - .4) / 2, L / 2 - .4), (0, -90 * q, 0), color=c2)
        f.box('TentMat', (6, .4, 6), (0, .3, .4), color='#3f7fb4', shadow=False)
        f.box('TentPillow', (2.6, .7, 1.4), (0, .8, 2.2), color=WHITE, shadow=False)
        f.box('TentLantern', (.7, .9, .7), (0, 5, -1), color=WARM, mat='Neon', shadow=False)
    tent(55, 125.6, 4, '#e07b34', '#b04f28'); tent(71.2, 125.6, -5, RED, RED2)
    crate(63.2, 126, 3.2, 10, '#a9764a'); crate(62.8, 126, 2.2, 32, '#3f7fb4', 3.2)
    k.box('FlagPole', (.35, 17, .35), (63.4, 8.5, 122.8), color=GREY)
    for i in range(3): k.box('Flag', (2, 3 - i * .1, .2), (64.5 + i * 1.9, 14.8 - i * .2, 122.8 + (.25, -.15, .3)[i]), (0, (-12, 14, -14)[i], 0), color=RED if i != 1 else SNOW, shadow=False)
    k.sign('CampSign', (6, 1.7, .4), (63.4, 7, 122.4), 'BASE CAMP', color='#6b4b36', text_color='#fff2d6')
    for x, z, r, h in ((51.6, 128.6, 5, 1.8), (75, 128.4, 5, 1.8), (64, 129, 5, 1.6)): mound(x, z, r, h)

    # ---------------------------------------------------------------- pine clumps
    k.obstacle(26, 50, 12, 12); k.obstacle(26, 122.5, 16, 15); k.obstacle(95, 121.5, 10, 15)
    tree(26.8, 51, 26); tree(23.6, 46.6, 14, snow=1)
    tree(27.6, 123.6, 31); tree(22, 118.2, 18, snow=1)
    tree(95, 122.6, 28)
    rock(30, 46.4, 3, 2.4, 2.8, 25); rock(31.6, 117, 3.6, 3, 3, 40); rock(97.6, 116, 3, 3.4, 3.4, 15); rock(125.6, 82, 3, 2.6, 3, 30)
    for x, z in ((23, 54), (22, 128), (92.6, 116), (120, 82.6)): mound(x, z, 4.6, 1.4)

    # ---------------------------------------------------------------- low clutter in the open
    for x, z, r, h in ((38, 40, 9, .8), (80, 82, 11, .9), (108, 58, 9, .7), (46, 88, 8, .8), (84, 108, 9, .8), (110, 98, 10, .9), (44, 112, 8, .7), (76, 38, 8, .7), (18, 70, 7, .6)): mound(x, z, r, h, SNOW)
    for i in range(8):
        x, z = R.choice(((40, 76), (84, 60), (110, 104), (80, 114), (40, 44), (72, 88))); x += R.uniform(-5, 5); z += R.uniform(-5, 5)
        k.box('Pebble', (R.uniform(.8, 1.7), R.uniform(.5, .9), R.uniform(.8, 1.5)), (x, .3, z), (0, R.uniform(0, 90), 6), color=R.choice((SLATE, SLATE3, ICE)), shadow=False)
