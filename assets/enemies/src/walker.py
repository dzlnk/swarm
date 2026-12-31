from kit import *

m = Monster('Walker', 5.5, dict(skin='#7fb55a', skin2='#5f9447', wound='#8e2f3a', shirt='#e08a3c', shirt2='#b9642a', pants='#3f5f96', pants2='#2f4774',
    shoe='#4a3a34', sole='#d9d2c0', bone='#f1e8cf', mouth='#3a1420', gum='#a8434f', hair='#3b2f2a', eye='#f7f4d8', nail='#c9c08a', belt='#4b3327', metal='#c9c9cc'))

# --- torso: hunched, torn shirt, ribs showing on the left side
t = m.seg('Torso', None, (0, 1.75, 0), 520)
t.add(egg((0, 1.95, .03), (.62, .42, .44)), 'pants')
t.add(cap((0, 2.2, .02), (0, 3.0, -.1), .56, .66).meet(half((0, 0, 1), .52), .2), 'shirt', .15)
t.add(cap((-.5, 3.05, -.06), (.5, 3.05, -.06), .4), 'shirt', .3)
t.add(cap((0, 3.2, -.16), (0, 3.5, -.3), .3, .27), 'skin', .06)
# jagged shirt hem over the trousers
hem = around(prism([(-.17, 2.4), (.17, 2.4), (.03, 1.86)], -.75, -.3, .02), 11, start=9).meet(egg((0, 2.1, .03), (.70, .6, .55)))
t.add(hem, 'shirt', .02)
t.add(ring((0, 2.0, .03), .55, .09, squash=1.1).scale(1), 'belt', .02)
t.add(box((0, 2.0, -.53), (.26, .2, .1), .03), 'metal', .01)
hole = egg((-.36, 2.72, -.52), (.27, .33, .34)).displace(noise(5, 1), .05)
t.cut(hole, 'wound', .03)
for i in range(3):
    t.add(curve([(-.68, 2.88 - i * .16, -.26), (-.42, 2.86 - i * .17, -.53), (-.12, 2.78 - i * .15, -.60)], .05, 6), 'bone', .02)
t.paint(stripes(1.55, 'y', .5), 'shirt2', amount=0)          # keep plain shirt; dirt below
t.paint(both_masks(noise(1.6, 2, 4), grad('y', 2.9, 2.0)), 'shirt2', amount=.8)
t.paint(cap((.2, 3.0, -.8), (.45, 2.5, -.8), .05).grow(.03), 'shirt2')

# --- head: big, heavy brow, crooked jaw with chunky teeth
h = m.seg('Head', 'Torso', (0, 3.45, -.25), 760)
h.add(egg((0, 4.52, -.35), (.80, .78, .76)), 'skin')
h.add(box((0, 4.0, -.5), (1.12, .62, .92), .26).rot(-4, 0, 5, (0, 4, -.5)), 'skin', .3)
h.add(cap((-.42, 4.68, -.98), (.42, 4.68, -.98), .17), 'skin', .16)                       # brow
h.add(egg((0, 4.36, -1.1), (.13, .12, .12)), 'skin', .08); h.cut(egg((0, 4.33, -1.24), (.09, .07, .1)), 'mouth')
for s, r in ((-1, .27), (1, .22)):                                                          # uneven sockets
    h.cut(ball((.37 * s, 4.47, -1.05), r), 'mouth', .07); h.add(ball((.36 * s, 4.47, -.93), r * .88), 'eye')
h.cut(box((.02, 4.03, -1.0), (.82, .30, .62), .12).rot(0, 0, 6, (0, 4, -1)), 'mouth', .05)
for x, y, s in ((-.3, 4.15, 1), (-.09, 4.17, 1.1), (.16, 4.19, .9), (.33, 4.2, 1), (-.22, 3.91, 1), (.05, 3.92, 1.15), (.28, 3.95, .9)):
    h.add(box((x, y, -.90), (.15 * s, .19 * s, .14), .04).rot(0, 0, x * 25, (x, y, -.9)), 'bone', .01)
h.add(egg((0, 4.55, -.3), (.2, .26, .14)).move(.80, -.1, 0).both(), 'skin', .07); h.cut(egg((0, 4.45, -.38), (.09, .15, .08)).move(.93, 0, 0).both(), 'skin2')
h.cut(egg((.42, 5.2, -.42), (.36, .3, .36)).displace(noise(6, 1, 2), .04), 'wound', .04)    # open skull with brain
h.add(egg((.36, 5.04, -.4), (.33, .22, .32)).displace(stripes(3.2, 'x', .5, .3), .035), 'gum')
tuft = lambda x, z, a, l=.42: curve([(x, 5.18, z), (x - .1, 5.18 + l * .7, z + .03), (x - .28 + a, 5.18 + l, z + .1)], [.15, .11, .02], 6)
for x, z, a in ((-.15, -.5, 0), (-.4, -.35, -.1), (-.2, -.1, .05), (-.5, 0, -.1), (0, .15, .1), (.3, .2, .2)): h.add(tuft(x, z, a), 'hair', .05)
h.paint(cap((-.62, 4.3, -1.3), (-.35, 3.95, -1.3), .03, .03).meet(half((0, 0, 1), -.5)), 'wound')
h.paint(spots(2.2, .22, 5), 'skin2', amount=.55)
h.paint(ball((-.37, 4.45, -1.17), .085).join(ball((.37, 4.49, -1.13), .07)), 'mouth', .02)

# --- eyes glow a little so the crowd reads from far away
e = m.seg('Eyes', 'Head', (0, 4.47, -1.0), 60, glow='#d8ff4a')
e.add(ball((-.355, 4.45, -1.12), .062), 'eye').add(ball((.355, 4.48, -1.085), .05), 'eye')

# --- arms: torn sleeve, big hands with claws
def arm(hand_big=1.):
    a = m.seg('ArmR', 'Torso', (.74, 3.05, -.06), 220)
    a.add(ball((.78, 3.04, -.06), .34), 'shirt').add(cap((.84, 3.0, -.06), (.92, 2.55, -.04), .29, .3), 'shirt', .1)
    a.cut(around(prism([(-.12, 2.2), (.12, 2.2), (0, 2.52)], -.6, 0, .01), 7).move(.93, 0, -.04), 'shirt2', .01)
    a.add(cap((.9, 2.7, -.05), (.96, 2.2, -.04), .2, .19), 'skin', .02)
    f = m.seg('ForeR', 'ArmR', (.96, 2.22, -.04), 420)
    f.add(cap((.96, 2.22, -.04), (.98, 1.62, -.1), .2, .23), 'skin').add(egg((.98, 1.4, -.14), (.2, .25, .27)), 'skin', .15)
    for i, z in enumerate((-.34, -.17, 0.)):
        f.add(curve([(.99, 1.3, z - .02), (1.03, 1.1, z - .05), (.95, .92, z - .07)], [.095, .09, .075], 5), 'skin', .05)
        f.add(cone((.95, .94, z - .07), (.89, .80, z - .08), .06, .015, .01), 'nail', .01)
    f.add(curve([(.9, 1.45, -.32), (.80, 1.28, -.42), (.78, 1.12, -.42)], [.1, .09, .07], 5), 'skin', .05)
    f.paint(spots(2.4, .2, 9), 'skin2', amount=.5)
    return a, f
aR, fR = arm(); m.mirror(aR, 'ArmL'); fL = m.mirror(fR, 'ForeL', 'ArmL')
for y in (2.02, 1.86, 1.7): fL.add(ring((-.97, y, -.07), .185, .075, squash=1.1).rot(0, 0, 12 * (1 if y > 1.8 else -1), (-.97, y, -.07)), 'sole', .02)   # bandage

# --- legs: ripped jeans, one bare foot
def leg(name, sx, bare):
    l = m.seg(name, 'Torso', (.32 * sx, 1.8, .03), 330); s = lambda x, y, z: (x * sx, y, z)
    l.add(cap(s(.32, 1.72, .03), s(.36, .62, .02), .32, .29), 'pants')
    l.add(cap(s(.36, .7, .02), s(.36, .3, .04), .2), 'skin', .02)
    l.cut(around(prism([(-.11, .2), (.11, .2), (0, .62 if bare else .5)], -.6, 0, .01), 7).move(*s(.36, 0, .02)), 'pants2', .01)
    if bare:
        l.add(egg(s(.36, .17, -.14), (.24, .17, .42)), 'skin', .12)
        for i, x in enumerate((.2, .33, .45, .55)): l.add(ball(s(x, .11, -.52 + .03 * i), .1 - .008 * i), 'skin', .04)
    else:
        l.add(box(s(.36, .2, -.12), (.5, .34, .86), .16), 'shoe', .08).add(box(s(.36, .06, -.13), (.54, .12, .92), .05), 'sole', .01)
        for z in (-.2, -.33): l.add(box(s(.36, .37 - (.2 + z + .2) * -.12, z), (.3, .05, .06), .02), 'sole', .01)
    l.cut(egg(s(.4, 1.1, -.33), (.15, .13, .14)).displace(noise(6, 1), .03), 'skin', .02)
    l.paint(both_masks(noise(2, 2, 7), grad('y', 1.4, .5)), 'pants2', amount=.8)
leg('LegR', 1, False); leg('LegL', -1, True)

# --- clips. Zombie arms reach forward (+80..90 on ArmR/ArmL), bent at the elbow with ForeR/ForeL.
A = dict(ArmR=(72, 0, 6), ArmL=(84, 0, -8), ForeR=(22, 0, 0), ForeL=(10, 0, 0))
m.clip('idle', 2.4, [(0, 'spline', {**A, 'Torso': (-6, 0, 2), 'Head': (4, 8, -6), 'LegR': (6, 0, 2), 'LegL': (6, 0, -2)}),
    (.9, 'spline', {'Torso': (-9, 4, -2, 0, -.04, 0), 'Head': (8, -6, 7), 'ArmR': (66, 0, 9), 'ArmL': (90, 0, -5), 'ForeR': (30, 0, 0)}),
    (1.7, 'spline', {'Torso': (-5, -3, 3), 'Head': (-4, -10, 10)}),
    (2.4, 'spline', {**A, 'Torso': (-6, 0, 2), 'Head': (4, 8, -6), 'LegR': (6, 0, 2), 'LegL': (6, 0, -2)})], loop=True)
# uneven shuffle: right leg steps (0.5 s), left leg drags (0.6 s)
W0 = {'Torso': (-10, 9, 7, .05, -.06, 0), 'Head': (6, -8, -9), 'LegR': (34, -9, -6), 'LegL': (-26, -9, -8), 'ArmR': (62, 0, 8), 'ArmL': (92, 0, -4), 'ForeR': (30, 0, 0), 'ForeL': (6, 0, 0)}
m.clip('walk', 1.1, [(0, 'spline', W0),
    (.25, 'spline', {'Torso': (-6, 0, 8, .1, .07, 0), 'LegR': (4, 0, -7), 'LegL': (12, 0, -12, 0, .13, 0), 'Head': (0, 0, -4)}),
    (.5, 'spline', {'Torso': (-11, -10, -5, -.03, -.05, 0), 'LegR': (-24, 10, 6), 'LegL': (24, 10, 4), 'ArmR': (80, 0, 3), 'ArmL': (74, 0, -10), 'ForeR': (16, 0, 0), 'ForeL': (24, 0, 0), 'Head': (8, 10, 8)}),
    (.8, 'spline', {'Torso': (-7, -2, -9, -.09, .06, 0), 'LegR': (14, 0, 11, 0, .17, 0), 'LegL': (-2, 0, 9), 'Head': (1, 2, 5)}),
    (1.1, 'spline', W0)], loop=True, events={'step': 0.02, 'step2': .5})
m.clip('attack', .8, [(0, 'spline', {**A, 'Torso': (-6, 0, 0), 'Head': (0, 0, 0), 'LegR': (6, 0, 0), 'LegL': (6, 0, 0)}),
    (.28, 'out', {'Torso': (12, 18, 4, 0, .02, .15), 'Head': (14, -14, 0), 'ArmR': (165, 0, 16), 'ArmL': (150, 0, -14), 'ForeR': (45, 0, 0), 'ForeL': (40, 0, 0), 'LegR': (-24, 0, 0), 'LegL': (4, 0, 0)}),
    (.34, 'linear', {'Torso': (13, 20, 4, 0, .02, .17)}),
    (.43, 'in', {'Torso': (-32, -16, -4, 0, -.12, -.35), 'Head': (22, 10, 0), 'ArmR': (38, 0, -14), 'ArmL': (48, 0, 12), 'ForeR': (8, 0, 0), 'ForeL': (8, 0, 0), 'LegR': (46, 0, 0), 'LegL': (4, 0, 0)}),
    (.55, 'out', {'Torso': (-35, -20, -5, 0, -.13, -.37), 'ArmR': (28, 0, -20), 'ArmL': (40, 0, 16)}),
    (.8, 'smooth', {**A, 'Torso': (-6, 0, 0), 'Head': (0, 0, 0), 'LegR': (6, 0, 0), 'LegL': (6, 0, 0)})], events={'hit': .42})
m.clip('hit', .3, [(0, 'spline', {**A, 'Torso': (-6, 0, 0), 'Head': (0, 0, 0)}),
    (.07, 'out', {'Torso': (16, 12, 5, 0, 0, .15), 'Head': (24, -14, 8), 'ArmR': (50, 0, 28), 'ArmL': (58, 0, -28)}), (.3, 'smooth', {**A, 'Torso': (-6, 0, 0), 'Head': (0, 0, 0)})])
m.clip('death', 1.2, [(0, 'spline', {**A, 'Torso': (-6, 0, 0), 'Head': (0, 0, 0), 'LegR': (6, 0, 0), 'LegL': (6, 0, 0)}),
    (.08, 'out', {'Torso': (18, 14, 4, 0, .06, .15), 'Head': (30, -10, 10), 'ArmR': (120, 0, 40), 'ArmL': (110, 0, -40), 'LegR': (-12, 0, 0), 'LegL': (-16, 0, 0)}),
    (.45, 'in', {'Torso': (86, 10, 3, 0, -1.28, .9), 'Head': (12, 14, 8), 'ArmR': (80, 0, 62), 'ArmL': (60, 0, -70), 'ForeR': (10, 0, 0), 'ForeL': (20, 0, 0), 'LegR': (10, 0, 10), 'LegL': (4, 0, -8)}),
    (.56, 'out', {'Torso': (82, 10, 3, 0, -1.1, 1.0), 'LegR': (24, 0, 12), 'LegL': (14, 0, -9), 'ArmR': (100, 0, 70)}),
    (.7, 'in', {'Torso': (88, 10, 3, 0, -1.28, 1.05), 'LegR': (2, 0, 12), 'LegL': (0, 0, -9), 'ArmR': (4, 0, 74), 'ArmL': (2, 0, -78), 'Head': (4, 26, 6)}),
    (.85, 'linear', {'Torso': (88, 10, 3, 0, -1.28, 1.05)}), (1.2, 'in', {'Torso': (88, 10, 3, 0, -2.7, 1.05)})], events={'fall': .45})
m.clip('spawn', .9, [(0, 'hold', {'Torso': (-20, -30, 0, 0, -5.6, 0), 'Head': (-30, 0, 0), 'ArmR': (170, 0, 10), 'ArmL': (165, 0, -10), 'ForeR': (10, 0, 0), 'ForeL': (10, 0, 0), 'LegR': (0, 0, 0), 'LegL': (0, 0, 0)}),
    (.35, 'out', {'Torso': (-8, 14, 6, 0, -2.6, 0), 'Head': (10, 10, 12), 'ArmR': (175, 0, 14), 'ArmL': (120, 0, -20)}),
    (.68, 'out', {'Torso': (8, -6, -4, 0, .22, 0), 'Head': (16, -8, -8), 'ArmR': (110, 0, 16), 'ArmL': (130, 0, -10), 'LegR': (10, 0, 6), 'LegL': (-10, 0, -6)}),
    (.9, 'smooth', {**A, 'Torso': (-6, 0, 0, 0, 0, 0), 'Head': (0, 0, 0), 'LegR': (6, 0, 0), 'LegL': (6, 0, 0)})], events={'burst': .2})

if __name__ == '__main__': main(m)
