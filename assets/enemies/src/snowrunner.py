from kit import *
from sdf import _len
from frozen import crystal, add_ice, planted, run, ICE

m = Monster('SnowRunner', 5., dict(skin='#8fa9d6', skin2='#5d7ab4', suit='#2a4fc8', suit2='#1b2f86', stripe='#ff8a2a', stripe2='#ffd257', white='#f3f6ff', beanie='#ff7a24', beanie2='#c9481c', strap='#22264a', frame='#20284f',
    lens='#5a2fb0', lens2='#b06bff', mouth='#2a1230', gum='#9a4a7a', tooth='#f7f2dc', scarf='#ff8a2a', scarf2='#ffd257', boot='#2b2f52', boot2='#e8edf8', ski='#e0356f', ski2='#ffd257', snow='#eef8ff', eye='#f4f8ff', **ICE))

# --- torso: lean racing suit with a chest stripe and a number bib, ribs pressing through, broken ski on the back
t = m.seg('Torso', None, (0, 1.75, 0), 560)
t.add(egg((0, 1.82, .02), (.46, .36, .38)), 'suit2')
t.add(cap((0, 2.05, .02), (0, 2.45, .0), .34, .40), 'suit', .12).add(egg((0, 2.80, -.04), (.60, .46, .46)), 'suit', .2)
t.add(cap((0, 3.0, -.08), (0, 3.35, -.28), .28, .25), 'skin', .06)
t.add(ring((0, 3.10, -.16), .36, .16, squash=1.15).rot(14, 0, 0, (0, 3.1, -.16)), 'scarf', .02)
t.add(ring((0, 2.02, .02), .40, .075), 'strap', .02).add(box((0, 2.02, -.42), (.22, .18, .1), .03), 'stripe2', .01)
t.paint(prism([(-.9, 2.75), (0, 2.42), (.9, 2.75), (.9, 2.98), (0, 2.65), (-.9, 2.98)], -2, 2), 'stripe').paint(prism([(-.9, 2.62), (0, 2.29), (.9, 2.62), (.9, 2.69), (0, 2.36), (-.9, 2.69)], -2, 2), 'white')
for i in range(3): t.paint(cone((.12 + i * .15, 2.98 - i * .03, -.6), (.02 + i * .15, 2.60 - i * .03, -.6), .045, .01, .005).grow(.03).meet(half((0, 0, 1), -.2)), 'suit2', .01)      # claw marks
ski = lambda s: s.rot(0, 0, 24, (0, 2.6, .62)).rot(-6, 0, 0, (0, 2.6, .6))
t.add(ski(box((0, 2.75, .56), (.30, 2.0, .09), .03)), 'ski', .01)
t.add(ski(prism([(-.15, 3.7), (.15, 3.7), (.12, 3.98), (.02, 3.82), (-.05, 4.06), (-.12, 3.84)], .515, .605, .02)), 'ski2', .01).add(ski(curve([(0, 1.8, .56), (0, 1.55, .58), (0, 1.35, .74)], [.12, .12, .05], 5)), 'ski', .06)
t.paint(ski(box((0, 2.75, .56), (.09, 3, .3), .01)), 'ski2')
t.add(box((.0, 2.72, .50), (.62, .14, .34), .05), 'strap', .02)
add_ice(t, (.42, 2.9, .2), (.78, 3.5, .62), .13)

# --- head: long wolfish jaw under ski goggles, knitted beanie with a frozen bobble
h = m.seg('Head', 'Torso', (0, 3.3, -.2), 900)
h.add(egg((0, 4.02, -.18), (.66, .62, .64)), 'skin')
h.add(cone((0, 3.86, -.45), (0, 3.80, -1.18), .46, .29, .14), 'skin', .18)                                   # upper snout
h.add(egg((0, 3.97, -1.19), (.17, .13, .12)), 'skin2', .04)
h.add(curve([(0, 3.55, -.2), (0, 3.44, -.65), (.03, 3.46, -1.12)], [.32, .30, .2], 6), 'skin', .1)              # hanging jaw
h.cut(box((0, 3.65, -.98), (.9, .20, .85), .07).rot(-5, 0, 3, (0, 3.6, -.9)), 'mouth', .03)
for x, z, l in ((-.22, -1.12, .27), (.22, -1.12, .31), (0, -1.24, .13), (-.32, -.86, .15), (.32, -.86, .17)): h.add(cone((x, 3.77, z), (x, 3.74 - l, z - .02), .085, .012, .01), 'tooth', .01)
for x, z, l in ((-.10, -1.17, .20), (.11, -1.17, .16), (-.27, -.95, .15), (.28, -.95, .13)): h.add(cone((x, 3.50, z), (x * 1.05, 3.55 + l, z - .02), .08, .012, .01), 'tooth', .01)
h.add(ring((0, 4.18, -.18), .655, .10, squash=1.5), 'strap', .02)
h.add(egg((0, 4.16, -.58), (.63, .33, .40)).meet(box((0, 4.14, -.6), (1.22, .60, 1.0), .1), .05), 'white', .02)
for s in (-1, 1): h.cut(egg((.28 * s, 4.15, -.98), (.27, .23, .24)), 'frame' if s < 0 else 'mouth', .02)
h.add(egg((-.28, 4.15, -.82), (.235, .195, .14)), 'lens', .01).add(ball((.28, 4.15, -.74), .175), 'eye')          # his right lens is broken
h.paint(prism([(-.42, 4.0), (-.34, 4.0), (-.16, 4.36), (-.27, 4.36)], -2, -.90), 'lens2')
h.add(prism([(.03, 4.36), (.30, 4.36), (.20, 4.22), (.12, 4.27), (.03, 4.12)], -.97, -.90, .01), 'lens2', .01)          # shard left in the frame
h.add(egg((0, 4.30, -.06), (.70, .50, .66)).meet(half((0, -1, .18), -4.34)), 'beanie', .02)
h.add(ring((0, 4.38, -.08), .625, .125, squash=1.15).rot(-10, 0, 0, (0, 4.38, -.08)), 'beanie2', .02)
h.paint(lambda P: ((np.abs((np.arctan2(P[:, 0], P[:, 2] + .1) / np.pi * 6) % 1 - .5) * .34 + 4.50 + .176 * P[:, 2] < P[:, 1]) & (np.abs((np.arctan2(P[:, 0], P[:, 2] + .1) / np.pi * 6) % 1 - .5) * .34 + 4.60 + .176 * P[:, 2] > P[:, 1]) & (P[:, 2] > -.72)).astype(F), 'stripe2')
h.add(ball((0, 4.80, .08), .20), 'snow', .02)
h.add(cone((.56, 3.98, -.10), (.98, 4.30, .26), .17, .02, .02).both(), 'skin2', .05)                        # pointed ears
for x, l in ((-.16, .24), (.05, .32), (.2, .2)): h.add(cone((x, 3.32, -1.0), (x, 3.3 - l, -1.03), .07, .01, .01), 'ice3', .03)
h.paint(spots(2.6, .2, 5), 'skin2', amount=.4)

e = m.seg('Eyes', 'Head', (.28, 4.15, -.74), 60, glow='#4fe3ff'); e.add(ball((.285, 4.145, -.89), .078), 'eye')

# --- scarf: wraps the neck, two long tails that stream back
c = m.seg('Scarf', 'Torso', (0, 3.08, .08), 220)
c.add(egg((0, 3.10, .16), (.27, .17, .17)), 'scarf2', .02)
def tail(x, sw, l):
    pts = [(x, 3.08 - .15 * i * l, .14 + .30 * i * l) for i in range(6)]; return pts
for x, l, sw in ((-.14, 1., -.10), (.15, .78, .13)):
    p = [(x + sw * i + .07 * math.sin(i * 1.9 + x * 9), 3.10 + .09 * math.sin(i * 1.7 + x * 5) + .02 * i, .10 + .30 * i * l) for i in range(6)]
    for i in range(5):
        a, b = v3(p[i]), v3(p[i + 1]); d = (b - a); L = float(_len(d)); rx = math.degrees(math.asin(d[1] / L)); ry = math.degrees(math.atan2(d[0], d[2]))
        q = box((0, 0, L / 2), (.27 + .02 * i, .10, L + .09), .035).rot(-rx, ry, 0).move(*a); c.add(q, 'scarf2' if i in (1, 3) else 'scarf', .02)
    a = v3(p[5])
    for o in (-.11, 0, .11): c.add(cap(a + v3((o, 0, 0)), a + v3((o * 1.3, .02, .17)), .05, .03), 'scarf2', .02)

# --- arms: long, thin, ending in hands with long claws of ice
a = m.seg('ArmR', 'Torso', (.56, 2.92, -.05), 145)
a.add(ball((.62, 2.88, -.05), .27), 'suit').add(cap((.68, 2.84, -.05), (.76, 2.24, -.03), .21, .18), 'suit', .08).paint(box((.92, 2.5, 0), (.16, 2, .16), .02), 'stripe').add(ball((.76, 2.22, -.03), .185), 'suit2', .02)
f = m.seg('ForeR', 'ArmR', (.76, 2.2, -.03), 330)
f.add(cap((.76, 2.2, -.03), (.79, 1.72, -.06), .17, .16), 'suit').add(ring((.79, 1.66, -.06), .16, .075), 'stripe', .02).add(egg((.80, 1.38, -.1), (.18, .27, .27)), 'skin', .06)
for i, z in enumerate((-.31, -.12, .07)):
    f.add(cap((.81, 1.3, z), (.85, 1.06, z - .04), .1, .09), 'skin', .05); add_ice(f, (.85, 1.14, z - .04), (.72, .50 + .05 * abs(i - 1), z - .10), .092, n=5, tip=.7)
f.add(cap((.73, 1.45, -.3), (.62, 1.24, -.42), .09, .08), 'skin', .05); add_ice(f, (.63, 1.27, -.4), (.58, .86, -.48), .08, n=5, tip=.7)
m.mirror(a, 'ArmL'); fL = m.mirror(f, 'ForeL', 'ArmL'); add_ice(fL, (-.78, 1.95, .05), (-.95, 1.9, .55), .11); add_ice(fL, (-.80, 1.75, .05), (-.9, 1.52, .42), .09)

# --- legs: racing trousers, chunky buckled ski boots
def leg(n, sx):
    l = m.seg(n, 'Torso', (.26 * sx, 1.7, .02), 260); s = lambda x, y, z: (x * sx, y, z)
    l.add(cap(s(.26, 1.64, .02), s(.30, .95, .0), .27, .20), 'suit').add(cap(s(.30, .95, 0), s(.30, .5, .05), .20, .18), 'suit', .05).add(egg(s(.30, 1.0, -.16), (.15, .19, .1)), 'boot2', .02)
    l.paint(box(s(.54, 1.1, 0), (.22, 1.2, .16), .02), 'stripe')
    l.add(cone(s(.30, .66, .05), s(.30, .2, .02), .26, .24, .05), 'boot', .02).add(box(s(.30, .20, -.12), (.44, .34, .82), .12), 'boot', .05).add(box(s(.30, .05, -.13), (.48, .10, .9), .03), 'boot2', .01)
    for y, z in ((.52, -.20), (.34, -.34)): l.add(box(s(.30, y, z), (.44, .08, .16), .03), 'stripe2' if y > .5 else 'stripe', .01)
    if sx < 0: l.cut(egg(s(.34, 1.3, -.24), (.13, .12, .12)).displace(noise(6, 1), .03), 'skin2', .02)
leg('LegR', 1); leg('LegL', -1)

# --- clips
SOLE = dict(LegR=(.30, -.56, .28), LegL=(-.30, -.56, .28)); ST = dict(LegR=[(0, 'spline', (.12, .22, 0, -12))], LegL=[(0, 'spline', (-.12, -.26, 0, 10))])
T0 = {'Torso': (-24, 8, 0, 0, -.10, .10), 'Head': (22, -8, 4), 'ArmR': (44, 0, 18), 'ArmL': (56, 0, -14), 'ForeR': (44, 0, 0), 'ForeL': (36, 0, 0), 'Scarf': (58, 6, 0)}
planted(m, 'idle', 2.0, [(0, 'spline', T0), (.35, 'spline', {'Torso': (-27, 7, 1, 0, -.13, .08), 'ArmR': (38, 0, 22), 'Scarf': (50, -8, 0)}), (.7, 'spline', {'Torso': (-23, 5, 1, 0, -.09, .1), 'Head': (20, 12, -9), 'ArmL': (62, 0, -18), 'Scarf': (62, -14, 0)}),
    (1.05, 'spline', {'Torso': (-28, 2, 0, 0, -.14, .08), 'Head': (26, 20, -14), 'ArmR': (48, 0, 16), 'Scarf': (52, 2, 0)}), (1.4, 'spline', {'Torso': (-23, 4, -1, 0, -.09, .1), 'Head': (20, -14, 6), 'ArmL': (52, 0, -12), 'Scarf': (64, 12, 0)}),
    (1.7, 'spline', {'Torso': (-26, 7, 0, 0, -.12, .09), 'Head': (24, -18, 10), 'Scarf': (52, 10, 0)}), (2.0, 'spline', T0)], ST, SOLE, .2, True)
# bounding run, 0.55 s: two flights per cycle, arms swipe against the legs, scarf whips a beat later
planted(m, 'walk', .55, [(0, 'spline', {'Torso': (-36, 14, 6, .03, -.16, .12), 'Head': (32, -10, -5), 'ArmR': (-38, 0, 16), 'ArmL': (92, 0, -10), 'ForeR': (70, 0, 0), 'ForeL': (42, 0, 0), 'Scarf': (30, -6, 0)}),
    (.09, 'spline', {'Torso': (-39, 6, 4, .04, -.20, .12), 'Head': (36, -4, -3), 'Scarf': (18, -14, 0)}), (.20, 'spline', {'Torso': (-31, -10, -3, 0, .20, .1), 'Head': (27, 8, 3), 'ArmR': (62, 0, 14), 'ArmL': (8, 0, -14), 'ForeR': (60, 0, 0), 'ForeL': (66, 0, 0), 'Scarf': (42, -4, 0)}),
    (.275, 'spline', {'Torso': (-36, -15, -6, -.03, -.16, .12), 'Head': (32, 11, 6), 'ArmR': (96, 0, 8), 'ArmL': (-34, 0, -18), 'ForeR': (36, 0, 0), 'ForeL': (72, 0, 0), 'Scarf': (30, 8, 0)}),
    (.365, 'spline', {'Torso': (-39, -7, -4, -.04, -.20, .12), 'Head': (36, 5, 3), 'Scarf': (18, 15, 0)}), (.475, 'spline', {'Torso': (-31, 10, 3, 0, .20, .1), 'Head': (27, -7, -3), 'ArmR': (4, 0, 16), 'ArmL': (66, 0, -12), 'ForeR': (68, 0, 0), 'ForeL': (58, 0, 0), 'Scarf': (42, 5, 0)}),
    (.55, 'spline', {'Torso': (-36, 14, 6, .03, -.16, .12), 'Head': (32, -10, -5), 'ArmR': (-38, 0, 16), 'ArmL': (92, 0, -10), 'ForeR': (70, 0, 0), 'ForeL': (42, 0, 0), 'Scarf': (30, -6, 0)})],
    dict(LegR=[(0, 'linear', (-.08, -.92, 0, 0)), (.17, 'linear', (-.08, 1.0, 0, 0)), (.24, 'out', (-.04, 1.3, .55, 0)), (.40, 'smooth', (0, .1, .62, 0)), (.50, 'smooth', (-.05, -1.15, .30, 0)), (.55, 'in', (-.08, -.92, 0, 0))],
         LegL=[(0, 'linear', (.05, .95, .60, 0)), (.125, 'smooth', (0, .1, .62, 0)), (.225, 'smooth', (.05, -1.15, .30, 0)), (.275, 'in', (.08, -.92, 0, 0)), (.445, 'linear', (.08, 1.0, 0, 0)), (.515, 'out', (.04, 1.3, .55, 0)), (.55, 'linear', (.05, .95, .60, 0))]), SOLE, .0275, True, {'step': .02, 'step2': .295}, maxoff=.3)
m.clips['walk']['keys'].sort(key=lambda k: k[0])
# attack: coil back, then a crossing double claw swipe while lunging
planted(m, 'attack', .7, [(0, 'spline', T0), (.20, 'out', {'Torso': (4, 26, 5, 0, -.12, .28), 'Head': (6, -24, 0), 'ArmR': (128, 0, 48), 'ArmL': (104, 0, -40), 'ForeR': (58, 0, 0), 'ForeL': (60, 0, 0), 'Scarf': (30, 10, 0)}),
    (.26, 'linear', {'Torso': (6, 29, 5, 0, -.13, .30), 'ArmR': (134, 0, 50)}), (.35, 'in', {'Torso': (-42, -20, -5, 0, -.16, -.42), 'Head': (36, 14, 0), 'ArmR': (66, 0, -20), 'ArmL': (84, 0, 2), 'ForeR': (12, 0, 0), 'ForeL': (24, 0, 0), 'Scarf': (20, -10, 0)}),
    (.45, 'out', {'Torso': (-46, -25, -7, 0, -.18, -.48), 'ArmR': (46, 0, -34), 'ArmL': (62, 0, 14), 'Scarf': (44, -14, 0)}), (.7, 'smooth', T0)],
    dict(LegL=[(0, 'spline', ST['LegL'][0][2]), (.24, 'linear', ST['LegL'][0][2]), (.30, 'smooth', (-.12, -.6, .2, 10)), (.35, 'in', (-.12, -.92, 0, 8)), (.5, 'linear', (-.12, -.92, 0, 8)), (.6, 'smooth', (-.12, -.55, .14, 10)), (.7, 'smooth', ST['LegL'][0][2])], LegR=ST['LegR']), SOLE, .05, events={'hit': .35}, maxoff=.3)
planted(m, 'hit', .3, [(0, 'spline', T0), (.07, 'out', {'Torso': (6, 20, 6, 0, -.04, .3), 'Head': (30, -22, 10), 'ArmR': (20, 0, 50), 'ArmL': (30, 0, -48), 'Scarf': (20, 0, 0)}), (.3, 'smooth', T0)], ST, SOLE, .05)
# death: face-first tumble, the legs flip over behind
planted(m, 'death', 1.2, [(0, 'spline', T0), (.08, 'out', {'Torso': (4, -14, -5, 0, .02, .2), 'Head': (34, 12, -10), 'ArmR': (110, 0, 44), 'ArmL': (90, 0, -50)}),
    (.42, 'in', {'Torso': (-92, -10, 4, 0, -1.1, -1.1), 'Head': (42, 14, 0), 'ArmR': (150, 0, 34), 'ArmL': (128, 0, -44), 'ForeR': (10, 0, 0), 'ForeL': (20, 0, 0), 'LegR': (-34, 0, 10), 'LegL': (-58, 0, -8), 'Scarf': (50, 0, 0)}),
    (.56, 'out', {'Torso': (-96, -12, 5, 0, -1.06, -1.35), 'LegR': (-62, 0, 14), 'LegL': (-40, 0, -10), 'Scarf': (66, 12, 0)}), (.74, 'in', {'Torso': (-90, -14, 3, 0, -1.12, -1.5), 'Head': (30, 34, 8), 'LegR': (2, 0, 14), 'LegL': (0, 0, -10), 'ArmR': (168, 0, 44), 'ArmL': (60, 0, -60), 'Scarf': (12, 20, 0)}),
    (.86, 'linear', {'Torso': (-90, -14, 3, 0, -1.12, -1.5)}), (1.2, 'in', {'Torso': (-90, -14, 3, 0, -3.8, -1.5)})], ST, SOLE, .04, events={'fall': .42}, until=.08)
planted(m, 'spawn', .9, [(0, 'hold', {**T0, 'Torso': (-6, -60, 0, 0, -5.6, 0), 'Head': (0, 0, 0), 'ArmR': (176, 0, 6), 'ArmL': (172, 0, -6), 'ForeR': (4, 0, 0), 'ForeL': (4, 0, 0), 'LegR': (0, 0, 0), 'LegL': (0, 0, 0), 'Scarf': (-50, 0, 0)}),
    (.30, 'out', {'Torso': (6, 20, 6, 0, -1.4, .05), 'Head': (20, -10, 0), 'ArmR': (170, 0, 24), 'ArmL': (160, 0, -26), 'Scarf': (20, 0, 0)}), (.52, 'out', {'Torso': (-14, 12, -4, 0, .55, .05), 'Head': (22, -8, 0), 'ArmR': (110, 0, 40), 'ArmL': (100, 0, -44), 'LegR': (-24, 0, 6), 'LegL': (30, 0, -6), 'Scarf': (-20, 0, 0)}),
    (.70, 'in', {**T0, 'Torso': (-34, 6, 0, 0, -.22, .08), 'Head': (34, -6, 0), 'ArmR': (30, 0, 30), 'ArmL': (40, 0, -30), 'Scarf': (30, 0, 0), 'LegR': (18, -10, 6), 'LegL': (44, 0, -6)}), (.9, 'smooth', {**T0, **{k: v for k, v in m.pose('idle', 0).items() if k[:3] == 'Leg'}})], {}, SOLE, events={'burst': .15})

if __name__ == '__main__': run(m)
