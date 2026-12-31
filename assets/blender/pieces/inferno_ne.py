"""Inferno north-east: the titan forge (furnace, anvil and hammer, crucible, kilns, gearworks, sword rack, mine)."""
import math, random

BAS, DARK, LITE = '#66545b', '#443840', '#87707a'
RED, RED2 = '#93302a', '#bd4032'
IRON, IRON2, BRASS = '#6d6574', '#9d93a3', '#cc8636'
LAVA, HOT, DEEP, PURP = '#ff6a1a', '#ffa826', '#d2430f', '#9a4fe0'
WOOD = '#5e3b2c'


def build(k):
    R = random.Random(41)

    # ---------- helpers ----------
    def B(n, s, p, c=BAS, m='Slate', rot=(0, 0, 0), sh=True, **kw):
        return k.box(n, s, p, rot, color=c, mat=m, shadow=sh, **kw)

    def N(n, s, p, c=LAVA, rot=(0, 0, 0), **kw):
        return k.box(n, s, p, rot, color=c, mat='Neon', shadow=False, **kw)

    def I(n, s, p, c=IRON, rot=(0, 0, 0), sh=True):
        return k.box(n, s, p, rot, color=c, mat='Metal', shadow=sh)

    def beam(n, a, b, w, h, c=IRON, m='Metal', sh=True):
        d = [b[i] - a[i] for i in range(3)]
        L = math.sqrt(sum(v * v for v in d))
        rot = (-math.degrees(math.asin(d[1] / L)), math.degrees(math.atan2(d[0], d[2])), 0)
        return k.box(n, (w, h, L), [(a[i] + b[i]) / 2 for i in range(3)], rot, color=c, mat=m, shadow=sh)

    def chain(a, b, sag, n, w=.9, c=IRON2):
        p = [[a[j] + (b[j] - a[j]) * i / n - (sag * 4 * (i / n) * (1 - i / n) if j == 1 else 0) for j in range(3)] for i in range(n + 1)]
        for i in range(n):
            e = [p[i + 1][j] + (p[i + 1][j] - p[i][j]) * .12 for j in range(3)]
            beam('Link', p[i], e, w if i % 2 else w * .35, w * .35 if i % 2 else w, c, sh=False)

    def spike(n, x, y, z, w, h, t, c, up=True, m='Metal'):
        """triangle in the XY plane; y is its flat side"""
        cy, rz = (y + h / 2, 0) if up else (y - h / 2, 180)
        k.wedge(n, (t, h, w / 2), (x - w / 4, cy, z), (0, 90, rz), color=c, mat=m)
        k.wedge(n, (t, h, w / 2), (x + w / 4, cy, z), (0, -90, rz), color=c, mat=m)

    def gear(x, y, z, r, axis, c, teeth=10, t=1.4, off=0, hub=BRASS):
        s = 1 if axis == 'z' else -1  # visible side: +Z or -X
        k.cyl('Gear', r, t, (x, y, z), axis, color=c, mat='Metal')
        for i in range(teeth // 2):  # one bar makes two opposite teeth
            a = 360 / teeth * i + off; L = r * 2.46
            if axis == 'z':
                p, rot, sz = (x, y, z), (0, 0, a), (r * .3, L, t * .9)
            else:
                p, rot, sz = (x, y, z), (a, 0, 0), (t * .9, L, r * .3)
            k.box('Tooth', sz, p, rot, color=c, mat='Metal', shadow=False)
        o = lambda e: (x, y, z + e) if axis == 'z' else (x - e, y, z)
        k.cyl('GearDish', r * .74, .3, o(t / 2 + .1), axis, color=DARK, mat='Metal', shadow=False)
        for a in (off, off + 90):
            k.box('Spoke', (r * .22, r * 1.5, .5) if axis == 'z' else (.5, r * 1.5, r * .22), o(t / 2 + .3), (0, 0, a) if axis == 'z' else (a, 0, 0), color=c, mat='Metal', shadow=False)
        k.cyl('Hub', r * .26, 1, o(t / 2 + .4), axis, color=hub, mat='Metal', shadow=False)

    def chimney(x, z, y0, y1, r, fx=None):
        h = y1 - y0
        k.cyl('Chimney', r, h, (x, (y0 + y1) / 2, z), color=BAS, mat='Brick')
        k.cyl('ChimneyFoot', r + .8, 2, (x, y0 + 1, z), color=IRON, mat='Metal')
        k.cyl('ChimneyBand', r + .35, 1.2, (x, y0 + h * .55, z), color=RED2, mat='Metal')
        k.cyl('ChimneyRim', r + .9, 2, (x, y1 - 1, z), color=IRON, mat='Metal')
        k.cyl('ChimneyGlow', r * .75, .4, (x, y1 + .1, z), color=LAVA, mat='Neon', shadow=False, fx=fx)

    def bridge(x0, x1, z0, z1, y, along):
        """iron walkway; y = deck top"""
        cx, cz, w, d = (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0
        k.box('BridgeDeck', (w, .8, d), (cx, y - .4, cz), color=IRON, mat='DiamondPlate')
        for s in (-1, 1):
            if along == 'x':
                zz = cz + s * (d / 2 - .3)
                I('BridgeGirder', (w, 1.8, .7), (cx, y - 1.3, zz), RED); I('Rail', (w, .4, .4), (cx, y + 3, zz), BRASS, sh=False)
                for i in range(3): I('RailPost', (.5, 3, .5), (x0 + w * (i + .5) / 3, y + 1.5, zz), sh=False)
            else:
                xx = cx + s * (w / 2 - .3)
                I('BridgeGirder', (.7, 1.8, d), (xx, y - 1.3, cz), RED); I('Rail', (.4, .4, d), (xx, y + 3, cz), BRASS, sh=False)
                for i in range(3): I('RailPost', (.5, 3, .5), (xx, y + 1.5, z0 + d * (i + .5) / 3), sh=False)

    def lantern(x, y, z, drop=2):
        I('LampChain', (.2, drop, .2), (x, y - drop / 2, z), sh=False)
        I('LampCap', (1.8, .4, 1.8), (x, y - drop, z), DARK, sh=False)
        N('Lamp', (1.2, 1.5, 1.2), (x, y - drop - .9, z), HOT)

    # ---------- furnace: x 46..98, z -134..-104 ----------
    X = 72
    B('FurnaceBase', (51.6, 3, 25.2), (X, 1.5, -118.7), DARK)
    B('FurnaceBack', (46, 43, 15.5), (X, 24.5, -122), BAS, 'Brick')
    for s in (-1, 1):
        B('FurnaceCheek', (11, 43, 8), (X + s * 17.5, 24.5, -110.5), BAS, 'Brick')
        # corner buttress, three steps
        B('Buttress', (6.5, 20, 7), (X + s * 22.5, 10, -108), DARK)
        B('Buttress', (5.4, 14, 5.6), (X + s * 22.5, 27, -108.4), BAS)
        B('Buttress', (4.6, 12, 4.8), (X + s * 22.5, 40, -108.6), DARK)
        for y, w, d in ((8, 7.1, 7.6), (20, 7.1, 7.6), (34, 6, 6.2)):
            I('ButtressBand', (w, 1.4, d), (X + s * 22.5, y, -108), IRON)
            if y < 30:
              for q in (-1, 1): k.ball('Rivet', .45, (X + s * 22.5 + q * w * .32, y, -108 + d / 2), color=BRASS, mat='Metal', shadow=False)
        N('ButtressSlit', (1.2, 6, .3), (X + s * 22.5, 14, -104.45), LAVA)
        I('SlitFrame', (2.4, .7, .5), (X + s * 22.5, 17.3, -104.4), BRASS, sh=False)
        I('SlitFrame', (2.4, .7, .5), (X + s * 22.5, 10.7, -104.4), BRASS, sh=False)
        # mouth frame
        I('MouthJamb', (2.4, 19, 3), (X + s * 13, 12.5, -106), RED2)
        I('MouthJambFoot', (3.4, 2.4, 4.3), (X + s * 13, 4.2, -105.9), IRON)
        k.wedge('MouthCorner', (2.6, 6, 6), (X + s * 9, 19, -106.1), (0, s * 90, 180), color=RED2, mat='Metal')
        # cheek panel and pipes
        B('CheekPanel', (4, 10, .5), (X + s * 17, 11, -106.3), DARK)
        for i in range(3): N('CheekVent', (2.8, .6, .3), (X + s * 17, 8.4 + i * 2.6, -106), DEEP)
        # eyes: recess, glow, brow
        B('EyeSocket', (12, 6.4, 1), (X + s * 10.2, 32, -106.2), DARK, rot=(0, 0, s * 14))
        N('Eye', (9, 2.4, .5), (X + s * 10, 31.8, -105.6), HOT, rot=(0, 0, s * 14))
        N('EyeGlow', (10.4, .7, .5), (X + s * 10.4, 30, -105.5), LAVA, rot=(0, 0, s * 14))
        I('Brow', (15, 2.8, 3.4), (X + s * 9.8, 35.6, -105.6), IRON, rot=(0, 0, s * 14))
        I('BrowTrim', (15.2, .7, 3.7), (X + s * 9.4, 37.3, -105.6), BRASS, rot=(0, 0, s * 14))
        # horns
        beam('Horn', (X + s * 20, 45, -111), (X + s * 26, 52, -111), 5, 5, LITE, 'Slate')
        beam('Horn', (X + s * 25.2, 50.5, -111), (X + s * 25.4, 59, -111), 3.8, 3.8, LITE, 'Slate')
        k.wedge('HornTip', (3, 7.5, 3), (X + s * 24.7, 62.5, -111), (0, -s * 90, 0), color=RED2, mat='Slate')
        I('HornRing', (5.4, 1.4, 5.4), (X + s * 25.2, 53.6, -111), BRASS)
    B('FurnaceBrow', (24, 24, 8), (X, 34, -110.5), BAS, 'Brick')
    I('MouthLintel', (29, 2.6, 3.4), (X, 22.6, -106), RED2)
    I('LintelTrim', (30.4, .8, 4), (X, 24.2, -105.9), BRASS)
    I('MouthSill', (24, 1.6, 4), (X, 3.6, -106), IRON)
    # the fire inside, layered so that it is not one flat glow
    N('FireBack', (24, 18, .4), (X, 12.4, -113.8), '#a62a08')
    k.box('FireCore', (15, 3, .5), (X, 4.6, -112.7), color=HOT, mat='Neon', shadow=False, light=(LAVA, 60, 3), fx='fire')
    for i, (x, w, h) in enumerate(((-8, 6, 8), (0, 8, 13), (8, 6, 9), (-4, 5, 7), (4, 5, 6))):
        spike('Flame', X + x, 4.4, -113.3 if i < 3 else -112.8, w, h, .4, LAVA if i < 3 else HOT, m='Neon')
    for x, r in ((-9.5, 2.6), (-5.5, 2), (5.6, 2.2), (9.4, 2.8), (-2.2, 1.5)):
        k.ball('Coal', r, (X + x, 4 + r * .4, -110.4), color='#3a1c18', mat='Slate', shadow=False)
    for i in range(5): spike('Tooth', X - 9 + i * 4.5, 21.6, -106, 3.4, 4.4 if i % 2 else 6, 1.6, IRON2, False)
    for x in (-9.6, -5.6, 5.6, 9.6): spike('Tooth', X + x, 4.4, -105.6, 3, 4 if abs(x) > 6 else 2.8, 1.6, IRON2)
    # nose: rune gem
    B('NosePlate', (5, 9, 1), (X, 29, -106.1), DARK)
    k.box('Gem', (2.6, 2.6, .8), (X, 30, -105.4), (0, 0, 45), color=PURP, mat='Neon', shadow=False)
    I('GemFrame', (3.6, 3.6, .7), (X, 30, -105.6), BRASS, rot=(0, 0, 45))
    # crown
    I('Cornice', (49, 1.6, 25), (X, 46.2, -118.4), IRON); B('Cornice', (50, 1.4, 26), (X, 47.7, -118.4), DARK)
    B('Crown', (34, 5, 18), (X, 50.9, -119), BAS, 'Brick'); I('CrownTrim', (35, 1, 19), (X, 53.7, -119), RED2)
    for i in range(5): spike('CrownSpike', X - 12 + i * 6, 48.4, -106.4, 4.6, 5 + 2.4 * (2 - abs(i - 2)), 1.6, RED2 if i % 2 else IRON)
    chimney(X - 10, -122, 54, 68.5, 4.6, 'smoke'); chimney(X + 10, -122, 54, 66, 4.6, 'smoke'); chimney(X, -117, 54, 60, 3.4)
    # sides and back
    for s in (-1, 1):
        xf = X + s * 23
        for z in (-117, -123.5, -130):
            B('SideButtress', (3, 30, 2.6), (xf + s * .7, 18, z), DARK)
            k.wedge('ButtressCap', (2.6, 4, 3), (xf + s * .7, 35, z), (0, -s * 90, 0), color=IRON, mat='Metal')
        for y in (9, 24): I('SideBand', (1.6, 1.4, 19), (xf + s * .6, y, -121), RED)
        for z in (-120.2, -126.7):
            N('SideVent', (.4, 5, 2.6), (xf + s * .05, 15.5, z), DEEP)
            for y in (14.6, 16.4): I('VentBar', (.6, .5, 3.4), (xf + s * .3, y, z), IRON, sh=False)
            I('VentHood', (1.6, .7, 4.2), (xf + s * .7, 19, z), BRASS, sh=False)
        k.cyl('SidePipe', 1, 36, (xf + s * .8, 21, -113.5), color=BRASS, mat='Metal')
        for y in (6, 32): k.cyl('PipeRing', 1.4, .8, (xf + s * .8, y, -113.5), color=IRON, mat='Metal', shadow=False)
    for x in (-18, -6, 6, 18): B('BackButtress', (3, 32, 1.6), (X + x, 19, -130.4), DARK)
    I('BackBand', (47, 1.4, 1.2), (X, 10, -130.4), RED); I('BackBand', (47, 1.4, 1.2), (X, 26, -130.4), RED)
    for x in (-12, 0, 12): N('BackVent', (5, 3, .3), (X + x, 17, -129.9), DEEP); I('VentHood', (6, .7, 1.2), (X + x, 19.2, -130.4), BRASS, sh=False)
    k.obstacle(72, -117.75, 52, 27.5)

    # lava tongue and channel to the anvil
    N('LavaTongue', (4.4, 4.7, .7), (X, 2.4, -103.8), LAVA)
    N('LavaTongueCore', (1.8, 4.8, .3), (X, 2.42, -103.4), HOT)
    N('LavaChannel', (3.6, .12, 29), (X, .16, -88.6), LAVA); N('LavaChannelCore', (1.4, .06, 28), (X, .23, -88.6), HOT)
    for s in (-1, 1): B('ChannelCurb', (1.2, .5, 29), (X + s * 2.4, .25, -88.6), DARK, sh=False)
    for z in (-97, -88, -79): k.box('ChannelGrate', (7.6, .3, 4), (X, .55, z), color=IRON2, mat='DiamondPlate', shadow=False)

    # ---------- anvil dais: x 58..86, z -74..-58 ----------
    B('Dais', (28, 1.4, 16), (X, .7, -66), DARK); B('DaisTop', (26, 1.8, 14), (X, 2.2, -66), BAS); I('DaisTrim', (26.4, .5, 14.4), (X, 2.95, -66), BRASS)
    for s in (-1, 1):
        for x in (-8, 0, 8):
            N('Rune', (3.4 if x else 2, .7, .2), (X + x, 2.05, -66 + s * 7.03), LAVA if x else PURP)
    AX = 68
    I('AnvilFoot', (15, 2, 9), (AX, 4.2, -66), IRON); I('AnvilFootTop', (12, 1.4, 7), (AX, 5.9, -66), DARK)
    I('AnvilWaist', (8, 4, 4.8), (AX, 8.4, -66), IRON)
    for s in (-1, 1): k.wedge('AnvilFlare', (4.8, 2.4, 3), (AX + s * 5.4, 9.3, -66), (0, -s * 90, 180), color=IRON, mat='Metal')
    I('AnvilTop', (15, 4, 7.6), (AX + .8, 12.5, -66), IRON2); I('AnvilFace', (15.4, .7, 8), (AX + .8, 14.7, -66), '#a39aa8')
    I('AnvilInlay', (11, 1.2, 7.9), (AX + .8, 12.4, -66), RED2)
    N('AnvilRune', (1.6, 1.6, 8.2), (AX + .8, 12.4, -66), PURP, rot=(0, 0, 45))
    for i, (r, l) in enumerate(((2.7, 2.2), (2, 1.6), (1.2, 1.4))): k.cyl('AnvilHorn', r, l, (60.4 - (0, 1.8, 3)[i] + .3, 13 + i * .35, -66), 'x', color=IRON2, mat='Metal')
    N('HotBlade', (11, .5, 1.8), (AX, 15.3, -65.4), HOT, light=(LAVA, 26, 1.6), fx='embers'); N('HotBladeTip', (1.3, .48, 1.3), (AX - 5.5, 15.3, -65.4), LAVA, rot=(0, 45, 0))
    I('BladeTang', (3, .4, .8), (AX + 6.8, 15.25, -65.4), DARK)
    # hammer standing on its head
    HX = 81
    I('HammerHead', (7.6, 7.6, 9), (HX, 7.1, -66), IRON2)
    for s in (-1, 1):
        I('HammerFace', (8.8, 8.8, 2.4), (HX, 7.6, -66 + s * 5.6), RED2); I('HammerRim', (9.2, 1, 2.8), (HX, 10.6, -66 + s * 5.6), BRASS)
        k.box('HammerRune', (.3, 2.6, 2.6), (HX + s * 3.85, 7.4, -66), (45, 0, 0), color=PURP, mat='Neon', shadow=False)
    I('HammerCollar', (4.6, 2.6, 4.6), (HX, 12, -66), BRASS)
    k.cyl('HammerShaft', 1.5, 33, (HX, 29, -66), color=WOOD, mat='Wood')
    for i in range(5): k.cyl('GripWrap', 1.75, 1.3, (HX, 18 + i * 5.5, -66), color=RED2 if i % 2 else DARK, mat='Fabric')
    I('Pommel', (4.4, 4, 4.4), (HX, 47, -66), IRON2, rot=(0, 45, 0)); N('PommelGem', (2.6, 2.6, 4.9), (HX, 47, -66), PURP, rot=(0, 0, 45))
    chain((91, 42, -107), (HX, 45, -66), 6, 12, 1.5); chain((52, 42, -107), (HX, 45, -66), 7, 14, 1.5)
    k.obstacle(72, -66, 28, 16)

    # ---------- crucible foundry: x 12..31, z -126..-98 ----------
    CX = 21.5
    B('FoundryBlock', (17, 14, 9), (CX, 7, -121), BAS, 'Brick'); B('FoundryPlinth', (18.4, 2.4, 9.8), (CX, 1.2, -121), DARK)
    I('FoundryCornice', (18.4, 1.6, 10), (CX, 14.8, -121), RED); k.box('FoundryDeck', (17.6, .6, 9.4), (CX, 15.8, -121), color=IRON, mat='DiamondPlate')
    for s in (-1, 1):
        for z in (-124.8, -117.2): B('FoundryPier', (1.8, 12, 1.8), (CX + s * 8.4, 8, z), DARK)
        N('FoundryGrate', (.3, 5, 4), (CX + s * 8.55, 6.5, -121), DEEP)
        for z in (-122.4, -121, -119.6): I('GrateBar', (.5, 5.2, .4), (CX + s * 8.8, 6.5, z), sh=False)
        I('GrateHood', (1.4, .8, 5.6), (CX + s * 8.8, 9.6, -121), BRASS)
        N('FoundryVent', (5, 2.6, .3), (CX + s * 4, 7, -125.6), DEEP); I('GrateHood', (6, .7, 1), (CX + s * 4, 9, -125.6), BRASS, sh=False)
        # A-frame towers
        x = CX + s * 8.4
        beam('FrameLeg', (x, 0, -99.5), (x, 33, -108.5), 1.5, 1.9, RED); beam('FrameLeg', (x, 16, -121), (x, 33, -113), 1.5, 1.9, RED)
        I('FrameTop', (2.2, 2.6, 9), (x, 33.4, -110.8), IRON); I('FrameTie', (1, 1.2, 16), (x, 23.4, -110.5), IRON)
        I('FrameFoot', (2.8, 2, 3.4), (x - s * .2, 1, -99.9), IRON)
        k.cyl('Bearing', 2.4, 1.4, (CX + s * 7.6, 23.4, -110.8), 'x', color=BRASS, mat='Metal')
    I('FrameBeam', (19, 2.2, 2.6), (CX, 35.4, -110.8), RED2); I('FrameBeamTrim', (18.8, .6, 3.2), (CX, 36.8, -110.8), BRASS)
    a = 38; q = math.radians(a)
    def cr(n, r, l, dy, c, m='Metal', **kw): k.cyl(n, r, l, (CX, 23.4 + dy * math.cos(q), -110.8 + dy * math.sin(q)), rot=(a, 0, 0), color=c, mat=m, **kw)
    cr('CrucibleBottom', 3.8, 1.6, -5.6, DARK); cr('Crucible', 5.2, 2.4, -3.7, IRON); cr('Crucible', 6, 7.6, 1.2, IRON)
    cr('CrucibleBand', 6.35, 1.2, -1.2, BRASS); cr('CrucibleRim', 6.6, 1.2, 4.9, RED2); cr('CrucibleLava', 5.5, .3, 5.5, LAVA, 'Neon', shadow=False)
    ly, lz = 23.4 + 5.6 * math.cos(q) - 6 * math.sin(q), -110.8 + 5.6 * math.sin(q) + 6 * math.cos(q)
    k.box('CrucibleSpout', (3.6, .9, 3), (CX, ly - .35, lz), (a * .7, 0, 0), color=RED2, mat='Metal')
    N('LavaStream', (2.2, ly - 3.4, 1), (CX, (ly + 3.6) / 2, lz + 1.3), LAVA, light=(LAVA, 32, 2)); N('LavaStreamCore', (.9, ly - 3.4, .4), (CX, (ly + 3.6) / 2, lz + 1.9), HOT)
    for s in (-1, 1): chain((CX + s * 4, 34.5, -110.8), (CX + s * 5.6, 24, -110), 0, 3, .9)
    # basin
    for s in (-1, 1):
        B('BasinWall', (1.8, 4, 12), (CX + s * 6, 2, -105.5), BAS); B('BasinWall', (14.1, 4.02, 1.8), (CX, 2.01, -105.5 + s * 5.9), DARK)
        N('BasinRune', (3.4, 1, .2), (CX + s * 3.6, 2.2, -98.68), LAVA)
    I('BasinTrim', (14.6, .6, 2.4), (CX, 4.3, -99.6), BRASS); I('BasinTrim', (2.4, .6, 13), (CX - 6, 4.29, -105.5), BRASS); I('BasinTrim', (2.4, .6, 13), (CX + 6, 4.29, -105.5), BRASS)
    N('BasinLava', (10.4, .3, 10.4), (CX, 3.4, -105.5), LAVA, fx='embers'); N('BasinHot', (5, .1, 4), (CX, 3.65, lz + 1.3), HOT)
    # second crucible on the deck
    k.cyl('SmallPot', 2.6, 4.4, (CX - 3.6, 18.3, -121.4), color=IRON2, mat='Metal'); k.cyl('PotRim', 3, .8, (CX - 3.6, 20.6, -121.4), color=BRASS, mat='Metal'); k.cyl('PotLava', 2.3, .2, (CX - 3.6, 21.1, -121.4), color=LAVA, mat='Neon', shadow=False)
    chimney(CX + 4.6, -122.6, 16, 40, 2.4)
    k.obstacle(CX, -112, 19, 28)

    # ---------- bottle kilns: x 16..36, z -80..-52 ----------
    def kiln(x, z, prof, c):
        y = 0
        for i, (r, h) in enumerate(prof):
            k.cyl('Kiln', r, h, (x, y + h / 2, z), color=(c, BAS)[i % 2], mat='Brick'); y += h
            if i % 2 == 0: k.cyl('KilnBand', r + .3, .8, (x, y - .1, z), color=BRASS if i else IRON, mat='Metal', shadow=False)
        k.cyl('KilnGlow', prof[-1][0] * .7, .5, (x, y + .4, z), color=LAVA, mat='Neon', shadow=False)

    def kdoor(x, z, yaw, r, w=5, h=6.4, **kw):
        f = (math.sin(math.radians(yaw)), math.cos(math.radians(yaw))); g = (f[1], -f[0])
        P = lambda d, u, y: (x + f[0] * d + g[0] * u, y, z + f[1] * d + g[1] * u)
        for s in (-1, 1): B('DoorPost', (1.4, h + 1.4, 2.6), P(r - .4, s * (w / 2 + .6), (h + 1.4) / 2), DARK, rot=(0, yaw, 0))
        I('DoorLintel', (w + 3.4, 1.6, 3), P(r - .4, 0, h + 1.8), RED2, rot=(0, yaw, 0)); I('DoorTrim', (w + 4, .5, 3.4), P(r - .4, 0, h + 2.8), BRASS, rot=(0, yaw, 0))
        N('DoorFire', (w, h, .3), P(r - .1, 0, h / 2 + .5), DEEP, rot=(0, yaw, 0)); N('DoorCore', (w * .6, h * .45, .3), P(r + .1, 0, h * .3), HOT, rot=(0, yaw, 0), **kw)
        for u in (-.2, .2): I('DoorBar', (.4, h, .4), P(r + .5, u * w, h / 2 + .5), rot=(0, yaw, 0), sh=False)

    kiln(25.4, -70.6, ((8.8, 9), (8, 7), (6.4, 6), (4.8, 6), (3.6, 9), (4.2, 1.6)), RED)
    kiln(28.4, -58.6, ((6, 7), (5.2, 5), (3.8, 5), (2.7, 6), (3.2, 1.4)), BAS)
    kdoor(25.4, -70.6, 90, 8.8); kdoor(28.4, -58.6, 0, 5.9, 4.4, 5.4, light=(LAVA, 24, 1.6)); kdoor(25.4, -70.6, 270, 8.8, 4.4, 5.8)
    for x, z, y, n in ((18.6, -57, 0, 3), (18.6, -57, 1.6, 2)):  # ingot stack
        for i in range(n): I('Ingot', (4.6, 1.5, 2), (x, y + .75, z + (i - (n - 1) / 2) * 2.4), BRASS if (i + n) % 2 else IRON2)
    k.cyl('QuenchTub', 2.2, 3.4, (33.6, 1.7, -78), color=WOOD, mat='WoodPlanks'); k.cyl('TubHoop', 2.35, .5, (33.6, 2.6, -78), color=IRON, mat='Metal', shadow=False); k.cyl('TubGlow', 1.8, .15, (33.6, 3.45, -78), color=PURP, mat='Neon', shadow=False)
    k.obstacle(26, -66, 20, 28)

    # ---------- gearworks: x 118..134, z -134..-112 ----------
    GX, GZ = 123.9, -121.6
    B('GearBase', (14.4, 4, 19.4), (GX, 2, GZ), DARK); B('GearHall', (12, 28, 17), (GX, 18, GZ), BAS, 'Brick')
    I('GearCornice', (13.8, 1.4, 18.8), (GX, 32.6, GZ), IRON); I('GearBand', (12.6, 1.2, 17.6), (GX, 17.4, GZ), RED)
    for s in (-1, 1):
        for t in (-1, 1): B('GearPier', (2.4, 29, 2.4), (GX + s * 5.7, 18, GZ + t * 8.2), DARK)
        k.wedge('GearRoof', (18.6, 7, 7), (GX + s * 3.45, 36.8, GZ), (0, -s * 90, 0), color=RED, mat='Metal')
        N('AtticWindow', (2.2, 2.2, .3), (GX, 35.2, GZ + s * 9.25), LAVA, rot=(0, 0, 45))
    I('RoofRidge', (1.6, 1, 19.4), (GX, 40.4, GZ), BRASS)
    chimney(GX + 3, GZ - 5, 34, 50, 2.2)
    gx = GX - 6.7
    gear(gx, 9.4, GZ + 3, 5, 'x', IRON2, 10); gear(gx, 21.6, GZ - 2.2, 6.2, 'x', BRASS, 12, off=8, hub=RED2); gear(gx, 28, GZ + 6.4, 3, 'x', RED2, 8, off=11)
    N('GearDoor', (.3, 6.4, 3.6), (GX - 6.2, 7.2, GZ - 6), DEEP)
    for z in (-7.2, -6, -4.8): I('DoorBar', (.5, 6.6, .4), (GX - 6.5, 7.2, GZ + z), sh=False)
    I('GrateHood', (1.6, .8, 5.4), (GX - 6.4, 11, GZ - 6), BRASS)
    gear(GX - .4, 10.6, GZ + 9.2, 4.6, 'z', RED2, 10, off=9); gear(GX + 2, 24, GZ + 9.2, 3.6, 'z', IRON2, 8)
    for y in (8, 14, 22, 28): N('GearSlit', (.3, 3, 1.4), (GX + 6.1, y, GZ), DEEP)
    k.cyl('SteamPipe', .9, 30, (GX + 6.6, 17, GZ + 5), color=BRASS, mat='Metal'); k.cyl('SteamPipe', .9, 30, (GX + 6.6, 17, GZ - 5), color=IRON2, mat='Metal')
    k.obstacle(123.5, -120.75, 16, 21.5)

    # ---------- sword rack: x 122..132, z -96..-60 ----------
    WX = 126.5
    B('RackPlinth', (9.6, 1.6, 36), (WX, .8, -78), DARK); I('RackPlinthTrim', (9.9, .4, 36.2), (WX, 1.55, -78), BRASS)
    B('RackWall', (2.6, 15, 33), (WX, 9, -78), LITE, 'Brick')
    for z in (-95, -86.5, -78, -69.5, -61):
        B('RackPost', (4.2, 17, 1.8), (WX, 8.5, z), DARK); I('PostCap', (5, 1, 2.4), (WX, 15.4, z), IRON)
    for s in (-1, 1): I('RackBeam', (.9, 1, 34), (WX + s * 1.9, 12.6, -78), RED); I('RackBeam', (.9, 1, 34), (WX + s * 1.9, 4.4, -78), RED)

    def sword(z, s, bl, gr, gem, w=2.4, axe=False):
        x = WX + s * 3; y = 13.4  # guard height, blade points down
        if axe:
            k.cyl('AxeShaft', .45, 16, (x, 10, z), color=WOOD, mat='Wood'); I('AxeCore', (1.3, 3, 3.6), (x, 14, z), gr)
            for t in (-1, 1):
                k.wedge('AxeBlade', (.6, 2.4, 2.6), (x, 15.2, z + t * 2.2), (0, 90 - t * 90, 0), color=bl, mat='Metal'); k.wedge('AxeBlade', (.6, 2.4, 2.6), (x, 12.8, z + t * 2.2), (0, 90 - t * 90, 180), color=bl, mat='Metal')
            N('AxeGem', (.3, 1.2, 1.2), (x + s * .75, 14, z), gem, rot=(45, 0, 0)); return
        I('Blade', (.6, 9, w), (x, y - 4.6, z), bl); I('BladeFuller', (.8, 8, w * .3), (x, y - 4.4, z), gr, sh=False)
        for t in (-1, 1): k.wedge('BladeTip', (.6, 2, w / 2), (x, y - 10.1, z + t * w / 4), (0, 90 + t * 90, 180), color=bl, mat='Metal')
        I('Guard', (1.3, 1, w * 2.1), (x, y + .2, z), gr); k.cyl('Grip', .45, 3.4, (x, y + 2.3, z), color=WOOD, mat='Fabric')
        k.ball('Pommel', .8, (x, y + 4.4, z), color=gr, mat='Metal'); N('GuardGem', (.3, 1, 1), (x + s * .7, y + .2, z), gem, rot=(45, 0, 0), light=(HOT, 34, 2) if gem == HOT else None)
    ST = '#c9c1d0'
    sword(-90.8, -1, ST, BRASS, LAVA, 2.6); sword(-82.2, -1, RED2, IRON, HOT, 3.2); sword(-73.8, -1, ST, BRASS, PURP, axe=True); sword(-65.2, -1, '#8e74b4', BRASS, PURP, 2.8)
    sword(-90.8, 1, '#8e74b4', IRON2, PURP, 2.8); sword(-73.8, 1, ST, RED2, LAVA, 3); sword(-65.2, 1, ST, BRASS, HOT, axe=True)
    k.cyl('Shield', 3.4, .7, (WX + 2.6, 8.6, -82.2), 'x', color=RED2, mat='Metal'); k.cyl('ShieldBoss', 1.3, 1.2, (WX + 2.8, 8.6, -82.2), 'x', color=BRASS, mat='Metal'); k.cyl('ShieldRim', 3.8, .5, (WX + 2.5, 8.6, -82.2), 'x', color=IRON, mat='Metal')
    k.obstacle(126.5, -78, 10, 36)

    # ---------- mine: x 110..134, z -46..-18 ----------
    MZ = -32
    seen = set(k.col.objects)
    for n, s, p, c in (('MineRock', (13, 16, 8), (119.5, 8, -41), BAS), ('MineRock', (12, 14, 8), (119, 7, -23), BAS), ('MineRock', (13, 7, 11), (120, 14.5, -32), LITE),
                       ('MineRock', (10, 20, 23), (128, 10, -32), DARK), ('MineRock', (9, 6, 9), (127, 22, -36), BAS)):
        B(n, s, p, c)
    for x, z, w, h, d, yaw in ((112.6, -42, 7, 11, 3.6, 90), (112.4, -22, 7, 9, 3.6, 90), (120, -19.6, 11, 12, 3.4, 180), (120, -44.6, 12, 13, 3.4, 0), (128, -19.6, 6, 17, 3, 180), (132.4, -38, 9, 14, 3, 270), (132.2, -27, 8, 10, 3, 270), (127, -29.6, 8, 5, 4, 180)):
        y = 22.4 if (x, z) == (127, -29.6) else h / 2
        k.wedge('MineSlope', (w, h, d), (x, y, z), (0, yaw, 0), color=R.choice((BAS, LITE, DARK)), mat='Slate')
    B('TunnelDark', (.6, 10, 10), (121, 5, MZ), '#1d1417'); N('TunnelGlow', (.3, 3.4, 5), (120.6, 2, MZ), DEEP)
    for s in (-1, 1):
        I('PortalPost', (2.4, 11, 2), (112.6, 5.5, MZ + s * 5.6), IRON); I('PortalFoot', (3.2, 2, 2.8), (112.4, 1, MZ + s * 5.6), DARK)
        beam('PortalBrace', (112.6, 7.6, MZ + s * 4.8), (112.6, 10.8, MZ + s * 1.8), 1.6, 1, RED2)
        lantern(111.4, 11, MZ + s * 5.6, .8)
    I('PortalBeam', (3, 2.4, 15), (112.6, 12, MZ), RED2); I('PortalTrim', (3.4, .6, 15.6), (112.6, 13.4, MZ), BRASS)
    k.sign('MineSign', (.6, 3, 8.4), (111.4, 15.6, MZ), 'DEEP MINE', 'Left', color=DARK, text_color=HOT, mat='Metal')
    for y, z, h in ((8, -44.6, 8), (13, -39.5, 5), (10, -22, 7)): N('LavaVein', (.5, h, .9), (113.2 if z != -39.5 else 113, y, z), LAVA, rot=(R.uniform(-22, 22), 0, 0))
    for x, z, s in ((116, -37.5, 3), (117.5, -24, 2.6), (124, -28, 2.4)): k.box('Ore', (s, s, s), (x, 16.6 if z != -24 else 14.6, z), (30, 40, 20), color=PURP, mat='Glass')
    k.obstacle(122, -32, 24, 28)
    for o in set(k.col.objects) - seen: o.location.x -= 2.5

    # ---------- walkways above the lanes ----------
    bridge(31, 47, -124, -118, 16.6, 'x'); bridge(96, 120.5, -127, -121, 18.6, 'x'); bridge(124, 130, -60.6, -44, 18.6, 'z'); bridge(124, 130, -114, -95.4, 18.6, 'z')
    B('RackWalk', (6, 1.4, 35), (WX, 17.6, -78), IRON, 'DiamondPlate')
    for s in (-1, 1): I('Rail', (.4, .4, 35), (WX + s * 2.7, 21, -78), BRASS, sh=False)
    for z in range(-90, -60, 12):
        for s in (-1, 1): I('RailPost', (.5, 3, .5), (WX + s * 2.7, 19.6, z), sh=False)
    for x, y, z in ((39, 14.6, -118.4), (107, 16.4, -121.4), (124.4, 16.4, -52), (124.4, 16.4, -104)): lantern(x, y, z, 2)

    # ---------- rails, carts, turntable ----------
    def track(a, b, c, axis):
        P = (lambda u, y, v: (u, y, c + v)) if axis == 'x' else (lambda u, y, v: (c + v, y, u))
        S = (lambda l, h, w: (l, h, w)) if axis == 'x' else (lambda l, h, w: (w, h, l))
        for v in (-1.8, 1.8): I('Track', S(b - a, .4, .5), P((a + b) / 2, .5, v), IRON2, sh=False)
        n = round((b - a) / 4.6)
        for i in range(n): B('Sleeper', S(1.2, .3, 6), P(a + (b - a) * (i + .5) / n, .18, 0), WOOD, 'Wood', sh=False)

    def cart(x, z, axis, load, tint=IRON):
        S = (lambda l, h, w: (l, h, w)) if axis == 'x' else (lambda l, h, w: (w, h, l))
        P = lambda u, y, v: (x + u, y, z + v) if axis == 'x' else (x + v, y, z + u)
        I('CartFrame', S(8.4, .7, 3.6), P(0, 1.7, 0), DARK); I('CartTub', S(7.6, 3.2, 4.6), P(0, 3.6, 0), tint)
        I('CartRim', S(8.4, .6, 5.4), P(0, 5.3, 0), BRASS)
        for u in (-2.6, 2.6):
            I('CartRib', S(.7, 3.2, 5), P(u, 3.6, 0), IRON2)
            k.cyl('CartWheels', 1.1, 4.4, P(u, 1.4, 0), 'z' if axis == 'x' else 'x', color=IRON2, mat='Metal')
        for i in range(4):
            r = R.uniform(1.2, 1.7); p = P(-2.6 + i * 1.75, 5.6, R.uniform(-.7, .7))
            if load == 'ore': k.box('CartOre', (r * 1.5,) * 3, p, (R.uniform(0, 60), R.uniform(0, 90), 20), color=(BAS, PURP, LITE, BAS)[i], mat='Slate' if i != 1 else 'Glass')
            else: k.ball('CartCoal', r, p, color=(LAVA if i == 2 else '#3a1c18'), mat='Neon' if i == 2 else 'Slate')

    track(40, 97.6, MZ, 'x'); track(110.4, 121, MZ, 'x'); track(-132, -38.4, 104, 'z')
    k.cyl('Turntable', 6.4, .4, (104, .25, MZ), color=IRON, mat='DiamondPlate'); k.cyl('TurntableRing', 6.8, .24, (104, .2, MZ), color=BRASS, mat='Metal', shadow=False)
    for v in (-1.8, 1.8): I('Track', (12.4, .4, .5), (104, .6, MZ + v), IRON2, sh=False)
    cart(72, MZ, 'x', 'ore', RED); cart(81.6, MZ, 'x', 'coal'); I('Coupling', (1.6, .5, .6), (76.8, 1.8, MZ), DARK, sh=False)
    k.obstacle(76.8, MZ, 18.4, 6)
    cart(104, -82, 'z', 'coal', RED); k.obstacle(104, -82, 6, 9)
    B('BufferPlate', (1, .9, 6), (39.6, .5, MZ), RED2, 'Metal')

    # ---------- floor detail ----------
    for x, z, w, d in ((52, -90, 12, 12), (92, -90, 9, 12), (47, -48, 10, 10), (30, -34, 12, 12)):
        k.box('FloorPlate', (w, .14, d), (x, .07, z), color=IRON, mat='DiamondPlate', shadow=False)
        for s in (-1, 1): I('PlateEdge', (w, .2, .7), (x, .11, z + s * (d / 2 - .35)), BRASS, sh=False)
    for x, z, l, yaw in ((40, -94, 11, 30), (46, -70, 9, 70), (112, -54, 10, 60), (56, -18, 12, 80), (68, -20, 8, 35), (116, -104, 8, 10)):
        N('LavaCrack', (.7, .1, l), (x, .1, z), LAVA, rot=(0, yaw, 0)); B('CrackRim', (1.7, .08, l + 1), (x, .05, z), DARK, rot=(0, yaw, 0), sh=False)
