"""Three arena portals on the north side of the lobby: GateFrost (x -40), GateCity (x 0), GateInferno (x 40). They face +Z."""
import math, random
from mathutils import Matrix, Vector
from swarmkit import rot_matrix
from lobbystyle import *

F = 2.3            # platform walking height
FRONT = 522.0      # front face of the gate pillars
NAMES = dict(City='GateCity', Frost='GateFrost', Inferno='GateInferno')


def euler(R):
    """Rotation matrix -> (x, y, z) degrees in the Ry * Rx * Rz order of the kit."""
    return tuple(math.degrees(a) for a in (math.asin(max(-1, min(1, -R[1][2]))), math.atan2(R[0][2], R[2][2]), math.atan2(R[1][0], R[1][1])))


class At:
    """Local frame: parts are placed relative to an origin and a rotation. Studded plastic by default."""
    def __init__(s, k, o, rot=(0, 0, 0)):
        s.k, s.o, s.R = k, Vector(o), rot_matrix(rot)

    def _q(s, p, rot): return tuple(s.o + s.R @ Vector(p)), euler(s.R @ rot_matrix(rot))

    def _m(s, q):
        if 'mat' not in q: q.setdefault('tex', 'studs'); q['mat'] = 'Plastic'
        return q

    def box(s, n, size, p, color, rot=(0, 0, 0), **q):
        a, b = s._q(p, rot); return s.k.box(n, size, a, b, color=color, **s._m(q))

    def wedge(s, n, size, p, color, rot=(0, 0, 0), **q):
        a, b = s._q(p, rot); return s.k.wedge(n, size, a, b, color=color, **s._m(q))

    def cyl(s, n, r, l, p, color, axis='z', rot=(0, 0, 0), **q):
        a, b = s._q(p, rot); q.setdefault('mat', 'SmoothPlastic'); return s.k.cyl(n, r, l, a, axis, b, color=color, **q)

    def sub(s, p, rot=(0, 0, 0)):
        a, b = s._q(p, rot); return At(s.k, a, b)


SM = dict(mat='SmoothPlastic', shadow=False)
NE = dict(mat='Neon', shadow=False)


def spike(g, p, w, h, color, rot=(0, 0, 0), d=None, tip=.4, one=0, **q):
    """Crystal or rock shard: body and a two-sided tip. p is the foot."""
    d = d or w; t = g.sub(p, rot); b = h * (1 - tip)
    t.box('Shard', (w, b, d), (0, b / 2, 0), color, **q)
    if one:                          # small shard: a single slanted tip, high side towards `one`
        t.wedge('ShardTip', (d, h * tip, w), (0, b + h * tip / 2, 0), color, rot=(0, 90 * one, 0), **q); return
    for s in (-1, 1):
        t.wedge('ShardTip', (d, h * tip, w / 2), (s * w / 4, b + h * tip / 2, 0), color, rot=(0, -90 * s, 0), **q)


# ---------------------------------------------------------------- shared parts of a gate
def platform(k, cx, w, gem):
    k.box('PlatformBase', (w - .6, 1.9, 27.4), (cx, .95, 525), color=DIRT_B, collide=True, **P)
    k.box('PlatformBack', (w, .4, 11.6), (cx, 2.08, 516.9), color=STONE_EDGE, collide=True, **P)
    plot(k, cx, 530.8, w, 16.4, y=1.9, inlay=gem)
    for i, (y, z) in enumerate(((1.72, 540), (1.12, 542))):
        k.box('Step', (15, y, 2.2), (cx, y / 2, z), color=(STONE_A, STONE_C)[i], collide=True, **P)
        k.box('StepEdge', (15.1, .2, .5), (cx, y - .06, z + .9), color=gem, shadow=False, mat='Plastic')
    for s in (-1, 1):
        k.box('StepCheek', (2, 2.9, 4.6), (cx + s * 8.5, 1.45, 541.2), color=STONE_B, collide=True, **P)
        k.box('CheekCap', (2.5, .5, 5.1), (cx + s * 8.5, 3.1, 541.2), color=STONE_EDGE, shadow=False, **P)


def portal(g, arena, dark, deep, mid, light, core, fx):
    """Layered swirl behind a translucent PortalGate. Opening x -5.3..5.3, y 2.3..15, z about 517..521."""
    cy = 8.7
    g.box('PortalBack', (11, 13, .6), (0, 8.8, 516.6), dark, collide=True, mat='SmoothPlastic')
    for r, z, c in ((5.2, 517.2, deep), (3.5, 517.6, dark)):
        g.cyl('PortalLayer', r, .4, (0, cy, z), c, shadow=False)
    g.cyl('PortalCore', 1.15, .4, (0, cy, 518.5), core, **NE)
    for a in range(3):               # spiral arms
        for i in range(4):
            t = math.radians(a * 120 + i * 38); r = 1.6 + i * 1.12
            x, y = r * math.cos(t), r * math.sin(t) * 1.12
            g.box('Swirl', (1.8 + .3 * i, 1.05 - .17 * i, .3), (x, cy + y, 518.6 + .06 * i), (core, light, light, mid)[i],
                  rot=(0, 0, math.degrees(t) + 62), **NE)
    g.k.box('PortalGate', (10.4, 12.6, .6), (g.o.x, 8.6, 520), color=mid, mat='Neon', alpha=.86, shadow=False,
            light=(light, 26, 1.6), fx=fx, attrs={'Arena': arena})


def pad(g, arena, glow, top):
    x = g.o.x
    g.box('PadGlow', (11, .3, 9), (0, F + .2, 531.2), glow, **NE)
    g.k.box('ArenaPad', (10, .4, 8), (x, F + .3, 531.2), color=top, mat='Plastic', tex='studs', attrs={'Arena': arena})
    for s in (-1, 1):                # chevron that points into the portal
            g.box('PadArrow', (4.6, .12, 1.2), (s * 1.5, F + .53 + .01 * s, 531), glow, rot=(0, -s * 38, 0), mat='SmoothPlastic', shadow=False)
    g.k.zone(x, 531.2, 10, 8, y=F)


def namesign(g, text, y, w, h, z, frame, trim, bg, tc):
    g.box('SignFrame', (w + 2.4, h + 2.2, 1.6), (0, y, z), frame)
    g.box('SignTrim', (w + 1, h + .9, 1.6), (0, y, z + .2), trim, mat='Plastic')
    g.k.sign('NameSign', (w, h, .5), (g.o.x, y, z + .95), text, face='Back', color=bg, text_color=tc, mat='SmoothPlastic')


def plaque(g, y, z, frame, bg):
    g.box('PlaqueFrame', (12, 2.1, .7), (0, y, z), frame)
    g.k.sign('UnlockSign', (11.2, 1.4, .4), (g.o.x, y, z + .3), 'WAVE 100 UNLOCKS', face='Back', color=bg, text_color='#ffffff')


def lock(k, cx, z=523.4):
    """Crossed chains and a golden padlock, hidden by the game when the arena is unlocked."""
    y0 = 8.6
    with k.group('Lock'):
        for s in (-1, 1):
            a = math.degrees(math.atan2(11.2, 11.6)) * s; c = At(k, (cx, y0, z + (.25 if s > 0 else -.15)), (0, 0, a))
            for i in range(-4, 5):
                if abs(i) < 2: continue
                if i % 2:            # link seen from its edge
                    c.box('Link', (2.5, .5, 1.3), (i * 1.86, 0, 0), '#8e96a6', mat='Metal')
                else:                # flat link with a hole
                    c.box('Link', (2.5, 1.5, .5), (i * 1.86, 0, 0), '#b9c1cf', mat='Metal')
                    c.box('LinkHole', (1.3, .5, .56), (i * 1.86, 0, 0), '#2b2f3a', **SM)
            for e in (-1, 1):        # anchor plates on the pillars
                c.cyl('AnchorBolt', 1, 1.2, (e * 8.3, 0, -.4), GOLD)
        g = At(k, (cx, y0 - .5, z + 1))
        g.box('LockBody', (4.8, 3.8, 1.7), (0, -.3, 0), GOLD, mat='Plastic')
        for s in (-1, 1): g.box('LockBand', (5.2, .7, 2), (0, -.3 + s * 1.65, 0), GOLD_DARK, mat='Plastic')
        for s in (-1, 1):
            g.box('Shackle', (.9, 2, .9), (s * 1.5, 2.5, 0), '#d5dbe6', mat='Metal')
            g.box('Shackle', (.9, 1.7, .88), (s * 1, 3.85, 0), '#d5dbe6', rot=(0, 0, s * 45), mat='Metal')
        g.box('Shackle', (1.5, .9, .92), (0, 4.35, 0), '#d5dbe6', mat='Metal')
        g.cyl('KeyPlate', 1.1, .3, (0, -.25, .9), GOLD_DARK); g.cyl('KeyHole', .55, .3, (0, 0, 1.01), '#2a2018')
        g.box('KeySlot', (.5, 1.2, .3), (0, -.6, 1.02), '#2a2018', **SM)


# ---------------------------------------------------------------- City
def city(k):
    r = random.Random(4); BR, BR2, CO, CO2, ST = '#b9553c', '#93402f', '#b3aea2', '#8d897f', '#5a5f69'
    with k.group('GateCity'):
        platform(k, 0, 34, ORANGE)
        g = At(k, (0, 0, 0))
        portal(g, 'City', '#3a1606', '#7a340c', '#e8791f', '#ffad3d', '#ffe9a0', dict(preset='portal', colors=('#fff1c0', '#ff9a30')))
        pad(g, 'City', '#ffb13a', '#5a5e68')
        # ruined blocks behind
        for x, w, h, c in ((-10.5, 9, 37, '#7b7f8c'), (10.8, 8.4, 31, '#8c8378'), (1.2, 9, 41, '#686d7c')):
            g.box('Tower', (w, h - 2, 3.4), (x, (h + 2) / 2, 513.2 - (abs(x) < 5) * .3), c)
            for i in (r.choice((0, 1)),):   # broken top
                hh = r.uniform(1.8, 3.2); g.box('TowerTop', (w * .4, hh, 2.6), (x + (i - .5) * w * .5, h + hh / 2 - .1, 513), c)
            for j in range(2 + (abs(x) < 5)):
                for i in (-1, 1):
                    if (i > 0) == (x < -5) and abs(x) > 5: continue
                    lit = r.random() < .45
                    g.box('TowerWindow', (1.7, 2.1, .3), (x + i * w * .24, h - 3 - j * 3.7, 515), '#ffd26a' if lit else '#2d3444', **(NE if lit else SM))
        # two brick buildings as pillars
        for s, h in ((-1, 27), (1, 22)):
            x = s * 8.8
            g.box('Brick', (6.6, h - F, 7.6), (x, (h + F) / 2, 518.2), BR, collide=True)
            g.box('Plinth', (7.4, 2.4, 8.6), (x, F + 1.2, 518.2), CO2, collide=True)
            for y in (10.6, 17.6):
                g.box('Band', (7.2, .9, 8.2), (x, y, 518.2), CO)
            for y in ((7.4, 14, 21.4) if s < 0 else (7.4, 14)):
                lit = y == 14
                g.box('WindowFrame', (3.8, 4.4, .5), (x + s * .3, y, 522.1), CO)
                g.box('Window', (2.9, 3.5, .5), (x + s * .3, y, 522.25), '#ffcf66' if lit else '#28303f', **(NE if lit else SM))
                if lit: g.box('Mullion', (.35, 3.5, .5), (x + s * .3, y, 522.36), CO2, **SM)
                if not lit: g.box('Boarding', (4.2, .8, .3), (x + s * .3, y + .4, 522.7), WOOD, rot=(0, 0, s * 17), mat='Plastic', tex='planks', shadow=False)
            for i, (dx, w, t) in enumerate(((-2.2, 2.2, 3.4), (0, 2.2, 1.6), (2.2, 2.2, 2.6))):
                g.box('BrokenTop', (w, t, 7 - i), (x - s * dx, h + t / 2 - .05, 518), (BR, BR2, BR)[i])
        # lintel, sign wall, girders
        g.box('Lintel', (11.4, 2.6, 7.4), (0, 16.2, 518.2), CO)
        g.box('LintelTrim', (11.2, .6, .3), (0, 15.4, 522), GOLD, mat='Plastic', shadow=False)
        g.box('Wall', (11.4, 9, 5), (0, 21.9, 517.6), BR2)
        for x, h in ((-4.2, 3), (-1.2, 1.4), (4.1, 2.2)): g.box('BrokenTop', (3, h, 4.4), (x, 26.3 + h / 2, 517.6), BR)
        namesign(g, 'CITY', 21.3, 13, 4.6, 523, ST, GOLD, '#2b2f3a', '#ffd34a')
        # traffic light on a mast (left front)
        k.cyl('Mast', .45, 17, (-14.4, F + 8.5, 529), color='#3f444e', mat='Metal', collide=True)
        g.box('MastFoot', (1.8, 1, 1.8), (-14.4, F + .5, 529), CO2, collide=True)
        g.box('MastArm', (6.6, .6, .6), (-11.4, 18.6, 529), '#3f444e', mat='Metal')
        g.box('LightBack', (2.6, 6, .4), (-9, 15.7, 528.6), GOLD, mat='Plastic')
        g.box('LightBox', (2, 5.4, 1.3), (-9, 15.7, 529), '#2a2d35', mat='Plastic')
        for i, c in enumerate(('#ff4538', '#ffb52e', '#4be36a')):
            g.cyl('Lamp', .66, .3, (-9, 17.4 - i * 1.7, 529.7), c, **NE); g.box('Visor', (1.6, .25, .9), (-9, 18.2 - i * 1.7, 530), '#2a2d35', **SM)
        # signpost (right front)
        k.cyl('SignPost', .35, 12, (14.2, F + 6, 529), color='#aab0ba', mat='Metal', collide=True)
        g.box('Diamond', (3.7, 3.7, .3), (14.2, 11.9, 529.45), '#2a2d35', rot=(0, 0, 45), mat='Plastic')
        g.box('Diamond', (3.2, 3.2, .3), (14.2, 11.9, 529.55), '#ffc52e', rot=(0, 0, 45), mat='Plastic', shadow=False)
        g.box('Mark', (.5, 1.6, .2), (14.2, 12.3, 529.75), '#2a2d35', **SM); g.box('Mark', (.5, .5, .2), (14.2, 10.9, 529.75), '#2a2d35', **SM)
        g.box('StreetFrame', (4.9, 1.7, .4), (14.1, 7.6, 529.4), WHITE, mat='Plastic')
        k.sign('StreetSign', (4.5, 1.3, .3), (14.1, 7.6, 529.55), 'DOWNTOWN', face='Back', color='#1f8a4c', text_color='#ffffff')
        # barriers, cones, rubble
        for s in (-1, 1):
            t = g.sub((s * 11.6, F, 535.6), (0, s * 12, 0))
            t.box('BarrierFoot', (5.4, .9, 1.9), (0, .45, 0), CO2, collide=True); t.box('Barrier', (5.4, 2, 1), (0, 1.8, 0), CO, collide=True)
            for i in (-1, 1): t.box('Stripe', (1.2, 1.5, .2), (i * 1.3, 1.8, .5), '#ff7a2a', rot=(0, 0, -25), mat='Plastic', shadow=False)


# ---------------------------------------------------------------- Frost
def frost(k):
    r = random.Random(11); I1, I2, I3, DK, SN = '#9fe0ff', '#6fc6f7', '#c4eeff', '#3f8fd6', '#f6fbff'
    with k.group('GateFrost'):
        platform(k, -40, 34, '#59e6ff'); lock(k, -40)
        g = At(k, (-40, 0, 0))
        portal(g, 'Frost', '#08204f', '#124a96', '#2a9df0', '#5ee4ff', '#e6fdff', dict(preset='portal', colors=('#ffffff', '#63e2ff')))
        pad(g, 'Frost', '#5fe8ff', '#4f97dc')
        for s in (-1, 1):
            y = F
            for i, (w, h, d) in enumerate(((7.8, 3, 9), (6.6, 4.6, 7.6), (7, 4, 8), (6.2, 4.6, 7), (6.8, 3.4, 7.6))):
                g.box('IceBlock', (w, h, d), (s * (5.4 + w / 2), y + h / 2, 518), (DK, I2, I1, I2, I1)[i], collide=True); y += h
                if i in (0, 4):   # snow ledge
                    g.box('Snow', (w + .5, .8, d + .5), (s * (5.4 + w / 2 + .15), y + .1, 518), SN, shadow=i == 4)
            for yy, dx, h in ((6.6, 1.1, 2.6), (11, -.8, 1.8)):   # bright facets
                g.box('Facet', (1.7, h, .4), (s * (8.8 + dx), yy, 522), I3, mat='Plastic', shadow=False)
            for x, z, w, h, tz, c in ((8.4, 516, 3.4, 11, -10, I2), (11.2, 517, 2.6, 8, -24, I1)):   # crown shards on the pillars
                spike(g, (s * x, y - .5, z), w, h, c, (0, 0, s * tz))
            # crystal cluster beside the gate
            for x, z, w, h, ax, az, c in ((13.6, 527, 2.6, 9, 4, -10, '#45d3f7'), (11.6, 527.8, 1.7, 5.4, 12, 14, I3), (15, 529.4, 1.6, 4.6, 14, -22, I1)):
                spike(g, (s * x, F - .3, z), w, h, c, (ax, 0, s * az), mat='Plastic', tex=None, collide=w > 2, one=0 if w > 2 else s)
            for x, z, w, h, d in ((13.2, 525, 6, 1.5, 7), (12.6, 531.4, 5.4, .9, 5)):
                g.box('SnowDrift', (w, h, d), (s * x, F + h / 2, z), SN)
        # arch and crown
        g.box('Lintel', (11.6, 3, 7), (0, 16.6, 517.8), I2)
        for s in (-1, 1):
            g.wedge('ArchCorner', (4, 2.6, 2.6), (s * 4.1, 13.9, 519.6), I1, rot=(180, 90 * s, 0))
        for x, h, w, a, c in ((0, 15, 4.6, 0, I1), (-4.2, 11.5, 3.6, 13, I2), (4.2, 11.5, 3.6, -13, I2)):
            spike(g, (x, 21.2 if x else 22, 516 + (not x) * .4), w, h, c, (0, 0, a), d=3)
        g.box('Snow', (12.6, .9, 5), (0, 26.4, 519.4), SN)
        namesign(g, 'FROST', 21.4, 14, 4.6, 522.6, '#2a6fc4', SN, '#123a7a', '#aef4ff')
        g.box('SignSnow', (15.4, 1, 2.6), (.3, 25.1, 522.8), SN)
        plaque(g, 16.6, 522.6, '#2a6fc4', '#123a7a')
        for i in range(6):           # icicles below the plaque and the sign
            x = -4.8 + i * 1.92; h = (2.4, 1.3, 1.9, 1.1, 1.5, 2.2, 1.2, 2.6)[i]
            g.wedge('Icicle', (1.1, h * 1.2, .9), (x, 15.6 - h / 2, 522.3), I3, rot=(180, 0, 0), mat='Plastic', shadow=False)
        for x, h in ((-7.9, 2.6), (7.9, 2.9)):
            g.wedge('Icicle', (.9, h, .9), (x, 18.1 - h / 2, 522.6), I3, rot=(180, 0, 0), mat='Plastic', shadow=False)


# ---------------------------------------------------------------- Inferno
def inferno(k):
    r = random.Random(5); R1, R2, R3, LV, LV2 = '#3a3140', '#2a2430', '#50424f', '#ff6a1c', '#ffb02e'
    with k.group('GateInferno'):
        platform(k, 40, 34, '#ff6a1c'); lock(k, 40)
        g = At(k, (40, 0, 0))
        portal(g, 'Inferno', '#22060a', '#5c0d10', '#f0401a', '#ff8a2a', '#ffe07a', dict(preset='portal', colors=('#ffe08a', '#ff3a14')))
        pad(g, 'Inferno', '#ff7a24', '#4d3f4c')
        for s in (-1, 1):
            y = F
            for i, (w, h, d) in enumerate(((8.2, 3.4, 9), (6.8, 5, 7.6), (7.4, 3.6, 8.2), (6.4, 5.2, 7), (7.6, 2.8, 8.4))):
                g.box('Rock', (w, h, d), (s * (5.4 + w / 2), y + h / 2, 518), (R2, R1, R2, R1, R3)[i], collide=True)
                if i < 4: g.box('LavaSeam', (w - .7, .5, d - .7 + (.9 if i % 2 else 0)), (s * (5.4 + w / 2 - .1), y + h, 518), LV, **NE)
                y += h
            for x, yy, h, a in ((8.4, 8, 3.2, 24),):   # cracks
                g.box('Crack', (.45, h, .3), (s * x, yy, 521.85), LV2 if h > 2 else LV, rot=(0, 0, a * s), **NE)
            # horn: tapering segments that curl up and inwards
            px, py, a = 10.6, y - .6, -38
            for i in range(7):
                w, l = 4.6 - i * .58, 4 - i * .2; t = g.sub((s * px, py, 518), (0, 0, s * a))
                if i < 6: t.box('Horn', (w, l + .8, w), (0, l / 2, 0), ('#e9d9bd', '#d9c19c')[i % 2])
                else:
                    for q in (-1, 1): t.wedge('HornTip', (w + .3, l + .6, .7), (q * .35, l / 2 + .2, 0), LV, rot=(0, -90 * q, 0), **NE)
                px += -math.sin(math.radians(a)) * l; py += math.cos(math.radians(a)) * l; a += 15
            for x, z, w, h, ax, az in ((14.6, 517, 3, 13, 0, -9), (13.8, 523.6, 2.6, 8, 8, -14), (15.2, 526.4, 1.9, 5, 10, -20)):  # rock spikes
                spike(g, (s * x, F - .3, z), w, h, (R1, R2, R3)[w < 3], (ax, 0, s * az), tip=.5, collide=w > 2, one=0 if w > 2 else s)
            # brazier
            b = g.sub((s * 12.4, F, 533.8))
            b.box('BrazierLeg', (2.2, 3, 2.2), (0, 1.5, 0), R1, collide=True)
            b.box('BrazierBowl', (4, 1.3, 4), (0, 3.6, 0), R2, collide=True); b.box('BrazierRim', (4.4, .5, 4.4), (0, 4.3, 0), GOLD_DARK, mat='Plastic')
            b.box('Coals', (3.4, .5, 3.4), (0, 4.5, 0), LV, fx='fire', **NE)
            for x, z, w, h, c, q in ((-.4, 0, 1.5, 2.6, '#ff8a1e', -1), (.6, .5, 1, 1.6, LV2, 1)): spike(b, (x, 4.6, z), w, h, c, one=q, tip=.65, **NE)
        g.box('Lintel', (11.6, 3.4, 7.2), (0, 16.7, 517.9), R1)
        for x in (-3.9, -1.3, 1.3, 3.9):   # teeth
            h = 2.3 if abs(x) > 2 else 1.5
            g.wedge('Tooth', (.9, h, 1.8), (x, 15.1 - h / 2, 521.2), '#e9d9bd', rot=(180, 90 * (1 if x > 0 else -1), 0), shadow=False)
        for x, h, w, a in ((0, 12, 4.4, 0), (-4.2, 8, 3.6, 12), (4.2, 8, 3.6, -12)):
            spike(g, (x, 21.5, 516.6), w, h, R2 if x else R1, (0, 0, a), d=3.4, tip=.55)
        g.box('Crack', (.5, 3.4, .3), (.3, 27.4, 518.35), LV2, rot=(0, 0, 14), **NE)
        namesign(g, 'INFERNO', 21.4, 14.4, 4.6, 522.6, R2, LV, '#1d1720', '#ffc13a')
        plaque(g, 16.6, 522.6, LV, '#1d1720')


# ---------------------------------------------------------------- between the gates
def banner(k, x, z, col, dark, trim, h=17):
    g = At(k, (x, 0, z))
    g.box('BannerFoot', (3.2, 2.4, 3.2), (0, 1.2, 0), STONE_A, collide=True)
    g.box('BannerPole', (1, h, 1), (0, 2 + h / 2, 0), WOOD_DARK, collide=True); g.box('PoleCap', (1.7, 1.2, 1.7), (0, h + 2.4, 0), GOLD, mat='Plastic')
    g.box('BannerBar', (4.8, .7, .8), (0, h + .6, .6), WOOD_LIGHT)
    g.box('Cloth', (4, 9, .3), (0, h - 4.2, .85), col); g.box('ClothBand', (4.05, .8, .36), (0, h - 1.6, .87), trim, mat='Plastic', shadow=False)
    for s in (-1, 1): g.wedge('ClothTail', (.3, 2.2, 2), (s * 1, h - 9.8, .85), col, rot=(180, 90 * s, 0), shadow=False)
    g.box('Emblem', (2.2, 2.2, .3), (0, h - 4.6, .95), dark, rot=(0, 0, 45), mat='Plastic', shadow=False)
    g.box('Emblem', (1.3, 1.3, .3), (0, h - 4.6, 1.05), trim, rot=(0, 0, 45), mat='Plastic', shadow=False)


def lamp(k, x, z, glow, light=None):
    g = At(k, (x, 0, z))
    g.box('LampFoot', (2.6, 1.4, 2.6), (0, .7, 0), STONE_EDGE, collide=True); g.box('LampPole', (1, 9, 1), (0, 5.8, 0), NAVY, collide=True)
    g.box('LampSeat', (2.3, .5, 2.3), (0, 10.4, 0), GOLD, mat='Plastic')
    g.k.box('LampGlass', (1.7, 2, 1.7), (x, 11.6, z), color=glow, mat='Neon', shadow=False, light=light)
    g.box('LampRoof', (2.8, .6, 2.8), (0, 12.8, 0), NAVY)


def build(k):
    # paved forecourt that joins the three stairs
    k.box('ForecourtFrame', (112, .4, 8), (0, .2, 547.6), color=STONE_EDGE, collide=True, **P)
    for i in range(10):
        k.box('ForecourtTile', (10.7, .25, 6.8), (-49.5 + i * 11, .42, 547.6), color=(STONE_A, STONE_B, STONE_C, STONE_B)[i % 4], shadow=False, **P)
    city(k); frost(k); inferno(k)
    for s, c, d, t in ((-1, '#2f8fe0', '#174a94', '#d9f7ff'), (1, '#e8433a', '#7c1712', GOLD)):
        banner(k, s * 20, 527, c, d, t)
        lamp(k, s * 20, 540.4, '#ffe08a', ('#ffd88a', 22, 1.2))
