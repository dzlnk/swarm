"""Lobby shell: stud baseplate, toy-brick castle walls, corner towers, trees, flowers, pond, clouds. Centre (0, 0, 600)."""
import math, random

GREEN, GREEN2, LIME = '#4b974b', '#3f8a42', '#a4bd47'
BLUE, RED, YELLOW, WHITE = '#0d69ac', '#c4281c', '#f5cd30', '#f2f3f3'
DARK, GREY, ORANGE, BROWN, SKY, PINK = '#4b5156', '#a3a2a5', '#da8541', '#694028', '#6cb8e8', '#ff8fc0'
P = 'Plastic'
CZ = 600
POND = (20, 36, 624, 636)
PT = .08   # top of the coloured floor plates


def build(k):
    R = random.Random(7)

    def b(name, size, pos, color, **kw):
        return k.box(name, size, pos, color=color, mat=P, **kw)

    def stud(x, y, z, color, r=1.2):
        k.cyl('Stud', r, .3, (x, y + .15, z), color=color, mat=P, shadow=False)

    # ---------------------------------------------------------------- floor
    b('Floor', (96, 2, 96), (0, -1, CZ), GREEN, collide=True)
    in_pond = lambda x, z: POND[0] < x < POND[1] and POND[2] < z < POND[3]
    in_plaza = lambda x, z: abs(x) < 12 and abs(z - CZ) < 12
    checker = lambda x, z: WHITE if (int((x + 48) // 4) + int((z - 552) // 4)) % 2 else BLUE
    on_path = lambda x, z: abs(x) < 4 or abs(z - CZ) < 4
    special = lambda x, z: in_plaza(x, z) or on_path(x, z) or in_pond(x, z)

    def edge(x, z):   # under walls and towers
        return abs(x) > 44 or abs(z - CZ) > 44 or (abs(x) > 40 and abs(z - CZ) > 40)
    k.stud_grid('Stud', -48, 48, 552, 648, 0, lambda x, z: GREEN if R.random() < .75 else GREEN2,
                skip=lambda x, z: edge(x, z) or special(x, z))
    k.stud_grid('Stud', -48, 48, 552, 648, PT, lambda x, z: checker(x, z) if in_plaza(x, z) else SKY if in_pond(x, z) else YELLOW,
                skip=lambda x, z: edge(x, z) or not special(x, z))
    for i in range(6):
        for j in range(6):
            x, z = -10 + 4 * i, 590 + 4 * j
            b('PlazaTile', (4, PT, 4), (x, PT / 2, z), checker(x, z), shadow=False)
    for s in (-1, 1):
        b('Path', (8, PT, 32), (0, PT / 2, CZ + s * 28), YELLOW, shadow=False)
        b('Path', (32, PT, 8), (s * 28, PT / 2, CZ), YELLOW, shadow=False)

    # ---------------------------------------------------------------- walls
    H = 3
    for side in range(4):
        ns = side < 2
        s = -1 if side % 2 == 0 else 1

        def at(u, y, off=46):
            return (u, y, CZ + s * off) if ns else (s * off, y, CZ + u)

        def sz(l, h, t):
            return (l, h, t) if ns else (t, h, l)
        b('Wall', sz(80, 11.9, 3.7), at(0, 5.95), DARK, collide=True)
        for row in range(4):
            col = RED if row % 2 == 0 else WHITE
            cuts = [-40 + 8 * i for i in range(11)] if row % 2 == 0 else [-40] + [-36 + 8 * i for i in range(10)] + [40]
            for a, c in zip(cuts, cuts[1:]):
                b('WallBrick', sz(c - a - .16, H - .16, 4), at((a + c) / 2, H * row + 1.5), col)
        for i in range(20):
            u = -38 + 4 * i
            up = i in (1, 3, 5, 7, 12, 14, 16, 18)
            if up:
                b('Merlon', sz(4, 3, 4), at(u, 13.45), RED, collide=True)
            top = 14.95 if up or i in (9, 10) else 11.94
            stud(*at(u, top), RED if top > 12 else WHITE)
        b('Merlon', sz(8, 3, 4), at(0, 13.45), RED, collide=True)
        # invisible border: starts at the floor, 40 high, nobody can leave the lobby
        k.box('Border', sz(96 if ns else 94, 40, 1), at(0, 20, 47.5), color=WHITE, alpha=1, collide=True, shadow=False)

    # ---------------------------------------------------------------- towers
    for n, (sx, sz_) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        x, z = sx * 44, CZ + sz_ * 44
        for r in range(5):
            w = 8 if r % 2 == 0 else 7.7
            b('Tower', (w, 4, w), (x, 2 + 4 * r, z), BLUE if r % 2 == 0 else WHITE, collide=True)
        for ax, az in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            b('Merlon', (2.6, 2.4, 2.6), (x + ax * 2.7, 21.2, z + az * 2.7), BLUE, collide=True)
            stud(x + ax * 2.7, 22.4, z + az * 2.7, BLUE, .9)
        for r, w in enumerate((5, 3.4, 1.8)):
            b('TowerRoof', (w, 2, w), (x, 21 + 2 * r, z), YELLOW)
        k.cyl('FlagPole', .25, 8, (x, 30, z), color=GREY, mat=P)
        fc = (RED, YELLOW, ORANGE, BLUE)[n]
        for i in range(3):
            b('Flag', (2, 3 - .8 * i, .3), (x - sx * (1.2 + 2 * i), 32.3 - .1 * i, z + (.15 if i % 2 else -.15)), fc)
        # window slits on the two inner faces
        b('TowerWindow', (1.4, 3, .3), (x, 13.5, z - sz_ * 4), DARK)
        b('TowerWindow', (.3, 3, 1.4), (x - sx * 4, 13.5, z), DARK)

    # ---------------------------------------------------------------- rainbow and name on the south wall
    bands = ((18, RED), (16, ORANGE), (14, YELLOW), (12, GREEN), (10, BLUE))
    N = 12
    for r, col in bands:
        for i in range(N):
            a = math.pi * (i + .5) / N
            b('Rainbow', (2 * r * math.tan(math.pi / N / 2) + .02, 2, 3.4), (math.cos(a) * (r - 1), math.sin(a) * (r - 1) + .8, 642.1 + .08 * (i % 2)),
              col, rot=(0, 0, math.degrees(a) - 90), collide=i in (0, 1, N - 2, N - 1))
    k.sign('LobbyName', (11, 3.6, .8), (0, 4, 641.4), 'SWARM', color=DARK, text_color=YELLOW, mat=P)
    for s in (-1, 1):
        for dx, y, w, h in ((14, 1.5, 11, 3), (13.2, 4, 7, 2)):
            b('CloudFoot', (w, h, 4.6), (s * dx, y, 641.2), WHITE, collide=True)
        stud(s * 18, 3, 641.2, WHITE, 1)
        stud(s * 13.2, 5, 639.9, WHITE, .8)

    # ---------------------------------------------------------------- trees
    def tree(x, z, h, c, pine=False):
        b('TreeTrunk', (2, h, 2), (x, h / 2, z), BROWN, collide=True)
        tiers = ((8, 2), (6, 2), (4, 2), (2, 2)) if pine else ((6, 2), (8, 3), (5, 2))
        y = h - .5
        for w, t in tiers:
            b('TreeLeaves', (w, t, w), (x, y + t / 2, z), c)
            y += t
        if pine:
            stud(x, y, z, c, .7)
            y1 = h + 1.5
            for ax, az in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                stud(x + ax * 3.3, y1, z + az * 3.3, c, .55)
        else:
            for ax, az in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                stud(x + ax * 1.25, y, z + az * 1.25, c, .8)

    for t in ((-36, 564, 7, '#287f47', True), (-28, 572, 5, LIME), (-38, 577, 5, GREEN2),
              (36, 564, 5, ORANGE), (28, 572, 7, '#287f47', True), (38, 577, 5, LIME),
              (-38, 638, 7, '#287f47', True), (-39, 626, 5, YELLOW),
              (39, 639, 5, GREEN2), (24, 640, 7, '#287f47', True)):
        tree(*t)

    # ---------------------------------------------------------------- pond
    x0, x1, z0, z1 = POND
    b('Pond', (x1 - x0, PT, z1 - z0), ((x0 + x1) / 2, PT / 2, (z0 + z1) / 2), '#2f8fd0', shadow=False)
    for i in range(4):
        for z in (z0 - 1, z1 + 1):
            b('PondRim', (3.84, 1.2, 2), (x0 + 2 + 4 * i, .6, z), GREY if i % 2 else WHITE, collide=True)
    for i in range(4):
        for x in (x0 - 1, x1 + 1):
            b('PondRim', (2, 1.2, 3.84), (x, .6, z0 + 4 * i), WHITE if i % 2 else GREY, collide=True) if 0 < i < 3 else None
    # brick duck
    b('Duck', (2.4, 1.4, 3.4), (28, .95, 630), YELLOW)
    b('Duck', (1.6, 1.6, 1.6), (28, 2.4, 628.9), YELLOW)
    b('Duck', (1, .4, .8), (28, 2.2, 627.8), ORANGE)

    # ---------------------------------------------------------------- pile of giant bricks (can be climbed)
    def brick(x, y, z, w, d, c, h=2.4):
        b('GiantBrick', (w, h, d), (x, y + h / 2, z), c, collide=True)
        for i in range(w // 4):
            for j in range(d // 4):
                stud(x - w / 2 + 2 + 4 * i, y + h, z - d / 2 + 2 + 4 * j, c)
    brick(-26, 0, 632, 12, 8, RED)
    brick(-28, 2.4, 634, 8, 4, YELLOW)
    brick(-30, 4.8, 634, 4, 4, BLUE)
    brick(-20, 0, 624, 4, 8, ORANGE)

    # ---------------------------------------------------------------- lamps around the plaza
    for x in (-20, 20):
        for z in (586, 614):
            b('LampBase', (2, 1, 2), (x, .5, z), DARK, collide=True)
            b('LampPost', (.8, 8, .8), (x, 5, z), DARK, collide=True)
            k.box('Lamp', (2, 2, 2), (x, 10, z), color='#ffe9a0', mat='Neon', light=('#ffe9a0', 22, 1))
            b('LampCap', (2.6, .6, 2.6), (x, 11.3, z), RED)

    # ---------------------------------------------------------------- flowers
    spots = [(-22, 562), (-30, 562), (-42, 570), (-34, 582), (-24, 580), (22, 562), (30, 564), (42, 570), (32, 580), (24, 578),
             (-14, 622), (-10, 632), (10, 624), (12, 634), (-34, 622), (16, 622), (42, 628), (-18, 640), (34, 641)]
    cols = (RED, WHITE, PINK, ORANGE, SKY)
    for i, (x, z) in enumerate(spots):
        h = R.choice((1.2, 1.6, 2))
        b('FlowerStem', (.35, h, .35), (x, h / 2, z), '#287f47', shadow=False)
        k.cyl('Flower', .95, .4, (x, h + .2, z), color=cols[i % 5], mat=P)
        k.cyl('Flower', .4, .3, (x, h + .55, z), color=YELLOW if i % 5 != 3 else WHITE, mat=P, shadow=False)

    # ---------------------------------------------------------------- brick clouds, above the walls
    for x, y, z in ((-30, 31, 556), (26, 34, 555), (-44, 33, 612), (44, 30, 590), (30, 32, 645)):
        ns = abs(x) < 40
        for l, t, w, du, dy in ((12, 2, 5, 0, 0), (7, 2, 4, -1.5, 2), (4, 1.4, 3, 4, 1.7)):
            b('Cloud', (l, t, w) if ns else (w, t, l), (x + (du if ns else 0), y + dy, z + (0 if ns else du)), WHITE, shadow=False)
        for du in (-3.5, .5):
            stud(x + (du if ns else 0), y + 3, z + (0 if ns else du), WHITE)

    # ---------------------------------------------------------------- spawns
    for i, (x, z) in enumerate(((-5, 595), (5, 595), (-5, 605), (5, 605))):
        k.spawn('Spawn%d' % (i + 1), x, z)
