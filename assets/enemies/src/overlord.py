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
def plate(s, body, poly2, t, col, w=.26, front=True, plane='xy', trim='gold', k=.02):
    """Armour plate: the body surface pushed out by t, cut to a polygon, with a raised gold edge."""
    p, q = inset(poly2, w, -9 if front else 0, 0 if front else 9, plane); s.add(body.grow(t).meet(p, .03), col, k); s.add(body.grow(t + .13).meet(p, .02).cut(q, .02), trim, .01)
def spike(a, b, c, r, n=6): return curve([a, b, c], [r, r * .62, .03], n)

# --- hips: belt with a horned skull, tassets
t = seg('Torso', None, (0, 10.8, 0), 1000)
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
c = seg('Chest', 'Torso', (0, 12.5, 0), 3000)
body = union(egg((0, 15.8, .05), (3.55, 2.35, 2.05)), cap((0, 12.7, 0), (0, 14.5, 0), 1.65, 2.3), k=.9)
c.add(body, 'skin').add(cap((-2.6, 17.4, .2), (2.6, 17.4, .2), .95), 'skin', .5).add(cap((0, 17.2, .1), (0, 18.8, -.45), 1.15, 1.0), 'skin', .3)
for f in (1, -1):
    for i in range(2): c.add(egg((.62 * f, 13.75 - i * .85, -1.85 + i * .12), (.62, .42, .32)), 'skin', .12)                            # abs
    plate(c, body, [(.35 * f, 17.6), (3.4 * f, 18.2), (3.7 * f, 15.6), (2.6 * f, 14.0), (.8 * f, 13.75), (1.35 * f, 15.5)], .32, 'iron', .3)
    plate(c, body, [(2.0 * f, 14.3), (3.8 * f, 15.3), (3.6 * f, 12.3), (1.75 * f, 11.9), (1.6 * f, 13.2)], .2, 'red', .26)
    for i in range(3): c.add(spike((1.5 * f + .55 * i * f, 16.9 - .25 * i, -2.2 + .12 * i), (1.6 * f + .6 * i * f, 17.2 - .25 * i, -2.7 + .1 * i), (1.7 * f + .65 * i * f, 17.7 - .25 * i, -2.8 + .1 * i), .2, 5), 'gold', .01)
    c.add(cap((1.6 * f, 16.6, 1.6), (1.7 * f, 16.7, 2.6), .85, .7), 'iron2', .1).add(ring((1.7 * f, 16.7, 2.45), .72, .17, 'z'), 'gold', .02)     # wing sockets
plate(c, body, [(-2.9, 18), (2.9, 18), (2.6, 14.6), (0, 12.2), (-2.6, 14.6)], .28, 'iron', .3, front=False)
for i in range(5): c.add(spike((0, 17.6 - i * 1.1, 2.0 - .06 * i), (0, 17.9 - i * 1.1, 2.7 - .06 * i), (0, 18.5 - i * 1.1, 3.0 - .1 * i), .34, 5), 'gold2' if i % 2 else 'horn2', .03)
heart = prism([(0, 17.0), (1.0, 15.6), (0, 13.9), (-1.0, 15.6)], -3.2, -1.7, .03); q = Shape(lambda P: heart.f(P) + .02, heart.lo, heart.hi)
c.add(body.grow(.42).meet(prism([(0, 17.6), (1.5, 15.6), (0, 13.2), (-1.5, 15.6)], -9, 0, .02)), 'gold', .02); c.cut(heart, 'mouth', .02)
col = cone((0, 17.7, .1), (0, 19.1, .3), 2.0, 2.55, .04).cut(cone((0, 17.8, .05), (0, 19.4, .3), 1.65, 2.35, .02)).cut(half((0, .35, -1), 6.95), .02)       # high collar open in front
c.add(col, 'red', .03)
for i in range(7): w = math.radians(-105 + i * 35); c.add(spike((2.3 * math.sin(w), 18.7, .25 + 2.3 * math.cos(w)), (2.6 * math.sin(w), 19.4, .3 + 2.6 * math.cos(w)), (2.65 * math.sin(w), 20.3 if i % 2 else 19.8, .3 + 2.7 * math.cos(w)), .3, 5), 'gold', .02)
c.paint(both_masks(noise(.9, 2, 3), grad('y', 15, 12.5)), 'skin2', amount=.6)

# --- head
h = seg('Head', 'Chest', (0, 18.7, -.4), 2750, res=.085)
h.add(egg((0, 20.5, -.75), (1.5, 1.45, 1.5)), 'skin').add(box((0, 19.55, -1.35), (2.35, 1.3, 1.8), .4), 'skin', .5)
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
for xq in (0, .5, -.5): h.add(cone((xq, 19.15, -2.2), (xq, 18.86, -2.24), .14, .04), 'bone', .01)
h.add(cap((0, 20.25, -2.3), (0, 19.75, -2.5), .15, .24), 'skin', .15); h.cut(box((0, 18.95, -1.7), (1.8, .45, 1.6), .1), 'mouth', .03)
h.add(cone((0, 21.25, -.72), (0, 21.85, -.7), 1.56, 1.62, .04), 'gold', .02).add(ring((0, 21.25, -.72), 1.58, .13), 'gold2', .01)                           # crown
for i in range(9):
    w = math.radians(i * 40); H = [3.0, 1.5, 2.0, 1.4, 1.9, 1.9, 1.4, 2.0, 1.5][i]; s_, k_ = math.sin(w), -math.cos(w); pr = prism([(-.4, 21.7), (.4, 21.7), (.16, 21.7 + H * .55), (0, 21.7 + H), (-.16, 21.7 + H * .55)], -1.72, -1.42, .04)
    h.add(pr.rot(7, 0, 0, (0, 21.6, -1.55)).rot(0, -math.degrees(w), 0).move(0, 0, -.7), 'gold', .02)
h.cut(egg((0, 21.75, -2.45), (.34, .5, .3)), 'mouth', .02)
h.paint(lambda P: clamp((P[:, 1] - 23.0) / 1.6, 0, 1) * (np.abs(P[:, 0]) > 2.2), 'ember'); h.paint(lambda P: cracks(1.1, .1, 4)(P) * (np.abs(P[:, 0]) > 2.2) * clamp((P[:, 1] - 20.6) / 2, 0, 1), 'hot', amount=.7)
h.paint(union(cap((-.95, 20.9, -2.4), (-.8, 19.5, -2.4), .07), cap((-.65, 20.75, -2.5), (-.55, 19.6, -2.5), .05)), 'mouth', .03)                                # old scars
j = seg('Jaw', 'Head', (0, 19.3, -.7), 640, res=.085)
j.add(box((0, 18.5, -1.45), (2.15, .7, 1.95), .28), 'skin').add(egg((0, 18.35, -2.35), (.8, .5, .45)), 'skin', .2)
for f in (1, -1):
    j.add(spike((.82 * f, 18.7, -2.1), (.98 * f, 19.2, -2.5), (1.0 * f, 19.9, -2.5), .26, 6), 'bone', .01)
    for q in (.2, .52): j.add(cone((q * f, 18.7, -2.3), (q * f, 19.12, -2.35), .15, .03), 'bone', .01)
    j.add(spike((.5 * f, 18.2, -1.9), (.6 * f, 17.6, -2.3), (.45 * f, 16.9, -2.7), .28, 5), 'horn2', .05)
j.add(spike((0, 18.2, -2.2), (0, 17.4, -2.7), (0, 16.3, -3.0), .36, 6), 'horn2', .05).add(ring((0, 17.5, -2.64), .3, .1), 'gold', .01); j.paint(grad('y', 17.6, 16.4), 'ember')

# --- arms
def arm(d, f):
    x = X(f); a = seg('Arm' + d, 'Chest', x(3.75, 17.2, 0), 960, atlas=1)
    a.add(ball(x(3.95, 17.0, 0), 1.35), 'skin').add(tube([x(3.95, 17.0, 0), x(4.65, 15.2, .05), x(4.95, 13.4, .1)], [1.25, 1.0, .88]), 'skin', .1).add(egg(x(4.55, 15.2, -.45), (.8, 1.0, .75)), 'skin', .2)
    a.add(ring(x(4.8, 14.1, .1), 1.0, .17, squash=1.6).rot(0, 0, 12 * f, x(4.8, 14.1, .1)), 'gold', .01)
    dome = egg(x(4.3, 17.3, 0), (2.0, 1.75, 2.05))
    up = lambda c_: half((-.35 * f, -1, 0), -c_ / 1.0595)
    for i in range(3):                                                                          # three lames
        cc = (18.9, 18.0, 17.1)[i]; w = dome.grow(.30 - .13 * i); a.add(w.meet(up(cc), .02), ['iron', 'red', 'iron'][i], .01); a.add(w.grow(.09).meet(up(cc), .01).cut(up(cc + .24), .01), 'gold', .01)
    if f > 0:                                                                                   # right shoulder: horned beast skull
        a.add(egg(x(4.7, 18.9, -.6), (1.0, .85, 1.15)), 'bone', .05).add(box(x(4.7, 18.5, -1.75), (1.05, .7, 1.1), .25), 'bone', .2)
        for g in (1, -1):
            a.cut(ball(x(4.7 + .45 * g, 18.95, -1.5), .3), 'mouth', .04).add(curve([x(4.7 + .7 * g, 19.3, -.4), x(4.7 + 1.5 * g, 20.0, -.2), x(4.7 + 1.6 * g, 21.0, -.8)], [.35, .26, .03], 7), 'horn2', .03)
            for z in (-1.5, -2.05): a.add(cone(x(4.7 + .35 * g, 18.25, z), x(4.7 + .35 * g, 17.75, z - .05), .16, .03), 'bone', .01)
    else:                                                                                       # left: a fan of blades
        for i, (z, L) in enumerate(((-1.2, 1.9), (-.4, 2.7), (.45, 3.1), (1.3, 2.3))): a.add(curve([x(4.9, 18.5, z), x(5.7 + .1 * L, 19.0 + .3 * L, z * 1.15), x(5.6 + .5 * L, 18.9 + .85 * L, z * 1.5)], [.5, .36, .03], 7), 'iron2' if i % 2 else 'gold', .03)
    a.paint(noise(1.0, 2, 6), 'skin2', amount=.25)
    b = seg('Fore' + d, 'Arm' + d, x(4.95, 13.4, .1), 1050, atlas=1)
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
    x = X(f); a = seg('Leg' + d, 'Torso', x(1.45, 10.8, 0), 450, atlas=1); th = cap(x(1.45, 10.6, 0), x(1.95, 6.3, 0), 1.55, 1.12); a.add(th, 'iron3')
    plate(a, th, [(.3 * f, 10.2), (3.4 * f, 10.2), (3.3 * f, 7.6), (1.95 * f, 6.7), (.8 * f, 7.6)], .2, 'red', .26)
    b = seg('Shin' + d, 'Leg' + d, x(1.95, 6.3, 0), 660, atlas=1); sh = cap(x(1.95, 6.2, 0), x(2.1, 1.9, .25), .98, .85); b.add(sh, 'iron3').add(egg(x(1.98, 4.4, .35), (1.3, 1.7, 1.2)), 'iron3', .2)
    sg = union(sh, egg(x(1.98, 4.4, .25), (1.32, 1.8, 1.25)), k=.2); plate(b, sg, [(.5 * f, 5.6), (1.95 * f, 6.1), (3.4 * f, 5.6), (3.1 * f, 2.6), (2.1 * f, 1.7), (1.1 * f, 2.6)], .24, 'iron', .27)
    b.add(egg(x(1.95, 6.35, -.75), (.95, .95, .62)), 'gold', .02).add(spike(x(1.95, 6.6, -1.1), x(1.95, 7.1, -1.7), x(1.95, 7.9, -1.9), .42, 6), 'gold', .05)
    for i in range(2): b.add(spike(x(2.9, 5.2 - i * 1.2, .3), x(3.6, 5.5 - i * 1.2, .5), x(3.9, 6.2 - i * 1.2, .7), .32, 5), 'gold2', .02)
    o = seg('Foot' + d, 'Shin' + d, x(2.1, 1.6, .25), 450, atlas=1); fl = half((0, -1, 0), 0)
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
banner('Cloth', -2.0, 1.35, 3.0, 320, -1); banner('Tail', 1.75, 2.0, 2.6, 300, 1)

# --- wings: bone arm, three fingers, torn membrane that glows towards the edge
def wing(d, f):
    x = X(f); W = (7.6, 21.6, 3.3)
    bow = lambda sh: Shape(lambda P: sh.f(np.stack([P[:, 0], P[:, 1], P[:, 2] - .9 * np.sin(np.pi * clamp((P[:, 1] - 8) / 14, 0, 1)) - .35 * np.sin(P[:, 0] * f * 1.15)], 1).astype(F)) * .8, sh.lo - (0, 0, 1.4), sh.hi + (0, 0, 1.4))
    mem = lambda pts: bow(prism([(a * f, b) for a, b in pts], 2.95, 3.25, .05)); Z = 3.05
    a = seg('Wing' + d, 'Chest', x(1.65, 16.7, 2.5), 520, atlas=1)
    a.add(mem([(1.5, 17.4), (4.4, 19.7), (7.7, 21.5), (8.1, 16), (8.7, 9.6), (7.2, 11.4), (6.1, 9.0), (4.9, 11.6), (3.3, 10.2), (2.6, 12.8), (1.4, 14.2)]), 'mem')
    a.add(bow(curve([x(1.6, 16.8, 2.6), x(3.4, 18.3, Z), x(5.4, 20.6, Z), x(*W[:2], Z)], [.72, .62, .52, .62], 9)), 'iron2', .05).add(bow(curve([x(3.6, 18.6, Z), x(5.4, 14, Z), x(6.1, 9.4, Z)], [.36, .24, .08], 8)), 'iron2', .05).add(bow(ring(x(4.4, 19.5, Z), .62, .16, 'x').rot(0, 0, 45 * f, x(4.4, 19.5, Z))), 'gold', .01)
    b = seg('WingTip' + d, 'Wing' + d, x(*W[:2], 3.5), 840, atlas=1)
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
s = seg('Sword', 'ForeR', (sx, sy, sz), 800, atlas=1, res=.1)
s.add(cyl((sx, sy, 1.5), (sx, sy, -2.4), .27), 'red2').add(ball((sx, sy, 1.8), .52), 'gold', .05).add(spike((sx, sy, 2.0), (sx, sy, 2.6), (sx, sy, 3.1), .34, 4), 'gold', .02)
blade = [(-2.3, .75), (-3.2, 1.25), (-4.2, .85), (-9.5, 1.15), (-10.2, 1.55), (-11.2, 1.25), (-15.6, 0)]; bl = [(z, sy + y) for z, y in blade] + [(z, sy - y) for z, y in blade[-2::-1]]
sharp = prism(bl, sx - .33, sx + .33, .02, 'zy'); s.add(sharp.meet(half((1, .13, 0), sx + .13 * sy + .36), .01).meet(half((-1, .13, 0), -sx + .13 * sy + .36), .01).meet(half((1, -.13, 0), sx - .13 * sy + .36), .01).meet(half((-1, -.13, 0), -sx - .13 * sy + .36), .01), 'steel', .01)
for g in (1, -1):
    s.add(curve([(sx, sy, -2.2), (sx, sy + 1.3 * g, -2.3), (sx, sy + 2.3 * g, -3.1), (sx, sy + 2.5 * g, -4.4)], [.55, .45, .32, .04], 9), 'gold', .04)
s.add(egg((sx, sy, -2.4), (.55, .75, .7)), 'gold', .05); s.paint(lambda P: 1. * (np.abs(P[:, 1] - sy) > .62) * (P[:, 2] < -4.6), 'steel2', amount=.8)
fl = [(-3.4, 1.15), (-4.6, 1.55), (-5.0, 1.1), (-6.4, 1.75), (-6.7, 1.2), (-8.3, 1.9), (-8.6, 1.35), (-10.4, 2.35), (-10.9, 1.6), (-12.4, 2.0), (-12.8, 1.2), (-14.4, 1.35), (-14.7, .7), (-17.2, 0)]
g = seg('SwordFire', 'Sword', (sx, sy, sz), 300, glow='#ff7a1e')
low = [(z + .7, y * .9) for z, y in fl[-2::-1]]; g.add(prism([(z, sy + y) for z, y in fl] + [(z, sy - y) for z, y in low], sx - .1, sx + .1, .03, 'zy'), 'hot').add(prism([(-4.6, sy + .16), (-13.2, sy + .1), (-13.2, sy - .1), (-4.6, sy - .16)], sx - .42, sx + .42, .02, 'zy'), 'hot')

# --- fire inside
e = seg('Eyes', 'Head', (0, 20.2, -1.8), 260, glow='#ffc92e', res=.06)
for f in (1, -1): e.add(egg((.63 * f, 20.13, -2.0), (.36, .19, .2)).rot(0, 0, 20 * f, (.63 * f, 20.13, -2.0)), 'hot').add(cone((.95 * f, 20.3, -2.05), (1.45 * f, 20.75, -1.75), .1, .02, .01), 'hot')
e.add(egg((0, 19.0, -1.36), (.85, .3, .78)), 'hot').add(egg((0, 21.75, -2.3), (.24, .38, .22)), 'hot')
k = seg('Core', 'Chest', (0, 15.5, -2), 300, glow='#ff8a1e', res=.07); k.add(Shape(lambda P: heart.f(P) + .12, heart.lo, heart.hi).meet(half((0, 0, -1), 2.2)), 'hot')
for f in (1, -1):                                                                               # heat running out over the plates
    for p in ([(.9, 15.2), (1.6, 14.9), (2.0, 15.2), (2.9, 14.8)], [(.75, 16.2), (1.4, 16.6), (1.7, 16.3)]):
        k.add(body.grow(.40).meet(union(*[prism([(a[0] * f, a[1] + .1), (b_[0] * f, b_[1] + .07), (b_[0] * f, b_[1] - .07), (a[0] * f, a[1] - .1)], -6, 0, .01) for a, b_ in zip(p, p[1:])])), 'hot')

def bigger(s, k, c):
    """Scale a finished segment about a point."""
    c = v3(c); g = lambda sh: sh.move(*(-c)).scale(k).move(*c)
    s.ops = [(a, g(sh), *r) for a, sh, *r in s.ops]; s.paints = [(g(a) if isinstance(a, Shape) else (lambda P, a=a: a((P - c) / k + c)), *r) for a, *r in s.paints]; s.pivot = (s.pivot - c) * k + c
for n in ('Head', 'Jaw', 'Eyes'): bigger(m.segs[n], 1.12, (0, 18.9, -.5))

# --- clips ------------------------------------------------------------------------------------------
N = dict(T='Torso', C='Chest', H='Head', J='Jaw', AR='ArmR', AL='ArmL', FR='ForeR', FL='ForeL', R='@R', L='@L', WR='WingR', WL='WingL', TR='WingTipR', TL='WingTipL', S='Sword', F='SwordFire', B='Cloth', K='Tail', E='Eyes', O='Core')
LIT, DARK = (0, 0, 0, 0, 0, 0), (0, 0, 0, 0, -70, 0)
def wings(ry, rz, tip, tz=0, a=0, rx=0):
    """ry > 0 wraps forward, < 0 folds back; rz > 0 lifts; tip = same for the outer half; a = asymmetry."""
    return dict(WR=(rx, ry + a, rz), WL=(rx, -ry + a, -rz), TR=(0, tip + a, tz), TL=(0, -tip + a * .5, -tz))
def P(base=None, hand=None, sword=None, left=None, pole=(.9, -.2, .7), lpole=(.9, -.2, .7), flow=0, **k):
    """Pose. hand / left = world point for the right / left hand, sword = world orientation of the blade, flow = extra cloth swing."""
    p = {**(base or {}), **{N[a]: tuple(v) for a, v in k.items()}}; L = p.get('Torso', (0, 0, 0))[0] ; r = p.get('Torso', (0, 0, 0))[2]
    p['Cloth'] = (max(3, -L * .85 + 7 + flow), 0, -r * .8); p['Tail'] = (min(26, -L * .6 - 9 + flow), 0, -r * .8)
    if hand is not None: p['ArmR'], p['ForeR'] = rig.reach(p, 'R', hand, pole)
    if left is not None: p['ArmL'], p['ForeL'] = rig.reach(p, 'L', left, lpole)
    if sword is not None: p['Sword'] = rig.hold(p, 'Sword', 'ForeR', sword)
    return p
rig = Rig(m, sole=(-2.6, 1.6), wrist=(5.25, 9.35, -.35), base={})
STANCE = dict(R=(.9, 0, 1.3, 0, -16, 0), L=(-.7, 0, -1.3, 0, 10, 0))
IDLE = P(T=(-5, 8, 0, 0, -.75, .1), C=(-3, 6, 0), H=(3, -12, 0), J=(-5, 0, 0), AR=(6, 0, 16), AL=(14, 0, -16), FR=(28, 0, 0), FL=(34, 0, 8), sword=(-20, -24, 0), **wings(-26, 0, -34), F=LIT, E=LIT, O=LIT, **STANCE)
rig.base = IDLE
_clip = rig.clip
def clip(name, dur, keys, **k): _clip(name, dur, keys, quat=('Sword',), unroll=('ArmR', 'ForeR', 'ArmL', 'ForeL'), **k)
rig.clip = clip
def hide(t, pose):
    """While the blade is unlit, its fire waits far below the ground, whichever way the sword points."""
    if pose['SwordFire'][4] < -1: pose = dict(pose); R = m.world({b: v for b, v in pose.items() if b[0] != '@'})['Sword'][0]; pose['SwordFire'] = np.r_[0, 0, 0, R.T @ np.array([0, -70, 0])]
    return pose
LAG = dict(Head=.06, WingTipR=.10, WingTipL=.12, Cloth=.12, Tail=.14, ForeL=.07)
def SH(t0, t1, a=1.): return (t0, t1, 22, True, dict(Torso=(.9 * a, .4 * a, .8 * a, .10 * a, .13 * a, 0), Chest=(.9 * a, 0, .8 * a), Head=(1.8 * a, 1 * a, 1 * a), WingTipR=(0, 5 * a, 4 * a), WingTipL=(0, 5 * a, 4 * a)))
def TREM(t0, t1, a=1.): return (t0, t1, 24, False, dict(Chest=(.6 * a, .4 * a, .5 * a), Head=(1.0 * a, 1.0 * a, 1.0 * a), Jaw=(2.2 * a, 0, 0), ArmL=(1.2 * a, 0, 1.2 * a), WingR=(0, 1.2 * a, 1.2 * a), WingL=(0, 1.2 * a, 1.2 * a), WingTipR=(0, 4 * a, 3 * a), WingTipL=(0, 4 * a, 3 * a)))

rig.clip('idle', 3.6, [(0, 'spline', IDLE),
    (1.0, 'spline', P(IDLE, T=(-4, 7, .8, .12, -.6, .1), C=(0, 4, .5), H=(1, -8, 2), J=(-9, 0, 0), AR=(4, 0, 19), AL=(11, 0, -20), FR=(30, 0, 0), FL=(42, 0, 8), sword=(-17, -28, 0), flow=3, **wings(-20, 5, -26, 3))),
    (2.4, 'spline', P(IDLE, T=(-6, 9, -.8, -.12, -.92, .1), C=(-5, 7, -.5), H=(5, -18, -2), J=(-4, 0, 0), AR=(8, 0, 14), AL=(17, 0, -14), FR=(26, 0, 0), FL=(30, 0, 8), sword=(-23, -21, 0), flow=-3, **wings(-31, -4, -42, -2))),
    (3.6, 'spline', IDLE)], loop=True, lag=dict(Head=.12, WingTipR=.25, WingTipL=.3, Cloth=.2, Tail=.25, ForeL=.2))

W = 1.9; G = gait(rig, W, 10, duty=.6, lift=1.5, wide=.35, splay=7, roll=36, strike=16, z0=.2)
WK = lambda T, C, H, AR, FR, AL, FL, sw, w, fl, J=-5: P(IDLE, T=T, C=C, H=H, J=(J, 0, 0), AR=AR, FR=(FR, 0, 0), AL=AL, FL=(FL, 0, 6), sword=sw, flow=fl, **w)
w0 = WK((-8, 10, -1.5, -.1, -1.3, 0), (-4, -17, 2), (5, 8, 0), (-10, 0, 14), 24, (30, 0, -10), 36, (-16, -26, 0), wings(-24, 2, -30, 0, 4), 8)
rig.clip('walk', W, merge([(t, e, {k: v for k, v in p.items()}) for t, e, p in G], [(t, e, {k: v for k, v in p.items() if k[0] != '@'}) for t, e, p in [(0, 'spline', w0),
    (.14 * W, 'spline', WK((-10, 7, 2, .3, -1.7, 0), (-6, -12, -3), (8, 5, 1), (-6, 0, 15), 26, (24, 0, -11), 34, (-20, -25, 0), wings(-30, -5, -40, -3, 3), 0, -8)),
    (.33 * W, 'spline', WK((-7, 0, 3, .55, -.85, 0), (-4, 0, -4), (4, 0, 1), (6, 0, 16), 30, (8, 0, -14), 28, (-15, -22, 0), wings(-22, 5, -28, 2, 0), 5)),
    (.5 * W, 'spline', WK((-8, -10, 1.5, .1, -1.3, 0), (-4, 15, -2), (5, -7, 0), (20, 0, 12), 32, (-12, 0, -14), 24, (-13, -20, 0), wings(-24, 2, -30, 0, -4), 8)),
    (.64 * W, 'spline', WK((-10, -7, -2, -.3, -1.7, 0), (-6, 11, 3), (8, -5, -1), (16, 0, 13), 28, (-6, 0, -14), 28, (-19, -21, 0), wings(-30, -5, -40, -3, -3), 0, -8)),
    (.83 * W, 'spline', WK((-7, 0, -3, -.55, -.85, 0), (-4, 0, 4), (4, 0, -1), (2, 0, 15), 26, (14, 0, -12), 34, (-15, -24, 0), wings(-22, 5, -28, 2, 0), 5)), (W, 'spline', w0)]]),
    loop=True, events={'step': .03, 'step2': .5 * W + .03}, lag=dict(Head=.06, ForeL=.10, WingTipR=.14, WingTipL=.14, Cloth=.12, Tail=.15), fps=24)

# wide horizontal cut from the right
rig.clip('attack', 1.0, [
    (.38, 'out', P(IDLE, T=(-2, -26, -2, .5, -1.0, .8), C=(2, -34, -4), H=(2, 44, 0), J=(-16, 0, 0), AR=(30, -20, 78), FR=(46, 0, 0), AL=(46, 0, -8), FL=(56, 0, 0), sword=(14, -128, -80), **wings(-34, 8, -30, 0, -8))),
    (.44, 'smooth', P(IDLE, T=(-2, -28, -2, .55, -1.0, .85), C=(2, -36, -4), H=(2, 46, 0), J=(-16, 0, 0), AR=(30, -24, 80), FR=(48, 0, 0), AL=(46, 0, -8), FL=(56, 0, 0), sword=(14, -134, -82), **wings(-34, 8, -30, 0, -8))),
    (.52, 'in', P(IDLE, T=(-10, 0, 1, 0, -1.5, -.4), C=(-8, 0, 2), H=(8, 6, 0), J=(-24, 0, 0), AR=(74, 0, 34), FR=(16, 0, 0), AL=(10, 0, -26), FL=(40, 0, 0), sword=(-4, -30, -88), **wings(-16, 8, -34, 0, 4))),
    (.60, 'linear', P(IDLE, T=(-14, 24, 3, -.4, -1.8, -1.0), C=(-12, 30, 4), H=(14, -40, 0), J=(-20, 0, 0), AR=(82, 40, 10), FR=(12, 0, 0), AL=(-22, 0, -34), FL=(30, 0, 0), sword=(-8, 74, -90), flow=8, **wings(-10, 4, -40, 0, 10))),
    (.70, 'out', P(IDLE, T=(-15, 30, 3, -.5, -1.9, -1.1), C=(-13, 36, 4), H=(15, -50, 0), J=(-12, 0, 0), AR=(74, 56, 4), FR=(20, 0, 0), AL=(-28, 0, -36), FL=(26, 0, 0), sword=(-10, 100, -90), flow=10, **wings(-14, 0, -34, 0, 10))),
    (1.0, 'smooth', IDLE)], events={'whoosh': .46, 'hit': .54}, lag=dict(WingTipR=.05, WingTipL=.06, Cloth=.05, Tail=.05))
rig.clip('hit', .3, [(.08, 'out', P(IDLE, T=(3, 4, 2, 0, -.7, .5), C=(6, 10, 3), H=(16, -20, 6), J=(-16, 0, 0), AR=(-2, 0, 24), AL=(4, 0, -30), sword=(-14, -34, 0), **wings(-12, 8, -20, 4))), (.3, 'smooth', IDLE)])

OPEN = wings(4, 20, 8, 12)
ROAR0 = P(IDLE, T=(-20, 0, 0, 0, -2.6, .5), C=(-20, 0, 0), H=(-18, 0, 0), J=(0, 0, 0), AR=(30, 0, 4), FR=(60, 0, 0), AL=(40, 0, 6), FL=(80, 0, 0), sword=(-10, 20, 0), **wings(34, -8, 40, -6))
ROAR1 = P(IDLE, T=(7, -4, 0, 0, -.45, -.2), C=(13, -4, 2), H=(20, 4, -3), J=(-34, 0, 0), AR=(10, 0, 74), FR=(26, 0, 0), AL=(8, 0, -70), FL=(46, 0, 0), sword=(24, -72, 0), flow=12, **OPEN)
ROAR2 = P(ROAR1, T=(4, 5, 1, 0, -.6, -.2), C=(9, 6, -2), H=(24, -10, 5), J=(-38, 0, 0), AR=(12, 0, 68), FR=(30, 0, 0), AL=(12, 0, -62), FL=(56, 0, 0), sword=(20, -66, 0), flow=6, **wings(-2, 15, 2, 8))
rig.clip('roar', 2.0, [(.45, 'out', ROAR0), (.52, 'smooth', ROAR0), (.68, 'back', ROAR1), (1.4, 'smooth', ROAR2), (2.0, 'smooth', IDLE)], events={'roar': .62}, lag=LAG, shake=[TREM(.72, 1.45)])

# overhead chop: blade straight up, then into the ground
UP = P(IDLE, T=(6, -6, 0, .1, -.5, .6), C=(14, -10, 0), H=(6, 12, 0), J=(-26, 0, 0), AR=(172, 0, 8), FR=(20, 0, 0), AL=(60, 0, -44), FL=(30, 0, 0), sword=(100, 0, 0), flow=5, **wings(-14, 24, -10, 10))
UP2 = P(UP, T=(9, -8, 0, .1, -.4, .8), C=(18, -12, 0), sword=(128, 0, 0), **wings(-20, 28, -14, 12))
MID = P(IDLE, T=(-14, 4, 0, 0, -1.6, -.2), C=(-10, 4, 0), H=(18, -4, 0), J=(-34, 0, 0), AR=(104, 0, 2), FR=(12, 0, 0), AL=(10, 0, -46), FL=(30, 0, 0), sword=(48, 0, 0), flow=10, **wings(4, 0, 6, 8))
CHOP = P(IDLE, T=(-34, 10, 0, 0, -3.6, -.6), C=(-20, 8, 0), H=(36, -12, 0), J=(-14, 0, 0), hand=(2.4, 2.6, -9.6), AL=(-46, 0, -34), FL=(24, 0, 0), sword=(-6, 0, 0), flow=20, **wings(12, -24, 14, -12))
CH2 = P(CHOP, T=(-31, 10, 1, 0, -3.3, -.6), C=(-17, 8, 0), H=(32, -14, 2), hand=(2.4, 2.6, -9.6), sword=(-6, 0, 0), flow=26, **wings(2, -6, -4, 8))
BACK = P(IDLE, T=(-18, 6, 0, 0, -1.9, 0), C=(-10, 4, 0), H=(18, -10, 0), J=(-6, 0, 0), AR=(40, 0, 14), FR=(26, 0, 0), AL=(6, 0, -24), FL=(30, 0, 0), sword=(-10, -10, 0), **wings(-14, 2, -22))
rig.clip('slam', 2.2, [(.28, 'smooth', P(IDLE, T=(-12, 4, 0, 0, -1.8, .4), C=(-10, 0, 0), H=(8, 0, 0), sword=(-26, -16, 0), **wings(-32, -8, -44))), (.85, 'out', UP), (1.0, 'smooth', UP2), (1.08, 'in', MID), (1.15, 'linear', CHOP), (1.3, 'out', CH2), (1.55, 'smooth', CH2), (1.85, 'smooth', BACK), (2.2, 'smooth', IDLE)],
    events={'whoosh': 1.03, 'hit': 1.15}, lag=dict(WingTipR=.06, WingTipL=.07, Cloth=.06, Tail=.07), shake=[SH(1.16, 1.55, 1.1)])

# lance: wings beat once and he is on you, point first
RUSH = P(IDLE, T=(-36, -10, 0, 0, -2.2, -1.0), C=(-10, -8, 0), H=(40, 18, 0), J=(-32, 0, 0), AR=(116, 0, 6), FR=(6, 0, 0), AL=(-30, 0, -34), FL=(20, 0, 0), sword=(-2, 0, 0), flow=-6, R=(.3, 1.2, 5.6, -62, 0, 0), L=(-.3, 1.0, -4.6, 14, 0, 0), **wings(-58, 6, -14, 6))
CW = P(IDLE, T=(-16, -22, 0, .2, -2.8, 2.0), C=(-10, -18, 0), H=(20, 36, 0), J=(-6, 0, 0), AR=(-34, 0, 16), FR=(96, 0, 0), AL=(64, 0, -8), FL=(30, 0, 0), sword=(4, -4, 0), R=(.9, 0, 3.6, -14, -20, 0), L=(-.7, 0, -1.3, 0, 10, 0), **wings(14, 30, 6, 16))
rig.clip('charge', 1.4, [(.3, 'smooth', P(IDLE, T=(-6, -12, 0, .1, -1.0, .8), C=(-4, -10, 0), AR=(-10, 0, 18), FR=(70, 0, 0), sword=(0, -14, 0), R=(.9, 1.2, 2.6, -10, -20, 0), **wings(-10, 14, -6, 4))), (.45, 'in', P(R=(.9, 0, 3.6, -14, -20, 0), T=(-9, -14, 0, .1, -1.6, 1.3))),
    (.78, 'out', CW), (.95, 'smooth', P(CW, T=(-18, -24, 0, .2, -3.0, 2.2), sword=(4, -4, 0), **wings(18, 34, 10, 20))), (1.08, 'in', RUSH), (1.2, 'out', P(RUSH, T=(-39, -12, 0, 0, -2.3, -1.2), sword=(-2, 0, 0), flow=-10, **wings(-66, -4, -20, -4))), (1.4, 'smooth', RUSH)], events={'step': .45, 'whoosh': .95, 'hit': 1.0}, lag=dict(WingTipR=.04, WingTipL=.04), shake=[TREM(.78, .95, .7)])

# sword to the sky, fire answers
SKY0 = P(IDLE, T=(-14, 0, 0, 0, -2.2, .3), C=(-12, 0, 0), H=(4, 0, 0), J=(0, 0, 0), AR=(50, 0, 0), FR=(86, 0, 0), AL=(30, 0, -10), FL=(70, 0, 0), sword=(70, 10, 0), **wings(20, -10, 26, -6))
SKY1 = P(IDLE, T=(4, -4, 0, .1, -.4, 0), C=(12, -6, 0), H=(30, 6, 0), J=(-32, 0, 0), AR=(168, 0, 18), FR=(8, 0, 0), AL=(40, 0, -72), FL=(34, 0, 0), sword=(88, -10, 0), flow=10, **OPEN)
rig.clip('rain', 2.2, [(.5, 'smooth', SKY0), (.92, 'smooth', P(SKY0, T=(-16, 0, 0, 0, -2.5, .3), C=(-15, 0, 0), sword=(66, 10, 0), **wings(26, -14, 32, -8))), (1.08, 'back', SKY1), (1.65, 'smooth', P(SKY1, T=(2, 2, 0, .1, -.6, 0), C=(9, 2, 0), H=(32, -4, 0), sword=(92, -10, 0), **wings(-2, 12, 2, 6))), (2.2, 'smooth', IDLE)],
    events={'whoosh': .95, 'hit': 1.05}, lag=LAG, shake=[TREM(.5, .92, .7), TREM(1.12, 1.7)])
# drives the blade into the ground and calls them up with an open claw
G0 = P(IDLE, T=(4, 0, 0, 0, -.5, .2), C=(8, 0, 0), H=(4, 0, 0), J=(-14, 0, 0), hand=(3.0, 20.0, -5.0), AL=(30, 0, -20), FL=(60, 0, 0), sword=(-84, 0, 0), **wings(-10, 20, -6, 8))
G1 = P(IDLE, T=(-15, 4, 0, .2, -2.3, -.3), C=(-9, 4, 0), H=(16, -8, 0), J=(-24, 0, 0), hand=(3.0, 13.2, -6.4), AL=(26, 0, -30), FL=(24, 0, 0), sword=(-88, 0, 0), **wings(8, -14, 10, -8))
G2 = P(IDLE, T=(-6, 12, 0, .2, -1.2, -.3), C=(0, 10, 0), H=(12, -24, 0), J=(-30, 0, 0), hand=(3.0, 13.2, -6.4), AL=(104, 0, -34), FL=(48, 0, 0), sword=(-88, 0, 0), flow=5, **wings(0, 18, 4, 8))
rig.clip('summon', 2.2, [(.55, 'smooth', G0), (.9, 'smooth', P(G0, T=(6, 0, 0, 0, -.4, .3), hand=(3.0, 20.6, -4.6), sword=(-84, 0, 0))), (1.02, 'in', G1), (1.4, 'back', G2), (1.7, 'smooth', G2), (2.2, 'smooth', IDLE)], events={'hit': 1.02}, lag=dict(WingTipR=.08, WingTipL=.1, Cloth=.08, Tail=.1), shake=[SH(1.03, 1.3, .7)])

# --- intro: a king comes down
DY = 14.1; SW = (-90, 0, 0)
def KING(ty, lean=-10, chest=-14, head=-24, w=(62, -8, 100, -6, 4), hz=-4.6, y=0, foot=0):
    """Hands folded on the hilt, blade straight down, wrapped in the wings. y = height above the ground."""
    p = P(IDLE, T=(lean, 0, 0, 0, ty, .4), C=(chest, 0, 0), H=(head, 0, 0), J=(0, 0, 0), hand=(.2, DY, hz), left=(-.35, DY + 2.3, hz + .1), pole=(1, .1, .3), lpole=(1, .3, .3), sword=SW, F=DARK, R=(.5, y, 0, foot, -6, 0), L=(-.5, y, 0, foot * .8, 6, 0), **wings(*w))
    T = p['Torso']; p['Torso'] = (*T[:4], T[4] + y, T[5]); return p
AIR = lambda y, **k: KING(-.4, y=y, foot=-34, **k)
K1, K2 = KING(-2.2, lean=-14, head=-26), KING(-1.3, lean=-9, head=-22)
KC = KING(-3.0, lean=-17, chest=-20, head=-30, w=(66, -12, 106, -8, 4))
BURST = P(ROAR1, T=(9, -6, 0, .1, -.3, -.3), C=(17, -8, 2), H=(18, 6, -3), AR=(14, 0, 88), FR=(14, 0, 0), AL=(12, 0, -84), FL=(34, 0, 0), sword=(30, -80, 0), flow=16, F=DARK, **wings(8, 26, 12, 16))
IUP = P(UP, T=(6, -4, 0, .1, -.4, .5), H=(22, 6, 0), F=DARK)
HERO = P(IDLE, T=(-3, 16, 0, .2, -.7, .1), C=(3, 12, 0), H=(-1, -26, 0), J=(-10, 0, 0), AR=(4, 0, 40), FR=(16, 0, 0), AL=(16, 0, -30), FL=(62, 0, 0), sword=(-14, -46, 0), **wings(-4, 14, -8, 6))
ig = lambda t, l: (t, 'linear', {'SwordFire': l})
rig.clip('intro', 7.0, [(0, 'spline', AIR(48)), (.6, 'linear', AIR(42)), (1.3, 'linear', AIR(12.5, w=(56, -2, 88, 4, 4))), (1.7, 'out', KING(-.4, y=2.6, foot=-30, w=(58, 0, 92, 4, 4))), (1.95, 'smooth', KING(-.6, y=0)), (2.2, 'out', K1), (2.6, 'smooth', K2), (2.9, 'out', KC), (3.2, 'linear', KC),
    (3.33, 'back', BURST), (3.8, 'smooth', P(ROAR2, AR=(14, 0, 80), AL=(12, 0, -76), sword=(26, -76, 0), F=DARK, **wings(2, 18, 6, 10))), (4.2, 'smooth', P(BURST, T=(5, -2, 0, .1, -.5, -.2), J=(-20, 0, 0), sword=(24, -70, 0), **wings(-4, 10, -6, 4))), (4.62, 'out', IUP), ig(4.68, DARK), ig(4.70, LIT), (4.98, 'smooth', P(UP2, F=LIT)), (5.06, 'in', P(MID, F=LIT)), (5.13, 'linear', P(CHOP, F=LIT)), (5.28, 'out', CH2), (5.65, 'smooth', CH2),
    (6.2, 'smooth', HERO), (6.7, 'smooth', P(HERO, T=(-4, 14, 0, .2, -.8, .1), H=(1, -24, 0), sword=(-15, -44, 0), **wings(-7, 10, -12, 4))), (7.0, 'smooth', IDLE)],
    events={'whoosh': .6, 'land': 1.95, 'burst': 3.2, 'roar': 3.35, 'ignite': 4.69, 'signature': 5.13}, lag=dict(WingTipR=.05, WingTipL=.06, Cloth=.06, Tail=.08), shake=[TREM(2.92, 3.18, .5), TREM(3.38, 4.2), SH(5.14, 5.65, 1.3)], dense=hide, only=('SwordFire',))

# --- death: down on one knee against the sword, the heart flares, then he falls
KN = dict(R=(.6, 0, -2.6, 0, -8, 0), L=(-.5, .2, 5.6, -70, 4, 0))
D2 = P(IDLE, T=(-12, 0, 0, 0, -5.4, .4), C=(-20, 0, 0), H=(-10, 0, 0), J=(-12, 0, 0), hand=(2.6, 12.8, -5.6), AL=(20, 0, -14), FL=(20, 0, 0), sword=(-88, 0, 0), **KN, **wings(-6, -20, -10, -14))
D3 = P(D2, T=(2, 0, 3, 0, -5.0, .4), C=(12, 0, 0), H=(30, 0, 0), J=(-38, 0, 0), hand=(2.6, 12.8, -5.6), AL=(30, 0, -70), FL=(30, 0, 0), sword=(-88, 0, 0), **KN, **wings(2, 22, 6, 12))
LY = dict(R=(.8, -.3, 6.4, -84, -10, 0), L=(-.8, -.3, 6.2, -84, 10, 0))
D4 = P(IDLE, T=(-86, 6, 2, 0, -8.5, -1.5), C=(-2, 0, 0), H=(16, 40, 10), J=(-10, 0, 0), AR=(150, 0, 30), FR=(10, 0, 0), AL=(120, 0, -60), FL=(40, 0, 0), sword=(-3, -24, 80), B=(0, 0, 0), K=(0, 0, 0), **LY, **wings(-14, -10, -6, -4)); D4['Cloth'], D4['Tail'] = (4, 0, 0), (2, 0, 0)
D5 = {**D4, 'Torso': (-85, 6, 2, 0, -8.1, -1.6), **{N[a]: v for a, v in wings(2, -6, 6, 0).items()}}
sink = lambda y: {**D4, 'Torso': (-86, 6, 2, 0, -8.5 - y, -1.6), 'SwordFire': DARK, '@R': (.8, -.3 - y, 6.4, -84, -10, 0), '@L': (-.8, -.3 - y, 6.2, -84, 10, 0)}
rig.clip('death', 3.0, [(.12, 'out', P(IDLE, T=(5, 8, 3, .2, -.6, .7), C=(12, 10, 4), H=(26, -14, 8), J=(-34, 0, 0), AR=(0, 0, 40), AL=(10, 0, -60), sword=(-6, -50, 0), **wings(4, 20, 8, 10))),
    (.45, 'smooth', P(IDLE, T=(-8, 4, 0, .2, -2.4, .5), C=(-8, 4, 0), H=(4, -4, 4), J=(-20, 0, 0), hand=(2.8, 15.5, -5.8), AL=(20, 0, -30), FL=(30, 0, 0), sword=(-88, 0, 0), R=KN['R'], L=(-.6, 1.0, 2.4, -34, 6, 0), **wings(-10, 4, -14, -4))), (.72, 'in', D2), (.86, 'out', P(D2, T=(-15, 0, 0, 0, -5.6, .4), C=(-24, 0, 0), hand=(2.6, 12.8, -5.0), sword=(-88, 0, 0))), (1.05, 'smooth', D2),
    (1.3, 'back', D3), (1.5, 'smooth', D3), (1.72, 'smooth', P(D3, T=(-14, 0, 4, 0, -5.4, .2), C=(-10, 0, 0), H=(-20, 0, 0), J=(-6, 0, 0), AR=(62, 0, 34), FR=(20, 0, 0), sword=(-14, -40, 60), F=LIT, **wings(-10, -8, -14, -8))), (2.02, 'in', D4), (2.14, 'out', D5), (2.26, 'in', D4), (2.4, 'linear', sink(0)), (3.0, 'in', sink(9))],
    events={'step': .72, 'fall': 2.02}, lag=dict(WingTipR=.05, WingTipL=.06), shake=[TREM(1.3, 1.5, 1.3), SH(2.03, 2.25, .8)], dense=hide, only=('SwordFire',))

if __name__ == '__main__': main(m)
