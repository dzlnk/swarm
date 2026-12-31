from kit import *
from bossik import *
from sdf import _len

m = Monster('Butcher', 14, dict(skin='#e39a84', skin2='#b9616a', bruise='#8d5a86', pale='#f4bfa4', leather='#8a2f2a', leather2='#5a1d20', edge='#c9803f', stitch='#f0cf94',
    iron='#5b6069', iron2='#33363f', steel='#aeb6bd', rust='#a9562c', pants='#39485f', pants2='#27324a', boot='#35302f', sole='#1f1d20', bone='#f3e6c4', mouth='#3a0f1a', tongue='#b8434f',
    wood='#7a4a2b', band='#e2d3b1', dark='#241c22', brass='#d9a13b', slime='#7ddc2f', tag='#f2c230'))
S = 14 / 14

# ---------------------------------------------------------------- pelvis (root): shorts, belt, tools
t = m.seg('Torso', None, (0, 5.6, .1), 1200, atlas=1)
pel = egg((0, 5.35, .1), (3.0, 1.5, 2.45)); t.add(pel, 'pants')
t.add(cap((1.6, 5.2, .1), (1.75, 4.5, .1), 1.45, 1.4).both(), 'pants', .5)
t.add(egg((0, 6.0, .05), (3.25, .8, 2.75)).meet(half((0, 1, 0), 6.35).meet(half((0, -1, 0), -5.55)), .12), 'leather2', .03)      # belt
for y in (5.62, 6.28): t.add(egg((0, 6.0, .05), (3.33, .8, 2.83)).meet(box((0, y, 0), (9, .12, 9), .04), .04), 'edge', .02)
buck = prism([(-1.0, 5.3), (1.0, 5.3), (1.25, 5.95), (1.0, 6.6), (-1.0, 6.6), (-1.25, 5.95)], -3.15, -2.6, .1); t.add(buck, 'iron', .03)
t.add(egg((0, 6.02, -3.12), (.62, .55, .3)), 'steel', .03).add(box((0, 5.55, -3.18), (.62, .34, .34), .1), 'steel', .1)                          # skull on the buckle
for sx in (1, -1): t.cut(egg((.25 * sx, 6.0, -3.4), (.17, .19, .2)), 'dark')
for x in (-.18, 0, .18): t.add(box((x, 5.45, -3.36), (.1, .24, .08), .03), 'dark')
for sx, yy in ((1, 0), (-1, 0)):
    for y in (5.6, 6.3): t.add(ball((.98 * sx, y, -3.14), .13), 'brass', .01)
# side tools: a hooked knife on the right, a small cleaver at the back
t.add(ring((-3.15, 5.45, -.7), .34, .1, 'x'), 'iron', .02)
t.add(curve([(-3.25, 5.2, -.7), (-3.3, 4.4, -.7), (-3.3, 3.9, -.35), (-3.3, 4.0, .15), (-3.3, 4.4, .2)], [.12, .13, .13, .1, .03], 12), 'steel', .02)
kn = prism([(-.32, 5.1), (.32, 5.1), (.36, 3.7), (.05, 3.1), (-.32, 3.5)], -.09, .09, .04).join(box((0, 5.55, 0), (.34, 1.0, .3), .1), .02)
t.add(kn.rot(0, 70, 0).move(2.75, .1, 1.35), 'steel', .02); t.paint(box((2.75, 5.9, 1.35), (.8, 1.2, .8)), 'wood', .02)
t.paint(both_masks(noise(.7, 2, 3), grad('y', 5.4, 4.0)), 'pants2', amount=.8)
t.paint(both_masks(stripes(.75, 'x', .3), lambda P: clamp((5.5 - P[:, 1]) * 20, 0, 1)), 'pants2', amount=.7)

# ---------------------------------------------------------------- barrel body with apron bib and straps
c = m.seg('Chest', 'Torso', (0, 6.2, .2), 3250)
belly = egg((0, 7.55, -.75), (3.65, 2.35, 2.95))
body = union(belly, egg((0, 9.3, .15), (3.75, 2.2, 2.45)), k=1.2); body = union(body, cap((-3.0, 10.35, .2), (3.0, 10.35, .2), 1.55), k=1.1)
body = union(body, egg((0, 11.0, 1.0), (2.7, 1.45, 1.7)), k=.9); body = union(body, egg((1.55, 9.75, -1.75), (1.6, 1.0, .85)).rot(0, 0, 12, (1.55, 9.75, -1.7)).both(), k=.5)
body = union(body, cap((0, 10.8, -.3), (0, 11.5, -1.0), 1.55, 1.4), k=.5)
c.add(body, 'skin')
for y, w in ((8.55, 2.3), (7.55, 2.5)): c.add(cap((-w, y + .1, 2.0), (w, y, 2.0), .62), 'skin', .5)                    # rolls of fat on the back
for y, r in ((11.5, .5), (11.05, .5)): c.add(cap((-.8, y, .95), (.8, y, .95), r), 'skin', .25)                     # neck folds
bibp = [(-1.75, 10.6), (1.75, 10.6), (2.1, 9.2), (3.1, 7.7), (3.3, 5.6), (-3.3, 5.6), (-3.1, 7.7), (-2.1, 9.2)]
inn = [(-1.48, 10.33), (1.48, 10.33), (1.85, 9.1), (2.83, 7.6), (3.02, 5.3), (-3.02, 5.3), (-2.83, 7.6), (-1.85, 9.1)]
bib = body.grow(.17).meet(prism(bibp, -7, -.3, .05), .05); c.add(bib, 'leather', .02)
hem = body.grow(.27).meet(prism(bibp, -7, -.3, .05), .05).meet(Shape(lambda P: -prism(inn, -9, 2, .02)(P), (-9,) * 3, (99,) * 3), .04); c.add(hem, 'leather2', .02)
stx = prism([(1.35, 9.6), (2.15, 9.5), (2.55, 13), (1.5, 13)], -7, .6, .05).both()                              # straps over the shoulders...
c.add(body.grow(.23).meet(stx, .05), 'leather2', .02)
bk = prism([(2.6, 12.6), (1.45, 12.6), (-2.6, 5.8), (-1.45, 5.8)], .3, 7, .05); c.add(body.grow(.25).meet(bk.both(), .05), 'leather2', .02)      # ...crossed on the back
c.add(cyl((0, 9.05, 2.4), (0, 9.05, 2.95), .8, .08), 'iron', .02).add(ring((0, 9.05, 2.95), .56, .13, 'z'), 'steel', .02)
for sx in (1, -1):
    c.add(ring((1.72 * sx, 10.0, -2.72), .42, .12, 'z').rot(8, 0, 0, (1.72 * sx, 10, -2.7)), 'brass', .02)
pocket = body.grow(.34).meet(prism([(-1.5, 7.4), (.9, 7.7), (.8, 6.4), (-1.3, 6.2)], -7, -1, .1), .06); c.add(pocket, 'leather2', .03)
for i, (x, col) in enumerate(((-.95, 'wood'), (-.2, 'iron'), (.4, 'wood'))):
    c.add(cap((x, 7.2, -3.75), (x + .12, 8.35 - .2 * i, -4.0 + .12 * i), .19, .22), col, .02); c.add(ring((x + .06, 7.75, -3.88), .2, .06), 'brass', .01)
patch = body.grow(.25).meet(prism([(1.2, 9.0), (2.2, 8.3), (1.9, 7.3), (.95, 7.85)], -7, -1, .05), .04); c.add(patch, 'edge', .02)
for a, b in (((1.05, 8.45), (1.4, 8.3)), ((1.6, 8.95), (1.75, 8.6)), ((1.9, 7.9), (2.3, 7.75)), ((1.25, 7.85), (1.4, 7.5))):
    c.add(body.grow(.33).meet(prism([(a[0], a[1] - .06), (b[0], b[1] - .06), (b[0], b[1] + .06), (a[0], a[1] + .06)], -7, -1, .02), .02), 'stitch')
# meat hooks stuck through the left shoulder, a stitched scar on the right breast
for x, y, z, r, s in ((-1.75, 12.0, .9, 12, 1.15), (-.55, 12.35, 1.75, -8, .95)):
    hk = curve([(0, -.5, 0), (0, .55, 0), (.05, 1.2, 0), (.55, 1.65, 0), (1.05, 1.35, 0), (1.1, .85, 0)], [.17, .17, .17, .16, .13, .02], 14).scale(s).rot(-16, 200, r).move(x, y, z); c.add(hk, 'steel', .02)
c.add(body.grow(.07).meet(cap((2.75, 9.9, -3), (3.35, 8.6, -3), .12).join(cap((2.75, 9.9, -1), (3.35, 8.6, -1), .3)), .05), 'skin2', .05)
c.paint(both_masks(noise(.45, 2, 5), lambda P: clamp((P[:, 1] < 10.6) * 1., 0, 1)), 'skin2', amount=.35)
stain = lambda P: clamp(noise(.55, 3, 8)(P) * 3 - .7, 0, 1) * (P[:, 2] < -.5) * (np.abs(P[:, 0]) < 3) * (P[:, 1] < 10)
c.paint(lambda P: stain(P) * (_len(P * v3((1, 1, 0)) - v3((0, 8, 0))) < 2.7), 'leather2', amount=.75)
c.paint(both_masks(spots(.55, .24, 4), lambda P: 1. * (P[:, 2] > .3)), 'bruise', amount=.4)
c.paint(lambda P: clamp((np.sin(np.abs(P[:, 0]) * 9 + P[:, 1] * 9) - .2) * 4, 0, 1) * (np.abs(prism(inn, -9, 9, .02)(P) + .22) < .055) * (P[:, 2] < -.6), 'stitch')

# ---------------------------------------------------------------- apron flap
a = m.seg('Apron', 'Torso', (0, 5.75, -2.5), 700, atlas=1)
pts = [(-2.3, 5.8), (2.3, 5.8), (2.75, 3.4), (2.6, 1.75), (2.05, 2.2), (1.7, 1.35), (1.0, 1.95), (.5, 1.2), (-.2, 1.75), (-.8, 1.05), (-1.4, 1.9), (-1.95, 1.4), (-2.3, 2.3), (-2.7, 2.0), (-2.75, 3.4)]
cur = lambda r0, r1: egg((0, 4.6, .8), (4.0, 7.2, 3.62 + r1)).cut(egg((0, 4.6, .8), (4.0 - .26, 7.0, 3.62 + r0)), .03)
sheet_ = cur(-.26, 0).meet(prism(pts, -4, -.9, .06), .05); a.add(sheet_, 'leather')
a.add(cur(-.3, .07).meet(prism(pts, -4, -.9, .06).cut(prism([(-2.05, 7), (2.05, 7), (2.45, 3.4), (2.2, 2.75), (-2.2, 2.75), (-2.45, 3.4)], -9, 9, .02), .03), .04), 'leather2', .02)
for x, y in ((-1.2, 3.9), (1.3, 3.3)): a.add(cur(-.2, .1).meet(prism([(x - .5, y - .45), (x + .4, y - .55), (x + .5, y + .4), (x - .4, y + .5)], -4, -.9, .04), .03), 'edge' if x > 0 else 'leather2', .02)
a.paint(lambda P: clamp(noise(.6, 3, 2)(P) * 3 - .6, 0, 1), 'leather2', amount=.75)
a.paint(both_masks(noise(1.1, 2, 6), grad('y', 2.6, 1.2)), 'slime', amount=.55)

# ---------------------------------------------------------------- head: bald brute, brow like a cliff, bear-trap half mask
h = m.seg('Head', 'Chest', (0, 11.35, -.75), 2300)
sk = union(egg((0, 12.5, -1.75), (1.55, 1.5, 1.65)), egg((0, 11.75, -1.9), (1.72, 1.0, 1.55)), k=.6); h.add(sk, 'skin')
h.add(cap((-.95, 12.72, -3.12), (0, 12.5, -3.3), .36, .3).both(), 'skin', .25)                                         # angry brow
for x in (0, .42): h.add(cap((x - .55, 13.12 + .1 * x, -2.85), (x + .3, 13.1, -2.9), .13), 'skin', .15)
for sx in (1, -1):
    h.cut(egg((.68 * sx, 12.28, -3.28), (.42, .24, .4)).rot(0, 0, 14 * sx, (.68 * sx, 12.28, -3.2)), 'dark', .06)
    h.add(cap((.5 * sx, 11.98, -3.12), (1.1 * sx, 12.1, -2.95), .13), 'skin2', .1)                                       # eye bags
ear = egg((0, 0, 0), (.26, .6, .42)).cut(egg((.16, .02, -.08), (.16, .36, .24)), .04)
h.add(ear.rot(0, -25, -12).move(1.72, 12.25, -1.5), 'skin', .08); h.add(ear.rot(0, -25, -12).flip().move(-1.72, 12.25, -1.5).cut(ball((-1.95, 12.75, -1.4), .3)), 'skin', .08)
h.add(prism([(0, 0), (.62, -.1), (.66, -.75), (.05, -.7)], -.05, .05, .03).rot(0, 60, 8).move(1.98, 11.9, -1.55), 'tag', .01)       # ear tag
h.cut(egg((0, 11.15, -3.0), (1.5, .62, 1.3)), 'mouth', .05)
upp = sk.grow(.19).meet(prism([(-1.95, 11.5), (1.95, 11.5), (1.95, 12.0), (.55, 12.02), (.28, 12.55), (-.28, 12.55), (-.55, 12.02), (-1.95, 12.0)], -5, -1.1, .05), .05); h.add(upp, 'iron', .02)
h.add(prism([(-2.9, 12.75), (-3.55, 12.62), (-3.98, 12.05), (-3.86, 11.72), (-3.0, 11.7)], -.2, .2, .08, 'zy'), 'iron2', .1); h.add(prism([(-3.0, 12.3), (-3.62, 12.2), (-3.78, 11.9), (-3.0, 11.9)], -.38, .38, .1, 'zy'), 'iron', .08)
for sx in (1, -1):
    for i in range(3): h.cut(box(((.62 + .3 * i) * sx, 11.77, -3.4 + .13 * i), (.13, .3, .8), .05), 'dark')
    for x, z in ((.45, -3.5), (1.62, -2.55)): h.add(ball((x * sx, 11.86, z), .1), 'brass', .01)
    h.add(cyl((1.6 * sx, 11.5, -1.35), (2.12 * sx, 11.5, -1.35), .5, .08), 'iron', .02).add(cyl((2.0 * sx, 11.5, -1.35), (2.24 * sx, 11.5, -1.35), .22, .06), 'brass', .01)
h.add(sk.grow(.12).meet(box((0, 11.62, -.2), (6, .42, 2.4), .06), .04), 'leather2', .02)                                   # strap around the back
tooth = lambda x, z, y, d, w=.24, l=.55, r=0: cone((x, y, z), (x * .96, y + d * l, z + .02), w, .03, .02)
for x in (-1.12, -.68, -.23, .23, .68, 1.12): h.add(tooth(x, -3.46 + .40 * x * x, 11.56, -1, .27, .72), 'steel', .01)
plate = sk.grow(.12).meet(prism([(-1.35, 13.0), (-.35, 12.95), (-.2, 14.4), (-1.5, 14.3)], -3.2, -1.1, .05), .05); h.add(plate, 'iron2', .02)       # plate bolted to the skull
for x, y, z in ((-1.15, 13.25, -2.78), (-.45, 13.3, -3.05), (-1.12, 13.62, -1.35), (-.42, 13.98, -1.4)): h.add(ball((x, y, z), .12), 'brass', .01)
h.add(sk.grow(.07).meet(prism([(.35, 12.95), (.5, 12.95), (1.0, 14.4), (.8, 14.4)], -4, -.6, .02), .03), 'skin2', .03)                                 # scar with staples
for i in range(4): h.add(sk.grow(.12).meet(box((.55 + .13 * i, 13.2 + .2 * i, -2.3 + .28 * i), (.52, .1, .9), .03).rot(0, 0, -15, (.55 + .13 * i, 13.2 + .2 * i, -2)), .02), 'steel', .01)
h.paint(both_masks(noise(.8, 2, 7), lambda P: 1. * (P[:, 1] > 12.05)), 'skin2', amount=.35)
j = m.seg('Jaw', 'Head', (0, 11.5, -1.35), 1100)
jb = union(egg((0, 11.05, -2.0), (1.72, .86, 1.72)), box((0, 10.75, -2.7), (1.9, .8, 1.5), .35), k=.3)
j.add(jb.meet(half((0, 1, -.06), 11.16)), 'iron'); j.cut(egg((0, 11.4, -2.2), (1.35, .55, 1.45)), 'mouth', .04)
j.add(egg((0, 11.0, -2.35), (.7, .25, .95)), 'tongue', .05)
j.add(jb.grow(.09).meet(half((0, 1, -.06), 11.14).meet(half((0, -1, .06), -10.86)), .03).cut(egg((0, 11.4, -2.2), (1.35, .55, 1.45)), .03), 'iron2', .02)
for sx in (1, -1): j.add(box((1.66 * sx, 11.35, -1.5), (.3, .62, .95), .1), 'iron2', .05)
for x in (-1.3, -.9, -.45, 0, .45, .9, 1.3): j.add(tooth(x, -3.5 + .42 * x * x, 10.92, 1, .27, .74), 'steel', .01)
for x in (-.75, 0, .75): j.add(box((x, 10.72, -3.45), (.2, .7, .2), .05), 'iron2', .02)
for m_, s_ in ((h, 1), (j, 1)): m_.paint(lambda P: clamp(noise(1.3, 3, 9)(P) * 2.5 - 1.1, 0, 1) * (P[:, 1] < 11.98) * (P[:, 2] < -1.1), 'rust', amount=.8)
e = m.seg('Eyes', 'Head', (0, 12.3, -3.0), 160, glow='#b6ff2e')
for sx in (1, -1): e.add(egg((.68 * sx, 12.26, -3.13), (.34, .22, .18)).meet(half((-.42 * sx, 1, 0), (12.32 - .42 * .68) / math.hypot(.42, 1)), .03), 'slime')

# ---------------------------------------------------------------- arms like hams
def fist(f, cx, cy, cz, sx):
    f.add(box((cx, cy + .15, cz), (1.75, 1.6, 2.1), .6), 'skin', .5)
    for i in range(4):
        z = cz - .84 + .54 * i; f.add(curve([(cx + .85 * sx, cy + .55, z), (cx + 1.08 * sx, cy - .3, z), (cx + .45 * sx, cy - .98, z), (cx - .45 * sx, cy - .85, z), (cx - .8 * sx, cy - .25, z)], [.36, .37, .36, .34, .3], 9), 'skin', .06)
        f.add(egg((cx - .84 * sx, cy - .22, z), (.12, .2, .2)), 'band', .02)
    f.add(curve([(cx - .75 * sx, cy + .6, cz - .3), (cx - .95 * sx, cy + .1, cz - 1.0), (cx - .3 * sx, cy - .3, cz - 1.42), (cx + .35 * sx, cy - .3, cz - 1.42)], [.42, .4, .36, .3], 7), 'skin', .12)
aR = m.seg('ArmR', 'Chest', (3.95, 10.25, .15), 700, atlas=1)
aR.add(ball((4.05, 10.2, .15), 1.72), 'skin').add(egg((4.7, 8.75, .05), (1.55, 1.75, 1.55)), 'skin', .7).add(cap((4.7, 8.9, .1), (5.15, 7.35, .15), 1.35, 1.2), 'skin', .4)
aR.paint(lambda P: (np.abs(P[:, 1] - 8.6 + .22 * (P[:, 0] - 4.6)) < .085) * clamp(np.sin(np.arctan2(P[:, 2] - .05, P[:, 0] - 4.75) * 9) * 8, 0, 1), 'leather2')      # "cut here" line
aR.paint(noise(.6, 2, 3), 'skin2', amount=.3)
fR = m.seg('ForeR', 'ArmR', (5.15, 7.35, .15), 1500, atlas=1)
fR.add(ball((5.15, 7.35, .15), 1.22), 'skin').add(egg((5.3, 6.2, .05), (1.5, 1.5, 1.5)), 'skin', .5).add(cap((5.3, 6.2, 0), (5.42, 4.9, -.2), 1.3, 1.0), 'skin', .3)
br = cap((5.28, 6.6, .05), (5.42, 4.95, -.2), 1.58, 1.18); fR.add(br.meet(box((5.3, 5.9, 0), (6, 1.55, 6), .06).rot(0, 0, 4, (5.3, 5.9, 0)), .05), 'leather', .02)
for y in (6.55, 5.25): fR.add(br.grow(.1).meet(box((5.3, y, 0), (6, .3, 6), .05).rot(0, 0, 4, (5.3, 5.9, 0)), .04), 'iron', .02)
for i in range(3): fR.add(cone((6.55, 5.35 + .55 * i, -.9 + .05 * i), (7.35, 5.5 + .55 * i, -1.35), .24, .03), 'steel', .02)
fist(fR, 5.45, 3.95, -.45, 1)
fR.paint(lambda P: noise(.7, 2, 5)(P) * (P[:, 1] < 4.9), 'skin2', amount=.4)

aL = m.seg('ArmL', 'Chest', (-3.95, 10.25, .15), 950, atlas=1)
aL.add(ball((-4.05, 10.2, .15), 1.72), 'skin').add(egg((-4.7, 8.75, .05), (1.55, 1.75, 1.55)), 'skin', .7).add(cap((-4.7, 8.9, .1), (-5.15, 7.35, .15), 1.35, 1.2), 'skin', .4)
pc = (-4.2, 10.25, .15)
for i, (r, y, rz) in enumerate(((2.02, 9.75, 24), (2.0, 10.4, 30))):                                                      # layered iron shoulder
    dome = ball(pc, r + .1 * i).cut(ball(pc, r - .2)).meet(half((0, -1, 0), -y).rot(0, 0, rz, pc), .06); aL.add(dome, 'iron2' if i == 0 else 'iron', .02)
for ang, z in ((38, -.9), (62, .1), (40, 1.1)):
    q = lambda r: (pc[0] - r * math.cos(math.radians(ang)), pc[1] + r * math.sin(math.radians(ang)), pc[2] + z * (r / 2)); aL.add(cone(q(1.85), q(3.0), .36, .03, .02), 'steel', .04)
aL.paint(lambda P: clamp(noise(1., 3, 4)(P) * 2.5 - 1., 0, 1) * (ball(pc, 1.95)(P) > 0), 'rust', amount=.8)
fL = m.seg('ForeL', 'ArmL', (-5.15, 7.35, .15), 1600, atlas=1)
fL.add(ball((-5.15, 7.35, .15), 1.22), 'skin').add(egg((-5.3, 6.2, .05), (1.5, 1.5, 1.5)), 'skin', .5).add(cap((-5.3, 6.2, 0), (-5.42, 4.9, -.2), 1.3, 1.0), 'skin', .3)
def link(c_, r, flat, big=.44):
    """One oval chain link standing along Y."""
    s = cap((0, -.22, 0), (0, .22, 0), big)
    return Shape(lambda P: np.sqrt((np.sqrt((P * P)[:, 0] + np.maximum(np.abs(P[:, 1]) - .2, 0) ** 2) - big + .1) ** 2 + P[:, 2] ** 2) - .125, (-big - .1, -big - .35, -.15), (big + .1, big + .35, .15)).rot(0, flat, 0).move(*c_)
for k, y in enumerate((6.6, 5.95, 5.3)):                                                                                    # chain wound round the forearm
    R_ = 1.47 - .14 * k; n_ = 11
    for i in range(n_):
        an = 360 / n_ * i + 12 * k; fL.add(link((0, 0, 0), 0, 0, .42).rot(90, 0, 0).rot(0, 0, 90 if i % 2 else 25).rot(0, 90, 0).move(0, 0, -R_).rot(0, an, 0).rot(0, 0, 12).move(-5.32 - .05 * k, y, .02 - .05 * k), 'iron' if i % 2 else 'steel', .01)
fist(fL, -5.45, 3.95, -.45, -1)

# ---------------------------------------------------------------- chain and meat hook in the left fist (hangs down from it)
C0 = (-5.45, 3.1, -.45); LK = .68
def chain(name, parent, y0, n, big=.46):
    s = m.seg(name, parent, (C0[0], y0, C0[2]), n * 190, atlas=1)
    for i in range(n): s.add(link((C0[0], y0 - LK * (i + .5) + .05, C0[2]), 0, 90 * (i % 2), big), 'iron' if i % 2 else 'steel')
    s.paint(lambda P: clamp(noise(1.6, 2, 4)(P) * 2 - .7, 0, 1), 'rust', amount=.8); return s
chain('Chain1', 'ForeL', C0[1], 2); chain('Chain2', 'Chain1', C0[1] - 2 * LK, 2)
hy = C0[1] - 4 * LK; hk = m.seg('Hook', 'Chain2', (C0[0], hy, C0[2]), 620, atlas=1)
hk.add(ring((C0[0], hy - .3, C0[2]), .34, .14, 'x'), 'iron'); hk.add(cyl((C0[0], hy - .6, C0[2]), (C0[0], hy - 1.1, C0[2]), .3, .06), 'iron2', .02)
hk.add(curve([(0, -1.0, 0), (0, -1.8, 0), (0, -2.45, -.35), (0, -2.75, -1.1), (0, -2.3, -1.75), (0, -1.6, -1.8)], [.24, .24, .25, .24, .19, .03], 14).move(C0[0], hy, C0[2]), 'steel', .02)
hk.paint(lambda P: clamp(noise(1.2, 3, 4)(P) * 2 - .8, 0, 1), 'rust', amount=.6)

# ---------------------------------------------------------------- the cleaver: a door-sized, notched slab
g = (5.45, 3.95, -.45); cl = m.seg('Cleaver', 'ForeR', g, 1300, atlas=1); X = g[0]
cl.add(cap((X, g[1], 1.3), (X, g[1], -1.9), .33, .36), 'wood'); cl.add(ball((X, g[1], 1.45), .5), 'iron', .02)
for z in (-1.55, -.9, .9): cl.add(ring((X, g[1], z), .37, .09, 'z'), 'brass', .01)
bl = [(-1.9, 4.5), (-2.4, 5.35), (-8.6, 5.75), (-9.0, 5.3), (-9.15, 1.5), (-8.2, 1.25), (-7.7, 1.85), (-7.3, 1.2), (-5.7, 1.05), (-5.25, 1.75), (-4.7, 1.0), (-3.2, 1.05), (-2.55, 1.7), (-2.3, 3.2), (-1.9, 3.5)]
blade = prism(bl, X - .26, X + .26, .05, 'zy')
wedge = half((1, .17, 0), X + .1 + .17 * 2.6).meet(half((-1, .17, 0), -X + .1 + .17 * 2.6)) ; wedge = half((1, -.16, 0), X - .16 * 1.0 + .03).meet(half((-1, -.16, 0), -X - .16 * 1.0 + .03))
blade = blade.meet(wedge, .02).cut(cyl((X - 1, 4.85, -8.1), (X + 1, 4.85, -8.1), .36, .02), .04); cl.add(blade, 'steel', .02)
cl.add(prism([(-1.75, 3.2), (-1.75, 4.75), (-2.9, 5.0), (-2.75, 3.1)], X - .36, X + .36, .08, 'zy'), 'iron2', .03)
cl.add(prism([(-2.3, 5.1), (-8.65, 5.5), (-8.8, 5.95), (-2.3, 5.62)], X - .34, X + .34, .08, 'zy'), 'iron2', .02)
for z in (-3.6, -5.2, -6.8): cl.add(cyl((X - .42, 5.35 - .06 * (z + 2.3) * .9 * 1., z), (X + .42, 5.35 - .06 * (z + 2.3) * .9, z), .16, .04), 'brass', .01)
cl.paint(lambda P: clamp((2.0 + .25 * noise(1.2, 2, 3)(P) - P[:, 1]) * 6, 0, 1) * (P[:, 2] < -2.2), '#e4ecec', amount=.8)
cl.paint(lambda P: clamp(noise(.8, 3, 11)(P) * 2.6 - .7, 0, 1) * (P[:, 2] < -2) * (P[:, 1] > 2.1), 'rust', amount=.85)
cg = m.seg('CleaverGlow', 'Cleaver', g, 420, glow='#9dff2a')
crk = [[(-8.9, 2.5), (-7.6, 3.1), (-7.0, 2.6), (-5.6, 3.5), (-4.6, 3.1), (-3.6, 3.9)], [(-7.0, 2.6), (-6.4, 1.6)], [(-5.6, 3.5), (-5.9, 4.6)], [(-4.6, 3.1), (-4.2, 2.1)]]
for ln_ in crk:
    r_ = np.linspace(.17, .05, len(ln_)) if len(ln_) > 2 else [.12, .03]
    for a_, b_, u, v in zip(ln_, ln_[1:], r_, r_[1:]):
        th = lambda y: .03 + .16 * (y - 1.0) + .01
        for sd in (1, -1): cg.add(cap((X + sd * min(.24, th(a_[1])), a_[1], a_[0]), (X + sd * min(.24, th(b_[1])), b_[1], b_[0]), max(u, .1), max(v, .085)), 'slime')

# ---------------------------------------------------------------- legs: short, thick, rubber boots with iron toes
def leg(s, sx):
    q = lambda x, y, z: (x * sx, y, z); at = 1
    l = m.seg('Leg' + s, 'Torso', q(1.75, 5.5, .1), 420, atlas=at); l.add(cap(q(1.75, 5.35, .1), q(1.9, 3.3, .0), 1.5, 1.25), 'pants')
    l.paint(both_masks(stripes(.75, 'x', .3), lambda P: 1. * (P[:, 1] > 0)), 'pants2', amount=.7); l.paint(noise(.8, 2, 2), 'pants2', amount=.5)
    k = m.seg('Shin' + s, 'Leg' + s, q(1.9, 3.3, 0), 680, atlas=at); k.add(ball(q(1.9, 3.3, 0), 1.24), 'pants').add(cap(q(1.9, 3.2, 0), q(1.95, 2.5, .05), 1.2, 1.2), 'pants', .1)
    rag = around(prism([(-.42, 3.0), (.42, 3.0), (.1, 1.95)], -1.5, 0, .05), 9, start=10).move(*q(1.95, 0, .05)).meet(cyl(q(1.95, 1, .05), q(1.95, 4, .05), 1.36)); k.add(rag, 'pants', .03)
    k.add(cone(q(1.98, 1.0, .1), q(1.95, 2.6, .05), 1.02, 1.18, .1), 'boot', .02).add(ring(q(1.95, 2.3, .05), 1.1, .17), 'sole', .03)
    if sx < 0: k.add(egg(q(1.9, 3.25, -.85), (.95, .95, .6)), 'iron', .03).add(cone(q(1.9, 3.3, -1.3), q(1.9, 3.5, -2.1), .3, .03), 'steel', .03)
    k.paint(both_masks(stripes(.75, 'x', .3), lambda P: 1. * (P[:, 1] > 2.6)), 'pants2', amount=.7)
    f = m.seg('Foot' + s, 'Shin' + s, q(1.98, 1.05, .1), 620, atlas=at); f.add(ball(q(1.98, 1.1, .1), 1.05), 'boot').add(egg(q(2.05, .75, -.9), (1.25, .85, 1.7)), 'boot', .5)
    f.add(egg(q(2.05, .72, -1.55), (1.3, .92, 1.25)).meet(half((0, 0, 1), -1.45), .05), 'iron', .02)
    for i in range(3): f.add(ball(q(1.35 + .7 * i, .75 + (.6 if i == 1 else .42), -1.62), .13), 'brass', .01)
    f.add(prism([(p[0] * sx, p[1]) for p in ((1.0, 1.05), (3.0, 1.05), (3.3, -.6), (3.2, -2.2), (2.6, -2.95), (1.6, -2.95), (.95, -2.2), (.85, -.6))], 0, .38, .08, 'xz'), 'sole', .03)
    f.cut(box(q(2, .1, -.2), (5, .5, .5), .05), 'sole', .02); f.paint(both_masks(noise(1.2, 2, 5), grad('y', 1.2, .2)), 'slime', amount=.35)
leg('R', 1); leg('L', -1)

LIMBS = {'fR': dict(bones=('LegR', 'ShinR', 'FootR'), pole=(.12, 0, -1), pole0=(0, 0, -1)), 'fL': dict(bones=('LegL', 'ShinL', 'FootL'), pole=(-.12, 0, -1), pole0=(0, 0, -1)),
    'cl': dict(bones=('ArmR', 'ForeR', 'Cleaver'), pole=(1, -.4, .8), pole0=(0, 0, 1), arm=True)}
exec(open(os.path.join(HERE, 'butcher_clips.py')).read()) if os.path.exists(os.path.join(HERE, 'butcher_clips.py')) else m.clip('idle', 2, [(0, 'spline', {'Torso': (0, 0, 0)})])

if __name__ == '__main__': main(m)
