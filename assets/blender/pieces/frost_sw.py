"""Frozen harbour (Frost arena, south west): ice-bound sailing ship, broken hull, lighthouse, harbour master's shed, crane, piers."""
import math, random
from mathutils import Matrix, Vector
from swarmkit import rot_matrix

SNOW, PALE, ICE, ICE2, SLATE, SLATE2 = '#f1f7fc', '#cfe3f2', '#a5d3ee', '#7db9e0', '#5b6b80', '#3c485a'
CYAN, DEEP, DEEP2, WARM = '#4fe3ff', '#24508f', '#1a3866', '#ffb055'
WOOD = ('#7d614c', '#725744', '#876a53')
OLD = ('#6d6562', '#7b716b', '#625c5c')
DARK, ROPE, IRON = '#453a37', '#c3ad8a', '#39424f'


def euler(R):
    """Orientation (degrees) of a rotation matrix, order Ry * Rx * Rz."""
    x = math.asin(max(-1, min(1, -R[1][2])))
    return tuple(math.degrees(a) for a in (x, math.atan2(R[0][2], R[2][2]), math.atan2(R[1][0], R[1][1])))


class Frame:
    """Tilted local axes, so that a whole ship can lean."""
    def __init__(s, k, o=(0, 0, 0), rot=(0, 0, 0)):
        s.k, s.o, s.R = k, Vector(o), rot_matrix(rot)

    def put(s, shape, name, size, pos, rot=(0, 0, 0), R=None, **kw):
        M = s.R @ (R if R is not None else rot_matrix(rot))
        return getattr(s.k, shape)(name, size, tuple(s.o + s.R @ Vector(pos)), euler(M), **kw)

    def box(s, *a, **kw): return s.put('box', *a, **kw)
    def wedge(s, *a, **kw): return s.put('wedge', *a, **kw)
    def corner(s, *a, **kw): return s.put('corner', *a, **kw)

    def cyl(s, name, r, l, pos, axis='y', rot=(0, 0, 0), **kw):
        return s.k.cyl(name, r, l, tuple(s.o + s.R @ Vector(pos)), axis, euler(s.R @ rot_matrix(rot)), **kw)

    def beam(s, name, p, q, w, h=None, **kw):
        """Box from p to q; round when h is None."""
        p, q = Vector(p), Vector(q); d = q - p; x = d.normalized()
        up = Vector((0, 1, 0)) if abs(x.y) < .95 else Vector((0, 0, 1))
        z = x.cross(up).normalized(); R = Matrix((x, z.cross(x), z)).transposed()
        m = tuple((p + q) / 2)
        if h is None:
            return s.k.cyl(name, w, d.length, tuple(s.o + s.R @ Vector(m)), 'x', euler(s.R @ R), **kw)
        return s.box(name, (d.length, h, w), m, R=R, **kw)

    def panel(s, name, a, b, c, d, t, grow=.12, **kw):
        """Board through four points: a b along the bottom, c d along the top."""
        a, b, c, d = map(Vector, (a, b, c, d))
        X, Y = ((b + d) - (a + c)) / 2, ((c + d) - (a + b)) / 2
        x = X.normalized(); n = x.cross(Y).normalized(); y = n.cross(x)
        return s.box(name, (max((b - a).length, (d - c).length) + grow, Y.dot(y) + .02, t), tuple((a + b + c + d) / 4),
                     R=Matrix((x, y, n)).transposed(), **kw)


def build(k):
    rnd = random.Random(77)
    W0 = Frame(k)
    U = rnd.uniform

    # ---------------------------------------------------------------- helpers
    def icicles(F, p, q, n, lo=.7, hi=2.2):
        p, q = Vector(p), Vector(q)
        for i in range(n):
            h, m = U(lo, hi), p.lerp(q, (i + U(.2, .8)) / n)
            F.corner('Icicle', (.42, h, .42), (m.x, m.y - h / 2, m.z), (180, U(0, 90), 0), color='#d9f1ff', mat='Ice', shadow=False)

    def shard(x, z, h, w, lean=(0, 0), yaw=None, color=ICE, y=0, glow=False):
        """Ice crystal: a leaning block with a slanted top."""
        yaw = U(0, 360) if yaw is None else yaw
        F = Frame(k, (x, y, z), (lean[0], yaw, lean[1]))
        F.box('IceShard', (w, h * .7, w * .8), (0, h * .35 - .5, 0), color=color, mat='Ice')
        F.wedge('IceTip', (w, h * .42, w * .8), (0, h * .91 - .5, 0), color=SNOW if not glow else color, mat='Ice')
        if glow:
            F.box('IceGlow', (.22, h * .55, .22), (w * .5, h * .3, w * .4), color=CYAN, mat='Neon', shadow=False)

    def crate(x, z, s=3.6, y=0, yaw=0, full=True, color=None, snow=False, h=None):
        h = h or s
        F = Frame(k, (x, y, z), (0, yaw, 0)); c = color or rnd.choice(WOOD); e = s / 2
        F.box('Crate', (s - .3, h - .1, s - .3), (0, h / 2, 0), color=c, mat='Plastic', tex='planks')
        for yy in (.25, h - .25):
            F.box('CrateBand', (s, .5, s), (0, yy, 0), color=DARK)
        if full:
            for a in (-1, 1):
                for b in (-1, 1):
                    F.box('CratePost', (.5, h - 1, .5), (a * (e - .24), h / 2, b * (e - .24)), color=DARK, shadow=False)
        if snow:
            F.box('CrateSnow', (s - .5, .35, s - .5), (.1, h + .17, -.1), (0, 5, 0), color=SNOW, shadow=False)

    def barrel(x, z, y=0, c=None, lying=None, r=1.15, h=3.2):
        F = Frame(k, (x, y + (r + .12 if lying is not None else 0), z), (0, lying or 0, 90 if lying is not None else 0))
        o = 0 if lying is not None else h / 2
        F.cyl('Barrel', r, h, (0, o, 0), color=c or rnd.choice(WOOD), mat='WoodPlanks')
        for d in (-h * .3, h * .3):
            F.cyl('Hoop', r + .1, .34, (0, o + d, 0), color=IRON, mat='Metal', shadow=False)
        F.cyl('BarrelLid', r - .2, .12, (0, o + h / 2 + .03, 0), color=SNOW if lying is None else DARK, shadow=False)

    def lantern(F, p, s=1.0, light=None):
        x, y, z = p
        F.box('LanternGlow', (.6 * s, .85 * s, .6 * s), (x, y, z), color=WARM, mat='Neon', shadow=False, light=light)
        F.box('LanternCap', (1.05 * s, .25 * s, 1.05 * s), (x, y + .55 * s, z), color=IRON, mat='Metal', shadow=False)
        F.box('LanternBase', (.9 * s, .2 * s, .9 * s), (x, y - .5 * s, z), color=IRON, mat='Metal', shadow=False)

    def net(F, a, b, c, d, n, m):
        """Rope net over four corners (a b top, c d bottom)."""
        a, b, c, d = map(Vector, (a, b, c, d))
        for i in range(n + 1):
            F.beam('NetRope', a.lerp(b, i / n), c.lerp(d, i / n), .09, color=ROPE, shadow=False)
        for j in range(1, m + 1):
            F.beam('NetRope', a.lerp(c, j / m), b.lerp(d, j / m), .09, color=ROPE, shadow=False)

    # ---------------------------------------------------------------- hull of a wooden ship
    def hull(F, L, W, H, us, strakes, col, sheer=4, xc=0, rake=4, skip=None, t=.5, rail='#dfe9f2', wales=(1.0,)):
        def shape(u):
            return .84 + .16 * u / .5 if u < .5 else max(.04, (1 - ((u - .5) / .5) ** 2.6)) ** .6

        def pt(u, v, side, off=0):
            x = (u - .5) * L - xc - (1 - v) * rake * max(0, (u - .55) / .45)
            return Vector((x, v * (H + sheer * (2 * u - 1) ** 2), side * (W * shape(u) * (.6 + .4 * max(v, 0) ** .6) + off)))
        for side in (-1, 1):
            for i in range(len(us) - 1):
                for j in range(strakes):
                    if skip and skip(i, j, side):
                        continue
                    v0, v1 = j / strakes, (j + 1) / strakes
                    F.panel('HullPlank', pt(us[i], v0, side), pt(us[i + 1], v0, side), pt(us[i], v1, side), pt(us[i + 1], v1, side),
                            t + .12 * ((i + j) % 2), color=col(i, j), mat='WoodPlanks')
                for v in wales:
                    if skip and skip(i, min(strakes - 1, int(v * strakes)), side):
                        continue
                    F.beam('HullRail', pt(us[i], v, side, .3), pt(us[i + 1], v, side, .3), .7, .55, color=rail, mat='Wood')
        return pt

    # ================================================================ 1. the great ship, bow towards the centre
    S = Frame(k, (-83, -.6, 68), (-5, 0, 3.5))
    L, W, H = 62, 8.4, 12.5
    us = [0, .12, .24, .36, .48, .6, .7, .79, .87, .94, 1]
    cols = lambda i, j: (SLATE2, WOOD[i % 3], WOOD[(i + 1) % 3], DEEP, WOOD[(i + 2) % 3])[j]
    pt = hull(S, L, W, H, us, 5, cols, wales=(.6, .8, 1.0))
    # deck
    for i in range(len(us) - 2):
        a, b = pt(us[i], .86, 1), pt(us[i + 1], .86, 1); w = min(a.z, b.z) + .3
        S.box('Deck', (b.x - a.x + .1, .5, w * 2), ((a.x + b.x) / 2, (a.y + b.y) / 2, 0), (0, 0, math.degrees(math.atan2(b.y - a.y, b.x - a.x))), color=PALE, mat='WoodPlanks')
    # stem, figurehead, bowsprit
    S.beam('Stem', pt(1, -.05, 0) + Vector((-.3, 0, 0)), pt(1, 1.1, 0) + Vector((.2, 0, 0)), 1.3, 1.6, color=DARK, mat='Wood')
    S.beam('Bowsprit', (27, 16.5, 0), (45, 25, 0), .7, color=WOOD[1], mat='Wood')
    S.beam('BowspritCap', (44.2, 24.62, 0), (45.4, 25.19, 0), .9, color=DEEP2)
    S.box('Figurehead', (2, 3.4, 1.6), (31.8, 15.6, 0), (0, 0, -28), color=ICE2, mat='Ice')
    S.wedge('FigureheadHorn', (1.4, 3.6, 2), (33, 18.3, 0), (0, 90, 0), color='#d9f1ff', mat='Ice')
    icicles(S, (33, 18.8, 0), (43, 23.5, 0), 6, 1, 2.6)
    # sterncastle: side walls, windows, stern gallery
    for side in (-1, 1):
        A, B = pt(0, 1, side), pt(.24, 1, side); up = Vector((0, 6, side * -.6))
        S.panel('CastleWall', A, B, A + up, B + up + Vector((0, -.5, 0)), .6, color=WOOD[0], mat='WoodPlanks')
        S.beam('CastleRail', A + up + Vector((-.6, 0, 0)), B + up + Vector((.4, -.5, 0)), 1, .7, color='#dfe9f2', mat='Wood')
        S.beam('CastleSnow', A + up + Vector((-.4, .5, 0)), B + up + Vector((.2, 0, 0)), .8, .4, color=SNOW, shadow=False)
        for u in (.05, .12, .19):
            p = pt(u, 1, side) + Vector((0, 3, side * -.02))
            S.box('CabinFrame', (2.5, 3, .5), tuple(p), (side * -5, 0, 0), color=DEEP2)
            S.box('CabinWindow', (1.8, 2.3, .62), tuple(p), (side * -5, 0, 0), color=WARM, mat='Neon', shadow=False)
            S.box('CabinBar', (.22, 2.3, .74), tuple(p), (side * -5, 0, 0), color=DEEP2, shadow=False)
        # forecastle
        A, B = pt(.79, 1, side), pt(1, 1, side); m = pt(.9, 1, side); up = Vector((0, 2.6, 0))
        for a, b in ((A, m), (m, B)):
            S.panel('Forecastle', a, b, a + up, b + up, .5, color=WOOD[2], mat='WoodPlanks')
            S.beam('ForeRail', a + up, b + up, .9, .5, color='#dfe9f2', mat='Wood')
        # gun ports
        for u in (.3, .4, .5, .6, .69):
            p, q = pt(u, .7, side), pt(u + .02, .7, side); yaw = -math.degrees(math.atan2(q.z - p.z, q.x - p.x))
            F2 = Frame(k, S.o + S.R @ p, euler(S.R @ rot_matrix((0, yaw, 0))))
            F2.box('GunPort', (2, 1.9, .8), (0, 0, 0), color='#181d26')
            F2.box('GunLid', (2.1, .25, 1.6), (0, 1.15, side * .8), (side * -22, 0, 0), color=DEEP, mat='WoodPlanks')
            F2.cyl('GunBarrel', .5, 1.4, (0, -.1, side * .7), 'z', color=IRON, mat='Metal')
        # anchor
        a = pt(.86, .92, side) + Vector((0, 0, side * .7))
        S.beam('AnchorChain', a, a + Vector((0, -3, 0)), .18, color=IRON, mat='Metal')
        S.beam('AnchorShank', a + Vector((0, -3, 0)), a + Vector((0, -7, 0)), .28, color=IRON, mat='Metal')
        S.beam('AnchorStock', a + Vector((-1.2, -3.5, 0)), a + Vector((1.2, -3.5, 0)), .22, color=IRON, mat='Metal')
        for d in (-1, 1):
            S.beam('AnchorArm', a + Vector((0, -7, 0)), a + Vector((d * 1.7, -5.7, 0)), .3, color=IRON, mat='Metal')
    w = pt(0, 1, 1).z
    top0 = pt(0, 1, 1).y
    S.box('Transom', (.7, top0 + 5.6, w * 2 - .6), (-30.9, (top0 + 5.6) / 2, 0), color=WOOD[1], mat='WoodPlanks')
    for y, h, c in ((top0 + 5.8, .9, '#dfe9f2'), (top0 + .3, .9, '#dfe9f2'), (top0 - 5, 2.2, DEEP)):
        S.box('TransomBand', (1.3, h, w * 2 + .3), (-31.1, y, 0), color=c, mat='Wood')
    for z in (-4.6, -1.55, 1.55, 4.6):
        S.box('SternFrame', (.9, 3.8, 2.5), (-31.1, top0 + 3, z), color=DEEP2)
        S.box('SternWindow', (1.05, 3, 1.8), (-31.1, top0 + 3, z), color=WARM, mat='Neon', shadow=False)
        S.box('SternBar', (1.2, .25, 1.9), (-31.1, top0 + 3, z), color=DEEP2, shadow=False)
    S.box('NamePlate', (1.2, 1.7, 8.6), (-31.1, top0 - 2, 0), color=DEEP2)
    k.sign('ShipName', (.3, 1.3, 8), tuple(S.o + S.R @ Vector((-31.85, top0 - 2, 0))), 'NORTH STAR', 'Left', euler(S.R), color=DEEP2, text_color=SNOW)
    S.box('Rudder', (2.4, 8, .8), (-32, 4.5, 0), color=DARK, mat='Wood')
    S.box('CastleDeck', (15, .5, w * 2 - 1.4), (-23.4, top0 + 4, 0), (0, 0, -2), color=PALE, mat='WoodPlanks')
    S.box('CastleFront', (.5, 7, w * 2 - .6), (-16.2, top0 + .6, 0), color=WOOD[2], mat='WoodPlanks')
    lantern(S, (-30.4, top0 + 8.3, 0), 1.7, (WARM, 26, 1.6))
    S.beam('LanternPost', (-30.4, top0 + 5, 0), (-30.4, top0 + 7.5, 0), .3, color=IRON, mat='Metal')

    # masts, yards, torn sails
    def sail(x, yt, yb, wt, wb, n, stripe, holes):
        for i in range(n):
            f0, f1 = i / n * 2 - 1, (i + 1) / n * 2 - 1
            ym, c = (yt + yb) / 2 + .4, DEEP if (i % 2 and stripe) else (SNOW if i % 2 == 0 else PALE)
            m = (wt + wb) / 2; b = 1.7 * (1 - ((f0 + f1) / 2) ** 2) + .6
            S.panel('Sail', (x + b, ym, f0 * m), (x + b, ym, f1 * m), (x, yt, f0 * wt), (x, yt, f1 * wt), .22, 0, color=c, mat='Fabric')
            if i in holes:
                h = U(1.5, 3); S.wedge('SailTatter', (.22, h, (f1 - f0) * m), (x + b, ym - h / 2, (f0 + f1) / 2 * m), (180 if i % 2 else 0, 0, 0 if i % 2 else 180), color=c, mat='Fabric')
                continue
            y2 = yb + U(0, 2.2)
            S.panel('Sail', (x + b * .7, y2, f0 * wb), (x + b * .7, y2, f1 * wb), (x + b, ym, f0 * m), (x + b, ym, f1 * m), .22, 0, color=c, mat='Fabric')
            h = U(1, 3.4); S.wedge('SailTatter', (.22, h, (f1 - f0) * wb), (x + b * .7, y2 - h / 2, (f0 + f1) / 2 * wb), (180 if i % 2 else 0, 0, 0 if i % 2 else 180), color=c, mat='Fabric')

    masts = ((13.5, 52, ((44, 34, 7, 8.5, 4, (1,)), (32.5, 21.5, 9.5, 11, 6, (4,)))),
             (-2, 63, ((54, 43, 7, 9.5, 5, (0, 3)), (41, 25, 11, 13, 7, (2, 5)))),
             (-18, 47, ((40, 28, 7, 8.5, 5, (1, 4)),)))
    for mi, (x, top, sails) in enumerate(masts):
        S.cyl('Mast', .95, top * .62, (x, top * .31, 0), color=WOOD[1], mat='Wood')
        S.cyl('MastTop', .6, top * .4, (x, top * .8, 0), color=WOOD[2], mat='Wood')
        S.cyl('MastBand', 1.2, 1, (x, top * .61, 0), color=IRON, mat='Metal')
        S.box('Pennant', (4.6, 1.5, .2), (x - 2.5, top - 1.2, 0), (0, 12, 6), color=(DEEP, CYAN, DEEP)[mi], mat='Fabric')
        for yt, yb, wt, wb, n, holes in sails:
            S.beam('Yard', (x + .9, yt + .3, -wt - 1.6), (x + .9, yt + .3, wt + 1.6), .42, color=DARK, mat='Wood')
            S.box('YardSnow', (.7, .3, wt * 1.7), (x + .9, yt + .8, .4), color=SNOW, shadow=False)
            sail(x + 1.3, yt, yb, wt, wb, n, mi == 1, holes)
            icicles(S, (x + .9, yt, -wt - 1.4), (x + .9, yt, -wt + 1), 2); icicles(S, (x + .9, yt, wt - 1), (x + .9, yt, wt + 1.4), 2)
        ytop = top * .6
        for side in (-1, 1):  # shrouds with ratlines
            foot = [pt((x + d + 31) / 62, 1, side, .3) for d in (-4.4, -1.4, 1.6)]; head = Vector((x, ytop, side * .9))
            for f in foot:
                S.beam('Shroud', f, head, .11, color=IRON, shadow=False)
            for t in (.18, .36, .54):
                S.beam('Ratline', foot[0].lerp(head, t), foot[2].lerp(head, t), .09, color=ROPE, shadow=False)
    S.cyl('CrowsNest', 2.4, .5, (-2, 41.9, 0), color=DARK, mat='Wood'); S.cyl('CrowsNestRim', 2.7, .5, (-2, 44.4, 0), color=WOOD[0], mat='Wood')
    S.cyl('CrowsNestWall', 2.45, 2.2, (-2, 43.2, 0), color=DEEP2, mat='WoodPlanks')
    for a, b in (((13.5, 50, 0), (44.5, 25, 0)), ((-2, 61, 0), (13.5, 31, 0)), ((-18, 45, 0), (-2, 36, 0)), ((13.5, 31, 0), (36, 21, 0))):
        S.beam('Stay', a, b, .12, color=IRON, shadow=False)
    # jib: triangular sail between foremast and bowsprit
    S.wedge('Jib', (.2, 14, 15), (26.5, 32, 0), (0, -90, 0), color=PALE, mat='Fabric')
    # pressure ridge: ice pushed up round the hull
    for side in (-1, 1):
        for i in range(13):
            x = -111 + i * 4.75 + U(-.6, .6); u = (x + 114) / 62
            reach = 8.6 if u < .72 else 8.6 - (u - .72) * 14
            shard(x, 68 + side * reach, U(2.6, 5.6) + (1.5 if i % 4 == 0 else 0), U(2.4, 3.6), (side * -U(8, 24), U(-14, 14)), U(-18, 18) + (180 if side > 0 else 0),
                  (ICE, ICE2, PALE)[i % 3], glow=i % 4 == 0)
    for x, z, h in ((-51.5, 68, 5), (-52.8, 64.4, 3.6), (-52.5, 71.6, 4.2), (-114, 63, 4), (-114.4, 73, 5), (-115, 68, 3)):
        shard(x, z, h, 3, (U(-8, 8), U(-12, 12)), color=ICE2 if h > 4 else ICE)
    k.obstacle(-83, 68, 65, 22)

    # ================================================================ 2. the broken hull: two halves, run between them
    def wreck(zc, roll, yaw, uu, brk, front):
        F = Frame(k, (-29, -.8, zc), (0, 90 + yaw, 0)); F.R = F.R @ rot_matrix((roll, 0, 2 if front else -2))
        L2 = 60; xc = (84 - zc)
        n = len(uu) - 1
        def skip(i, j, side):
            e = i if front else n - 1 - i   # distance from the break
            return j > (1, 3, 5, 5, 5, 5)[min(e, 5)] - (side > 0) or (e == 2 and j == 3 and side < 0)
        P = hull(F, L2, 6.3, 10.5, uu, 5, lambda i, j: (SLATE2, OLD[i % 3], OLD[(i + 1) % 3], '#4b6f9c', OLD[(i + 2) % 3])[j], sheer=2.5, xc=xc, rake=5, skip=skip, wales=(.6, 1.0), rail=PALE)
        for q, u in enumerate(brk):
            for side in (-1, 1):
                pts = [P(u, v, side, -.5) for v in (0, .3, .62, 1.0 + U(-.1, .12))]
                for a, b in zip(pts, pts[1:]):
                    F.beam('Rib', a, b, .85, .8, color=DARK, mat='Wood')
            F.box('Floor', (.8, .7, 7.6), (P(u, 0, 1).x, .9, 0), color=DARK, mat='Wood')
        F.beam('Keel', (P(uu[0], 0, 1).x, .5, 0), (P(uu[-1], 0, 1).x, .5, 0), 1, 1.1, color=DARK, mat='Wood')
        return F, P
    F, P = wreck(65, 9, 3, [.63, .7, .77, .84, .92, 1], (.635, .69, .75), True)
    F.beam('Stem', P(1, 0, 0), P(1, 1.15, 0), 1.1, 1.3, color=DARK, mat='Wood')
    F.beam('BrokenSprit', (8, 11.5, 0), (15, 16, 0), .5, color=OLD[1], mat='Wood')
    F.box('WreckDeck', (12, .45, 7.4), (2.6, 8.4, 0), (0, 0, 3), color=PALE, mat='WoodPlanks')
    F.cyl('StumpMast', .75, 15, (0, 12, 0), rot=(0, 0, 5), color=OLD[0], mat='Wood')
    F.corner('StumpSplinter', (1.2, 3, 1.2), (-.75, 20.8, 0), (0, 40, 5), color=OLD[2], mat='Wood')
    F, P = wreck(103, -11, -4, [0, .08, .16, .24, .3, .37], (.365, .31, .25), False)
    ww = P(0, 1, 1).z
    F.box('WreckTransom', (.6, 15, ww * 2 - .4), (P(0, 0, 1).x - .1, 7.5, 0), color=OLD[1], mat='WoodPlanks')
    for y, c in ((14.8, PALE), (9, PALE), (5, '#4b6f9c')):
        F.box('WreckBand', (1.2, .8, ww * 2 + .3), (P(0, 0, 1).x - .2, y, 0), color=c, mat='Wood')
    for z in (-3.3, 0, 3.3):
        F.box('WreckWindowFrame', (.9, 3.2, 2.5), (P(0, 0, 1).x - .25, 11.8, z), color=DEEP2)
        F.box('WreckWindow', (1.1, 2.5, 1.8), (P(0, 0, 1).x - .25, 11.8, z), color='#101a2a')
    F.box('WreckDeck', (13, .45, 9.4), (-4.6, 9, 0), (0, 0, -4), color=PALE, mat='WoodPlanks')
    F.cyl('FallenMast', .7, 17, (1.6, 13, .6), rot=(0, 20, -62), color=OLD[0], mat='Wood')
    F.wedge('FallenSail', (.25, 6, 8), (.6, 11.6, 3), (12, 70, 20), color=PALE, mat='Fabric')
    # ice and crystals that fill both open ends
    for zc, s in ((76, 1), (92, -1)):
        for i, (dx, dz, h) in enumerate(((-4.6, -.6, 5.5), (-2, -3, 8), (1.2, -1, 6), (3.8, -2.2, 7.4), (5.6, -.3, 3.6), (-.4, .2, 3))):
            shard(-29 + dx, zc + s * dz, h, U(2, 3), (U(-8, 8), U(-10, 10)), color=(ICE, ICE2, CYAN)[i % 3] if i % 3 < 2 else '#8fdcff', glow=i in (1, 3, 5))
    k.box('WreckGlow', (3.4, .3, 1), (-29, .35, 78.2), color=CYAN, mat='Neon', shadow=False, light=(CYAN, 28, 1.6))
    for i in range(5):
        for sx in (-1, 1):
            shard(-29 + sx * U(5.8, 6.8), (57 + i * 4.4) if sx < 0 or i % 2 else 95 + i * 4.2, U(2, 4), U(2, 2.8), (0, sx * U(6, 20)), U(-15, 15), (ICE, PALE)[i % 2])
    k.obstacle(-29, 65, 16, 24); k.obstacle(-29, 104, 16, 24)

    # ================================================================ 3. lighthouse
    lx, lz = -109, 29
    for i, (dx, dz, w, d, h, y) in enumerate(((0, 0, 17, 17, 2.2, 6), (.4, .3, 15, 15.4, 3.8, -5), (9.5, 1, 8, 13, 1.6, 3))):
        k.box('Rock', (w, h, d), (lx + dx, h / 2 - .1, lz + dz), (0, y, 0), color=(SLATE, '#6c7d92', SLATE)[i], mat='Slate')
    for i in range(14):
        a = i / 14 * 6.283
        if i in (0, 1, 13):
            continue
        shard(lx + 7.4 * math.cos(a), lz + 7.4 * math.sin(a), U(2.4, 5), U(2.4, 3.6), (U(-14, 14), U(-14, 14)), color=(ICE, SLATE, PALE)[i % 3], glow=i % 4 == 0)
    y = 3.7
    for i, (r, h, c) in enumerate(((6.4, 2, SLATE2), (5.9, 7, SNOW), (5.5, 6.5, DEEP), (5.1, 6.5, SNOW), (4.75, 6, DEEP), (4.4, 6, SNOW))):
        k.cyl('Tower', r, h, (lx, y + h / 2, lz), color=c, mat='Brick' if c != SLATE2 else 'Slate')
        k.cyl('TowerRing', r + .25, .6, (lx, y + h, lz), color=PALE if c != SNOW else SLATE2)
        y += h
    k.cyl('GalleryCorbel', 5, 1, (lx, y + .5, lz), color=SLATE2); k.cyl('Gallery', 6.4, .7, (lx, y + 1.3, lz), color=SLATE, mat='Slate')
    y += 1.6
    for i in range(12):
        a = i / 12 * 6.283; b = (i + 1) / 12 * 6.283; r = 6
        p, q = (lx + r * math.cos(a), lz + r * math.sin(a)), (lx + r * math.cos(b), lz + r * math.sin(b))
        k.box('GalleryPost', (.3, 2.4, .3), (p[0], y + 1.2, p[1]), color=IRON, mat='Metal', shadow=False)
        W0.beam('GalleryRail', (p[0], y + 2.4, p[1]), (q[0], y + 2.4, q[1]), .35, .3, color=SNOW, shadow=False)
        h = U(1, 3); k.corner('Icicle', (.5, h, .5), (p[0], y - .8 - h / 2, p[1]), (180, i * 30, 0), color='#d9f1ff', mat='Ice', shadow=False)
    k.cyl('LampBase', 3.6, 1.6, (lx, y + .8, lz), color=DEEP2)
    k.cyl('LampGlass', 3.1, 5.2, (lx, y + 4, lz), color='#ffe2b0', mat='Glass', alpha=.55, shadow=False)
    k.cyl('LampCore', 1.3, 4, (lx, y + 3.8, lz), color=WARM, mat='Neon', shadow=False, light=(WARM, 60, 3))
    for i in range(6):
        a = i / 6 * 6.283
        k.box('LampMullion', (.4, 5.4, .4), (lx + 3.2 * math.cos(a), y + 4, lz + 3.2 * math.sin(a)), (0, -i * 60, 0), color=IRON, mat='Metal')
    for i, (r, h) in enumerate(((4.4, .9), (3.7, .9), (2.9, .9), (2, .9), (1.1, .9))):
        k.cyl('LampRoof', r, h, (lx, y + 7 + i * .88, lz), color=DEEP if i % 2 == 0 else DEEP2, mat='Metal')
    k.ball('LampBall', .8, (lx, y + 11.6, lz), color=SNOW); k.cyl('LampSpike', .18, 4, (lx, y + 13.6, lz), color=IRON, mat='Metal')
    # doorway (east), steps, windows
    k.box('DoorArch', (1.6, 9, 5.6), (lx + 5.7, 8, lz), color=SLATE2, mat='Slate'); k.box('Door', (1.8, 7.4, 3.8), (lx + 5.8, 7.4, lz), color=DEEP, mat='WoodPlanks')
    for yy in (5.4, 9.4): k.box('DoorHinge', (2, .4, 3.4), (lx + 5.82, yy, lz), color=IRON, mat='Metal', shadow=False)
    k.box('DoorHood', (3, .5, 6.6), (lx + 6.2, 12.7, lz), (0, 0, -14), color=SNOW)
    lantern(W0, (lx + 7.2, 10.6, lz + 3.6), 1.1)
    for i in range(4):
        k.box('Step', (1.7, .95, 6), (lx + 8.2 + i * 1.6, 3.3 - i * .9, lz), color=PALE if i % 2 else SLATE, mat='Slate')
    for i, (yaw, yy, r) in enumerate(((0, 19, 5.3), (0, 32, 4.5), (90, 13, 5.7), (90, 25.5, 4.9), (270, 19, 5.3), (270, 32, 4.5), (315, 25.5, 4.9))):
        G = Frame(k, (lx, yy, lz), (0, yaw, 0))
        G.box('WindowFrame', (.8, 3.4, 2.4), (r, 0, 0), color=PALE if yy in (13, 25.5) else SLATE2); G.box('Window', (.95, 2.5, 1.5), (r, 0, 0), color=WARM if i % 3 != 2 else '#182b45', mat='Neon' if i % 3 != 2 else 'SmoothPlastic', shadow=False)
        G.box('Sill', (1.2, .35, 2.9), (r + .1, -1.8, 0), color=SNOW, shadow=False)
    crate(-98.4, 24.6, 3.4, 0, 6, snow=True); barrel(-98.6, 33.6); barrel(-100.8, 35.2)
    k.obstacle(-107.5, 29, 21, 18)

    # ================================================================ 4. harbour master's shed
    sx, sz, sw, sd = -101, 108, 19, 16
    k.box('ShedBase', (sw + 1.4, 1.6, sd + 1.4), (sx, .8, sz), color=SLATE, mat='Cobblestone')
    k.box('ShedWall', (sw, 9, sd), (sx, 6, sz), color='#6f8fb5', mat='Plastic', tex='planks')
    for a in (-1, 1):
        for b in (-1, 1): k.box('ShedPost', (1, 9, 1), (sx + a * sw / 2, 6, sz + b * sd / 2), color=SNOW, mat='Wood')
        k.box('ShedTrim', (sw + .4, .7, .6), (sx, 10.1, sz + a * (sd / 2 + .1)), color=SNOW, mat='Wood')
        k.box('ShedTrim', (.6, .7, sd + .4), (sx + a * (sw / 2 + .1), 10.1, sz), color=SNOW, mat='Wood')
        for b in (-1, 1):
            k.wedge('Gable', (.8, 7.2, sd / 2), (sx + a * (sw / 2 - .3), 14, sz + b * sd / 4), (0, 180 if b > 0 else 0, 0), color='#5d7ba3', mat='WoodPlanks')
        ang = math.degrees(math.atan2(7.2, sd / 2)); ln = math.hypot(7.2, sd / 2)
        k.box('Roof', (sw + 2.2, .7, ln + 1.8), (sx, 13.6, sz + a * (sd / 4 + .45)), (a * ang, 0, 0), color=SLATE2, mat='WoodPlanks')
        k.box('RoofSnow', (sw + 1.2, .8, ln - .6), (sx, 14.8, sz + a * (sd / 4 + .1)), (a * ang, 0, 0), color=SNOW)
        for b in (-1, 1):
            k.box('Bargeboard', (.5, 1.1, ln + 2), (sx + b * (sw / 2 + 1.1), 13.65, sz + a * (sd / 4 + .45)), (a * ang, 0, 0), color=SNOW, mat='Wood')
        icicles(W0, (sx - 9.5, 9.4, sz + a * (sd / 2 + 1)), (sx + 9.5, 9.4, sz + a * (sd / 2 + 1)), 8, .6, 1.8)
    k.box('Ridge', (sw + 2.6, .7, 1.3), (sx, 18, sz), color=SNOW)
    k.box('Chimney', (2.4, 7, 2.4), (sx - 5, 18.5, sz + 3), color=SLATE, mat='Cobblestone'); k.box('ChimneyCap', (3, .6, 3), (sx - 5, 22.2, sz + 3), color=SNOW, fx='smoke')

    def window(F, x, y, w=2.8, h=3, lit=True):
        F.box('WindowFrame', (w + .8, h + .8, .5), (x, y, 0), color=SNOW, mat='Wood')
        F.box('Window', (w, h, .62), (x, y, 0), color=WARM if lit else '#182b45', mat='Neon' if lit else 'SmoothPlastic', shadow=False)
        F.box('WindowBar', (.25, h, .76), (x, y, 0), color=DEEP2, shadow=False); F.box('WindowBar', (w, .25, .74), (x, y, 0), color=DEEP2, shadow=False)
        F.box('WindowSill', (w + 1.4, .4, 1.2), (x, y - h / 2 - .5, .2), color=SNOW, shadow=False)
        for a in (-1, 1): F.box('Shutter', (1.2, h + .6, .4), (x + a * (w / 2 + 1.05), y, .1), color=DEEP, mat='WoodPlanks')

    def door(F, x, w, h):
        F.box('DoorFrame', (w + 1.4, h + .7, .6), (x, 1.6 + h / 2 + .3, 0), color=SNOW, mat='Wood')
        n = 2 if w > 5 else 1
        for i in range(n):
            c = x + (i - (n - 1) / 2) * w / n
            F.box('DoorLeaf', (w / n - .15, h, .8), (c, 1.6 + h / 2, 0), color=DEEP, mat='WoodPlanks')
            for yy in (2.6, 1.6 + h - .9): F.box('DoorBrace', (w / n - .3, .6, .95), (c, yy, 0), color='#3f73b8', shadow=False)
            F.beam('DoorBrace', (c - w / n / 2 + .5, 3, 0), (c + w / n / 2 - .5, h + .4, 0), .93, .55, color='#3f73b8', shadow=False)
        F.box('DoorStep', (w + 2, .8, 1.4), (x, .4, .8), color=PALE, mat='Slate')
    N, E_, S_, Wst = (Frame(k, p, (0, yw, 0)) for p, yw in (((sx, 0, sz - sd / 2), 180), ((sx + sw / 2, 0, sz), 90), ((sx, 0, sz + sd / 2), 0), ((sx - sw / 2, 0, sz), -90)))
    door(N, 4, 7, 7); window(N, -4.6, 6.3); door(E_, -3.6, 3.6, 7); window(E_, 3.2, 6.3)
    window(S_, -4.4, 6.3); window(S_, 4.4, 6.3, lit=False); window(Wst, 0, 6.3)
    k.sign('ShedSign', (.4, 1.9, 10), (sx + sw / 2 + .55, 12.2, sz), 'HARBOUR MASTER', 'Right', color=DEEP2, text_color=SNOW)
    k.box('ShedSignFrame', (.3, 2.5, 10.6), (sx + sw / 2 + .3, 12.2, sz), color=SNOW)
    W0.cyl('PortHole', 1.1, .5, (sx + sw / 2 + .2, 15, sz), 'x', color=SNOW); W0.cyl('PortHoleGlass', .8, .62, (sx + sw / 2 + .2, 15, sz), 'x', color=WARM, mat='Neon', shadow=False)
    lantern(E_, (-.5, 8.2, .8), 1.1, (WARM, 22, 1.8)); lantern(N, (-.7, 8.2, .8), 1.1)
    barrel(-91.3, 115.2); barrel(-91.6, 112.4)
    k.obstacle(-101, 108, 22, 19.5)

    # ================================================================ 5. treadwheel crane
    cx, cz = -76, 36
    k.box('CranePlinth', (11, 1.4, 11), (cx, .7, cz), color=SLATE, mat='Cobblestone'); k.box('CraneFloor', (10, .5, 10), (cx, 1.6, cz), color=PALE, mat='WoodPlanks')
    for a in (-1, 1):
        for b in (-1, 1):
            W0.beam('CraneLeg', (cx + a * 4.2, 1.8, cz + b * 4.2), (cx + a * 1.8, 20, cz + b * 1.8), 1, 1, color=WOOD[0], mat='Wood')
        W0.beam('CraneBrace', (cx + a * 4, 3, cz - 4), (cx + a * 2.6, 13, cz + 2.8), .6, .6, color=DARK, mat='Wood')
        W0.beam('CraneBrace', (cx + a * 4, 3, cz + 4), (cx + a * 2.6, 13, cz - 2.8), .6, .6, color=DARK, mat='Wood')
        W0.beam('CraneBrace', (cx - 4, 3, cz + a * 4), (cx + 2.7, 13, cz + a * 2.8), .6, .6, color=DARK, mat='Wood')
        for h, e in ((8, 3.6), (14, 2.8)):
            k.box('CraneGirt', (e * 2 + .8, .8, .7), (cx, h, cz + a * e), color=DARK, mat='Wood'); k.box('CraneGirt', (.7, .8, e * 2 + .8), (cx + a * e, h, cz), color=DARK, mat='Wood')
        # wheel
        k.cyl('Treadwheel', 3.3, .5, (cx + a * 1.5, 5.6, cz), 'x', color=WOOD[2], mat='WoodPlanks')
        k.cyl('TreadwheelRim', 1, .8, (cx + a * 1.5, 5.6, cz), 'x', color=IRON, mat='Metal')
    k.cyl('TreadwheelDrum', 2.9, 3, (cx, 5.6, cz), 'x', color=DARK, mat='WoodPlanks')
    k.box('CraneHead', (5.6, .9, 5.6), (cx, 20.3, cz), color=WOOD[1], mat='WoodPlanks')
    k.box('CraneCabin', (4.6, 5, 5), (cx, 23.2, cz - .4), color='#6f8fb5', mat='WoodPlanks')
    for a in (-1, 1):
        k.box('CabinRoof', (3.6, .6, 6.4), (cx + a * 1.5, 27, cz - .4), (0, 0, -a * 35), color=SNOW)
        k.box('CabinWindow', (.3, 2.2, 2.2), (cx + a * 2.3, 23.6, cz - .4), color=WARM, mat='Neon', shadow=False)
        k.box('CabinTrim', (.5, .4, 5.4), (cx + a * 2.3, 21.2, cz - .4), color=SNOW)
        W0.beam('CraneBoom', (cx + a * 1.7, 21.4, cz + 1.5), (cx + a * .5, 34, cz + 19), .7, 1, color=WOOD[0], mat='Wood')
    for t in (.2, .4, .6, .8):
        k.box('BoomRung', (3.4 - 2.2 * t, .5, .5), (cx, 21.4 + 12.6 * t, cz + 1.5 + 17.5 * t), color=DARK, shadow=False)
    W0.beam('BoomStay', (cx, 28.4, cz - .4), (cx, 34, cz + 19), .14, color=IRON); W0.beam('BoomStay', (cx, 28.4, cz - .4), (cx, 20.6, cz - 6), .14, color=IRON)
    k.box('CounterWeight', (3.4, 2.6, 2.6), (cx, 19.2, cz - 5.4), color=SLATE, mat='Slate')
    k.cyl('BoomPulley', 1, .8, (cx, 33.6, cz + 19), 'x', color=IRON, mat='Metal'); k.cyl('HoistRope', .13, 14, (cx, 26, cz + 19.8), color=ROPE, shadow=False)
    G = Frame(k, (cx, 15, cz + 19.8), (0, 24, 4))
    G.box('HungCrate', (4, 3.6, 4), (0, 0, 0), color=WOOD[2], mat='Plastic', tex='planks')
    for yy in (-1.6, 1.6): G.box('CrateBand', (4.3, .5, 4.3), (0, yy, 0), color=DARK)
    for a in (-1, 1):
        for b in (-1, 1): G.beam('Sling', (a * 1.9, 1.9, b * 1.9), (0, 4.4, 0), .1, color=ROPE, shadow=False)
    icicles(W0, (cx, 29, cz + 13), (cx, 32, cz + 18), 4)
    lantern(W0, (cx + 5, 7, cz - 5), 1.1); k.box('LampPost', (.5, 7.8, .5), (cx + 5, 3.9, cz - 5.9), color=DARK); k.box('LampArm', (.4, .4, 1.8), (cx + 5, 7.8, cz - 5.2), color=DARK)
    crate(cx - 4.4, cz + 3.8, 3.2, 1.8, 4, snow=True); barrel(cx + 4.3, cz + 4.2, 1.8); crate(cx + 4.4, cz + .8, 2.6, 1.8, -8, False)
    k.obstacle(cx, cz, 13, 13)

    # ================================================================ 6. cargo stacks and net rack (south)
    for a in ((-78, 112.2, 4.4, 0, 2, True, None, False), (-73.2, 112.4, 4, 0, -4, True, DEEP, False), (-68.6, 112, 4.4, 0, 3, True, None, True), (-77.8, 117.4, 4.4, 0, -3, False, None, True),
              (-72.8, 117.2, 4.6, 0, 5, False, None, False), (-76.2, 112.4, 3.8, 4.4, 12, True, None, True), (-72.6, 116.4, 4, 4.6, -10, True, '#7fb2da', True), (-67.6, 117, 4, 0, -6, True, '#7fb2da', False)):
        crate(*a)
    barrel(-64.4, 111.6); barrel(-64.2, 114.6, c=DEEP); barrel(-65, 118.4); barrel(-67.7, 116.4, 4.2, lying=24)
    for x in (-80.4, -70.6): k.box('RackPost', (.6, 9, .6), (x, 4.5, 109.9), color=DARK, mat='Wood')
    k.box('RackBeam', (11, .6, .6), (-75.5, 8.8, 109.9), color=DARK, mat='Wood')
    net(W0, (-80, 8.6, 109.8), (-71, 8.6, 109.8), (-79.4, .8, 109.3), (-71.8, 1.4, 109.2), 7, 6)
    for x, y in ((-79, 6), (-76.3, 3.4), (-73.4, 5.6)): k.ball('NetFloat', .55, (x, y, 109.4), color='#ff8a3a')
    k.box('SignalMast', (.8, 17, .8), (-63.4, 8.5, 117), color=DARK, mat='Wood'); k.box('SignalArm', (5, .5, .5), (-64.6, 15.4, 117), color=DARK, mat='Wood')
    for i, c in enumerate((DEEP, SNOW, CYAN)): k.wedge('SignalFlag', (.16, 1.7, 2), (-66.4 + i * 1.5, 14.2, 117), (180, 0, 0), color=c, mat='Fabric')
    lantern(W0, (-63.4, 17.6, 117), 1.4)
    k.obstacle(-71.8, 114.8, 18.6, 10.8)

    # ================================================================ 7. fishing boat on trestles (near the road)
    B = Frame(k, (-46, 1.5, 22), (-6, 8, 0))
    q = hull(B, 13, 3, 3.6, [0, .25, .5, .72, .88, 1], 3, lambda i, j: (DEEP, SNOW, WOOD[i % 3])[j], sheer=1.4, rake=1.6, t=.3, rail=DARK)
    B.box('BoatTransom', (.35, 4.6, 4.7), (-6.5, 2.4, 0), color=WOOD[1], mat='WoodPlanks')
    B.box('BoatInside', (10, .3, 4.4), (-1.2, 2, 0), color=DARK)
    for x in (-3.6, .2, 3): B.box('Thwart', (1.1, .35, 5 - max(0, x) * .4), (x, 3.3, 0), color=WOOD[2], mat='Wood')
    B.box('BoatSnow', (2.6, .5, 4), (-5, 2.5, 0), color=SNOW)
    for z in (-1.4, 1.6): B.beam('Oar', (-6.8, 4.4, z), (4.6, 4.7, z * .5), .16, color=ROPE, mat='Wood')
    for x in (-49.6, -42.4):
        k.box('Trestle', (.8, .8, 6.4), (x, 1.5, 22 - (x + 46) * .14), (0, 8, 0), color=DARK, mat='Wood')
        for z in (-2.2, 2.2): k.box('TrestleLeg', (.7, 1.6, .7), (x, .8, 22 + z), color=DARK, mat='Wood')
    barrel(-49.6, 26.6); crate(-46, 26.8, 2.8, 0, 8, snow=True); barrel(-42.8, 26.7, lying=70, c=DEEP)
    k.obstacle(-46, 23, 14, 10)

    # ================================================================ 8. flat things: piers, ice sheets, cracks, clutter
    def pier(x0, x1, z0, z1, along):
        a0, a1 = (x0, x1) if along == 'x' else (z0, z1); n = round((a1 - a0) / 3.4); st = (a1 - a0) / n
        cw, cm = ((z1 - z0), (z0 + z1) / 2) if along == 'x' else ((x1 - x0), (x0 + x1) / 2)
        P = lambda a, c: (a, c) if along == 'x' else (c, a)
        S2 = lambda l, c: (l, c) if along == 'x' else (c, l)
        for i in range(n):
            a = a0 + (i + .5) * st; j = U(-.35, .35); sx_, sz_ = S2(st - .22, cw - U(0, .8)); px, pz = P(a, cm + j * .5)
            k.box('PierPlank', (sx_, .2, sz_), (px, .17 + .03 * (i % 2), pz), (0, U(-1, 1), 0), color=(WOOD + (OLD[1],))[rnd.randrange(4)], mat='Plastic', tex='planks', shadow=False)
        for s in (-1, 1):
            sx_, sz_ = S2(a1 - a0, .7); px, pz = P((a0 + a1) / 2, cm + s * (cw / 2 - .5)); k.box('PierBeam', (sx_, .22, sz_), (px, .3, pz), color=DARK, mat='Wood', shadow=False)
            for i in range(0, n + 1, 4):
                px, pz = P(a0 + min(max(i * st, .6), a1 - a0 - .6), cm + s * (cw / 2 - .1))
                k.cyl('Bollard', .5, 1.4, (px, .7, pz), color=DARK, mat='Wood'); k.cyl('BollardSnow', .55, .2, (px, 1.45, pz), color=SNOW, shadow=False)
    pier(-110, -40, 46.4, 54.4, 'x'); pier(-62, -54, 11, 46, 'z'); pier(-56, -48, 82, 131, 'z')

    def lamp(x, z, dx):
        k.box('LampPost', (.55, 9, .55), (x, 4.5, z), color=DARK, mat='Wood'); k.box('LampFoot', (1.1, .8, 1.1), (x, .4, z), color=SLATE, mat='Slate')
        k.box('LampArm', (2.2, .4, .4), (x + dx * .9, 8.7, z), color=DARK, mat='Wood'); k.box('LampSnow', (2.3, .2, .5), (x + dx * .9, 9, z), color=SNOW, shadow=False)
        lantern(W0, (x + dx * 1.7, 7.7, z), 1.1)
    lamp(-53.4, 14, -1); lamp(-53.4, 44.6, -1); lamp(-47.4, 86, -1); lamp(-47.4, 122, -1); lamp(-96, 45.6, 1)

    for x, z, w, d, yw, c in ((-34, 38, 26, 18, 20, ICE), (-40, 46, 14, 12, 55, ICE2), (-92, 90, 24, 11, -8, ICE), (-72, 95, 22, 16, 14, ICE), (-64, 91, 12, 12, 48, ICE2),
                              (-29, 84, 13, 11, 6, ICE2), (-124, 60, 13, 26, 5, ICE), (-124, 100, 12, 22, -9, ICE), (-88, 20, 13, 13, 30, ICE), (-30, 126, 22, 9, 4, ICE), (-88, 126, 26, 10, -3, ICE)):
        n = len(k.items) % 3 * .02
        k.box('IceSheet', (w, .1, d), (x, .07 + n, z), (0, yw, 0), color=c, mat='Ice', shadow=False)

    def crack(x, z, a, n, l=4.2, w=.5, br=True):
        for i in range(n):
            a += U(-38, 38); r = math.radians(a); L_ = l * U(.7, 1.2); nx, nz = x + L_ * math.cos(r), z + L_ * math.sin(r); ww = w * (1 - .6 * i / n)
            m = ((x + nx) / 2, (z + nz) / 2)
            k.box('CrackEdge', (L_ + .5, .06, ww + .7), (m[0], .15 + .012 * (i % 2), m[1]), (0, -a, 0), color=DEEP, mat='Ice', shadow=False)
            k.box('Crack', (L_ + .2, .06, ww), (m[0], .19 + .012 * (i % 2), m[1]), (0, -a, 0), color=CYAN, mat='Neon', shadow=False)
            if br and i == n // 2: crack(x, z, a + rnd.choice((-65, 65)), 2, l * .7, w * .6, False)
            x, z = nx, nz
    for c in ((-46, 34, 10, 5), (-24, 44, 130, 4), (-84, 94, 5, 5), (-60, 98, -40, 3), (-124, 50, 80, 5), (-29, 80, 90, 2), (-122, 92, 95, 4), (-40, 126, -5, 4), (-94, 125, 0, 4), (-90, 16, 60, 3)):
        crack(*c)
    # low snow drifts and ice stubs that hug the solid blocks
    for x, z, w, d, h, yw in ((-83, 81, 14, 4, 1.1, 180), (-98, 55, 12, 3, 1, 0), (-72, 81, 10, 4, .8, 180), (-39.4, 66, 9, 4, 1.1, 270), (-39.2, 104, 10, 4, 1, 270), (-18.8, 100, 12, 4, 1.1, 90), (-18.8, 62, 9, 4, .9, 90),
                              (-101, 96.4, 7, 3, .9, 0), (-101, 119.6, 13, 4, 1.2, 180), (-109, 18.4, 13, 3.6, 1.1, 0), (-120.4, 30, 12, 4, 1.2, 270), (-117.4, 68, 14, 4, 1.2, 270), (-76, 28.2, 9, 3, .9, 0), (-72, 122, 12, 3.6, 1, 180)):
        k.wedge('SnowDrift', (w, h, d), (x, h / 2 - .02, z), (0, yw, 0), color=SNOW, mat='Sand', shadow=False)
