from firekit import *
from sdf import _len

m = Monster('Burned', 5.5, dict(skin='#66494a', skin2='#2c1f27', skin3='#b57a62', lava='#ff7a1c', lava2='#c93a10', fire='#ffd84a', red='#b52a24', red2='#74161a', brass='#e8a83c', iron='#5d5560',
    cloth='#7d1f26', cloth2='#4d1219', bone='#f3e3c0', mouth='#2a0d0c', plume='#8a3fd1', plume2='#5f259c', leather='#5b3a2a', boot='#3f3238'))

# --- torso: charred body, cuirass smashed open on the left with the fire showing through
t = m.seg('Torso', None, (0, 1.75, 0), 600)
t.add(egg((0, 1.95, .03), (.60, .42, .44)), 'cloth')
t.add(cap((0, 2.2, .02), (0, 3.0, -.1), .47, .60).meet(half((0, 0, 1), .48), .2), 'skin', .12)
t.add(cap((-.55, 3.05, -.06), (.55, 3.05, -.06), .34), 'skin', .3)
t.add(cap((0, 3.2, -.16), (0, 3.5, -.3), .27, .25), 'skin', .06)
plate = cap((0, 2.34, .02), (0, 2.98, -.1), .62, .74).meet(half((0, 0, 1), .60), .1).meet(half((0, -1, 0), -2.14), .03).meet(half((0, 1, 0), 3.34), .05)
gone = prism([(-.14, 3.9), (-.20, 3.12), (.02, 3.0), (-.10, 2.78), (.10, 2.62), (-.12, 2.44), (.0, 2.28), (-.18, 2.0), (-1.3, 1.9), (-1.3, 2.5), (-1.02, 2.62), (-1.3, 2.75), (-1.3, 3.9)], -1.4, .1, .01)
plate = plate.cut(gone, .02).cut(egg((0, 3.42, -.22), (.42, .3, .42)), .03)
t.add(plate, 'red', .02)
rib = lambda y, r=.045: ring((0, y, -.02), .66, r, squash=1.2).meet(half((-1, 0, 0), -.1))
em = prism([(.34, 3.12), (.46, 2.86), (.60, 2.92), (.52, 2.58), (.34, 2.42), (.16, 2.58), (.10, 2.90), (.24, 2.82)], -.9, -.3, .01)      # flame crest
t.add(em.meet(plate.grow(.045)), 'brass', .005)
t.add(em.scale(.45).move(.187, 1.46, -.45).meet(plate.grow(.07)), 'red2', .005)
t.add(ring((0, 2.1, .02), .56, .10, squash=1.15), 'leather', .02).add(box((.05, 2.1, -.56), (.34, .28, .12), .04), 'brass', .01)
t.add(ball((.05, 2.1, -.62), .08), 'red2', .01)
# hip plates, one missing; torn banner between the legs
for a in (38, 78, 118, 162, 205, 290, 330):
    t.add(box((0, 1.84, -.60), (.36, .46, .09), .035).rot(14, 0, 0, (0, 2.05, -.56)).rot(0, a, 0), 'red' if a not in (118, 290) else 'iron', .01)
t.add(prism([(-.22, 2.05), (.22, 2.05), (.24, 1.36), (.12, 1.48), (.03, 1.22), (-.08, 1.44), (-.2, 1.3)], -.66, -.58, .02).rot(6, 0, 0, (0, 2.0, -.6)), 'cloth', .01)
t.cut(egg((-.36, 2.70, -.60), (.28, .32, .30)), 'mouth', .03)
for i in range(3): t.add(curve([(-.66, 2.92 - i * .19, -.22), (-.46, 2.90 - i * .2, -.55), (-.10, 2.80 - i * .18, -.70)], .05, 6), 'bone', .02)
bare = masks(grad('y', 2.2, 2.3), off(plate.grow(.03), em.meet(plate.grow(.05)), ring((0, 2.1, .02), .56, .12), egg((0, 1.95, .03), (.61, .43, .45))))
char = lambda q, sd, *w: q.paint(masks(lambda P: clamp(noise(1.5, 2, sd)(P) * 3 + .1, 0, 1), *w), 'skin2', amount=.75)
char(t, 2, bare); lava(t, 1.7, .10, 4, bare)
t.paint(both_masks(noise(2.2, 2, 4), grad('y', 2.7, 1.5)), 'cloth2', amount=.7); t.paint(noise(2.6, 2, 8), 'red2', amount=.35)

# --- head: gaunt burnt skull face, half a helmet with a purple crest
h = m.seg('Head', 'Torso', (0, 3.45, -.25), 770)
h.add(egg((0, 4.45, -.33), (.74, .74, .74)), 'skin')
h.add(box((0, 3.98, -.52), (.98, .56, .86), .24).rot(-4, 0, -4, (0, 4, -.5)), 'skin', .28)
h.add(cap((-.42, 4.66, -.94), (.1, 4.60, -1.0), .15), 'skin', .12)
h.add(egg((0, 4.18, -.92), (.55, .12, .22)), 'skin', .12)                                  # cheekbones
for s, r in ((-1, .27), (1, .24)): h.cut(ball((.35 * s, 4.42, -1.06), r), 'mouth', .06)
h.cut(egg((.05, 4.22, -1.2), (.07, .12, .16)).join(egg((-.06, 4.22, -1.2), (.06, .12, .16)), .02), 'mouth')
h.cut(box((-.02, 3.93, -1.0), (.80, .30, .5), .1).rot(0, 0, -5, (0, 3.95, -1)), 'mouth', .04)
for x, y, s in ((-.32, 4.04, 1), (-.13, 4.03, 1.15), (.07, 4.02, 1.05), (.27, 4.02, 1.1), (-.26, 3.80, 1), (-.05, 3.80, 1.1), (.2, 3.81, .95)):
    h.add(box((x, y, -.93), (.165 * s, .2 * s, .14), .04).rot(0, 0, x * -20, (x, y, -.9)), 'bone', .01)
h.add(egg((-.76, 4.42, -.3), (.08, .22, .14)), 'skin', .06)
helm = egg((0, 4.50, -.30), (.88, .86, .88)).meet(half((0, -1, 0), -4.10), .04)
side = prism([(-.06, 5.6), (.0, 5.2), (-.16, 5.02), (.02, 4.84), (-.08, 4.62), (1.3, 4.62), (1.3, 5.6)], -2, 2, .01)
back = prism([(.55, 4.0), (.62, 4.7), (1.3, 4.7), (1.3, 4.0)], -2, 2, .01).join(prism([(-.22, 4.0), (.15, 4.75), (1.3, 4.75), (1.3, 4.0)], -.2, 2, .01), 0)
helm = helm.meet(side.join(back, 0), .02).cut(egg((0, 4.45, -.33), (.72, .72, .72)), .01)
h.add(helm, 'red', .015)
brim = curve([(-.10, 4.76, -1.12), (.3, 4.72, -1.15), (.68, 4.62, -.86), (.86, 4.56, -.4)], [.08, .1, .1, .07], 7)
h.add(brim, 'brass', .01)
guard = prism([(-.98, 4.62), (-.52, 4.62), (-.5, 3.98), (-.72, 3.72), (-1.0, 3.98)], .68, .84, .03, 'zy').rot(0, 10, 0, (.76, 4.2, -.7)); h.add(guard, 'red', .02)
horn = curve([(.74, 4.8, -.35), (1.08, 4.86, -.38), (1.24, 5.12, -.45), (1.20, 5.36, -.5)], [.17, .14, .09, .02], 8); h.add(horn, 'bone', .02).add(ring((0, 0, 0), .17, .05, 'x').move(.84, 4.8, -.35), 'brass', .01)
crest = [curve([(.12, 5.24 - .12 * abs(i - 1), -.75 + i * .27), (.13, 5.5 - .1 * abs(i - 1), -.62 + i * .3), (.12, 5.47 - .2 * abs(i - 1) - .05 * i, -.36 + i * .34)], [.13, .14, .03], 5) for i in range(4)]
for i, c in enumerate(crest): h.add(c, 'plume' if i % 2 == 0 else 'plume2', .03)
hot = off(helm.grow(.03), guard, brim, horn, *crest, *[box((0, 3.92, -.9), (.8, .44, .3), .05)])
face = lambda P: clamp((_len((P - v3((0, 4.2, -1.0))) / v3((.62, .56, .5))) - 1) * 5, 0, 1)
char(h, 5, hot, face); lava(h, 1.45, .085, 6, masks(hot, face))
h.paint(lambda P: (1 - face(P)) * off(guard, brim, box((0, 3.92, -1.0), (.86, .46, .5), .05))(P) * clamp(1 - np.abs(P[:, 1] - 4.42) * 0, 0, 1), 'skin3', amount=.55)
h.paint(both_masks(noise(3, 2, 2), off(brim, horn, *crest)), 'skin2', amount=.2)

e = m.seg('Eyes', 'Head', (0, 4.42, -1.0), 110, glow='#ffc02e')
lid = lambda s: half((.55 * -s, 1, 0), (4.45 - .55 * .34) / 1.141)                              # angry slant
for s, r in ((-1, .20), (1, .17)): e.add(ball((.34 * s, 4.40, -.95), r).meet(lid(s), .02), 'fire')

# --- arms: right with shoulder plates and gauntlet, left burnt bare with a broken shackle
def hand(f, col, tip):
    f.add(egg((.98, 1.4, -.14), (.2, .25, .27)), col, .12)
    for z in (-.34, -.17, 0.):
        f.add(curve([(.99, 1.3, z - .02), (1.03, 1.1, z - .05), (.95, .92, z - .07)], [.095, .09, .075], 5), col, .05)
        f.add(cone((.95, .95, z - .07), (.88, .76, z - .1), .07, .015, .01), tip, .01)
    f.add(curve([(.9, 1.45, -.32), (.80, 1.28, -.42), (.78, 1.12, -.42)], [.1, .09, .07], 5), col, .05)
def arm(n):
    a = m.seg('Arm' + n, 'Torso', (.74, 3.05, -.06), 200); f = m.seg('Fore' + n, 'Arm' + n, (.96, 2.22, -.04), 335)
    a.add(ball((.78, 3.04, -.06), .29), 'skin').add(cap((.84, 3.0, -.06), (.96, 2.2, -.04), .24, .19), 'skin', .1)
    f.add(cap((.96, 2.22, -.04), (.98, 1.62, -.1), .19, .2), 'skin'); return a, f
aR, fR = arm('R')
p1 = egg((.86, 3.10, -.06), (.46, .40, .50)).meet(half((.35, -1, 0), -2.72), .03); p2 = egg((.90, 2.84, -.06), (.40, .36, .43)).meet(half((.35, -1, 0), -2.42), .03)
aR.add(p2, 'iron', .01).add(p1, 'red', .01).add(cone((.95, 3.38, -.06), (1.18, 3.80, -.06), .13, .02), 'bone', .03)
aR.add(ring((0, 0, 0), .43, .045).rot(0, 0, -19).move(.90, 2.98, -.06).meet(p1.grow(.08)), 'brass', .01)
g = cone((.955, 2.16, -.05), (.99, 1.56, -.1), .27, .235, .04); hand(fR, 'iron', 'bone'); fR.add(g, 'red', .01).add(ring((.956, 2.12, -.05), .25, .055), 'brass', .01).add(ring((.99, 1.62, -.1), .22, .05), 'brass', .01)
char(aR, 1, off(p1, p2, ball((1.06, 3.6, -.06), .3))); lava(aR, 1.9, .11, 4, off(p1, p2, ball((1.06, 3.6, -.06), .3))); 
aL, fL = arm('L'); hand(fL, 'skin', 'bone')
for y in (1.80, 1.66): fL.add(ring((.98, y, -.09), .205, .06, squash=1.3), 'iron', .01)
fL.add(ring((1.2, 1.6, -.09), .10, .035, 'z'), 'iron', .01).add(ring((1.25, 1.44, -.09), .10, .035, 'x'), 'iron', .01)
char(aL, 3); lava(aL, 1.9, .11, 2); char(fL, 7); lava(fL, 1.9, .11, 8, off(ring((.98, 1.73, -.09), .205, .15)))
for q, n, par in ((aL, 'ArmL', 'Torso'), (fL, 'ForeL', 'ArmL')): m.mirror(q, n, par)

# --- legs: greave and boot right, burnt and barefoot left
def leg(name, sx, bare):
    l = m.seg(name, 'Torso', (.32 * sx, 1.8, .03), 300); s = lambda x, y, z: (x * sx, y, z)
    l.add(cap(s(.32, 1.72, .03), s(.36, .8, .02), .30, .25), 'cloth'); 
    l.cut(around(prism([(-.12, .3), (.12, .3), (0, 1.0 if bare else .9)], -.6, 0, .01), 7).move(*s(.355, 0, .02)), 'cloth2', .01)
    l.add(cap(s(.35, 1.1, .02), s(.36, .3, .04), .17), 'skin', .02)
    if bare:
        l.add(egg(s(.36, .17, -.14), (.24, .17, .42)), 'skin', .12)
        for i, x in enumerate((.2, .33, .45, .55)): l.add(ball(s(x, .11, -.52 + .03 * i), .1 - .008 * i), 'skin', .04)
        char(l, 6, grad('y', .85, .75)); lava(l, 1.7, .10, 5, grad('y', .85, .75))
    else:
        l.add(box(s(.36, .2, -.12), (.48, .36, .84), .16), 'boot', .06).add(box(s(.36, .06, -.13), (.54, .12, .92), .05), 'iron', .01)
        l.add(cone(s(.36, .34, .0), s(.36, .98, .0), .235, .29, .04).meet(half((0, 0, 1), .14), .03), 'red', .01).add(egg(s(.36, 1.02, -.17), (.22, .20, .19)), 'brass', .01)
        l.add(box(s(.36, .28, -.46), (.4, .12, .22), .05), 'red', .01)
    l.paint(both_masks(noise(2, 2, 7), grad('y', 1.6, .8)), 'cloth2', amount=.6)
leg('LegR', 1, False); leg('LegL', -1, True)

# --- lava in the open chest and one big crack over the bare half of the skull
g = m.seg('Lava', 'Torso', (0, 2.6, -.5), 130, glow='#ff6a1a')
g.add(egg((-.36, 2.70, -.33), (.26, .29, .17)), 'lava')
fissure(t, g, [(-.16, 3.18, -.5), (-.36, 3.05, -.5), (-.3, 2.9, -.6)], [.02, .04, .05]); fissure(t, g, [(-.36, 3.05, -.5), (-.58, 3.14, -.4), (-.7, 3.3, -.2)], [.04, .035, .015])

# --- clips -----------------------------------------------------------------------------------
P = lambda torso, r=(0, 0), l=(0, 0), **k: {'Torso': torso, 'LegR': plant(m, torso, 'LegR', *r, x=.04, heel=.32, toe=-.55), 'LegL': plant(m, torso, 'LegL', *l, x=-.04, heel=.28, toe=-.58), **k}
A = dict(ArmR=(58, 0, 8), ArmL=(80, 0, -10), ForeR=(34, 0, 0), ForeL=(12, 0, 0)); I = P((-6, 0, 2, 0, -.03, 0), (.12, 0), (-.12, 0), Head=(4, 6, -5), **A)
m.clip('idle', 2.6, [(0, 'spline', I), (.8, 'spline', P((-10, 4, -2, .02, -.07, 0), (.12, 0), (-.12, 0), Head=(10, -4, 5), ArmR=(50, 0, 12), ArmL=(87, 0, -6), ForeR=(42, 0, 0), ForeL=(8, 0, 0))),
    (1.3, 'spline', dict(Head=(2, -12, 9))), (1.45, 'spline', dict(Head=(6, -8, 0))), (1.8, 'spline', P((-5, -4, 3, -.02, -.03, 0), (.12, 0), (-.12, 0), Head=(-3, -10, 8), ArmR=(62, 0, 6), ForeL=(20, 0, 0))), (2.6, 'spline', I)], loop=True)
# march of a dead soldier: stiff knee-high right leg with a stamp, left leg drags after it
D, S, N = .64, 1.22, 12; keys = []
for i in range(N + 1):
    u = i / N; c, s, c2, s2 = math.cos(2 * math.pi * u), math.sin(2 * math.pi * u), math.cos(4 * math.pi * u), math.sin(4 * math.pi * u)
    to = (-11 - 3 * c2, 11 * c, 5 * s + 1.5, .07 * s, -.17 - .13 * math.cos(4 * math.pi * (u - .03)), 0); a, b = stride(u, S, .36, .45), stride(u + .5, S, .15, .47)
    keys.append((D * u, 'spline', P(to, a, b, Head=(9 + 4 * s2, -8 * c, -6 * s - 3), ArmR=(28 - 34 * math.cos(2 * math.pi * (u - .04)), 0, 9 + 3 * s), ForeR=(46 - 14 * math.cos(2 * math.pi * (u - .12)), 0, 0),
        ArmL=(82 + 9 * math.cos(2 * math.pi * (u - .1)), 0, -7 - 4 * s), ForeL=(12 + 9 * math.sin(4 * math.pi * (u - .1)), 0, 0))))
m.clip('walk', D, keys, loop=True, events={'step': .02, 'step2': .33})
m.clip('attack', .85, [(0, 'spline', I),
    (.30, 'out', P((8, -24, -5, 0, -.04, .16), (-.35, 0), (.35, 0), Head=(4, 20, 6), ArmR=(150, 0, 30), ForeR=(62, 0, 0), ArmL=(60, 0, -14), ForeL=(40, 0, 0))),
    (.37, 'linear', P((10, -27, -5, 0, -.05, .18), (-.35, 0), (.35, 0), ArmR=(156, 0, 32))),
    (.46, 'in', P((-30, 26, 6, 0, -.20, -.36), (1.0, 0), (-.05, 0), Head=(20, -18, 0), ArmR=(92, 0, -26), ForeR=(6, 0, 0), ArmL=(20, 0, -34), ForeL=(46, 0, 0))),
    (.57, 'out', P((-33, 32, 7, 0, -.22, -.38), (1.0, 0), (-.05, 0), Head=(24, -24, 0), ArmR=(66, 0, -34), ArmL=(10, 0, -40))),
    (.70, 'smooth', P((-16, 10, 3, 0, -.08, -.14), (.5, .12), (-.1, 0))), (.85, 'smooth', I)], events={'hit': .45})
m.clip('hit', .3, [(0, 'spline', I), (.07, 'out', P((15, -14, -5, 0, -.04, .16), (.1, 0), (-.25, 0), Head=(24, 14, -10), ArmR=(36, 0, 30), ArmL=(56, 0, -26))), (.3, 'smooth', I)])
m.clip('death', 1.3, [(0, 'spline', I),
    (.09, 'out', P((14, -12, -5, 0, .02, .12), (.1, 0), (-.2, 0), Head=(28, 12, -8), ArmR=(90, 0, 40), ArmL=(110, 0, -34))),
    (.34, 'in', {'Torso': (-6, -8, 4, 0, -1.22, -.1), 'LegR': (-82, 0, 6, 0, .1, .1), 'LegL': (-88, 0, -8, 0, .08, .1), 'Head': (-24, 6, 10), 'ArmR': (30, 0, 14), 'ArmL': (24, 0, -18), 'ForeR': (10, 0, 0)}),
    (.46, 'out', {'Torso': (4, -6, 3, 0, -1.14, -.1), 'LegR': (-92, 0, 6, 0, .1, .1), 'LegL': (-98, 0, -8, 0, .08, .1), 'Head': (14, 0, -10)}),
    (.72, 'in', {'Torso': (-86, 10, 4, 0, -1.02, -.75), 'LegR': (-2, 0, 8, 0, .05, 0), 'LegL': (-6, 0, -12, 0, .05, 0), 'Head': (22, 30, 0), 'ArmR': (160, 0, 30), 'ArmL': (30, 0, -50), 'ForeR': (20, 0, 0)}),
    (.80, 'out', {'Torso': (-83, 10, 4, 0, -.93, -.8), 'LegR': (6, 0, 8, 0, .05, 0)}), (.88, 'in', {'Torso': (-86, 10, 4, 0, -1.02, -.8), 'LegR': (-2, 0, 8, 0, .05, 0)}),
    (.98, 'linear', {'Torso': (-86, 10, 4, 0, -1.02, -.8)}), (1.3, 'in', {'Torso': (-86, 10, 4, 0, -2.9, -.8)})], events={'fall': .72})
m.clip('spawn', .9, [(0, 'hold', {**P((-20, 30, 0, 0, -5.9, 0)), 'LegR': (4, 0, 0, 0, 0, 0), 'LegL': (-4, 0, 0, 0, 0, 0), 'Head': (-30, 0, 0), 'ArmR': (172, 0, 6), 'ArmL': (150, 0, -10), 'ForeR': (10, 0, 0), 'ForeL': (10, 0, 0)}),
    (.32, 'out', {'Torso': (-6, -14, -6, 0, -2.6, 0), 'Head': (12, -10, -12), 'ArmR': (176, 0, 14), 'ArmL': (110, 0, -26), 'LegR': (0, 0, 0, 0, 0, 0), 'LegL': (0, 0, 0, 0, 0, 0)}),
    (.62, 'out', {**P((8, 6, 4, 0, .30, 0), (.3, .22), (-.2, .1)), 'Head': (18, 8, 8), 'ArmR': (96, 0, 26), 'ArmL': (120, 0, -16)}),
    (.74, 'in', P((-14, 2, 0, 0, -.16, 0), (.12, 0), (-.12, 0), Head=(-6, 0, 0), ArmR=(48, 0, 14), ArmL=(70, 0, -16))), (.9, 'smooth', I)], events={'burst': .2})

if __name__ == '__main__': run(m)
