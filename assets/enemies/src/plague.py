from citykit import *

m = Monster('Plague', 16, dict(coat='#553a86', coat2='#382461', trim='#8a5bc4', lining='#8c2f63', robe='#271b40', hat='#33264f', hat2='#201638', mask='#ecdfbd', mask2='#b99d6c', leather='#7a4a2c', leather2='#4d2d1e',
    brass='#e0a53a', brass2='#9a6420', bone='#f2e7c9', dark='#170d24', gum='#a03a63', skin='#66788f', skin2='#465469', claw='#f0e2b4', wood='#6b4530', wood2='#43291f', feather='#1c2b38', feather2='#2f5560', wrap='#d8c79d', wrap2='#a88f60', glass='#9fd8c0'))
G = '#8dff2a'; V = '#c13dff'

# --- torso -------------------------------------------------------------------------------------
t = m.seg('Torso', None, (0, 6.6, 0), 3300, .062)
t.add(cap((0, 6.7, 0), (0, 9.6, .1), 1.3, 1.8), 'coat').add(cap((-1.5, 10.0, .2), (1.5, 10.0, .2), 1.08), 'coat', .6).add(egg((0, 10.2, .95), (1.7, 1.35, 1.2)), 'coat', .5)
t.add(cone((0, 7.2, 0), (0, 4.6, 0), 1.25, 1.42, .1), 'robe', .1).add(coat(0, 181, 6.2, 2.7, 1.2, 1.95, .3, 7, .16, .4, 2.6, 1.3, 9, .92, 1.), 'robe', .05)
t.add(cap((0, 10.9, -.2), (0, 11.7, -.75), .8, .72), 'robe', .1)
# open rib cage in the chest
t.cut(egg((0, 8.75, -1.75), (.98, 1.42, 1.15)), 'dark', .08)
t.add(cap((0, 7.4, -.9), (0, 10.0, -.8), .2), 'bone', .03)
for i in range(4):
    y = 9.75 - i * .62; w = (.9, 1.0, .95, .8)[i]
    t.add(curve([(w, y + .15, -1.25), (w * .86, y, -1.75), (w * .42, y - .16, -1.86), (.2, y - .3, -1.78)], [.17, .16, .15, .1], 7).both(), 'bone', .03)
# belt, buckle, vials
belt = coat(0, 181, 6.98, 6.42, 1.56, 1.66, .3, fold=0, jag=0, teeth=3, sz=.95); t.add(belt, 'leather', .02)
t.add(ring((0, 6.75, -1.68), .42, .12, 'z'), 'brass', .01).add(ball((0, 6.75, -1.66), .3), 'bone', .01).add(cone((0, 6.72, -1.8), (0, 6.35, -2.35), .15, .03), 'bone', .05)
t.cut(ball((.12, 6.82, -1.93), .09).both(), 'dark', .01)
VI = [(-1.28, -1.3, 1.), (-.82, -1.62, .85), (.98, -1.55, 1.05), (1.46, -1.1, .85)]
for x, z, s in VI:
    t.add(cyl((x, 6.62, z), (x, 6.9, z), .2 * s, .04), 'brass', .01).add(ball((x, 7.0, z), .15), 'leather2', .02).add(ring((x, 5.52 + .55 * (1 - s), z), .24 * s, .09), 'brass', .01)
# short torn upper skirt over the long panels
sk = coat(180, 152, 6.5, 4.5, 1.62, 2.75, .17, 8, .14, 1, 5, .9, 4, .92, 1.); t.add(sk, 'coat', .02); t.paint(sk.inner, 'coat2', amount=0)
# feather mantle, three rows
fe = lambda L, w: prism([(-w * .7, .25), (w * .7, .25), (w, -L * .45), (w * .45, -L * .85), (0, -L), (-w * .45, -L * .85), (-w, -L * .45)], -.1, .1, .08).add_ridge(L) if False else prism([(-w * .7, .25), (w * .7, .25), (w, -L * .45), (w * .45, -L * .85), (0, -L), (-w * .45, -L * .85), (-w, -L * .45)], -.11, .11, .08)
def row(n, y, R, L, w, tilt, st, sd): return polar(fe(L, w).join(cap((0, .2, -.09), (0, -L * .8, -.09), .075, .03), .03).rot(tilt, 0, 0).move(0, y, -R), n, st, 1.32, .92, .3, sd).move(0, 0, .15)
t.add(row(15, 10.75, 1.75, 2.5, .5, 32, 0, 1), 'feather', .02).add(row(13, 11.2, 1.45, 1.9, .48, 46, 9, 2), 'feather2', .02).add(row(11, 11.55, 1.05, 1.4, .44, 60, 0, 3), 'feather', .02)
# tall stiff collar behind the head
col = coat(180, 112, 13.0, 11.1, 2.15, 1.25, .2, 7, .1, 0, 4, 0, 2, .95, 1., (0, -.35)); t.add(col.cut(polar(prism([(-.32, 13.2), (.32, 13.2), (0, 12.45)], -3, -1, .02), 13, 14, 1, .95).move(0, 0, -.35), .02), 'coat', .02)
t.paint(lambda P: col.inner(P) * (P[:, 1] > 11.3) * (col(P) < .05), 'lining')
# crow skull on the left shoulder
K = lambda s: s.rot(12, 38, 14, (-2.35, 11.2, -.2))
sk1 = K(egg((-2.35, 11.25, -.2), (.88, .8, .95)).join(curve([(-2.35, 11.15, -.95), (-2.35, 10.95, -1.9), (-2.35, 10.35, -2.75)], [.52, .34, .07], 7), .25)); t.add(sk1, 'mask', .02)
t.cut(K(ball((-1.86, 11.35, -.88), .3).join(ball((-2.84, 11.35, -.88), .3))), 'dark', .04).cut(K(egg((-2.12, 11.12, -1.5), (.12, .09, .22)).join(egg((-2.58, 11.12, -1.5), (.12, .09, .22)))), 'dark', .02)
t.add(K(ring((-2.35, 11.25, .15), .86, .1, 'z')), 'leather', .02)
# chest strap across the back, pouch
t.add(box((1.35, 6.2, 1.05), (.95, .95, .6), .15).rot(0, -52, 0, (1.35, 6.2, 1.05)), 'leather', .02).add(box((1.38, 6.55, 1.1), (1.05, .35, .72), .12).rot(0, -52, 0, (1.35, 6.2, 1.05)), 'leather2', .01)
t.paint(both_masks(noise(1.1, 2, 4), grad('y', 7.5, 4.6)), 'coat2', amount=.9)
def lapel(sx):
    n = 'LapelR' if sx > 0 else 'LapelL'; s = m.seg(n, 'Torso', (1.72 * sx, 8.8, -.95), 330, .055)
    c = coat(31 * sx, 29, 10.35, 7.02, 2.3, 1.92, .22, 6, .05, 0, 4, .5, 5 + sx, .98, 1., (0, 0), .03); s.add(c, 'coat')
    e = coat(6.5 * sx, 4, 10.4, 7.1, 2.38, 2.0, .26, 6, 0, 0, 6, .2, 5, .98, 1., (0, 0), .01); s.add(e, 'trim', .02)
    for y in (9.6, 8.9, 8.2, 7.6): s.add(ball((.62 * sx, y, -2.36 + (9.6 - y) * .11), .2), 'brass', .01)
    s.paint(c.inner, 'lining'); return s
lapel(1); lapel(-1)
g = m.seg('Brew', 'Torso', (0, 8.7, -1.3), 420, .05, glow=G)
g.add(egg((0, 8.7, -1.42), (.56, .85, .46)), 'bone')
for x, z, s in VI: g.add(egg((x, 6.05 + .28 * (1 - s), z), (.27 * s, .52 * s, .27 * s)), 'bone')

# --- head ---------------------------------------------------------------------------------------
h = m.seg('Head', 'Torso', (0, 11.5, -.7), 2500, .042)
h.add(egg((0, 12.75, -.95), (1.42, 1.5, 1.45)), 'coat2').add(cone((0, 12.2, -.75), (0, 11.0, -.6), 1.2, 1.5, .1), 'coat2', .2)
h.cut(polar(prism([(-.25, 10.8), (.25, 10.8), (0, 11.4)], -2.2, 0, .02), 9).move(0, 0, -.65), 'coat2', .01)
h.add(egg((0, 12.7, -1.45), (1.2, 1.3, 1.12)), 'mask', .03)
bk = curve([(0, 12.55, -2.0), (0, 12.5, -3.1), (0, 12.15, -4.3), (0, 11.45, -5.3), (0, 10.55, -5.85)], [1.0, .74, .52, .3, .07], 14)
cutl = prism([(-1.2, 11.9), (-2.4, 11.98), (-3.4, 12.0), (-4.3, 11.75), (-5.0, 11.2), (-5.45, 10.6), (-5.6, 9.8), (-1.2, 9.8)], -2, 2, .02, 'zy')
h.add(bk.cut(cutl, .04), 'mask', .22)
h.cut(egg((0, 11.95, -2.9), (.5, .16, 1.5)), 'dark', .03)
for i in range(7):                                                             # upper fangs
    z = -2.35 - i * .42; w = .60 - i * .068; y = 12.02 - max(0, i - 3) * .13; h.add(cone((w, y + .1, z), (w * .95, y - .36 + i * .02, z - .05), .13, .02).both(), 'bone', .01)
h.add(curve([(0, 13.5, -2.3), (0, 13.3, -3.1), (0, 12.8, -4.1), (0, 12.25, -4.9)], [.16, .14, .1, .05], 7), 'mask', .15)       # ridge
h.cut(egg((.42, 12.75, -3.65), (.13, .1, .34)).rot(-20, 12, 0, (.42, 12.75, -3.65)).both(), 'dark', .04)     # nostril
for z, y, r in ((-2.95, 12.45, .86), (-4.2, 12.12, .62)): h.add(ring((0, y, z), r, .085, 'z', 1.6).rot(-12 if z > -4 else -30, 0, 0, (0, y, z)).cut(cutl, .02), 'leather', .01)
h.add(ball((.78, 12.72, -2.98), .11).both(), 'brass', .01).add(ball((.5, 12.45, -4.28), .09).both(), 'brass', .01)
EY = (.68, 12.95, -2.12); eyr = (6, -26, 0)
gog = cone((.68, 12.95, -1.7), (.68, 12.95, -2.42), .62, .56, .06).rot(*eyr, about=EY).both(); h.add(gog, 'brass', .03)
h.cut(cyl((.68, 12.95, -2.2), (.68, 12.95, -3), .42, .02).rot(*eyr, about=EY).both(), 'dark', .02)
for a in range(0, 360, 60): h.add(ball((.68 + .55 * math.cos(math.radians(a)), 12.95 + .55 * math.sin(math.radians(a)), -2.4), .075).rot(*eyr, about=EY).both(), 'brass2', .01)
h.add(box((.70, 13.40, -2.36), (1.15, .3, .62), .13).rot(0, -22, 20, (.70, 13.40, -2.36)).both(), 'leather', .04)              # angry brow
h.add(coat(180, 158, 12.75, 12.3, 1.5, 1.5, .16, fold=0, jag=0, teeth=2, sz=1, c=(0, -.95)), 'leather', .02)
h.cut(curve([(-.95, 12.25, -2.7), (-.62, 12.6, -2.95), (-.5, 12.95, -3.0)], [.03, .05, .02], 5), 'leather2', .02)
h.paint(both_masks(noise(1.4, 3, 8), lambda P: clamp(.5 - P[:, 2] * .2, 0, 1)), 'mask2', amount=.75); h.paint(both_masks(cracks(1.1, .05, 3), noise(1, 1, 5)), 'leather2', amount=.6)
j = m.seg('Jaw', 'Head', (0, 12.0, -1.9), 520, .042)
j.add(curve([(0, 11.92, -1.9), (0, 11.84, -3.0), (0, 11.58, -4.1), (0, 11.1, -4.85), (0, 10.62, -5.15)], [.66, .5, .34, .2, .05], 12).meet(cutl.move(0, -.05, 0), .04), 'mask')
j.cut(egg((0, 11.98, -3.0), (.42, .22, 1.5)), 'gum', .04).add(egg((0, 11.72, -3.1), (.26, .12, 1.2)), 'gum', .05)
for i in range(6): z = -2.55 - i * .42; w = .50 - i * .062; y = 11.8 - max(0, i - 2) * .13; j.add(cone((w, y - .1, z), (w, y + .2, z), .11, .02).both(), 'bone', .01)
j.paint(noise(1.4, 3, 8), 'mask2', amount=.6)
le = m.seg('Lens', 'Head', EY[:1] * 0 + (0, 12.95, -2.2), 200, .035, glow=G); le.add(egg((.68, 12.95, -2.3), (.33, .33, .2)).rot(*eyr, about=EY).both(), 'bone')
lv = m.seg('LensRing', 'Head', (0, 12.95, -2.2), 260, .035, glow=V); lv.add(ring((.68, 12.95, -2.31), .385, .06, 'z').rot(*eyr, about=EY).both(), 'bone')

# --- hat ------------------------------------------------------------------------------------------
ha = m.seg('Hat', 'Head', (0, 13.6, -.8), 1450, .055)
def brim(P):
    x, z = P[:, 0], P[:, 2] + .95; r = np.sqrt(x * x + z * z); a = np.arctan2(x, -z); R = 3.15 + .12 * np.sin(5 * a + 1) - .55 * np.exp(-((a - 1.15) / .13) ** 2) - .3 * np.exp(-((a + 2.2) / .09) ** 2)
    y = 13.95 - .05 * r * r + .10 * np.sin(3 * a + .6) * (r / 3) ** 2 - .035 * x * x * (np.abs(x) > 0) + .16 * np.exp(-((r - 2.9) / .5) ** 2) + .06 * z * (r / 3)
    return (smax(np.abs(P[:, 1] - y) - .115, r - R, .09) * .72).astype(F)
ha.add(Shape(brim, (-3.4, 12.6, -4.4), (3.4, 14.6, 2.5)), 'hat')
ha.add(cone((0, 13.6, -.9), (.05, 15.0, -.8), 1.52, 1.22, .15), 'hat', .15).add(cone((.05, 14.8, -.8), (.3, 15.9, -.45), 1.22, .98, .2), 'hat', .12)
ha.cut(egg((.32, 16.15, -.45), (.7, .35, .7)), 'hat2', .15).cut(curve([(-.6, 15.6, -1.75), (-.4, 15.1, -2.0), (-.75, 14.75, -2.1)], [.04, .1, .04], 5), 'dark', .03)
ha.add(cone((0, 14.02, -.88), (.02, 14.55, -.84), 1.56, 1.41, .06), 'leather', .02)
ha.add(box((0, 14.25, -2.4), (.8, .72, .2), .08).cut(box((0, 14.25, -2.5), (.42, .34, .5), .03)).rot(-10, 0, 0, (0, 14.25, -2.4)), 'brass', .01)
for a, L, c in ((-24, 2.0, 'feather2'), (-46, 1.6, 'lining')):
    ha.add(prism([(-.12, 0), (.12, 0), (.32, L * .45), (.2, L * .8), (0, L), (-.2, L * .75), (-.3, L * .4)], -.07, .07, .05).rot(0, 90, 0).rot(a * 1.1, 0, 0).move(1.42, 14.05, -.7), c, .02)
ha.paint(noise(1.2, 2, 6), 'hat2', amount=.6)
ha.paint(lambda P: clamp((np.sqrt(P[:, 0] ** 2 + (P[:, 2] + .95) ** 2) - 2.78) * 9, 0, 1), 'trim', amount=.55)

# --- arms ---------------------------------------------------------------------------------------------
a = m.seg('ArmR', 'Torso', (2.05, 10.15, .1), 560, .06)
a.add(ball((2.05, 10.15, .1), .95), 'coat').add(cap((2.2, 9.9, .1), (2.55, 7.85, .15), .82, .72), 'coat', .2)
a.add(ring((2.42, 8.7, .13), .74, .13).rot(0, 0, 10, (2.42, 8.7, .13)), 'leather', .02).add(box((2.52, 8.7, -.62), (.4, .4, .16), .05), 'brass', .01); a.paint(noise(1.1, 2, 3), 'coat2', amount=.7)
m.mirror(a, 'ArmL')
f = m.seg('ForeR', 'ArmR', (2.55, 7.85, .15), 1280, .05); hx = lambda s: s.move(2.72, 0, 0)
f.add(ball((2.55, 7.85, .15), .72), 'coat').add(cap((2.57, 7.7, .13), (2.68, 5.9, -.02), .5, .42), 'wrap', .02)
sl = coat(0, 181, 7.95, 5.6, .62, 1.32, .15, 6, .1, .5, 2.2, .8, 6, 1., 1.3, (2.62, .1)); f.add(sl, 'coat', .05); f.paint(lambda P: sl.inner(P) * (P[:, 1] < 7.2) * (np.abs(sl(P)) < .06), 'lining')
f.paint(lambda P: sl.hem(P, .22) * (np.abs(sl(P)) < .05) * (1 - sl.inner(P)), 'trim', amount=.8)
for y in (6.6, 6.25, 5.9, 5.58): f.add(ring((2.67, y, 0), .43, .11, squash=1.2).rot(6, 0, 9 * (-1) ** int(y * 10), (2.67, y, 0)), 'wrap', .03)
f.add(egg((2.72, 5.0, -.08), (.42, .68, .62)), 'skin', .1)
f0 = list(f.ops)
for i, z in enumerate((-.52, -.1, .34)):                                       # three long crow fingers and a thumb, hooked
    f.add(curve([(2.76, 4.72, z), (2.98, 4.05, z * 1.25), (2.86, 3.45, z * 1.4)], [.24, .2, .17], 6), 'skin', .06).add(ball((2.99, 4.05, z * 1.25), .235), 'skin2', .05)
    f.add(curve([(2.86, 3.5, z * 1.4), (2.68, 3.0, z * 1.45), (2.3, 2.62, z * 1.45)], [.18, .13, .025], 6), 'claw', .01)
f.add(curve([(2.5, 5.05, -.5), (2.2, 4.6, -.85), (2.12, 4.15, -.8)], [.22, .19, .16], 6), 'skin', .06).add(curve([(2.12, 4.2, -.8), (2.15, 3.8, -.68), (2.3, 3.5, -.5)], [.16, .11, .025], 5), 'claw', .01)
f.paint(both_masks(stripes(1.8, 'y', .28), lambda P: (P[:, 1] < 5) * 1.), 'skin2', amount=.8)
fl = m.mirror(f, 'ForeL', 'ArmL')
f.ops = f0                                                                      # right hand: closed round the staff
for z in (-.58, -.12, .34):
    f.add(curve([(2.86, 4.75, z), (3.02, 4.3, z), (2.86, 3.88, z), (2.5, 3.8, z)], [.25, .22, .2, .18], 8), 'skin', .06).add(ball((3.03, 4.3, z), .25), 'skin2', .05)
    f.add(curve([(2.55, 3.8, z), (2.22, 3.86, z), (1.98, 4.2, z)], [.18, .14, .025], 6), 'claw', .01)
f.add(curve([(2.5, 4.95, -.4), (2.14, 4.65, -.55), (2.1, 4.2, -.45)], [.24, .2, .16], 6), 'skin', .06).add(curve([(2.1, 4.25, -.45), (2.2, 3.95, -.42), (2.45, 3.74, -.36)], [.16, .12, .025], 5), 'claw', .01)
# --- staff: modelled upright, laid forward in the rest pose, so that a raised forearm holds it upright
GR = (2.55, 4.25, -.15); lay = lambda s: s.move(*GR).rot(-90, 0, 0, GR)
s = m.seg('Staff', 'ForeR', GR, 1000, .05, atlas=1)
wd = curve([(0, -6.2, 0), (.1, -3.5, .06), (-.06, 0, 0), (.08, 3.2, -.05), (0, 6.0, 0)], [.21, .25, .23, .27, .32], 12).displace(noise(2.2, 1, 2), .05); s.add(lay(wd), 'wood')
s.add(lay(curve([(0, 5.8, 0), (.35, 7.3, .5), (.1, 8.8, .35), (-.0, 9.5, -.8), (0, 9.0, -2.0), (0, 8.2, -2.25), (0, 7.75, -1.75)], [.32, .3, .27, .25, .22, .16, .07], 18)), 'wood', .06)
s.add(lay(curve([(.05, 6.0, .1), (-.55, 6.9, .45), (-.35, 8.0, .75), (-.7, 8.9, .9)], [.2, .17, .13, .03], 9)), 'wood', .05)
for y in (5.7, 1.0, -1.15, -5.0): s.add(lay(cyl((0, y - .16, 0), (0, y + .16, 0), .38, .06)), 'brass', .01)
s.add(lay(cone((0, -5.9, 0), (0, -7.3, 0), .3, .03)), 'brass', .02)
s.add(lay(ring((0, 8.62, -2.0), .2, .07, 'x')), 'brass', .01)
s.add(lay(egg((0, 6.45, -.35), (.5, .55, .52)).join(curve([(0, 6.4, -.8), (0, 6.2, -1.35), (0, 5.8, -1.75)], [.3, .2, .04], 6), .15)), 'mask', .02).cut(lay(ball((.32, 6.55, -.68), .17).both()), 'dark', .03)
s.paint(stripes(2.2, 'z', .35, .8), 'wood2', amount=.8)
HK = tuple(np.array(GR) + (0, 8.42, -2.0)); piv = tuple((rotm((-90, 0, 0)) @ (np.array(HK) - GR) + GR).tolist())
l = m.seg('Lantern', 'Staff', piv, 950, .045, atlas=1); c = (0, 8.42, -2.0); L = lambda s: lay(s.move(*c))
l.add(L(ring((0, -.12, 0), .2, .07, 'z')), 'brass').add(L(cone((0, -.35, 0), (0, -.95, 0), .2, .95, .06)), 'brass', .02).add(L(cyl((0, -.88, 0), (0, -1.08, 0), 1.02, .06)), 'brass2', .01)
l.add(L(cyl((0, -2.72, 0), (0, -2.95, 0), .98, .06)), 'brass2', .01).add(L(cone((0, -2.9, 0), (0, -3.5, 0), .8, .08, .05)), 'brass', .02)
l.add(L(polar(curve([(0, -.95, -.86), (0, -1.8, -1.04), (0, -2.8, -.86)], .095, 6), 6)), 'brass', .02).add(L(cone((0, -2.75, 0), (0, -2.2, 0), .7, .35, .05)), 'brass2', .02)
lg = m.seg('LanternGlow', 'Lantern', piv, 220, .06, glow=G, atlas=1); lg.add(L(egg((0, -1.82, 0), (.76, .82, .76))), 'bone')

# --- coat panels ------------------------------------------------------------------------------------------
def panel(n, a0, half, R0, R1, yb, sd, tris=640, seam=None):
    r = math.radians(a0); s = m.seg(n, 'Torso', (R0 * math.sin(r), 6.6, -R0 * math.cos(r) * .9), tris, .065, atlas=1)
    c = coat(a0, half, 6.7, yb, R0, R1, .18, 8, .2, sd * 1.3, 4.2, 1.7, sd, .9, 1.1, ragged=.05); s.add(c, 'coat')
    s.paint(both_masks(noise(.8, 3, sd), grad('y', 5, 1)), 'coat2', amount=.95); s.paint(lambda P: c.hem(P, .16), 'coat2', amount=.6); s.paint(c.inner, 'lining'); s.paint(both_masks(c.inner, grad('y', 1.5, 6.5)), 'robe', amount=.8)
    for ed in seam or (): s.paint(lambda P, ed=ed: clamp(((np.degrees(np.arctan2(P[:, 0], -P[:, 2] / .9)) - a0 + 180) % 360 - 180) * ed - half + 5.5, 0, 1) * (1 - c.inner(P)) * (1 - c.hem(P, .1)), 'trim')
    return s
panel('CoatFR', 36, 25, 1.72, 4.0, 1.5, 1, 560, (-1,)); panel('CoatFL', -36, 25, 1.72, 4.0, 1.8, 2, 560, (1,))
panel('CoatSR', 92, 38, 1.6, 3.8, 1.0, 3); panel('CoatSL', -92, 38, 1.6, 3.8, 1.2, 4)
panel('CoatBR', 153, 32, 1.72, 4.5, .4, 5, 700, (1,)); panel('CoatBL', -153, 32, 1.70, 4.4, .6, 6, 700, (-1,))
pt = m.segs['CoatFL']; pq = box((-1.75, 4.2, -1.9), (1.0, 1.1, 1.6), .1).rot(0, 38, 8, (-1.75, 4.2, -1.9)); pt.paint(pq, 'lining').paint(pq.shell(.1).meet(Shape(lambda P: .5 - stripes(3, 'y')(P), (-9,) * 3, (9,) * 3)), 'wrap')

# --- legs: thin, bandaged, with crow talons that hang under the coat ------------------------------------------
le = m.seg('LegR', 'Torso', (.75, 5.6, 0), 620, .055, atlas=1)
le.add(cap((.75, 5.6, 0), (.85, 3.2, -.25), .75, .5), 'robe').add(cap((.85, 3.2, -.25), (.9, 1.0, .15), .4, .3), 'wrap', .05)
for y in (2.8, 2.35, 1.9, 1.45): le.add(ring((.88, y, -.17 + (2.8 - y) * .2), .4 - (2.8 - y) * .06, .09, squash=1.2).rot(4, 0, 10 * (-1) ** int(y * 10), (.88, y, 0)), 'wrap', .03)
le.add(ball((.9, .85, .15), .42), 'skin', .1)
for x, z in ((-.6, -1.35), (0, -1.6), (.6, -1.35), (.0, 1.0)):
    q = lambda k, y: (.9 + x * k, y, .15 + z * k); le.add(curve([q(.1, .75), q(.5, .6), q(.85, .28)], [.27, .22, .19], 6), 'skin', .08).add(curve([q(.8, .32), q(1.1, .36), q(1.3, .06)], [.18, .13, .03], 5), 'claw', .01)
le.paint(both_masks(stripes(1.6, 'z', .3), lambda P: (P[:, 1] < 1) * 1.), 'skin2', amount=.8)
m.mirror(le, 'LegL')
for n in ('ArmR', 'ArmL', 'ForeR', 'ForeL'): m.segs[n].atlas = 1

# --- final proportions: broad chest, big head, long arms
for n in ('Torso', 'LapelR', 'LapelL', 'Brew'): xf(m.segs[n], (1.42, 1.02, 1.22), (0, 6.6, 0))
for n in ('CoatFR', 'CoatFL', 'CoatSR', 'CoatSL', 'CoatBR', 'CoatBL'): xf(m.segs[n], (1.36, 1, 1.24), (0, 0, 0))
for k in 'RL': xf(m.segs['Leg' + k], 1.15, (0, 0, 0), (.25 if k == 'R' else -.25, 0, 0))
for n in ('Head', 'Jaw', 'Lens', 'LensRing', 'Hat'): xf(m.segs[n], 1.14, (0, 11.6, -.7), (0, -.62, -.35))
SH = np.array((2.05, 10.15, .1)); mv = np.array((1.1, .1, 0)); AS = 1.22
for n in ('ArmR', 'ArmL', 'ForeR', 'ForeL'): k = 1 if n[-1] == 'R' else -1; xf(m.segs[n], AS, SH * (k, 1, 1), mv * (k, 1, 1))
for n in ('Staff', 'Lantern', 'LanternGlow'): xf(m.segs[n], 1.04, GR, (np.array(GR) - SH) * (AS - 1) + mv)

# --- motion ------------------------------------------------------------------------------------------------------
PAN = dict(CoatFR=36, CoatFL=-36, CoatSR=92, CoatSL=-92, CoatBR=153, CoatBL=-153); LB = 7.3 * 1.04; G0 = m.segs['Staff'].pivot.astype(float)
GL = tuple((np.array((-2.6, 4.2, -.2)) - SH * (-1, 1, 1)) * AS + SH * (-1, 1, 1) + mv * (-1, 1, 1))
sp = {'Hat': ((0, 3, 0), 2.6, .3, 0, 14), 'LegR': ((0, -4.5, 0), .9, .4, .55, 55), 'LegL': ((0, -4.5, 0), .8, .4, .55, 55), 'Lantern': ((0, 0, 1.9), .85, .16, 1, 150)}
for n_, a_ in PAN.items(): q_ = math.radians(a_); sp[n_] = ((2.2 * math.sin(q_), -5.5, -2.2 * math.cos(q_)), .95 + .1 * math.cos(q_ * 3), .36, .3, 70)
M = Motion(m, limbs={'@HandR': ('ArmR', 'ForeR', None, tuple(G0), (.55, 0, 1)), '@HandL': ('ArmL', 'ForeL', None, GL, (-.55, 0, 1))}, aims={'@Staff': 'Staff'}, springs=sp)
def st(x, y, z, rx=90, ry=0, spin=0):
    """Staff by its lower tip in the world; rx 90 = upright, less = leaning forward; ry turns the lean. The right hand follows."""
    d = rotm((rx, ry, 0)).astype(float) @ np.array((0, 0, -1.)); h = np.array((x, y, z)) + d * LB - G0; return {'@HandR': (*h, 0, 0, 1), '@Staff': (rx, ry, spin, 0, 0, 1)}
def hl(x, y, z, w=1): return {'@HandL': (x - GL[0], y - GL[1], z - GL[2], 0, 0, w)}
def flare(d, side=0, back=0): return {n: (d * math.cos(math.radians(a)) - back, 0, d * math.sin(math.radians(a)) + side) for n, a in PAN.items()}
I = {'Torso': (-7, 6, 1, 0, .8, 0), 'Head': (5, -8, 4), 'Jaw': (0, 0, 0), 'LapelR': (0, -14, 0), 'LapelL': (0, 14, 0), 'ArmL': (34, 0, -26), 'ForeL': (58, 0, 10), 'LegR': (-6, 0, 2), 'LegL': (4, 0, -2),
    'Lens': (0, 0, 0), 'LensRing': (0, 0, 0), 'Brew': (0, 0, 0), **flare(3), **st(4.4, 0, -3.6, 86, -30)}
M.clip('idle', 3.2, [(0, 'spline', I),
    (.9, 'spline', {'Torso': (-9, 1, 2, 0, 1.25, 0), 'Head': (6, 4, -5), 'ArmL': (40, 0, -30), 'ForeL': (72, 0, 14), 'Jaw': (-5, 0, 0), 'LapelR': (0, -19, 0), 'LapelL': (0, 18, 0)}),
    (1.7, 'spline', {'Torso': (-6, -5, -1, 0, .95, 0), 'Head': (0, 14, 10), 'ArmL': (30, 0, -22), 'ForeL': (50, 0, 6), 'Jaw': (-9, 0, 0)}),
    (2.0, 'spline', {'Head': (1, 14, 12), 'Jaw': (0, 0, 0)}), (2.5, 'spline', {'Torso': (-6, 2, -1, 0, .62, 0), 'Head': (6, 2, 6)}), (3.2, 'spline', I)], loop=True)
# glide: the staff walks along (planted 0-0.55 s, moving back at 9 studs/s), the body surges with every plant
W0 = {'Torso': (-17, -7, 2, 0, .9, 0), 'Head': (14, 8, -2), 'Jaw': (-4, 0, 0), 'ArmL': (-18, 0, -24), 'ForeL': (40, 0, 8), 'LapelR': (0, -22, 0), 'LapelL': (0, 20, 0), 'LegR': (-22, 0, 2), 'LegL': (-12, 0, -2), **flare(2, 0, 16)}
M.clip('walk', 1.4, [(0, 'spline', {**W0, **st(4.0, 0, -5.0, 100)}), (.28, 'linear', {'Torso': (-13, 4, 0, .15, 1.35, 0), 'Head': (10, -2, 2), **st(4.0, 0, -2.5, 86)}),
    (.55, 'linear', {'ArmL': (4, 0, -30), 'ForeL': (62, 0, 8), 'LegR': (-14, 0, 2), 'LegL': (-24, 0, -2), **st(4.0, 0, -.05, 72)}), (.7, 'spline', {'Torso': (-15, 12, -3, 0, 1.0, 0), 'Head': (12, -10, 3), **st(4.1, 1.3, -.6, 74)}),
    (1.05, 'spline', {'Torso': (-19, 3, -1, -.1, .7, 0), 'Head': (15, 0, 0), **st(4.2, 1.9, -3.9, 98)}), (1.4, 'spline', {**W0, **st(4.0, 0, -5.0, 100)})], loop=True, events={'step': 0.0})
M.clip('attack', .9, [(0, 'spline', I), (.3, 'out', {'Torso': (4, 38, 6, 0, 1.3, .5), 'Head': (4, -30, -8), 'ArmL': (72, 0, -88), 'ForeL': (70, 0, 0), 'Jaw': (-10, 0, 0), **st(4.0, .3, -2.6, 92)}),
    (.38, 'linear', {'Torso': (5, 41, 6, 0, 1.35, .6)}), (.5, 'in', {'Torso': (-24, -30, -8, .3, .5, -1.4), 'Head': (16, 20, 6), 'ArmL': (78, 40, 30), 'ForeL': (14, 0, 0), 'Jaw': (-26, 0, 0), 'LapelR': (0, -45, 0), 'LapelL': (0, 45, 0), **st(4.6, 0, -2.0, 84)}),
    (.62, 'out', {'Torso': (-26, -36, -9, .3, .5, -1.5), 'ArmL': (52, 52, 42), 'ForeL': (22, 0, 0)}), (.9, 'smooth', I)], events={'hit': .47})
M.clip('hit', .3, [(0, 'spline', I), (.07, 'out', {'Torso': (7, 14, 6, 0, 1.0, .7), 'Head': (20, -16, 12), 'Jaw': (-22, 0, 0), 'ArmL': (55, 0, -50), **st(4.5, .2, -3.4, 90)}), (.3, 'smooth', I)])
R1 = {'Torso': (10, 0, 0, 0, 1.6, .3), 'Head': (26, 0, 0), 'Jaw': (-34, 0, 0), 'ArmL': (62, 0, -92), 'ForeL': (52, 0, 0), 'LapelR': (0, -112, 0), 'LapelL': (0, 112, 0), 'LegR': (-10, 0, 8), 'LegL': (6, 0, -8), **flare(36)}
TR = {'Torso': (1.2, 1.5, .8, .06, .08, 0), 'Head': (2.4, 3, 2), 'Jaw': (5, 0, 0), 'ArmL': (3, 0, 3), 'LapelR': (0, 5, 0), 'LapelL': (0, 5, 0)}
M.clip('roar', 2.0, [(0, 'spline', I), (.34, 'smooth', {'Torso': (-24, 0, 0, 0, .3, .2), 'Head': (-20, 0, 0), 'ArmL': (52, 0, 14), 'ForeL': (96, 0, 0), 'LapelR': (0, 0, 0), 'LapelL': (0, 0, 0), **flare(-4), **st(3.9, 0, -3.2, 84, -10)}),
    (.42, 'linear', {'Torso': (-25, 0, 0, 0, .25, .2)}), (.55, 'back', {**R1, **st(5.6, 1.2, -1.8, 80, -60)})] + shake(.55, 1.45, R1, TR) + [(1.55, 'smooth', {**R1, **st(5.6, 1.2, -1.8, 80, -60)}), (2.0, 'smooth', I)], events={'roar': .5})
M.clip('slam', 2.2, [(0, 'spline', I), (.75, 'smooth', {'Torso': (12, -14, -4, 0, 4.0, .8), 'Head': (-8, 12, 0), 'ArmL': (150, 0, -34), 'ForeL': (40, 0, 0), 'LapelR': (0, -40, 0), 'LapelL': (0, 40, 0), 'LegR': (-40, 0, 4), 'LegL': (-20, 0, -4), **flare(-2), **st(3.4, 8.2, -2.4, 100, -10)}),
    (1.0, 'linear', {'Torso': (14, -17, -5, 0, 4.3, .9), 'Head': (-12, 14, 0), **st(3.4, 8.7, -2.2, 103, -10)}),
    (1.15, 'in', {'Torso': (-30, 8, 3, 0, .1, -1.0), 'Head': (24, -6, 0), 'Jaw': (-30, 0, 0), 'ArmL': (40, 0, -70), 'ForeL': (20, 0, 0), 'LapelR': (0, -100, 0), 'LapelL': (0, 100, 0), 'LegR': (52, 0, 10), 'LegL': (-32, 0, -10, 0, .6, 0), **flare(30), **st(2.6, 0, -5.6, 87, 0)}),
    (1.3, 'out', {'Torso': (-34, 9, 3, 0, -.1, -1.0)}), (1.6, 'smooth', {'Torso': (-31, 8, 3, 0, 0, -1.0), **flare(16), **st(2.6, 0, -5.6, 87, 0)}), (2.2, 'smooth', I)], events={'hit': 1.15})
CH = {'Torso': (-52, 0, 0, 0, 1.7, -1.5), 'Head': (44, 0, 0), 'Jaw': (-30, 0, 0), 'ArmL': (-20, 0, -52), 'ForeL': (24, 0, 0), 'LegR': (-24, 0, 4), 'LegL': (-10, 0, -4), 'LapelR': (0, -60, 0), 'LapelL': (0, 60, 0), **flare(6, 0, 8), '@HandR': (.4, 3.2, -4.4, 0, 0, 1), '@Staff': (14, 6, 0, 0, 0, 1)}
M.clip('charge', 2.0, [(0, 'spline', I), (.7, 'smooth', {'Torso': (14, -34, -4, 0, 1.0, 2.2), 'Head': (-12, 34, 4), 'ArmL': (74, 0, -6), 'ForeL': (52, 0, 0), 'LapelR': (0, 0, 0), 'LapelL': (0, 0, 0), '@HandR': (1.6, 4.2, 2.6, 0, 0, 1), '@Staff': (22, 0, 0, 0, 0, 1)}),
    (1.0, 'linear', {'Torso': (17, -40, -5, 0, .7, 2.6), 'Head': (-14, 40, 4), '@HandR': (1.7, 4.0, 3.1, 0, 0, 1)}), (1.15, 'in', CH)] + shake(1.15, 2.0, CH, {'Torso': (1, 1.5, 2, .05, .1, 0), 'Head': (1.5, 2, 1), 'ArmL': (4, 0, 4)}, .1, fade=1), events={'hit': 1.0}, free=(False, True))
RN = {'Torso': (12, 10, 2, 0, 3.0, 0), 'Head': (28, -4, 0), 'Jaw': (-26, 0, 0), 'ArmL': (158, 0, -38), 'ForeL': (16, 0, 0), 'LapelR': (0, -80, 0), 'LapelL': (0, 80, 0), **flare(20)}
M.clip('rain', 2.2, [(0, 'spline', I), (.6, 'smooth', {'Torso': (-22, -10, 0, 0, .4, 0), 'Head': (-8, 6, 0), 'ArmL': (46, 0, 10), 'ForeL': (84, 0, 0), 'LapelR': (0, 0, 0), 'LapelL': (0, 0, 0), **flare(0), **st(3.8, 0, -4.0, 86)}), (.8, 'linear', {'Torso': (-24, -12, 0, 0, -.05, 0)}),
    (1.15, 'back', {**RN, **st(3.6, 7.4, -2.6, 88)})] + shake(1.15, 1.6, RN, {'Torso': (.8, 1, .5, 0, .08, 0), 'Head': (1.5, 2, 1), 'ArmL': (3, 0, 3)}) + [(1.6, 'linear', st(3.6, 7.6, -2.6, 88)), (2.2, 'smooth', I)], events={'hit': 1.1})
SU = {'Torso': (6, 14, 3, 0, 1.5, .2), 'Head': (4, -14, -6), 'Jaw': (-16, 0, 0), 'ArmL': (104, 0, -34), 'ForeL': (42, 0, 0), 'LapelR': (0, -70, 0), 'LapelL': (0, 70, 0), **flare(16)}
M.clip('summon', 2.2, [(0, 'spline', I), (.65, 'smooth', {'Torso': (-38, 12, 2, 0, .2, 0), 'Head': (14, -8, 0), 'ArmL': (30, 0, -20), 'ForeL': (6, 0, 0), 'LegR': (34, 0, 4), 'LegL': (-14, 0, -4), **st(4.4, 0, -3.8, 82, -20)}), (.9, 'linear', {'Torso': (-40, 14, 2, 0, .1, 0), 'ArmL': (34, 0, -10)}),
    (1.25, 'back', {**SU, **st(4.8, 1.6, -3.0, 88, -30)})] + shake(1.25, 1.75, SU, {'Torso': (.6, 1, .5), 'Head': (1, 2, 1), 'ArmL': (3, 0, 3), 'ForeL': (4, 0, 4)}) + [(1.75, 'smooth', st(4.8, 1.6, -3.0, 88, -30)), (2.2, 'smooth', I)], events={'hit': 1.2})
M.clip('spawn', .9, [(0, 'hold', {**I, 'Torso': (-10, -50, 0, 0, -20, 0), 'Head': (-30, 0, 0), 'ArmL': (50, 0, 14), 'ForeL': (90, 0, 0), **st(3.6, -21, -3.0, 86, -20)}), (.62, 'out', {'Torso': (6, 10, 2, 0, 2.2, 0), 'Head': (16, -8, 0), 'Jaw': (-24, 0, 0), 'ArmL': (60, 0, -70), 'ForeL': (40, 0, 0), **flare(10), **st(4.4, 1.5, -3.4, 88, -30)}), (.9, 'smooth', I)], events={'burst': .12}, free=(True, False))
D1 = {'Torso': (10, 6, 6, 0, 1.4, .6), 'Head': (30, -6, 14), 'Jaw': (-34, 0, 0), 'ArmL': (96, 0, -60), 'ForeL': (70, 0, 0), 'LapelR': (0, -110, 0), 'LapelL': (0, 110, 0)}
M.clip('death', 2.9, [(0, 'spline', I), (.22, 'out', {**D1, **st(4.8, .4, -2.8, 92, -20)})] + shake(.22, .95, D1, {'Torso': (2, 4, 2, .1, .1, 0), 'Head': (4, 6, 4), 'ArmL': (6, 0, 6)}, .07, fade=1) +
    [(.95, 'linear', st(4.8, .3, -2.8, 88, -20)), (1.35, 'in', {'Torso': (-8, 4, -4, 0, -4.0, 0), 'Head': (-14, 6, -10), 'ArmL': (40, 0, -40), 'ForeL': (50, 0, 0), 'LegR': (78, 0, 14), 'LegL': (70, 0, -14), **flare(34), **st(4.6, 0, -3.0, 82, -20)}),
     (1.6, 'out', {'Torso': (-4, 6, -5, 0, -3.8, 0), 'Head': (6, 4, 8), **st(4.6, 0, -3.0, 82, -20)}), (2.0, 'in', {'Torso': (-76, 10, -6, 0, -4.6, -2.2), 'Head': (22, 30, 10), 'Jaw': (-20, 0, 0), 'ArmL': (84, 0, -50), 'ForeL': (20, 0, 0), **flare(20), **st(4.6, .3, -3.4, 8, -34)}),
     (2.12, 'out', {'Torso': (-72, 10, -6, 0, -4.35, -2.2)}), (2.25, 'in', {'Torso': (-76, 10, -6, 0, -4.7, -2.2)}), (2.45, 'linear', {'Torso': (-76, 10, -6, 0, -4.7, -2.2), **st(4.6, .3, -3.4, 8, -34)}), (2.9, 'in', {'Torso': (-76, 10, -6, 0, -20, -2.2), **st(4.6, -14, -3.4, 8, -34)})], events={'fall': 2.0}, free=(False, True))
# intro: 0.8 rise from the pool, 2.6 lenses ignite, 3.2 coat torn open, 5.0 the staff strikes
off = {'Lens': (0, 0, 0, 0, 0, .75), 'LensRing': (0, 0, 0, 0, 0, .75)}; on = {'Lens': (0, 0, 0), 'LensRing': (0, 0, 0)}
BOW = {'Head': (-44, 0, 0), 'Hat': (-10, 0, 0), 'ArmL': (58, 0, 26), 'ForeL': (88, 0, 30), 'LapelR': (0, 0, 0), 'LapelL': (0, 0, 0), 'Jaw': (0, 0, 0)}
X = {'Torso': (14, 0, 0, 0, 2.6, .3), 'Head': (30, 0, 0), 'Hat': (0, 0, 0), 'Jaw': (-38, 0, 0), 'ArmL': (74, 0, -100), 'ForeL': (40, 0, 0), 'LapelR': (0, -122, 0), 'LapelL': (0, 122, 0), 'LegR': (-12, 0, 10), 'LegL': (4, 0, -10), **flare(46)}
HERO = {'Torso': (-3, 16, 2, 0, 1.1, 0), 'Head': (0, -18, 8), 'Jaw': (0, 0, 0), 'ArmL': (70, 0, -48), 'ForeL': (64, 0, 14), 'LapelR': (0, -34, 0), 'LapelL': (0, 34, 0), 'LegR': (-6, 0, 2), 'LegL': (4, 0, -2), **flare(8)}
M.clip('intro', 7.0, [(0, 'hold', {**I, **BOW, **off, 'Torso': (-14, 70, 0, 0, -22, 0), **flare(-3), **st(2.6, -22, -3.2, 88)}), (.8, 'linear', {'Torso': (-14, 60, 0, 0, -20, 0), **st(2.6, -20.4, -3.2, 88)}),
    (1.3, 'spline', {'Torso': (-14, 36, 0, 0, -12, 0), **st(2.6, -12, -3.2, 88)}), (1.9, 'spline', {'Torso': (-14, 12, 0, 0, -3.6, 0), **st(2.6, -4.2, -3.2, 88)}),
    (2.45, 'spline', {**BOW, **off, 'Torso': (-15, 0, 0, 0, 1.3, 0), **flare(0), **st(2.6, 0, -3.2, 87)}), (2.62, 'back', on),
    (2.9, 'smooth', {'Torso': (-32, 0, 0, 0, .1, .5), 'Head': (12, 0, 10), 'Hat': (-4, 0, 0), 'ArmL': (34, 0, 14), 'ForeL': (72, 0, 24), 'LegR': (14, 0, 0), 'LegL': (14, 0, 0), **flare(-8), **st(3.0, 0, -3.6, 80)}),
    (3.2, 'hold', {'Torso': (-32, 0, 0, 0, .1, .5), 'Head': (12, 0, 10), 'ArmL': (34, 0, 14), 'ForeL': (72, 0, 24), **flare(-8), **st(3.0, 0, -3.6, 80)}),
    (3.34, 'back', {**X, **st(6.4, 2.4, -1.4, 82, -70)})] + shake(3.34, 4.2, X, {**TR, 'ArmL': (4, 0, 5)}, fade=.6) + [(4.2, 'smooth', {**flare(34), **st(6.4, 2.4, -1.4, 82, -70)}),
    (4.68, 'smooth', {'Torso': (16, -26, -5, 0, 4.4, 1.0), 'Head': (-12, 24, 0), 'Jaw': (-8, 0, 0), 'ArmL': (120, 0, -52), 'ForeL': (50, 0, 0), 'LapelR': (0, -60, 0), 'LapelL': (0, 60, 0), 'LegR': (-36, 0, 4), 'LegL': (-18, 0, -4), **flare(0), **st(3.4, 9.0, -2.0, 104, -10)}),
    (4.86, 'linear', {'Torso': (18, -29, -6, 0, 4.7, 1.1), 'Head': (-15, 27, 0), **st(3.4, 9.5, -1.8, 107, -10)}),
    (5.0, 'in', {'Torso': (-28, 10, 3, 0, .1, -1.0), 'Head': (24, -8, 0), 'Jaw': (-34, 0, 0), 'ArmL': (30, 0, -82), 'ForeL': (18, 0, 0), 'LapelR': (0, -110, 0), 'LapelL': (0, 110, 0), 'LegR': (50, 0, 10), 'LegL': (-30, 0, -10, 0, .5, 0), **flare(44), **st(2.8, 0, -5.4, 87)}),
    (5.15, 'out', {'Torso': (-31, 11, 3, 0, -.05, -1.0)}), (5.8, 'smooth', {'Torso': (-27, 10, 3, 0, .1, -1.0), 'Jaw': (-10, 0, 0), 'LapelR': (0, -80, 0), 'LapelL': (0, 80, 0), **flare(18), **st(2.8, 0, -5.4, 87)}),
    (6.4, 'smooth', {**HERO, **st(4.6, 0, -3.8, 85, -24)}), (6.7, 'linear', {'Torso': (-3, 17, 2, 0, 1.2, 0), 'Head': (1, -19, 9), **st(4.6, 0, -3.8, 85, -24)}), (7.0, 'smooth', {**I, 'Hat': (0, 0, 0)})],
    events={'rise': .8, 'burst': 3.2, 'roar': 3.35, 'whoosh': 4.86, 'signature': 5.0}, free=(True, False))

if __name__ == '__main__':
    PREVIEW = m.pose('idle', 0); a = sys.argv[1] if len(sys.argv) > 1 else 'draft'
    if a == 'anim': load(m)
    else:
        build(m, a == 'draft'); print(sheet(m, pose=PREVIEW, zoom=.85, center=(0, 8.6, 0)))
        look(m, 'Plague_face', [dict(pose=PREVIEW, yaw=20, pitch=-4, zoom=3, center=(0, 12.8, -1.5)), dict(pose=m.pose('roar', .8), yaw=10, pitch=1, zoom=1.0), dict(pose=PREVIEW, yaw=-50, pitch=0, zoom=2.4, center=(0, 11, -1)), dict(pose=PREVIEW, yaw=150, pitch=5, zoom=2, center=(0, 10, 0))])
    if 'clips' in sys.argv:
        audit(m); kw = dict(zoom=.68, center=(0, 8.2, 0)); montage(m, ['walk', 'attack', 'slam', 'charge'], path=os.path.join(PREV, 'Plague_clips1.png'), **kw); montage(m, ['rain', 'summon', 'spawn', 'death'], path=os.path.join(PREV, 'Plague_clips2.png'), **kw)
        grid(m, 'intro', [.8, 1.4, 2.0, 2.45, 2.95, 3.2, 3.27, 3.35, 4.2, 4.86, 5.0, 5.8, 6.5, 7.0], 7, 12, (280, 330), zoom=.72, center=(0, 8.6, 0))
