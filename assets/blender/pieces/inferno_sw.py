"""Inferno, south west: the dragon graveyard. One straight walk leads through the open jaws of a colossal
dragon skull, under its neck and through the rib cage; the tail curls round a glowing nest."""
import math, random
from mathutils import Matrix, Vector as V
from swarmkit import rot_matrix

BONE, BONE_L, BONE_M, BONE_D = '#cdb88f', '#e2d2ab', '#ad946c', '#7c6549'
ROCK, ROCK_L, ROCK_D = '#40322f', '#5a4540', '#2c2224'
OBS, OBS_L = '#2b2433', '#4b3a5c'
RED, RED_D, HIDE = '#a02c20', '#6b1f1b', '#7a2a22'
LAVA, GOLD, PURPLE = '#ff6a1a', '#ffb52e', '#9a4dff'
WOOD, WOOD_L, CHAR, IRON = '#5b3f30', '#7a5540', '#33282a', '#6a6064'
Z0 = 62  # the axis of the dragon


def euler(R):
    """Rotation matrix -> Part.Orientation (degrees), the inverse of rot_matrix."""
    return tuple(math.degrees(a) for a in (math.asin(max(-1, min(1, -R[1][2]))), math.atan2(R[0][2], R[2][2]), math.atan2(R[1][0], R[1][1])))


def basis(y, ref=(0, 0, 1)):
    """Rotation whose local Y is y and whose local Z is close to ref."""
    y = V(y).normalized(); x = y.cross(V(ref))
    if x.length < 1e-3: x = y.cross(V((1, 0, 0)))
    x.normalize(); z = x.cross(y)
    return Matrix((x, y, z)).transposed()


class Frame:
    """Local coordinates for a prop: origin and rotation."""
    def __init__(self, k, o, rot=(0, 0, 0), parent=None):
        R, o = rot_matrix(rot), V(o)
        if parent: o, R = parent.p(o), parent.R @ R
        self.k, self.o, self.R = k, o, R

    def p(self, q): return self.o + self.R @ V(q)

    def __call__(self, f, name, size, pos, rot=(0, 0, 0), **kw):
        return getattr(self.k, f)(name, size, tuple(self.p(pos)), rot=euler(self.R @ rot_matrix(rot)), **kw)

    def cyl(self, name, r, l, pos, axis='y', rot=(0, 0, 0), **kw):
        return self.k.cyl(name, r, l, tuple(self.p(pos)), axis=axis, rot=euler(self.R @ rot_matrix(rot)), **kw)

    def seg(self, name, a, b, r, **kw): return seg(self.k, name, self.p(a), self.p(b), r, **kw)


def seg(k, name, a, b, r, ext=.25, **kw):
    a, b = V(a), V(b); d = b - a
    return k.cyl(name, r, d.length + 2 * ext, tuple((a + b) / 2), rot=euler(basis(d)), **kw)


def beam(k, name, a, b, w, t, ref=(0, 0, 1), ext=0, shape='box', **kw):
    """Box (or wedge) from a to b: w across, t along ref."""
    a, b = V(a), V(b); d = b - a
    return getattr(k, shape)(name, (w, d.length + 2 * ext, t), tuple((a + b) / 2), rot=euler(basis(d, ref)), **kw)


def chain(k, name, pts, r0, r1, color=BONE, tip=None, **kw):
    """Tapering curved bone through pts."""
    n = len(pts) - 1
    for i in range(n):
        r = r0 + (r1 - r0) * i / max(1, n - 1)
        seg(k, name, pts[i], pts[i + 1], r, ext=r * .22, color=tip if tip and i == n - 1 else color, **kw)


def tri(k, name, a, b, c, t, **kw):
    """Any triangle, from two wedges."""
    p = [V(a), V(b), V(c)]
    i = max(range(3), key=lambda i: (p[(i + 1) % 3] - p[(i + 2) % 3]).length)
    T, Q, S = p[i], p[(i + 1) % 3], p[(i + 2) % 3]
    u = (S - Q).normalized(); P = Q + u * (T - Q).dot(u)
    for e in (Q, S):
        if (e - P).length < .1 or (T - P).length < .1: continue
        y, z = (T - P).normalized(), -(e - P).normalized()
        k.wedge(name, (t, (T - P).length, (e - P).length), tuple((e + T) / 2), rot=euler(Matrix((y.cross(z), y, z)).transposed()), **kw)


def rock(k, rnd, x, z, w, h, d, color=None):
    k.box('Basalt', (w, h, d), (x, h / 2 - .15, z), (rnd.uniform(-5, 5), rnd.uniform(-25, 25), rnd.uniform(-5, 5)), color=color or rnd.choice((ROCK, ROCK_L, ROCK)), mat='Slate')


def spike(k, x, z, w, h, lean, yaw, color=OBS, edge=OBS_L):
    """Obsidian blade: a leaning shaft with a cut tip and a lighter facet."""
    f = Frame(k, (x, -.4, z), (lean, yaw, 0))
    b = h * .62
    f('box', 'Obsidian', (w, b, w * .8), (0, b / 2, 0), color=color, mat='Glass')
    f('corner', 'ObsidianTip', (w, h - b, w * .8), (0, b + (h - b) / 2, 0), color=edge, mat='Glass')
    f('box', 'Facet', (w * .3, b * .96, .16), (-w * .22, b * .48, -w * .4), color=edge, shadow=False)


def egg(k, x, y, z, s, tilt, yaw, color='#8e2f26'):
    f = Frame(k, (x, y, z), (tilt, yaw, 0))
    for r, h, c in ((1.5, 1.4, color), (1.28, 2.25, color), (.92, 3.1, '#b5482f')):
        k.ball('Egg', r * s, tuple(f.p((0, h * s, 0))), color=c)
    f('box', 'EggCrack', (.22 * s, 1.5 * s, .3 * s), (.1, 1.9 * s, -1.36 * s), (12, 0, 24), color=GOLD, mat='Neon', shadow=False)
    f('box', 'EggCrack', (.2 * s, 1.1 * s, .3 * s), (.42 * s, 2.7 * s, -1.05 * s), (24, 0, -34), color=LAVA, mat='Neon', shadow=False)


def banner(k, x, z, yaw, h=15, w=5, l=8, lean=0, torn=True):
    f = Frame(k, (x, 0, z), (0, yaw, lean))
    k.box('BannerFoot', (2.4, 1.1, 2.4), (x, .5, z), (0, yaw + 20, 0), color=ROCK_L, mat='Slate')
    f.cyl('Pole', .3, h, (0, h / 2, 0), color=WOOD)
    f.cyl('Crossbar', .22, w + 1.4, (0, h - 1.2, -.35), 'x', color=WOOD_L)
    f('wedge', 'PoleTip', (.7, 2, .5), (0, h + .9, 0), color=GOLD)
    y = h - 1.4 - l / 2
    f('box', 'Banner', (w, l, .16), (0, y, -.5), color=RED)
    for s in (-1, 1): f('box', 'BannerHem', (.35, l, .22), (s * (w / 2 - .3), y, -.5), color=GOLD if s < 0 else GOLD, shadow=False)
    f('wedge', 'BannerTail', (.16, w / 2, 2.4), (-w / 4, y - l / 2 - 1.2, -.5), (90, 0, 90) if 0 else (0, 0, 0), color=RED) if 0 else None
    a, b, c, m = (-w / 2, y - l / 2, -.5), (w / 2, y - l / 2, -.5), 2.6, (0, y - l / 2, -.5)
    tri(k, 'BannerTail', f.p(a), f.p(m), f.p((-w / 2 + .3, y - l / 2 - c, -.5)), .16, color=RED)
    tri(k, 'BannerTail', f.p(m), f.p(b), f.p((w / 2 - .3, y - l / 2 - c * (.55 if torn else 1), -.5)), .16, color=RED)
    # emblem: a horned skull
    f('box', 'Emblem', (1.7, 1.5, .12), (0, y + .8, -.64), color=BONE_L, shadow=False)
    f('box', 'Emblem', (1, 1.5, .12), (0, y - .5, -.64), color=BONE_L, shadow=False)
    for s in (-1, 1):
        f('box', 'EmblemHorn', (.45, 1.9, .12), (s * 1.25, y + 2, -.65), (0, 0, -s * 28), color=BONE_L, shadow=False)
        f('box', 'EmblemEye', (.5, .4, .1), (s * .45, y + .75, -.72), (0, 0, s * 20), color=RED_D, shadow=False)


def tree(k, rnd, x, z, h, yaw):
    """Burnt tree: a crooked trunk, bare forked branches and a glowing split."""
    f = Frame(k, (x, 0, z), (0, yaw, 0))
    p = [(0, -.3, 0), (.5, h * .32, .2), (-.3, h * .6, .1), (.9, h * .86, -.4)]
    for i, r in enumerate((1.05, .8, .55)): f.seg('BurntTrunk', p[i], p[i + 1], r, color=CHAR, mat='Wood')
    f.seg('BurntTop', p[3], (2.2, h, -.6), .28, color=CHAR, mat='Wood')
    for (a, b, c, r) in (((.4, h * .36, .2), (4, h * .55, .8), (5, h * .74, .6), .42), ((-.2, h * .55, 0), (-3.4, h * .72, -.6), (-3.8, h * .92, -.4), .36), ((.4, h * .72, -.2), (1, h * .84, -3), (.7, h * .98, -4), .26)):
        f.seg('BurntBranch', a, b, r, color=CHAR, mat='Wood'); f.seg('BurntBranch', b, c, r * .6, color=CHAR, mat='Wood')
    for q, r in ((40, 0), (170, 0), (280, 0)):
        a = math.radians(q); f.seg('Root', (0, 1.3, 0), (2.1 * math.cos(a), -.1, 2.1 * math.sin(a)), .42, color=CHAR, mat='Wood')
    f('box', 'EmberSplit', (.25, h * .2, .2), (.25, h * .2, -.92), (3, 0, -4), color=LAVA, mat='Neon', shadow=False)


def sword(k, x, z, yaw, lean, s=1):
    f = Frame(k, (x, 0, z), (lean, yaw, 0))
    f('box', 'OldBlade', (.6 * s, 3.4 * s, .16), (0, 1.5 * s, 0), color='#8d8488', mat='Metal')
    f('box', 'OldGuard', (2 * s, .35, .45), (0, 3.3 * s, 0), color=GOLD if s > 1 else '#8a5a2e', mat='Metal')
    f.cyl('OldGrip', .17, 1.3 * s, (0, 4 * s, 0), color=RED_D)


def shield(k, x, z, yaw, y=.3, tilt=8):
    f = Frame(k, (x, y, z), (tilt, yaw, 0))
    f.cyl('OldShield', 1.5, .25, (0, 0, 0), color=RED_D, shadow=False)
    f.cyl('OldShieldRim', 1.05, .3, (0, .06, 0), color=IRON, shadow=False)
    f.cyl('OldShieldBoss', .4, .5, (0, .12, 0), color='#a88a4a', shadow=False)


def loose_bone(k, x, z, l, yaw, r=.42, color=BONE_M):
    f = Frame(k, (x, r + .05, z), (0, yaw, 0))
    f.cyl('Bone', r, l, (0, 0, 0), 'x', color=color)
    for s in (-1, 1): k.ball('BoneEnd', r * 1.45, tuple(f.p((s * l / 2, .12, .15 * s))), color=color)


def crack(k, pts, w, y=.17):
    """Glowing fissure with a dark crust."""
    for i in range(len(pts) - 1):
        a, b = V((pts[i][0], 0, pts[i][1])), V((pts[i + 1][0], 0, pts[i + 1][1])); d = b - a; m = (a + b) / 2
        yaw = math.degrees(math.atan2(d.x, d.z)); e = .031 * (i % 2)
        k.box('Crust', (w * 2.4, .1, d.length + w * .8), (m.x, y - .05 + e, m.z), (0, yaw, 0), color=ROCK_D, mat='Slate', shadow=False)
        k.box('LavaCrack', (w * (.8 if i % 2 else 1), .1, d.length + w * .3), (m.x, y + .02 + e, m.z), (0, yaw, 0), color=LAVA, mat='Neon', shadow=False)


def wheel(f, pos, r, rot=(0, 0, 0), broken=False):
    g = Frame(f.k, pos, rot, f)
    n = 8
    for i in range(n - (3 if broken else 0)):
        a = 2 * math.pi * (i + .5) / n; l = 2 * r * math.tan(math.pi / n) + .3
        g('box', 'WheelRim', (.7, .6, l), (0, r * math.cos(a), r * math.sin(a)), (math.degrees(a), 0, 0), color=WOOD_L if i % 2 else WOOD, mat='Wood')
    for i in range(2): g('box', 'Spoke', (.35, 2 * r, .45), (0, 0, 0), (45 + 90 * i, 0, 0), color=WOOD, mat='Wood')
    g.cyl('Hub', .65, 1.1, (0, 0, 0), 'x', color=IRON, mat='Metal')


# ------------------------------------------------------------------ the dragon

def skull(k):
    F = Frame(k, (-48, 0, Z0), (0, -90, 0))      # local -Z = forward (east), local X = south
    U = Frame(k, (0, 10.2, 0), (8, 0, 0), F)     # the upper skull, tipped up at the front
    b = lambda n, s, p, r=(0, 0, 0), c=BONE, sh='box', fr=U, **kw: fr(sh, n, s, p, r, color=c, **kw)
    with k.group('DragonSkull'):
        b('Palate', (18.4, 1, 26), (0, .9, -14.5), c='#5a3a30')
        for i in range(5): b('PalateRidge', (17, .7, .9), (0, .25, -5 - i * 4.4), c=BONE_D, shadow=False)
        b('PalateKeel', (1.4, .8, 23), (0, .15, -14.5), c=BONE_D, shadow=False)
        # muzzle
        b('Muzzle', (17.6, 4.4, 16), (0, 3.5, -19), c=BONE)
        b('MuzzleTop', (12.4, 2.2, 15), (0, 6.5, -18.2), c=BONE_L)
        b('NoseRidge', (4.2, 1.5, 17), (0, 8, -16.6), c=BONE_M)
        b('NoseTip', (15, 5, 2.6), (0, 3.4, -28), c=BONE_L)
        b('NoseTipTop', (10.6, 1.8, 3), (0, 6.6, -26.6), (-14, 0, 0), c=BONE_L)
        for s in (-1, 1):
            b('MuzzleSlope', (4, 1.2, 15), (s * 7.3, 6.2, -18.6), (0, 0, -s * 33), c=BONE)
            b('LipPlate', (2.6, 1.9, 19), (s * 9.5, 1, -18.6), c=BONE_L)
            b('CheekPlate', (1.1, 2.1, 8), (s * 9.2, 4.1, -20.6), (0, 0, 0), c=BONE_M)
            b('Fissure', (.3, .45, 6), (s * 9.7, 4.6, -20.6), (14, 0, 0), c=BONE_D, shadow=False)
            b('Nostril', (3.1, 2, .5), (s * 4.3, 4.1, -29.2), (0, 0, s * 18), c='#2c1516', shadow=False)
            b('NostrilBrow', (4.2, .9, 1.5), (s * 4.4, 5.5, -29.2), (0, 0, s * 18), c=BONE)
            b('NostrilWing', (.9, 2.6, 1.2), (s * 6.5, 3.8, -29.1), (0, 0, s * 10), c=BONE)
            # eye socket: a dark hollow with an ember in it, framed by heavy bone
            b('Socket', (3.4, 5.6, 7.4), (s * 8.4, 4.9, -8), c='#2c1516')
            b('EyeGlow', (.5, 1.5, 3), (s * 10, 4.8, -8.4), (24, 0, 0), c=LAVA, mat='Neon', shadow=False)
            b('EyeCore', (.5, .7, 1.7), (s * 10.12, 4.8, -8.4), (24, 0, 0), c=GOLD, mat='Neon', shadow=False)
            b('Brow', (4.4, 2.2, 12), (s * 10.2, 8.3, -8.2), (-15, 0, -s * 10), c=BONE_L)
            b('BrowSpur', (2.2, 1.5, 5), (s * 11, 10.4, -3.6), (-28, 0, 0), c=BONE_M)
            b('SocketFront', (3.4, 6.4, 2.2), (s * 10, 4.6, -12.6), (-16, 0, 0), c=BONE)
            b('SocketBack', (4, 8, 3), (s * 10.4, 4.6, -3.2), (8, 0, 0), c=BONE)
            b('Cheekbone', (4.2, 2.3, 13), (s * 10.4, 1.3, -7.4), (-3, 0, 0), c=BONE_L)
            b('SkullSide', (2.4, 7.5, 5), (s * 9, 5, -.6), c=BONE_M)
            b('Temple', (1, 4, 2.4), (s * 10.4, 5, .7), c=BONE_D, shadow=False)
            # upper teeth
            for i in range(7):
                l = (2.6, 3.2, 2.4, 3, 2.3, 2.8, 2)[i]
                b('Tooth', (1.2, l, 1.7), (s * 9.5, .1 - l / 2, -25 + i * 2.35), (180, 0, 0), c=BONE_L, sh='wedge')
            chain(k, 'Fang', [U.p(q) for q in ((s * 8.8, 1.2, -27.6), (s * 9.3, -2, -28.1), (s * 9.2, -4.6, -27.6), (s * 9, -6.4, -26.4))], 1.15, .45, BONE_L)
            for i in (-1, 1): b('FrontTooth', (1.3, 2.3, 1.1), (s * 4 + i * 1.4, -.2, -28.4), (180, 0, 0), c=BONE_L, sh='wedge')
            # horns
            chain(k, 'Horn', [U.p(q) for q in ((s * 6.8, 10, -2), (s * 9.6, 14.2, 2), (s * 12, 16.6, 7), (s * 13, 20, 11.6), (s * 12.4, 24.8, 14), (s * 11, 29, 14.4))], 2.2, .6, BONE_M, tip=BONE_L)
            k.cyl('HornRing', 2.6, 1.1, tuple(U.p((s * 7.4, 10.9, -1.1))), rot=euler(basis(U.R @ V((s * 2.8, 4.2, 4)))), color=BONE_D)
            k.cyl('HornRing', 2.35, .7, tuple(U.p((s * 9.4, 13.9, 1.7))), rot=euler(basis(U.R @ V((s * 2.8, 4.2, 4)))), color=BONE_D)
            chain(k, 'CheekHorn', [U.p(q) for q in ((s * 11, 2.6, -2), (s * 14, 2.8, 2), (s * 15.6, 4.4, 5.6), (s * 15.8, 6.8, 8))], 1.25, .4, BONE_M, tip=BONE_L)
            # the lower jaw: hinge, bar, teeth
            b('JawHinge', (4.2, 11.4, 5.4), (s * 10.3, 5.4, -3.2), (-6, 0, 0), c=BONE, fr=F)
            b('JawHingeCap', (4.9, 2.4, 6.2), (s * 10.4, 9.6, -3.2), c=BONE_L, fr=F)
            b('JawCorner', (3.6, 5, 5), (s * 10.2, 2.6, -7.6), (0, 0, 0), c=BONE_M, sh='wedge', fr=F, ) if 0 else None
            b('JawSlope', (3.6, 4.4, 6), (s * 10.2, 4.9, -8.3), c=BONE_M, sh='wedge', fr=F)
            b('JawBar', (3.4, 3.2, 21), (s * 10.1, 1.3, -16), c=BONE, fr=F)
            b('JawRim', (3.9, .9, 20), (s * 10.1, 3, -17), c=BONE_L, fr=F)
            b('JawKeel', (4.1, 1, 22), (s * 10.2, .4, -15.6), c=BONE_D, fr=F)
            for i in range(6):
                l = (3.4, 2.4, 3, 2.2, 2.6, 1.8)[i]
                b('Tooth', (1.2, l, 1.7), (s * 9.9, 3.4 + l / 2, -25.6 + i * 2.6), c=BONE_L, sh='wedge', fr=F)
        # brain case
        b('BrainCase', (15.6, 9, 12), (0, 5.6, -5.4), c=BONE)
        b('Forehead', (11.6, 2.6, 12), (0, 10.4, -5.4), (-6, 0, 0), c=BONE_L)
        b('Occiput', (14, 8, 2.2), (0, 6.6, 1.2), c=BONE_M)
        for i in range(4):
            h = (2.4, 3.4, 4.4, 3.8)[i]
            b('Crest', (1.3, h, 2.8), (0, (9.3, 10.4, 12.4, 12.4)[i] + h / 2 - .5, (-15.4, -11.4, -7, -2.4)[i]), c=BONE_M, sh='wedge')
    # the tongue of embers on the floor of the mouth
    crack(k, [(-24, 62.5), (-31, 60.6), (-38, 63), (-45, 61.4)], .7)
    k.box('MouthEmber', (1, .2, 1), (-36, .3, 62), color=GOLD, mat='Neon', shadow=False, light=(LAVA, 26, 1.6), fx='embers')


def vertebra(k, p, d, s, fin=1, wing=1):
    """One vertebra at p, heading d, size s."""
    d = V(d).normalized(); x = d.cross(V((0, 1, 0))).normalized(); u = x.cross(d)
    f = Frame(k, p); f.R = Matrix((x, u, -d)).transposed()   # local -Z = heading
    f.cyl('Vertebra', 1.35 * s, 2.7 * s, (0, 0, 0), 'z', color=BONE)
    f.cyl('Disc', 1.0 * s, 1.6 * s, (0, 0, 2 * s), 'z', color=BONE_D)
    if fin: f('wedge', 'SpineFin', (.8 * s, 3.4 * s * fin, 2.3 * s), (0, (1 + 1.7 * fin) * s, .3 * s), (-10, 0, 0), color=BONE_L)
    if wing: f('box', 'SpineWing', (5.2 * s * wing, .75 * s, 1.5 * s), (0, .35 * s, 0), color=BONE_M)


def curve(pts, n):
    """Catmull-Rom points."""
    P = [V(p) for p in pts]; P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]; m = len(P) - 3; out = []
    for j in range(n + 1):
        t = j * m / n; i = min(int(t), m - 1); t -= i; a, b, c, d = P[i:i + 4]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out


def body(k, rnd):
    top = lambda x: 25.5 + 2.2 * math.cos((x + 82) / 24 * 1.5)
    with k.group('DragonSpine'):
        neck = curve([(-49, 17.6, Z0), (-54, 20.6, Z0), (-59, 24.6, Z0), (-64, top(-64), Z0)], 4)
        for i, p in enumerate(neck[:4]): vertebra(k, p, neck[i] - neck[i + 1], 1.02 + .06 * i, .9)
        for i in range(12):
            x = -64 - i * 3.9; p, q = V((x, top(x), Z0)), V((x - 1, top(x - 1), Z0))
            vertebra(k, p, p - q, 1.22, 1.15 + .35 * math.sin(i / 11 * math.pi), 1)
        # pelvis
        for s in (-1, 1):
            beam(k, 'Pelvis', (-101, 23, Z0 + s * 3), (-110.5, 18, Z0 + s * 8.5), 3.4, 1.6, (0, 1, 0), color=BONE_L)
            beam(k, 'PelvisHook', (-109, 19, Z0 + s * 7.8), (-107, 11.6, Z0 + s * 6), 2.4, 1.4, (1, 0, 0), color=BONE)
    with k.group('DragonTail'):
        t = curve([(-110.5, 20.6, 62.3), (-114, 16.6, 65.6), (-116.3, 11.4, 71.4), (-116.8, 6.4, 78), (-116.6, 3.2, 85), (-116, 2, 92), (-115.2, 1.5, 98), (-114.8, 1.3, 102)], 13)
        for i, p in enumerate(t[:-1]):
            s = 1.12 - .062 * i
            vertebra(k, p, p - t[i + 1], s, 1.0, 0 if i > 9 else .8)
        e = t[-1]
        for a, l in ((0, 4.4), (55, 3), (-55, 3)):
            q = math.radians(a); beam(k, 'TailBlade', e, e + V((math.sin(q) * l * .8, 1 + (a == 0), math.cos(q) * l)), 1.5, .8, (0, 1, 0), shape='wedge', color=BONE_L)
    # ribs
    prof = lambda H: [(10.9, -.3), (13, 5.6), (13.3, 11.6), (11.6, 17.4), (7.4, 22), (1, H - .3)]
    with k.group('DragonRibs'):
        for x in (-65, -71, -77, -95, -101, -107):
            for s in (-1, 1):
                P = [(x + (.4 * i - 1) * .5, y, Z0 + s * w) for i, (w, y) in enumerate(prof(top(x)))]
                for i, r in enumerate((.8, 1, 1.15, 1.25, 1.3)): seg(k, 'Rib', P[i], P[i + 1], r, ext=.28, color=(BONE, BONE, BONE_L)[i % 3])
        for x, n, s in ((-83, 3, 1), (-89, 3, 1), (-83, 2, -1), (-89, 3, -1)):  # snapped ribs over the side exits
            P = [(x, y, Z0 + s * w) for w, y in prof(top(x))][::-1][:n + 1]
            chain(k, 'SnappedRib', P, 1.3, 1, BONE)
            d = (V(P[-1]) - V(P[-2])).normalized()
            beam(k, 'RibBreak', V(P[-1]), V(P[-1]) + d * 1.5, 1.5, 1.3, (1, 0, 0), shape='wedge', color=BONE_D)
        for s in (-1, 1):  # shoulder blades
            tri(k, 'ShoulderBlade', (-60.5, 24.5, Z0 + s * 9), (-72, 21, Z0 + s * 11.4), (-63, 10.8, Z0 + s * 15), .9, color=BONE_L)
            beam(k, 'BladeRidge', (-61, 24.8, Z0 + s * 9.4), (-63.4, 12, Z0 + s * 15.3), 1.1, .9, (0, 0, 1), color=BONE_M)
    # what fills the gaps between the feet of the ribs
    for x0, x1 in ((-79, -63), (-109, -93)):
        for s in (-1, 1):
            z = Z0 + s * 12.4; n = 3
            for i in range(n):
                x = x0 + 5 + 6 * i - (3 if i == 0 else 0) * 0
                if i < 2: rock(k, rnd, x - .2, z + s * .3, 3.6, rnd.uniform(2, 3.2), 3); rock(k, rnd, x + .4, z - s * 1, 2.2, rnd.uniform(1, 1.7), 2, ROCK_L)
                rock(k, rnd, x0 + 2 + 6 * i, z - s * .8, 3, rnd.uniform(1.1, 1.8), 3.4, ROCK)
            k.obstacle((x0 + x1) / 2, z, x1 - x0, 4.6)
    k.obstacle(-114.5, Z0 + 12.4, 11, 4.6)
    k.obstacle(-116, 88.6, 8, 33.2)
    rock(k, rnd, -111, 74.4, 3.4, 3.6, 3.6); rock(k, rnd, -114, 74.8, 3.2, 5, 3.4, ROCK_L); rock(k, rnd, -117.4, 74.6, 3.4, 3.4, 3.6)
    for z, h in ((79, 3), (84.6, 1.6)): rock(k, rnd, -117.6, z, 3, h, 4)


def wings(k):
    w = V((-70, 53, 43))
    with k.group('DragonWing'):
        seg(k, 'WingArm', (-64, 25.5, 58), (-60, 38.5, 49), 1.55, color=BONE); k.ball('WingElbow', 2, (-60, 38.5, 49), color=BONE_M)
        seg(k, 'WingArm', (-60, 38.5, 49), w, 1.2, color=BONE_L); k.ball('WingWrist', 1.75, tuple(w), color=BONE_M)
        chain(k, 'WingClaw', [w, w + V((3, 5, -1)), w + V((3, 9, -3)), w + V((1, 12, -4.4))], .9, .35, BONE_L)
        F = [((-85, 62, 40), (-101, 62, 38)), ((-86, 52.5, 39), (-103, 44, 37)), ((-82, 43, 39.5), (-94, 28, 38)), ((-74, 38, 41.5), (-77, 23.5, 41.5))]
        for m, t in F:
            seg(k, 'WingFinger', w, m, .8, color=BONE); k.ball('WingKnuckle', 1.05, m, color=BONE_M); seg(k, 'WingFinger', m, t, .5, color=BONE_L)
        for i in range(3):
            (a, c), (b, d) = [[V(p) for p in q] for q in F[i:i + 2]]
            kw = dict(color=(HIDE, RED_D, HIDE)[i])
            tri(k, 'WingSkin', w, a, b, .2, **kw)
            tri(k, 'WingSkin', a, b, a.lerp(c, .8), .2, **kw)
            e = b.lerp(d, .75); tri(k, 'WingSkin', b, e, a.lerp(c, .8).lerp(b, .62), .2, **kw)
    # the other wing has fallen: a stump on the shoulder, the hand lies flat in the ash
    with k.group('FallenWing'):
        seg(k, 'WingStump', (-64, 25.5, 66), (-61, 34, 72), 1.5, color=BONE)
        beam(k, 'WingBreak', (-61, 34, 72), (-60, 37, 74), 2.2, 2, (1, 0, 0), shape='wedge', color=BONE_D)
        w = V((-72, .75, 84)); k.ball('WingWrist', 1.15, (-72, .3, 84), color=BONE_M)
        F = [((-58, .5, 81.5), (-44, .3, 83)), ((-58, .5, 89), (-44, .3, 94)), ((-63, .5, 95), (-55, .3, 105)), ((-71, .5, 96), (-72, .3, 105))]
        for m, t in F:
            seg(k, 'WingFinger', w, m, .62, color=BONE_M); k.ball('WingKnuckle', .85, (m[0], .35, m[2]), color=BONE_D); seg(k, 'WingFinger', m, t, .42, color=BONE)
        for i in range(3):
            (a, c), (b, d) = [[V((p[0], .1 + .032 * i, p[2])) for p in q] for q in F[i:i + 2]]; o = V((w.x, .1 + .032 * i, w.z))
            kw = dict(color=(RED_D, '#5a2320', RED_D)[i], shadow=False)
            tri(k, 'WingSkin', o, a, b, .1, **kw); tri(k, 'WingSkin', a, b, a.lerp(c, .75), .1, **kw)


# ------------------------------------------------------------------ props

def nest(k, rnd, x, z, R, eggs, big=True):
    k.cyl('NestBase', R, 1.3, (x, .5, z), color=ROCK, mat='Slate')
    k.cyl('NestAsh', R * .82, .5, (x, 1.1, z), color=ROCK_D, mat='Slate')
    k.cyl('NestGlow', R * .5, .2, (x, 1.36, z), color=LAVA, mat='Neon', shadow=False, light=(LAVA, 26, 1.8), fx='embers')
    k.cyl('NestCrust', R * .43, .2, (x, 1.42, z), color='#4a1f18', shadow=False)
    n = 20 if big else 11
    for i in range(n):
        a = 2 * math.pi * i / n + rnd.uniform(-.08, .08); r = R * .86; y = 1.5 + .75 * (i % 2)
        k.cyl('NestBranch', rnd.uniform(.32, .5), R * (.72 if big else .9), (x + r * math.cos(a), y, z + r * math.sin(a)), axis='z',
              rot=(rnd.uniform(-12, 12), -math.degrees(a) + rnd.uniform(-16, 16), 0), color=(CHAR, BONE_M, WOOD)[i % 3])
    for dx, dz, s, t, yw in eggs: egg(k, x + dx, 1.2, z + dz, s, t, yw)


def trebuchet(k, rnd):
    """Broken trebuchet, north west."""
    f = Frame(k, (-108, 0, 24), (0, 62, 0))
    W = dict(mat='Wood')
    with k.group('BrokenTrebuchet'):
        for s in (-1, 1):
            f('box', 'Sill', (1.3, 1.3, 14), (s * 3.6, 1.1, 0), color=WOOD, **W)
            for t in (-1, 1): beam(k, 'Leg', f.p((s * 3.6, 1.4, t * 5.4)), f.p((s * 3.2, 14, t * .5)), 1.1, 1.1, f.R @ V((1, 0, 0)), color=WOOD_L if t > 0 else WOOD, **W)
            f('box', 'Brace', (.7, .9, 6.6), (s * 3.7, 6.2, 0), color=WOOD, **W)
            f('box', 'Bracket', (1.7, 1.9, 2.3), (s * 3.2, 13.9, 0), color=IRON, mat='Metal')
        for z in (-6, 0, 6): f('box', 'CrossSill', (8.4, .9, 1.1), (0, .9 + .02 * z, z), color=WOOD_L, **W)
        f.cyl('Axle', .5, 9, (0, 14, 0), 'x', color=IRON, mat='Metal')
        # arm snapped in the middle
        A = [f.p(q) for q in ((0, 9.4, 6.4), (0, 14, 0), (0, 19.8, -7.6))]
        beam(k, 'Arm', A[0], A[1], 1.5, 1.5, f.R @ V((1, 0, 0)), ext=.4, color=WOOD_L, **W); beam(k, 'Arm', A[1], A[2], 1.2, 1.2, f.R @ V((1, 0, 0)), color=WOOD_L, **W)
        beam(k, 'ArmSplinter', A[2], A[2] + (A[2] - A[1]) * .24, 1.1, 1, f.R @ V((1, 0, 0)), shape='wedge', color='#a0745a', **W)
        for t in (.25, .7): beam(k, 'ArmBand', A[1].lerp(A[2], t), A[1].lerp(A[2], t + .08), 1.5, 1.5, f.R @ V((1, 0, 0)), color=IRON, mat='Metal')
        beam(k, 'FallenArm', f.p((-6.6, 1, -7)), f.p((3, 4.6, -3.6)), 1.1, 1.1, color=WOOD, **W)
        f('box', 'Counterweight', (4.4, 4.2, 4), (0, 6.6, 6.8), (8, 0, 0), color=ROCK_L, mat='Slate')
        for y in (5, 8.2): f('box', 'WeightBand', (4.8, .6, 4.4), (0, y, 6.8 + (6.6 - y) * -.14), (8, 0, 0), color=IRON, mat='Metal')
        wheel(f, (4.9, 2.6, 4.6), 2.5); wheel(f, (-5, 2.6, 4.6), 2.5); wheel(f, (5.6, 1.6, -4.4), 2.5, (0, 0, 62), broken=True)
        k.box('Smoulder', (1.6, .5, 1.6), tuple(f.p((0, 1.6, -1.5))), color=LAVA, mat='Neon', shadow=False, fx=dict(preset='smoke', y=1) if 0 else 'smoke', light=(LAVA, 16, 1))
    k.obstacle(-108, 24, 16, 15)
    tree(k, rnd, -102, 18.6, 17, 200)
    for x, z, s in ((-114.2, 29.4, 3), (-113.6, 18.4, 2.4), (-101.6, 29.6, 2.4)): rock(k, rnd, x, z, s, s * .8, s)


def catapult(k, rnd):
    """Burning catapult, south east, its bucket still up."""
    f = Frame(k, (-25, 0, 98), (0, 152, 0)); X = f.R @ V((1, 0, 0)); W = dict(mat='Wood')
    with k.group('BrokenCatapult'):
        T = Frame(k, (0, 2.3, 0), (0, 0, -7), f)
        for s in (-1, 1):
            T('box', 'Rail', (1.2, 1.4, 12.6), (s * 2.8, .3, 0), color=WOOD, **W)
            T('box', 'RailCap', (1.5, 1.7, .9), (s * 2.8, .3, -6), color=IRON, mat='Metal', shadow=False)
            beam(k, 'Upright', T.p((s * 2.8, .8, -.6)), T.p((s * 2.5, 7.4, -.6)), 1.2, 1.4, X, color=WOOD_L, **W)
            beam(k, 'Strut', T.p((s * 2.8, 1, 4.6)), T.p((s * 2.6, 6.4, -.2)), .8, .8, X, color=WOOD, **W)
        for z in (-4.8, 0, 4.8): T('box', 'Crosstie', (5.4, .9, 1.1), (0, .5, z), color=WOOD_L, **W)
        T('box', 'Lintel', (7.4, 1.3, 1.7), (0, 7.6, -.6), color=WOOD_L, **W)
        T('box', 'Padding', (3, 1.7, 2.1), (0, 7.6, -.6), color=RED, shadow=False)
        T.cyl('Rope', .95, 4.6, (0, 1.4, 1), 'x', color='#a08458')
        a, b = T.p((0, 1.4, 1)), T.p((0, 12.4, .8)); beam(k, 'ThrowArm', a, b, 1.1, 1, X, color=WOOD, **W)
        T.cyl('Bucket', 1.9, .8, (0, 13, .4), 'z', color=IRON, mat='Metal'); T.cyl('BucketFire', 1.45, .5, (0, 13, .05), 'z', color=LAVA, mat='Neon', shadow=False, fx='fire')
        wheel(f, (4.3, 2.5, 4), 2.4); wheel(f, (-4.3, 2.5, 4), 2.4); wheel(f, (-4.3, 2.5, -4), 2.4); wheel(f, (5.4, .9, -4.4), 2.4, (0, 20, 78), broken=True)
        for dx, dz, y in ((-7.2, 1.4, 1.2), (-7.4, -1.6, 1.2), (-7.4, 0, 3)):
            k.ball('Fireshot', 1.35, tuple(f.p((dx + .9, y, dz))), color=ROCK_L)
        for dx, dz, y in ((-7.2, 1.4, 1.2), (-7.4, -1.6, 1.2)): f('box', 'ShotGlow', (2.76, .3, .5), (dx + .9, y + .2, dz), (0, 30, 20), color=LAVA, mat='Neon', shadow=False)
    k.obstacle(-25, 98, 15, 14)


def clusters(k, rnd):
    # obsidian crown with purple veins and a small nest, in view of the arena centre
    for x, z, w, h, l, yw in ((-46, 25, 3.2, 19, 7, 20), (-43, 23, 2.6, 14, -9, 60), (-48.4, 27.6, 2.4, 11, 14, 100), (-44, 28.4, 2, 8, 16, 190), (-48.6, 23, 1.9, 7, 14, 40)):
        spike(k, x, z, w, h, l, yw)
    for x, z, h, yw in ((-41.4, 26, 4.6, 200), (-46.6, 21.6, 3.8, 10), (-42.8, 30, 3, 250)):
        k.corner('Amethyst', (1.3, h, 1.1), (x, h / 2 - .1, z), (8, yw, 6), color=PURPLE, mat='Neon' if h > 4 else 'Glass')
    nest(k, rnd, -38.4, 26.6, 4, ((-.7, .6, .85, 6, 210), (1.1, -.6, .7, 10, 280), (-.3, -1.6, .6, -12, 330)), big=False)
    k.obstacle(-42.5, 25.6, 16, 11)
    # obsidian reef in the south
    for x, z, w, h, l, yw in ((-52, 115.6, 3.8, 24, 6, 200), (-48, 116.6, 3, 17, 10, 150), (-55.6, 116, 2.8, 13, 12, 250), (-49.6, 112.2, 2.2, 8, -10, 20), (-54, 112, 1.9, 6.4, -14, -20)):
        spike(k, x, z, w, h, l, yw)
    k.corner('Amethyst', (1.7, 5, 1.4), (-51.4, 2.4, 111.6), (6, 20, 0), color=PURPLE, mat='Neon')
    k.corner('Amethyst', (1.2, 3.2, 1), (-46.6, 1.5, 113), (6, 80, 8), color=PURPLE, mat='Glass')
    tree(k, rnd, -56.6, 113.4, 15, 40) if 0 else None
    k.obstacle(-52, 114.6, 12, 9.6)


def big_nest(k, rnd):
    x, z = -88, 101.4
    with k.group('DragonNest'):
        nest(k, rnd, x, z, 7.6, ((0, .2, 1.35, 0, 20), (-3, -1.4, 1.05, 14, 75), (2.7, -2, 1.0, 12, 330), (-2, 2.9, .95, -10, 150), (2.6, 2.5, 1.1, 8, 230)))
        for i in range(5):  # tusks standing guard
            a = math.radians(18 + 72 * i); c, s = math.cos(a), math.sin(a); h = (10, 8, 11, 7.5, 9)[i]
            chain(k, 'NestTusk', [(x + c * 7.6, .2, z + s * 7.6), (x + c * 8.4, h * .45, z + s * 8.4), (x + c * 7.6, h * .8, z + s * 7.6), (x + c * 5.6, h, z + s * 5.6)], .95, .4, BONE, tip=BONE_L)
            rock(k, rnd, x + c * 7.9, z + s * 7.9, 2.4, 1.8, 2.4)
    k.obstacle(x, z, 17, 16.8)


def clutter(k, rnd):
    banner(k, -17.5, 45.6, -65, 17, 5.4, 8.5, 2); banner(k, -17.5, 78.4, -115, 17, 5.4, 8.5, -2)
    banner(k, -90, 14.4, -160, 14, lean=5); banner(k, -58, 13.6, 170, 15, lean=-4)
    banner(k, -124, 52, 90 + 180, 15); banner(k, -79, 122, 0, 15, lean=4); banner(k, -18, 116, -30, 14, lean=-5)
    for q in ((-55, 38, 30, 12), (-57, 36.6, 80, -16), (-24, 44, 200, 14), (-68, 116, 10, 18), (-93, 45, 140, -12), (-38, 80.6, 60, 15), (-122, 40, 20, 10)): sword(k, *q, s=1.15)
    for q in ((-53, 36, 20), (-90, 43, 60), (-36.4, 82, 0), (-21, 83, 40), (-66, 118, 10), (-120, 112, 0)): shield(k, *q)
    for q in ((-75, 30, 7, 25), (-71, 33, 4.5, -40), (-92, 66, 6, 70), (-84, 57, 5, -15), (-41, 106, 5, 30), (-126, 88, 7, 80), (-104, 116, 6, 15), (-126, 24, 6, 50)): loose_bone(k, *q)
    crack(k, [(-60, 62), (-68, 60.4), (-75, 63.6), (-84, 61), (-93, 63), (-101, 60.6)], .6)
    crack(k, [(-84, 34), (-78, 38), (-69, 37), (-62, 41)], .55, .16); crack(k, [(-98, 118), (-90, 114), (-80, 116.6), (-72, 113)], .55, .16)
    k.box('RibEmber', (.9, .2, .9), (-86, .33, 61.4), color=GOLD, mat='Neon', shadow=False, light=(LAVA, 30, 1.5), fx='embers')


def build(k):
    rnd = random.Random(66)
    skull(k)
    for s in (-1, 1): k.obstacle(-34, Z0 + s * 10.3, 28.6, 4.6)
    body(k, rnd); wings(k); big_nest(k, rnd); trebuchet(k, rnd); catapult(k, rnd); clusters(k, rnd); clutter(k, rnd)
