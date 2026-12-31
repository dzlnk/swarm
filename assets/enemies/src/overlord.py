"""The Overlord: demon king and last boss. Crowned, horned, winged, black and dark red armour with gold edges, a burning heart and a burning greatsword."""
import kit
from kit import *
from sdf import _len
from bossrig import Rig, gait, merge, euler
_cn = kit.corner_normals; kit.corner_normals = lambda s, v, f, angle=34: _cn(s, v, f, 34)

m = Monster('Overlord', 25, dict(iron='#43364a', iron2='#5c4a5f', iron3='#30263a', red='#8f1b2a', red2='#5e1220', gold='#f5b63c', gold2='#b8741f', skin='#c8413a', skin2='#8a2430', horn='#4a3236', horn2='#8a5a44', ember='#ff8a2a',
    bone='#f3e2bd', mouth='#2a0b12', mem='#b5202e', mem2='#6a1222', hot='#ffb52e', cloth='#b71f2d', cloth2='#6f1220', steel='#3a2f40', steel2='#75617a'))

def near(sh, pad=.9):
    """Same shape, but far points only get the distance to its box: many times faster for detailed segments."""
    lo, hi, c, h = sh.lo - .05, sh.hi + .05, (sh.lo + sh.hi) / 2, (sh.hi - sh.lo) / 2 + .05
    if (hi - lo).max() > 60: return sh
    def f(P):
        d = _len(np.maximum(np.abs(P - c) - h, 0)).astype(F); i = d < pad; d = np.maximum(d, pad * .5)
        if i.any(): d[i] = sh.f(P[i])
        return d
    return Shape(f, sh.lo, sh.hi)
class Fast(Seg):
    def add(s, sh, c, k=.0, mix=False, shine=0.): return super().add(near(sh), c, k, mix)
def seg(name, parent, pivot, tris, glow=None, atlas=0, res=None):
    s = Fast(name, parent, pivot, tris, res or .115, glow, atlas); m.segs[name] = s; return s
X = lambda f: (lambda x, y, z: (x * f, y, z))
def inset(poly2, w, z0=-9, z1=9, plane='xy'):
    p = prism(poly2, z0, z1, .02, plane); return p, Shape(lambda P: p.f(P) + w, p.lo, p.hi)
def plate(s, body, poly2, t, col, w=.2, front=True, plane='xy', trim='gold', k=.02):
    """Armour plate: the body surface pushed out by t, cut to a polygon, with a raised gold edge."""
    p, q = inset(poly2, w, -9 if front else 0, 0 if front else 9, plane); s.add(body.grow(t).meet(p, .03), col, k); s.add(body.grow(t + .11).meet(p, .02).cut(q, .02), trim, .01)
def spike(a, b, c, r, n=6): return curve([a, b, c], [r, r * .62, .03], n)

# --- hips: belt with a horned skull, tassets
t = seg('Torso', None, (0, 10.8, 0), 1100)
hip = egg((0, 11.0, 0), (2.25, 1.45, 1.7)); t.add(hip, 'iron3').add(cap((0, 11.6, 0), (0, 12.8, -.05), 1.75, 1.7), 'skin', .2)
t.add(ring((0, 11.75, 0), 1.95, .36, squash=1.25), 'iron', .03).add(ring((0, 12.12, 0), 1.98, .14), 'gold', .01).add(ring((0, 11.38, 0), 2.04, .14), 'gold', .01)
for f in (1, -1):
    x = X(f)
    for i in range(3):                                                                          # overlapping side plates
        a = (28, 62, 100)[i] * f; sh = prism([(-.95, 11.8), (.95, 11.8), (1.05, 9.7), (0, 8.9), (-1.05, 9.7)], -.22, .12, .06); q = inset([(-.95, 11.8), (.95, 11.8), (1.05, 9.7), (0, 8.9), (-1.05, 9.7)], .2)[1]
        pl = lambda s: s.rot(10, 0, 0, (0, 11.8, 0)).move(0, 0, -2.1).rot(0, -a, 0); t.add(pl(sh), ['red', 'iron', 'red'][i], .01).add(pl(prism([(-.95, 11.8), (.95, 11.8), (1.05, 9.7), (0, 8.9), (-1.05, 9.7)], -.33, .05, .04).cut(q, .01)), 'gold', .01)
t.add(egg((0, 11.8, -2.15), (.72, .66, .5)), 'gold', .02).add(box((0, 11.25, -2.2), (.7, .5, .5), .15), 'gold', .1)
for f in (1, -1):
    t.cut(ball((.27 * f, 11.82, -2.6), .19), 'mouth', .03); t.add(spike((.5 * f, 12.1, -2.2), (1.05 * f, 12.4, -2.4), (1.2 * f, 13.0, -2.5), .2), 'gold', .02)

# --- chest: burning heart behind a split breastplate
c = seg('Chest', 'Torso', (0, 12.5, 0), 3300)
body = union(egg((0, 15.8, .05), (3.55, 2.35, 2.05)), cap((0, 12.7, 0), (0, 14.5, 0), 1.65, 2.3), k=.9)
c.add(body, 'skin').add(cap((-2.6, 17.4, .2), (2.6, 17.4, .2), .95), 'skin', .5).add(cap((0, 17.2, .1), (0, 18.8, -.45), 1.15, 1.0), 'skin', .3)
for f in (1, -1):
    for i in range(2): c.add(egg((.62 * f, 13.75 - i * .85, -1.85 + i * .12), (.62, .42, .32)), 'skin', .12)                            # abs
    plate(c, body, [(.35 * f, 17.6), (3.4 * f, 18.2), (3.7 * f, 15.6), (2.6 * f, 14.0), (.8 * f, 13.75), (1.35 * f, 15.5)], .32, 'iron', .22)
    plate(c, body, [(2.55 * f, 13.9), (3.6 * f, 15.2), (3.4 * f, 12.6), (1.7 * f, 11.9), (1.35 * f, 13.1)], .2, 'red', .18)
    for i in range(3): c.add(spike((1.5 * f + .55 * i * f, 16.9 - .25 * i, -2.2 + .12 * i), (1.6 * f + .6 * i * f, 17.2 - .25 * i, -2.7 + .1 * i), (1.7 * f + .65 * i * f, 17.7 - .25 * i, -2.8 + .1 * i), .2, 5), 'gold', .01)
    c.add(cap((1.6 * f, 16.6, 1.6), (1.7 * f, 16.7, 2.6), .85, .7), 'iron2', .1).add(ring((1.7 * f, 16.7, 2.45), .72, .17, 'z'), 'gold', .02)     # wing sockets
plate(c, body, [(-2.9, 18), (2.9, 18), (2.6, 14.6), (0, 12.2), (-2.6, 14.6)], .28, 'iron', .22, front=False)
for i in range(5): c.add(spike((0, 17.6 - i * 1.1, 2.0 - .06 * i), (0, 17.9 - i * 1.1, 2.7 - .06 * i), (0, 18.5 - i * 1.1, 3.0 - .1 * i), .34, 5), 'gold2' if i % 2 else 'horn2', .03)
heart = prism([(0, 17.0), (1.0, 15.6), (0, 13.9), (-1.0, 15.6)], -3.2, -1.7, .03); q = Shape(lambda P: heart.f(P) + .02, heart.lo, heart.hi)
c.add(body.grow(.42).meet(prism([(0, 17.6), (1.5, 15.6), (0, 13.2), (-1.5, 15.6)], -9, 0, .02)), 'gold', .02); c.cut(heart, 'mouth', .02)
col = cone((0, 17.7, .1), (0, 19.1, .3), 2.0, 2.55, .04).cut(cone((0, 17.8, .05), (0, 19.4, .3), 1.65, 2.35, .02)).cut(half((0, .35, -1), 6.95), .02)       # high collar open in front
c.add(col, 'red', .03)
for i in range(7): w = math.radians(-105 + i * 35); c.add(spike((2.3 * math.sin(w), 18.7, .25 + 2.3 * math.cos(w)), (2.6 * math.sin(w), 19.4, .3 + 2.6 * math.cos(w)), (2.65 * math.sin(w), 20.3 if i % 2 else 19.8, .3 + 2.7 * math.cos(w)), .3, 5), 'gold', .02)
c.paint(both_masks(noise(.9, 2, 3), grad('y', 15, 12.5)), 'skin2', amount=.6)

# --- head
h = seg('Head', 'Chest', (0, 18.7, -.4), 3200, res=.085)
h.add(egg((0, 20.5, -.75), (1.5, 1.45, 1.5)), 'skin').add(box((0, 19.55, -1.35), (2.1, 1.25, 1.7), .4), 'skin', .5)
for f in (1, -1):
    h.add(cap((.95 * f, 19.75, -1.75), (1.2 * f, 19.95, -.9), .42, .4), 'skin', .2)                                                          # cheekbones
    h.cut(egg((.62 * f, 20.2, -2.15), (.44, .3, .5)).rot(0, 0, 22 * f, (.62 * f, 20.2, -2.1)), 'mouth', .08)
    h.add(cap((.16 * f, 20.38, -2.42), (1.25 * f, 20.95, -1.85), .27, .3), 'skin2', .08)                                                     # angry brow
    h.cut(egg((.15 * f, 19.72, -2.4), (.11, .2, .2)), 'mouth', .02)
    big = [(1.1 * f, 20.9, -.5), (2.6 * f, 21.0, .1), (4.0 * f, 21.9, .1), (4.55 * f, 23.3, -.7), (4.0 * f, 24.5, -1.7), (3.1 * f, 25.1, -2.4)]
    h.add(curve(big, [.82, .8, .66, .5, .3, .04], 14), 'horn', .05)
    for i, (p, r) in enumerate([((2.0 * f, 20.92, -.13), .86), ((2.75 * f, 21.08, .12), .84), ((3.45 * f, 21.45, .15), .77)]): h.add(ring(p, r, .11, 'x').rot(0, 0, (4, 16, 32)[i] * f, p), 'gold' if i != 1 else 'horn2', .02)
    h.add(curve([(1.2 * f, 20.0, -.2), (2.2 * f, 19.6, .35), (2.75 * f, 18.7, .0), (2.55 * f, 17.9, -.9), (2.1 * f, 17.75, -1.7)], [.5, .48, .38, .24, .04], 9), 'horn2', .05)       # second, curled pair
    h.add(spike((.62 * f, 19.25, -2.05), (.64 * f, 18.9, -2.25), (.6 * f, 18.3, -2.3), .19, 5), 'bone', .01).add(cone((.25 * f, 19.1, -2.15), (.25 * f, 18.75, -2.2), .13, .03), 'bone', .01)
h.add(cap((0, 20.25, -2.3), (0, 19.75, -2.5), .15, .24), 'skin', .15); h.cut(box((0, 18.95, -1.7), (1.55, .35, 1.5), .1), 'mouth', .03)
h.add(cone((0, 21.25, -.72), (0, 21.85, -.7), 1.56, 1.62, .04), 'gold', .02).add(ring((0, 21.25, -.72), 1.58, .13), 'gold2', .01)                           # crown
for i in range(9):
    w = math.radians(i * 40); H = [3.0, 1.5, 2.0, 1.4, 1.9, 1.9, 1.4, 2.0, 1.5][i]; s_, k_ = math.sin(w), -math.cos(w); pr = prism([(-.4, 21.7), (.4, 21.7), (.16, 21.7 + H * .55), (0, 21.7 + H), (-.16, 21.7 + H * .55)], -1.72, -1.42, .04)
    h.add(pr.rot(7, 0, 0, (0, 21.6, -1.55)).rot(0, -math.degrees(w), 0).move(0, 0, -.7), 'gold', .02)
h.cut(egg((0, 21.75, -2.45), (.34, .5, .3)), 'mouth', .02)
h.paint(lambda P: clamp((P[:, 1] - 23.0) / 1.6, 0, 1) * (np.abs(P[:, 0]) > 2.2), 'ember'); h.paint(lambda P: cracks(1.1, .1, 4)(P) * (np.abs(P[:, 0]) > 2.2) * clamp((P[:, 1] - 20.6) / 2, 0, 1), 'hot', amount=.7)
h.paint(union(cap((-.95, 20.9, -2.4), (-.8, 19.5, -2.4), .07), cap((-.65, 20.75, -2.5), (-.55, 19.6, -2.5), .05)), 'mouth', .03)                                # old scars
j = seg('Jaw', 'Head', (0, 19.3, -.7), 620, res=.085)
j.add(box((0, 18.5, -1.45), (1.65, .62, 1.75), .26), 'skin').add(egg((0, 18.35, -2.2), (.55, .42, .4)), 'skin', .2)
for f in (1, -1):
    j.add(spike((.68 * f, 18.7, -2.1), (.8 * f, 19.15, -2.4), (.82 * f, 19.7, -2.4), .2, 5), 'bone', .01).add(cone((.25 * f, 18.7, -2.15), (.25 * f, 19.05, -2.2), .13, .03), 'bone', .01)
    j.add(spike((.5 * f, 18.2, -1.9), (.6 * f, 17.6, -2.3), (.45 * f, 16.9, -2.7), .28, 5), 'horn2', .05)
j.add(spike((0, 18.2, -2.2), (0, 17.4, -2.7), (0, 16.3, -3.0), .36, 6), 'horn2', .05).add(ring((0, 17.5, -2.64), .3, .1), 'gold', .01); j.paint(grad('y', 17.6, 16.4), 'ember')

# --- arms
def arm(d, f):
    x = X(f); a = seg('Arm' + d, 'Chest', x(3.75, 17.2, 0), 1150, atlas=1)
    a.add(ball(x(3.95, 17.0, 0), 1.35), 'skin').add(tube([x(3.95, 17.0, 0), x(4.65, 15.2, .05), x(4.95, 13.4, .1)], [1.25, 1.0, .88]), 'skin', .1).add(egg(x(4.55, 15.2, -.45), (.8, 1.0, .75)), 'skin', .2)
    a.add(ring(x(4.8, 14.1, .1), 1.0, .17, squash=1.6).rot(0, 0, 12 * f, x(4.8, 14.1, .1)), 'gold', .01)
    dome = egg(x(4.3, 17.3, 0), (2.0, 1.75, 2.05)); pc = x(4.3, 17.3, 0)
    for i in range(3):                                                                          # three lames
        s = dome.scale(1).grow(.30 - .16 * i).meet(half((-.35 * f, -1, 0), -(16.9 + 1.5 - .85 * i) - .35 * 4.3 + (.6 if i else 0) - 0), .02) if i == 0 else dome.grow(.24 - .12 * i).meet(half((-.35 * f, -1, 0), -(17.45 - .8 * i) - 1.5), .02)
        a.add(s, ['iron', 'red', 'iron'][i], .01)
        yy = (16.9 + 1.5) + 1.5 - .6 + .0 if i == 0 else 17.45 - .8 * i + 1.5
        a.add(dome.grow(.36 - .14 * i).meet(half((-.35 * f, -1, 0), -yy)).meet(half((.35 * f, 1, 0), yy + .24)), 'gold', .01)
    if f > 0:                                                                                   # right shoulder: horned beast skull
        a.add(egg(x(4.7, 18.9, -.6), (1.0, .85, 1.15)), 'bone', .05).add(box(x(4.7, 18.5, -1.75), (1.05, .7, 1.1), .25), 'bone', .2)
        for g in (1, -1):
            a.cut(ball(x(4.7 + .45 * g, 18.95, -1.5), .3), 'mouth', .04).add(curve([x(4.7 + .7 * g, 19.3, -.4), x(4.7 + 1.5 * g, 20.0, -.2), x(4.7 + 1.6 * g, 21.0, -.8)], [.35, .26, .03], 7), 'horn2', .03)
            for z in (-1.5, -2.05): a.add(cone(x(4.7 + .35 * g, 18.25, z), x(4.7 + .35 * g, 17.75, z - .05), .16, .03), 'bone', .01)
    else:                                                                                       # left: a fan of blades
        for i, (z, L) in enumerate(((-1.2, 1.9), (-.4, 2.7), (.45, 3.1), (1.3, 2.3))): a.add(curve([x(4.9, 18.5, z), x(5.7 + .1 * L, 19.0 + .3 * L, z * 1.15), x(5.6 + .5 * L, 18.9 + .85 * L, z * 1.5)], [.5, .36, .03], 7), 'iron2' if i % 2 else 'gold', .03)
    a.paint(noise(1.0, 2, 6), 'skin2', amount=.25)
    b = seg('Fore' + d, 'Arm' + d, x(4.95, 13.4, .1), 1250, atlas=1)
    b.add(ball(x(4.95, 13.4, .1), .95), 'skin').add(cap(x(4.95, 13.3, .1), x(5.2, 10.6, -.2), .85, .72), 'skin')
    vam = cone(x(5.0, 12.9, 0), x(5.2, 10.5, -.22), 1.32, .98, .06); b.add(vam, 'iron', .01).add(ring(x(5.0, 12.85, 0), 1.28, .16), 'gold', .01).add(ring(x(5.2, 10.6, -.2), 1.0, .15), 'gold', .01)
    b.add(prism([(-1.2, 12.9), (.9, 12.9), (.55, 11.9), (0, 11.0), (-.7, 11.9)], 0, 1.6, .05, 'zy').move(f * 5.0 - (1.6 if f < 0 else 0), 0, 0).meet(vam.grow(.2)), 'red', .01)
    for i in range(3): b.add(spike(x(5.9, 12.6 - .75 * i, .25), x(6.7, 13.0 - .75 * i, .5), x(7.1 - .15 * i, 13.9 - .85 * i, .6), .34 - .05 * i, 5), 'gold', .02)
    if f > 0:                                                                                   # fist closed round the hilt (axis Z)
        b.add(box((5.25, 9.55, -.35), (1.55, 1.45, 1.85), .4), 'iron2', .1)
        for i in range(4): b.add(tube([(6.05, 9.95, -1.05 + .46 * i), (6.0, 9.0, -1.05 + .46 * i), (5.2, 8.72, -1.05 + .46 * i), (4.55, 9.1, -1.05 + .46 * i)], .25), 'iron', .03)
        b.add(tube([(4.6, 10.1, -1.0), (4.45, 9.4, -1.4), (5.0, 8.95, -1.5)], [.32, .3, .24]), 'iron', .05)
    else:                                                                                       # open hand with claws
        b.add(egg((-5.25, 9.75, -.3), (.62, .85, .95)), 'skin', .15)
        for i, z in enumerate((-1.0, -.42, .16, .68)):
            q = [(-5.3, 9.4, z), (-5.55, 8.4, z * 1.35 - .15), (-5.2, 7.5, z * 1.5 - .35)]; b.add(curve(q, [.33, .3, .25], 6), 'skin', .06).add(spike(q[2], (-5.0, 7.1, z * 1.55 - .5), (-4.65, 6.6, z * 1.55 - .7), .25, 5), 'horn', .01)
        b.add(curve([(-5.0, 10.0, -1.0), (-4.7, 9.2, -1.6), (-4.5, 8.5, -1.75)], [.34, .3, .24], 5), 'skin', .06).add(spike((-4.5, 8.5, -1.75), (-4.45, 8.1, -1.85), (-4.4, 7.6, -1.8), .23, 4), 'horn', .01)
arm('R', 1); arm('L', -1)

# --- legs
def leg(d, f):
    x = X(f); a = seg('Leg' + d, 'Torso', x(1.45, 10.8, 0), 480, atlas=1); th = cap(x(1.45, 10.6, 0), x(1.95, 6.3, 0), 1.35, .95); a.add(th, 'iron3')
    plate(a, th, [(.3 * f, 10.2), (3.4 * f, 10.2), (3.3 * f, 7.6), (1.95 * f, 6.7), (.8 * f, 7.6)], .2, 'red', .18)
    b = seg('Shin' + d, 'Leg' + d, x(1.95, 6.3, 0), 800, atlas=1); sh = cap(x(1.95, 6.2, 0), x(2.1, 1.9, .25), .98, .78); b.add(sh, 'iron3').add(egg(x(1.98, 4.6, .35), (1.05, 1.5, .95)), 'iron3', .2)
    sg = union(sh, egg(x(1.98, 4.6, .2), (1.05, 1.6, 1.0)), k=.2); plate(b, sg, [(.5 * f, 5.6), (1.95 * f, 6.1), (3.4 * f, 5.6), (3.1 * f, 2.6), (2.1 * f, 1.7), (1.1 * f, 2.6)], .24, 'iron', .2)
    b.add(egg(x(1.95, 6.35, -.75), (.95, .95, .62)), 'gold', .02).add(spike(x(1.95, 6.6, -1.1), x(1.95, 7.1, -1.7), x(1.95, 7.9, -1.9), .42, 6), 'gold', .05)
    for i in range(2): b.add(spike(x(2.9, 5.2 - i * 1.2, .3), x(3.6, 5.5 - i * 1.2, .5), x(3.9, 6.2 - i * 1.2, .7), .32, 5), 'gold2', .02)
    o = seg('Foot' + d, 'Shin' + d, x(2.1, 1.6, .25), 560, atlas=1); fl = half((0, -1, 0), 0)
    o.add(ball(x(2.1, 1.6, .25), .92), 'iron3').add(egg(x(2.1, .75, -.4), (1.15, .95, 1.9)).meet(fl), 'iron', .15).add(ring(x(2.1, 1.75, .25), .95, .15), 'gold', .01)
    for i, (xx, z) in enumerate(((1.25, -1.9), (2.1, -2.3), (2.95, -1.9))): o.add(egg(x(xx, .5, z + .3), (.46, .55, .85)).meet(fl), 'iron2', .03).add(spike(x(xx, .55, z - .3), x(xx, .5, z - .8), x(xx, .08, z - 1.25), .3, 5).meet(fl), 'gold', .01)
    o.add(spike(x(2.1, .7, 1.1), x(2.1, .9, 1.8), x(2.1, 1.5, 2.2), .35, 5), 'gold', .02)
leg('R', 1); leg('L', -1)

# --- banner cloth
def banner(name, z, w, y1, tris, f):
    s = seg(name, 'Torso', (0, 11.4, z), tris, atlas=1); top = 11.6
    pts = [(-w * .8, top), (w * .8, top), (w, y1 + 2.0), (w * .92, y1 + .5), (w * .6, y1 + 1.5), (w * .3, y1 - .1), (0, y1 + 1.0), (-w * .35, y1 - .5), (-w * .62, y1 + 1.2), (-w * .95, y1 + .2), (-w, y1 + 2.2)]
    fold = lambda sh: Shape(lambda P: sh.f(np.stack([P[:, 0], P[:, 1], P[:, 2] - .16 * np.sin(P[:, 0] * 2.6 + .5) * clamp((top - P[:, 1]) / 3, 0, 1) - f * .05 * (top - P[:, 1])], 1).astype(F)) * .85, sh.lo - (0, 0, .8), sh.hi + (0, 0, .8))
    s.add(fold(prism(pts, z - .17, z + .17, .06)), 'cloth').paint(lambda P: clamp(np.abs(P[:, 0]) / w * 9 - 7.0, 0, 1) * (P[:, 1] > y1 + 1.7), 'gold')
    dia = lambda y, r: prism([(0, y + r * 1.4), (r, y), (0, y - r * 1.4), (-r, y)], -9, 9, .01); cy = 7.6
    s.paint(dia(cy, w * .62), 'gold', .03).paint(dia(cy, w * .46), 'cloth2', .03).paint(union(*[prism([(g * .04 * w, cy - .5 * w), (g * .1 * w, cy + .05 * w), (g * .34 * w, cy + .1 * w), (g * .3 * w, cy + .5 * w), (0, cy + .2 * w)], -9, 9, .01) for g in (1, -1)]), 'gold', .02)
    s.paint(both_masks(lambda P: clamp(noise(1.2, 2, 8)(P) + .3, 0, 1), grad('y', y1 + 3.5, y1)), 'cloth2')
banner('Cloth', -2.0, 1.35, 3.0, 420, -1); banner('Tail', 1.75, 2.0, 2.6, 420, 1)

# --- wings: bone arm, three fingers, torn membrane that glows towards the edge
def wing(d, f):
    x = X(f); W = (7.6, 21.6, 3.3)
    bow = lambda sh: Shape(lambda P: sh.f(np.stack([P[:, 0], P[:, 1], P[:, 2] - .9 * np.sin(np.pi * clamp((P[:, 1] - 8) / 14, 0, 1)) - .35 * np.sin(P[:, 0] * f * 1.15)], 1).astype(F)) * .8, sh.lo - (0, 0, 1.4), sh.hi + (0, 0, 1.4))
    mem = lambda pts: bow(prism([(a * f, b) for a, b in pts], 2.95, 3.25, .05)); Z = 3.05
    a = seg('Wing' + d, 'Chest', x(1.65, 16.7, 2.5), 620, atlas=1)
    a.add(mem([(1.5, 17.4), (4.4, 19.7), (7.7, 21.5), (8.1, 16), (8.7, 9.6), (7.2, 11.4), (6.1, 9.0), (4.9, 11.6), (3.3, 10.2), (2.6, 12.8), (1.4, 14.2)]), 'mem')
    a.add(bow(curve([x(1.6, 16.8, 2.6), x(3.4, 18.3, Z), x(5.4, 20.6, Z), x(*W[:2], Z)], [.72, .62, .52, .62], 9)), 'iron2', .05).add(bow(curve([x(3.6, 18.6, Z), x(5.4, 14, Z), x(6.1, 9.4, Z)], [.36, .24, .08], 8)), 'iron2', .05).add(bow(ring(x(4.4, 19.5, Z), .62, .16, 'x').rot(0, 0, 45 * f, x(4.4, 19.5, Z))), 'gold', .01)
    b = seg('WingTip' + d, 'Wing' + d, x(*W[:2], 3.5), 980, atlas=1)
    b.add(mem([(7.4, 21.6), (12.4, 23.7), (16.4, 23.0), (14.6, 20.6), (16.6, 16.6), (14.0, 15.9), (13.6, 11.2), (11.3, 12.6), (8.8, 9.0), (8.0, 14)]), 'mem')
    for k, (p, r) in enumerate([([(7.6, 21.6), (12, 24.0), (16.8, 22.9)], (.6, .4, .06)), ([(7.6, 21.6), (13, 20.4), (16.9, 16.2)], (.5, .3, .06)), ([(7.6, 21.6), (11.8, 17.2), (13.8, 10.6)], (.5, .28, .06)), ([(7.6, 21.6), (8.5, 15.5), (8.9, 8.6)], (.5, .3, .08))]): b.add(bow(curve([x(u, v, Z) for u, v in p], r, 9)), 'iron2' if k else 'iron', .04)
    b.add(bow(ball(x(7.6, 21.6, Z), .78)), 'gold', .05).add(bow(spike(x(7.5, 22.0, Z), x(7.3, 23.2, Z - .5), x(8.0, 24.6, Z - 1.4), .5, 7)), 'gold', .04)
    edge = lambda P: clamp((_len((P - v3(x(3.5, 20.5, 3))) * v3((.9, 1, 0))) - 5.5) / 7.5, 0, 1); on = lambda P: 1. * (P[:, 1] > -9)
    for s in (a, b):
        ism = lambda P, s=s: 1. * (np.min([o[1].f(P) for o in s.ops[1:]], 0) > .06)
        s.paint(lambda P, i=ism: i(P) * clamp(noise(.45, 2, 2)(P) + .25, 0, 1), 'mem2', amount=.7).paint(lambda P, i=ism: i(P) * edge(P) ** 2.2, 'ember', amount=.9).paint(lambda P, i=ism: i(P) * cracks(.42, .1, 6)(P) * edge(P), 'hot', amount=.8)
wing('R', 1); wing('L', -1)

# --- greatsword along -Z from the right fist
sx, sy, sz = 5.25, 9.35, -.35
s = seg('Sword', 'ForeR', (sx, sy, sz), 950, atlas=1, res=.1)
s.add(cyl((sx, sy, 1.5), (sx, sy, -2.4), .27), 'red2').add(ball((sx, sy, 1.8), .52), 'gold', .05).add(spike((sx, sy, 2.0), (sx, sy, 2.6), (sx, sy, 3.1), .34, 4), 'gold', .02)
blade = [(-2.3, .75), (-3.2, 1.25), (-4.2, .85), (-9.5, 1.15), (-10.2, 1.55), (-11.2, 1.25), (-15.6, 0)]; bl = [(z, sy + y) for z, y in blade] + [(z, sy - y) for z, y in blade[-2::-1]]
sharp = prism(bl, sx - .33, sx + .33, .02, 'zy'); s.add(sharp.meet(half((1, .30, 0), sx + .30 * sy + .36), .01).meet(half((-1, .30, 0), -sx + .30 * sy + .36), .01).meet(half((1, -.30, 0), sx - .30 * sy + .36), .01).meet(half((-1, -.30, 0), -sx - .30 * sy + .36), .01), 'steel', .01)
for g in (1, -1):
    s.add(curve([(sx, sy, -2.2), (sx, sy + 1.3 * g, -2.3), (sx, sy + 2.3 * g, -3.1), (sx, sy + 2.5 * g, -4.4)], [.55, .45, .32, .04], 9), 'gold', .04)
s.add(egg((sx, sy, -2.4), (.55, .75, .7)), 'gold', .05); s.paint(lambda P: 1. * (np.abs(P[:, 1] - sy) > .62) * (P[:, 2] < -4.6), 'steel2', amount=.8)
fl = [(-3.4, 1.15), (-4.6, 1.55), (-5.0, 1.1), (-6.4, 1.75), (-6.7, 1.2), (-8.3, 1.9), (-8.6, 1.35), (-10.4, 2.35), (-10.9, 1.6), (-12.4, 2.0), (-12.8, 1.2), (-14.4, 1.35), (-14.7, .7), (-17.2, 0)]
g = seg('SwordFire', 'Sword', (sx, sy, sz), 420, glow='#ff7a1e')
low = [(z + .7, y * .9) for z, y in fl[-2::-1]]; g.add(prism([(z, sy + y) for z, y in fl] + [(z, sy - y) for z, y in low], sx - .13, sx + .13, .03, 'zy'), 'hot').add(prism([(-3.3, sy + .2), (-13.6, sy + .13), (-13.6, sy - .13), (-3.3, sy - .2)], sx - .42, sx + .42, .02, 'zy'), 'hot')

# --- fire inside
e = seg('Eyes', 'Head', (0, 20.2, -1.8), 380, glow='#ffc92e', res=.06)
for f in (1, -1): e.add(egg((.63 * f, 20.13, -2.0), (.36, .19, .2)).rot(0, 0, 20 * f, (.63 * f, 20.13, -2.0)), 'hot').add(cone((.95 * f, 20.3, -2.05), (1.45 * f, 20.75, -1.75), .1, .02, .01), 'hot')
e.add(egg((0, 18.98, -1.5), (.72, .2, .75)), 'hot').add(egg((0, 21.75, -2.3), (.24, .38, .22)), 'hot')
k = seg('Core', 'Chest', (0, 15.5, -2), 420, glow='#ff8a1e', res=.07); k.add(Shape(lambda P: heart.f(P) + .12, heart.lo, heart.hi).meet(half((0, 0, -1), 2.2)), 'hot')
for f in (1, -1):                                                                               # heat running out over the plates
    for p in ([(.9, 15.2), (1.6, 14.9), (2.0, 15.2), (2.9, 14.8)], [(.75, 16.2), (1.4, 16.6), (1.7, 16.3)], [(.6, 14.4), (1.1, 13.9), (1.0, 13.3), (1.5, 12.9)]):
        k.add(body.grow(.40).meet(union(*[prism([(a[0] * f, a[1] + .1), (b_[0] * f, b_[1] + .07), (b_[0] * f, b_[1] - .07), (a[0] * f, a[1] - .1)], -6, 0, .01) for a, b_ in zip(p, p[1:])])), 'hot')

exec(open(os.path.join(HERE, 'overlord_anim.py')).read()) if os.path.exists(os.path.join(HERE, 'overlord_anim.py')) else None
if __name__ == '__main__':
    if not m.clips: m.clip('idle', 1, [(0, 'spline', {'Torso': (0, 0, 0)})])
    main(m)
