"""Street props: wrecked cars, bus, army truck, lamps, traffic lights, barriers, cones, tyres, carts, poles, signs."""
import math, random
from mathutils import Matrix, Vector
from swarmkit import rot_matrix

# road centre -> free band across the road, kerb strips of the lots included
BAND = {0: (-16, 16), 84: (70, 98), -84: (-98, -70), 138: (126, 146), -138: (-146, -126)}
GLASS, TYRE, OLIVE, CANVAS = 'window', '#232427', '#55603f', '#6d7049'


class Group:
    """Parts in local coordinates, moved and turned together."""
    def __init__(self, k, x, z, yaw=0, y=0, pitch=0, roll=0):
        self.k, self.p, self.R = k, Vector((x, y, z)), rot_matrix((pitch, yaw, roll))

    def _t(self, pos, rot):
        e = (self.R @ rot_matrix(rot)).to_euler('ZXY')
        return tuple(self.p + self.R @ Vector(pos)), tuple(math.degrees(a) for a in e)

    def box(self, n, size, pos, rot=(0, 0, 0), color='concrete', mat='SmoothPlastic', **kw):
        p, r = self._t(pos, rot); return self.k.box(n, size, p, r, color, mat, **kw)

    def wedge(self, n, size, pos, rot=(0, 0, 0), color='concrete', mat='SmoothPlastic', **kw):
        p, r = self._t(pos, rot); return self.k.wedge(n, size, p, r, color, mat, **kw)

    def cyl(self, n, radius, length, pos, axis='y', rot=(0, 0, 0), color='concrete', mat='SmoothPlastic', **kw):
        p, r = self._t(pos, rot); return self.k.cyl(n, radius, length, p, axis, r, color, mat, **kw)

    def sign(self, n, size, pos, text, face='Front', rot=(0, 0, 0), **kw):
        p, r = self._t(pos, rot); return self.k.sign(n, size, p, text, face, r, **kw)


def spot(k, road, side, at, w, l):
    """Obstacle against one side of a road. road=('x'|'z', centre); w across, l along. Returns centre x, z."""
    ax, c = road; lo, hi = BAND[c]
    a = lo + w / 2 if side < 0 else hi - w / 2
    x, z, sx, sz = (a, at, w, l) if ax == 'x' else (at, a, l, w)
    k.obstacle(x, z, sx, sz)
    return x, z


# ---------------------------------------------------------------- vehicles (front = local -Z)
def car(k, x, z, yaw, style='sedan', color='red', hood=False, burnt=False, roll=0, pitch=0):
    g = Group(k, x, z, yaw, -.25 if burnt else -.1, pitch, roll)
    body = '#3a322d' if burnt else color
    m = 'CorrodedMetal' if burnt else 'SmoothPlastic'
    glass = '#141414' if burnt else GLASS
    g.box('CarTrim', (6, .7, 13.6), (0, 1.15, 0), color=TYRE)
    g.box('CarBody', (5.8, 1.6, 13.1), (0, 2.1, 0), color=body, mat=m)
    for zz in (-4.2, 4.2):
        g.cyl('CarWheels', .8 if burnt else 1.15, 5.95, (0, 1.1, zz), 'x', color='rust' if burnt else TYRE)
    # z0..z1 = cabin roof, f / r = depth of the sloped glass in front and behind
    z0, z1, f, r, h = dict(sedan=(-1.4, 3.2, 2.2, 1.9, 1.5), hatch=(-1.6, 5.2, 2.2, 1.1, 1.6),
                           pickup=(-2.2, 1, 1.8, 0, 1.7), van=(-3.6, 6.4, 1.7, 0, 3))[style]
    c, d, y = (z0 + z1) / 2, z1 - z0, 2.9
    if style == 'van':
        g.box('CarCabin', (5.6, h, d), (0, y + h / 2, c), color=body, mat=m)
        g.box('CarWindow', (5.75, 1.2, 2.2), (0, y + 1.6, z0 + 1.5), color=glass)
        g.box('CarRack', (4, .25, .5), (0, y + h + .15, 0), color='metal_dark')
        g.box('CarRack', (4, .25, .5), (0, y + h + .15, 4), color='metal_dark')
        g.box('CarBox', (3, 1.2, 3), (.3, y + h + .85, 2), (0, 14, 0), color='wood', mat='WoodPlanks')
    else:
        g.box('CarCabin', (5, h, d), (0, y + h / 2, c), color=glass)
        g.box('CarPillar', (5.15, h, .45), (0, y + h / 2, c), color=body, mat=m)
        g.box('CarRoof', (5.2, .3, d + .3), (0, y + h + .1, c), color=body, mat=m)
    g.wedge('CarWindshield', (5, h, f), (0, y + h / 2, z0 - f / 2), color=glass)
    if r:
        g.wedge('CarWindow', (5, h, r), (0, y + h / 2, z1 + r / 2), (0, 180, 0), color=glass)
    if style == 'pickup':
        g.box('CarBed', (4.8, .1, 4.9), (0, 2.94, 3.8), color='#2a2a2b')
        for s in (-1, 1):
            g.box('CarBedSide', (.4, .8, 5.4), (2.7 * s, 3.2, 3.8), color=body, mat=m)
        g.box('CarTailgate', (5.8, .8, .35), (0, 3.2, 6.35), color=body, mat=m)
        g.box('CarCargo', (2.6, 1.6, 2.4), (-.7, 3.8, 3), (0, 20, 0), color='wood', mat='WoodPlanks')
    if not burnt:
        g.box('CarHeadlights', (5.3, .5, .2), (0, 2.35, -6.55), color='white', shadow=False)
        g.box('CarTaillights', (5.3, .45, .2), (0, 2.35, 6.55), color='red', shadow=False)
    if hood:
        zz = z0 - f - .1; L = zz + 6.4
        g.box('CarEngine', (4.5, .3, L - .5), (0, 2.95, zz - L / 2), color='black')
        g.cyl('CarEngine', .7, 2.4, (0, 3.1, zz - L / 2), 'x', color='metal', mat='Metal')
        a = math.radians(52)
        g.box('CarHood', (5.3, .2, L), (0, 3 + L / 2 * math.sin(a), zz - L / 2 * math.cos(a)), (52, 0, 0), color=body, mat=m)
    if burnt:
        g.box('CarHole', (3, .1, d * .5), (-.4, y + h + .3, c + .3), (0, 12, 0), color='black', shadow=False)
        g.box('CarRust', (4.6, .1, 2), (.2, 2.95, 5.4 if style == 'sedan' else -5), (0, 6, 0), color='rust', mat='CorrodedMetal', shadow=False)
    return g, y + h


def taxi(k, x, z, yaw, **kw):
    g, y = car(k, x, z, yaw, 'sedan', 'yellow', **kw)
    g.sign('TaxiSign', (2.4, .9, .9), (0, y + .7, .6), 'TAXI', 'Back', color='white', text_color='black')
    g.box('CarStripe', (5.9, .35, 9), (0, 2.3, 0), color='black', shadow=False)


def police(k, x, z, yaw, **kw):
    g, y = car(k, x, z, yaw, 'sedan', '#24344d', **kw)
    g.box('CarDoors', (5.95, 1.3, 4.6), (0, 2.1, .8), color='white')
    g.box('PoliceLightRed', (1.9, .5, .8), (-1, y + .5, .6), color='red')
    g.box('PoliceLightBlue', (1.9, .5, .8), (1, y + .5, .6), color='#3f79c9')


def bus(k, x, z, yaw):
    """Lies on its side: roof faces local +X, wheels face local -X, the old right side is up."""
    g = Group(k, x, z, yaw)
    c = '#b5762f'
    g.box('BusBody', (7.6, 7.8, 28.4), (.5, 3.85, 0), color=c)
    g.box('BusRoof', (.6, 7, 27.6), (4.5, 3.8, 0), color='white')
    g.box('BusStripe', (.7, .1, 28), (-1.4, 7.82, 0), color='white', shadow=False)
    g.box('BusSkirt', (1, .1, 28), (-2.7, 7.82, 0), color='metal_dark', shadow=False)
    for i in range(7):
        broken = i in (2, 5)
        g.box('BusWindow', (2.8, .2, 3), (2, 7.85, -10 + i * 3.7), color='#0d1012' if broken else GLASS, shadow=False)
        if broken:
            g.box('BusGlassShard', (1.1, .1, 1), (1.4, 8, -10.7 + i * 3.7), (0, 30, 0), color='#7f9aa3', shadow=False)
    g.box('BusDoor', (5, .14, 2.4), (.3, 7.87, -13), color='metal_dark', shadow=False)
    g.box('BusChassis', (.6, 5.6, 26), (-3.5, 3.8, 0), color='metal_dark', mat='Metal')
    for zz in (-8.5, 8.5):
        g.cyl('BusWheels', 1.55, 7.6, (-3.4, 3.8, zz), 'y', color=TYRE)
        g.cyl('BusHub', .7, .2, (-3.4, 7.65, zz), 'y', color='metal', mat='Metal')
    g.box('BusWindshield', (3.6, 6.8, .25), (1.9, 3.8, -14.25), color=GLASS)
    g.box('BusBackWindow', (2.6, 5.6, .25), (2, 3.8, 14.25), color=GLASS)
    for yy in (1.4, 6.3):
        g.box('BusHeadlight', (1, 1, .2), (-2, yy, -14.3), color='white')
        g.box('BusTaillight', (1, 1, .2), (-2, yy, 14.3), color='red')
    for zz in (-7, 6):
        g.box('BusHatch', (.3, 2.6, 2.6), (4.9, 3.9, zz), color='metal')
    g.box('BusRust', (2, .1, 5), (-.3, 7.8, 5), color='rust', mat='CorrodedMetal', shadow=False)


def army_truck(k, x, z, yaw):
    g = Group(k, x, z, yaw, roll=1.5)
    g.box('TruckChassis', (5, .9, 19.4), (0, 1.9, 0), color='metal_dark', mat='Metal')
    for zz in (-6.4, 3.6, 7.2):
        g.cyl('TruckWheels', 1.6, 7.3, (0, 1.5, zz), 'x', color=TYRE)
    g.box('TruckHood', (5.4, 2, 3.8), (0, 3.3, -7.7), color=OLIVE)
    g.box('TruckBumper', (7, .9, .7), (0, 1.9, -9.8), color='metal_dark', mat='Metal')
    for s in (-1, 1):
        g.box('TruckFender', (1.1, .4, 3.8), (3.1, 3.3, -6.7) if s > 0 else (-3.1, 3.3, -6.7), color=OLIVE)
        g.box('TruckHeadlight', (.9, .9, .25), (1.9 * s, 3.3, -9.65), color='white')
    g.box('TruckCab', (6.6, 4.2, 3.6), (0, 4.4, -4), color=OLIVE)
    g.box('TruckWindshield', (5.8, 1.5, .25), (0, 5.4, -5.85), color=GLASS)
    g.box('TruckWindow', (6.75, 1.4, 2), (0, 5.4, -4.1), color=GLASS)
    g.box('TruckRoofHatch', (2.4, .35, 2), (0, 6.65, -4), color='metal_dark')
    g.box('TruckBed', (7.2, 2, 11.8), (0, 3.3, 3.9), color=OLIVE)
    g.cyl('TruckCanvas', 3.45, 11.4, (0, 4.6, 3.9), 'z', color=CANVAS, mat='Fabric')
    for zz in (-1.7, 2, 5.8, 9.5):
        g.cyl('TruckRib', 3.55, .35, (0, 4.6, zz), 'z', color='#4d5236')
    g.box('TruckCanvasHole', (2, .3, 1.8), (.5, 7.95, 3.9), (0, 15, 0), color='black', shadow=False)
    g.box('TruckInside', (4.4, 3.4, .3), (0, 5.2, 9.7), color='black')


# ---------------------------------------------------------------- small props
def crate(g, x, z, s=2.4, yaw=0, y=0, color='wood'):
    g.box('Crate', (s, s, s), (x, y + s / 2, z), (0, yaw, 0), color=color, mat='WoodPlanks')
    g.box('CrateLid', (s + .2, .25, s + .2), (x, y + s, z), (0, yaw, 0), color='wood_dark', mat='WoodPlanks')


def tyres(g, x, z, n, lean=0):
    """Stack of n tyres; tops are visible as dark rings."""
    for i in range(n):
        g.cyl('Tyre', 1.3, .72, (x + lean * i, .4 + i * .76, z + (.12 if i % 2 else -.1)), color=TYRE if i % 2 else '#303238')
    g.cyl('TyreHole', .65, .1, (x + lean * (n - 1), n * .76 + .05, z + (-.1 if n % 2 else .12)), color='#0d0e0f', shadow=False)


def jersey(g, x, z, yaw=0, l=7.6, stripe='orange'):
    g.box('BarrierBase', (l, 1, 1.9), (x, .5, z), (0, yaw, 0), color='concrete_dark', mat='Concrete')
    g.box('BarrierTop', (l, 2.2, 1), (x, 2.1, z), (0, yaw, 0), color='concrete', mat='Concrete')
    if stripe:
        g.box('BarrierStripe', (l * .5, .12, 1.06), (x, 3.2, z), (0, yaw, 0), color=stripe, shadow=False)


def sawhorse(g, x, z, yaw=0, l=6, text=None):
    q = Group(g.k, *(g.p + g.R @ Vector((x, 0, z))).xz, yaw=yaw)
    for s in (-1, 1):
        q.box('BlockLeg', (.35, 3.4, 1.3), (s * (l / 2 - .7), 1.7, 0), color='wood')
    if text:
        q.sign('BlockBoard', (l, 1.5, .35), (0, 3, .5), text, 'Back', color='orange', text_color='black')
    else:
        q.box('BlockBoard', (l, 1, .35), (0, 3, .5), color='white')
        for i in (-1, 0, 1):
            q.box('BlockStripe', (l / 7, 1.02, .4), (i * l / 3.2, 3, .5), color='red', shadow=False)


def cone(k, x, z, fallen=False, yaw=0):
    g = Group(k, x, z, yaw, .55 if fallen else 0, 82 if fallen else 0)
    g.box('ConeBase', (1.2, .2, 1.2), (0, .1, 0), color='#a8481c')
    g.cyl('Cone', .42, 1.2, (0, .8, 0), color='#e0672a')
    g.cyl('ConeTip', .28, .6, (0, 1.6, 0), color='white')


def cart(k, x, z, yaw, tipped):
    g = Group(k, x, z, yaw, .75 if tipped else 0, 0, 90 if tipped else 0)
    y = 0 if tipped else 1.9
    g.box('CartBasket', (1.4, 1.2, 2.4), (0, y, 0), color='metal', mat='DiamondPlate')
    g.box('CartInside', (1.1, .1, 2.1), (0, y + .6, 0), color='metal_dark', shadow=False)
    g.box('CartHandle', (1.5, .22, .22), (0, y + .75, 1.4), color='red')
    if not tipped:
        g.box('CartFrame', (1.1, .9, 1.9), (0, .65, 0), color='metal_dark')


def lamp(k, x, z, yaw, state='ok', light=None):
    """Arm reaches to local -Z. state: ok, lean, broken (arm hangs), fallen (lies on the road)."""
    y, p, r = (.35, -90, 0) if state == 'fallen' else (0, -4 if state == 'lean' else 0, 2 if state == 'lean' else 0)
    g = Group(k, x, z, yaw, y, p, r)
    H = 12.5
    g.cyl('LampPole', .24, H, (0, H / 2, 0), color='metal_dark', mat='Metal')
    if state == 'broken':
        g.box('LampArm', (.3, .3, 4.4), (0, H - 1.7, -1.4), (-52, 0, 0), color='metal_dark', mat='Metal')
        g.box('LampHead', (1, .45, 2), (0, H - 3.9, -2.9), (-70, 0, 0), color='metal')
        return
    if state == 'fallen':
        g.box('LampArm', (4, .3, .3), (1.8, H, 0), color='metal_dark', mat='Metal')
        g.box('LampHead', (2.2, 1, .5), (4.2, H, 0), color='metal')
        return
    g.box('LampArm', (.3, .3, 4.4), (0, H, -2), color='metal_dark', mat='Metal')
    g.box('LampHead', (1.2, .45, 2.4), (0, H, -4.6), color='metal')
    if light:
        g.box('LampLight', (1, .25, 2), (0, H - .32, -4.6), color='window_lit', mat='Neon', shadow=False, light=light)


def traffic_light(k, x, z, side, state='ok', on=None):
    """Arm goes along X to `side` (+1/-1), lenses look south (+Z) to the camera."""
    k.box('TrafficBase', (1.2, .8, 1.2), (x, .4, z), color='concrete_dark', mat='Concrete')
    H = 12
    if state == 'fallen':
        g = Group(k, x + side * .4, z, 0, .4, 0, -90 * side)
    else:
        g = Group(k, x, z, 0, 0, 0, 0)
    g.cyl('TrafficPole', .3, H, (0, H / 2, 0), color='#6b6a3a' if side > 0 else 'metal_dark', mat='Metal')
    if state == 'fallen':
        hx, hy, rz = 0, H + .6, 0
    else:
        g.box('TrafficArm', (7, .35, .35), (side * 3.4, H - .3, 0), color='metal_dark', mat='Metal')
        hx, hy, rz = side * 6.4, H - 1.9, 0
        if state == 'hang':
            hx, hy, rz = side * 6.7, H - 2.5, 24
    q = Group(k, *(g.p + g.R @ Vector((hx, hy, 0))).xz, y=(g.p + g.R @ Vector((hx, hy, 0))).y, roll=rz + (-90 * side if state == 'fallen' else 0))
    q.box('TrafficHead', (1.4, 3.4, 1), (0, 0, 0) if state != 'fallen' else (0, 0, 0), color='#8f7a24')
    for i, (c, n) in enumerate((('#5a231d', 'neon_red'), ('#6b5a1f', 'neon_orange'), ('#27492a', 'neon_green'))):
        lit = on == i
        q.cyl('TrafficLens', .42, .15, (0, 1.05 - i * 1.05, .55), 'z', color=n if lit else c, mat='Neon' if lit else 'SmoothPlastic', shadow=False)


def road_sign(k, x, z, yaw, text, shape='board', lean=0, color='orange', tc='black', w=4, h=2):
    g = Group(k, x, z, yaw, 0, 0, lean)
    g.cyl('SignPole', .15, 7.4, (0, 3.7, 0), color='metal')
    if shape == 'stop':
        g.cyl('SignRim', 1.4, .16, (0, 6.6, .2), 'z', color='white')
        g.cyl('SignDisc', 1.25, .2, (0, 6.6, .24), 'z', color='red')
        g.sign('SignText', (2, .8, .1), (0, 6.6, .36), text, 'Back', color='red', text_color='white')
    else:
        g.sign('SignBoard', (w, h, .2), (0, 6.6, .22), text, 'Back', color=color, text_color=tc)


def power_pole(k, x, z, yaw, pitch=0, y=.5, L=17):
    """Wooden pole; foot at x, z and the top goes to local -Z. pitch lifts the top end."""
    g = Group(k, x, z, yaw, y, pitch)
    g.cyl('PowerPole', .45, L, (0, 0, -L / 2), 'z', color='wood', mat='Wood')
    for d, w in ((1.6, 6), (3.6, 4.6)):
        g.box('PowerPoleArm', (w, .45, .45), (0, .35, -L + d), color='wood_dark', mat='Wood')
    g.cyl('PowerPoleTransformer', .5, 1.4, (.7, .2, -L + 9), 'z', color='metal', mat='Metal')


def wire(k, pts):
    for (a, b), (c, d) in zip(pts, pts[1:]):
        k.box('Wire', (.16, .1, math.hypot(c - a, d - b) + .1), ((a + c) / 2, .14, (b + d) / 2),
              (0, math.degrees(math.atan2(c - a, d - b)), 0), color='black', shadow=False)


# ---------------------------------------------------------------- placement
def build(k):
    X, Z = (lambda c: ('x', c)), (lambda c: ('z', c))
    # -- main avenue x = 0
    x, z = spot(k, X(0), -1, 51, 11, 30); bus(k, x, z, 178)
    x, z = spot(k, X(0), -1, -46, 9, 26); army_truck(k, x + .2, z - 2.6, 180)
    g = Group(k, x, z); crate(g, -1.4, 10.6, 3, 8); crate(g, 2, 11, 2.2, -14, color=OLIVE)
    x, z = spot(k, X(0), 1, -65, 9, 2); jersey(Group(k, x, z), 0, 0, l=8.8)
    x, z = spot(k, X(0), 1, -112, 9, 2); sawhorse(Group(k, x, z), 0, -.3, l=8, text='KEEP OUT')
    x, z = spot(k, X(0), -1, 110, 8, 15); police(k, x, z, 5)
    # -- main avenue z = 0
    x, z = spot(k, Z(0), -1, -48, 9, 15); car(k, x, z, 98, 'sedan', 'red', hood=True)
    x, z = spot(k, Z(0), 1, 48, 9, 15); car(k, x, z, -82, 'pickup', 'plaster_blue')
    x, z = spot(k, Z(0), 1, -110, 8, 15); car(k, x, z, 86, 'sedan', burnt=True, hood=True)
    x, z = spot(k, Z(0), -1, 111, 8, 20)
    car(k, x + 2.8, z, 95, 'hatch', 'green'); tyres(Group(k, x, z), -8.2, 1.6, 3); tyres(Group(k, x, z), -8.2, -1.6, 2)
    # -- east street x = 84
    x, z = spot(k, X(84), 1, -111, 8, 15); car(k, x, z, 5, 'sedan', 'blue')
    x, z = spot(k, X(84), -1, -44, 14, 9); car(k, x, z, 96, 'hatch', burnt=True)          # crashed across a lane
    x, z = spot(k, X(84), 1, 40, 8, 15); car(k, x, z, 175, 'van', 'plaster')
    x, z = spot(k, X(84), -1, 111, 8, 2); sawhorse(Group(k, x, z), 0, -.3, l=7.4, text='ROAD CLOSED')
    # -- west street x = -84
    x, z = spot(k, X(-84), -1, -111, 8, 6); g = Group(k, x, z); jersey(g, 0, -1.8, 0); jersey(g, 0, 1.6, 4, stripe='white')
    x, z = spot(k, X(-84), 1, -42, 8, 15); car(k, x, z, 3, 'sedan', 'paint', roll=-1)
    power_pole(k, -69.6, -45.2, 74, 13, 1.7, L=18)                                       # fell on that car
    wire(k, [(-87, -39), (-90, -35), (-89, -30), (-92, -25), (-91, -20)])
    x, z = spot(k, X(-84), -1, 44, 8, 15); car(k, x, z, -6, 'hatch', 'orange')
    x, z = spot(k, X(-84), 1, 111, 8, 8); g = Group(k, x, z)
    tyres(g, -2.4, -2.2, 4, .08); tyres(g, .8, -2.4, 3); tyres(g, -.9, .8, 5, -.06); tyres(g, 2.4, .8, 2)
    # -- north street z = -84
    x, z = spot(k, Z(-84), -1, -111, 8, 15); car(k, x, z, 264, 'pickup', 'rust', hood=True)
    x, z = spot(k, Z(-84), 1, -44, 8, 15); car(k, x, z, 266, 'van', 'plaster_green', roll=1)
    x, z = spot(k, Z(-84), -1, 44, 9, 15); taxi(k, x, z, 82)
    x, z = spot(k, Z(-84), 1, 111, 8, 7); g = Group(k, x, z); crate(g, -1.4, -1.6, 3.2, 5); crate(g, 1.9, -1.8, 2.6, -8, color=OLIVE); crate(g, .4, 1.9, 2.4, 20); crate(g, -1.4, -1.6, 2, 30, 3.2)
    # -- south street z = 84
    x, z = spot(k, X(-138), -1, 109, 6, 14); car(k, x + .05, z, 180, 'sedan', '#7a4a63', hood=True)
    x, z = spot(k, Z(84), 1, 42, 8, 15); car(k, x, z, 86, 'hatch', 'white', hood=True)
    x, z = spot(k, Z(84), -1, 111, 8, 7); g = Group(k, x, z)
    for dx, dz, yy in ((-2, -1.5, 12), (.2, -1.3, 4), (2.4, -.6, -20), (-.6, 2, 95)):
        cart(k, x + dx, z + dz, yy, False)
    # -- ring road: 6 deep at most, so that 14 stay free
    x, z = spot(k, X(138), 1, -44, 6, 14); car(k, x - .05, z, 0, 'sedan', 'plaster_green')
    x, z = spot(k, X(-138), -1, -48, 6, 9); g = Group(k, x, z); jersey(g, -1.6, 0, 90, 8.6); tyres(g, 1.3, -2, 4); tyres(g, 1.3, 1.6, 2)
    x, z = spot(k, X(-138), -1, 44, 6, 14); car(k, x + .05, z, 0, 'sedan', 'blue', hood=True)
    x, z = spot(k, Z(-138), -1, -44, 6, 10); g = Group(k, x, z); jersey(g, 0, -1.6, 0, 9); crate(g, -2.6, 1, 3, 6); crate(g, 1.4, 1.1, 2.5, -9)
    x, z = spot(k, Z(-138), -1, 44, 6, 14); car(k, x, z + .05, 90, 'van', 'plaster_blue')
    x, z = spot(k, Z(138), 1, -44, 6, 14); car(k, x, z - .05, 270, 'pickup', 'white')
    x, z = spot(k, Z(138), 1, 48, 6, 8); g = Group(k, x, z); tyres(g, -2.4, 1.3, 4); tyres(g, .6, 1.4, 3); tyres(g, -.8, -1.4, 2)

    # -- lamps: x, z, yaw (arm side), state, light
    warm = ('window_lit', 34, 2)
    S, N, W, E = 180, 0, 90, -90     # direction of the arm
    for a in ((13.2, 30, W, 'ok', warm), (13.2, -32, W, 'lean'), (-13.2, -100, E, 'ok'), (13.2, 100, W, 'broken'),
              (-32, 13.2, N, 'broken'), (30, -13.2, S, 'ok', warm), (-100, -13.2, S, 'lean'), 
              (72.8, 62, E, 'ok'), (95.2, -24, W, 'broken'), (72.8, -102, E, 'lean'), (-95.2, 24, E, 'ok'), (-72.8, 62, W, 'lean'),
              (-95.2, -62, E, 'ok', warm), (-60, -72.8, N, 'fallen'), (104, -95.2, S, 'broken'),
              (-62, 95.2, N, 'ok'), (62, 72.8, S, 'ok'), (128.8, 26, E, 'ok'), (128.8, -66, E, 'broken'),
              (-128.8, -26, W, 'lean'), (26, 128.8, S, 'ok'), (-24, -128.8, N, 'ok'), ):
        lamp(k, *a)
    # -- traffic lights
    traffic_light(k, -13.6, -13.6, 1, 'ok', 1); traffic_light(k, 13.6, 13.6, -1, 'hang')
    traffic_light(k, -13.6, -95.6, 1, 'ok'); traffic_light(k, 13.6, 72.4, -1, 'ok', 0)
    traffic_light(k, 72.4, -13.6, 1, 'hang'); traffic_light(k, -72.4, 13.6, -1, 'fallen')
    # -- signs
    for x, z, l in ((72.6, 72.6, 0), (-95.4, 72.6, 6), (95.4, -72.6, -5), (-72.6, -95.4, 0)):
        road_sign(k, x, z, 0, 'STOP', 'stop', l)
    road_sign(k, 14, -70, 0, 'EVAC ZONE', color='green', tc='white', w=5)
    road_sign(k, -14, 68, 0, 'DETOUR', lean=7)
    road_sign(k, 128.6, 97, 0, 'DEAD END', color='yellow', lean=-6)
    road_sign(k, -100, 14, 0, 'CITY EXIT', color='blue', tc='white', w=5)
    # -- loose clutter, low or thin
    for i, (x, z) in enumerate(((3, -69), (-1, -66), (4.5, -40), (-5, 101), (-3, 119), (80, 107), (86, 110), (91, 113), (76, -36), (82, -53), (52, 2), (-34, -4))):
        cone(k, x, z, i % 3 == 1, 40 * i)
    cart(k, 88, 63, 60, True); cart(k, -20, 88, 15, True); cart(k, -134, 20, 100, True)
    power_pole(k, 62, -146 + 21, 28, 0, .5, 16)
    wire(k, [(55, -139), (50, -135), (45, -136), (40, -132)])
