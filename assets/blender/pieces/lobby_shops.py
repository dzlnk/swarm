"""Four lobby shops: smithy (SWORDS), castle armoury (ARMOR), magic lab (UPGRADES), candy stall (SHOP).

Each shop is built in its own local frame: +X to the right and +Z towards the customer who looks at the front."""
import math
from mathutils import Vector
import lobbystyle as S
from swarmkit import rot_matrix

SLATE_A, SLATE_B, SLATE_C = '#6d6a7c', '#5f5c6e', '#7f7c90'
ROOF_A, ROOF_B = '#e8433a', '#cf352e'
STEEL, STEEL_D, INK = '#cfd8e6', '#8f9bb0', '#2a2733'
VIOLET, VIOLET_D, VIOLET_L = '#7a45d6', '#55309c', '#a877f2'
CANDY, CANDY_D, CREAM = '#ff5fa8', '#e0418a', '#fff6f0'
SKIN = '#f3c492'


class Frame:
    """Local coordinate frame on top of the Kit; frames can be nested with at()."""
    def __init__(s, k, o, R):
        s.k, s.o, s.R = k, Vector(o), R

    def at(s, p, rot=(0, 0, 0)):
        return Frame(s.k, s.o + s.R @ Vector(p), s.R @ rot_matrix(rot))

    def t(s, p, rot):
        e = (s.R @ rot_matrix(rot)).to_euler('ZXY')
        return tuple(s.o + s.R @ Vector(p)), tuple(math.degrees(a) for a in e)

    def _q(s, st, q):
        if st: q.update(S.P)
        return q

    def b(s, n, size, p, col, rot=(0, 0, 0), st=False, c=False, **q):
        a, r = s.t(p, rot); return s.k.box(n, size, a, r, color=col, collide=c, **s._q(st, q))

    def w(s, n, size, p, col, rot=(0, 0, 0), st=False, c=False, **q):
        a, r = s.t(p, rot); return s.k.wedge(n, size, a, r, color=col, collide=c, **s._q(st, q))

    def corner(s, n, size, p, col, rot=(0, 0, 0), st=False, **q):
        a, r = s.t(p, rot); return s.k.corner(n, size, a, r, color=col, **s._q(st, q))

    def cy(s, n, rad, L, p, col, axis='y', rot=(0, 0, 0), st=False, c=False, **q):
        a, r = s.t(p, rot); return s.k.cyl(n, rad, L, a, axis, r, color=col, collide=c, **s._q(st, q))

    def ball(s, n, rad, p, col, **q):
        return s.k.ball(n, rad, s.t(p, (0, 0, 0))[0], color=col, **q)

    def sign(s, n, size, p, text, col, tc='#ffffff', rot=(0, 0, 0), **q):
        a, r = s.t(p, rot); return s.k.sign(n, size, a, text, 'Back', r, col, tc, mat='Plastic', **q)


# ---------------------------------------------------------------- shared props
def pad(f, z, panel, col, x=0):
    """Use pad with glowing frame, attribute Panel and the invisible zone."""
    f.b('PadBase', (9.4, .3, 9.4), (x, .5, z), INK, mat='Plastic', shadow=False)
    f.b('Pad', (8, .4, 8), (x, .52, z), S.WHITE, st=True, shadow=False, attrs={'Panel': panel})
    for sx in (-1, 1):
        f.b('PadGlow', (.35, .3, 9), (x + sx * 4.33, .62, z), col, mat='Neon', shadow=False)
        f.b('PadGlow', (8.3, .3, .35), (x, .62, z + sx * 4.33), col, mat='Neon', shadow=False)
    for s in (-1, 1):  # chevron that points at the counter
        f.b('PadArrow', (4, .1, 1.3), (x + s * 1.3, .72 + .01 * (s + 1), z), col, (0, -s * 40, 0), mat='Plastic', shadow=False)
    p = f.t((x, 0, z), (0, 0, 0))[0]
    f.k.zone(p[0], p[2], 9, 9)


def terrace(f, w, d, inlay):
    """Same look as lobbystyle.plot, but tiles and corner stones only where the building does not cover them."""
    f.b('PlotFrame', (w, .4, d), (0, .2, 0), S.STONE_EDGE, st=True, c=True)
    n = round((w - 3) / 9); tw, z1 = (w - 3) / n, d / 2 - 1.5
    for i in range(n):
        for j in range(2):
            td = (z1 + .4) / 2
            f.b('PlotTile', (tw - .3, .25, td - .3), (-(w - 3) / 2 + tw * (i + .5), .42, z1 - td * (j + .5)), (S.STONE_A, S.STONE_B, S.STONE_C)[(i + 2 * j) % 3], st=True, shadow=False)
    for s in (-1, 1):
        x, z = s * (w / 2 - 2.2), d / 2 - 2.2
        f.b('PlotCorner', (4, .3, 4), (x, .5, z), S.STONE_C, mat='Plastic', shadow=False); f.b('PlotCorner', (2.8, .3, 2.8), (x, .56, z), S.STONE_EDGE, mat='Plastic', shadow=False)
        f.b('PlotGem', (1.6, .3, 1.6), (x, .62, z), inlay, mat='Neon', shadow=False)


def big_sign(f, p, w, h, text, col, frame=S.GOLD, rim=S.GOLD_DARK, studs=5):
    """Thick framed shop sign, front at local +Z."""
    x, y, z = p
    f.b('SignBack', (w + 2.2, h + 2.2, 1), (x, y, z - .5), rim, st=True, c=True)
    f.b('SignFrame', (w + 1.4, h + 1.4, .8), (x, y, z), frame, mat='Plastic')
    f.sign('SignBoard', (w, h, .5), (x, y, z + .25), text, col)
    for i in range(studs):
        f.cy('SignStud', .7, .5, (x + (i - (studs - 1) / 2) * w / studs, y + h / 2 + 1.35, z - .5), frame, mat='Plastic', shadow=False)


def sword(f, L=6, blade=STEEL, guard=S.GOLD, grip=S.WOOD_DARK, gem=None, w=.7, d=.22):
    """Sword along local +Y, the pommel starts at y = 0."""
    g = L * .24
    f.b('Grip', (w * .5, g, d * 1.6), (0, g / 2, 0), grip, mat='Plastic', shadow=False)
    f.b('Guard', (w * 2.6, w * .5, d * 2.6), (0, g, 0), guard, mat='Plastic', shadow=False)
    b = L - g - w
    f.b('Blade', (w, b, d), (0, g + b / 2, 0), blade, mat='Plastic', shadow=False)
    f.w('Tip', (d, w, w), (0, L - w / 2, 0), blade, (0, 90, 0), mat='Plastic', shadow=False)
    if gem: f.b('Pommel', (w * .8,) * 3, (0, 0, 0), gem, mat='Plastic', shadow=False)


def shield(f, col, trim=S.GOLD, s=1.0):
    """Heater shield in the local XY plane, about 4.6 s high, front at +Z."""
    f.b('ShieldRim', (3.8 * s, 2.8 * s, .4), (0, .9 * s, 0), trim, mat='Plastic', shadow=False)
    f.b('ShieldRim', (2.7 * s, 2.7 * s, .39), (0, -.5 * s, 0), trim, (0, 0, 45), mat='Plastic', shadow=False)
    f.b('ShieldFace', (3 * s, 2.3 * s, .4), (0, .8 * s, .2), col, mat='Plastic', shadow=False)
    f.b('ShieldFace', (2.1 * s, 2.1 * s, .39), (0, -.4 * s, .2), col, (0, 0, 45), mat='Plastic', shadow=False)
    f.b('ShieldMark', (1.3 * s, 1.3 * s, .4), (0, .6 * s, .32), CREAM, (0, 0, 45), mat='Plastic', shadow=False)


def pyramid(f, p, w, h, col, name='Spire'):
    for i in range(4):
        q = f.at(p, (0, 90 * i, 0))
        q.corner(name, (w / 2, h, w / 2), (-w / 4, h / 2, w / 4), col if isinstance(col, str) else col[i % 2], st=True)


def keeper(f, shirt, pants, apron=None, skin=SKIN):
    """Blocky shopkeeper, feet at y = 0, looks to +Z. 5.6 high."""
    for s in (-1, 1):
        f.b('Leg', (1.05, 2.1, 1.1), (s * .56, 1.05, 0), pants, mat='Plastic', c=True)
        f.b('Eye', (.24, .42, .1), (s * .34, 5.02, .72), INK, mat='Plastic', shadow=False)
    f.b('Body', (2.3, 2.3, 1.2), (0, 3.2, 0), shirt, mat='Plastic', c=True)
    f.b('Arm', (.95, 2.2, 1.1), (-1.65, 3.25, .1), shirt, (-12, 0, 0), mat='Plastic')
    f.b('Arm', (.95, 2.2, 1.1), (1.85, 4.3, .5), shirt, (-140, 0, 14), mat='Plastic')  # waves
    f.b('Hand', (.96, .7, 1.12), (2.1, 5.2, 1.2), skin, (-140, 0, 14), mat='Plastic', shadow=False)
    f.b('Head', (1.5, 1.4, 1.4), (0, 5.05, 0), skin, mat='Plastic')
    f.b('Smile', (.7, .16, .1), (0, 4.66, .72), '#a8452f', mat='Plastic', shadow=False)
    if apron: f.b('Apron', (1.8, 2.7, .2), (0, 2.7, .66), apron, mat='Plastic', shadow=False)


def gem(f, w, h, col, light=None):
    """Cut gem: four sides up and four sides down."""
    pyramid(f, (0, 0, 0), w, h * .38, col, 'Gem')
    pyramid(f.at((0, 0, 0), (180, 0, 0)), (0, 0, 0), w, h * .62, (col[1], col[0]) if not isinstance(col, str) else col, 'Gem')


def gift(f, p, s, col, bow, yaw=0):
    g = f.at(p, (0, yaw, 0))
    g.b('Gift', (s, s * .8, s), (0, s * .4, 0), col, st=True, c=True)
    g.b('GiftLid', (s * 1.12, s * .22, s * 1.12), (0, s * .86, 0), col, mat='Plastic')
    g.b('Ribbon', (s * .22, s * .99, s * 1.15), (0, s * .5, 0), bow, mat='Plastic', shadow=False)
    g.b('Ribbon', (s * 1.15, s * .98, s * .22), (0, s * .5, 0), bow, mat='Plastic', shadow=False)
    for t in (-1, 1):
        g.b('Bow', (s * .42, s * .26, s * .2), (t * s * .2, s * 1.1, 0), bow, (0, 0, t * 28), mat='Plastic', shadow=False)


def side_window(f, x, y, z, side, glow='#ffe08a', trim=S.WOOD_DARK):
    """Window on a side wall; side = -1 or 1 is the outside direction in local X."""
    f.b('WinTrim', (.5, 4.6, 5), (x, y, z), trim, mat='Plastic', shadow=False)
    f.b('WinGlass', (.5, 3.4, 3.8), (x + side * .12, y, z), glow, mat='SmoothPlastic', shadow=False)
    f.b('WinBar', (.5, 3.5, .35), (x + side * .2, y, z), trim, mat='Plastic', shadow=False)
    f.b('WinSill', (1.2, .5, 5.8), (x + side * .3, y - 2.4, z), S.WOOD_LIGHT, mat='Plastic', shadow=False)


# ---------------------------------------------------------------- 1 smithy
def smithy(k):
    f = Frame(k, (-44, 0, 574), rot_matrix((0, 90, 0))); terrace(f, 32, 32, S.ORANGE)
    f.b('Floor', (28, .5, 14), (0, .7, -7), S.WOOD, mat='Plastic', tex='planks', c=True)
    # walls: stone below, timber frame above
    f.b('BackWall', (28, 11, 1.4), (0, 6, -13.6), SLATE_B, st=True, c=True)
    for s in (-1, 1):
        f.b('SideWall', (1.4, 4.4, 12), (s * 13.6, 2.7, -7.2), SLATE_A, st=True, c=True)
        f.b('SideWall', (1.2, 6.6, 12), (s * 13.5, 8.2, -7.2), '#f0d9b4', st=True, c=True)
        f.b('SideBeam', (1.7, .8, 12.4), (s * 13.6, 5, -7.2), S.WOOD_DARK, mat='Plastic')
        side_window(f, s * 14.1, 8, -7.2, s)
        for z in (-13.4, -.6): f.b('Post', (2.2, 11.2, 2.2), (s * 13.6, 6, z), S.WOOD, st=True, c=True)
        f.b('PostFoot', (3, 1.6, 3), (s * 13.6, 1.2, -.6), SLATE_C, st=True, c=True)
        f.b('Brace', (4.4, 1, 1), (s * 11.2, 9.6, -.4), S.WOOD_DARK, (0, 0, s * 45), mat='Plastic')
        for y, z in ((3.4, -4),): f.b('StoneChip', (.5, 1.4, 2.6), (s * 14.2, y, z), SLATE_C, mat='Plastic', shadow=False)
    f.b('FrontBeam', (30, 1.6, 1.8), (0, 11, -.5), S.WOOD_DARK, st=True)
    # stepped tile roof with gold ridge
    for i in range(5):
        f.b('Roof', (32 - i * .9, 1.9, 17.6 - i * 3.5), (0, 12.6 + i * 1.8, -6.7), (ROOF_A, ROOF_B)[i % 2], st=True, c=i == 0)
        if i == 0: f.b('RoofLip', (32.4 - i * .9, .5, .5), (0, 11.9 + i * 1.8, -6.7 + 8.95 - i * 1.75), ('#a82620', '#b82c26')[i % 2], mat='Plastic', shadow=False)
    f.b('Ridge', (29, .8, 2), (0, 21.1, -6.7), S.GOLD_DARK, st=True)
    # furnace with hood and chimney
    q = f.at((-8.2, .9, -9.2))
    for s in (-1, 1): q.b('FurnaceSide', (1.8, 5.4, 6.4), (s * 3.1, 2.7, 0), SLATE_C, st=True, c=True)
    q.b('FurnaceTop', (8.6, 1.4, 7), (0, 6, 0), SLATE_B, st=True, c=True)
    q.b('FurnaceBase', (4.6, 1.2, 6.2), (0, .6, 0), INK, mat='Plastic', c=True)
    q.b('FurnaceGlow', (4.5, 4.1, .4), (0, 3.2, -1), '#ff7a1a', mat='Neon', light=('#ff8a3a', 20, 2), shadow=False)
    q.b('Coals', (4, .8, 3), (0, 1.5, 1), '#ff4a1a', mat='Neon', fx='fire', shadow=False)
    for x, z, a in ((-1, 1.6, 20), (.9, 1.9, -30)): q.b('Coal', (1.3, .9, 1.2), (x, 1.9, z), INK, (0, a, 15), mat='Plastic', shadow=False)
    for i in range(3): q.b('Grate', (.35, 1.3, .35), (-1.4 + i * 1.4, 1.7, 3.1), STEEL_D, mat='Plastic', shadow=False)
    q.b('Arch', (4.8, .9, .8), (0, 5, 3.1), S.GOLD_DARK, mat='Plastic', shadow=False)
    for i, (w, h, y) in enumerate(((7, 2, 7.6), (5.4, 2.4, 9.6))): q.b('Hood', (w, h, 5.6 - i), (0, y, -.6), (SLATE_A, SLATE_C)[i], st=True)
    f.b('Chimney', (5, 13, 5), (-8.4, 19.5, -10), SLATE_A, st=True, c=True)
    for y, s, c in ((16.2, 6, SLATE_C), (22.6, 5.6, S.GOLD_DARK), (26, 6.4, SLATE_C)): f.b('ChimneyBand', (s, 1.2, s), (-8.4, y, -10), c, st=True)
    f.b('ChimneyTop', (4, .5, 4), (-8.4, 26.7, -10), INK, mat='Plastic', fx='smoke', shadow=False)
    # wall rack: five swords in different colours
    f.b('RackBoard', (13.4, 7, .5), (5.8, 6.6, -12.7), S.WOOD_DARK, mat='Plastic', tex='planks')
    for y in (4.4, 8.6): f.b('RackRail', (13.8, .5, .7), (5.8, y, -12.3), S.WOOD_LIGHT, mat='Plastic', shadow=False)
    for i, (bl, gu, gr) in enumerate(((STEEL, S.GOLD, S.WOOD_DARK), ('#7ad7ff', S.WHITE, S.NAVY), ('#8dff7a', S.GOLD_DARK, S.WOOD_DARK), ('#c08aff', S.GOLD, VIOLET_D))):
        sword(f.at((1.4 + i * 3, 9.5, -11.8), (0, 0, 180)), 6.2, bl, gu, gr, w=.85)
    f.b('Lamp', (3, .5, 1.2), (4.4, 11, -5), '#ffe3a8', mat='Neon', shadow=False, light=('#ffd9a0', 18, 1.6))
    # counter and smith
    f.b('Counter', (9, 3, 2.6), (4.4, 2.4, -3), S.WOOD, mat='Plastic', tex='planks', c=True)
    f.b('CounterTop', (10, .6, 3.4), (4.4, 4.1, -3), S.WOOD_LIGHT, st=True, c=True)
    for x in (.4, 4.4, 8.4): f.b('CounterBand', (.7, 3, .3), (x, 2.4, -1.6), S.GOLD_DARK, mat='Plastic', shadow=False)
    sword(f.at((1.2, 4.55, -3), (90, 90, 0)), 6, STEEL, S.GOLD, S.RED, w=.9)
    q = f.at((4.8, .95, -6)); keeper(q, S.WHITE, S.NAVY, S.WOOD_DARK)
    q.b('Beard', (1.6, 1.1, .5), (0, 4.4, .65), S.ORANGE, mat='Plastic', shadow=False)
    q.b('Band', (1.6, .35, 1.5), (0, 5.55, 0), S.RED, mat='Plastic', shadow=False)
    # anvil on a log, with a glowing blade, and the quench barrel
    q = f.at((-9.6, .5, 6.4), (0, 25, 0))
    q.cy('Log', 1.9, 1.7, (0, .85, 0), S.WOOD_DARK, c=True, mat='Plastic'); q.cy('LogRing', 1.6, .2, (0, 1.7, 0), S.WOOD_LIGHT, mat='Plastic', shadow=False)
    q.b('AnvilFoot', (2.8, .6, 2), (0, 2.1, 0), STEEL_D, mat='Plastic'); q.b('AnvilNeck', (1.6, .9, 1.2), (0, 2.8, 0), STEEL_D, mat='Plastic')
    q.b('AnvilTop', (4, 1.1, 1.9), (0, 3.7, 0), '#5a6275', st=True, c=True); q.w('AnvilHorn', (1.7, .9, 1.8), (2.8, 3.8, 0), '#5a6275', (180, 90, 0), mat='Plastic')
    sword(q.at((-1.8, 4.4, .1), (90, 90, 0)), 5, '#ff8a2a', STEEL_D, INK, w=.7)
    q.b('HammerGrip', (.35, .35, 2.4), (1.1, 4.5, 1), S.WOOD_LIGHT, mat='Plastic', shadow=False); q.b('HammerHead', (1.5, .9, .9), (1.1, 4.7, -.3), INK, mat='Plastic', shadow=False)
    q = f.at((-13.2, .5, 1.8)); q.cy('Barrel', 1.5, 3.4, (0, 1.7, 0), S.WOOD, c=True, mat='Plastic', tex='planks')
    for y in (.7, 2.7): q.cy('Hoop', 1.62, .4, (0, y, 0), STEEL_D, mat='Plastic', shadow=False)
    q.cy('Water', 1.25, .2, (0, 3.35, 0), '#5ad0ff', shadow=False)
    # free standing rack at the right front
    q = f.at((10.4, .5, 6.4), (0, -25, 0))
    for s in (-1, 1): q.b('StandLeg', (.8, 4.4, 2.4), (s * 3, 2.2, 0), S.WOOD_DARK, mat='Plastic', c=True)
    for y in (.8, 3.4): q.b('StandRail', (6.2, .5, .7), (0, y, -.3), S.WOOD_LIGHT, mat='Plastic')
    for i, c in enumerate((S.BLUE, S.RED, S.GREEN)): sword(q.at((-1.9 + i * 1.9, 6.6, .75), (12, 0, 180)), 6.2, STEEL, S.GOLD, c, w=.95)
    big_sign(f, (0, 14.8, 3), 20, 4.4, 'SWORDS', '#b32a24', studs=4)
    # the giant sword
    f.b('SwordBase', (4.6, 1.4, 4.6), (3, 21.6, -6.7), SLATE_C, st=True); f.b('SwordBase', (3.2, .8, 3.2), (3, 22.6, -6.7), S.GOLD, mat='Plastic')
    with k.group('GiantSword', spin=40, bob=.6):
        q = f.at((3, 24.4, -6.7))
        q.b('Pommel', (1.5, 1.5, 1.5), (0, .2, 0), S.RED, (0, 0, 45), mat='Plastic', fx='sparkle')
        q.b('Grip', (1, 3, 1), (0, 2, 0), S.WOOD_DARK, st=True)
        q.b('Guard', (6, 1.2, 1.6), (0, 3.8, 0), S.GOLD, st=True)
        for s in (-1, 1):
            q.b('GuardTip', (1.2, 1.8, 1.7), (s * 2.9, 4.1, 0), S.GOLD_DARK, mat='Plastic')
            q.b('Edge', (.7, 7, .5), (s * 1.15, 7.8, 0), '#ffffff', mat='Plastic')
            q.w('Tip', (.8, 2.4, 1.5), (s * .75, 12.5, 0), STEEL if s < 0 else '#ffffff', (0, -s * 90, 0), mat='Plastic')
        q.b('Blade', (1.7, 7, .9), (0, 7.8, 0), STEEL, st=True)
        q.b('Fuller', (.5, 6, 1.05), (0, 7.4, 0), S.BLUE, mat='Plastic')
    pad(f, 9.6, 'Swords', S.ORANGE)


# ---------------------------------------------------------------- 2 armoury
def armour(f, col, trim, dark=INK):
    """Suit on a stand, feet at y = 0, about 5.4 high."""
    f.cy('StandFoot', 1.4, .5, (0, .25, 0), S.WOOD_DARK, mat='Plastic', c=True)
    f.b('Skirt', (1.7, 2.2, 1.2), (0, 1.5, 0), trim, mat='Plastic'); f.b('Chest', (2.4, 1.9, 1.4), (0, 3.4, 0), col, mat='Plastic')
    f.b('ChestMark', (.9, .9, .3), (0, 3.5, .62), trim, (0, 0, 45), mat='Plastic', shadow=False)
    for s in (-1, 1): f.b('Shoulder', (1.2, .9, 1.6), (s * 1.6, 4.1, 0), trim, (0, 0, -s * 15), mat='Plastic')
    f.b('Helm', (1.5, 1.5, 1.5), (0, 5.2, 0), col, mat='Plastic'); f.b('Visor', (1.1, .3, .2), (0, 5.2, .72), dark, mat='Plastic', shadow=False)
    f.b('Crest', (.35, .8, 1.6), (0, 6.1, -.1), trim, mat='Plastic', shadow=False)


def castle(k):
    f = Frame(k, (-42, 0, 638), rot_matrix((0, 90, 0))); terrace(f, 28, 28, S.BLUE)
    A, B, C = S.STONE_A, S.STONE_B, S.STONE_C
    f.b('Floor', (24, .5, 14), (0, .7, -6), '#4a68b8', mat='Plastic', tex='tiles', c=True)
    f.b('Carpet', (6, .2, 13), (0, .95, -5.6), S.RED, mat='Plastic', shadow=False)
    f.b('BackWall', (24, 13, 1.4), (0, 7, -12.6), B, st=True, c=True)
    for s in (-1, 1):
        f.b('SideWall', (1.4, 13, 11), (s * 11.6, 7, -7), A, st=True, c=True)
        f.b('SidePlinth', (2, 1.8, 11), (s * 11.6, 1.4, -7), S.STONE_EDGE, st=True)
        f.b('SideBand', (1.9, .9, 11), (s * 11.6, 10.6, -7), S.BLUE, mat='Plastic', shadow=False)
        shield(f.at((s * 12.6, 6.6, -8), (0, s * 90, 0)), S.BLUE if s > 0 else S.RED, s=1.1)
        # front tower
        x = s * 10
        f.b('Tower', (6.4, 17, 6.4), (x, 9, -.4), A, st=True, c=True)
        f.b('TowerFoot', (7.4, 2, 7.4), (x, 1.5, -.4), S.STONE_EDGE, st=True, c=True)
        f.b('TowerBand', (6.9, .8, 6.9), (x, 11.4, -.4), S.GOLD, mat='Plastic')
        f.b('TowerCrown', (7.8, 1.8, 7.8), (x, 17.6, -.4), B, st=True)
        for a in (-1, 1):
            for b in (-1, 1): f.b('Merlon', (2.2, 1.8, 2.2), (x + a * 2.8, 19.4, -.4 + b * 2.8), C, st=True)
        pyramid(f, (x, 18.5, -.4), 6.4, 7, (S.BLUE, '#2f86d0'))
        f.b('FlagPole', (.35, 4.4, .35), (x, 26.6, -.4), S.GOLD, mat='Plastic', shadow=False)
        f.b('Flag', (2.4, 1.5, .2), (x + 1.3, 27.9, -.4), S.RED, mat='Plastic', shadow=False)
        # banner and arrow slit on the tower front, slit on the outside
        f.b('BannerRod', (3.6, .4, .5), (x, 10.2, 3), S.GOLD_DARK, mat='Plastic', shadow=False)
        f.b('Banner', (2.9, 5, .3), (x, 7.5, 2.95), S.BLUE, mat='Plastic', shadow=False)
        f.b('BannerStripe', (.8, 5, .3), (x, 7.5, 3.03), CREAM, mat='Plastic', shadow=False)
        f.b('BannerTail', (2.05, 2.05, .28), (x, 5, 2.95), S.BLUE, (0, 0, 45), mat='Plastic', shadow=False)
        f.b('SlitFrame', (.4, 3.4, 1.8), (x + s * 3.2, 14, -.4), S.STONE_EDGE, mat='Plastic', shadow=False)
        f.b('Slit', (.4, 2.6, .8), (x + s * 3.3, 14, -.4), '#ffe08a', mat='SmoothPlastic', shadow=False)
        f.b('SlitFrame', (1.8, 2.6, .4), (x, 14.4, 2.85), S.STONE_EDGE, mat='Plastic', shadow=False)
        f.b('Slit', (.8, 1.9, .4), (x, 14.4, 2.95), '#ffe08a', mat='SmoothPlastic', shadow=False)
        # stepped arch
        f.b('Arch', (2, 1.5, 3), (s * 5.9, 9.3, -.2), B, st=True)
    # gate head, portcullis teeth, keep roof with battlements
    f.b('GateHead', (13.8, 3.4, 3.2), (0, 11.7, -.2), B, st=True, c=True)
    for i in range(5):
        f.b('Portcullis', (.5, 2.2, .5), (-4 + i * 2, 9.2, -.6), STEEL_D, mat='Plastic', shadow=False)
    f.b('PortcullisBar', (9.8, .45, .3), (0, 9.2, -.6), STEEL_D, mat='Plastic', shadow=False)
    f.b('Roof', (24.8, 1.6, 12), (0, 14.2, -7.2), S.STONE_EDGE, st=True, c=True)
    for i in range(3): f.b('Merlon', (3.4, 2, 1.8), (-7.4 + i * 7.4, 16, -12), C, st=True)
    big_sign(f, (0, 13.6, 3.4), 11.6, 3.8, 'ARMOR', S.NAVY, studs=3)
    # inside: suits on plinths, shields, counter with knight
    for x, c, t, d in ((-4.6, STEEL, S.BLUE, INK), (0, S.GOLD, S.RED, INK), (4.6, '#4fd6e8', S.PURPLE, S.NAVY)):
        f.b('Plinth', (3.8, 1.4, 3.4), (x, 1.6, -8.6), C, st=True, c=True); f.b('PlinthTrim', (4.1, .4, 3.8), (x, 2.4, -8.6), S.GOLD_DARK, mat='Plastic', shadow=False)
        armour(f.at((x, 2.6, -8.6)), c, t, d)
    f.b('Lamp', (3, .5, 3), (0, 12.6, -6.6), S.GOLD, mat='Neon', shadow=False, light=('#ffe3a8', 20, 1.4))
    shield(f.at((9.4, 3.1, 4.9), (-14, -6, 0)), S.RED, s=1.05)
    f.b('ShieldStand', (3.4, 1, 1.6), (9.4, .9, 5.1), S.WOOD_DARK, mat='Plastic', c=True)
    q = f.at((-8.8, .5, 6), (0, 12, 0)); keeper(q, STEEL, STEEL_D, S.BLUE)
    q.b('Helm', (1.8, .8, 1.7), (0, 5.75, 0), STEEL, mat='Plastic', shadow=False)
    q.b('Plume', (.5, 1.1, 1.8), (0, 6.6, -.2), S.RED, mat='Plastic', shadow=False)
    # golden set above the gate
    f.b('SetBase', (5.4, 2.8, 4.4), (0, 16.3, -6), C, st=True); f.b('SetBase', (4, .7, 3.4), (0, 18, -6), S.GOLD_DARK, mat='Plastic')
    with k.group('GoldenArmor', spin=40, bob=.6):
        q = f.at((0, 21.4, -6))
        q.b('Plate', (5.6, 4.4, 3), (0, 2.2, 0), S.GOLD, st=True)
        q.b('Belly', (4.4, 1.6, 2.6), (0, -.5, 0), S.GOLD_DARK, st=True)
        q.b('Neck', (2.8, .8, 2.4), (0, 4.6, 0), S.GOLD_DARK, mat='Plastic')
        q.b('Helm', (3.4, 3, 3.2), (0, 6.7, 0), S.GOLD, st=True)
        q.b('Brow', (3.8, .8, 3.6), (0, 7.6, 0), S.GOLD_DARK, mat='Plastic', shadow=False)
        q.b('Crest', (.9, 2.2, 3.8), (0, 9, 0), S.RED, st=True)
        for z in (-1, 1):
            q.b('Visor', (2.6, .6, .4), (0, 6.6, z * 1.5), INK, mat='Plastic', shadow=False)
            q.b('Jewel', (1.4, 1.4, .5), (0, 2.6, z * 1.5), S.RED, (0, 0, 45), mat='Plastic', shadow=False)
        for s in (-1, 1): q.b('Pauldron', (2.4, 2, 3.4), (s * 3.5, 3.9, 0), S.GOLD, (0, 0, -s * 14), st=True)
    pad(f, 8.9, 'Armors', S.BLUE)


# ---------------------------------------------------------------- 3 magic lab
def coin(f, r=1.7):
    f.cy('Coin', r, .6, (0, 0, 0), S.GOLD_DARK, 'z', mat='Plastic', shadow=False); f.cy('CoinFace', r * .8, .7, (0, 0, 0), S.GOLD, 'z', mat='Plastic', shadow=False)
    f.b('CoinMark', (r * .3, r * 1.1, .85), (0, 0, 0), CREAM, mat='Plastic', shadow=False)


def star(f, r=2.0, col='#c4ecff', t=.7):
    for i in range(5):
        q = f.at((0, 0, 0), (0, 0, 72 * i))
        for s in (-1, 1): q.w('Star', (t, r * .66, r * .34), (s * r * .17, r * .67, 0), col, (0, -s * 90, 0), mat='Plastic', shadow=False)
    f.cy('StarCore', r * .47, t * 1.02, (0, 0, 0), col, 'z', mat='Plastic', shadow=False)


def clover(f, r=1.8, col='#4be03a'):
    for i in range(4):
        q = f.at((0, 0, 0), (0, 0, 90 * i))
        for s in (-1, 1): q.cy('Leaf', r * .28, .6 + .04 * s, (s * r * .17, r * .72, 0), col, 'z', mat='Plastic', shadow=False)
    f.b('Leaf', (r * .75, r * .75, .55), (0, 0, 0), col, (0, 0, 45), mat='Plastic', shadow=False)
    f.b('Stem', (r * .2, r * 1.1, .4), (r * .5, -r * .95, 0), '#2f9a2a', (0, 0, 28), mat='Plastic', shadow=False)


def lab(k):
    f = Frame(k, (-72, 0, 623), rot_matrix((0, 90, 0))); terrace(f, 28, 28, VIOLET_L)
    f.b('Floor', (26, .5, 13), (0, .7, -7), VIOLET_D, mat='Plastic', tex='tiles', c=True)
    # wizard tower
    f.b('Tower', (14, 19, 9), (0, 10, -8.6), VIOLET, st=True, c=True)
    f.b('TowerFoot', (15.2, 2.4, 10.2), (0, 1.7, -8.6), VIOLET_D, st=True, c=True)
    f.b('TowerCrown', (16, 1.6, 10.6), (0, 20, -8.3), S.GOLD, st=True)
    for s in (-1, 1):
        f.b('TowerEdge', (1.4, 17, 1.4), (s * 7, 11, -4.2), VIOLET_L, st=True)
        side_window(f, s * 7.05, 14.4, -8.6, s, '#7af0ff', S.GOLD_DARK)
        # low wings carry the outer tubes
        f.b('Wing', (6, 10, 8), (s * 10, 5.8, -8.8), VIOLET_D, st=True, c=True); f.b('WingRoof', (7.2, 1.2, 9.2), (s * 10.2, 11.4, -8.6), S.TEAL, st=True)
        # gear on the outside wall
        if s < 0: continue
        q = f.at((s * 13.2, 6.2, -8.8), (0, s * 90, 0))
        for i in range(4): q.b('GearTeeth', (5.4, 1.1, .5), (0, 0, 0), S.GOLD_DARK, (0, 0, 45 * i), mat='Plastic', shadow=False)
        q.cy('Gear', 2.1, .7, (0, 0, .05), S.GOLD, 'z', mat='Plastic', shadow=False); q.cy('GearHub', .9, .9, (0, 0, .1), VIOLET_D, 'z', mat='Plastic', shadow=False)
    for i, (w, d, h, y) in enumerate(((14, 9.2, 2.2, 21.8), (11, 7.4, 2.4, 24), (8, 5.8, 2.6, 26.4), (5, 4.2, 2.8, 29))): f.b('Hat', (w, h, d), (0, y, -8.3 + (0, 0, .2, .6)[i]), (VIOLET_D, VIOLET)[i % 2], st=True)
    for x, y, z in ((-4, 21.9, -3.6), (2.6, 24.1, -4.5), (-1.6, 26.5, -5.1)): f.b('HatStar', (1.1, 1.1, .3), (x, y, z), S.GOLD, (0, 0, 45), mat='Plastic', shadow=False)
    f.cy('CrystalCup', 1.7, .8, (0, 30.6, -7.7), S.GOLD, mat='Plastic', fx='wisps')
    with k.group('LabCrystal', spin=50, bob=.6): gem(f.at((0, 35, -7.7)), 3.6, 6.6, ('#5ff2e0', '#2fd3c0'))
    # tube machine
    f.b('Machine', (26, 2.8, 6.4), (0, 2.2, -.8), S.NAVY, st=True, c=True); f.b('MachineTop', (26.8, .7, 7.2), (0, 3.9, -.8), S.GOLD, st=True, c=True)
    f.b('MachineFoot', (27, .7, 7.4), (0, .8, -.8), S.NAVY_DARK, mat='Plastic', c=True)
    data = ((-8.8, 'MONEY', '#3fe05a', '#1d8f35', 'TubeMoney'), (0, 'EXP', '#3fa8ff', '#1f5fc0', 'TubeExp'), (8.8, 'LUCK', '#ffd83a', '#b8860f', 'TubeLuck'))
    for x, text, c, d, g in data:
        z = -.8
        f.cy('TubeRing', 3.4, .8, (x, 4.5, z), d, mat='Plastic', c=True); f.cy('TubeRing', 3.4, .8, (x, 12.4, z), d, mat='Plastic')
        f.cy('TubeCap', 2.6, .9, (x, 13.2, z), S.GOLD, mat='Plastic')
        f.cy('Tube', 2.9, 7.2, (x, 8.4, z), c, mat='Glass', alpha=.8, c=True, shadow=False)
        f.cy('Liquid', 2.6, 1.1, (x, 5.35, z), c, mat='Neon', shadow=False, light=('#cfe4ff', 18, 1.2) if x == 0 else None)
        for i, (a, y) in enumerate(((.6, 6.9),)): f.ball('Bubble', .3 - .04 * i, (x + 2 * math.cos(a), y, z + 2 * math.sin(a)), CREAM, shadow=False)
        f.b('LabelFrame', (6.6, 2.2, .4), (x, 2.3, 2.5), S.GOLD_DARK, mat='Plastic', shadow=False)
        f.sign('Label', (6, 1.7, .4), (x, 2.3, 2.6), text, d)
        with k.group(g, spin=60, bob=.3): {'MONEY': coin, 'EXP': star, 'LUCK': clover}[text](f.at((x, 8.9, z)))
    for x in (-4.4, 4.4):  # bolted pillars between the tubes
        f.b('Pillar', (1.4, 9, 1.6), (x, 8.6, -1), VIOLET_L, st=True); f.b('PillarGem', (.8, .8, .5), (x, 8.4, 0), S.TEAL, (0, 0, 45), mat='Neon', shadow=False)
    big_sign(f, (0, 16.9, .4), 21, 4.2, 'UPGRADES', VIOLET_D, studs=4)
    for s in (-1, 1): f.b('SignProp', (1.2, 4, 1.2), (s * 4.4, 14, -.8), S.GOLD_DARK, mat='Plastic')
    # wizard on the terrace
    q = f.at((-11.9, .5, 7), (0, 18, 0)); keeper(q, VIOLET, VIOLET_D, S.TEAL)
    q.b('Beard', (1.3, 1.5, .4), (0, 4.1, .75), CREAM, mat='Plastic', shadow=False); q.b('HatBrim', (2.6, .4, 2.6), (0, 5.9, 0), VIOLET_D, mat='Plastic')
    q.b('HatMid', (1.6, 1, 1.6), (0, 6.5, 0), VIOLET, mat='Plastic', shadow=False); q.b('HatTip', (.9, 1.2, .9), (.2, 7.5, 0), VIOLET, (0, 0, -14), mat='Plastic', shadow=False)
    pad(f, 8.6, 'Upgrades', VIOLET_L)


# ---------------------------------------------------------------- 4 premium stall
def stall(k):
    f = Frame(k, (44, 0, 630), rot_matrix((0, -90, 0))); terrace(f, 32, 32, S.PINK)
    f.b('Floor', (28, .5, 14), (0, .7, -7), CREAM, mat='Plastic', tex='tiles', c=True)
    f.b('BackWall', (26, 12, 1.2), (0, 6.6, -13.4), CANDY_D, st=True, c=True)
    for s in (-1, 1):
        for i in range(4): f.b('SideStripe', (1.2, 12 - .02 * (i % 2), 3), (s * 13, 6.6, -11.5 + i * 3), (CANDY, CREAM)[i % 2], st=True, c=True)
        f.b('SideTrim', (1.7, .8, 12.6), (s * 13, 1.4, -7), S.GOLD, mat='Plastic', shadow=False)
        shieldx = f.at((s * 13.7, 7, -7), (0, s * 90, 0))  # gold framed gem on the side wall
        shieldx.b('GemFrame', (4.4, 4.4, .4), (0, 0, 0), S.GOLD, (0, 0, 45), mat='Plastic', shadow=False)
        shieldx.b('GemFace', (3.2, 3.2, .5), (0, 0, .1), '#6fe3ff', (0, 0, 45), mat='Plastic', shadow=False)
        for i in range(5): f.cy('CandyPost', 1 + .02 * (i % 2), 2.4, (s * 13, 1.9 + i * 2.4, 1), (CREAM, S.RED)[i % 2], mat='Plastic', c=True)
        f.cy('PostFoot', 1.6, .8, (s * 13, .9, 1), S.GOLD, mat='Plastic'); f.ball('PostBall', 1.4, (s * 13, 13.4, 1.2), S.GOLD, mat='Plastic')
    # striped awning: tilted strips with scalloped drops
    for i in range(9):
        x, c = (i - 4) * 3.2, (CANDY, CREAM)[i % 2]
        f.b('Awning', (3.2, .7, 8), (x, 13.4, 1), c, (24, 0, 0), st=True)
        f.b('AwningDrop', (3.2, 1.6, .6), (x, 11.2, 4.7), c, mat='Plastic'); f.cy('AwningEdge', 1.6, .58, (x, 10.45, 4.7), c, 'z', mat='Plastic', shadow=False)
    f.b('AwningGold', (29.2, .5, .8), (0, 12, 4.75), S.GOLD, mat='Plastic', shadow=False)
    f.b('Roof', (28.6, 2, 13), (0, 13.6, -7.8), CANDY_D, st=True, c=True); f.b('RoofTrim', (29.4, .7, 13.8), (0, 14.8, -7.8), S.GOLD, mat='Plastic')
    f.b('RoofStep', (18, 2.2, 9), (0, 16.2, -7.6), CREAM, st=True); f.b('RoofStep', (12, 1.6, 7), (0, 18, -7.6), CANDY, st=True)
    big_sign(f, (0, 18.2, .6), 17, 5.4, 'SHOP', '#8f3ff0', studs=4)
    f.b('SignLeg', (16, 2, 1.4), (0, 14.6, -.6), S.GOLD_DARK, mat='Plastic')
    # counter
    for i in range(5): f.b('Counter', (3.84, 3, 2.6), (-7.68 + i * 3.84, 2.4, -2), (CREAM, CANDY)[i % 2], mat='Plastic', c=True)
    f.b('CounterTop', (20.6, .7, 3.8), (0, 4.2, -2), S.GOLD, st=True, c=True); f.b('CounterFoot', (20, .6, 3), (0, 1.2, -2), S.GOLD_DARK, mat='Plastic', shadow=False)
    # shelves with gems, chests and presents
    f.b('ShelfBack', (22, 7.4, .4), (0, 8, -12.7), S.PURPLE, mat='Plastic')
    for y in (5, 7.9): f.b('Shelf', (22, .5, 2.4), (0, y, -11.8), S.GOLD, mat='Plastic')
    cols = ('#6fe3ff', '#ff5f6e', '#7dff6a', '#ffd83a', '#c08aff')
    for i in range(5):
        q = f.at((-8.8 + i * 4.4, 8.05, -11.6)); q.b('GemBox', (1.7, 1.7, 1.7), (0, 1.35, 0), cols[i], (45, 0, 35), mat='Plastic', shadow=False)
        a, b = cols[(i + 2) % 5], (CREAM, S.GOLD)[i % 2]
        q = f.at((-8.8 + i * 4.4, 5.25, -11.6)); q.b('ShelfGift', (2, 1.8, 1.8), (0, .9, 0), a, mat='Plastic', shadow=False); q.b('ShelfRibbon', (.5, 1.95, 1.95), (0, .95, 0), b, mat='Plastic', shadow=False)
    q = f.at((0, .95, -5.4)); keeper(q, CANDY, S.PURPLE, CREAM)
    q.b('TopHat', (2.3, .35, 2.2), (0, 5.85, 0), S.PURPLE, mat='Plastic', shadow=False); q.b('TopHat', (1.5, 1.6, 1.5), (0, 6.7, 0), S.PURPLE, mat='Plastic'); q.b('HatBand', (1.6, .4, 1.6), (0, 6.2, 0), S.GOLD, mat='Plastic', shadow=False)
    f.b('Lamp', (8, .4, 1.6), (0, 12.3, -5), '#fff2b0', mat='Neon', shadow=False, light=('#ffd9ee', 22, 1.4))
    # goods on the counter
    q = f.at((-6.4, 4.55, -2)); q.b('Chest', (3, 1.4, 2), (0, .7, 0), S.WOOD, mat='Plastic', shadow=False); q.b('ChestLid', (3.1, .5, 2), (0, 2, -.9), S.WOOD, (-65, 0, 0), mat='Plastic', shadow=False); q.b('ChestGold', (2.6, .7, 1.6), (0, 1.35, 0), S.GOLD, mat='Plastic', shadow=False, fx='sparkle')
    # presents and lollipops round the terrace
    gift(f, (-11, .5, 8), 4.2, S.PURPLE, S.GOLD, 14); 
    gift(f, (11.4, .5, 8.4), 3.6, S.RED, CREAM, -20); gift(f, (12.4, .5, 4.4), 2.6, S.GOLD, S.RED, 10)
    # giant gem above the sign
    f.cy('GemCup', 2.6, 1, (0, 19.2, -7), S.GOLD, mat='Plastic')
    with k.group('GiantGem', spin=40, bob=.6): gem(f.at((0, 29, -7)), 9, 13, ('#59dcff', '#2fb4ee'))
    pad(f, 9.4, 'RobuxShop', S.PINK)


# ---------------------------------------------------------------- yards between the shops
def yards(k):
    gift(Frame(k, (65, 0, 640), rot_matrix((0, 0, 0))), (0, 0, 0), 5, S.TEAL, CREAM, 20)


def build(k):
    for n, fn in (('SwordShop', smithy), ('ArmorShop', castle), ('UpgradeShop', lab), ('RobuxShop', stall)):
        with k.group(n): fn(k)
    yards(k)
