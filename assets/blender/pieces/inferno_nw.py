"""Inferno, north-west: the demon castle. Keep with the great tower, throne court, curtain walls with four gates."""
import math, random

ROCK, ROCK2, DARK, TRIM, EDGE = '#55474f', '#473a43', '#2c242b', '#6f5b63', '#877075'
ROOF, ROOF2, IRON, RED, RED2, GOLD = '#5a1c22', '#451820', '#35323a', '#9c1f24', '#6e161c', '#c98a3a'
LAVA, YEL, PUR, STAT = '#ff6a1a', '#ffb43a', '#a04aff', '#5b5560'


class Frame:
    """Local frame: x along a wall, y up, z out of the wall. yaw 0 faces south (+Z), 90 east, 180 north, -90 west."""
    def __init__(s, k, x, z, yaw=0, y=0, sc=1):
        s.k, s.x, s.z, s.yaw, s.y, s.sc = k, x, z, yaw, y, sc
        s.c, s.s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

    def at(s, p):
        a, b, c = (v * s.sc for v in p)
        return (s.x + a * s.c + c * s.s, s.y + b, s.z - a * s.s + c * s.c)

    def _r(s, r): return (r[0], r[1] + s.yaw, r[2])
    def _z(s, v): return tuple(a * s.sc for a in v)
    def box(s, n, size, p, rot=(0, 0, 0), **q): return s.k.box(n, s._z(size), s.at(p), s._r(rot), **q)
    def wedge(s, n, size, p, rot=(0, 0, 0), **q): return s.k.wedge(n, s._z(size), s.at(p), s._r(rot), **q)
    def corner(s, n, size, p, rot=(0, 0, 0), **q): return s.k.corner(n, s._z(size), s.at(p), s._r(rot), **q)
    def cyl(s, n, r, l, p, axis='y', rot=(0, 0, 0), **q): return s.k.cyl(n, r * s.sc, l * s.sc, s.at(p), axis, s._r(rot), **q)
    def ball(s, n, r, p, **q): return s.k.ball(n, r * s.sc, s.at(p), **q)

    def beam(s, n, p, q, w, h, roll=0, over=0, **kw):
        d = [b - a for a, b in zip(p, q)]; L = math.sqrt(sum(v * v for v in d))
        rot = (-math.degrees(math.asin(d[1] / L)), math.degrees(math.atan2(d[0], d[2])), roll)
        return s.box(n, (w, h, L + over), tuple((a + b) / 2 for a, b in zip(p, q)), rot, **kw)

    def pyramid(s, n, w, h, p, d=None, **q):
        """Four corner wedges, base centre at p."""
        d = d or w; x, y, z = p
        for i, (sx, sz) in enumerate(((-1, 1), (-1, -1), (1, -1), (1, 1))):
            a, b = (w / 2, d / 2) if i % 2 == 0 else (d / 2, w / 2)
            s.corner(n, (a, h, b), (x + sx * w / 4, y + h / 2, z + sz * d / 4), (0, -90 * i, 0), **q)

    def diamond(s, n, w, t, p, **q):
        """Square standing on its corner, w wide from corner to corner."""
        a = w / math.sqrt(2)
        return s.box(n, (a, a, t), p, (0, 0, 45), **q)

    def lancet(s, x, y, w, h, z=0, color=LAVA, full=True):
        """Pointed glowing window, sill at y, straight part h high. full adds mullions and a sill."""
        s.box('WinFrame', (w + 1.1, h + .5, .7), (x, y + h / 2 - .25, z + .1), color=TRIM, mat='Slate', shadow=False)
        s.diamond('WinArch', w + 1.7, .66, (x, y + h, z + .1), color=TRIM, mat='Slate', shadow=False)
        s.box('WinGlow', (w, h, .2), (x, y + h / 2, z + .42), color=color, mat='Neon', shadow=False)
        s.diamond('WinGlow', w, .18, (x, y + h, z + .42), color=color, mat='Neon', shadow=False)
        if full:
            s.box('Mullion', (.28, h + w * .45, .3), (x, y + h / 2 + w * .2, z + .5), color=DARK, shadow=False)
            s.box('Mullion', (w, .26, .26), (x, y + h * .55, z + .5), color=DARK, shadow=False)
            s.box('Sill', (w + 1.9, .5, 1.1), (x, y - .5, z + .3), color=EDGE, mat='Slate', shadow=False)

    def spike(s, w, h, p, color=ROOF):
        """Cheap pinnacle tip: two stacked thinning blades."""
        x, y, z = p
        s.box('Spike', (w * .62, h, w * .62), (x, y + h / 2, z), (0, 45, 0), color=color, mat='Slate', shadow=False)

    def buttress(s, x, h, z=0, w=2.2, foot=True):
        s.box('Buttress', (w, h, 1.5), (x, h / 2, z + .7), color=ROCK2, mat='Slate')
        s.wedge('ButtressCap', (w, 2.4, 1.5), (x, h + 1.2, z + .7), (0, 180, 0), color=TRIM, mat='Slate')
        if foot: s.box('ButtressFoot', (w + .7, 2.6, 2), (x, 1.3, z + .8), color=TRIM, mat='Slate')

    def banner(s, x, y, w, h, z=0):
        """Dark red banner hanging down from y, with an original horned emblem."""
        s.box('BannerRod', (w + 1.4, .4, .4), (x, y, z + .75), color=GOLD, mat='Metal', shadow=False)
        s.box('BannerEdge', (w + .5, h, .14), (x, y - h / 2, z + .6), color=RED2, mat='Fabric', shadow=False)
        s.box('Banner', (w - .3, h + .1, .14), (x, y - h / 2 - .05, z + .7), color=RED, mat='Fabric', shadow=False)
        s.diamond('BannerTip', w + .5, .13, (x, y - h, z + .6), color=RED2, mat='Fabric', shadow=False)
        s.diamond('BannerTip', w - .3, .13, (x, y - h, z + .7), color=RED, mat='Fabric', shadow=False)
        e = y - h * .5
        s.diamond('Emblem', w * .42, .12, (x, e, z + .8), color=YEL, shadow=False)
        for m in (-1, 1):
            s.beam('EmblemHorn', (x + m * w * .13, e + w * .1, z + .8), (x + m * w * .3, e + w * .5, z + .8), w * .1, .12, color=YEL, shadow=False)

    def parapet(s, x0, x1, y, z=0, t=1.4, step=4.8):
        """Cornice and spiked battlement."""
        n = max(1, round((x1 - x0) / step)); st = (x1 - x0) / n
        s.box('Cornice', (x1 - x0, .9, t + 1), (((x0 + x1) / 2), y + .45, z), color=EDGE, mat='Slate')
        s.box('Parapet', (x1 - x0, 1.6, t), (((x0 + x1) / 2), y + 1.7, z), color=ROCK, mat='Slate')
        for i in range(n):
            s.diamond('Merlon', st * .8, t * .7, (x0 + st * (i + .5), y + 2.5, z), color=TRIM, mat='Slate')

    def arch(s, half, spring, apex, top, t, spikes=True, gems=(1,)):
        """Pointed gate arch in the XY plane; only the part above the opening."""
        mx, my = half * .7, spring + (apex - spring) * .56
        for m in (-1, 1):
            s.wedge('Spandrel', (t, my - spring, half - mx), (m * (half + mx) / 2, (spring + my) / 2, 0), (0, 90 * m, 180), color=ROCK, mat='Slate')
            s.wedge('Spandrel', (t, apex - my, mx), (m * mx / 2, (apex + my) / 2, 0), (0, 90 * m, 180), color=ROCK, mat='Slate')
            s.box('Spandrel', (half - mx, apex - my, t), (m * (half + mx) / 2, (apex + my) / 2, 0), color=ROCK, mat='Slate')
            for (a, b), (c, d) in (((half - .1, spring - .2), (mx, my)), ((mx, my), (0, apex))):
                s.beam('Rib', (m * a, b, 0), (m * c, d, 0), t + 1.3, 1, over=.6, color=EDGE, mat='Slate')
        s.box('Lintel', (half * 2, top - apex, t - .1), (0, (top + apex) / 2, 0), color=ROCK, mat='Slate')
        for f in gems:
            s.diamond('Keystone', 3, .5, (0, apex + 1, f * (t / 2 + .55)), color=DARK, shadow=False)
            s.diamond('KeyGem', 1.5, .3, (0, apex + 1, f * (t / 2 + .8)), color=PUR, mat='Neon', shadow=False)
        if spikes:
            n = 5
            for i in range(n):
                x = (i - (n - 1) / 2) * half * 2 / (n + 1); e = apex - (apex - my) * abs(x) / mx if abs(x) < mx else my
                s.box('Portcullis', (.5, 4, .5), (x, e - 1.2, 0), (0, 45, 0), color=IRON, mat='Metal', shadow=False)

    def chain(s, p, q, sag, n):
        pt = lambda t: tuple(a + (b - a) * t for a, b in zip(p, q))
        P = [(lambda v, t: (v[0], v[1] - sag * 4 * t * (1 - t), v[2]))(pt(i / n), i / n) for i in range(n + 1)]
        for i in range(n):
            s.beam('Chain', P[i], P[i + 1], .95, .32, roll=90 * (i % 2), over=.35, color=IRON, mat='Metal', shadow=False)

    def brazier(s, x, z, lit=False, y=0):
        s.box('BrazierFoot', (2.6, .6, 2.6), (x, y + .3, z), color=EDGE, mat='Slate')
        s.box('BrazierStem', (1, 3, 1), (x, y + 2, z), (0, 45, 0), color=IRON, mat='Metal')
        s.cyl('BrazierBowl', 1.1, .7, (x, y + 3.5, z), color=IRON, mat='Metal')
        s.cyl('BrazierBowl', 1.7, .9, (x, y + 4.2, z), color=DARK, mat='Metal')
        s.cyl('BrazierCoals', 1.4, .2, (x, y + 4.68, z), color=LAVA, mat='Neon', shadow=False, light=('#ff8a3a', 26, 2.2) if lit else None, fx='fire' if lit else None)
        s.pyramid('Flame', 1.7, 2.4, (x, y + 4.7, z), color=YEL if not lit else LAVA, mat='Neon', shadow=False)

    def gargoyle(s):
        """Original horned gargoyle, sitting, about 9 high at scale 1, looks to +z."""
        b = lambda n, sz, p, r=(0, 0, 0), c=STAT, **q: s.box(n, sz, p, r, color=c, mat='Slate', **q)
        b('GBelly', (2.3, 3, 2), (0, 2, -.4), (-12, 0, 0)); b('GChest', (3, 2.3, 2.3), (0, 4.1, .1), (14, 0, 0))
        b('GChestPlate', (1.5, 1.7, .4), (0, 4, 1.35), (14, 0, 0), '#776f7c')
        b('GHead', (1.7, 1.6, 1.7), (0, 6, .9)); b('GBrow', (1.9, .5, .7), (0, 6.5, 1.6), (12, 0, 0), '#776f7c')
        s.wedge('GSnout', (1.1, .8, 1.1), (0, 5.75, 2.1), (0, 180, 0), color='#776f7c', mat='Slate'); b('GJaw', (1.2, .35, 1.2), (0, 5.1, 1.75), (14, 0, 0))
        for m in (-1, 1):
            b('GHaunch', (1.2, 2, 2.6), (m * 1.4, 1.2, -.1), (-18, m * 14, 0)); b('GFoot', (1.1, .5, 1.7), (m * 1.6, .25, 1), (0, m * 10, 0), '#776f7c')
            b('GArm', (.9, 3.6, .9), (m * 1.35, 2.3, 1.2), (-8, 0, m * -5))
            b('GShoulder', (1.3, 1.3, 1.5), (m * 1.6, 4.6, .3), (0, 0, m * 20))
            s.box('GEye', (.42, .22, .12), (m * .42, 6.12, 1.8), (0, 0, m * 18), color=YEL, mat='Neon', shadow=False)
            s.beam('GHorn', (m * .6, 6.6, .7), (m * 1.4, 7.7, .4), .6, .6, over=.2, color=DARK, mat='Slate')
            s.beam('GHorn', (m * 1.4, 7.7, .4), (m * 1.2, 9, .9), .35, .35, color=DARK, mat='Slate')
            # wings: bone up and out, two membranes hanging from it
            s.beam('GWingBone', (m * .9, 4.6, -.9), (m * 3.2, 8.6, -1.8), .5, .5, over=.4, color='#776f7c', mat='Slate')
            s.beam('GWingBone', (m * 3.2, 8.6, -1.8), (m * 4.5, 4.4, -1.7), .4, .4, over=.3, color='#776f7c', mat='Slate')
            s.wedge('GWing', (.25, 4, 2.3), (m * 2.05, 6.4, -1.45), (0, m * 90, 0), color=RED2, mat='Slate')
            s.wedge('GWing', (.25, 4.6, 1.35), (m * 3.8, 6.2, -1.8), (0, m * -90, 0), color=RED2, mat='Slate')
            s.wedge('GWing', (.25, 3, 2.3), (m * 2.05, 2.95, -1.5), (0, m * 90, 180), color=RED2, mat='Slate')


def tower(k, x, z, w, h, spire, low=(), high=(), ly=10, hy=22, ww=2.2, wh=5, pins=True):
    """Square tower with corner piers, crown and steep spire. low, high: yaws that get a detailed / a simple window."""
    f = Frame(k, x, z)
    f.box('TowerFoot', (w + 1.6, 3, w + 1.6), (0, 1.5, 0), color=TRIM, mat='Slate')
    f.box('TowerFoot2', (w + 1, .8, w + 1), (0, 3.4, 0), color=EDGE, mat='Slate')
    f.box('Tower', (w, h, w), (0, h / 2, 0), color=ROCK, mat='Slate')
    c = w / 2 - .6
    for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        f.box('TowerPier', (1.9, h - 3.8, 1.9), (a * c, h / 2 + 1.7, b * c), color=ROCK2, mat='Slate')
        if pins:
            f.box('Pinnacle', (1.7, 6, 1.7), (a * (c + 1.2), h + 4, b * (c + 1.2)), color=TRIM, mat='Slate')
            f.spike(1.7, 4, (a * (c + 1.2), h + 7, b * (c + 1.2)))
    f.box('TowerBelt', (w + 1, .8, w + 1), (0, h * .56, 0), color=EDGE, mat='Slate')
    f.box('Crown', (w + 1.6, 1.2, w + 1.6), (0, h - .4, 0), color=EDGE, mat='Slate')
    f.box('Crown', (w + 3, 2.6, w + 3), (0, h + 1.5, 0), color=ROCK2, mat='Slate')
    for yaw in (0, 90, 180, 270):
        g = Frame(k, x, z, yaw)
        g.diamond('Merlon', w * .5, 1, (0, h + 2.8, w / 2 + .95), color=TRIM, mat='Slate')
        if yaw in low: g.lancet(0, ly, ww, wh, w / 2)
        if yaw in high: g.lancet(0, hy, ww * .85, wh * .85, w / 2, full=False)
    f.pyramid('Spire', w * .84, spire, (0, h + 2.8, 0), color=ROOF, mat='Slate')
    f.box('Finial', (.5, 3.4, .5), (0, h + 2.4 + spire, 0), (0, 45, 0), color=GOLD, mat='Metal', shadow=False)
    f.diamond('Finial', 1.6, .4, (0, h + 2.6 + spire, 0), color=GOLD, mat='Metal', shadow=False)


def rubble(k, R, x0, x1, z0, z1, n):
    for _ in range(n):
        a = R.uniform(.7, 1.9)
        k.box('Rubble', (a, R.uniform(.5, 1), a * .75), (R.uniform(x0 + 1.5, x1 - 1.5), .3, R.uniform(z0 + 1.5, z1 - 1.5)),
              (R.uniform(-12, 12), R.uniform(0, 90), R.uniform(-12, 12)), color=R.choice((ROCK, TRIM, DARK)), mat='Slate', shadow=False)


def wall(k, cx, cz, yaw, x0, x1, h, t=5, broken=0, both=True, R=None):
    """Curtain wall along local x with plinth, recessed panels and battlement; broken = -1/1: that end is ragged."""
    f = Frame(k, cx, cz, yaw); m, L = (x0 + x1) / 2, x1 - x0
    f.box('Wall', (L, h, t - 1), (m, h / 2, 0), color=ROCK, mat='Slate')
    f.box('WallFoot', (L, 2.6, t), (m, 1.3, 0), color=TRIM, mat='Slate')
    f.box('WallBelt', (L, .7, t - .3), (m, h * .62, 0), color=EDGE, mat='Slate', shadow=False)
    f.parapet(x0, x1, h, 0, t - .4)
    if broken:
        e = x1 if broken > 0 else x0
        for i, (w, hh) in enumerate(((2.4, h * .72), (2, h * .45), (1.6, h * .2))):
            off = sum((2.4, 2, 1.6)[:i]) + w / 2
            f.box('BrokenWall', (w, hh, t - 1.2 - i * .3), (e + broken * off, hh / 2, 0), (0, 0, 0), color=(ROCK2, ROCK, ROCK2)[i], mat='Slate')
            f.wedge('BrokenTop', (t - 1.3 - i * .3, 1.8, w), (e + broken * off, hh + .9, 0), (0, -90 * broken, 0), color=TRIM, mat='Slate')
    return f


def build(k):
    R = random.Random(66)
    O = lambda x0, x1, z0, z1: k.obstacle((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0)

    # ---------------------------------------------------------------- keep: north wing, great tower, facade
    O(-119, -61, -119, -97)
    n = Frame(k, -80, -98)
    n.box('Keep', (36, 27, 18), (0, 13.5, -9), color=ROCK, mat='Slate')
    n.box('KeepFoot', (37, 3, 19.4), (0, 1.5, -9), color=TRIM, mat='Slate')
    n.box('KeepBelt', (36.6, .8, 18.8), (0, 16, -9), color=EDGE, mat='Slate')
    n.parapet(-10.5, 18, 27, -.4)
    b = Frame(k, -79, -98)                                     # facade bay above the throne
    b.box('Bay', (20, 38, 6), (0, 19, -2.6), color=ROCK2, mat='Slate')
    for m in (-1, 1):
        b.wedge('Gable', (6, 13, 10), (m * 5, 44.5, -2.6), (0, -90 * m, 0), color=ROCK2, mat='Slate')
        b.beam('GableEdge', (m * 10.8, 37.2, -2.4), (0, 51.6, -2.4), 7, 1.1, over=.6, color=EDGE, mat='Slate')
        b.box('BayPier', (2.4, 40, 2), (m * 9.6, 20, .1), color=TRIM, mat='Slate')
        b.pyramid('BayPin', 3, 9, (m * 9.6, 40, .1), color=ROOF, mat='Slate')
        b.wedge('KeepRoof', (18, 12, 9), (m * 4.5, 44, -10.2), (0, -90 * m, 0), color=ROOF, mat='Slate')
        b.lancet(m * 6.6, 14, 1.8, 7, .4)
    b.box('RoofBody', (18, 38, 9), (0, 19, -10.2), color=ROCK, mat='Slate')
    b.box('BayBelt', (20.6, .9, 6.6), (0, 37.8, -2.3), color=EDGE, mat='Slate')
    b.cyl('RoseRim', 6.6, .8, (0, 30, .5), 'z', color=EDGE, mat='Slate')
    b.cyl('RoseDark', 5.7, .5, (0, 30, .8), 'z', color=DARK)
    for i in range(8):
        a = math.radians(45 * i + 22.5)
        b.box('RosePetal', (1.7, 2.7, .3), (3.7 * math.sin(a), 30 + 3.7 * math.cos(a), 1), (0, 0, -math.degrees(a)), color=(LAVA, YEL)[i % 2], mat='Neon', shadow=False)
    b.cyl('RoseHeart', 1.7, .4, (0, 30, 1), 'z', color=PUR, mat='Neon', shadow=False)
    b.diamond('GableGem', 3.4, .5, (0, 43.5, .6), color=EDGE, mat='Slate', shadow=False)
    b.diamond('GableGem', 1.9, .5, (0, 43.5, .8), color=LAVA, mat='Neon', shadow=False)
    n.banner(-14.6, 22, 4.4, 11, .1)
    n.lancet(14.5, 6, 2.2, 6, .1)
    n.lancet(14.5, 19, 1.8, 3.5, .1, full=False)
    back = Frame(k, -80, -116, 180)                            # north lane side
    for x in (-15, -5, 5, 15):
        back.buttress(x, 15, foot=False)
    for x in (-10, 0, 10):
        back.lancet(x, 7, 2, 5.5, .1, full=False)
    back.parapet(-18, 18, 27, -.4)
    e = Frame(k, -62, -107, 90)
    e.lancet(0, 7, 2.6, 7, .1); e.buttress(-6.4, 17, -.3); e.parapet(-9, 9, 27, -.4)
    tower(k, -108.4, -108, 18, 38, 23, (180, 270), (0, 90), 10, 30.5, 2.6, 6)

    # ---------------------------------------------------------------- west wing, vaulted west gate below it
    O(-119, -99, -82, -52)
    w = Frame(k, -101, -67, 90)
    k.box('WestWing', (16, 27, 29), (-109, 13.5, -67.5), color=ROCK, mat='Slate')
    k.box('WestFoot', (18.4, 3, 29.6), (-109, 1.5, -67.2), color=TRIM, mat='Slate')
    k.box('WestBelt', (16.8, .8, 29.4), (-109, 16, -67.4), color=EDGE, mat='Slate')
    w.parapet(-14, 31, 27, -.4)
    for x in (-10.5, 0, 11.5):
        w.buttress(x, 18, -.2)
    for x in (-5.2, 5.8):
        w.lancet(x, 6, 2.4, 6.5, .1)
    ww = Frame(k, -117, -67, -90)
    for x in (-8, 0, 8):
        ww.buttress(x, 18, -.4, foot=False)
    ww.lancet(-4, 7, 2.2, 6, .1, full=False); ww.lancet(4, 7, 2.2, 6, .1, full=False); ww.parapet(-31, 14, 27, -.4)
    k.box('Bridge', (15, 4.4, 17), (-109, 24.8, -90), color=ROCK2, mat='Slate')
    for x, yaw in ((-101.5, 90), (-116.5, -90)):
        Frame(k, x, -89.8, yaw).arch(7.7, 11, 20, 27, 2, spikes=False)
    for m in (-1, 1):
        k.wedge('WestRoof', (43, 12, 7), (-109 + m * 3.5, 33, -76), (0, -90 * m, 0), color=ROOF, mat='Slate')

    # ---------------------------------------------------------------- throne
    O(-86, -72, -97, -86.5)
    t = Frame(k, -79, -96.4)
    t.box('Step', (17, .5, 14), (0, .25, 5.4), color=TRIM, mat='Slate')
    for i, (sw, sd) in enumerate(((13.8, 9.6), (12, 8), (10.2, 6.4))):
        t.box('Step', (sw, 1.1, sd), (0, 1.05 + i * 1.05, sd / 2), color=(ROCK, TRIM, EDGE)[i], mat='Slate')
        t.box('StepGlow', (sw - 1, .16, .12), (0, 1.1 + i * 1.05, sd + .05), color=LAVA, mat='Neon', shadow=False)
    t.box('ThroneSeat', (4.6, 1.8, 3.6), (0, 4.4, 2.6), color=DARK, mat='Metal')
    t.box('ThroneCushion', (3.4, .5, 3.2), (0, 5.5, 2.8), color=RED, mat='Fabric')
    t.box('ThroneBack', (5, 11, 1), (0, 9, .7), color=DARK, mat='Metal')
    t.box('ThronePad', (2.8, 7, .3), (0, 9.2, 1.3), color=RED, mat='Fabric')
    t.diamond('ThronePoint', 2.8, .29, (0, 12.7, 1.3), color=RED, mat='Fabric')
    t.diamond('ThronePoint', 6.2, .9, (0, 14.5, .7), color=DARK, mat='Metal')
    t.diamond('ThroneGem', 1.5, .5, (0, 15, 1.25), color=PUR, mat='Neon', shadow=False)
    for m in (-1, 1):
        t.box('ThroneArm', (1, 2.6, 3.8), (m * 2.5, 5.8, 2.7), color=IRON, mat='Metal')
        t.diamond('ThroneArmTip', 1.3, .5, (m * 2.5, 7.3, 4.6), color=GOLD, mat='Metal')
        for x, y, a, l in ((2.7, 13.4, 16, 6), (3.3, 11.2, 34, 5.4), (3.3, 8.8, 54, 4.4)):  # crown of blades
            a = math.radians(a)
            t.beam('ThroneBlade', (m * 2, y, .5), (m * (2 + l * math.sin(a)), y + l * math.cos(a), .5), .9, .5, color=IRON, mat='Metal')
        t.beam('ThroneHorn', (m * 1.4, 15.6, .7), (m * 3, 18.2, .7), .9, .9, over=.3, color=GOLD, mat='Metal')
        t.beam('ThroneHorn', (m * 3, 18.2, .7), (m * 2.5, 20.6, 1), .55, .55, color=GOLD, mat='Metal')
        t.brazier(m * 5.4, 8.2, True, 1.55)

    # ---------------------------------------------------------------- south wall: tower, main gate, breach, corner tower
    O(-119, -96, -52, -39); O(-97, -88, -51, -36); O(-70, -61, -51, -36)
    tower(k, -112, -46, 11.5, 27, 17, (0, 270), (0, 270), 7, 19.5, 2.2, 6)
    s = wall(k, -101, -46, 0, -5.2, 5, 17)
    s.banner(0, 14, 3.6, 7, 2)
    for x in (-92.5, -65.5):
        tower(k, x, -46.5, 7, 28, 14, (0,), (), 17.5, 0, 1.8, 4.5, pins=False)
        g = Frame(k, x, -46.5)
        g.box('Plinth', (6.4, 4, 5.2), (0, 2, 7), color=TRIM, mat='Slate')
        g.box('PlinthTop', (7, .7, 5.8), (0, 4.2, 7), color=EDGE, mat='Slate')
        g.box('PlinthRune', (3, .3, .12), (0, 2.4, 9.63), color=LAVA, mat='Neon', shadow=False)
        g.diamond('PlinthRune', 1.6, .14, (0, 2.4, 9.63), color=LAVA, mat='Neon', shadow=False)
        Frame(k, x, -39.3, 0, 4.55, 1.0).gargoyle()
        Frame(k, x, -46.5, 180).banner(0, 21, 3.4, 9, 3.5)
    Frame(k, -79, -46.5).arch(9.7, 12, 23, 27, 4)
    Frame(k, -79, -46.5).parapet(-9.6, 9.6, 27, 0, 4)
    Frame(k, -79, -46.5).chain((-9.6, 21, 3.4), (9.6, 21, 3.4), 3.4, 12)

    O(-46, -32, -45, -31)
    tower(k, -39, -38, 12, 31, 20, (0, 90, 270), (0, 90), 8, 22, 2.4, 6)

    # ---------------------------------------------------------------- east wall, north-east tower and gate
    O(-46, -32, -105, -91); O(-42, -36, -91, -61)
    tower(k, -39, -98, 12, 29, 18, (90, 180), (90,), 8, 21, 2.4, 6)
    v = wall(k, -39, -76, 90, -8.5, 15.5, 18, broken=-1)
    for x in (-4.5, 3.5, 11.5):
        v.lancet(x, 5.5, 1.9, 4, 2)
    for x in (-.5, 7.5):
        v.box('Pilaster', (1.5, 18, 5), (x, 9, 0), color=ROCK2, mat='Slate')
    vb = Frame(k, -39, -76, -90)
    vb.banner(-11.5, 15, 3.4, 8, 2); vb.banner(-3.5, 15, 3.4, 8, 2); vb.banner(4.5, 15, 3.4, 8, 2)
    a = Frame(k, -53.5, -98)
    a.arch(7.6, 11, 20.5, 24, 4); a.parapet(-7.6, 7.6, 24, 0, 4)

    # ---------------------------------------------------------------- iron fences along the roads
    def fence(x, z, yaw, L, n):
        f = Frame(k, x, z, yaw)
        f.box('FenceBase', (L, 1.4, 1.8), (0, .7, 0), color=TRIM, mat='Slate')
        for y in (2.2, 5):
            f.box('FenceRail', (L, .3, .3), (0, y, 0), color=IRON, mat='Metal', shadow=False)
        for i in range(n + 1):
            p = -L / 2 + L * i / n
            f.box('FencePost', (2.2, 6.6, 2.4), (p, 3.3, 0), color=ROCK, mat='Slate')
            f.box('FenceCap', (2.8, .6, 3), (p, 6.8, 0), color=EDGE, mat='Slate')
            f.spike(2.6, 2.8, (p, 7, 0), TRIM)
            if i < n:
                m = 6
                for j in range(1, m):
                    f.box('FenceBar', (.32, 5.6 + (j % 2) * .8, .32), (p + L / n * j / m, 3.6, 0), (0, 45, 0), color=IRON, mat='Metal', shadow=False)
    fence(-11.8, -84, 90, 26, 3); O(-13.2, -10.2, -98.4, -69.6)
    fence(-90, -11.8, 0, 26, 3); O(-104.4, -75.6, -13.2, -10.2)

    # ---------------------------------------------------------------- ruined chapel wall at the north edge
    O(-44, -20, -133.6, -129.4)
    r = Frame(k, -32, -131.6)
    r.box('RuinFoot', (23.6, 1.6, 3.6), (0, .8, 0), color=TRIM, mat='Slate')
    for i, (x, h) in enumerate(((-10.6, 15), (-3.6, 22), (3.6, 24), (10.6, 10))):
        r.box('RuinPier', (2.2, h, 2.6), (x, h / 2, 0), color=ROCK, mat='Slate')
        r.box('RuinFoot', (2.9, 3, 3.4), (x, 1.5, 0), color=EDGE, mat='Slate')
        r.wedge('RuinTop', (2.6, 2.4, 2.2), (x, h + 1.2, 0), (0, (90, -90, 90, -90)[i], 0), color=TRIM, mat='Slate')
    for x, h, sides in ((-7.1, 9, (1, -1)), (0, 14, (1, -1)), (7.1, 7, (-1,))):
        r.box('RuinSill', (4.8, 3.4, 1.8), (x, 2.6, 0), color=ROCK2, mat='Slate')
        for m in sides:
            r.beam('RuinArch', (x + m * 2.6, h - .5, 0), (x, h + 4, 0), 1.6, 1, over=.6, color=EDGE, mat='Slate')
        r.box('RuinMullion', (.5, h - 2, .8), (x, (h + 6) / 2, 0), color=TRIM, mat='Slate')

    # ---------------------------------------------------------------- free braziers
    for x, z, lit in ((-34.5, -28.6, True), (-29.6, -98, True), (-112, -36.6, True)):
        k_ = Frame(k, x, z); k_.brazier(0, 0, lit)
    O(-37, -32, -31, -27); O(-32, -28, -100, -96); O(-114, -110, -39, -35)

    # ---------------------------------------------------------------- floors
    k.box('CourtFloor', (54, .12, 47), (-72.5, .06, -73.4), color='#332a30', mat='Slate', shadow=False)
    for i in range(5):
        for j in range(4):
            x, z = -94 + i * 10.8, -91 + j * 11.7
            if abs(x + 79) < 6.5 or R.random() < .1: continue
            k.box('CourtSlab', (10.2, .1, 11.1), (x, .13 + (i + j) % 2 * .02, z), color=R.choice(('#44383f', '#4c3f45', '#3d3238')), mat='Slate', shadow=False)
    k.box('CarpetEdge', (8, .1, 46), (-79, .17, -62), color=GOLD, mat='Fabric', shadow=False)
    k.box('Carpet', (7, .1, 46.4), (-79, .21, -62), color=RED2, mat='Fabric', shadow=False)
    for z in (-44, -56, -68, -80):
        k.box('CarpetMark', (3, .1, 3), (-79, .25, z), (0, 45, 0), color=RED, mat='Fabric', shadow=False)
    rubble(k, R, -62, -46, -52, -40, 7)
    rubble(k, R, -44, -34, -61, -46, 6)
    rubble(k, R, -44, -20, -128, -123, 4)
