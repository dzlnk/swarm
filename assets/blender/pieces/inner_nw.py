"""inner_nw: old brick apartment blocks round a courtyard. Corner tower (hotel), wing with a collapsed east end, bakery house, playground.

Windows cost no parts of their own: a dark core stands behind brick piers and storey slabs, so every opening is really recessed."""
import math, random

FL = 6           # storey height
TAN = '#a87850'  # brick of the corner house
CREAM = '#c9b993'


def build(k):
    R = random.Random(41)

    # wall helper: face 'N','S','W','E', wall plane p, coordinate u along the wall
    def onwall(name, face, p, u, y, w, h, t=.25, out=0, rot=0, **kw):
        s = 1 if face in 'SE' else -1
        q = p + s * (out + t / 2 - .02)
        if face in 'NS':
            return k.box(name, (w, h, t), (u, y, q), (0, 0, rot), **kw)
        return k.box(name, (t, h, w), (q, y, u), (rot, 0, 0), **kw)

    def slab(name, b, y0, y1, o, **kw):
        """Slab over the footprint b = (x0, x1, z0, z1) grown by o."""
        x0, x1, z0, z1 = b
        k.box(name, (x1 - x0 + 2 * o, y1 - y0, z1 - z0 + 2 * o), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), **kw)

    def block(b, levels, top, wall, trim, bays, corner=1.5, frame=CREAM, skip=(), stone='concrete_dark'):
        """b = footprint, levels = [(sill, head)] of the windows, bays = {face: [(u, width)]}."""
        x0, x1, z0, z1 = b
        slab('Glass', b, .1, top - .2, -.75, color='window')
        slab('Plinth', b, 0, levels[0][0], .22, color=stone, mat='Concrete')
        for i, (s, h) in enumerate(levels):
            up = levels[i + 1][0] if i + 1 < len(levels) else top
            slab('Wall', b, h, up, -.14, color=wall, mat='Brick')
            if i:
                slab('Sill', b, s - .4, s, .2, color=trim, mat='Concrete')
            slab('WindowFrame', b, s + (h - s) * .6, s + (h - s) * .6 + .22, -.6, color=frame, shadow=False)
        cs = {'NW': (x0, z0), 'NE': (x1, z0), 'SW': (x0, z1), 'SE': (x1, z1)}
        for n, (x, z) in cs.items():
            if n not in skip:
                k.box('Pier', (corner, top, corner), (x + math.copysign(corner / 2, (x0 + x1) / 2 - x), top / 2, z + math.copysign(corner / 2, (z0 + z1) / 2 - z)), color=wall, mat='Brick')
        for f, ws in bays.items():
            p = {'N': z0, 'S': z1, 'W': x0, 'E': x1}[f]
            for (u0, w0), (u1, w1) in zip(ws, ws[1:]):
                a, c = u0 + w0 / 2, u1 - w1 / 2
                onwall('Pier', f, p, (a + c) / 2, top / 2, c - a, top, .8, -.8, color=wall, mat='Brick')
            for u, w in ws:
                if w < 3.5 or w > 6:
                    continue  # behind the fire escape, above the wing
                onwall('Mullion', f, p, u, top / 2, .24, top - 1, .3, -.72, color=frame, shadow=False)

    def cornice(b, y, trim, h=1.4, dent=()):
        slab('Cornice', b, y, y + h, .85, color=trim, mat='Concrete')
        slab('CorniceCap', b, y + h, y + h + .3, 1.1, color='concrete_dark', mat='Concrete')
        for f, us in dent:
            p = {'N': b[2], 'S': b[3], 'W': b[0], 'E': b[1]}[f]
            for u in us:
                onwall('Bracket', f, p, u, y - .55, .6, 1.3, .7, .02, color=trim, mat='Concrete')

    def boards(f, p, u, y, w, h, n=2):
        for i in range(n):
            onwall('Board', f, p, u, y + (i - (n - 1) / 2) * h / n, w + 1, .75, .18, .02 + .12 * (i % 2), R.uniform(-13, 13), color=R.choice(['wood', '#8a6a48', 'wood_dark']), mat='Wood')

    def panel(name, f, p, u, y, w, h, color, mat='SmoothPlastic', out=-.5, **kw):
        onwall(name, f, p, u, y, w, h, .15, out, color=color, mat=mat, shadow=False, **kw)

    def door(f, p, u, color, w=3, awning=None):
        """Panelled door with stone surround, transom light, two steps and a canopy."""
        onwall('DoorFrame', f, p, u, 3, w + 1, 6, .5, -.2, color=CREAM, mat='Concrete')
        onwall('Door', f, p, u, 2.75, w, 4.6, .3, .15, color=color, mat='Wood')
        onwall('DoorGlass', f, p, u, 3.6, w * .6, 1.5, .1, .43, color='window', shadow=False)
        onwall('Step', f, p, u, .32, w + 1.6, .5, 1.5, .1, color='concrete', mat='Concrete')
        if awning:
            s = 1 if f in 'SE' else -1
            a = (14 * s, 0, 0) if f in 'NS' else (0, 0, -14 * s)
            sz = (w + 2, .3, 1.7) if f in 'NS' else (1.7, .3, w + 2)
            q = p + s * .75
            k.box('Canopy', sz, (u, 6.3, q) if f in 'NS' else (q, 6.3, u), a, color=awning, mat='CorrodedMetal')

    def awning(f, p, u, w, c1, c2, n=5, y=6.1):
        s, d = 1 if f in 'SE' else -1, w / n
        for i in range(n):
            v = u - w / 2 + d * (i + .5)
            sag = .35 if i == n - 2 else 0
            if f in 'NS':
                k.box('Awning', (d, .22, 1.9), (v, y - sag, p + s * .85), (26 * s, 0, 0), color=c1 if i % 2 else c2, mat='Fabric')
            else:
                k.box('Awning', (1.9, .22, d), (p + s * .85, y - sag, v), (0, 0, -26 * s), color=c1 if i % 2 else c2, mat='Fabric')

    # ---------- ground ----------
    k.box('Yard', (53.6, .3, 53.6), (-43, .02, -43), color='grass', mat='Grass', shadow=False)
    k.box('PathNorth', (39, .1, 5), (-36, .19, -53.2), color='concrete', mat='Pavement', shadow=False)
    k.box('PathPassage', (30, .1, 7), (-54.5, .18, -37), color='#87847b', mat='Pavement', shadow=False)
    k.box('PathDiagonal', (5, .1, 26), (-43.5, .22, -28.8), color='concrete', mat='Pavement', shadow=False)
    k.box('PathEast', (4, .1, 24), (-18.2, .24, -38.7), color='#87847b', mat='Pavement', shadow=False)
    for x, z, w, d, a in [(-46, -46, 7, 5, 20)]:
        k.box('DirtPatch', (w, .06, d), (x, .28, z), (0, a, 0), color='dirt', mat='Ground', shadow=False)

    LV = [(1.2, 5.7)] + [(FL * i + 1.7, FL * i + 4.9) for i in range(1, 6)]

    # ---------- corner tower: old hotel, x -70..-56, z -70..-44 ----------
    T, TH = (-70, -56, -70, -44), 36.6
    block(T, LV, TH, 'brick', CREAM, dict(
        W=[(-65.9, 4.4), (-60.2, 3.6), (-53.8, 3.6), (-48.1, 4.4)], N=[(-65.9, 4.2), (-60.1, 4.2)],
        S=[(-65.9, 4.2), (-60.1, 4.2)], E=[(-63, 10), (-52, 3.4), (-47.6, 3.4)]))
    cornice(T, TH, CREAM, 1.5)
    # what is left of the lights, curtains and boards
    for f, p, u, lv, w, c in [('W', -70, -53.8, 3, 3.4, 1), ('S', -44, -65.9, 1, 4, 2)]:
        s, h = LV[lv]
        panel('WindowLit', f, p, u, (s + h) / 2, w, h - s, 'window_lit', 'Neon', -.72, light=('window_lit', 14, 1.1) if c == 2 else None)
    for f, p, u, lv, w, c in [('W', -70, -65.9, 2, 1.5, 'white'), ('W', -70, -48.9, 1, 1.6, '#a8685e')]:
        s, h = LV[lv]
        panel('Curtain', f, p, u, (s + h) / 2 + .2, w, h - s - .3, c, 'Fabric', -.7)
    for f, p, u, lv, w in [('W', -70, -60.2, 1, 3.6), ('S', -44, -60.1, 1, 4.2), ('N', -70, -65.9, 1, 4.2)]:
        s, h = LV[lv]
        boards(f, p, u, (s + h) / 2, w, h - s, 1 + (lv == 1))
    # street side, west: hotel entrance and pawn shop
    door('W', -70, -53.8, '#3f5a52')
    k.box('HotelCanopy', (2.2, .7, 7), (-70.4, 6.7, -53.8), color='metal_dark', mat='Metal')
    k.sign('HotelSign', (1.9, 14.5, .6), (-71.25, 18.4, -57), 'H\nO\nT\nE\nL', 'Back', color='#7a2a24', text_color='#ffd98a')
    k.sign('HotelSignBack', (1.9, 14.5, .3), (-71.25, 18.4, -57.46), 'H\nO\nT\nE\nL', 'Front', color='#7a2a24', text_color='#ffd98a', mat='SmoothPlastic')
    boards('W', -70, -65.9, 3.6, 4.4, 4.4)
    onwall('Shutter', 'W', -70, -60.2, 3.4, 3.6, 4.4, .2, -.5, color='metal', mat='CorrodedMetal')
    k.sign('PawnSign', (.4, 1.7, 9.6), (-70.35, 6.7, -63.2), 'PAWN SHOP', 'Left', color='#2f4a44', text_color='yellow')
    # street side, north: laundromat
    k.sign('LaundrySign', (11.6, 1.7, .4), (-63, 6.7, -70.35), 'LAUNDROMAT', 'Front', color='#3b5f85', text_color='white')
    onwall('Door', 'N', -70, -60.1, 3, 3.4, 5.2, .2, -.5, color='red', mat='Wood')
    boards('N', -70, -65.9, 3.4, 4.2, 4, 2)
    # courtyard door
    door('S', -44, -60.1, '#3f5a52', awning='rust')
    # drain pipes
    for f, p, u in [('W', -70, -57), ('S', -44, -63)]:
        s = 1 if f == 'S' else -1
        k.cyl('DrainPipe', .28, 35, (u, 18.6, p + s * .3) if f == 'S' else (p + s * .3, 18.6, u), color='metal_dark', mat='Metal')
    # AC boxes
    for f, p, u, y in [('S', -44, -66.6, 20.6), ('N', -70, -59.4, 14.6), ('W', -70, -53, 26.7)]:
        onwall('ACUnit', f, p, u, y, 2, 1.5, 1.3, -.4, color='#a9aca8', mat='Metal')
    # roof: stair house and water tank against the sky
    top = TH + 1.8
    tx, tz = -62.6, -51
    k.box('TankStand', (4, 3, 4), (tx, top + 1.4, tz), color='metal_dark', mat='Metal')
    k.cyl('WaterTank', 2.9, 4, (tx, top + 4.8, tz), color='#7d5636', mat='WoodPlanks')
    k.cyl('TankHoop', 3, .3, (tx, top + 4.8, tz), color='metal_dark', mat='Metal')
    k.cyl('TankLid', 3.2, .4, (tx, top + 7, tz), color='rust', mat='CorrodedMetal')

    # ---------- wing, x -56..-42, z -70..-56 ----------
    H = 4 * FL
    W = (-56.6, -42, -70, -56)
    BR = '#6f4a40'
    block(W, LV[:4], H, BR, 'plaster', dict(N=[(-52.6, 3.8), (-46.6, 3.8)], S=[(-52.6, 3.8), (-46.6, 3.8)]), skip=('NW', 'SW'), stone='#5a5751')
    slab('Parapet', (-55.6, -42, -70, -56), H, H + 1.1, .3, color='plaster', mat='Concrete')
    s, h = LV[2]
    panel('WindowLit', 'S', -56, -46.6, (s + h) / 2, 3.6, h - s, 'window_lit', 'Neon', -.72, light=('window_lit', 14, 1.1))
    boards('N', -70, -52.6, 9.3, 3.8, 3.2)
    boards('S', -56, -52.6, 15.4, 3.8, 3.2, 1)
    door('S', -56, -46.6, 'wood_dark', awning='rust')
    door('N', -70, -46.6, '#4f5f6a')
    boards('N', -70, -52.6, 3.4, 3.8, 4)
    k.box('Chimney', (1.8, 4.6, 1.8), (-46.6, H + 2.4, -66), color='brick_dark', mat='Brick')

    # ---------- collapsed east end (x -42..-26) ----------
    k.box('RuinFloor0', (16, .4, 14), (-34, .2, -63), color='concrete_dark', mat='Concrete')
    papers = ['#a8685e', '#5f8088', '#b89a52', '#7f8f66']
    for f in range(4):  # wallpaper of the opened rooms
        for z, w, c in [(-66.2, 6.2, papers[f]), (-59.6, 6, papers[(f + 2) % 4])]:
            onwall('RoomWall', 'E', -42, z, f * FL + 3.1, w, 5.3, .2, .05, color=c, shadow=False)
        if f in (1, 3):
            onwall('RoomDoor', 'E', -42, (-65, -58.6, -67, -60.4)[f], f * FL + 2.5, 2.2, 4.2, .12, .24, color='wood_dark', mat='Wood')
    ends = [-30.5, -34, -37.4]  # east edge of floors 1..3
    for f, e in enumerate(ends):
        y = (f + 1) * FL
        k.box('RuinFloor', (e + 42, .7, 13), ((e - 42) / 2, y, -62.8), color='#a39c8e', mat='Concrete')
        z, w = (-60.6, -66, -61.5)[f], R.uniform(2, 2.8)  # broken edge
        k.box('BrokenEdge', (w, .5, R.uniform(2.4, 3.8)), (e + w / 2 - .5, y - .04, z), (0, R.uniform(-25, 25), 0), color='concrete', mat='Concrete')
        k.box('RoomDivider', (e + 42 - 2, 5.2, .4), (-42 + (e + 42 - 2) / 2, y - 2.9, -62.9), color='plaster', mat='Concrete')
    k.box('RoofRemnant', (4.4, .6, 8), (-40, H - .1, -65.2), (0, 0, -8), color='roof', mat='Slate')
    # back wall with real window openings, stepped
    bk = dict(color=BR, mat='Brick')
    for x1, y0, y1 in [(-26, 0, 1.5), (-29.4, 4.9, 7.3), (-33.2, 10.9, 13.3), (-37.4, 16.9, 19.3)]:
        k.box('RuinSpandrel', (x1 + 42, y1 - y0, .8), ((x1 - 42) / 2, (y0 + y1) / 2, -69.4), **bk)
        if y0:
            k.box('RuinSill', (x1 + 41.4, .4, 1.2), ((x1 - 42.6) / 2, y1 + .1, -69.45), color='plaster', mat='Concrete')
    for x, h in [(-41.4, 23), (-37.6, 21.2), (-33.6, 15), (-29.8, 8.8), (-26.6, 4.2)]:
        k.box('RuinPier', (1.5, h, 1.1), (x, h / 2, -69.42), (0, 0, 0), **bk)
    k.box('RuinSideWall', (.9, 6.4, 4), (-26.45, 3.2, -67), **bk)
    k.box('RuinSideWall', (.8, 3, 4.4), (-26.45, 1.5, -62.9), **bk)
    for x, w, h in [(-41, 2, 15), (-38.6, 3, 8.4), (-35.6, 3, 3.6)]:
        k.box('RuinFrontWall', (w, h, .9), (x, h / 2, -56.45), **bk)
    # furniture left in the rooms
    k.box('Mattress', (3.4, .5, 2.2), (-39.6, 19.2, -66.6), color='white', mat='Fabric')
    k.box('Bathtub', (3.4, 1.4, 1.8), (-38, 13, -59.4), (0, 8, 0), color='white')
    k.box('Sofa', (3.8, 1.9, 1.6), (-36.4, 7.3, -67), color='green', mat='Fabric')
    k.box('Fridge', (1.5, 3.2, 1.5), (-40.6, 8, -60.6), color='#c8d0c8')
    # fallen slabs and rubble (inside the obstacle)
    k.box('FallenSlab', (9, .7, 5.4), (-30.6, 2.7, -60.2), (0, -12, -30), color='#a39c8e', mat='Concrete')
    k.box('FallenSlab', (6, .6, 4.4), (-30.4, 2.3, -65.6), (14, 20, -24), color='roof', mat='Slate')
    k.box('FallenWall', (4.6, .8, 4), (-34.8, 1.6, -58.8), (18, 30, 8), **bk)
    for i in range(5):
        s = R.uniform(1.4, 2.8)
        x, z = R.uniform(-34, -27.6), R.uniform(-67.2, -57.6)
        k.box('Rubble', (s, s * .7, s * 1.1), (x, .5 + s * .2 + max(0, 1 - abs(x + 31) / 4) * .7, z), (R.uniform(-25, 25), R.uniform(0, 90), R.uniform(-25, 25)),
              color=R.choice(['brick', BR, 'brick_dark', 'concrete', 'plaster']), mat='Slate')
    for x, z in ((-35, -54), (-24.4, -62)):  # low debris spilled into the yard
        s = R.uniform(.8, 1.4)
        k.box('Debris', (s, .6, s * .8), (x, .35, z), (0, R.uniform(0, 90), R.uniform(-10, 10)), color=R.choice(['brick', BR, 'concrete']), mat='Slate')

    # ---------- fire escape on the tower ----------
    iron = dict(color='#2f3336', mat='Metal')
    for f in range(1, 4):
        y = f * FL + .9
        k.box('FireEscapeDeck', (1.8, .25, 10), (-55.1, y, -50), color='#3a3e41', mat='DiamondPlate')
        k.box('FireEscapeRail', (.18, .22, 10), (-54.3, y + 2.2, -50), **iron)
        if f > 1:
            k.box('FireEscapeStair', (1, .25, 8.2), (-54.9, y - 2.9, -50), ((1 if f % 2 else -1) * 45, 0, 0), color='rust', mat='CorrodedMetal')
    for z in (-54.9, -45.1):
        k.box('FireEscapePost', (.22, 14.6, .22), (-54.3, 14, z), **iron)
    k.box('FireEscapeLadder', (.2, 6, 1.2), (-54.9, 3.9, -52.6), color='rust', mat='CorrodedMetal')

    # ---------- corner house (x -70..-53, z -30..-16) ----------
    B = 3 * FL
    C = (-70, -53, -30, -16)
    block(C, LV[:3], B, TAN, '#d8caa6', dict(
        S=[(-66.2, 4), (-61.5, 3.4), (-56.8, 4)], E=[(-26, 4.6), (-20, 4.6)], N=[(-65.6, 4.4), (-57.4, 4.4)], W=[(-26, 4), (-20, 4)]), stone='#6e5a48')
    cornice(C, B, '#d8caa6', 1.1, [('S', (-69, -63.8, -59.2, -54))])
    door('S', -16, -61.5, 'red', 2.6, 'brick_dark')
    door('E', -53, -19.8, 'wood_dark')
    s, h = LV[2]
    panel('Curtain', 'S', -16, -57.6, 9.5, 1.6, 2.9, '#a8685e', 'Fabric', -.7)
    boards('S', -16, -56.8, 3.5, 4, 4)
    boards('W', -70, -26, 9.3, 4, 3.2, 1)
    boards('N', -30, -57.4, 9.3, 4.4, 3.2, 1)
    onwall('Shutter', 'W', -70, -20, 3.5, 4, 4.6, .2, -.5, color='metal', mat='CorrodedMetal')
    # flower boxes gone wild
    for f, p, u, y in [('S', -16, -66.2, 8.2), ('E', -53, -20, 8.2)]:
        onwall('FlowerBox', f, p, u, y, 3.8, .8, .9, .15, color='wood_dark', mat='Wood')
        onwall('FlowerBoxIvy', f, p, u, y - .1, 3.2, 1.6, .5, .75, color='ivy', mat='LeafyGrass')
    # bakery front on the courtyard side
    onwall('ShopFrame', 'E', -53, -26, 3.3, 5, 4.4, .3, -.35, color='#2f4a44', mat='Wood')
    onwall('ShopWindow', 'E', -53, -26, 3.5, 4.2, 3.2, .2, -.12, color='#6fa0a8', mat='Glass')
    k.sign('BakerySign', (.4, 1.6, 9), (-52.7, 7.2, -25), 'BAKERY', 'Right', color='#2f4a44', text_color='yellow')
    awning('E', -53, -26, 6.4, 'red', 'white')
    # roof
    rise, half = 5.6, 7.8
    ang = math.degrees(math.atan(rise / half))
    B2 = B + 1.4
    tile = dict(color='#6b3f35', mat='Slate')
    k.wedge('RoofPitch', (17.8, rise, half), (-61.5, B2 + rise / 2, -23 - half / 2), **tile)
    k.wedge('RoofPitch', (17.8, rise, half), (-61.5, B2 + rise / 2, -23 + half / 2), (0, 180, 0), **tile)
    k.box('RoofRidge', (18.2, .5, .9), (-61.5, B2 + rise + .05, -23), color='brick_dark', mat='Slate')
    for s, x in ((1, -61.5),):
        z = -23 + s * 5
        k.box('DormerWall', (3.4, 3, 3.4), (x, B2 + 2.4, z), color=TAN, mat='Brick')
        k.box('DormerWindow', (2.2, 1.9, .2), (x, B2 + 2.5, z + s * 1.72), color='window', shadow=False)
        k.box('DormerRoof', (4.2, .4, 4.4), (x, B2 + 4.1, z), (s * 10, 0, 0), color='brick_dark', mat='Slate')
    k.box('Chimney', (2, 5, 2), (-68, B2 + 5, -25), color='brick_dark', mat='Brick')

    # ---------- laundry lines across the passage (z -44..-30) ----------
    cloth = ['white', 'red', 'blue', 'yellow', '#c98f86', 'white', 'green']
    for x, y in [(-60, 11.6)]:
        k.box('LaundryLine', (.12, .12, 13.6), (x, y, -37), color='black', shadow=False)
        z = -42.2
        for i in range(3):
            w, h = R.uniform(2.2, 3.4), R.uniform(1.8, 3)
            k.box('Laundry', (.14, h, w), (x, y - h / 2, z + w / 2), (0, 0, R.uniform(-9, 9)), color=cloth[(i * 3 + int(y)) % 7], mat='Fabric')
            z += w + R.uniform(.3, .9)

    # ---------- playground (one obstacle x -35..-20, z -41..-26) ----------
    k.box('PlaySand', (15, .14, 15), (-27.5, .27, -33.5), color='#b39a66', mat='Sand', shadow=False)
    for w, d, x, z in [(15, .5, -27.5, -40.75), (15, .5, -27.5, -26.25), (.5, 14, -34.75, -33.5), (.5, 14, -20.25, -33.5)]:
        k.box('PlayBorder', (w, .8, d), (x, .5, z), color='wood', mat='Wood')
    blue = dict(color='#4a7fae', mat='Metal')
    for x in (-33.8, -26.2):
        for s in (-1, 1):
            k.cyl('SwingPost', .22, 7.4, (x, 3.6, -38 + s * 1.2), rot=(-s * 18, 0, 0), **blue)
    k.cyl('SwingBar', .25, 8.4, (-30, 7.05, -38), axis='x', **blue)
    for x, a in ((-32.6, 0), (-31, 0)):
        k.box('SwingChain', (.1, 4.8, .1), (x, 4.6, -38), (a, 0, 0), color='metal_dark', shadow=False)
    k.box('SwingSeat', (2, .25, .9), (-31.8, 2.2, -38), color='red')
    # slide
    for x in (-23.9, -21.5):
        for z in (-39.8, -37.4):
            k.box('SlidePost', (.35, 6.2, .35), (x, 3.3, z), color='yellow', mat='Metal')
    k.box('SlideDeck', (2.8, .35, 2.8), (-22.7, 4.4, -38.6), color='wood', mat='WoodPlanks')
    k.wedge('SlideRoof', (3.6, 1.3, 1.8), (-22.7, 7, -39.5), color='red')
    k.wedge('SlideRoof', (3.6, 1.3, 1.8), (-22.7, 7, -37.7), (0, 180, 0), color='red')
    k.box('SlideChute', (1.9, .25, 8.4), (-22.7, 2.6, -33.6), (28, 0, 0), color='#c9ced0', mat='Metal')
    for s in (-1, 1):
        k.box('SlideSide', (.25, .8, 8.4), (-22.7 + s * 1, 2.85, -33.6), (28, 0, 0), color='red')
    k.box('SlideLadder', (.25, 4.4, 1.8), (-24.9, 2.3, -38.6), (0, 0, -16), color='yellow', mat='Metal')
    # merry-go-round, dead tree with a tyre swing
    k.cyl('Roundabout', 2.7, .4, (-30.8, .95, -30.4), rot=(5, 0, 3), color='#4f8f86', mat='Metal')
    k.cyl('RoundaboutHub', .5, 1.6, (-30.8, 1.7, -30.4), color='yellow', mat='Metal')
    for a in (0, 90):
        k.box('RoundaboutBar', (4.8, .18, .18), (-30.8, 2.3, -30.4), (5, a, 3), color='yellow', mat='Metal')
    k.cyl('TreeTrunk', .75, 9, (-25.6, 4.5, -29), rot=(0, 0, 5), color='wood_dark', mat='Wood')
    for a, t, y, l in [(20, 40, 7.4, 6), (140, 48, 6.4, 5.4), (250, 38, 8, 5)]:
        c, s = math.cos(math.radians(t)), math.sin(math.radians(t))
        ex, ey, ez = math.cos(math.radians(a)) * c * l, s * l, -math.sin(math.radians(a)) * c * l
        k.cyl('TreeBranch', .28, l, (-25.8 + ex / 2, y + ey / 2, -29 + ez / 2), 'x', (0, a, t), color='wood_dark', mat='Wood')

    # ---------- dumpster in the inner corner ----------
    k.box('Dumpster', (3, 2.6, 4.4), (-51.4, 1.9, -53.4), color='#3f6650', mat='Metal')
    k.box('DumpsterLid', (3.3, .2, 4.6), (-51.6, 4, -53.4), (0, 0, -22), color='#2c4437', mat='Metal')
    for x, z, s in [(-52.6, -50.6, .8)]:
        k.ball('TrashBag', s, (x, s * .7 + .1, z), color='black')

    # ---------- ivy and overgrowth ----------
    for f, p, u, h in [('S', -44, -68.8, 17), ('S', -56, -42.9, 13), ('W', -70, -28.8, 16), ('N', -70, -56, 15)]:
        g = 1 if u < -60 else -1
        for d, w, q, o, c in ((0, 1.8, 1, .1, 'ivy'), (1.3, 1.7, .62, .16, '#4c6a34'), (-1.2, 1.4, .38, .13, 'ivy')):
            onwall('Ivy', f, p, u + d * g, h * q / 2, w, h * q, .4, o, 2 * g, color=c, mat='LeafyGrass')
    for x, z in [(-50, -19), (-49, -43), (-33, -48), (-66, -31.5), (-24, -63.5)]:
        s = R.uniform(.95, 1.3)
        k.ball('Bush', s, (x, .1, z), color=R.choice(['grass_dry', 'ivy', '#6f7d3e']), mat='LeafyGrass')
        if x < -40:
            k.ball('Bush', s * .7, (x + s * .9, .1, z + s * .5), color='#4c6a34', mat='LeafyGrass')
    for i in (-1, 1):
        k.box('Bench', (.65, .2, 4.6), (-38.2 + i * .38, 1.3, -34), color='wood', mat='Wood')
    for z in (-35.6, -32.4):
        k.box('BenchLeg', (1.3, 1, .4), (-38.2, .7, z), color='concrete_dark')

    # ---------- collision ----------
    k.obstacle(-48, -63, 44, 14)
    k.obstacle(-63, -50, 14, 12)
    k.obstacle(-52.75, -53.5, 6.5, 5)
    k.obstacle(-61.5, -23, 17, 14)
    k.obstacle(-27.5, -33.5, 15, 15)
