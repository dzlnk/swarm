"""Police headquarters (tower, burst corner, garage with a crashed helicopter) and a neon diner across the yard."""
import math, random
from mathutils import Vector
from swarmkit import rot_matrix

WIN = 'window'


class Wall:
    """One facade. u is the world x (N, S) or z (E, W) along it, out the distance in front of the plane."""
    def __init__(s, k, side, plane):
        s.k, s.side, s.p, s.g = k, side, plane, 1 if side in 'SE' else -1

    def _pos(s, u, y, out):
        v = s.p + s.g * out
        return (u, y, v) if s.side in 'NS' else (v, y, u)

    def _t(s, size, roll, tilt):
        w, h, t = size
        if s.side in 'NS': return (w, h, t), (tilt * s.g, 0, roll)
        return (t, h, w), (roll, 0, -tilt * s.g)

    def box(s, n, size, u, y, out=0, roll=0, tilt=0, **a):
        """size (along the wall, height, thickness); roll turns in the wall plane, tilt lowers the outer edge."""
        z, r = s._t(size, roll, tilt); return s.k.box(n, z, s._pos(u, y, out), r, **a)

    def sign(s, n, size, u, y, out, text, roll=0, **a):
        z, r = s._t(size, roll, 0)
        return s.k.sign(n, z, s._pos(u, y, out), text, dict(N='Front', S='Back', E='Right', W='Left')[s.side], r, **a)


class Grid:
    """Building body with real recessed windows on every open side. Rings and piers run through the whole
    block, so four detailed facades cost few parts. solid = sides that stay plain walls."""
    def __init__(s, k, b, y0, fh, n, wall, mat, nx, nz, trim='white', pier=None, solid='', win=(1.5, 4.2), pw=1, sash=None, pmat=None, sashz=True, sills=9):
        x0, x1, z0, z1 = b
        s.k, s.b, s.y0, s.fh, s.n, s.nx, s.nz, s.win, s.pw = k, b, y0, fh, n, nx, nz, win, pw
        s.top = y0 + n * fh; H = n * fh; cy = y0 + H / 2; pier = pier or wall; pmat = pmat or mat
        def ring(nm, inset, ya, yb, c, m, **a):
            e = [v + (.5 if q in solid else inset) * g for v, q, g in ((x0, 'W', 1), (x1, 'E', -1), (z0, 'N', 1), (z1, 'S', -1))]
            k.box(nm, (e[1] - e[0], yb - ya, e[3] - e[2]), ((e[0] + e[1]) / 2, (ya + yb) / 2, (e[2] + e[3]) / 2), color=c, mat=m, **a)
        s.ring = ring
        ring('GlassCore', .8, y0 + .1, s.top - .1, WIN, 'SmoothPlastic')
        for i in range(n + 1):
            ya = y0 if i == 0 else y0 + (i - 1) * fh + win[1]
            yb = s.top if i == n else y0 + i * fh + win[0]
            ring('Storey', .18, ya, yb, wall, mat)
            if i < min(n, sills): ring('Sill', -.22, yb - .02, yb + .28, trim, 'Concrete', shadow=False)
        for q in solid:
            t = 1
            if q in 'EW': k.box('SideWall', (t, H, z1 - z0), (x0 + t / 2 if q == 'W' else x1 - t / 2, cy, (z0 + z1) / 2), color=wall, mat=mat)
            else: k.box('SideWall', (x1 - x0, H, t), ((x0 + x1) / 2, cy, z0 + t / 2 if q == 'N' else z1 - t / 2), color=wall, mat=mat)
        for ex, qx in ((x0 + pw / 2, 'W'), (x1 - pw / 2, 'E')):
            for ez, qz in ((z0 + pw / 2, 'N'), (z1 - pw / 2, 'S')):
                if qx not in solid and qz not in solid:
                    k.box('Pier', (pw, H, pw), (ex, cy, ez), color=pier, mat=pmat)
        lo, hi = lambda q: .5 if q in solid else 0, lambda q: .5 if q in solid else 0
        for i in range(1, nx):
            a, b_ = z0 + lo('N'), z1 - hi('S')
            k.box('Pier', (pw * .8, H - .04, b_ - a), (x0 + pw / 2 + i * (x1 - x0 - pw) / nx, cy, (a + b_) / 2), color=pier, mat=pmat)
        for i in range(1, nz):
            a, b_ = x0 + lo('W'), x1 - hi('E')
            k.box('Pier', (b_ - a, H - .08, pw * .8), ((a + b_) / 2, cy, z0 + pw / 2 + i * (z1 - z0 - pw) / nz), color=pier, mat=pmat)
        if sash:
            for i in range(nx):
                k.box('Sash', (.22, H - .2, z1 - z0 - 1.2), (x0 + pw / 2 + (i + .5) * (x1 - x0 - pw) / nx, cy, (z0 + z1) / 2), color=sash, shadow=False)
            for i in range(nz if sashz else 0):
                k.box('Sash', (x1 - x0 - 1.2, H - .24, .22), ((x0 + x1) / 2, cy, z0 + pw / 2 + (i + .5) * (z1 - z0 - pw) / nz), color=sash, shadow=False)

    def cornice(s, color, h=1.4, out=.7, mat='Concrete', band=False):
        if band: s.ring('CorniceBand', -out * .5, s.top - .5, s.top, color, mat, shadow=False)
        s.ring('Cornice', -out, s.top - .02, s.top + h, color, mat)

    def bay(s, side, i, f):
        """(wall, centre along it, centre height, width, height) of one window opening"""
        x0, x1, z0, z1 = s.b
        a, b, n = (x0, x1, s.nx) if side in 'NS' else (z0, z1, s.nz)
        p = (b - a - s.pw) / n
        return (Wall(s.k, side, dict(N=z0, S=z1, W=x0, E=x1)[side]), a + s.pw / 2 + (i + .5) * p,
                s.y0 + f * s.fh + (s.win[0] + s.win[1]) / 2 + .13, p - s.pw * .8, s.win[1] - s.win[0] - .26)

    def dress(s, R, spec):
        """spec: 'S02b ...' = side, bay, storey, kind (b boards, d one board, p plywood, l lit, c curtain, a AC, x broken)"""
        for t in spec.split():
            w, u, y, W, H = s.bay(t[0], int(t[1]), int(t[2])); q = t[3]
            if q in 'bd':
                for j in (-1, 1)[q == 'd':]:
                    w.box('Board', (W + 1, .7, .2), u, y + j * H * .24, .12 + j * .03, R.uniform(4, 13) * R.choice((-1, 1)), color='wood' if j > 0 else 'wood_dark', mat='WoodPlanks', shadow=False)
            elif q == 'p': w.box('Plywood', (W + .1, H, .2), u, y, -.45, color='wood', mat='WoodPlanks')
            elif q == 'l': w.box('LitWindow', (W + .1, H, .2), u, y, -.6, color='#d99a45', mat='Neon', shadow=False)
            elif q == 'c': w.box('Curtain', (W * .55, H, .2), u - W * .2, y, -.62, color=R.choice(('plaster', 'red', 'white')), mat='Fabric', shadow=False)
            elif q == 'a': w.box('WindowAC', (min(2, W), 1.3, 1.3), u, y - H / 2 + .7, .1, color='metal', mat='Metal')
            elif q == 'x': w.box('Hole', (W + .1, H, .2), u, y, -.62, color='black', shadow=False)


def damage(w, u, y, s, core='brick_dark'):
    """fallen plaster: bare brick in two stepped patches"""
    w.box('BareBrick', (s, s * .8, .2), u, y, .02, color=core, mat='Brick', shadow=False)
    w.box('BareBrick', (s * .6, s * .7, .2), u + s * .4, y + s * .45, .05, color=core, mat='Brick', shadow=False)


def pipe(w, u, h, color='metal_dark'):
    w.box('DrainPipe', (.45, h, .45), u, h / 2, .25, color=color, mat='Metal')


def ivy(w, spots):
    """climbs up a corner: (u, width, height, side of the tall edge along u)"""
    for u, a, h, q in spots:
        # a dense strip along the edge and a slope of leaves at its foot
        w.k.box('Ivy', (a * .42, h, .7) if w.side in 'NS' else (.7, h, a * .42), w._pos(u + q * (a * .29 - .08), h / 2, .1), color='ivy', mat='LeafyGrass')
        h *= .55; w.k.wedge('Ivy', (.8, h, a), w._pos(u - q * .14, h / 2, .12), (0, (90 * q if w.side in 'NS' else 90 - 90 * q), 0), color='ivy', mat='LeafyGrass')


class Group:
    """Places parts in a local frame that is turned as a whole."""
    def __init__(self, k, pos, rot):
        self.k, self.p, self.R = k, Vector(pos), rot_matrix(rot)

    def _t(self, pos, rot):
        e = (self.R @ rot_matrix(rot)).to_euler('ZXY')
        return tuple(self.p + self.R @ Vector(pos)), tuple(math.degrees(a) for a in e)

    def box(self, n, size, pos, rot=(0, 0, 0), **kw):
        p, r = self._t(pos, rot); return self.k.box(n, size, p, r, **kw)

    def wedge(self, n, size, pos, rot=(0, 0, 0), **kw):
        p, r = self._t(pos, rot); return self.k.wedge(n, size, p, r, **kw)

    def cyl(self, n, rad, length, pos, axis='y', rot=(0, 0, 0), **kw):
        p, r = self._t(pos, rot); return self.k.cyl(n, rad, length, p, axis, r, **kw)


def police_car(k, pos, rot):
    """Length along local Z, nose at -Z."""
    g = Group(k, pos, rot)
    g.box('CarBody', (5, 1.5, 11), (0, 1.55, 0), color='white', mat='Metal')
    g.box('CarDeck', (4.7, .3, 10.4), (0, 2.42, 0), color='blue', mat='Metal')
    g.box('CarStripe', (5.12, .5, 9), (0, 1.75, 0), color='blue')
    g.box('CarGlass', (4.4, 1.3, 5), (0, 2.95, .6), color='window', mat='Glass')
    g.box('CarRoof', (4.5, .3, 3.6), (0, 3.7, .7), color='white', mat='Metal')
    g.box('CarSirenRed', (1.6, .5, .7), (-.95, 4.1, .4), color='red', mat='Plastic')
    g.box('CarSirenBlue', (1.6, .5, .7), (.95, 4.1, .4), color='neon_blue', mat='Plastic')
    for z in (-3.5, 3.5):
        g.cyl('CarWheels', .95, 5.3, (0, .95, z), 'x', color='black')
    g.box('CarBumper', (4.8, .5, 11.6), (0, 1.1, 0), color='metal_dark')


def helicopter(k, pos, rot):
    """Nose at local -Z, tail at +Z."""
    g = Group(k, pos, rot)
    g.box('HeliCabin', (4.2, 3.4, 5.6), (0, 0, 0), color='white', mat='Metal')
    g.wedge('HeliNose', (4, 3, 2.6), (0, -.2, -4.1), color='window', mat='Glass')
    g.box('HeliStripe', (4.35, .9, 5.7), (0, -.6, 0), color='blue')
    g.box('HeliEngine', (2.6, 1.1, 3.8), (0, 2.2, .5), color='metal_dark', mat='Metal')
    g.box('HeliTail', (1.3, 1.3, 7.4), (0, .8, 6.4), color='white', mat='Metal')
    g.box('HeliTailBand', (1.42, 1.42, 1.4), (0, .8, 6.6), color='blue')
    g.box('HeliFin', (.4, 3.2, 1.6), (0, 2.3, 9.6), (-18, 0, 0), color='yellow')
    g.cyl('HeliMast', .3, 1.2, (0, 3.2, 0), color='black')
    g.box('HeliRotor', (.8, .18, 7.6), (0, 3.9, 4), (3, 28, 0), color='black')
    g.box('HeliRotor', (.8, .18, 7.2), (0, 3.7, -3.4), (3, 62, 0), color='black')


def ac_unit(k, x, y, z, w=3, d=2.6):
    k.box('AC', (w, 1.8, d), (x, y + .9, z), color='metal', mat='Metal')
    k.cyl('ACFan', min(w, d) * .37, .15, (x, y + 1.86, z), color='black')


def ground(k, r):
    k.box('Lawn', (54, .3, 54), (43, -.05, -43), color='grass', mat='Grass', shadow=False)
    k.box('YardAsphalt', (42, .3, 20), (49, 0, -38), color='asphalt', mat='Asphalt', shadow=False)
    k.box('CarPark', (13.5, .3, 11.6), (35, 0, -21.9), color='asphalt', mat='Asphalt', shadow=False)
    k.box('EntrancePath', (6, .3, 28), (21, 0, -36), color='sidewalk', mat='Pavement', shadow=False)
    k.box('EntrancePath', (4, .3, 5), (26, 0, -41), color='sidewalk', mat='Pavement', shadow=False)
    for x in (53.2, 62):
        k.box('ParkingLine', (.4, .1, 9), (x, .15, -42.5), color='paint', shadow=False)
    for i in range(5):   # keep clear hatching in front of the garage
        k.box('YardHatch', (.6, .1, 5), (35 + i * 3, .15, -36.5), (0, 40, 0), color='hazard', shadow=False)
    for i in range(4):
        x, z = r.choice(((r.uniform(17, 19), r.uniform(-54, -18)), (r.uniform(25, 29), r.uniform(-36, -28.5)),
                         (r.uniform(50, 69), r.uniform(-31, -28.8))))
        s = r.uniform(.7, 1.4)
        k.wedge('GrassTuft', (s * 1.3, s, s * 1.3), (x, s / 2, z), (0, r.uniform(0, 360), 0), color=r.choice(('ivy', 'grass_dry', 'grass')), shadow=False)
    for x, z, a in ((52, -31.4, 90), (54.4, -30.6, 0)):   # traffic cones
        k.box('Cone', (1.1, .15, 1.1), (x, .24, z), (0, 20, 0), color='orange', shadow=False)
        k.cyl('Cone', .32, 1.1, (x, .75, z), color='orange')


def station(k, r):
    B, P = 'blue', 'plaster_blue'
    g0 = Grid(k, (26, 54, -70, -48), 0, 8, 1, P, 'Concrete', 6, 5, pier='white', trim=B, solid='E', win=(2.6, 6.2), pw=1.1, sash='metal_dark', sashz=False)
    g0.ring('Plinth', -.3, 0, 1.3, 'concrete_dark', 'Concrete')
    g0.ring('Belt', -.35, 7.5, 8.3, B, 'Concrete')
    g0.dress(r, 'S00b S50b W20l W40b N10d N30d N40p')
    # tower
    t = Grid(k, (34, 54, -70, -55), 8, 5.4, 5, P, 'Concrete', 5, 4, pier='white', trim=B, win=(1.5, 4.3), pw=1.1)
    t.cornice('white', 1.5, .8, band=True)
    t.dress(r, 'S02c S13l S22d S42l S12a W12d W23l W01c E13d E22l E34d N12l N23d N31a')
    S, W, E, N = (Wall(k, q, p) for q, p in (('S', -48), ('W', 26), ('E', 54), ('N', -70)))
    TS, TW = Wall(k, 'S', -55), Wall(k, 'W', 34)
    k.cyl('RadioMast', .25, 7, (39, 41, -64), color='red', mat='Metal')
    for y, w in ((40.6, 3), (42.6, 2.2)):
        k.box('RadioMastBar', (w, .2, .2), (39, y, -64), (0, 35, 0), color='white', mat='Metal', shadow=False)
    k.ball('MastLight', .5, (39, 44.7, -64), color='neon_red', mat='Neon', shadow=False)
    # sign block over the entrance
    k.box('SignBlock', (20, 6.6, 7.2), (44, 11.6, -51.7), color=P, mat='Concrete')
    k.box('SignCornice', (20.8, 1, 7.8), (44, 15.2, -51.5), color='white', mat='Concrete')
    for u in (34.6, 53.4): S.box('SignPier', (1.2, 6.8, .5), u, 11.6, .1, color='white', mat='Concrete')
    S.sign('PoliceSign', (16.4, 4, .5), 44, 11.6, .35, 'POLICE', color='#21466f', light=('neon_blue', 24, 1.6))
    S.box('PoliceSignTrim', (16.9, 4.5, .4), 44, 11.6, .25, color='neon_blue', mat='Neon', shadow=False)
    # west wing, second storey
    k.box('WestWing', (8, 6, 14), (30, 11.2, -63), color=P, mat='Concrete')
    k.box('WestCornice', (8.7, 1, 14.6), (30, 14.6, -63), color='white', mat='Concrete')
    W.sign('PoliceSignWest', (10.6, 3, .4), -63.2, 11.4, .2, 'POLICE', color='#21466f')
    W.box('SignFrame', (11.2, 3.6, .3), -63.2, 11.4, .12, color='white', shadow=False)
    N.box('WingGlass', (4, 2.4, .3), 31.4, 11.4, .12, color=WIN, mat='Glass')
    k.box('BrokenCornice', (3.4, .9, .9), (28.8, 14.6, -55.4), (0, 0, -14), color='white', mat='Concrete')
    # burst corner: office floor, wall stubs, rubble
    k.box('OfficeFloor', (7.8, .3, 7.8), (30, 8.3, -52), color='wood', mat='WoodPlanks')
    k.box('OfficeWall', (.3, 6, 6.8), (33.8, 11.4, -51.6), color='plaster', mat='Concrete')
    k.box('OfficeWall', (7.4, 5.6, .3), (30, 11.2, -55.8), color='plaster_green', mat='Concrete')
    k.box('OfficeDoor', (2.2, 4.4, .3), (31.6, 10.6, -55.6), color='wood_dark', mat='Wood')
    for x, z, w, d, h in ((26.5, -54.8, .9, 2.2, 5), (26.5, -52.8, .9, 1.8, 3), (26.5, -50, .9, 3.8, 1.3),
                          (33, -48.5, 2, .9, 4.4), (31.2, -48.5, 1.6, .9, 2.4), (28.7, -48.5, 3.4, .9, 1)):
        k.box('WallStub', (w, h, d), (x, 8.2 + h / 2, z), color=P, mat='Concrete')
    k.box('OfficeDesk', (3, 1.5, 1.6), (29.4, 9.2, -53.4), (0, 12, 0), color='wood_dark', mat='Wood')
    k.box('OfficeCabinet', (1.4, 3.2, 1.4), (27.8, 10, -54.7), color='green', mat='Metal')
    for x, z, a in ((29, -49.6, 25), (31.6, -50.4, -30)):
        k.box('FallenBeam', (.5, .5, 6.4), (x, 9.8, z), (24, a, 0), color='rust', mat='CorrodedMetal')
    for i in range(2):
        s = r.uniform(1, 1.7)
        k.box('Rubble', (s, s * .7, s * 1.2), (r.uniform(27.5, 32.5), 8.5 + s * .3, r.uniform(-51.6, -49.4)), (r.uniform(-25, 25), r.uniform(0, 90), r.uniform(-25, 25)), color=r.choice((P, 'concrete', 'white')), mat='Concrete', shadow=False)
    for i in range(4):   # fallen on the ground, low
        s = r.uniform(.6, 1.2)
        k.box('Rubble', (s * 1.3, s, s), (r.uniform(23.7, 25.4), s * .35, r.uniform(-54, -47)), (r.uniform(-20, 20), r.uniform(0, 90), 0), color=r.choice((P, 'concrete')), mat='Concrete', shadow=False)
    # entrance: steps, framed double door, canopy, lamps
    k.box('EntranceStep', (9, .5, 2.6), (40, .3, -46.7), color='concrete', mat='Concrete')
    k.box('EntranceStep', (8, .5, 1.6), (40, .75, -47.2), color='sidewalk', mat='Concrete')
    S.box('DoorFrame', (7.6, 6.4, .5), 40, 3.4, .15, color='white')
    for j in (-1, 1):
        S.box('Door', (3, 5.4, .3), 40 + j * 1.6, 3.4, .35, color='#26435f', mat='Metal')
        S.box('DoorGlass', (2, 2.6, .2), 40 + j * 1.6, 4.3, .46, color=WIN, mat='Glass', shadow=False)
        k.box('CanopyPost', (.6, 6.3, .6), (40 + j * 4.6, 3.2, -44.8), color='white')
        S.box('BlueLamp', (.8, 1.3, .8), 40 + j * 4.7, 5, .5, color='neon_blue', mat='Neon', shadow=False)
    for y, a in ((2.6, 7), (4.6, -9)): S.box('DoorBoard', (7.2, .85, .25), 40, y, .68, a, color='wood', mat='WoodPlanks')
    k.box('Canopy', (10.6, .7, 4), (40, 6.7, -46.2), color=B)
    k.box('CanopyTrim', (11, .25, 4.3), (40, 7.1, -46.2), color='white')
    # sandbags left and right of the door
    for lay in range(3):
        for i in range(7 - lay % 2):
            x = 32.4 + lay % 2 * 1.3 + i * 2.5
            if i in (2, 3) or lay == 2 and i in (0, 1, 5): continue
            k.box('Sandbag', (2.45, .85, 1.3), (x, .45 + lay * .8, -44.75 + r.uniform(-.1, .1)), (0, r.uniform(-7, 7), 0), color=r.choice(('plaster', '#a89768', '#9c8c60')), mat='Fabric')
    S.sign('NoticeBoard', (3.2, 2.4, .3), 47.1, 4.3, .2, 'WANTED\n$ 5000', color='paint', text_color='black')
    pipe(W, -48.7, 7.4); pipe(N, 53.3, 7.4)
    ivy(W, ((-67.6, 4.6, 7.4, -1),))
    ivy(N, ((29, 6, 11, -1),))


def garage(k, r):
    k.box('Garage', (15.8, 10, 21.4), (61.9, 5, -59), color='brick', mat='Brick')
    k.box('GaragePlinth', (16, 1.4, 22), (62, .7, -59), color='concrete_dark', mat='Concrete')
    k.box('GarageBelt', (16.1, .6, 21.9), (62.1, 8.4, -59), color='white', mat='Concrete')
    k.box('GarageCornice', (16.4, 1.2, 22.4), (62.2, 10.5, -59), color='white', mat='Concrete')
    S, E, N = Wall(k, 'S', -48.3), Wall(k, 'E', 69.8), Wall(k, 'N', -69.7)
    for u in (54.7, 62, 69.3): S.box('GaragePier', (1.3, 10, .7), u, 5, .15, color='concrete', mat='Concrete')
    for i, x in enumerate((58.3, 65.7)):
        o = 2.4 if i else 0
        if i: S.box('GarageDark', (5.8, 6.8, .3), x, 3.4, .05, color='black')
        S.box('GarageDoor', (5.8, 6.6 - o, .3), x, 3.3 + o / 2, .16, color='blue', mat='Metal')
        S.box('GarageLintel', (6.2, .7, .7), x, 7, .2, color='metal_dark', mat='Metal')
        for y in (3.6, 5): S.box('GarageDoorSlat', (5.8, .16, .2), x, y, .3, color='#26435f', shadow=False)
        S.sign('GarageNumber', (3.6, 1.2, .3), x, 9.4, .45, 'UNIT %d' % (i + 1), color='white', text_color='blue')
    # street side: piers and barred windows
    for u in (-69.1, -62.4, -55.7, -48.9): E.box('GaragePier', (1.3, 8.2, .6), u, 4.1, .1, color='brick_dark', mat='Brick')
    for u in (-65.75, -52.3):
        E.box('WindowFrame', (4.6, 3.6, .3), u, 5.5, .05, color='white')
        E.box('WindowGlass', (4, 3, .3), u, 5.5, .1, color=WIN, mat='Glass')
        E.box('WindowBar', (.2, 3, .2), u, 5.5, .3, color='white', shadow=False); E.box('WindowBar', (4, .2, .2), u, 5.5, .3, color='white', shadow=False)
        E.box('WindowSill', (5, .35, .9), u, 3.5, .15, color='concrete', mat='Concrete')
    E.box('Board', (5.2, .75, .2), -52.3, 5.9, .45, 9, color='wood', mat='WoodPlanks')
    E.box('SideDoorFrame', (3.6, 6.6, .4), -59, 3.3, .1, color='concrete', mat='Concrete')
    E.box('SideDoor', (2.8, 6, .3), -59, 3, .25, color='metal_dark', mat='Metal')
    E.box('SideLamp', (.7, .6, .9), -59, 7.3, .4, color='neon_orange', mat='Neon', light=('neon_orange', 14, 1.2), shadow=False)
    for u in (57.5, 66): 
        N.box('WindowFrame', (5, 3.4, .3), u, 5.4, .05, color='white'); N.box('WindowGlass', (4.4, 2.8, .3), u, 5.4, .1, color=WIN, mat='Glass')
        N.box('Board', (5.4, .75, .2), u, 5.4, .35, 8 if u > 60 else -11, color='wood', mat='WoodPlanks')
    pipe(N, 61.8, 9.6)
    ivy(E, ((-67.6, 4.4, 9, -1),)); ivy(N, ((67.4, 5, 9.6, 1),))
    for i in range(3):
        a = 1 + i * 1.05; s = r.uniform(1.2, 2.2)
        k.box('RoofDebris', (s, .6, s * 1.3), (60.8 + 5.4 * math.cos(a), 11.5, -57.4 + 5.4 * math.sin(a)), (r.uniform(-35, 35), r.uniform(0, 90), r.uniform(-30, 30)), color=r.choice(('white', 'concrete', 'rust')), mat='Concrete')
    helicopter(k, (60.4, 13.6, -57.4), (-13, 58, 10))
    k.cyl('HeliSmoke', .4, .3, (59, 11.4, -60), color='black', fx='smoke', shadow=False)


def diner(k, r):
    cz, S, C = -22, 'white', 'red'
    def slab(name, y, h, rad, color, mat='SmoothPlastic', ends=(48, 64), **kw):   # rounded ends: box plus two cylinders
        k.box(name, (16, h, rad * 2), (56, y, cz), color=color, mat=mat, **kw)
        for x in ends:
            k.cyl(name, rad - .01, h - .02, (x, y, cz), color=color, mat=mat, **kw)
    slab('DinerBase', 1.4, 2.2, 5.5, C)
    slab('DinerChrome', 2.6, .3, 5.7, 'metal', 'Metal', shadow=False)
    slab('DinerWall', 6.4, 1.6, 5.6, 'metal', 'Metal')
    slab('DinerNeonBand', 6.4, .3, 5.75, 'neon_red', 'Neon', shadow=False)
    slab('DinerEaves', 7.5, .6, 6, C)
    slab('DinerRoof', 8.1, .6, 5.3, S, ends=(48, 64))
    # lit room behind real glass
    k.box('DinerGlass', (16, 3, 10.6), (56, 4.2, cz), color='plaster_blue', mat='Glass', alpha=.7, shadow=False)
    for x in (48, 64): k.cyl('DinerGlass', 5.28, 2.98, (x, 4.2, cz), color='plaster_blue', mat='Glass', alpha=.7, shadow=False)
    k.box('Kitchen', (17, 3, 1.6), (56, 4.2, cz), color='#e2b878', light=('window_lit', 16, 1.5))
    k.box('Counter', (15, .9, 5.4), (56, 3.1, cz), color=C)
    for x in (49.5, 62.5): k.box('Booth', (.6, 1.6, 10), (x, 3.5, cz), color='#8a2a30', mat='Fabric')
    for s in (-1, 1):
        for x in (52, 59.6): k.box('DinerPillar', (.5, 3.2, .4), (x, 4.2, cz + s * 5.4), color='metal', mat='Metal')
    for i in range(9):   # checker tiles towards the main road
        if i not in (3, 4, 5): k.box('Checker', (1, 1, .2), (48 + i * 2, 1.6, cz + 5.5), color=S, shadow=False)
    for x, a in ((48, 215), (48, 145), (64, 35), (64, -35)):
        t = math.radians(a); k.box('DinerPillar', (.4, 3.2, .4), (x + 5.3 * math.cos(t), 4.2, cz + 5.3 * math.sin(t)), (0, -a, 0), color='metal', mat='Metal')
    # door with steps, boarded window, striped awnings
    k.box('DinerDoorFrame', (4, 6, .5), (56, 3, cz + 5.55), color='metal', mat='Metal')
    k.box('DinerDoor', (3, 5, .4), (56, 2.8, cz + 5.7), color=C)
    k.box('DinerDoorGlass', (2, 2.4, .3), (56, 3.9, cz + 5.82), color='window_lit', shadow=False)
    k.box('DinerStep', (4.6, .4, 1.6), (56, .25, cz + 6.4), color='concrete', mat='Concrete')
    for y, a in ((3.7, 6), (4.9, -7)): k.box('Board', (4.6, .8, .2), (50, y, cz + 5.7), (0, 0, a), color='wood', mat='WoodPlanks')
    for s in (-1, 1):
        for i in range(6):
            if s == 1 and i == 4 or s == -1 and i % 2: continue
            k.box('DinerAwning', (1.98, .22 + (s < 0) * .1, 1.7), (51 + i * 2, 5.9, cz + s * 5.95), (s * 20, 0, 0), color=C if i % 2 else S, mat='Fabric')
    k.box('DinerAwning', (12, .22, 1.66), (56, 5.9, cz - 5.95), (-20, 0, 0), color=C, mat='Fabric')
    k.box('DinerAwningFallen', (1.9, .2, 2), (59.2, 4.9, cz + 5.6), (62, 0, 10), color=S, mat='Fabric')
    # roof sign on legs, readable from both sides
    for x in (50.5, 61.5):
        k.box('NeonSignLeg', (.4, 5, .4), (x, 11, cz), color='metal_dark', mat='Metal')
    k.sign('DinerSign', (13, 4, .4), (56, 12.2, cz + .35), 'DINER', 'Back', color='#3a1518', text_color='neon_orange', light=('neon_red', 26, 2.5))
    k.sign('DinerSignNorth', (13, 4, .4), (56, 12.2, cz - .35), 'DINER', 'Front', color='#3a1518', text_color='neon_orange')
    k.box('NeonTube', (13.6, 4.6, .6), (56, 12.2, cz), color='neon_red', mat='Neon', shadow=False)
    k.sign('DinerOpenSign', (5, 1.3, .4), (56, 15.2, cz), 'OPEN 24H', 'Back', color='black', text_color='neon_green')
    # giant coffee cup on the west end
    k.cyl('CoffeeCup', 1.9, 3, (46.4, 10.1, cz), color='white')
    k.cyl('CoffeeCupBand', 1.95, .7, (46.4, 10.1, cz), color='red')
    k.box('CoffeeHandle', (1.3, .5, .5), (44.1, 10.9, cz), color='white')
    k.box('CoffeeHandle', (1.3, .5, .5), (44.1, 9.4, cz), color='white')
    k.box('CoffeeHandle', (.5, 2, .5), (43.5, 10.15, cz), color='white')
    k.cyl('DinerChimney', .6, 2.4, (66.4, 9.4, -19.8), color='metal_dark', mat='Metal')
    # bins in the corners that the round ends leave free
    k.box('Dumpster', (3, 2.6, 2), (68.3, 1.4, -27), color='green', mat='Metal')
    k.box('DumpsterLid', (3.2, .2, 2.1), (68.3, 2.9, -27), (12, 0, 0), color='metal_dark')
    k.box('Crate', (1.9, 1.9, 1.9), (69, .95, -17.1), color='wood', mat='WoodPlanks')
    k.cyl('Barrel', .95, 2.6, (43.2, 1.3, -27), color='rust', mat='CorrodedMetal')
    for x, y, z in ((43.2, .6, -17),):
        k.box('TrashBag', (1.4, 1.1, 1.2), (x, y, z), (8, 30, 6), color='black')


def build(k):
    r = random.Random(77)
    ground(k, r); station(k, r); garage(k, r); diner(k, r)
    police_car(k, (22.6, 0, -63), (0, 4, 0))
    police_car(k, (35.8, .15, -24), (0, 94, 0))
    k.obstacle(48, -59, 44, 22)       # station and garage
    k.obstacle(40, -46, 18, 4)        # entrance with sandbags
    k.obstacle(22.75, -63, 6.5, 13)   # police car on the west side
    k.obstacle(56, -22, 28, 12)       # diner
    k.obstacle(36, -24, 12, 7)        # police car beside the diner
