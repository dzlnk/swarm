"""Lobby terrain: checker grass, paths, tiered cliffs, waterfall corner, treasure cave corner, mines, sky."""
import random
from lobbystyle import *

WATER, WATER_B, FOAM = '#3cb4f2', '#2a9ae0', '#eafaff'
DARK, DARK_B = '#3a2a2c', '#2a1e24'
S = dict(shadow=False)


def build(k):
    r = random.Random(77)
    B = lambda n, s, p, c, **q: k.box(n, s, p, color=c, **{**P, **q})

    # ---- small things -------------------------------------------------------------------------
    def bush(x, z, y=0, s=1.0):
        c = r.choice((('#46b52c', '#62d63c'), ('#2fa04a', '#49c060')))
        B('Bush', (4 * s, 2.4 * s, 3.4 * s), (x, y + 1.2 * s, z), c[0])
        B('Bush', (2.6 * s, 1.6 * s, 2.4 * s), (x + .5 * s, y + 3 * s, z - .2 * s), c[1], **S)
        B('Bush', (2 * s, 1.6 * s, 2 * s), (x - 1.9 * s, y + .8 * s, z + 1 * s), c[1], **S)

    def rock(x, z, y=0, s=1.0, yaw=0):
        B('Rock', (3.4 * s, 2.4 * s, 2.8 * s), (x, y + 1.2 * s, z), '#a49a98', rot=(0, yaw, 0), collide=True)
        B('Rock', (2 * s, 1.4 * s, 2.2 * s), (x + 1.5 * s, y + .7 * s, z + 1.1 * s), '#8b8286', rot=(0, yaw + 20, 0))

    def flower(x, z, y=0, c=PINK, h=1.4):
        B('Stem', (.25, h, .25), (x, y + h / 2, z), '#2f9a2c', tex=None, **S)
        B('Petals', (1.1, .35, 1.1), (x, y + h, z), c, tex=None, **S)
        B('Bud', (.45, .3, .45), (x, y + h + .25, z), GOLD, tex=None, **S)

    def tuft(x, z, y=0):
        for dx, dz, h, a in ((0, 0, 1.3, 8), (.45, .25, .9, -14)):
            B('Tuft', (.35, h, .35), (x + dx, y + h / 2 - .05, z + dz), GRASS_EDGE, rot=(a, 0, a), tex=None, **S)

    def shroom(x, z, y=0, s=1.0, c=RED):
        B('ShroomStem', (1 * s, 1.8 * s, 1 * s), (x, y + .9 * s, z), WHITE, tex=None)
        B('ShroomCap', (3 * s, 1 * s, 3 * s), (x, y + 2.1 * s, z), c)
        B('ShroomCap', (2 * s, .7 * s, 2 * s), (x, y + 2.9 * s, z), c, **S)
        B('ShroomDot', (.8 * s, .3 * s, .8 * s), (x + .9 * s, y + 2.6 * s, z + .8 * s), WHITE, tex=None, **S)

    def crystal(x, z, y, s, c, tilt=12):
        B('Crystal', (1.2 * s, 4 * s, 1.2 * s), (x, y + 1.8 * s, z), c, rot=(tilt, 20, tilt), tex=None, alpha=.1)
        B('Crystal', (.9 * s, 2.4 * s, .9 * s), (x + 1.1 * s, y + 1.1 * s, z + .4 * s), WHITE, rot=(-6, 40, -24), tex=None, alpha=.1, **S)

    def far_tree(x, z, y, s=1.0, kind='round'):
        """Cheap tree for the high terraces."""
        B('Trunk', (2 * s, 5 * s, 2 * s), (x, y + 2.5 * s, z), WOOD_DARK)
        if kind == 'pine':
            for i, (w, yy) in enumerate(((9, 3), (7, 5.6), (4.8, 8.2), (2.4, 10.6))):
                B('Leaves', (w * s, 2.7 * s, w * s), (x, y + (yy + 1.3) * s, z), ('#1f9a5c', '#28b06a')[i % 2])
        else:
            a, b = {'round': ('#6bdc3f', '#52c230'), 'pink': ('#ff8fc8', '#f26fb2'), 'gold': ('#ffc23d', '#f0a62a')}[kind]
            for w, h, yy, dx, c in ((8.6, 3, 5, 0, b), (10, 2.8, 7.6, .4, a), (7, 2.4, 10.1, -.4, b), (3.6, 1.6, 12, 0, a)):
                B('Leaves', (w * s, h * s, w * s), (x + dx * s, y + (yy + .5) * s, z), c)

    # ---- ground -------------------------------------------------------------------------------
    for i in range(11):
        for j in range(11):
            B('Grass', (16, 2, 16), (-80 + 16 * i, -1, 520 + 16 * j), (GRASS_A, GRASS_B)[(i + j) % 2], collide=True, **S)
    for s in (-1, 1):  # rim under the cliffs
        B('Grass', (8, 2, 192), (s * 92, -1, 600), GRASS_B, collide=True, **S)
        B('Grass', (176, 2, 8), (0, -1, 600 + s * 92), GRASS_B, collide=True, **S)

    def path(ax, c, w, a0, a1, step=7):
        """Two tiles wide checker path with a stepped dark edge. ax: direction it runs in."""
        n = max(1, round((a1 - a0) / step)); L = (a1 - a0) / n
        for i in range(n):
            a = a0 + L * (i + .5)
            for s in (-1, 1):
                size, pos = (L, .3, w / 2), (a, -.05, c + s * w / 4)
                wd = (1.1, 1.9)[(i + (s > 0)) % 2]
                es, ep = (L, .24, wd), (a, -.05, c + s * (w / 2 + wd / 2))
                if ax == 'z': size, pos, es, ep = size[::-1], pos[::-1], es[::-1], ep[::-1]
                B('Path', size, pos, (PATH_A, PATH_B)[(i + (s > 0)) % 2], collide=True, **S)
                B('PathEdge', es, ep, PATH_EDGE, **S)
    path('z', 0, 14, 552, 582.5, 8); path('z', 0, 14, 617.5, 652, 8.6)
    path('x', 600, 14, -89, -17.5, 10.5); path('x', 600, 14, 17.5, 89, 10.5)

    # ---- cliffs -------------------------------------------------------------------------------
    def high(ax, a0, a1, front, back, y0, y1, seed, step=22):
        """Cheaper cliff for the upper tiers: body, grass, one hanging tuft, sometimes a ledge."""
        q = random.Random(seed); d = 1 if back > front else -1; n = max(1, round((a1 - a0) / step)); w = (a1 - a0) / n
        def put(nm, a, w_, f, b, lo, hi, c, **kw):
            s, m = abs(b - f), (f + b) / 2
            B(nm, (w_, hi - lo, s) if ax == 'x' else (s, hi - lo, w_), (a, (lo + hi) / 2, m) if ax == 'x' else (m, (lo + hi) / 2, a), c, **kw)
        for i in range(n):
            a = a0 + w * (i + .5); f = front + d * (q.choice((0, 1, 2)) + .02 * (i % 2)); top = y1 + q.choice((0, 0, 2, -2)) + .02 * (i % 2)
            put('Cliff', a, w, f, back, y0, top - 2.4, q.choice((DIRT_A, DIRT_B, DIRT_A)))
            put('CliffGrass', a, w, f - d * .8, back, top - 2.4, top, (GRASS_A, GRASS_B)[i % 2])
            t = q.choice((-1, 1)); h = q.choice((2, 3, 5))
            put('Drip', a + t * w / 4, w / 2, f - d * .78, f + d, top - 2.4 - h, top - 2.3, (GRASS_B, GRASS_A)[i % 2], **S)
            if q.random() < .7:
                yy = q.uniform(y0 + 3, top - 9); put('Patch', a - t * w / 4, w / 2.4, f - d * .5, f + d, yy, yy + q.uniform(3, 5), DIRT_C, **S)

    for i, (a, b, y) in enumerate(((-110, -62, 15), (-62, -20, 14), (-20, 20, 16), (20, 62, 14), (62, 110, 15))):
        cliff(k, 'x', a, b, 508, 490, 0, y, 10 + i, step=16)
    for i, (a, b, y) in enumerate(((-110, -40, 14), (-40, 30, 16), (30, 110, 14))):
        cliff(k, 'x', a, b, 691, 710, 0, y, 20 + i, step=18)
    for sx in (-1, 1):
        for i, (a, b, y) in enumerate(((508, 550, 15), (550, 591, 13.6), (609, 650, 16), (650, 691, 14.4))):
            cliff(k, 'z', a, b, sx * 90, sx * 110, 0, y, 30 + i + 5 * sx, step=14)
        high('z', 499, 701, sx * 100, sx * 110, 13, 31, 50 + sx)
    high('x', -110, 110, 499, 490, 13, 32, 60)
    high('x', -110, 110, 701, 710, 13, 29, 61)
    for a, b, y, s in ((-110, -80, 46, 1), (-36, 36, 44, 2), (80, 110, 43, 3)):
        high('x', a, b, 495, 490, 28, y, 70 + s, step=18)

    # ---- waterfall corner (north west) ----------------------------------------------------------
    def fall(x0, n, z, y0, y1):
        for i in range(n):
            q = (0, .35, .12)[i % 3]; x = x0 + 2 * i + 1
            B('Water', (2, y1 - y0 + q, .9), (x, (y0 + y1 + q) / 2, z + q), (WATER, WATER_B, '#63c9f8')[i % 3], tex=None, **S)
            for m in range(1 + i % 2):
                h = r.uniform(1.5, 3.5); B('Foam', (.5, h, .3), (x + r.uniform(-.5, .5), r.uniform(y0 + 3, y1 - 2), z + q + .5 + .06 * m), FOAM, tex=None, **S)
    fall(-80, 6, 501.2, 14.6, 32.6)
    B('Water', (12, .5, 9), (-74, 15.3, 505), WATER, tex=None, **S)
    fall(-80, 6, 509.6, 0, 15.5)
    for x, y, z, w, h in ((-81.6, 7, 509, 3, 14), (-66.4, 7.6, 509, 3, 15.2), (-81.4, 16, 504, 2.6, 3), (-66.6, 16, 504.5, 2.6, 3.4), (-81.5, 25, 500.5, 3, 18), (-66.5, 24, 500.5, 3, 16)):
        B('FallRock', (w, h, 3.4), (x, y, z), '#a49a98', collide=True)
        B('FallRock', (w + .8, 1.6, 4.2), (x, y + h / 2 - 1.5, z), '#8b8286')
    for i, (x, w) in enumerate(((-78.5, 3.4), (-75, 4), (-71.5, 3.4), (-69, 2))):
        B('Foam', (w, 1 + .4 * (i % 2), 2.2), (x, .6, 511 + .5 * (i % 2)), FOAM, tex=None, fx='sparkle' if i == 1 else None, **S)

    rows = [(2, 4), (1, 5), (1, 5), (1, 5), (2, 4), (2, 3), (2, 3), (2, 3), (-.5, 3), (-.5, 2)]
    z0, x0 = 510, -88
    water = lambda i, j: 0 <= j < len(rows) and rows[j][0] <= i <= rows[j][1]
    for j, (a, b) in enumerate(rows):
        B('Water', ((b - a + 1) * 4, .3, 4), (x0 + 2 * (a + b + 1), .13, z0 + 4 * j + 2), (WATER, '#46bcf6')[j % 2], tex=None, **S)
        for e, s in ((a, -1), (b + 1, 1)):
            if e < 0: continue
            h = r.choice((.8, 1.1, 1.5)) + .04 * (j % 2) + .01 * s
            B('Shore', (1.7 + .08 * (j % 2), h, 4.3), (x0 + 4 * e + .4 * s, h / 2 - .1, z0 + 4 * j + 2), r.choice((STONE_B, STONE_A, '#a49a98')), collide=True)
    for j in range(len(rows) + 1):
        for i in range(0, 6):
            u, v = water(i, j - 1), water(i, j)
            if u != v and j > 0:
                h = r.choice((.7, 1, 1.3)) + .03 * (i % 2) + .015
                B('Shore', (4.2, h, 1.6 + .08 * (i % 2)), (x0 + 4 * i + 2, h / 2 - .1, z0 + 4 * j + (.4 if u else -.4)), r.choice((STONE_B, STONE_A, '#a49a98')), collide=True)
    for x, z, s in ((-81.5, 521, 2.4), (-68, 519, 2.8), (-73, 526, 2)):
        B('Lily', (s, .2, s), (x, .42, z), '#36b04a', rot=(0, 20, 0), tex=None, **S)
    B('LilyBloom', (1, .7, 1), (-68, .8, 519), PINK, tex=None, **S)
    # culvert where the stream leaves
    B('Culvert', (1, 4, 7.6), (-89.4, 2, 546), DARK_B, tex=None)
    for z in (541.4, 550.6): B('CulvertPost', (2.4, 5, 1.8), (-89, 2.5, z), STONE_B, collide=True)
    B('CulvertTop', (2.8, 1.8, 11.6), (-89, 5.4, 546), STONE_A, collide=True)
    # bridge over the stream
    for i in range(7):
        y = (.5, 1, 1.4, 1.55, 1.4, 1, .5)[i]
        B('BridgePlank', (2, .6, 6), (-82 + 2 * i, y, 534), (WOOD, WOOD_LIGHT)[i % 2], collide=True)
    for s in (-1, 1):
        for x, y in ((-82.6, 0), (-76, 1), (-69.4, 0)):
            B('BridgePost', (1.1, 4, 1.1), (x, y + 2, 534 + s * 3.2), WOOD_DARK)
            B('BridgeCap', (1.5, .5, 1.5), (x, y + 4.2, 534 + s * 3.2), WOOD_LIGHT, **S)
        for x, t in ((-79.3, 8.6), (-72.7, -8.6)):
            B('BridgeRail', (6.6, .7, .6), (x, 3.6, 534 + s * 3.2), WOOD, rot=(0, 0, t))
    for x, z in ((-64, 536), (-66.8, 534.4), (-85.6, 533)): B('StepStone', (2.4, .4, 2.4), (x, .1, z), STONE_A, rot=(0, r.randint(-20, 20), 0), collide=True)
    tree(k, -85.6, 527, s=.72, kind='pink', seed=3)
    shroom(-86.5, 537.5, s=1.1); shroom(-84, 538.6, s=.6, c=ORANGE)
    bush(-81, 553); rock(-64.8, 512.5, s=1.1); bush(-85.5, 513, s=1.1); rock(-74, 551.5, s=.8, yaw=30)

    # ---- treasure cave (north east) -------------------------------------------------------------
    for x, w, h, d in ((67, 5.9, 11.2, 18), (86.5, 6.9, 11.2, 17)):
        B('CaveWall', (w, h, d), (x, h / 2, 508 + d / 2), DIRT_A, collide=True)
    B('CaveWall', (4, 5, 6), (65, 2.5, 526.5), DIRT_C, collide=True); B('CaveGrass', (4.6, 1.2, 6.6), (65, 5.5, 526.5), GRASS_A)
    B('CaveRoof', (26, 5, 18.4), (77, 13.5, 517), DIRT_B, collide=True)
    B('CaveGrass', (26.8, 2, 19.2), (77, 17, 517.2), GRASS_B, collide=True)
    B('CaveTop', (18, 5, 12), (80, 20.4, 513), DIRT_A); B('CaveGrass', (18.8, 1.8, 12.8), (80, 23.6, 513.2), GRASS_A)
    for x, h, w in ((66, 3, 4), (71, 1.6, 4), (76, 2.6, 3), (83, 1.8, 5), (88, 3.6, 3)):
        B('Drip', (w, h, 1), (x, 16 - h / 2 + .1, 526.4), GRASS_A if w == 4 else GRASS_B, **S)
    for x, y, w, h in ((71.2, 9.6, 2.6, 3), (70.8, 6, 1.8, 4.4), (82.2, 9.8, 2.4, 2.6), (82.6, 6.6, 1.6, 4), (77, 10.6, 9.4, 1.4)):
        B('CaveArch', (w, h, 2.2 + h * .06 + (w > 5) * .5), (x, y, 525.6), STONE_EDGE)
    B('CaveBack', (13.4, 11, .6), (76.6, 5.5, 511.2), DARK_B, tex=None); B('CaveFloor', (13, .3, 17), (76.6, .02, 518), PATH_B, collide=True)
    for x in (70.2, 82.8): B('CaveSide', (.4, 11, 13), (x, 5.5, 517.8), DARK, tex=None)
    with k.group('CaveChest'):
        B('ChestPlinth', (8, .8, 6), (76.6, .5, 515), STONE_EDGE, collide=True)
        B('ChestBase', (5.4, 2.4, 3.4), (76.6, 2.1, 515), WOOD, collide=True)
        for x in (-2.8, 0, 2.8): B('ChestBand', (.7, 2.7, 3.8), (76.6 + x, 2.15, 515), GOLD_DARK, tex=None)
        B('ChestGold', (4.8, .7, 2.8), (76.6, 3.5, 515), GOLD, mat='Neon', tex=None, light=('#ffc84a', 22, 2), fx='sparkle', **S)
        B('ChestLid', (5.4, 1.6, 3.4), (76.6, 4.9, 513), WOOD, rot=(-55, 0, 0))
        for x in (-2.8, 2.8): B('ChestBand', (.7, 1.9, 3.8), (76.6 + x, 4.9, 513), GOLD_DARK, rot=(-55, 0, 0), tex=None)
        for i in range(8): B('Coin', (1, .3, 1), (76.6 + r.uniform(-4.4, 4.4), 1.05 if i % 2 else .3, r.uniform(517, 517.8) if i % 2 else r.uniform(518.8, 521)), GOLD, rot=(0, r.randint(0, 80), 0), tex=None, **S)
    crystal(72, 520.5, 0, 1, PURPLE); crystal(81, 519, 0, 1.1, TEAL, -10); crystal(69, 529.5, 0, .8, TEAL)
    for x in (69.2, 84.6):
        B('Torch', (.8, 3.4, .8), (x, 6.4, 527), WOOD_DARK, rot=(14, 0, 0)); B('TorchCup', (1.4, .7, 1.4), (x, 8.2, 527.5), GOLD_DARK, tex=None)
        B('TorchFire', (.8, .9, .8), (x, 8.9, 527.5), ORANGE, mat='Neon', tex=None, light=('#ffa040', 16, 1.4), fx='fire', **S)
    tree(k, 83, 513, y=24.5, s=.75, kind='gold', seed=6); far_tree(68.5, 517, 18, .62, 'pine')
    for x, z in ((76, 529), (74, 532.6), (71, 535.4), (67.6, 537.6), (64, 539)): B('StepStone', (3, .4, 2.6), (x, .1, z), STONE_A, rot=(0, r.randint(-25, 25), 0), collide=True)
    tree(k, 84, 550, s=.82, kind='pink', seed=9)
    shroom(84.5, 532, s=1.3, c=PURPLE); shroom(87, 536, s=.8); rock(79.5, 543, s=1.2, yaw=15); rock(88, 529, s=1.1); bush(65, 552.5)
    B('Log', (7, 1.8, 1.8), (78, .9, 536.5), WOOD_DARK, rot=(0, 24, 0), collide=True)
    for s in (-1, 1): B('LogEnd', (.3, 1.4, 1.4), (78 + s * 3.24, .9, 536.5 - s * 1.44), WOOD_LIGHT, rot=(0, 24, 0), tex=None, **S)

    # ---- mines at both ends of the cross path ---------------------------------------------------
    for s, gem in ((-1, TEAL), (1, PURPLE)):
        X = lambda v: s * v
        B('MineRoof', (19.4, 4, 18), (X(100.2), 13, 600), DIRT_B, collide=True); B('MineGrass', (20.2, 2, 18.4), (X(99.8), 16, 600), GRASS_A, collide=True)
        for z, h in ((593.5, 3), (598, 1.6), (604, 2.4)): B('Drip', (1, h, 4), (X(89.9), 15.1 - h / 2, z), GRASS_B, **S)
        B('MineBack', (1, 11, 18), (X(100.5), 5.5, 600), DARK_B, tex=None); B('MineFloor', (11.4, .3, 18), (X(94.8), 0, 600), DIRT_B, collide=True)
        for x, c in ((89.6, WOOD), (95.4, WOOD_DARK)):
            for z in (592.4, 607.6): B('MinePost', (1.8, 11, 1.8), (X(x), 5.5, z), c, collide=True)
            B('MineBeam', (2.2, 1.8, 18.4), (X(x), 10.6, 600), (WOOD_LIGHT, WOOD)[x > 90], collide=True)
        for z, t in ((594.4, 45), (605.6, -45)): B('MineBrace', (1, 4.4, 1), (X(89.6), 8.6, z), WOOD_DARK, rot=(t, 0, 0))
        B('LampChain', (.2, 1.6, .2), (X(89.4), 9.1, 600), DARK, tex=None, **S)
        B('Lamp', (1.3, 1.5, 1.3), (X(89.4), 7.8, 600), '#ffd873', mat='Neon', tex=None, light=('#ffcf7a', 20, 1.6), **S); B('LampCap', (1.8, .4, 1.8), (X(89.4), 8.7, 600), DARK, tex=None, **S)
        for z in (598, 602): B('Rail', (11, .3, .4), (X(94.6), .55, z), '#8d8f9c', tex=None, **S)
        for i in range(3): B('Tie', (1.1, .3, 6), (X(90.4 + 2.6 * i), .28, 600), WOOD_DARK, **S)
        B('Cart', (5, 2.6, 4.6), (X(94.6), 2.5, 600), '#5b6180', collide=True); B('CartRim', (5.6, .6, 5.2), (X(94.6), 3.9, 600), GOLD_DARK, tex=None)
        for dx in (-1.5, 1.5): B('CartWheel', (1.2, 1.2, 4.9), (X(94.6 + dx), 1.1, 600), DARK, tex=None)
        for dz, h in ((-1.2, 1), (.9, 1.3)): crystal(X(94.4), 600 + dz, 3.2, h * .75, gem)
        crystal(X(98), 594.5, 0, 1.1, gem); crystal(X(97.5), 605.4, 0, .9, gem, -12)

    # ---- terraces: trees, fences, bushes --------------------------------------------------------
    for x, z, y, s, kd in ((-95.6, 518, 15, .72, 'round'), (-95.8, 540, 15, .8, 'pine'), (-95.6, 563, 13.6, .74, 'pink'), (-95.6, 586, 13.6, .7, 'round'),
                           (-95.6, 625, 16, .74, 'gold'), (-95.8, 646, 16, .8, 'pine'), (-95.6, 668, 14.4, .72, 'round'),
                           (95.6, 536, 15, .74, 'round'), (95.8, 560, 13.6, .82, 'pine'), (95.6, 581, 13.6, .72, 'gold'),
                           (95.6, 622, 16, .72, 'round'), (95.8, 644, 16, .8, 'pine'), (95.6, 672, 14.4, .74, 'pink'),
                           (-52, 503.6, 14, .74, 'pine'), (52, 503.6, 14, .74, 'pine'), (-28, 503.6, 14, .66, 'pink'), (28, 503.6, 14, .66, 'round')):
        far_tree(x, z, y, s * 1.12, kd)
    for x, y, s, kd in ((-70, 14, .75, 'round'), (-26, 16, .8, 'pine'), (12, 16, .7, 'pink'), (62, 14, .78, 'gold')): far_tree(x, 696.4, y, s, kd)
    for x, z, y, s, kd in ((-105, 530, 31, .9, 'pine'), (-105, 575, 31, .85, 'round'), (-105, 612, 31, .95, 'pine'), (-105, 660, 31, .85, 'pink'),
                           (105, 548, 31, .9, 'round'), (105, 596, 31, .95, 'pine'), (105, 634, 31, .85, 'gold'), (105, 676, 31, .9, 'pine'),
                           (-58, 494.6, 32, .8, 'round'), (56, 494.6, 32, .85, 'pine'), (-20, 706, 29, .7, 'round'), (40, 706, 29, .7, 'pine')):
        far_tree(x, z, y - 1.8, s, kd)
    fence(k, -92.8, 548, -92.8, 528, y=15, collide=False); fence(k, 92.8, 613, 92.8, 635, y=16, collide=False)
    for x, z, y, s in ((-94, 575, 13.6, 1.1), (94.4, 570, 13.6, 1.1), (-94, 636, 16, 1), (94, 655, 14.4, 1), (-40, 505, 14, 1.1), (0, 694, 16, 1.1)):
        bush(x, z, y, s)

    # ---- flowers and tufts on the free ground -----------------------------------------------------
    cs = (PINK, '#ffffff', BLUE, ORANGE, PURPLE, RED)
    spots = [(-64.5, 543), (-66, 542), (-65, 540.2), (-87, 531), (-83.6, 523.5), (-79, 552.4),
             (64, 532), (65.4, 533.4), (64.2, 535), (74, 543), (75.4, 544.4), (73.2, 545.6), (86, 540), (87.4, 541.4), (72.6, 553.4)]
    for i, (x, z) in enumerate(spots): flower(x, z, c=cs[i // 3 % 6], h=1.1 + .25 * (i % 3))
    for x, z in ((-63.4, 520), (-66, 531.6), (-76.5, 554), (-63.2, 547), (63.6, 528), (70, 541), (80, 531), (87.5, 545), (76, 548)): tuft(x, z)

    # ---- sky --------------------------------------------------------------------------------------
    for x, y, z, s, kd in ((-98, 47, 568, 1, 'pink'), (98, 49, 615, 1, 'round'), (52, 51, 501, .85, 'gold')):
        for w, h, yy, c in ((15, 2, 0, GRASS_A), (13, 3, -2.5, DIRT_A), (8.6, 3, -5.4, DIRT_B), (4, 2.6, -8, DIRT_C)):
            B('SkyIsland', (w * s, h * s, w * s), (x + (13 - w) * .12 * s, y + yy * s, z), c)
        far_tree(x - 1.5, z + 1, y + s, .62 * s, kd); bush(x + 4 * s, z + 3 * s, y + s, .7)
    for x, y, z, s in ((-60, 59, 502, 1), (8, 60, 499, 1.1), (-98, 62, 632, 1), (98, 62, 560, 1), (20, 56, 702, .9)):
        ax = abs(x) > 90
        for a, yy, w, h, d in ((0, 0, 20, 4, 9), (-3, 3, 9, 4, 7), (5, 2.4, 7, 3, 6)):
            size = (w * s, h * s, d * s); B('Cloud', (size[2], size[1], size[0]) if ax else size, (x, y + yy * s, z + a * s) if ax else (x + a * s, y + yy * s, z), WHITE if yy else '#ffffff', tex=None, **S)

    # ---- nobody leaves -----------------------------------------------------------------------------
    for sx in (-1, 1): k.box('Wall', (2, 60, 186), (sx * 91.4, 30, 600), alpha=1, collide=True, shadow=False)
    for z in (507, 692): k.box('Wall', (184, 60, 2), (0, 30, z), alpha=1, collide=True, shadow=False)

    # hair-thin inset, so that side faces never share a plane with the cliff behind them (no flicker)
    for o in k.items:
        if o['shape'] == 'box' and o.name.split('.')[0] in ('Drip', 'Patch'):
            o.scale = (o.scale[0] * .995, o.scale[1] * .995, o.scale[2])
