"""Shared look of the lobby: bright studded blocks. Every lobby piece uses these colours and helpers."""
import random
GRASS_A, GRASS_B, GRASS_EDGE = '#5fd43a', '#4fc02f', '#3fa324'
PATH_A, PATH_B, PATH_EDGE = '#dba57c', '#cc936a', '#7d4c33'
DIRT_A, DIRT_B, DIRT_C = '#8f6248', '#7f553e', '#9d6f53'
WOOD, WOOD_DARK, WOOD_LIGHT = '#c9764a', '#8a4b2c', '#e0a068'
STONE_A, STONE_B, STONE_C, STONE_EDGE = '#d6cbbb', '#c6b9a8', '#e4dccd', '#5b5558'
NAVY, NAVY_DARK, TEAL, GOLD, GOLD_DARK = '#2c3f86', '#1c2858', '#22c9b4', '#ffc933', '#d99a1c'
RED, BLUE, PURPLE, PINK, GREEN, ORANGE, WHITE = '#e8433a', '#3d9be9', '#8d55e8', '#ff6fb5', '#57cf3c', '#ff9330', '#f0ece2'
P = dict(mat='Plastic', tex='studs')


def cliff(k, along, a0, a1, front, back, y0, y1, seed, step=8, face=1):
    """Dirt wall with a jagged grass top. along='x': runs a0..a1 in X and fills Z between front and back.
    The front (player side) edge wobbles by up to 2 studs and stays behind `front`. collide=True."""
    r = random.Random(seed); d = 1 if back > front else -1
    def put(name, a, w, f, b, lo, hi, col, **q):
        s, c = abs(b - f), (f + b) / 2
        size, pos = ((w, hi - lo, s), (a, (lo + hi) / 2, c)) if along == 'x' else ((s, hi - lo, w), (c, (lo + hi) / 2, a))
        k.box(name, size, pos, color=col, **P, **q)
    n = max(1, round((a1 - a0) / step)); w = (a1 - a0) / n
    for i in range(n):
        a = a0 + w * (i + .5); off = r.choice((0, 0, 1, 2)); f = front + d * (off + .02 * (i % 2))
        put('Cliff', a, w, f, back, y0, y1 - 2, r.choice((DIRT_A, DIRT_A, DIRT_B)), collide=True)
        if r.random() < .5:  # lighter or darker patch, half a stud proud
            h = r.uniform(3, 6); y = r.uniform(y0 + 1, max(y0 + 1.1, y1 - h - 4))
            put('Patch', a + r.choice((-1, 1)) * w / 4, w / 2, f - d * .4, f + d * 1, y, min(y + h, y1 - 3), r.choice((DIRT_B, DIRT_C)), shadow=False)
        put('CliffGrass', a, w, f - d * .8, back, y1 - 2, y1 + .02 * (i % 2), (GRASS_A, GRASS_B)[i % 2], collide=True)
        for j in (0, 1):  # hanging grass
            h = r.choice((1, 2, 2, 3, 5))
            put('Drip', a + (j - .5) * w / 2, w / 2, f - d * .78, f + d * .5, y1 - 2 - h, y1 - 1.9, (GRASS_A, GRASS_B)[(i + j) % 2], shadow=False)


def tree(k, x, z, y=0, s=1.0, kind='round', seed=0):
    """Blocky layered tree: kind round, pine, pink or gold. About 14 * s high, 8-12 parts. Trunk collides."""
    r = random.Random(seed or hash((round(x), round(z))) % 9999)
    trunk = WOOD_DARK
    if kind == 'pine':
        k.box('Trunk', (2 * s, 4 * s, 2 * s), (x, y + 2 * s, z), color=trunk, collide=True, **P)
        for i, (w, h) in enumerate(((10, 2.5), (8, 2.5), (6, 2.5), (4, 2), (2, 2))):
            yy = 3.2 + sum((2.5, 2.5, 2.5, 2, 2)[:i]) * .95
            k.box('Leaves', (w * s, h * s, w * s), (x, y + (yy + h / 2) * s, z), rot=(0, (0, 8)[i % 2], 0), color=('#1f9a5c', '#28b06a')[i % 2], **P)
            if i < 3: k.box('Leaves', ((w + 1.6) * s, h * .4 * s, w * .6 * s), (x, y + (yy + h * .3) * s, z), rot=(0, (0, 8)[i % 2], 0), color='#1a8650', **P)
        return
    a, b = {'round': ('#6bdc3f', '#52c230'), 'pink': ('#ff8fc8', '#f26fb2'), 'gold': ('#ffc23d', '#f0a62a')}[kind]
    k.box('Trunk', (2.2 * s, 6 * s, 2.2 * s), (x, y + 3 * s, z), color=trunk, collide=True, **P)
    k.box('Branch', (3.4 * s, 1.2 * s, 1.2 * s), (x + 1.4 * s, y + 4.6 * s, z), rot=(0, 0, 30), color=trunk, **P)
    for w, h, yy, dx, dz, c in ((10, 3, 5.5, 0, 0, b), (11.5, 2.6, 7.6, .4, .3, a), (9, 2.6, 9.8, -.4, 0, a), (6, 2.2, 12, .3, -.3, b), (3, 1.4, 13.8, 0, 0, a)):
        k.box('Leaves', (w * s, h * s, w * s), (x + dx * s, y + (yy + h / 2 - 1) * s, z + dz * s), color=c, **P)
    for i in range(4):
        q = r.uniform(4.6, 5.4); t = r.uniform(-3, 3)
        px, pz = ((q, t), (-q, t), (t, q), (t, -q))[i]
        k.box('Leaves', (2.4 * s, 2 * s, 2.4 * s), (x + px * s, y + r.uniform(5, 9) * s, z + pz * s), color=(a, b)[i % 2], shadow=False, **P)


def fence(k, x0, z0, x1, z1, y=0, collide=True):
    """Chunky wooden fence along X or Z, posts every 8 studs, 4.5 high."""
    import math
    L = abs(x1 - x0) + abs(z1 - z0); n = max(1, round(L / 8)); ax = abs(x1 - x0) > abs(z1 - z0)
    for i in range(n + 1):
        t = i / n; x, z = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
        k.box('FencePost', (1.6, 4.4, 1.6), (x, y + 2.2, z), color=WOOD_DARK, **P)
        k.box('FenceCap', (2, .6, 2), (x, y + 4.6, z), color=WOOD_LIGHT, shadow=False, **P)
    for h in (1.5, 3.3):
        s = (L, .9, .7) if ax else (.7, .9, L)
        k.box('FenceRail', s, ((x0 + x1) / 2, y + h, (z0 + z1) / 2), color=WOOD, **P)
    if collide:
        s = (L, 9, 1) if ax else (1, 9, L)
        k.box('FenceBlock', s, ((x0 + x1) / 2, y + 4.5, (z0 + z1) / 2), alpha=1, collide=True, shadow=False)


def plot(k, x, z, w, d, y=0, inlay=TEAL):
    """Stone tile platform like a show plot: dark frame, checker of three stones, inlaid corners. Top at y + 0.5."""
    k.box('PlotFrame', (w, .4, d), (x, y + .2, z), color=STONE_EDGE, collide=True, **P)
    n, m = max(1, round((w - 3) / 8)), max(1, round((d - 3) / 8)); tw, td = (w - 3) / n, (d - 3) / m
    for i in range(n):
        for j in range(m):
            c = (STONE_A, STONE_B, STONE_C)[(i + 2 * j + (i * j) % 2) % 3]
            k.box('PlotTile', (tw - .3, .25, td - .3), (x - (w - 3) / 2 + tw * (i + .5), y + .42, z - (d - 3) / 2 + td * (j + .5)), color=c, mat='Plastic', tex='studs', shadow=False)
    for sx in (-1, 1):
        for sz in (-1, 1):
            q = (x + sx * (w / 2 - 2.2), z + sz * (d / 2 - 2.2))
            k.box('PlotCorner', (4, .3, 4), (q[0], y + .5, q[1]), color=STONE_C, mat='Plastic', shadow=False)
            k.box('PlotCorner', (2.8, .3, 2.8), (q[0], y + .56, q[1]), color=STONE_EDGE, mat='Plastic', shadow=False)
            k.box('PlotGem', (1.6, .3, 1.6), (q[0], y + .62, q[1]), color=inlay, mat='Neon', shadow=False)


def board(k, x, z, text, y=0, yaw=0, w=10, h=5, color=NAVY, frame=WOOD, text_color='#ffffff'):
    """Free standing sign with thick frame, text faces +Z (south) at yaw 0. Turn with yaw (degrees)."""
    import math
    a = math.radians(yaw); f = lambda lx, lz: (x + lx * math.cos(a) + lz * math.sin(a), z - lx * math.sin(a) + lz * math.cos(a))
    for s in (-1, 1):
        p = f(s * w * .32, 0); k.box('BoardLeg', (1, 3.4, 1), (p[0], y + 1.7, p[1]), rot=(0, yaw, 0), color=WOOD_DARK, collide=True, **P)
    k.box('BoardFrame', (w + 1.4, h + 1.4, 1), (x, y + 3 + h / 2, z), rot=(0, yaw, 0), color=frame, collide=True, **P)
    p = f(0, .45); k.sign('Board', (w, h, .4), (p[0], y + 3 + h / 2, p[1]), text, face='Back', rot=(0, yaw, 0), color=color, text_color=text_color, mat='Plastic')
