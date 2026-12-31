from kit import *
from bossik import *
from sdf import _len

m = Monster('Mutant', 16, dict(skin='#b3a3c9', skin2='#8676a6', bruise='#6d4f94', mut='#4c9e3e', mut2='#2b6a37', mutl='#8ccc4c', vein='#54246f', bone='#f6e9c6', bone2='#cdb98c', mouth='#30101f', gum='#b84a63',
    metal='#6b7480', metal2='#343a46', steel='#b9c2ca', hazard='#f3b81f', black='#23232b', tube='#2f3540', pants='#e8762c', pants2='#a94a1c', rust='#a9562c', nail='#4b3a5c', strap='#5b4338', slime='#8dff2a'))
def V(*a): return tuple(a)
def spike(a, b, r, bend=(0, 0, 0)):
    """Curved bone spike with a swollen root."""
    a, b, d = np.array(a, float), np.array(b, float), np.array(bend, float); return curve([a, a + (b - a) * .45 + d, b], [r, r * .72, .03], 7)
def veins(fr, w, sd, body=None):
    """Broken, wandering veins; body limits them to the flesh (not on bone)."""
    k, n1, n2 = cracks(fr, w, sd), noise(.9, 2, sd), noise(.35, 2, sd + 4)
    def f(P):
        Q = P + (n1(P) * .35)[:, None]; v = k(Q) * clamp(n2(P) * 3 + .35, 0, 1); return v if body is None else v * (body(P) < .1)
    return f

# ---------------------------------------------------------------- pelvis (root): torn prison trousers
t = m.seg('Torso', None, (0, 5.9, .1), 900, atlas=1)
t.add(egg((0, 5.75, .1), (2.5, 1.35, 1.95)), 'pants').add(cap((1.45, 5.6, .1), (1.6, 4.9, .1), 1.25, 1.2).both(), 'pants', .5)
t.add(egg((.1, 6.9, 0), (2.1, 1.3, 1.6)), 'skin', .06)
t.add(egg((0, 6.45, .08), (2.62, .7, 2.05)).meet(box((0, 6.42, 0), (9, .52, 9), .06), .05), 'strap', .02)
t.add(box((0, 6.4, -1.98), (1.0, .8, .3), .1), 'metal', .02).add(box((0, 6.4, -2.1), (.55, .38, .2), .05), 'black', .02)
for x in (-1.5, 1.5): t.add(box((x, 6.42, -1.66), (.42, .72, .3), .08), 'hazard', .02)
t.add(prism([(-2.5, 6.2), (-1.0, 6.2), (-.9, 4.6), (-1.35, 5.0), (-1.7, 4.0), (-2.05, 4.7), (-2.5, 4.3)], -1.95, -1.6, .06).rot(0, 14, 0, (-1.7, 5, -1.7)), 'pants2', .05)
t.paint(both_masks(noise(.8, 2, 3), lambda P: 1. * (P[:, 1] < 6.1)), 'pants2', amount=.6)

# ---------------------------------------------------------------- chest: thin left side, monstrous right side, burst ribs with a glowing core
CORE = (-.5, 9.3, -2.3)
c = m.seg('Chest', 'Torso', (0, 6.9, .1), 3500)
BEL, RIB, TRP, MA, MB = egg((.05, 7.75, -.1), (2.6, 2.0, 1.95)), egg((-.3, 9.9, 0), (3.45, 2.6, 2.45)), cap((-2.8, 11.35, .2), (1.5, 11.6, .5), 1.45, 1.8), egg((2.2, 10.4, .1), (2.6, 2.7, 2.55)), egg((2.4, 12.1, .9), (2.4, 1.8, 2.1))
c.add(BEL, 'skin').add(RIB, 'skin', 1.0).add(TRP, 'skin', .8).add(egg((-1.2, 12.1, 1.3), (1.7, 1.2, 1.5)), 'skin', .8)
c.add(MA, 'mut', 1.0, mix=True).add(MB, 'mut', .8, mix=True)
c.add(egg((1.6, 10.55, -1.95), (1.5, 1.1, .85)).rot(0, 0, 14, (1.5, 10.3, -1.7)), 'mut', .5, mix=True).add(egg((-1.85, 11.0, -1.75), (1.35, .85, .8)), 'skin', .4)
c.add(cap((-.3, 11.4, -.4), (-.5, 12.1, -1.9), 1.45, 1.25), 'skin', .5)
for i in range(3): c.add(cap((-.95, 7.05 + .72 * i, -1.9 - .1 * i), (-.95, 7.25 + .72 * i, -1.94 - .1 * i), .46), 'skin', .3).add(cap((.75, 7.05 + .72 * i, -1.9 - .1 * i), (.8, 7.25 + .72 * i, -1.94 - .1 * i), .48), 'skin', .3)
hole = egg(CORE, (1.15, 1.25, 1.0)).displace(noise(1.7, 2, 3), .16); c.cut(hole, 'gum', .1)
for i in range(4):                                                                           # ribs bent outwards around the core
    y = 10.25 - .55 * i; w = (1.0, 1.25, 1.25, 1.0)[i]
    c.add(curve([(CORE[0] - w - .35, y, -1.95), (CORE[0] - w * .8, y - .02, -2.85), (CORE[0] - .35, y - .12, -3.2 - .1 * (i % 2))], [.2, .19, .06], 7), 'bone', .04)
    c.add(curve([(CORE[0] + w + .35, y + .1, -2.0), (CORE[0] + w * .8, y + .06, -2.9), (CORE[0] + .3, y - .06, -3.2 - .1 * (1 - i % 2))], [.2, .19, .06], 7), 'bone', .04)
for a_, b_, r_, bd in (((2.2, 12.9, .9), (1.6, 15.2, 1.5), .55, (.3, .1, .1)), ((3.4, 12.7, .9), (4.0, 15.6, 1.8), .62, (-.15, .2, .1)), ((2.8, 11.9, 2.2), (3.2, 13.6, 3.8), .5, (0, .3, .1)), ((1.6, 11.0, 2.3), (1.5, 12.0, 3.7), .4, (0, .2, .1))): c.add(spike(a_, b_, r_, bd), 'bone', .16)
# harness and tank rack
hb = lambda g_: union(RIB, MA, TRP, BEL, egg((-1.2, 12.1, 1.3), (1.7, 1.2, 1.5)), egg((-1.85, 11.0, -1.75), (1.35, .85, .8)), k=.9).grow(g_ + .06)
c.add(hb(.14).meet(prism([(-3.0, 12.6), (-1.95, 12.6), (2.6, 6.9), (1.5, 6.9)], -4, .2, .05).cut(hole.grow(.35)), .05), 'strap', .02)
c.add(hb(.14).meet(prism([(-2.6, 12.8), (-1.6, 12.8), (-1.6, 7.2), (-2.6, 7.2)], .1, 5, .05), .05), 'strap', .02)
c.add(hb(.2).meet(box((0, 8.05, 0), (9, .55, 9), .05), .05), 'strap', .02); c.add(box((1.35, 8.1, -2.05), (.9, .8, .4), .1), 'metal', .02)
c.add(box((-.85, 10.7, 2.5), (3.1, 3.3, .8), .2), 'metal2', .03); c.paint(lambda P: 1. * (np.sin((P[:, 0] + P[:, 1]) * 4.2) > 0) * (P[:, 2] > 1.9) * (np.abs(P[:, 1] - 9.4) < .42) * (np.abs(P[:, 0] + .85) < 1.6), 'hazard', amount=1)
def tank(b, tp, r):
    """Metal frame of one tank; returns the glass for the glow part."""
    b, tp = np.array(b, float), np.array(tp, float); u = norm(tp - b)
    c.add(cyl(b - u * .55, b + u * .12, r + .12, .1), 'metal', .02); c.add(cyl(tp - u * .12, tp + u * .4, r + .12, .1), 'metal', .02); c.add(cyl(tp + u * .3, tp + u * .8, r * .5, .06), 'hazard', .02)
    e1 = norm(np.cross(u, (0, 0, 1))); e2 = np.cross(u, e1)
    for k in range(4): o = (e1 * math.cos(k * math.pi / 2 + .78) + e2 * math.sin(k * math.pi / 2 + .78)) * (r + .02); c.add(cap(b + o, tp + o, .1), 'metal2', .01)
    c.add(cyl((b + tp) / 2 - u * .12, (b + tp) / 2 + u * .12, r + .09, .04), 'metal2', .01); return cyl(b, tp, r, .05)
glass = [tank((-2.05, 10.0, 3.15), (-2.75, 13.7, 3.35), .78), tank((-.3, 10.2, 3.35), (-.45, 14.5, 3.7), .82)]
for pts_, r_ in (([(-.45, 15.1, 3.75), (.2, 15.7, 3.3), (1.4, 14.6, 2.3), (1.9, 13.2, 1.6)], .24), ([(-2.85, 14.35, 3.4), (-2.9, 15.0, 2.7), (-2.0, 14.2, 1.2), (-1.3, 12.6, .3)], .22), ([(-1.8, 9.6, 3.2), (-3.3, 8.7, 2.6), (-3.2, 8.2, .6), (-2.0, 8.2, -1.0)], .2), ([(-.1, 9.7, 3.4), (1.6, 8.6, 3.2), (2.9, 9.2, 2.4)], .24)):
    c.add(curve(pts_, r_, 12), 'tube', .02)
    for q in (pts_[-1],): c.add(ball(q, r_ * 1.75), 'metal', .03)
for sx, x in ((-1, -.5),): c.add(ring((-.42, 11.95, -1.35), 1.42, .26, 'y', .9).rot(38, 0, 0, (-.42, 11.95, -1.35)), 'metal', .03)                       # broken collar
c.add(box((-.45, 11.2, -2.6), (.6, .5, .35), .08), 'hazard', .02)
MUT = lambda x0, x1: (lambda P: clamp((P[:, 0] - x0) / (x1 - x0), 0, 1))
flesh = lambda P: 1. * (P[:, 2] < 2.0)
c.paint(both_masks(veins(.55, .07, 2), lambda P: MUT(.4, 1.6)(P) * clamp((np.minimum(MA(P), MB(P)) < .12) * 1., 0, 1)), 'vein', amount=.8)
gl = m.seg('Glow', 'Chest', (0, 10, 2), 460, glow='#7dff24')
for q in glass: gl.add(q, 'slime')
gl.add(ball((CORE[0], CORE[1], CORE[2] + .25), .72), 'slime')

# ---------------------------------------------------------------- head: half eaten by the mutation, jaw split down the middle
HX = -.55; h = m.seg('Head', 'Chest', (HX, 12.55, -1.35), 2300)
h.add(egg((HX, 13.75, -2.3), (1.45, 1.4, 1.55)), 'skin').add(egg((HX, 13.0, -2.75), (1.2, .85, 1.25)), 'skin', .5)
h.add(egg((HX + .75, 14.1, -2.2), (1.05, 1.15, 1.25)), 'mut', .5, mix=True).add(ball((HX + 1.3, 14.75, -1.7), .6), 'mut', .3, mix=True).add(ball((HX + .75, 15.05, -2.0), .45), 'mutl', .2, mix=True)
h.add(cap((HX - 1.0, 14.05, -3.4), (HX - .1, 13.8, -3.75), .34, .3), 'skin', .2).add(cap((HX + .1, 13.85, -3.8), (HX + 1.25, 14.3, -3.3), .36, .46), 'mut', .22)
h.cut(egg((HX - .58, 13.62, -3.75), (.36, .25, .36)), 'mouth', .06); h.cut(egg((HX + .62, 13.68, -3.7), (.5, .38, .4)), 'mouth', .08)
h.cut(egg((HX + .0, 13.28, -4.05), (.16, .24, .2)), 'mouth', .05)
h.cut(egg((HX, 12.45, -3.3), (1.02, .62, 1.3)), 'mouth', .08)
for i, x in enumerate((-.88, -.56, -.22, .14, .5, .86)): h.add(cone((HX + x, 13.0, -3.72 + .55 * x * x), (HX + x * .96, (12.28, 12.5, 12.35, 12.5, 12.3, 12.42)[i], -3.75 + .5 * x * x), .19, .03, .02), 'bone', .03)
for sx, yy, l_ in ((-.58, 13.6, .17), (.62, 13.66, .34)): h.add(box((HX + sx, yy, -3.86), (.09, l_, .2), .03), 'black')
h.add(egg((HX - 1.45, 13.6, -2.0), (.18, .42, .32)), 'skin', .08)
for i, (a_, b_, r_) in enumerate((((HX + 1.35, 14.3, -2.6), (HX + 2.5, 15.1, -3.2), .3), ((HX + .95, 14.95, -2.5), (HX + 1.5, 16.0, -2.9), .28), ((HX + 1.6, 13.6, -2.0), (HX + 2.5, 13.8, -2.2), .24))): h.add(spike(a_, b_, r_, (.05, .15, 0)), 'bone', .1)
for i in range(4): h.add(box((HX - .75 + .06 * i, 14.55 - .02 * i * i, -3.2 + .42 * i), (.6, .11, .11), .04).rot(0, 0, 22, (HX - .75, 14.6, -3)), 'metal2', .01)                  # staples
h.paint(cap((HX - .8, 14.4, -3.6), (HX - .5, 15.3, -1.4), .12), 'bruise', .1); h.paint(both_masks(veins(.9, .07, 5), MUT(HX + .1, HX + .7)), 'vein', amount=.7)
h.paint(both_masks(noise(.9, 2, 3), lambda P: 1 - MUT(HX, HX + .5)(P)), 'skin2', amount=.5)
def jaw(name, s):
    j = m.seg(name, 'Head', (HX + 1.0 * s, 12.95, -1.9), 700); q = lambda x, y, z: (HX + x * s, y, z); col = 'mut' if s > 0 else 'skin'
    j.add(tube([q(1.05, 12.95, -1.9), q(1.12, 12.3, -2.6), q(.8, 11.95, -3.5), q(.3, 11.95, -3.95)], [.5, .62, .56, .38], .25), col)
    j.add(cone(q(.42, 11.95, -3.95), q(.66, 13.35, -4.6), .32, .03, .02), 'bone', .06)                                           # tusk
    for x, z, l in ((.9, -3.35, .62), (1.05, -2.85, .5), (.62, -3.75, .55)): j.add(cone(q(x, 12.15, z), q(x * .9, 12.2 + l, z - .05), .17, .03, .02), 'bone', .03)
    j.add(tube([q(.75, 12.25, -2.4), q(.55, 12.1, -3.2), q(.2, 12.05, -3.7)], [.32, .3, .2], .1), 'gum', .08); j.paint(noise(1., 2, 4), 'mut2' if s > 0 else 'skin2', amount=.4)
jaw('JawR', 1); jaw('JawL', -1)
e = m.seg('Eyes', 'Head', (HX, 13.6, -3.4), 220, glow='#d6ff3a')
slant = lambda x0, y0, k: half((k, 1, 0), (y0 + k * x0) / math.hypot(k, 1))
e.add(egg((HX - .58, 13.6, -3.6), (.34, .22, .22)).meet(slant(HX - .58, 13.68, .4), .03), 'slime').add(egg((HX + .62, 13.64, -3.52), (.46, .34, .27)).meet(slant(HX + .62, 13.8, -.38), .03), 'slime').add(ball((HX + 1.4, 13.3, -3.0), .17), 'slime').add(egg((HX, 12.7, -2.3), (.55, .34, .4)), 'slime')

# ---------------------------------------------------------------- the giant arm
S_, E_, H_ = (3.7, 11.0, .2), (6.35, 7.1, .5), (7.0, 3.0, -.2)
bumps = lambda f, a: (lambda P: a * noise(f, 2, 6)(P))
def mutate(s, sd, body):
    s.paint(both_masks(noise(.5, 2, sd), lambda P: P[:, 0] * 0 + 1), 'mut2', amount=.7); s.paint(spots(.55, .2, sd), 'mutl', amount=.6); s.paint(veins(.5, .085, sd, body), 'vein', amount=.8)
aR = m.seg('ArmR', 'Chest', S_, 1500, atlas=1)
bA = union(ball((4.1, 11.1, .2), 2.4), egg((5.3, 9.3, .3), (2.1, 2.3, 2.05)), cap((5.2, 9.0, .3), E_, 1.8, 1.6), k=.9); aR.add(bA, 'mut')
aR.add(egg((5.6, 9.4, -1.0), (1.2, 1.5, 1.0)).rot(0, 0, 32, (5.6, 9.4, -1)), 'mut', .4)
for a_, b_, r_, bd in (((5.0, 12.6, .2), (6.6, 15.3, .7), .72, (-.2, .35, 0)), ((6.0, 11.5, .7), (8.5, 13.4, 1.5), .62, (-.1, .4, .1)), ((5.2, 12.0, 1.6), (6.5, 13.6, 3.3), .5, (0, .3, .1)), ((6.8, 9.9, .8), (8.8, 11.0, 1.7), .48, (0, .3, .1))): aR.add(spike(a_, b_, r_, bd), 'bone', .22)
aR.add(cap((4.3, 12.4, -1.6), (5.9, 10.4, -1.9), .16), 'tube', .02); mutate(aR, 3, bA.grow(.25))
fR = m.seg('ForeR', 'ArmR', E_, 1750, atlas=1)
bF = union(ball(E_, 1.62), egg((6.8, 5.2, .1), (2.25, 2.4, 2.2)), cap((6.85, 4.8, 0), H_, 2.0, 1.5), k=.8); fR.add(bF, 'mut')
fR.add(cap((6.0, 6.4, -1.3), (6.5, 4.0, -1.7), .55, .45), 'mut', .35).add(cap((7.6, 6.3, -1.1), (7.6, 4.2, -1.5), .5, .45), 'mut', .35)
for i, (y, l) in enumerate(((6.9, 2.1), (5.6, 2.5), (4.3, 2.0))): fR.add(spike((8.0 + .25 * (i > 0), y, .9), (8.6 + l * .75, y + 1.0 + .1 * i, 1.6 + .5 * l), .55 - .04 * i, (0, .3, 0)), 'bone', .2)
fR.add(spike((6.4, 6.3, 1.7), (6.3, 7.9, 3.7), .5, (0, .35, 0)), 'bone', .2)
fR.add(ring((6.98, 3.55, -.12), 1.72, .3, 'y', 1.3).rot(0, 0, 8, (7, 3.5, 0)), 'metal2', .02); fR.add(box((6.75, 3.6, -2.0), (.9, .9, .4), .1), 'metal', .02); mutate(fR, 5, bF.grow(.15))                 # burst restraint
ag = m.seg('ArmGlow', 'ForeR', (6.8, 5.2, 0), 300, glow='#7dff24')
for q, r in (((6.05, 5.6, -1.98), .5), ((7.25, 4.95, -2.12), .62), ((6.35, 4.55, -2.05), .36), ((8.55, 5.0, -1.0), .5), ((5.0, 4.9, -.9), .42)): ag.add(ball(q, r), 'slime')
hR = m.seg('HandR', 'ForeR', H_, 1700, atlas=1)
hR.add(union(ball(H_, 1.55), box((7.05, 1.95, -.5), (3.1, 2.2, 2.9), .95), k=.6), 'mut')
for i, (x, l) in enumerate(((5.85, 1.0), (6.75, 1.12), (7.65, 1.08), (8.45, .9))):                     # fist: knuckles, curled fingers, claws
    hR.add(tube([(x, 2.3, -1.6), (x + .03, 1.35, -2.25), (x, .62, -1.75), (x - .02, .75, -.7)], [.52 * l, .56 * l, .5 * l, .42 * l], .1), 'mut', .12)
    hR.add(spike((x, 1.75, -2.45), (x + .06, 2.45, -3.45 - .15 * l), .3 * l, (0, -.12, 0)), 'bone', .08)
    hR.add(cone((x - .02, .72, -.8), (x - .05, .95, .35), .32 * l, .03, .02), 'bone', .04)
hR.add(tube([(5.75, 2.5, -.7), (5.1, 1.7, -1.5), (5.4, .95, -2.2)], [.65, .58, .42], .2), 'mut', .2).add(spike((5.4, 1.0, -2.2), (6.1, .75, -3.1), .32), 'bone', .05); mutate(hR, 7, ball((7, 2.6, -.2), 1.75))

# ---------------------------------------------------------------- the arm that stayed human, with a snapped shackle
aL = m.seg('ArmL', 'Chest', (-3.05, 11.15, .1), 420, atlas=1)
aL.add(ball((-3.1, 11.1, .1), 1.02), 'skin').add(cap((-3.35, 10.7, .1), (-3.9, 8.8, .25), .78, .58), 'skin', .3).paint(noise(.9, 2, 3), 'skin2', amount=.45)
W_ = (-4.1, 6.75, -.1); fL = m.seg('ForeL', 'ArmL', (-3.9, 8.8, .25), 1250, atlas=1)
fL.add(ball((-3.9, 8.8, .25), .62), 'skin').add(egg((-3.98, 8.1, .1), (.66, .85, .66)), 'skin', .2).add(cap((-4.0, 8.0, .1), W_, .55, .42), 'skin', .2)
fL.add(egg((-4.12, 6.1, -.2), (.36, .58, .55)), 'skin', .2)
for i, z in enumerate((-.62, -.3, .02, .3)): fL.add(curve([(-4.15, 5.8, z), (-4.2, 5.2 + .05 * i, z - .05), (-4.0, 4.7 + .08 * i, z - .08)], [.18, .17, .13], 5), 'skin', .06).add(cone((-4.0, 4.75 + .08 * i, z - .08), (-3.88, 4.42 + .08 * i, z - .1), .11, .02, .01), 'nail', .01)
fL.add(curve([(-4.0, 6.3, -.6), (-3.8, 5.8, -1.0), (-3.8, 5.4, -1.0)], [.2, .19, .14], 5), 'skin', .08)
fL.add(cyl((-4.07, 6.72, -.08), (-4.02, 7.42, 0), .78, .1), 'metal', .02).add(ring((-4.07, 6.78, -.08), .74, .12), 'steel', .02).add(ring((-4.03, 7.36, 0), .74, .12), 'steel', .02).add(box((-4.75, 7.05, -.05), (.4, .6, .5), .08), 'metal2', .03)
fL.paint(both_masks(noise(1.1, 2, 6), lambda P: 1. * (P[:, 1] < 6.6)), 'skin2', amount=.5); fL.paint(cap((-4.45, 8.6, -.4), (-4.4, 7.7, -.5), .07), 'bruise', .08)
def link(c_, flat, big=.36):
    return Shape(lambda P: np.sqrt((np.sqrt(P[:, 0] ** 2 + np.maximum(np.abs(P[:, 1]) - .17, 0) ** 2) - big + .08) ** 2 + P[:, 2] ** 2) - .11, (-big - .1, -big - .3, -.14), (big + .1, big + .3, .14)).rot(0, flat, 0).move(*c_)
CX, CZ, CY0 = -4.98, -.05, 6.85; ch = m.seg('Shackle', 'ForeL', (CX, CY0, CZ), 560, atlas=1)
for i in range(3): ch.add(link((CX, CY0 - .28 - .55 * i, CZ), 90 * (i % 2)), 'steel' if i % 2 else 'metal')
ch.add(link((CX, CY0 - .28 - .55 * 3, CZ), 90).cut(box((CX, CY0 - 2.4, CZ), (1, .5, .34), .02)), 'metal'); ch.paint(lambda P: clamp(noise(1.6, 2, 4)(P) * 2 - .7, 0, 1), 'rust', amount=.8)

# ---------------------------------------------------------------- legs: torn trousers, bare clawed feet; the right one already mutated
def leg(s, sx):
    q = lambda x, y, z: (x * sx, y, z); big = 1.12 if sx > 0 else 1.; col = 'mut' if sx > 0 else 'skin'
    l = m.seg('Leg' + s, 'Torso', q(1.6, 5.8, .1), 400, atlas=1); l.add(cap(q(1.6, 5.6, .1), q(1.85, 3.5, -.05), 1.32 * big, 1.05 * big), 'pants'); l.paint(noise(.8, 2, 2), 'pants2', amount=.6)
    k = m.seg('Shin' + s, 'Leg' + s, q(1.85, 3.5, -.05), 640, atlas=1); k.add(ball(q(1.85, 3.5, -.05), 1.03 * big), 'pants')
    rag = around(prism([(-.45, 3.5), (.45, 3.5), (.08, 2.0 if sx > 0 else 1.75)], -1.6, 0, .05), 7, start=12).move(*q(1.88, 0, 0)).meet(cone(q(1.88, 1.5, 0), q(1.85, 3.9, 0), 1.2 * big, 1.12 * big, .03), .03); k.add(rag, 'pants', .04)
    k.add(union(egg(q(1.9, 2.75, .3), (.95 * big, 1.1, .95 * big)), cap(q(1.88, 2.8, 0), q(1.95, 1.1, .1), .8 * big, .72 * big), k=.4), col, .02)
    if sx > 0: k.add(spike(q(1.9, 3.5, -.9), q(2.2, 4.6, -2.0), .4, (0, -.1, -.1)), 'bone', .12).add(spike(q(2.9, 2.4, .5), q(3.9, 3.1, 1.1), .34, (0, .1, 0)), 'bone', .12)
    k.paint(both_masks(noise(.8, 2, 2), lambda P: 1. * (P[:, 1] > 0)), 'mut2' if sx > 0 else 'skin2', amount=.45)
    f = m.seg('Foot' + s, 'Shin' + s, q(1.95, 1.1, .1), 700, atlas=1); f.add(ball(q(1.95, 1.1, .1), .82 * big), col).add(egg(q(2.0, .55, -.8), (1.0 * big, .55, 1.6)), col, .5).add(egg(q(1.95, .5, .75), (.6, .5, .6)), col, .3)
    for x, z in ((1.25, -2.1), (2.0, -2.35), (2.75, -2.05)): f.add(cap(q(1.95 + (x - 1.95) * .7, .55, z + .9), q(x, .42, z), .42 * big, .4 * big), col, .12).add(spike(q(x, .45, z - .2), q(x + (x - 2) * .12, .08, z - .95), .26, (0, .12, 0)), 'bone' if sx > 0 else 'nail', .04)
    f.paint(both_masks(noise(1., 2, 5), grad('y', 1.4, .1)), 'mut2' if sx > 0 else 'skin2', amount=.6)
leg('R', 1); leg('L', -1)
# ================================================================ clips
def xf(seg, p, k, off):
    """Scale a finished segment by k about p, then move it."""
    p, off = v3(p), v3(off); t_ = lambda sh: sh.move(*(-p)).scale(k).move(*(p + off)); seg.pivot = (seg.pivot - p) * k + p + off
    seg.ops = [(a, t_(sh), c_, r_ * k, x) for a, sh, c_, r_, x in seg.ops]
    seg.paints = [((t_(f) if isinstance(f, Shape) else (lambda P, f=f: f((P - off - p) / k + p))), a, b, d) for f, a, b, d in seg.paints]
for n_ in ('Head', 'JawR', 'JawL', 'Eyes'): xf(m.segs[n_], (HX, 12.55, -1.35), 1.24, (.05, -.55, -.75))
for n_ in ('ArmL', 'ForeL', 'Shackle'): xf(m.segs[n_], (-3.05, 11.15, .1), 1.12, (-.62, .1, .05))
LIMBS = {'fR': dict(bones=('LegR', 'ShinR', 'FootR'), pole=(.15, 0, -1), pole0=(0, 0, -1)), 'fL': dict(bones=('LegL', 'ShinL', 'FootL'), pole=(-.15, 0, -1), pole0=(0, 0, -1)),
    'hR': dict(bones=('ArmR', 'ForeR', 'HandR'), pole=(1, .3, .5), pole0=(1, .4, .3), arm=True)}
def lift(rx, fr=3.2, bk=1.2):
    """How far the ankle must rise so that a tilted sole does not cut into the ground."""
    c_, s_ = math.cos(math.radians(rx)), math.sin(math.radians(rx)); return max(0, 1.1 * c_ - 1.1 + max(-fr * s_, bk * s_))
def foot(sx, x, z, yaw, y, rx): return (rx, yaw, 0, x - 1.95 * sx, max(y, lift(rx)) if y > -1 else y, z - .1)
def FR(x=2.3, z=.7, yaw=-16, y=0, rx=0): return foot(1, x, z, yaw, y, rx)
def FL(x=-2.3, z=-.7, yaw=16, y=0, rx=0): return foot(-1, x, z, yaw, y, rx)
def HR(x=8.0, z=-3.2, y=0, rx=0, ry=0, rz=0): return (rx, ry, rz, x - H_[0], y, z - H_[2])           # giant fist: y = 0 rests on the knuckles
CHN = tuple(m.segs['Shackle'].pivot + v3((0, -2.4, 0))); DEATH, CHARGE = 2.8, 2.05
def post(m, fr, loop):
    m.simmed = ('Shackle',)
    r = chain_sim(m, fr, loop, ['Shackle'], CHN, g=75, floor=.3, ref=getattr(m, 'hang', None) if fr[-1][0] not in (DEATH, CHARGE) else None, bodies=(('Chest', (0, 8.6, 0), 2.9), ('Torso', (0, 5.8, .1), 2.5)))
    if not hasattr(m, 'hang'): m.hang = r
def clip(name, dur, keys, loop=False, events=None): bake_clip(m, name, dur, keys, LIMBS, loop, events, post)

I = {'Torso': (-9, -6, -2, .1, -.75, .3), 'Chest': (-15, -5, -4), 'Head': (20, 8, 3), 'JawR': (0, 0, 0), 'JawL': (0, 0, 0), 'ArmL': (26, 0, -6), 'ForeL': (62, 0, 10), 'hR': HR(), 'p:hR': (1, .3, .5), 'w:hR': (1,), 'fR': FR(), 'fL': FL()}
clip('idle', 2.8, [(0, 'spline', I),
    (.7, 'spline', {'Torso': (-8, -6, -1, .15, -.62, .3), 'Chest': (-10, -6, -3), 'Head': (15, 14, 8), 'JawR': (-3, -5, 0), 'JawL': (-3, 5, 0), 'ArmL': (30, 0, -9), 'ForeL': (70, 0, 10)}),
    (1.0, 'spline', {'Head': (15, 15, 10), 'ArmL': (30, 0, -10), 'ForeL': (74, 0, 10)}), (1.12, 'smooth', {'Head': (17, 2, -8), 'ArmL': (40, 0, -14), 'ForeL': (84, 0, 0)}),       # sudden twitch
    (1.5, 'spline', {'Torso': (-10, -5, -3, .05, -.86, .3), 'Chest': (-17, -4, -4), 'Head': (22, -8, -6), 'JawR': (0, 0, 0), 'JawL': (0, 0, 0), 'ArmL': (27, 0, -6), 'ForeL': (66, 0, 10)}),
    (2.2, 'spline', {'Torso': (-8, -6, -2, .1, -.65, .3), 'Chest': (-11, -6, -4), 'Head': (16, 0, 0), 'JawR': (-2, -4, 0), 'JawL': (-2, 4, 0), 'ArmL': (30, 0, -8)}),
    (2.8, 'spline', I)], loop=True)

# --- walk: 10 studs/s on two feet and one fist
CY, V = 1.2, 10.
def track(mk, x, yaw):
    k = [(0, -.262, 11, 0), (.07, -.192, 0, 0), (.42, .158, 0, 0), (.56, .27, -22, .4), (.68, .25, -42, 1.3), (.86, -.10, -8, 1.3), (1.0, -.26, 16, .7), (1.13, -.31, 13, .12)]
    return [(t, 'linear' if .05 < t < .5 else 'spline', mk(x, z * V, yaw, y, r)) for t, z, r, y in k] + [(CY, 'spline', mk(x, -.262 * V, yaw, 0, 11))]
def shifted(tr, d):
    """The same loop, d seconds later."""
    A = [(t, e, np.array(v, float)) for t, e, v in tr]; o = sorted([((t + d) % CY, e, v) for t, e, v in tr[:-1]]); z = tuple(sample(A, (CY - d) % CY, CY, True))
    return [(0., 'spline', z)] + [q for q in o if .001 < q[0] < CY - .001] + [(CY, 'spline', z)]
hand = [(0, 'spline', HR(7.6, -5.2, 0, 8)), (.05, 'linear', HR(7.6, -4.7, 0, 0)), (.44, 'linear', HR(7.6, -.8, 0, 0)), (.56, 'spline', HR(7.9, .7, .7, -26)), (.78, 'spline', HR(8.6, -1.0, 2.2, -10)), (1.0, 'spline', HR(8.2, -4.9, 1.9, 26)), (1.12, 'spline', HR(7.7, -5.7, .7, 18)), (CY, 'in', HR(7.6, -5.2, 0, 8))]
wk = [(t, e, {'fR': v}) for t, e, v in track(FR, 1.8, -9)] + [(t, e, {'fL': v}) for t, e, v in shifted(track(FL, -1.8, 9), .6)] + [(t, e, {'hR': v}) for t, e, v in shifted(hand, .64)]
A0 = {**{k: v for k, v in I.items() if k not in ('fR', 'fL', 'hR')}, 'Torso': (-11, 12, 3, -.2, -.75, .1), 'Chest': (-15, -14, 4), 'Head': (22, 3, -6), 'ArmL': (52, 0, -8), 'ForeL': (58, 0, 10)}
clip('walk', CY, wk + [(0, 'spline', A0),
    (.12, 'spline', {'Torso': (-12, 10, 0, .2, -1.0, .1), 'Chest': (-19, -14, 4), 'Head': (27, 4, -2)}),
    (.34, 'spline', {'Torso': (-9, -1, -3, .5, -.5, .1), 'Chest': (-11, -4, 4), 'Head': (17, 2, 4), 'JawR': (-6, -8, 0), 'JawL': (-6, 8, 0)}),
    (.62, 'spline', {'Torso': (-12, -12, -3, .35, -.7, .1), 'Chest': (-18, 6, -4), 'Head': (24, 4, 8), 'ArmL': (8, 0, -12), 'ForeL': (78, 0, 10), 'JawR': (0, 0, 0), 'JawL': (0, 0, 0)}),
    (.76, 'spline', {'Torso': (-14, -11, -4, .15, -1.0, .1), 'Chest': (-22, 7, -7), 'Head': (31, 2, 8), 'ArmL': (2, 0, -14)}),
    (.98, 'spline', {'Torso': (-10, 1, 3, -.4, -.5, .1), 'Chest': (-14, -4, -1), 'Head': (20, 2, -1), 'ArmL': (30, 0, -10), 'JawR': (-6, -8, 0), 'JawL': (-6, 8, 0)}), (CY, 'spline', A0)], loop=True, events={'step': .04, 'step2': .64})

OPEN = {'JawR': (-30, -30, 0), 'JawL': (-30, 30, 0)}; SHUT = {'JawR': (0, 0, 0), 'JawL': (0, 0, 0)}
clip('attack', .9, [(0, 'spline', I),
    (.3, 'out', {'Torso': (-2, -24, -5, .5, -.8, .5), 'Chest': (2, -26, -8), 'Head': (4, 40, 4), 'ArmL': (50, 0, -20), 'hR': HR(11.6, 2.4, 4.2, 10, -70, 40), 'p:hR': (.3, .6, 1)}),
    (.38, 'linear', {'Torso': (-1, -26, -5, .5, -.8, .55), 'Chest': (3, -28, -8), 'hR': HR(11.6, 2.8, 4.4, 10, -76, 42)}), (.45, 'linear', {'hR': HR(11.4, -4.2, 3.0, 40, -30, 20)}),
    (.51, 'in', {'Torso': (-14, 16, 3, -.4, -1.1, -.9), 'Chest': (-20, 26, 2), 'Head': (22, -26, 0), **OPEN, 'ArmL': (-20, 0, -30), 'hR': HR(4.4, -9.6, 1.8, 62, 12, 0), 'p:hR': (1, .5, .2), 'fR': FR(rx=-10)}),
    (.62, 'out', {'Torso': (-13, 22, 4, -.6, -1.1, -.8), 'Chest': (-17, 36, 4), 'Head': (18, -42, 0), 'hR': HR(-1.4, -8.4, 2.6, 60, 50, 0), 'fR': FR(rx=-10)}), (.9, 'smooth', I)], events={'whoosh': .4, 'hit': .49})
clip('hit', .35, [(0, 'spline', I), (.08, 'out', {'Torso': (-2, -8, 1, .2, -.85, .6), 'Chest': (0, -12, 2), 'Head': (30, 20, 12), 'JawR': (-16, -18, 0), 'JawL': (-16, 18, 0), 'ArmL': (44, 0, -34)}), (.35, 'smooth', I)])
clip('spawn', .9, [(0, 'hold', {**I, 'Torso': (-9, -6, -2, .1, -19.5, .3), 'hR': HR(8, -2, -12, 160), 'fR': FR(y=-19), 'fL': FL(y=-19)}), (.3, 'out', {'hR': HR(8.6, -2.6, 3.5, 150)}), (.45, 'in', {'hR': HR()}),
    (.66, 'out', {'Torso': (2, -6, 0, .1, .3, .3), 'Chest': (4, 0, 0), 'Head': (20, 0, 0), **OPEN, 'fR': FR(y=.4, rx=-10), 'fL': FL(y=.4, rx=-10), 'hR': HR()}), (.78, 'in', {'Torso': (-11, -6, -2, .1, -1.1, .3), 'Chest': (-18, -5, -4), 'fR': FR(), 'fL': FL()}), (.9, 'smooth', I)], events={'burst': .15, 'land': .78})

def tremble(t0, t1, base, hz=13):
    out = []; n = int((t1 - t0) * hz)
    for i in range(1, n):
        s_ = (1, -1)[i % 2] * 1.25 * (.55 + .45 * math.sin(i * 2.1)); out.append((t0 + (t1 - t0) * i / n, 'linear', {b: tuple(x + s_ * d for x, d in zip(tuple(v) + (0,) * (6 - len(v)), k)) for b, (v, k) in base.items()}))
    return out
WIDE = {'Torso': (6, 2, 2, -.1, -.35, .5), 'Chest': (16, 4, 4), 'Head': (0, -4, -4), **OPEN, 'ArmL': (40, 0, -82), 'ForeL': (66, 0, 0), 'hR': HR(11.4, -2.4, 12.6, 10, -14, 138), 'p:hR': (.5, -1, .3), 'fR': FR(2.9, .9, -26), 'fL': FL(-2.9, -.8, 24)}
def shake(q): return {'Chest': (q['Chest'], (.9, .6, .5)), 'Head': (q['Head'], (2.4, 2, 2.6)), 'JawR': (q['JawR'], (3, 3, 0)), 'JawL': (q['JawL'], (3, -3, 0)), 'ArmL': (q['ArmL'], (2, 0, 3)), 'ForeL': (q['ForeL'], (4, 0, 3)), 'hR': (q['hR'], (1.6, 1, 1.6, .08, .1, .04))}
COIL = {'Torso': (-13, 8, -4, .3, -1.7, .4), 'Chest': (-32, 10, -6), 'Head': (6, -14, 0), **SHUT, 'ArmL': (52, 0, 12), 'ForeL': (112, 0, 24), 'hR': HR(5.6, -4.6, .6, 20, 20, 0), 'p:hR': (1, .5, .4), 'fR': FR(2.9, .9, -26), 'fL': FL(-2.9, -.8, 24)}
clip('roar', 2.0, [(0, 'spline', I), (.38, 'out', COIL), (.47, 'linear', {**COIL, 'Torso': (-13.5, 8, -4, .3, -1.8, .4), 'Chest': (-33, 10, -6)}), (.62, 'back', WIDE)] + tremble(.62, 1.5, shake(WIDE)) + [(1.5, 'linear', WIDE), (2.0, 'smooth', I)], events={'roar': .6})

# overhead pound with the giant fist, shared by slam and intro
UPP = {'Torso': (7, -10, 7, -.2, -.3, 1.0), 'Chest': (19, -14, 10), 'Head': (0, 16, -8), 'JawR': (-16, -18, 0), 'JawL': (-16, 18, 0), 'ArmL': (74, 0, -36), 'ForeL': (50, 0, 0), 'hR': HR(6.6, -.2, 16.2, 172, 0, 0), 'p:hR': (1, 0, .6)}
MID = {'hR': HR(6.4, -9.2, 9.5, 95, 0, 0), 'Torso': (-6, 0, 0, .1, -.7, -.2), 'Chest': (-8, 0, 0)}
DWN = {'Torso': (-23, 13, -5, .1, -1.75, -1.4), 'Chest': (-33, 14, -8), 'Head': (40, -18, 0), **OPEN, 'ArmL': (-24, 0, -46), 'ForeL': (26, 0, 0), 'hR': HR(4.6, -8.9, -.35, 6, 0, 0), 'p:hR': (1, .6, .3)}
def bounce(t, d=DWN): return [(t + .09, 'out', {'Torso': (-20, 12, -4, .1, -1.45, -1.3), 'Chest': (-29, 13, -7), 'Head': (30, -16, 6)}), (t + .24, 'smooth', {k: d[k] for k in ('Torso', 'Chest', 'Head')})]
clip('slam', 2.2, [(0, 'spline', I), (.35, 'smooth', {**COIL, 'hR': HR(8.4, -1.0, .8, -14, 0, 0), 'fR': FR(), 'fL': FL()}),
    (.85, 'out', {**UPP, 'fL': FL(), 'fR': FR()}), (1.0, 'linear', {**UPP, 'Chest': (22, -15, 11), 'hR': HR(6.6, .5, 16.0, 180, 0, 0), 'fL': FL(z=-1.6, y=1.0, rx=12)}), (1.08, 'linear', MID),
    (1.15, 'linear', {**DWN, 'fL': FL(z=-2.8), 'fR': FR(z=.9, rx=-12)})] + bounce(1.15) + [(1.55, 'linear', {**DWN, **SHUT, 'fL': FL(z=-2.8), 'fR': FR(z=.9, rx=-12)}),
    (1.85, 'smooth', {'Torso': (-6, -2, 0, .1, -.6, -.2), 'Chest': (-6, 0, 0), 'Head': (14, 0, 0), 'hR': HR(7.0, -5.6, 2.2, 14), 'fL': FL(z=-1.6, y=.8), 'fR': FR()}), (2.2, 'smooth', I)], events={'whoosh': 1.02, 'hit': 1.15})
RUSH = {'Torso': (-24, -18, 0, .1, -1.2, -.8), 'Chest': (-26, 14, -6), 'Head': (44, 10, 8), **OPEN, 'ArmL': (-44, 0, -34), 'ForeL': (40, 0, 0), 'hR': HR(5.6, -11.2, 3.4, 84, 4, 0), 'p:hR': (1, .7, .2)}
clip('charge', CHARGE, [(0, 'spline', I), (.3, 'smooth', {'Torso': (-4, -8, -2, .1, -.8, .8), 'Chest': (-6, -8, -4), 'Head': (12, 10, 0), 'hR': HR(8.0, -6.4, 1.8, 24)}), (.42, 'in', {'hR': HR(8.0, -7.2, 0, 0), 'Chest': (-20, -4, -4)}),       # claws in, drags himself taut
    (.85, 'smooth', {'Torso': (-6, -20, -3, .3, -1.4, 1.6), 'Chest': (-24, -20, -6), 'Head': (26, 36, 0), 'JawR': (-10, -12, 0), 'JawL': (-10, 12, 0), 'ArmL': (48, 0, -30), 'hR': HR(8.6, -1.2, 0, 0), 'fR': FR(z=1.5), 'fL': FL()}),
    (1.0, 'linear', {'Torso': (-6, -21, -3, .3, -1.5, 1.7), 'Chest': (-25, -21, -6), 'hR': HR(8.7, -.6, 0, 0), 'fL': FL(), 'fR': FR(z=1.5)}),
    (1.14, 'out', {**RUSH, 'fL': FL(z=-3.0, y=.5, rx=10), 'fR': FR(z=2.4, rx=-32)}), (1.29, 'spline', {'fL': FL(z=-.3), 'fR': FR(z=1.6, y=1.8, rx=-40), 'Torso': (-24, -14, 2, .1, -1.4, -.8)}),
    (1.44, 'spline', {'fL': FL(z=2.5, rx=-32), 'fR': FR(z=-3.0, y=.5, rx=10), 'Torso': (-24, -8, 2, .1, -1.1, -.8)}), (1.6, 'spline', {'fL': FL(z=1.6, y=1.8, rx=-40), 'fR': FR(z=-.3), 'Torso': (-24, -14, 0, .1, -1.4, -.8)}),
    (1.78, 'spline', {**RUSH, 'fL': FL(z=-3.0, y=.5, rx=10), 'fR': FR(z=2.4, rx=-32)}), (1.9, 'smooth', {'Torso': (-25, -18, 0, .1, -1.4, -.8), 'fL': FL(z=-2.5)}), (CHARGE, 'linear', {**RUSH, 'Torso': (-25, -18, 0, .1, -1.4, -.8), 'fL': FL(z=-2.5), 'fR': FR(z=2.4, rx=-32)})], events={'step': .42, 'hit': 1.0})
SKY = {'Torso': (9, 0, 4, 0, -.2, .8), 'Chest': (22, 2, 6), 'Head': (14, 0, -4), 'JawR': (-34, -38, 0), 'JawL': (-34, 38, 0), 'ArmL': (165, 0, -34), 'ForeL': (16, 0, 0), 'hR': HR(9.4, -2.0, 15.2, 150, 0, 24), 'p:hR': (1, -.4, .4)}
clip('rain', 2.2, [(0, 'spline', I), (.75, 'smooth', {**COIL, 'fR': FR(), 'fL': FL()}), (1.05, 'linear', {**COIL, 'Torso': (-14, 8, -4, .3, -1.85, .4), 'Chest': (-34, 10, -6), 'fR': FR(), 'fL': FL()}), (1.22, 'back', SKY)] + tremble(1.22, 1.7, shake(SKY)) + [(1.7, 'linear', SKY), (2.2, 'smooth', I)], events={'whoosh': 1.08, 'hit': 1.2})
# summon: drives the claws into the ground and rips it open
clip('summon', 2.2, [(0, 'spline', I), (.38, 'out', {'Torso': (0, -8, 2, 0, -.5, .6), 'Chest': (6, -10, 6), 'Head': (6, 10, 0), 'ArmL': (60, 0, -30), 'hR': HR(7.6, -4.6, 8.5, 110), 'p:hR': (1, .2, .6)}),
    (.52, 'in', {'Torso': (-20, 8, -5, .2, -1.7, -.9), 'Chest': (-28, 8, -8), 'Head': (34, -10, 0), 'ArmL': (-10, 0, -40), 'hR': HR(6.2, -7.2, -1.9, 0), 'p:hR': (1, .6, .4)}),
    (.92, 'linear', {'Torso': (-21, 7, -4, .2, -1.85, -.8), 'Chest': (-29, 6, -8), 'Head': (30, -8, 6), 'JawR': (-12, -10, 0), 'JawL': (-12, 10, 0), 'hR': HR(6.2, -7.0, -1.8, 6)}),
    (1.12, 'back', {'Torso': (4, -6, 3, 0, -.4, .7), 'Chest': (13, -10, 8), 'Head': (6, 8, -4), **OPEN, 'ArmL': (70, 0, -64), 'ForeL': (70, 0, 0), 'hR': HR(9.4, -7.2, 9.0, 104, -20, 0), 'p:hR': (1, -.4, .4)}),
    (1.5, 'linear', {'Torso': (4, -7, 3, 0, -.45, .75), 'Chest': (14, -11, 8), 'Head': (4, 9, 4), 'hR': HR(9.5, -7.0, 9.3, 108, -20, 0)}), (2.2, 'smooth', I)], events={'step': .52, 'hit': 1.1})

# death: reels, catches himself on the fist, pushes up once more, the arm gives way
KN = {'fR': FR(2.4, 3.4, -12, .5, -66), 'fL': FL(-2.4, 3.1, 12, .5, -66)}
clip('death', DEATH, [(0, 'spline', I), (.2, 'out', {'Torso': (8, 12, 6, -.4, -.7, 1.1), 'Chest': (18, 14, 8), 'Head': (22, -16, -16), **OPEN, 'ArmL': (90, 0, -70), 'hR': HR(10.4, -1.6, 3.6, 10, 0, 40), 'fR': FR(), 'fL': FL(z=-.7)}),
    (.55, 'smooth', {'Torso': (-6, 0, -8, .8, -1.2, .9), 'Chest': (-12, 0, -8), 'Head': (18, 10, 14), 'JawR': (-12, -12, 0), 'JawL': (-12, 12, 0), 'ArmL': (30, 0, -30), 'hR': HR(8.6, -4.6, 0), 'fL': FL(z=.4), 'fR': FR(z=1.2)}),
    (.9, 'in', {'Torso': (-22, 4, -8, .5, -3.4, .8), 'Chest': (-26, 4, -10), 'Head': (4, 0, 10), 'ArmL': (40, 0, -20), 'hR': HR(8.6, -4.6, 0), **KN}),
    (1.35, 'smooth', {'Torso': (-10, 2, -3, .2, -3.0, .9), 'Chest': (-8, 0, -2), 'Head': (26, -8, -10), **OPEN, 'ArmL': (76, 0, -40), 'hR': HR(8.6, -4.6, 0), 'p:hR': (1, .3, .5), **KN}),
    (1.5, 'linear', {'Torso': (-11, 2, -4, .25, -3.05, .9), 'Head': (30, -8, -12), 'hR': HR(8.7, -4.6, 0), 'p:fR': (0, 0, -1), 'p:fL': (0, 0, -1)}),
    (1.8, 'in', {'Torso': (-76, 6, -4, .4, -2.7, -1.0), 'Chest': (6, 4, 2), 'Head': (44, 30, 0), 'JawR': (-20, -24, 0), 'JawL': (-14, 18, 0), 'ArmL': (120, 0, -44), 'ForeL': (30, 0, 0), 'hR': HR(9.4, -8.4, -.9, 80, 0, 20), 'p:hR': (1, .3, .2), 'p:fR': (.2, -1, -.3), 'p:fL': (-.2, -1, -.3), 'fR': FR(2.4, 4.2, -12, .4, -80), 'fL': FL(-2.4, 4.0, 12, .4, -80)}),
    (1.92, 'out', {'Torso': (-75, 6, -4, .4, -2.3, -1.0), 'Head': (36, 30, 0)}), (2.04, 'in', {'Torso': (-77, 6, -4, .4, -2.8, -1.0), 'Head': (42, 34, 4), 'JawR': (-8, -10, 0), 'JawL': (-4, 6, 0)}),
    (2.28, 'linear', {'Torso': (-77, 6, -4, .4, -2.85, -1.0), 'hR': HR(9.4, -8.4, -.9, 80, 0, 20), 'fR': FR(2.4, 4.2, -12, .4, -80), 'fL': FL(-2.4, 4.0, 12, .4, -80)}),
    (DEATH, 'in', {'Torso': (-79, 6, -4, .4, -10.4, -1.0), 'hR': HR(9.4, -8.4, -8.05, 80, 0, 20), 'fR': FR(2.4, 4.2, -12, -6.75, -80), 'fL': FL(-2.4, 4.0, 12, -6.75, -80)})], events={'step': .9, 'fall': 1.8})

# --- intro: the small arm, then the giant one, then all of him
BUR = {**I, 'Torso': (0, 0, -26, 1.4, -24, .3), 'Chest': (8, 0, 0), 'Head': (-36, 0, 0), 'ArmL': (172, 0, 24), 'ForeL': (6, 0, 0), 'hR': HR(7, -2, -20, 170), 'fR': FR(y=-20), 'fL': FL(y=-20), 'p:hR': (1, .2, .8)}
ROAR = {**WIDE, 'fR': FR(3.0, .9, -28), 'fL': FL(-3.0, -.8, 26)}; G2 = {'fR': FR(3.0, .9, -28), 'fL': FL(-3.0, -.8, 26)}
UP2 = {**UPP, 'Torso': (10, -14, 8, -.2, -.1, 1.2), 'Chest': (24, -18, 12), 'Head': (-6, 20, -8), **OPEN, 'hR': HR(6.6, .9, 16.2, 188, 0, 0)}
clip('intro', 7.0, [(0, 'hold', BUR), (.75, 'hold', BUR),
    (.92, 'out', {'Torso': (0, 0, -26, 1.4, -15.0, .3), 'ArmL': (176, 0, 24)}), (1.12, 'smooth', {'ArmL': (150, 0, 10), 'ForeL': (30, 0, 0)}), (1.3, 'smooth', {'Torso': (0, 0, -25, 1.4, -14.4, .3), 'ArmL': (176, 0, 34), 'ForeL': (4, 0, 0)}),       # gropes about
    (1.44, 'in', {'ArmL': (128, 0, 6), 'ForeL': (40, 0, 0), 'hR': HR(8.6, -3, -14, 172)}), (1.5, 'linear', {'Torso': (-6, 0, -20, 1.2, -14.6, .3)}),
    (1.66, 'out', {'hR': HR(9.0, -3.4, .8, 172), 'Torso': (-12, 0, -8, .8, -13.6, .3), 'Chest': (-10, 0, 0)}), (1.8, 'linear', {'hR': HR(9.0, -3.8, 1.0, 166)}),
    (1.94, 'in', {'hR': HR(8.8, -5.0, 0, 0), 'p:hR': (1, 1, .2)}), (2.02, 'out', {'Torso': (-16, 0, -4, .5, -12.6, .3), 'Head': (-14, 0, 0)}),
    (2.5, 'smooth', {'Torso': (-16, -4, -4, .3, -2.0, .4), 'Chest': (-24, -4, -4), 'Head': (4, 0, 0), 'ArmL': (60, 0, -30), 'ForeL': (50, 0, 0), 'hR': HR(8.8, -5.0, 0, 0), 'fR': FR(3.0, .9, -28, -1.2), 'fL': FL(-3.0, -.8, 26, -1.2)}),
    (2.64, 'smooth', {'Torso': (-14, 0, -4, .3, -1.35, .4), 'Chest': (-25, 2, -5), 'Head': (0, 0, 0), 'hR': HR(8.6, -4.8, .1), **G2}),
    (2.9, 'smooth', {**COIL, **G2}), (3.2, 'linear', {**COIL, 'Torso': (-13.6, 8, -4, .3, -1.82, .4), 'Chest': (-33.5, 10, -6), **G2}),
    (3.36, 'back', {**ROAR, 'Torso': (9, 2, 2, -.1, -.15, .5)})] + tremble(3.36, 4.15, shake(ROAR), 14) + [(4.15, 'smooth', ROAR),
    (4.5, 'out', {**UPP, 'hR': HR(7.4, -.4, 15.0, 165), **G2}), (4.62, 'linear', {**MID}), (4.7, 'linear', {**DWN, 'hR': HR(6.6, -7.8, -.2, 6), **G2})] + bounce(4.7)[:1] +
    [(5.18, 'out', {**UP2, **G2}), (5.3, 'linear', {**UP2, 'Chest': (26, -19, 13), 'hR': HR(6.6, 1.3, 16.0, 192), 'fL': FL(-3.0, -1.6, 24, 1.2, 12), 'fR': FR(3.0, .9, -28)}), (5.38, 'linear', MID),
    (5.46, 'linear', {**DWN, 'hR': HR(4.8, -9.0, -.9, 6), 'fL': FL(-3.0, -2.6, 24), 'fR': FR(3.0, 1.0, -28, 0, -12)})] + bounce(5.46) +
    [(5.95, 'linear', {**DWN, 'Head': (46, -14, 8), 'JawR': (-14, -16, 0), 'JawL': (-14, 16, 0), 'hR': HR(4.8, -9.0, -.9, 6), 'fL': FL(-3.0, -2.6, 24), 'fR': FR(3.0, 1.0, -28, 0, -12)}),
    (6.3, 'smooth', {'Torso': (-6, -4, 0, .1, -.6, -.2), 'Chest': (-6, -4, 0), 'Head': (12, 10, 12), 'ArmL': (30, 0, -20), 'ForeL': (70, 0, 0), 'hR': HR(7.4, -5.2, 2.0, 12), 'p:hR': (1, .3, .5), 'fL': FL(-2.6, -1.7, 20, .8, 4), 'fR': FR(2.6, .8, -20)}),
    (6.55, 'in', {'hR': HR(), 'fL': FL(), 'fR': FR()}), (6.7, 'out', {'Torso': (-10, -6, -2, .1, -.95, .3), 'Chest': (-18, -5, -4), 'Head': (22, 9, 8), **SHUT}), (7.0, 'smooth', I)],
    events={'rise': .8, 'step': 1.94, 'burst': 3.2, 'roar': 3.35, 'whoosh': 4.55, 'land': 4.7, 'signature': 5.46})
if __name__ == '__main__': main(m)
