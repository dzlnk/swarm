from kit import *
from sdf import _len
from frozen import crystal, add_ice, planted, run, ICE

m = Monster('FrostBrute', 8.5, dict(skin='#6c86bd', skin2='#48609a', kilt='#c02c44', kilt2='#841a34', fur='#5c4038', fur2='#8a6450', rope='#f0a23a', strap='#3c2a30', metal='#ffd257', mouth='#1d1636', tooth='#f6eed6', deep='#173a8c',
    glowp='#4fe3ff', frost='#e4f6ff', wrap='#e9d8b4', eye='#bff4ff', **ICE))

# --- torso: a barrel of frozen muscle, split open around a glowing core
t = m.seg('Torso', None, (0, 2.75, 0), 710)
t.add(egg((0, 2.95, .05), (1.22, .85, .95)), 'kilt').add(egg((0, 3.95, -.02), (1.42, 1.15, 1.15)), 'skin', .3)
t.add(egg((0, 5.25, .12), (1.85, 1.20, 1.28)), 'skin', .5).add(egg((0, 6.0, .42), (1.55, .75, .95)), 'skin', .4)                       # hunch
for s in (-1, 1): t.add(egg((.80 * s, 5.25, -.78), (.86, .62, .52)), 'skin', .18)                                             # chest plates of muscle
t.cut(egg((.0, 4.88, -1.30), (.66, .80, .62)).displace(noise(2.6, 1, 2), .10), 'deep', .05)
for a, b, r in (((-.42, 5.35, -.95), (-.82, 5.75, -1.62), .17), ((.42, 5.42, -.95), (.70, 5.95, -1.55), .16), ((-.48, 4.55, -.85), (-.98, 4.35, -1.55), .17), ((.45, 4.40, -.85), (.80, 4.05, -1.55), .18)): add_ice(t, a, b, r)
t.paint(both_masks(cracks(.95, .10, 4), lambda P: clamp(1.75 - np.sqrt(P[:, 0] ** 2 + (P[:, 1] - 4.9) ** 2), 0, 1) * (P[:, 2] < -.4)), 'glowp', amount=1.4)
# mantle of dark fur over the neck and back, with ice growing through it
for i in range(11):
    a = math.pi * (i / 10 - .5) * 1.25; x, z = 1.18 * math.sin(a), .35 + .98 * math.cos(a); t.add(cap((x * .8, 6.35, z * .8), (x * 1.22, 5.72 - .16 * (i % 2), z * 1.16 + .10), .40, .16), 'fur' if i % 2 else 'fur2', .04)
for a, b, r in (((.35, 6.0, .7), (.62, 7.75, 1.72), .34), ((-.55, 5.9, .8), (-.95, 7.05, 1.95), .28), ((.05, 5.2, 1.0), (.1, 5.9, 2.2), .26)): add_ice(t, a, b, r)
# kilt with a fur belt, rope and a buckle
for i in range(9):
    a = 2 * math.pi * (i + .5) / 9; x, z = 1.36 * math.sin(a), 1.04 * math.cos(a) + .05; l = 1.02 + .22 * ((i * 4) % 3 - 1)
    t.add(box((0, -l / 2, 0), (.94, l, .18), .05).rot(9, 0, 0).rot(0, 180 + math.degrees(a), 0).move(x, 2.98, z), 'kilt' if i % 2 else 'kilt2', .02)
t.add(ring((0, 3.18, .04), 1.14, .26, squash=1.1), 'fur', .04).add(ring((0, 3.18, .04), 1.34, .11, squash=1.2), 'rope', .02)
t.add(cyl((0, 3.18, -1.15), (0, 3.18, -1.52), .33, .05), 'metal', .01).add(crystal((0, 3.18, -1.3), (0, 3.18, -1.74), .18, tip=.6), 'ice', .01)
t.paint(spots(1.1, .22, 5), 'skin2', amount=.5); t.paint(both_masks(noise(1.2, 2, 6), grad('y', 6.2, 6.8)), 'frost', amount=.9)

g = m.seg('Core', 'Torso', (0, 4.88, -1.0), 70, glow='#4fe3ff')
g.add(crystal((0, 4.25, -1.10), (.04, 5.55, -1.14), .36, n=5, tip=.45, base=.35), 'ice').add(crystal((.12, 4.5, -1.1), (.42, 5.05, -1.32), .15, n=5, base=.5), 'ice')

# --- head: small, sunk between the shoulders; ice horns, tusks and an icicle beard
h = m.seg('Head', 'Torso', (0, 6.0, -.55), 620)
h.add(egg((0, 6.72, -1.02), (.80, .80, .80)), 'skin').add(egg((0, 6.28, -1.38), (.80, .46, .60)), 'skin', .22)
h.add(cap((0, 6.0, -.4), (0, 6.4, -.8), .62), 'skin', .15)
h.add(cap((-.52, 6.98, -1.62), (0, 6.80, -1.76), .19).both(), 'skin2', .10)
for s in (-1, 1): h.cut(egg((.33 * s, 6.70, -1.78), (.22, .15, .22)), 'mouth', .04)
h.add(egg((0, 6.56, -1.80), (.20, .17, .17)), 'skin2', .07)
h.cut(box((0, 6.26, -1.80), (1.02, .24, .7), .10), 'mouth', .04)
for x, l, r in ((-.42, .42, .13), (.42, .50, .14)): h.add(curve([(x, 6.14, -1.84), (x * 1.18, 6.32, -1.98), (x * 1.22, 6.18 + l, -1.96)], [r, r * .85, .02], 5), 'ice3', .01)
for x in (-.17, .06, .24): h.add(box((x, 6.19, -1.86), (.17, .20, .15), .03), 'tooth', .01)
for x in (-.12, .16): h.add(box((x, 6.35, -1.86), (.19, .14, .15), .03), 'tooth', .01)
for x, l, r in ((-.5, .45, .15), (-.22, .75, .19), (.08, .95, .2), (.36, .62, .18), (.58, .36, .13)): h.add(cone((x, 6.04, -1.60), (x * .92, 5.98 - l, -1.72), r, .02, .01), 'ice3', .05)
for s, k in ((1, 1.), (-1, .62)):                                                                                             # one horn snapped short
    p = [(.62 * s, 7.05, -.95), (1.02 * s, 7.22, -1.02), (1.22 * s, 7.62, -1.22), (1.12 * s, 8.02, -1.46)]
    if k < 1: p = p[:3]
    h.add(curve(p, [.27, .24, .17, .03][:len(p)], 6), 'ice', .03)
h.paint(lambda P: (np.abs(P[:, 0]) > .8) * clamp((P[:, 1] - 7.3) * 2, 0, 1), 'ice3')
for x, z, l in ((0, -1.30, .55), (.05, -.85, .98), (-.04, -.42, .5)): add_ice(h, (x, 7.2, z), (x * 2, 7.45 + l, z + .22), .19, n=5)
h.paint(both_masks(noise(2, 2, 8), grad('y', 6.9, 7.4)), 'frost', amount=.8)
e = m.seg('Eyes', 'Head', (0, 6.7, -1.7), 60, glow='#4fe3ff')
for s in (-1, 1): e.add(egg((.33 * s, 6.685, -1.70), (.155, .085, .10)).rot(0, 0, 14 * s, (.33 * s, 6.68, -1.7)), 'eye')

# --- arms: ice-armoured shoulders
def arm(n, s):
    a = m.seg('Arm' + n, 'Torso', (1.72 * s, 5.55, .1), 270); p = lambda x, y, z: (x * s, y, z)
    a.add(ball(p(1.98, 5.45, .1), .78), 'skin').add(cap(p(2.15, 5.3, .1), p(2.45, 3.95, .05), .60, .54), 'skin', .2)
    a.add(egg(p(2.12, 5.75, .1), (1.0, .80, 1.05)).meet(half(p(-.35, -1, 0), -5.95)), 'ice', .02)                                    # pauldron shell
    for q, w, r in (((2.0, 6.1, -.1), (2.35, 7.35, -.2), .36), ((2.45, 5.9, .35), (3.25, 6.75, .6), .30), ((2.5, 5.75, -.45), (3.2, 6.1, -.95), .24)): add_ice(a, p(*q), tuple(v3(p(*w)) * v3((1, 1 if n == 'R' else 1.03, 1))), r)
    a.paint(spots(1.1, .22, 8), 'skin2', amount=.5); return a
arm('R', 1); arm('L', -1)
f = m.seg('ForeR', 'ArmR', (2.45, 3.95, .05), 340)
f.add(cap((2.45, 3.95, .05), (2.52, 2.85, -.08), .56, .66), 'skin').add(egg((2.52, 2.2, -.15), (.56, .62, .72)), 'skin', .15)
for y in (3.35, 3.02): f.add(ring((2.50, y, -.03), .60, .16, squash=1.1).rot(0, 0, 8 if y > 3.2 else -8, (2.5, y, 0)), 'wrap' if y > 3.2 else 'rope', .02)
for i, z in enumerate((-.62, -.20, .22)): f.add(curve([(2.66, 1.95, z), (2.72, 1.55, z - .06), (2.42, 1.35, z - .10)], [.25, .24, .21], 5), 'skin', .05).add(ball((2.80, 1.78, z), .13), 'ice3', .02)
f.add(curve([(2.24, 2.25, -.65), (2.02, 1.85, -.86), (2.12, 1.55, -.80)], [.23, .23, .19], 5), 'skin', .05)
c = m.seg('ForeL', 'ArmL', (-2.45, 3.95, .05), 390)                                                                      # the club
c.add(cap((-2.45, 3.95, .05), (-2.50, 3.2, -.05), .55, .60), 'skin')
club = crystal((-2.48, 3.55, 0), (-2.62, .62, -.28), 1.0, n=7, tip=.22, base=.55); c.add(club, 'ice', .02)
for a, b, r in (((-2.55, 1.8, -.2), (-3.85, 1.55, -.45), .36), ((-2.55, 1.7, -.3), (-2.35, 1.25, -1.65), .36), ((-2.5, 1.9, .1), (-2.85, 1.75, 1.35), .34), ((-2.5, 2.5, 0), (-3.45, 2.75, .45), .26), ((-2.4, 1.5, 0), (-1.45, .95, .1), .28), ((-2.55, 3.0, -.2), (-2.75, 3.45, -1.05), .22)): add_ice(c, a, b, r)
c.paint(both_masks(cracks(.85, .06, 3), grad('y', 3.6, 3.4)), 'ice3', amount=.7); c.paint(egg((-2.55, 2.3, -.1), (.5, 1.2, 2)), 'ice2', .4, .6)

# --- legs: short pillars in fur boots
def leg(n, sx):
    l = m.seg(n, 'Torso', (.72 * sx, 2.65, .05), 230); s = lambda x, y, z: (x * sx, y, z)
    l.add(cap(s(.74, 2.5, .05), s(.86, 1.2, .05), .66, .56), 'skin').add(cone(s(.86, 1.42, .05), s(.88, .35, .0), .76, .66, .15), 'fur', .04)
    l.add(box(s(.88, .34, -.22), (1.30, .64, 1.75), .26), 'fur', .1).add(box(s(.88, .10, -.24), (1.34, .20, 1.85), .06), 'strap', .01)
    for y, k in ((1.10, 6), (.78, -6)): l.add(ring(s(.87, y, .03), .70, .08, squash=1.2).rot(k, 0, k * sx, s(.87, y, .03)), 'rope', .02)
    for x in (.52, .90, 1.28): add_ice(l, s(x, .30, -.80), s(x * 1.02, .16, -1.46), .19, n=5, tip=.75)
    l.paint(both_masks(noise(1.6, 2, 3), grad('y', .8, .3)), 'fur2', amount=.9)
leg('LegR', 1); leg('LegL', -1)

# --- clips: slow to start, slow to stop; the club lags behind and swings through
SOLE = dict(LegR=(.88, -1.05, .60), LegL=(-.88, -1.05, .60)); ST = dict(LegR=[(0, 'spline', (.12, .15, 0, -12))], LegL=[(0, 'spline', (-.12, -.2, 0, 10))])
T0 = {'Torso': (-9, 4, 1, 0, -.08, 0), 'Head': (6, -4, -3), 'ArmR': (14, 0, 12), 'ForeR': (34, 0, -6), 'ArmL': (4, 0, -9), 'ForeL': (22, 0, 5)}
planted(m, 'idle', 3.0, [(0, 'spline', T0), (.9, 'spline', {'Torso': (-4, 7, 2, 0, .02, 0), 'Head': (0, -14, -5), 'ArmR': (8, 0, 19), 'ArmL': (0, 0, -15), 'ForeR': (42, 0, -8)}), (1.7, 'spline', {'Torso': (-12, 1, -2, 0, -.14, 0), 'Head': (12, 8, 5), 'ArmR': (18, 0, 9), 'ArmL': (9, 0, -6), 'ForeR': (28, 0, -4), 'ForeL': (16, 0, 5)}),
    (2.3, 'spline', {'Torso': (-8, 0, -2, 0, -.07, 0), 'Head': (7, 14, 6)}), (3.0, 'spline', T0)], ST, SOLE, .3, True)
W0 = {'Torso': (-12, 13, 5, .12, -.10, 0), 'Head': (8, -11, -6), 'ArmR': (-20, 0, 15), 'ForeR': (30, 0, -4), 'ArmL': (30, 0, -10), 'ForeL': (26, 0, 4)}
W1 = {'Torso': (-15, -12, -6, -.14, -.12, 0), 'Head': (11, 10, 6), 'ArmR': (32, 0, 10), 'ForeR': (44, 0, -6), 'ArmL': (-14, 0, -14), 'ForeL': (10, 0, 4)}
planted(m, 'walk', 1.6, [(0, 'spline', W0), (.13, 'spline', {'Torso': (-15, 11, 7, .18, -.18, 0), 'Head': (13, -9, -7), 'ArmR': (-24, 0, 14), 'ArmL': (35, 0, -8), 'ForeL': (32, 0, 4)}), (.42, 'spline', {'Torso': (-8, 1, 8, .26, .04, 0), 'Head': (3, -1, -8), 'ArmR': (0, 0, 17), 'ArmL': (18, 0, -13)}),
    (.8, 'spline', W1), (.94, 'spline', {'Torso': (-18, -10, -8, -.2, -.20, 0), 'Head': (16, 8, 7), 'ArmR': (37, 0, 9), 'ArmL': (-20, 0, -13), 'ForeL': (4, 0, 4)}), (1.24, 'spline', {'Torso': (-9, 0, -9, -.28, .04, 0), 'Head': (4, 1, 8), 'ArmR': (12, 0, 16), 'ArmL': (4, 0, -16), 'ForeL': (18, 0, 4)}), (1.6, 'spline', W0)],
    dict(LegR=[(0, 'linear', (-.1, -1.05, 0, -5)), (.86, 'linear', (-.1, 1.05, 0, -5)), (1.0, 'smooth', (-.08, 1.1, .2, -6)), (1.3, 'linear', (.05, -.1, .52, -8)), (1.5, 'smooth', (-.08, -1.2, .22, -6)), (1.6, 'in', (-.1, -1.05, 0, -5))],
         LegL=[(0, 'linear', (.1, .90, 0, 5)), (.06, 'linear', (.1, 1.05, 0, 5)), (.2, 'smooth', (.08, 1.1, .2, 6)), (.5, 'linear', (-.05, -.1, .52, 8)), (.7, 'smooth', (.08, -1.2, .22, 6)), (.8, 'in', (.1, -1.05, 0, 5)), (1.6, 'linear', (.1, .90, 0, 5))]), SOLE, .08, True, {'step': .02, 'step2': .82}, maxoff=.55)
# attack: the club goes up over the shoulder, hangs, and comes down on the ground
planted(m, 'attack', .9, [(0, 'spline', T0), (.30, 'out', {'Torso': (12, -24, -7, -.1, .02, .25), 'Head': (4, 20, 4), 'ArmL': (158, 0, -20), 'ForeL': (30, 0, 0), 'ArmR': (40, 0, 28), 'ForeR': (56, 0, -6)}), (.39, 'linear', {'Torso': (15, -28, -8, -.1, .03, .30), 'ArmL': (166, 0, -20), 'ForeL': (40, 0, 0)}),
    (.50, 'in', {'Torso': (-34, 18, 5, 0, -.34, -.50), 'Head': (30, -14, 0), 'ArmL': (74, 0, 6), 'ForeL': (4, 0, 0), 'ArmR': (-28, 0, 34), 'ForeR': (30, 0, 0)}), (.56, 'out', {'Torso': (-37, 20, 6, 0, -.39, -.53), 'ArmL': (70, 0, 7)}), (.66, 'linear', {'Torso': (-36, 19, 6, 0, -.38, -.52), 'ArmL': (70, 0, 7), 'Head': (32, -12, 0)}), (.9, 'smooth', T0)],
    ST, SOLE, .05, events={'hit': .50}, maxoff=.55)
planted(m, 'hit', .3, [(0, 'spline', T0), (.08, 'out', {'Torso': (0, 12, 4, 0, -.04, .16), 'Head': (20, -16, 8), 'ArmR': (6, 0, 24), 'ArmL': (-4, 0, -20)}), (.3, 'smooth', T0)], ST, SOLE, .05, maxoff=.55)
# death: knees give way, then the whole mass drops on its face
planted(m, 'death', 1.4, [(0, 'spline', T0), (.12, 'out', {'Torso': (12, 14, 6, 0, .04, .3), 'Head': (30, -12, 10), 'ArmR': (40, 0, 50), 'ArmL': (30, 0, -44)}), (.42, 'in', {'Torso': (-4, 6, 3, 0, -1.55, .2), 'Head': (4, 6, -10), 'ArmR': (16, 0, 36), 'ArmL': (10, 0, -34), 'LegR': (-62, 0, 10), 'LegL': (-66, 0, -10)}),
    (.56, 'out', {'Torso': (0, 4, 1, 0, -1.40, .2), 'Head': (18, 4, 0), 'LegR': (-64, 0, 10), 'LegL': (-68, 0, -10)}), (.86, 'in', {'Torso': (-86, -4, 3, 0, -1.55, -.7), 'Head': (40, 20, 0), 'ArmR': (150, 0, 38), 'ArmL': (118, 0, -34), 'ForeR': (12, 0, 0), 'ForeL': (6, 0, 0), 'LegR': (6, 0, 12), 'LegL': (2, 0, -12)}),
    (.96, 'out', {'Torso': (-82, -4, 5, 0, -1.40, -.75), 'ArmR': (156, 0, 40)}), (1.06, 'in', {'Torso': (-87, -4, 3, 0, -1.55, -.8)}), (1.12, 'linear', {'Torso': (-87, -4, 3, 0, -1.6, -.8)}), (1.4, 'in', {'Torso': (-87, -4, 3, 0, -6.4, -.8)})], ST, SOLE, .06, events={'fall': .86}, until=.12, maxoff=.55)
planted(m, 'spawn', .9, [(0, 'hold', {'Torso': (-6, 24, 0, 0, -9.6, 0), 'Head': (-10, 0, 0), 'ArmR': (150, 0, 16), 'ArmL': (168, 0, -14), 'ForeR': (20, 0, 0), 'ForeL': (4, 0, 0), 'LegR': (0, 0, 0), 'LegL': (0, 0, 0)}), (.34, 'out', {'Torso': (-14, -10, 6, 0, -3.7, 0), 'Head': (20, 8, 8), 'ArmR': (120, 0, 40), 'ArmL': (120, 0, -30)}),
    (.64, 'out', {'Torso': (6, 6, -3, 0, .22, 0), 'Head': (14, -8, -6), 'ArmR': (40, 0, 44), 'ArmL': (50, 0, -36), 'LegR': (-6, -10, 3), 'LegL': (-6, 10, -3)}), (.76, 'in', {**T0, 'Torso': (-15, 4, 0, 0, -.24, 0), 'Head': (14, -4, 0), 'LegR': (14, -10, 0), 'LegL': (18, 8, 0)}), (.9, 'smooth', {**T0, **{k: v for k, v in m.pose('idle', 0).items() if k[:3] == 'Leg'}})], {}, SOLE, events={'burst': .22})

if __name__ == '__main__': run(m)
