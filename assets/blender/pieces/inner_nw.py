"""inner_nw: old brick apartment blocks round a courtyard. L-shaped house with a collapsed east end, corner house, playground."""
import math, random

FL = 5           # storey height
TAN = '#a87850'  # brick of the corner house


def build(k):
    R = random.Random(41)
    N = [0]

    # wall helper: face 'N','S','W','E', wall plane p, coordinate u along the wall
    def onwall(name, face, p, u, y, w, h, t=.25, out=0, rot=0, **kw):
        s = 1 if face in 'SE' else -1
        q = p + s * (out + t / 2 - .02)
        if face in 'NS':
            return k.box(name, (w, h, t), (u, y, q), (0, 0, rot), **kw)
        return k.box(name, (t, h, w), (q, y, u), (rot, 0, 0), **kw)

    def window(face, p, u, y, w=2.2, h=2.7, lit=False):
        c = 'window_lit' if lit else 'window'
        N[0] += 1
        r = R.random()
        if lit:
            onwall('WindowLit', face, p, u, y, w, h, color=c, mat='Neon', shadow=False, light=('window_lit', 14, 1.2) if lit == 2 else None)
        elif r < .2:
            onwall('WindowBoarded', face, p, u, y, w + .3, h + .1, .3, color=R.choice(['wood', 'wood_dark', '#8a6a48']), mat='WoodPlanks')
        else:
            onwall('Window', face, p, u, y, w, h, color=c, shadow=False)
            if r < .29:
                onwall('Board', face, p, u, y + R.uniform(-.5, .5), w + .9, .6, .2, .25, R.uniform(-20, 20), color='wood', mat='Wood')

    def facade(face, p, us, floors, w=2.2, lit={}, skip=()):
        for f in range(floors):
            y = f * FL + 2.9
            for i, u in enumerate(us):
                if (f, i) not in skip:
                    window(face, p, u, y, w, lit=lit.get((f, i), False))

    # ---------- ground ----------
    k.box('Yard', (53.6, .3, 53.6), (-43, .02, -43), color='grass', mat='Grass', shadow=False)
    k.box('PathNorth', (39, .1, 5), (-36, .19, -53.2), color='concrete', mat='Pavement', shadow=False)
    k.box('PathPassage', (30, .1, 7), (-54.5, .18, -37), color='#87847b', mat='Pavement', shadow=False)
    k.box('PathDiagonal', (5, .1, 26), (-43.5, .22, -28.8), color='concrete', mat='Pavement', shadow=False)
    k.box('PathEast', (4, .1, 24), (-18.2, .24, -38.7), color='#87847b', mat='Pavement', shadow=False)
    for x, z, w, d, a in [(-46, -46, 7, 5, 20), (-48, -21, 6, 8, -15), (-27, -20.5, 9, 5, 8), (-61, -41, 6, 4, 5)]:
        k.box('DirtPatch', (w, .06, d), (x, .28, z), (0, a, 0), color='dirt', mat='Ground', shadow=False)
    k.cyl('Puddle', 2.4, .05, (-46.5, .33, -34), color='#44525a', mat='Glass', alpha=.15, shadow=False)

    # ---------- L-shaped house (x -70..-26, z -70..-56 and x -70..-56, z -56..-44) ----------
    H = 4 * FL
    k.box('HouseNorth', (28, H, 14), (-56, H / 2, -63), color='brick', mat='Brick')
    k.box('HouseWest', (14, H, 12), (-63, H / 2, -50), color='brick', mat='Brick')
    # storey bands and plinth: thin slabs that stick out of the walls
    for y, h, o, c, m in [(.7, 1.4, .3, 'brick_dark', 'Brick')] + [(f * FL + 1.3, .35, .4, 'plaster', 'Concrete') for f in (1, 2, 3)]:
        k.box('WallBand', (27.9 + o, h, 14 + 2 * o), (-56.05 - o / 2, y, -63), color=c, mat=m)
        k.box('WallBand', (14 + 2 * o, h, 12), (-63, y, -50 + o), color=c, mat=m)
    facade('S', -44, [-66.3, -59.7], 4, 3.4, lit={(2, 1): 2}, skip=[(0, 1)])
    facade('E', -56, [-50], 4, 4)
    facade('S', -56, [-53, -48.8, -44.6], 4, lit={(3, 1): 2}, skip=[(0, 1)])
    facade('W', -70, [-65.6, -57, -48.4], 4, 3.8, skip=[(0, 1)])
    facade('N', -70, [-65.3, -56, -46.7], 4, 3.8, lit={(1, 2): 1})
    # entrances
    for f, p, u in [('S', -44, -60.5), ('S', -56, -48.8), ('W', -70, -57)]:
        onwall('Door', f, p, u, 2.1, 2.6, 4.2, .3, color='#3f5a52', mat='Wood')
    k.box('PorchRoof', (5, .4, 2.4), (-60.5, 4.7, -42.9), (4, 0, 0), color='rust', mat='CorrodedMetal')
    k.box('PorchRoof', (5, .4, 2.4), (-48.8, 4.7, -54.9), (4, 0, -5), color='rust', mat='CorrodedMetal')
    k.box('Step', (4.4, .5, 1.6), (-48.8, .4, -55.1), color='concrete')

    # roof surface and parapets
    k.box('RoofNorth', (27, .3, 13), (-55.6, H + .05, -63), color='roof', mat='Slate')
    k.box('RoofWest', (13, .3, 12.4), (-63, H + .02, -50.4), color='#57524c', mat='Slate')
    par = dict(color='#a59a86', mat='Concrete')
    for w, d, x, z in [(26, 1, -57, -69.7), (1, 24.4, -69.7, -57), (14.6, 1, -63, -44.3), (1, 10.4, -56.3, -50), (10, 1, -50.8, -56.3)]:
        k.box('Parapet', (w, 1.3, d), (x, H + .55, z), **par)
    k.box('ParapetLoose', (3.4, .9, .9), (-43.8, H + .55, -57), (0, 28, 9), **par)
    # stair house
    k.box('StairHouse', (6, 3.4, 5), (-65.5, H + 1.8, -65.6), color='brick_dark', mat='Brick')
    k.box('StairHouseRoof', (6.8, .4, 5.8), (-65.5, H + 3.7, -65.6), color='metal_dark', mat='Metal')
    k.box('StairDoor', (1.9, 2.7, .3), (-65.5, H + 1.5, -63), color='red', mat='Metal')
    # water tank
    tx, tz = -57.5, -64.6
    k.box('TankStand', (3.6, 1.8, 3.6), (tx, H + .9, tz), color='metal_dark', mat='Metal')
    k.cyl('WaterTank', 2.8, 3, (tx, H + 3.1, tz), color='#7d5636', mat='WoodPlanks')
    for y in (2.2, 4):
        k.cyl('TankHoop', 2.9, .22, (tx, H + y, tz), color='metal_dark', mat='Metal')
    k.cyl('TankLid', 3.1, .35, (tx, H + 4.75, tz), color='rust', mat='CorrodedMetal')
    k.cyl('TankLid', 1.8, .4, (tx, H + 5.1, tz), color='rust', mat='CorrodedMetal')
    # AC units, vents, skylight, antenna, tarp
    for x, z, a in [(-50.5, -66.8, 0), (-50.5, -63.2, 0), (-66.5, -47.2, 90)]:
        k.box('ACUnit', (3, 1.7, 2.4), (x, H + 1, z), (0, a, 0), color='metal', mat='Metal')
        k.cyl('ACFan', .85, .15, (x, H + 1.92, z), color='black', shadow=False)
    k.box('Duct', (.9, .9, 7), (-62.2, H + .7, -52.8), color='#8f9396', mat='Metal')
    k.box('SkylightFrame', (4.6, .8, 3.6), (-59.3, H + .5, -48), color='white', mat='Metal')
    k.box('Skylight', (4, .15, 3), (-59.3, H + .95, -48), color='#6fa0a8', mat='Glass', alpha=.1)
    k.box('SkylightHole', (1.6, .1, 1.3), (-58.7, H + 1.06, -48.4), (0, 25, 0), color='black', shadow=False)
    k.box('Tarp', (5.6, .12, 4), (-51.6, H + .32, -58.8), (0, 12, 0), color='blue', mat='Fabric')
    k.box('RoofPatch', (4, .1, 3), (-45.2, H + .26, -66), (0, -8, 0), color='#6a625a', mat='Slate', shadow=False)
    k.box('AntennaMast', (.2, 5, .2), (-60.8, H + 2.6, -58.6), (0, 0, 8), color='metal_dark', mat='Metal')
    for y, w in ((3.4, 3), (4.4, 2)):
        k.box('AntennaBar', (w, .14, .14), (-61 - y * .05, H + y, -58.6), (0, 20, 8), color='metal_dark', mat='Metal')
    # chimneys
    for x, z in [(-68, -53), (-46.6, -68)]:
        k.box('Chimney', (1.8, 3.2, 1.8), (x, H + 1.6, z), color='brick_dark', mat='Brick')
        k.box('ChimneyCap', (2.3, .4, 2.3), (x, H + 3.3, z), color='concrete_dark', mat='Concrete')

    # ---------- collapsed east end (x -42..-26) ----------
    k.box('RuinFloor0', (16, .4, 14), (-34, .2, -63), color='concrete_dark', mat='Concrete')
    papers = ['#a8685e', '#5f8088', '#b89a52', '#7f8f66']
    for f in range(4):  # wallpaper of the opened rooms
        for z, w, c in [(-66.2, 6.2, papers[f]), (-59.6, 6, papers[(f + 2) % 4])]:
            onwall('RoomWall', 'E', -42, z, f * FL + 2.6, w, 4.3, .2, color=c, shadow=False)
    ends = [-30.5, -34, -37.4]  # east edge of floors 1..3
    for f, e in enumerate(ends):
        y = (f + 1) * FL
        k.box('RuinFloor', (e + 42, .6, 13.6), ((e - 42) / 2, y, -63), color='#a39c8e', mat='Concrete')
        k.box('RuinFloorBoards', (e + 42 - 1.2, .15, 6), ((e - 42) / 2 - .6, y + .36, -66), color=['#8f6a44', '#7a5a3a', '#94744e'][f], mat='WoodPlanks', shadow=False)
        for i in range(3):  # broken edge
            z = -67.6 + i * 4.4 + R.uniform(-.4, .4)
            w = R.uniform(1, 2.6)
            k.box('BrokenEdge', (w, .5, R.uniform(2, 3.4)), (e + w / 2 - .5, y - .04, z), (0, R.uniform(-25, 25), 0), color='concrete', mat='Concrete')
        # wall between the rooms
        k.box('RoomDivider', (e + 42 - 2, 4.2, .4), (-42 + (e + 42 - 2) / 2, y - 2.4, -62.9), color='plaster', mat='Concrete')
    k.box('RoofRemnant', (3.6, .5, 8), (-40.3, H - .1, -65.8), (0, 0, -7), color='roof', mat='Slate')
    k.box('RoofRemnant', (2.2, .5, 4), (-41, H - .1, -59.4), (0, 10, -12), color='roof', mat='Slate')
    # back wall, stepped
    for x0, x1, h in [(-42, -37.6, 18.4), (-37.6, -34, 14), (-34, -30, 9.4), (-30, -26, 5.6)]:
        k.box('RuinBackWall', (x1 - x0, h, .8), ((x0 + x1) / 2, h / 2, -69.55), color='brick', mat='Brick')
    for x, f in [(-39.8, 0), (-39.8, 1), (-39.8, 2), (-35.8, 0), (-35.8, 1), (-32, 0)]:
        k.box('RuinWindow', (2, 2.6, 1.1), (x, f * FL + 2.9, -69.4), color='window', shadow=False)
    k.box('RuinSideWall', (.8, 6.4, 5), (-26.45, 3.2, -67.1), color='brick', mat='Brick')
    k.box('RuinSideWall', (.8, 3, 4), (-26.45, 1.5, -62.7), color='brick', mat='Brick')
    k.box('RuinFrontWall', (5, 7.6, .8), (-39.5, 3.8, -56.45), color='brick', mat='Brick')
    k.box('RuinFrontWall', (3, 4, .8), (-35.5, 2, -56.45), color='brick', mat='Brick')
    k.box('RuinFrontWall', (2.4, 12.6, .8), (-40.8, 6.3, -56.4), color='brick', mat='Brick')
    # furniture left in the rooms
    k.box('BedFrame', (3.6, .8, 2.4), (-39.6, 15.9, -66.6), color='wood_dark', mat='Wood')
    k.box('Mattress', (3.4, .5, 2.2), (-39.6, 16.5, -66.6), color='white', mat='Fabric')
    k.box('Blanket', (1.9, .56, 2.3), (-38.8, 16.52, -66.6), color='red', mat='Fabric')
    k.box('Bathtub', (3.4, 1.3, 1.8), (-38, 11, -59.4), (0, 8, 0), color='white')
    k.box('BathtubInside', (2.8, .1, 1.2), (-38, 11.67, -59.4), (0, 8, 0), color='#7f8b86', shadow=False)
    k.box('SofaSeat', (3.8, 1, 1.8), (-36.4, 5.9, -66.8), color='green', mat='Fabric')
    k.box('SofaBack', (3.8, 1.9, .6), (-36.4, 6.3, -67.8), color='green', mat='Fabric')
    k.box('Fridge', (1.5, 3, 1.5), (-40.6, 6.9, -60.6), color='#c8d0c8')
    k.box('Rug', (3, .08, 2.6), (-37.4, 10.5, -66), (0, 12, 0), color='orange', mat='Fabric', shadow=False)
    # fallen slabs and rubble (inside the obstacle)
    k.box('FallenSlab', (9, .7, 5.4), (-30.6, 2.7, -60.2), (0, -12, -30), color='#a39c8e', mat='Concrete')
    k.box('FallenSlab', (6, .6, 4.4), (-30.4, 2.3, -65.6), (14, 20, -24), color='roof', mat='Slate')
    k.box('FallenWall', (4.6, .8, 4), (-34.8, 1.6, -58.8), (18, 30, 8), color='brick', mat='Brick')
    for i in range(11):
        s = R.uniform(1.2, 2.6)
        x, z = R.uniform(-34.5, -27.6), R.uniform(-67.5, -57.6)
        k.box('Rubble', (s, s * .7, s * 1.1), (x, .5 + s * .2 + max(0, 1 - abs(x + 31) / 4) * .7, z), (R.uniform(-25, 25), R.uniform(0, 90), R.uniform(-25, 25)),
              color=R.choice(['brick', 'brick', 'brick_dark', 'concrete', 'plaster']), mat='Slate')
    for i in range(6):  # low debris spilled into the yard
        s = R.uniform(.6, 1.2)
        k.box('Debris', (s, .5, s * .8), (R.uniform(-37, -23.5) if i < 4 else -24.5, .35, R.uniform(-55, -52) if i < 4 else R.uniform(-68, -57)), (0, R.uniform(0, 90), R.uniform(-10, 10)),
              color=R.choice(['brick', 'brick_dark', 'concrete']), mat='Slate')

    # ---------- fire escapes ----------
    iron = dict(color='#2f3336', mat='Metal')
    for f in (1, 2, 3):
        y = f * FL + .4
        # east face of the west wing
        k.box('FireEscapeDeck', (2.4, .25, 9), (-54.7, y, -50.4), color='#3a3e41', mat='DiamondPlate')
        k.box('FireEscapeRail', (.18, .22, 9), (-53.5, y + 2.2, -50.4), **iron)
        k.box('FireEscapePost', (.2, 2.2, .2), (-53.5, y + 1.1, -46), **iron)
        if f > 1:
            s = 1 if f == 2 else -1
            k.box('FireEscapeStair', (1.1, .25, 7.4), (-54.4, y - 2.5, -50.4), (s * 42, 0, 0), color='rust', mat='CorrodedMetal')
    k.box('FireEscapeLadder', (.2, 5, 1.2), (-53.6, 3.4, -47), color='rust', mat='CorrodedMetal')

    # ---------- corner house (x -70..-53, z -30..-16), pitched roof ----------
    B = 3 * FL
    k.box('CornerHouse', (17, B, 14), (-61.5, B / 2, -23), color=TAN, mat='Brick')
    for f in (1, 2):
        k.box('WallBand', (17.8, .35, 14.8), (-61.5, f * FL + 1.3, -23), color='#d2c4a0', mat='Concrete')
    facade('S', -16, [-67, -61.5, -56], 3, lit={(1, 0): 1}, skip=[(0, 1)])
    facade('E', -53, [-26.4, -20.4], 3, 3, skip=[(0, 0), (0, 1)])
    facade('N', -30, [-65.8, -57.2], 3, 3.6)
    facade('W', -70, [-23], 3, 5)
    onwall('Door', 'S', -16, -61.5, 2.1, 2.6, 4.2, .3, color='red', mat='Wood')
    # bakery front on the courtyard side
    onwall('ShopWindow', 'E', -53, -24.6, 2.4, 7.4, 3, .3, color='window', mat='Glass')
    onwall('ShopBoard', 'E', -53, -25.6, 2.3, 4, .7, .2, .3, 16, color='wood', mat='Wood')
    onwall('ShopDoor', 'E', -53, -18.6, 2.1, 2.4, 4.2, .3, color='wood_dark', mat='Wood')
    k.sign('BakerySign', (.4, 1.7, 9), (-52.8, 6.3, -23), 'BAKERY', 'Right', color='#2f4a44', text_color='yellow')
    for i in range(5):
        k.box('Awning', (2.5, .25, 1.8), (-51.85, 5.0 - (.25 if i == 3 else 0), -28 + i * 1.8), (0, 0, -24), color='red' if i % 2 else 'white', mat='Fabric')
    # roof
    rise, half = 5.2, 7.7
    ang = math.degrees(math.atan(rise / half))
    tile = dict(color='#6b3f35', mat='Slate')
    k.wedge('RoofPitch', (18.2, rise, half), (-61.5, B + rise / 2, -23 - half / 2), **tile)
    k.wedge('RoofPitch', (18.2, rise, half), (-61.5, B + rise / 2, -23 + half / 2), (0, 180, 0), **tile)
    k.box('RoofRidge', (18.4, .5, .9), (-61.5, B + rise + .05, -23), color='brick_dark', mat='Slate')

    def slope(name, size, x, t, up=.06, yaw=0, south=True, **kw):
        """Flat thing on the pitched roof, t = 0 ridge .. 1 eaves."""
        s = 1 if south else -1
        k.box(name, size, (x, B + rise * (1 - t) + up, -23 + s * half * t), (s * ang, yaw, 0), **kw)
    slope('RoofHole', (5.4, .24, 4.6), -57.2, .5, color='black', shadow=False)
    for x in (-58.4, -56):
        slope('Rafter', (.4, .3, 5), x, .5, .2, color='wood', mat='Wood')
    slope('RoofPlank', (5.4, .2, .7), -57.4, .62, .4, color='#8a6a48', mat='Wood')
    slope('RoofTarp', (5, .24, 5.2), -66, .55, .1, color='yellow', mat='Fabric')
    slope('RoofIvy', (6, .34, 4), -66.4, .78, .08, south=False, color='ivy', mat='LeafyGrass')
    k.box('Chimney', (2, 4.4, 2), (-62.4, B + 5, -25.6), color='brick_dark', mat='Brick')
    k.box('ChimneyCap', (2.5, .4, 2.5), (-62.4, B + 7.3, -25.6), color='concrete_dark', mat='Concrete')
    k.box('DormerWall', (3.2, 2.6, 3), (-61.6, B + 2.7, -18.6), color=TAN, mat='Brick')
    k.box('DormerRoof', (3.9, .4, 4), (-61.6, B + 4.1, -18.6), (8, 0, 0), color='brick_dark', mat='Slate')
    onwall('DormerWindow', 'S', -17.1, -61.6, B + 2.6, 1.9, 1.7, color='window', shadow=False)

    # ---------- laundry lines across the passage (z -44..-30) ----------
    cloth = ['white', 'red', 'blue', 'yellow', '#c98f86', 'white', 'green']
    for x, y in [(-67.2, 13.4), (-58, 9.2), (-56.6, 14.2)]:
        k.box('LaundryLine', (.12, .12, 13.6), (x, y, -37), color='black', shadow=False)
        z = -42.2
        for i in range(3):
            w, h = R.uniform(2.2, 3.4), R.uniform(1.6, 3)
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
    for x, a in ((-32.6, 0), (-31, 0), (-28.4, 14)):
        k.box('SwingChain', (.1, 4.8, .1), (x, 4.6, -38), (a, 0, 0), color='metal_dark', shadow=False)
    k.box('SwingSeat', (2, .25, .9), (-31.8, 2.2, -38), color='red')
    k.box('SwingSeatBroken', (2, .25, .9), (-28.2, 1.5, -37.4), (0, 0, 62), color='red')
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
    # merry-go-round, spring horse, dead tree
    k.cyl('Roundabout', 2.7, .4, (-30.8, .95, -30.4), rot=(5, 0, 3), color='#4f8f86', mat='Metal')
    k.cyl('RoundaboutHub', .5, 1.6, (-30.8, 1.7, -30.4), color='yellow', mat='Metal')
    for a in (0, 90):
        k.box('RoundaboutBar', (4.8, .18, .18), (-30.8, 2.3, -30.4), (5, a, 3), color='yellow', mat='Metal')
    k.cyl('TreeTrunk', .6, 8, (-25.6, 4, -29), rot=(0, 0, 5), color='wood_dark', mat='Wood')
    for a, t, y, l in [(20, 40, 7, 5), (140, 48, 6, 4.4), (250, 38, 7.6, 4)]:
        c, s = math.cos(math.radians(t)), math.sin(math.radians(t))
        k.box('TreeBranch', (l, .4, .4), (-25.9 + math.cos(math.radians(a)) * c * l / 2, y + s * l / 2, -29 - math.sin(math.radians(a)) * c * l / 2), (0, a, t), color='wood_dark', mat='Wood')

    # ---------- dumpsters in the inner corner ----------
    k.box('Dumpster', (3.4, 2.8, 4.2), (-53.7, 1.6, -53.4), color='#3f6650', mat='Metal')
    k.box('DumpsterLid', (3.6, .25, 4.4), (-54, 3.3, -53.4), (0, 0, 14), color='#2c4437', mat='Metal')
    for x, z, s in [(-50.8, -54.3, 1.8), (-50.6, -52.4, 1.4)]:
        k.box('TrashBag', (s, s * .8, s), (x, s * .4 + .1, z), (8, 30, 6), color='black')

    # ---------- ivy and overgrowth ----------
    for f, p, u, y, w, h in [('S', -44, -68, 8, 3.4, 16), ('S', -44, -65.8, 4, 2, 8), ('E', -56, -45.2, 13, 2, 14), ('S', -56, -43.2, 6, 1.8, 12), ('E', -53, -17.2, 10.4, 2.2, 8)]:
        onwall('Ivy', f, p, u, y, w, h, .5, color='ivy', mat='LeafyGrass')
    k.box('IvyRoof', (4.6, .5, 3), (-67.4, H + 1.1, -45), (0, 6, 0), color='ivy', mat='LeafyGrass')
    k.box('IvyRoof', (2.4, .4, 5), (-69, H + 1.15, -48), color='#4c6a34', mat='LeafyGrass')
    spots = [(-50, -19), (-37, -21), (-31, -18.5), (-49, -43), (-18, -50), (-24, -48.5), (-33, -48), (-52, -46), (-66, -31.5), (-23, -66)]
    for x, z in spots:
        s = R.uniform(1.4, 2.8)
        k.box('Bush', (s, R.uniform(.6, 1.1), s * .8), (x, .5, z), (0, R.uniform(0, 90), 0), color=R.choice(['grass_dry', 'ivy', '#6f7d3e']), mat='LeafyGrass')
    k.box('OldMattress', (3, .6, 4.6), (-39.8, .5, -22), (0, 24, 0), color='#b8b0a0', mat='Fabric')
    k.box('Bench', (4.4, .3, 1.3), (-38.2, 1.2, -34), (0, 90, 0), color='wood', mat='Wood')
    k.box('BenchLeg', (.8, .9, 3.2), (-38.2, .65, -34), color='concrete_dark')

    # ---------- collision ----------
    k.obstacle(-48, -63, 44, 14)
    k.obstacle(-63, -50, 14, 12)
    k.obstacle(-52.75, -53.5, 6.5, 5)
    k.obstacle(-61.5, -23, 17, 14)
    k.obstacle(-27.5, -33.5, 15, 15)
