from kit import *
from footik import plant, gait, only

m = Monster('Runner', 5.0, dict(skin='#a3cfcb', skin2='#6fa3a8', wound='#8e2f3a', suit='#ffba22', suit2='#e0861a', stripe='#fff6e2', navy='#2a3552', band='#e5383b',
    shoe='#e5383b', sole='#fff6e2', lace='#8dff3a', bone='#f4ecd2', mouth='#3a1424', tongue='#ff6f98', hair='#3a2a35', eye='#fbfae6', nail='#d8cf98', bib='#f7f3e8', ink='#22283c'))

# --- torso: thin runner's chest, track jacket with race number, ripped tails flying behind
t = m.seg('Torso', None, (0, 2.12, 0), 560)
t.add(egg((0, 2.16, .02), (.43, .30, .33)), 'suit')
t.add(cap((0, 2.42, .0), (0, 3.08, -.03), .28, .47).meet(half((0, 0, 1), .33), .15).meet(half((0, 0, -1), .37), .12), 'suit', .1)
t.add(cap((-.36, 3.14, -.02), (.36, 3.14, -.02), .23), 'suit', .2)
t.add(cap((0, 3.2, -.05), (0, 3.62, -.26), .17, .16), 'skin', .02)
t.add(ring((0, 3.41, -.12), .225, .07, squash=1.9).rot(-20, 0, 0, (0, 3.41, -.12)).cut(prism([(-.12, 3.7), (.12, 3.7), (0, 3.28)], -.6, -.1, .01)), 'suit2', .03)
hem = around(prism([(-.17, 2.42), (.17, 2.42), (.06, 1.98)], -.6, -.2, .02), 8, start=12).meet(egg((0, 2.2, .02), (.52, .5, .43)))
t.add(hem, 'suit', .02)
for x, dx, ln in ((-.24, -.1, .42), (.05, .02, .6), (.28, .12, .36)):                         # tails
    t.add(prism([(x - .13, 2.5), (x + .13, 2.5), (x + .10 + dx, 2.5 - ln * .75), (x + dx, 2.5 - ln * .55), (x - .03 + dx, 2.5 - ln)], .30, .38, .02).rot(-26, 0, 0, (0, 2.5, .34)), 'suit', .03)
t.cut(egg((.40, 2.66, .06), (.17, .22, .24)).displace(noise(6, 1), .04), 'wound', .03)            # ribs through the ripped side
for i in range(3): t.add(curve([(.30, 2.80 - i * .13, -.20), (.41 - i * .02, 2.78 - i * .13, .04), (.29, 2.80 - i * .13, .29)], .037, 6), 'bone', .02)
t.paint(box((0, 3.06, 0), (3, .10, 3), .01).rot(0, 0, -3, (0, 3.06, 0)).cut(cap((0, 3.2, -.05), (0, 3.62, -.26), .2)), 'navy', .012)
t.paint(box((0, 3.06, 0), (3, .04, 3), .01).rot(0, 0, -3, (0, 3.06, 0)).cut(cap((0, 3.2, -.05), (0, 3.62, -.26), .2)), 'stripe', .012)
t.paint(half((0, 1, 0), 2.44).meet(half((0, -1, 0), -2.34)), 'navy', .015)
bib = box((.0, 2.86, -.45), (.56, .44, .09), .03).rot(5, 0, -7, (0, 2.86, -.42))
t.add(bib, 'bib', .01)
t.add(prism([(.18, 2.96), (.09, 3.03), (.06, 3.03), (.06, 2.71), (.14, 2.71), (.14, 2.92)], -.53, -.42, .01).rot(5, 0, -7, (0, 2.86, -.42)), 'ink', .0)
three = prism([(-x, y) for x, y in ((.0, 3.03), (.2, 3.03), (.2, 2.71), (.0, 2.71), (.0, 2.78), (.12, 2.78), (.12, 2.84), (.03, 2.84), (.03, 2.90), (.12, 2.90), (.12, 2.96), (0, 2.96))], -.53, -.42, .01).rot(5, 0, -7, (0, 2.86, -.42))
t.add(three, 'ink', .0)
t.paint(both_masks(noise(1.9, 2, 4), grad('y', 3.0, 2.1)), 'suit2', amount=.7)

# --- head: long skull, sweatband, screaming mouth, tongue flying over the cheek
h = m.seg('Head', 'Torso', (0, 3.55, -.22), 800)
h.add(egg((0, 4.34, -.32), (.57, .58, .62)), 'skin')
h.add(egg((0, 3.92, -.52), (.42, .40, .42)), 'skin', .25)
h.add(egg((0, 3.60, -.66), (.27, .15, .24)), 'skin', .12)
h.add(cap((0, 4.32, -.88), (0, 4.17, -1.0), .06, .09), 'skin', .06)
for s, r in ((-1, .19), (1, .25)):
    h.cut(ball((.26 * s, 4.22, -.86), r), 'mouth', .05); h.add(ball((.265 * s, 4.23, -.79), r * .95), 'eye')
h.add(cap((-.46, 4.47, -.74), (-.04, 4.36, -.98), .10, .085), 'skin2', .04).add(cap((.50, 4.52, -.72), (.04, 4.38, -.98), .10, .085), 'skin2', .04)   # angry brow
h.cut(egg((.0, 3.86, -.92), (.31, .25, .38)).rot(0, 0, 8, (0, 3.83, -.9)), 'mouth', .04)
for x, y, s in ((-.17, 4.02, .9), (-.03, 4.05, 1.1), (.12, 4.05, 1.0), (-.14, 3.70, 1), (.02, 3.67, 1.1), (.17, 3.71, .8)):
    h.add(box((x, y, -.80), (.115 * s, .15 * s, .11), .03).rot(0, 0, x * 40, (x, y, -.8)), 'bone', .01)
h.add(curve([(-.02, 3.74, -.62), (-.10, 3.74, -.95), (-.38, 3.70, -1.02), (-.60, 3.80, -.72), (-.72, 3.96, -.38), (-.80, 3.92, -.12)], [.13, .14, .13, .12, .10, .05], 12), 'tongue', .02)
h.add(egg((0, 4.18, -.28), (.10, .2, .13)).move(.57, 0, 0).both(), 'skin', .05); h.cut(egg((0, 4.18, -.35), (.05, .11, .07)).move(.65, 0, 0).both(), 'skin2')
bandS = egg((0, 4.34, -.32), (.63, .64, .68)).meet(box((0, 4.60, -.32), (3, .21, 3), .04).rot(8, 0, 4, (0, 4.6, -.32)), .03)
h.add(bandS, 'band', .01)
h.paint(box((0, 4.60, -.32), (3, .05, 3), .01).rot(8, 0, 4, (0, 4.6, -.32)).meet(egg((0, 4.34, -.32), (.72, .73, .77)).cut(egg((0, 4.34, -.32), (.6, .61, .65)))), 'stripe', .012)
for x, dy, l in ((-.1, .0, .5), (.1, -.05, .38)):                                             # knot ends
    h.add(curve([(x * .3, 4.56 + dy, .33), (x, 4.60 + dy, .55), (x * 2, 4.50 + dy, .4 + l)], [.09, .085, .06], 6), 'band', .02)
for x, z, l in ((-.30, -.22, .8), (0, -.42, 1.1), (.30, -.18, .85), (-.14, .02, 1.05), (.16, .04, .8)):  # hair swept back
    h.add(curve([(x, 4.70, z), (x * 1.1, 4.72 + .16 * l, z + .16), (x * 1.4, 4.74 + .19 * l, z + .50 * l), (x * 1.6, 4.72 + .27 * l, z + .86 * l)], [.17, .15, .10, .015], 8), 'hair', .05)
h.paint(only(h, spots(2.6, .22, 5), 'skin'), 'skin2', amount=.6)
h.paint(cap((.34, 3.98, -1.2), (.5, 3.72, -1.2), .03).meet(half((0, 0, 1), -.45)), 'wound')

e = m.seg('Eyes', 'Head', (0, 4.2, -.9), 60, glow='#b6ff2e')
e.add(ball((-.25, 4.22, -.955), .055), 'eye').add(ball((.26, 4.25, -1.01), .065), 'eye')

def hand(f, x, y, z, k=1.):
    f.add(egg((x, y, z), (.12, .18, .17)), 'skin', .08)
    for i, dz in enumerate((-.13, -.01, .11)):
        f.add(curve([(x + .01, y - .08, z + dz), (x + .04, y - .27, z + dz * 1.35 - .03), (x - .03, y - .42 + .03 * i, z + dz * 1.4 - .10)], [.065, .062, .05], 5), 'skin', .03)
        f.add(cone((x - .025, y - .39 + .03 * i, z + dz * 1.4 - .09), (x - .07, y - .53 + .03 * i, z + dz * 1.4 - .16), .045, .012, .01), 'nail', .01)
    f.add(curve([(x - .06, y + .02, z - .13), (x - .13, y - .10, z - .22), (x - .13, y - .22, z - .25)], [.07, .06, .045], 5), 'skin', .03)

# --- right arm: complete sleeve with stripes. Left arm: sleeve ripped off, one rigid bent arm that flaps behind
a = m.seg('ArmR', 'Torso', (.55, 3.12, -.02), 150)
a.add(ball((.56, 3.11, -.02), .25), 'suit').add(cap((.60, 3.05, -.02), (.70, 2.34, 0), .20, .185), 'suit', .08)
for z in (-.055, .055): a.paint(box((.95, 2.7, z), (.5, 1.3, .055), .01), 'stripe', .012)
f = m.seg('ForeR', 'ArmR', (.70, 2.34, 0), 330)
f.add(ball((.70, 2.34, 0), .185), 'suit').add(cap((.70, 2.34, 0), (.72, 1.86, -.03), .18, .21), 'suit', .05)
f.cut(around(prism([(-.08, 1.6), (.08, 1.6), (0, 1.92)], -.5, 0, .01), 6).move(.72, 0, -.03), 'suit2', .01)
f.add(cap((.71, 2.1, -.02), (.72, 1.5, -.05), .115, .12), 'skin', .02); hand(f, .72, 1.42, -.07)
for z in (-.055, .055): f.paint(box((.97, 2.1, z), (.4, 1.0, .055), .01), 'stripe', .012)

b = m.seg('ArmL', 'Torso', (-.55, 3.12, -.02), 380)
b.add(ball((-.56, 3.11, -.02), .25), 'suit').add(cap((-.57, 3.08, -.02), (-.62, 2.80, 0), .22, .24), 'suit', .08)
b.cut(around(prism([(-.09, 2.4), (.09, 2.4), (0, 2.78)], -.5, 0, .01), 6).move(-.63, 0, 0), 'suit2', .01)
b.add(cap((-.59, 2.95, -.02), (-.70, 2.34, .04), .125, .115), 'skin', .02)
lo = Seg('x', None, (0, 0, 0), 0, 0, None, 0); lo.add(cap((-.70, 2.34, .04), (-.72, 1.6, .02), .12, .11), 'skin'); hand(lo, -.72, 1.45, 0)
lo.add(ring((-.715, 1.74, .02), .12, .07, squash=1.9), 'band', .01)
for op in lo.ops: b.add(op[1].rot(38, 0, 0, (-.70, 2.34, .04)), op[2], op[3] or .04)
b.paint(only(b, spots(3, .2, 9), 'skin'), 'skin2', amount=.6)

# --- legs with knees. Right: whole track pants and a running shoe. Left: torn at the knee, bare foot
def leg(side, sx):
    s = lambda x, y, z: (x * sx, y, z); bare = sx < 0
    l = m.seg('Leg' + side, 'Torso', s(.24, 2.1, .02), 140)
    l.add(cap(s(.24, 2.05, .02), s(.27, 1.18, -.03), .24, .185), 'suit')
    k = m.seg('Shin' + side, 'Leg' + side, s(.27, 1.16, -.03), 290)
    if bare:
        l.cut(around(prism([(-.08, .8), (.08, .8), (0, 1.32)], -.5, 0, .01), 6).move(*s(.27, 0, -.03)), 'suit2', .01)
        l.add(cap(s(.26, 1.5, 0), s(.27, 1.16, -.03), .125, .135), 'skin', .02)
        k.add(ball(s(.27, 1.16, -.04), .14), 'skin').add(cap(s(.27, 1.1, -.03), s(.27, .25, .05), .115, .09), 'skin', .06).add(egg(s(.27, .85, .05), (.12, .25, .12)), 'skin', .08)
        k.add(egg(s(.27, .13, -.12), (.17, .13, .36)), 'skin', .1)
        for i, x in enumerate((.15, .25, .34, .42)): k.add(ball(s(x, .085, -.44 + .035 * i), .078 - .006 * i), 'skin', .03)
        k.add(ring(s(.27, .42, .035), .09, .055, squash=1.6), 'bib', .02).add(ring(s(.27, .55, .03), .092, .05, squash=1.6).rot(0, 0, 14, s(.27, .55, .03)), 'bib', .02)
        k.paint(only(k, spots(3, .2, 2), 'skin'), 'skin2', amount=.6)
    else:
        k.add(ball(s(.27, 1.16, -.03), .185), 'suit').add(cap(s(.27, 1.14, -.03), s(.27, .5, .03), .18, .21), 'suit', .05)
        k.cut(cyl(s(.27, .1, .03), s(.27, .42, .03), .5), 'suit2', .02).add(cyl(s(.27, .30, .04), s(.27, .55, .04), .13), 'stripe', .01)
        k.add(box(s(.27, .19, -.10), (.36, .27, .74), .13), 'shoe', .05).add(cap(s(.27, .28, .08), s(.27, .34, .1), .16), 'shoe', .06)
        k.add(box(s(.27, .055, -.12), (.41, .11, .84), .05), 'lace', .01).add(box(s(.27, .12, -.12), (.40, .05, .82), .02), 'sole', .01)
        for z in (-.16, -.28): k.add(box(s(.27, .335 - (-.12 - z) * .25, z), (.24, .04, .06), .015), 'sole', .01)
        k.paint(prism([(-.25, .2), (-.12, .2), (.06, .36), (-.04, .36)], -2, 2, .01, 'zy'), 'sole', .012)
    for q in (l, k):
        if not (bare and q is k):
            for z in (-.05, .05): q.paint(box(s(.55, 1.1, z), (.42, 1.9 if q is l else 1.2, .05), .01), 'stripe', .012)
leg('R', 1); leg('L', -1)
LEGS = dict(LegR=dict(shin='ShinR', sole=[(.27, 0, -.32), (.27, 0, -.52), (.27, 0, .28)], reach=.12), LegL=dict(shin='ShinL', sole=[(-.27, 0, -.32), (-.27, 0.03, -.5), (-.27, 0, .2)], reach=.12))

# --- clips
def still(pr=(.30, 0, -.45, -6), pl=(-.30, 0, .55, 12)): return lambda n, t: pr if n == 'LegR' else pl
I = {'Torso': (-24, 6, 0, 0, -.30, 0), 'Head': (22, -4, -6), 'ArmR': (34, 0, 10), 'ForeR': (66, 0, 0), 'ArmL': (-6, 0, -14)}
def clip(name, dur, keys, feet=still(), n=12, loop=False, events=None, spans=None):
    out = list(keys)
    for t0, t1, k in spans or [(0, dur, n)]: out += [x for x in plant(m, dur, keys, feet, LEGS, k, loop, t0=t0, t1=t1) if x not in out]
    m.clip(name, dur, out, loop=loop, events=events)
# twitchy panting: ready to sprint
clip('idle', 2.0, [(0, 'spline', I), (.25, 'spline', {'Torso': (-27, 4, 0, 0, -.35, 0)}), (.5, 'spline', {'Torso': (-23, 4, 1, 0, -.29, 0), 'Head': (18, 10, 8), 'ArmL': (4, 0, -18)}), (.75, 'spline', {'Torso': (-27, 2, 0, 0, -.35, 0), 'ArmR': (44, 0, 8)}),
    (1.0, 'spline', {'Torso': (-23, 0, -1, 0, -.29, 0), 'Head': (26, -16, 10), 'ForeR': (80, 0, 0)}), (1.12, 'spline', {'Head': (20, 14, -16)}), (1.25, 'spline', {'Torso': (-27, 2, 0, 0, -.35, 0), 'Head': (26, 6, -4)}), (1.5, 'spline', {'Torso': (-23, 4, 0, 0, -.29, 0), 'ArmL': (-12, 0, -12)}), (1.75, 'spline', {'Torso': (-27, 5, 0, 0, -.35, 0)}), (2.0, 'spline', I)], still(), 16, True)
D = .58
R0 = {'Torso': (-36, 17, 5, 0, -.14, 0), 'Head': (33, -14, -5), 'ArmR': (-58, 0, 14), 'ForeR': (84, 0, 0), 'ArmL': (58, 0, -8)}
R1 = {'Torso': (-40, -17, -5, 0, -.14, 0), 'Head': (37, 13, 7), 'ArmR': (52, 0, 6), 'ForeR': (96, 0, 0), 'ArmL': (-62, 0, -22)}
gr, gl = gait(D, 17, .24, .95, 0., .12, .22, 1), gait(D, 17, .24, .85, .5, -.12, .22, 1)
clip('walk', D, [(0, 'spline', R0), (.10, 'spline', {'Torso': (-42, 6, 4, .03, -.26, 0)}), (.20, 'spline', {'Torso': (-36, -9, -1, 0, .12, 0), 'Head': (24, 6, 2)}), (.29, 'spline', R1),
    (.39, 'spline', {'Torso': (-45, -6, -4, -.03, -.28, 0)}), (.49, 'spline', {'Torso': (-38, 9, 1, 0, .10, 0), 'Head': (26, -6, 0)}), (D, 'spline', R0)], lambda n, t: gr(t) if n == 'LegR' else gl(t), 16, True, {'step': .02, 'step2': .31})

# leaping double claw: crouch, bound, rake down across the body
def lunge(n, t):
    u = clamp((t - .16) / .16, 0, 1); b = clamp((t - .48) / .24, 0, 1); go = u * u * (3 - 2 * u) - b * b * (3 - 2 * b); up = math.sin(math.pi * u) * .4 + math.sin(math.pi * b) * .2
    return (.30, up, -.45 - .75 * go, -6) if n == 'LegR' else (-.30, .35 * math.sin(math.pi * u) * 0, .55, 12)
clip('attack', .75, [(0, 'spline', I), (.18, 'out', {'Torso': (-6, 28, 6, 0, -.42, .22), 'Head': (12, -24, 0), 'ArmR': (168, 0, 24), 'ForeR': (62, 0, 0), 'ArmL': (-70, 0, -30)}),
    (.23, 'linear', {'Torso': (-4, 31, 6, 0, -.40, .24)}), (.33, 'in', {'Torso': (-46, -26, -8, 0, -.50, -.55), 'Head': (40, 20, -6), 'ArmR': (42, 0, -22), 'ForeR': (24, 0, 0), 'ArmL': (64, 0, 6)}),
    (.44, 'out', {'Torso': (-52, -34, -10, 0, -.56, -.60), 'Head': (44, 24, -10), 'ArmR': (4, 0, -30), 'ArmL': (84, 0, 14)}), (.75, 'smooth', I)], lunge, 16, events={'hit': .32})
clip('hit', .3, [(0, 'spline', I), (.07, 'out', {'Torso': (6, -16, 8, 0, -.24, .22), 'Head': (34, 18, 12), 'ArmR': (70, 0, 44), 'ForeR': (40, 0, 0), 'ArmL': (40, 0, -50)}), (.3, 'smooth', I)], n=6)
# shot mid-stride: trips, dives on the chin, skids, legs whip up behind
clip('death', 1.2, [(0, 'spline', I), (.09, 'out', {'Torso': (2, -20, 8, 0, -.05, .1), 'Head': (36, 16, 10), 'ArmR': (110, 0, 50), 'ForeR': (30, 0, 0), 'ArmL': (90, 0, -60)}),
    (.22, 'linear', {'LegR': (28, 0, 4), 'ShinR': (-70, 0, 0), 'LegL': (-10, 0, -4), 'ShinL': (-60, 0, 0)}),
    (.40, 'in', {'Torso': (-80, 8, 4, 0, -1.66, -.9), 'Head': (46, -8, 6), 'ArmR': (150, 0, 34), 'ForeR': (24, 0, 0), 'ArmL': (140, 0, -40), 'LegR': (-22, 0, 6), 'ShinR': (-74, 0, 0), 'LegL': (-16, 0, -8), 'ShinL': (-100, 0, 0)}),
    (.54, 'out', {'Torso': (-84, 12, 6, 0, -1.55, -1.35), 'Head': (30, 20, 16), 'LegR': (-4, 0, 9), 'ShinR': (-40, 0, 0), 'LegL': (6, 0, -10), 'ShinL': (-52, 0, 0)}),
    (.70, 'in', {'Torso': (-79, 13, 4, 0, -1.72, -1.5), 'Head': (16, 34, 10), 'ArmR': (166, 0, 40), 'ArmL': (120, 0, -52), 'LegR': (-9, 0, 9), 'ShinR': (-4, 0, 0), 'LegL': (-9, 0, -11), 'ShinL': (-12, 0, 0)}),
    (.86, 'linear', {'Torso': (-79, 13, 4, 0, -1.72, -1.5)}), (1.2, 'in', {'Torso': (-79, 13, 4, 0, -3.9, -1.5)})], spans=[(0, 0, 0)], events={'fall': .4})
clip('spawn', .9, [(0, 'hold', {'Torso': (-8, -30, 0, 0, -6.1, 0), 'Head': (-20, 0, 0), 'ArmR': (172, 0, 8), 'ForeR': (12, 0, 0), 'ArmL': (150, 0, -10), 'LegR': (0, 0, 0), 'ShinR': (0, 0, 0), 'LegL': (0, 0, 0), 'ShinL': (0, 0, 0)}),
    (.28, 'out', {'Torso': (-18, 16, 5, 0, -2.7, 0), 'Head': (30, -10, 10), 'ArmR': (160, 0, 26), 'ForeR': (40, 0, 0), 'ArmL': (110, 0, -24), 'LegR': (0, 0, 0), 'ShinR': (0, 0, 0), 'LegL': (0, 0, 0), 'ShinL': (0, 0, 0)}),
    (.55, 'out', {'Torso': (-10, -10, -4, 0, .75, 0), 'Head': (26, 8, -10), 'ArmR': (100, 0, 40), 'ForeR': (60, 0, 0), 'ArmL': (60, 0, -46), 'LegR': (60, 0, 5), 'ShinR': (-95, 0, 0), 'LegL': (20, 0, -8), 'ShinL': (-80, 0, 0)}),
    (.72, 'in', {'Torso': (-34, 4, 2, 0, -.55, 0), 'Head': (34, 0, 0)}), (.9, 'smooth', I)], spans=[(.70, .9, 5)], events={'burst': .16})

if __name__ == '__main__': main(m)
