from kit import *
from bossik import *
from sdf import _len

m = Monster('Mutant', 16, dict(skin='#b3a3c9', skin2='#8676a6', bruise='#6d4f94', mut='#5fbf3f', mut2='#3c8d35', mutl='#a5e05a', vein='#7a3a9c', bone='#f6e9c6', bone2='#cdb98c', mouth='#30101f', gum='#b84a63',
    metal='#6b7480', metal2='#343a46', steel='#b9c2ca', hazard='#f3b81f', black='#23232b', tube='#2f3540', pants='#e8762c', pants2='#a94a1c', rust='#a9562c', nail='#4b3a5c', strap='#5b4338', slime='#8dff2a'))
def V(*a): return tuple(a)
def spike(a, b, r, bend=(0, 0, 0)):
    """Curved bone spike with a swollen root."""
    a, b, d = np.array(a, float), np.array(b, float), np.array(bend, float); return curve([a, a + (b - a) * .45 + d, b], [r, r * .72, .03], 7)
veins = lambda fr, w, sd: cracks(fr, w, sd)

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
CORE = (-.55, 9.35, -2.1)
c = m.seg('Chest', 'Torso', (0, 6.9, .1), 3500)
c.add(egg((.05, 7.7, -.1), (2.2, 1.9, 1.75)), 'skin').add(egg((-.2, 9.8, -.05), (2.95, 2.35, 2.2)), 'skin', 1.0).add(cap((-2.5, 11.1, .1), (1.5, 11.3, .3), 1.05, 1.5), 'skin', .8)
c.add(egg((2.1, 10.3, .1), (2.3, 2.5, 2.35)), 'mut', 1.0, mix=True).add(egg((2.4, 11.9, .7), (2.2, 1.7, 1.9)), 'mut', .8, mix=True)
c.add(egg((1.55, 10.3, -1.75), (1.35, 1.0, .75)).rot(0, 0, 14, (1.5, 10.3, -1.7)), 'mut', .5, mix=True).add(egg((-1.65, 10.75, -1.55), (1.2, .75, .7)), 'skin', .4)
c.add(cap((-.3, 11.6, -.4), (-.5, 12.5, -1.4), 1.3, 1.1), 'skin', .5)
for i in range(3): c.add(cap((-.95, 7.05 + .72 * i, -1.72 - .1 * i), (-.95, 7.25 + .72 * i, -1.76 - .1 * i), .42), 'skin', .3).add(cap((.75, 7.05 + .72 * i, -1.72 - .1 * i), (.8, 7.25 + .72 * i, -1.76 - .1 * i), .45), 'skin', .3)
hole = egg(CORE, (1.15, 1.25, 1.0)).displace(noise(1.7, 2, 3), .16); c.cut(hole, 'gum', .1)
for i in range(4):                                                                           # ribs bent outwards around the core
    y = 10.25 - .55 * i; w = (1.0, 1.25, 1.25, 1.0)[i]
    c.add(curve([(CORE[0] - w - .35, y, -1.75), (CORE[0] - w * .8, y - .02, -2.6), (CORE[0] - .35, y - .12, -2.95 - .1 * (i % 2))], [.2, .19, .06], 7), 'bone', .04)
    c.add(curve([(CORE[0] + w + .35, y + .1, -1.8), (CORE[0] + w * .8, y + .06, -2.65), (CORE[0] + .3, y - .06, -2.95 - .1 * (1 - i % 2))], [.2, .19, .06], 7), 'bone', .04)
for a_, b_, r_, bd in (((2.2, 12.9, .9), (1.6, 15.2, 1.5), .55, (.3, .1, .1)), ((3.4, 12.7, .9), (4.0, 15.6, 1.8), .62, (-.15, .2, .1)), ((2.8, 11.9, 2.2), (3.2, 13.6, 3.8), .5, (0, .3, .1)), ((1.6, 11.0, 2.3), (1.5, 12.0, 3.7), .4, (0, .2, .1))): c.add(spike(a_, b_, r_, bd), 'bone', .16)
# harness and tank rack
hb = lambda g_: union(egg((-.2, 9.8, -.05), (2.95, 2.35, 2.2)), egg((2.1, 10.3, .1), (2.3, 2.5, 2.35)), cap((-2.5, 11.1, .1), (1.5, 11.3, .3), 1.05, 1.5), egg((.05, 7.7, -.1), (2.2, 1.9, 1.75)), k=1.0).grow(g_)
c.add(hb(.14).meet(prism([(-3.0, 12.6), (-1.95, 12.6), (2.6, 6.9), (1.5, 6.9)], -4, .2, .05).cut(hole.grow(.35)), .05), 'strap', .02)
c.add(hb(.14).meet(prism([(-2.6, 12.8), (-1.6, 12.8), (-1.6, 7.2), (-2.6, 7.2)], .1, 5, .05), .05), 'strap', .02)
c.add(hb(.2).meet(box((0, 8.05, 0), (9, .55, 9), .05), .05), 'strap', .02); c.add(box((1.35, 8.1, -2.05), (.9, .8, .4), .1), 'metal', .02)
c.add(box((-.85, 10.7, 2.25), (3.1, 3.3, .8), .2), 'metal2', .03); c.paint(lambda P: 1. * (np.sin((P[:, 0] + P[:, 1]) * 4.2) > 0) * (P[:, 2] > 1.9) * (np.abs(P[:, 1] - 9.4) < .42) * (np.abs(P[:, 0] + .85) < 1.6), 'hazard', amount=1)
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
for sx, x in ((-1, -.5),): c.add(ring((-.42, 12.2, -1.0), 1.27, .24, 'y', .9).rot(24, 0, 0, (-.42, 12.2, -1.0)), 'metal', .03)                       # broken collar
c.add(box((-.5, 12.0, -2.35), (.6, .5, .35), .08), 'hazard', .02)
MUT = lambda x0, x1: (lambda P: clamp((P[:, 0] - x0) / (x1 - x0), 0, 1))
flesh = lambda P: 1. * (P[:, 2] < 2.0)
c.paint(both_masks(veins(.55, .07, 2), lambda P: MUT(.4, 1.6)(P) * clamp((np.minimum(egg((2.1, 10.3, .1), (2.3, 2.5, 2.35))(P), egg((2.4, 11.9, .7), (2.2, 1.7, 1.9))(P)) < .25) * 1., 0, 1)), 'vein', amount=.8)
gl = m.seg('Glow', 'Chest', (0, 10, 2), 460, glow='#7dff24')
for q in glass: gl.add(q, 'slime')
gl.add(ball((CORE[0], CORE[1], CORE[2] + .25), .72), 'slime')

# ---------------------------------------------------------------- head: half eaten by the mutation, jaw split down the middle
HX = -.55; h = m.seg('Head', 'Chest', (HX, 12.55, -1.35), 2300)
h.add(egg((HX, 13.75, -2.3), (1.45, 1.4, 1.55)), 'skin').add(egg((HX, 13.0, -2.75), (1.2, .85, 1.25)), 'skin', .5)
h.add(egg((HX + .75, 14.1, -2.2), (1.05, 1.15, 1.25)), 'mut', .5, mix=True).add(ball((HX + 1.3, 14.75, -1.7), .6), 'mut', .3, mix=True).add(ball((HX + .75, 15.05, -2.0), .45), 'mutl', .2, mix=True)
h.add(cap((HX - 1.0, 14.05, -3.4), (HX - .1, 13.8, -3.75), .28, .26), 'skin', .2).add(cap((HX + .1, 13.85, -3.75), (HX + 1.25, 14.25, -3.25), .32, .42), 'mut', .22)
h.cut(egg((HX - .58, 13.62, -3.75), (.36, .25, .36)), 'mouth', .06); h.cut(egg((HX + .62, 13.68, -3.7), (.5, .38, .4)), 'mouth', .08)
h.cut(egg((HX + .0, 13.28, -4.05), (.16, .24, .2)), 'mouth', .05)
h.cut(egg((HX, 12.45, -3.3), (1.02, .62, 1.3)), 'mouth', .08)
for i, x in enumerate((-.88, -.56, -.22, .14, .5, .86)): h.add(cone((HX + x, 13.0, -3.72 + .55 * x * x), (HX + x * .96, (12.28, 12.5, 12.35, 12.5, 12.3, 12.42)[i], -3.75 + .5 * x * x), .19, .03, .02), 'bone', .03)
h.add(egg((HX - 1.45, 13.6, -2.0), (.18, .42, .32)), 'skin', .08)
for i, (a_, b_, r_) in enumerate((((HX + 1.35, 14.3, -2.6), (HX + 2.5, 15.1, -3.2), .3), ((HX + .95, 14.95, -2.5), (HX + 1.5, 16.0, -2.9), .28), ((HX + 1.6, 13.6, -2.0), (HX + 2.5, 13.8, -2.2), .24))): h.add(spike(a_, b_, r_, (.05, .15, 0)), 'bone', .1)
for i in range(4): h.add(box((HX - .75 + .06 * i, 14.55 - .02 * i * i, -3.2 + .42 * i), (.6, .11, .11), .04).rot(0, 0, 22, (HX - .75, 14.6, -3)), 'metal2', .01)                  # staples
h.paint(cap((HX - .8, 14.4, -3.6), (HX - .5, 15.3, -1.4), .12), 'bruise', .1); h.paint(both_masks(veins(.9, .07, 5), MUT(HX + .1, HX + .7)), 'vein', amount=.7)
h.paint(both_masks(noise(.9, 2, 3), lambda P: 1 - MUT(HX, HX + .5)(P)), 'skin2', amount=.5)
def jaw(name, s):
    j = m.seg(name, 'Head', (HX + 1.0 * s, 12.95, -1.9), 700); q = lambda x, y, z: (HX + x * s, y, z); col = 'mut' if s > 0 else 'skin'
    j.add(tube([q(1.05, 12.95, -1.9), q(1.12, 12.3, -2.6), q(.8, 11.95, -3.5), q(.3, 11.95, -3.95)], [.42, .48, .42, .3], .25), col)
    j.add(cone(q(.42, 11.95, -3.95), q(.62, 13.1, -4.5), .27, .03, .02), 'bone', .06)                                           # tusk
    for x, z, l in ((.9, -3.35, .62), (1.05, -2.85, .5), (.62, -3.75, .55)): j.add(cone(q(x, 12.15, z), q(x * .9, 12.2 + l, z - .05), .17, .03, .02), 'bone', .03)
    j.add(tube([q(.75, 12.25, -2.4), q(.55, 12.1, -3.2), q(.2, 12.05, -3.7)], [.32, .3, .2], .1), 'gum', .08); j.paint(noise(1., 2, 4), 'mut2' if s > 0 else 'skin2', amount=.4)
jaw('JawR', 1); jaw('JawL', -1)
e = m.seg('Eyes', 'Head', (HX, 13.6, -3.4), 220, glow='#d6ff3a')
e.add(egg((HX - .58, 13.6, -3.62), (.24, .13, .16)).rot(0, 0, -10, (HX - .58, 13.6, -3.6)), 'slime').add(egg((HX + .62, 13.66, -3.5), (.36, .27, .24)), 'slime').add(ball((HX + 1.35, 13.35, -3.05), .17), 'slime').add(ball((HX, 12.6, -2.85), .42), 'slime')

# ---------------------------------------------------------------- the giant arm
S_, E_, H_ = (3.7, 11.0, .2), (6.35, 7.1, .5), (7.0, 3.0, -.2)
bumps = lambda f, a: (lambda P: a * noise(f, 2, 6)(P))
def mutate(s, sd):
    s.paint(both_masks(noise(.5, 2, sd), lambda P: P[:, 0] * 0 + 1), 'mut2', amount=.7); s.paint(spots(.55, .2, sd), 'mutl', amount=.6); s.paint(veins(.42, .06, sd), 'vein', amount=.85)
aR = m.seg('ArmR', 'Chest', S_, 1500, atlas=1)
aR.add(union(ball((4.1, 11.1, .2), 2.25), egg((5.3, 9.3, .3), (2.0, 2.3, 1.95)), cap((5.2, 9.0, .3), E_, 1.75, 1.6), k=.9), 'mut')
aR.add(egg((5.6, 9.4, -1.0), (1.2, 1.5, 1.0)).rot(0, 0, 32, (5.6, 9.4, -1)), 'mut', .4)
for a_, b_, r_, bd in (((5.0, 12.6, .2), (6.6, 15.3, .7), .72, (-.2, .35, 0)), ((6.0, 11.5, .7), (8.5, 13.4, 1.5), .62, (-.1, .4, .1)), ((5.2, 12.0, 1.6), (6.5, 13.6, 3.3), .5, (0, .3, .1)), ((6.8, 9.9, .8), (8.8, 11.0, 1.7), .48, (0, .3, .1))): aR.add(spike(a_, b_, r_, bd), 'bone', .22)
aR.add(cap((4.3, 12.4, -1.6), (5.9, 10.4, -1.9), .16), 'tube', .02); mutate(aR, 3)
fR = m.seg('ForeR', 'ArmR', E_, 1750, atlas=1)
fR.add(union(ball(E_, 1.62), egg((6.8, 5.2, .1), (2.15, 2.35, 2.1)), cap((6.85, 4.8, 0), H_, 1.95, 1.5), k=.8), 'mut')
fR.add(cap((6.0, 6.4, -1.3), (6.5, 4.0, -1.7), .55, .45), 'mut', .35).add(cap((7.6, 6.3, -1.1), (7.6, 4.2, -1.5), .5, .45), 'mut', .35)
for i, (y, l) in enumerate(((6.9, 2.1), (5.6, 2.5), (4.3, 2.0))): fR.add(spike((8.0 + .25 * (i > 0), y, .9), (8.6 + l * .75, y + 1.0 + .1 * i, 1.6 + .5 * l), .55 - .04 * i, (0, .3, 0)), 'bone', .2)
fR.add(spike((6.4, 6.3, 1.7), (6.3, 7.9, 3.7), .5, (0, .35, 0)), 'bone', .2)
fR.add(ring((6.98, 3.55, -.12), 1.72, .3, 'y', 1.3).rot(0, 0, 8, (7, 3.5, 0)), 'metal2', .02); fR.add(box((6.75, 3.6, -2.0), (.9, .9, .4), .1), 'metal', .02); mutate(fR, 5)                 # burst restraint
ag = m.seg('ArmGlow', 'ForeR', (6.8, 5.2, 0), 300, glow='#7dff24')
for q, r in (((6.05, 5.6, -1.98), .5), ((7.25, 4.95, -2.12), .62), ((6.35, 4.55, -2.05), .36), ((8.55, 5.0, -1.0), .5), ((5.0, 4.9, -.9), .42)): ag.add(ball(q, r), 'slime')
hR = m.seg('HandR', 'ForeR', H_, 1700, atlas=1)
hR.add(union(ball(H_, 1.55), box((7.05, 1.95, -.5), (3.1, 2.2, 2.9), .95), k=.6), 'mut')
for i, (x, l) in enumerate(((5.85, 1.0), (6.75, 1.12), (7.65, 1.08), (8.45, .9))):                     # fist: knuckles, curled fingers, claws
    hR.add(tube([(x, 2.3, -1.6), (x + .03, 1.35, -2.25), (x, .62, -1.75), (x - .02, .75, -.7)], [.52 * l, .56 * l, .5 * l, .42 * l], .1), 'mut', .12)
    hR.add(spike((x, 1.75, -2.45), (x + .06, 2.45, -3.45 - .15 * l), .3 * l, (0, -.12, 0)), 'bone', .08)
    hR.add(cone((x - .02, .72, -.8), (x - .05, .95, .35), .32 * l, .03, .02), 'bone', .04)
hR.add(tube([(5.75, 2.5, -.7), (5.1, 1.7, -1.5), (5.4, .95, -2.2)], [.65, .58, .42], .2), 'mut', .2).add(spike((5.4, 1.0, -2.2), (6.1, .75, -3.1), .32), 'bone', .05); mutate(hR, 7)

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
