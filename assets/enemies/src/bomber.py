from firekit import *

m = Monster('Bomber', 5.5, dict(skin='#b9cc4e', skin2='#7f9a35', shirt='#7a43c4', shirt2='#4e2688', pants='#8e3a35', pants2='#5a2024', leather='#7a4a2c', brass='#f0b93a', red='#e23a24', red2='#9c1d1c', cream='#ffe9b8',
    eye='#fffbe8', pupil='#b3161c', mouth='#3a0d1a', tooth='#fff3cf', boot='#4a3640', sole='#c9a878', fuse='#e8c98a', lens='#b86bff', soot='#3a2a2c', sweat='#8fdcff', lava='#ff7a1c', fire='#ffd84a'))
H = (0, 1.35, 0)
# --- torso: back half of a ball; the belly is its own piece and pushes out when he is about to blow
t = m.seg('Torso', None, H, 380)
t.add(egg((0, 2.32, .02), (1.02, 1.02, .94)), 'shirt').add(egg((0, 1.52, .02), (.80, .42, .70)), 'pants', .05)
t.cut(egg((0, 2.25, -.62), (.90, .84, .62)), 'soot', .02)
t.add(cap((0, 3.1, -.06), (0, 3.42, -.14), .40, .33), 'skin', .08)
t.add(ring((0, 3.24, -.08), .42, .085, squash=1.2).rot(-8, 0, 0, (0, 3.2, 0)), 'shirt2', .03)
strap = lambda s: curve([(.44 * s, 2.55, -.90), (.50 * s, 3.05, -.62), (.48 * s, 3.30, -.05), (.44 * s, 3.05, .58), (.36 * s, 2.5, .92)], .10, 9)
for s in (1, -1): t.add(strap(s), 'leather', .01); t.add(box((.47 * s, 2.82, -.83), (.28, .24, .10), .03).rot(32, 0, 0, (.47 * s, 2.82, -.83)), 'brass', .01)
t.paint(masks(noise(1.8, 2, 3), grad('y', 2.6, 1.4), lambda P: (P[:, 2] > -.4) * 1.), 'shirt2', amount=.6)

b = m.seg('Belly', 'Torso', (0, 2.25, -.2), 460)
be = egg((0, 2.24, -.12), (1.00, .93, .98)); b.add(be.meet(half((0, 0, 1), -.16), .06), 'skin')
hem = lambda P: clamp((P[:, 1] - 2.50 - .16 * np.abs(((np.arctan2(P[:, 0], -P[:, 2]) * 2.3 + 9) % 1) * 2 - 1)) / .02, 0, 1)
b.paint(masks(hem, lambda P: (be(P) < .022) * 1.), 'shirt'); b.cut(egg((.03, 1.84, -1.02), (.07, .09, .12)), 'skin2', .05)
b.paint(masks(spots(1.9, .22, 5), lambda P: 1 - hem(P)), 'skin2', amount=.6)
band = lambda P: np.where(np.abs(P[:, 1] - 2.30) < .10, 1., 0)
b.add(be.grow(.035).meet(half((0, 1, 0), 2.41), .02).meet(half((0, -1, 0), -2.21), .02).meet(half((0, 0, 1), -.18), .02), 'leather', .01)
for i, x in enumerate((-.62, -.36, -.10, .16, .42)):                                            # dynamite
    z = float(-.12 - .98 * math.sqrt(1 - x * x)); dy = (.03, -.04, .05, -.02, .04)[i]; f = lambda q: q.rot(0, 0, -x * 14, (x, 2.3, z))
    b.add(f(cyl((x, 1.98 + dy, z - .07), (x, 2.62 + dy, z - .07), .125, .03)), 'red', .01)
    b.add(f(cyl((x, 2.24 + dy, z - .07), (x, 2.36 + dy, z - .07), .14, .02)), 'cream', .01); b.add(f(curve([(x, 2.6 + dy, z - .07), (x + .03, 2.74 + dy, z - .10), (x + .10, 2.80 + dy, z - .06)], .03, 4)), 'fuse', .01)
c = m.seg('Core', 'Torso', (0, 2.25, -.2), 90, glow='#ff7a1c'); c.add(egg((0, 2.25, -.14), (.91, .86, .84)), 'lava')

# --- head: puffed cheeks, clenched grin, terrified eyes, flying cap with goggles
h = m.seg('Head', 'Torso', (0, 3.35, -.12), 800)
h.add(egg((0, 4.12, -.26), (.76, .70, .70)), 'skin').add(egg((0, 3.80, -.36), (.82, .44, .64)), 'skin', .2)
smile = [(x, 3.70 + .13 * (abs(x) / .6) ** 2 + .02 * math.sin(x * 19), -1.03 + .42 * (abs(x) / .68) ** 2) for x in np.linspace(-.62, .62, 9)]
h.cut(tube(smile, [.14, .19, .20, .20, .20, .20, .20, .19, .14], k=.02), 'mouth', .03)
teeth = tube([(x, y, z + .17) for x, y, z in smile], [.13, .185, .195, .20, .20, .20, .195, .185, .13], k=.02); h.add(teeth, 'tooth', .01)
def gaps(P):
    x, y = P[:, 0], P[:, 1]; my = 3.70 + .13 * (np.abs(x) / .6) ** 2 + .02 * np.sin(x * 19); v = np.abs(((x / .165) % 1) - .5) * .165; v = .0825 - v
    return np.maximum(clamp((.014 - v) / .008 + .5, 0, 1), clamp((.018 - np.abs(y - my)) / .008 + .5, 0, 1)) * (teeth(P) < .02)
h.paint(gaps, 'mouth'); h.paint(lambda P: ((teeth(P) < .02) & (np.abs(P[:, 0] - .247) < .07) & (P[:, 1] > 3.72)) * 1., 'brass')           # gold tooth
h.add(egg((0, 4.00, -.98), (.13, .11, .13)), 'skin', .06)
for s, r in ((-1, .27), (1, .23)):
    h.cut(ball((.32 * s, 4.24, -.90), r * 1.06), 'skin2', .05); h.add(ball((.32 * s, 4.24, -.80), r), 'eye', .01)
    q = v3((.32 * s, 4.24, -.80)) + r * v3((-.10 * s, -.04, -.99)); h.paint(ball(tuple(q), .072 if s < 0 else .055), 'pupil', .01)
    h.add(curve([(.12 * s, 4.60, -.94), (.34 * s, 4.55, -.96), (.58 * s, 4.40, -.76)], [.075, .07, .045], 5), 'soot', .01)                 # worried brows
    h.add(egg((.80 * s, 4.02, -.22), (.10, .19, .14)), 'skin', .06)
cap_ = egg((0, 4.20, -.20), (.82, .74, .74)).meet(half((0, -1, -.55), -3.60), .03).cut(egg((0, 4.1, -.26), (.70, .66, .66)), .01); h.add(cap_, 'leather', .015)
for s in (-1, 1): h.add(egg((.76 * s, 4.02, .02), (.13, .34, .24)), 'leather', .04)
gs = lambda s, r=.2: cyl((.24 * s, 4.70, -.74), (.24 * s, 4.80, -.93), r, .03)
h.add(ring((0, 0, 0), .78, .06, squash=1.8).rot(22, 0, 0).move(0, 4.50, -.20), 'soot', .01)
for s in (-1, 1): h.add(gs(s), 'brass', .02).add(cyl((.24 * s, 4.74, -.82), (.24 * s, 4.815, -.96), .145, .03), 'lens', .005)
h.add(egg((-.66, 4.40, -.68), (.055, .11, .05)), 'sweat', .01).add(egg((.62, 4.12, -.80), (.045, .09, .04)), 'sweat', .01)
h.paint(masks(spots(2.2, .22, 8), off(teeth, cap_, *[ball((.32 * s, 4.24, -.8), .28) for s in (-1, 1)])), 'skin2', amount=.5)

# --- arms: short, plump, big hands
def arm(n):
    a = m.seg('Arm' + n, 'Torso', (.90, 2.96, -.04), 240)
    a.add(ball((.92, 2.95, -.04), .30), 'shirt').add(cap((.96, 2.92, -.04), (1.20, 2.55, -.04), .29, .30), 'shirt', .1)
    a.cut(around(prism([(-.12, 2.1), (.12, 2.1), (0, 2.46)], -.6, 0, .01), 6).rot(0, 0, 30, (0, 2.6, 0)).move(1.18, -.05, -.04), 'shirt2', .01)
    a.add(tube([(1.10, 2.7, -.04), (1.28, 2.30, -.02), (1.28, 1.92, -.16)], [.19, .19, .18]), 'skin', .02).add(egg((1.28, 1.72, -.22), (.21, .25, .28)), 'skin', .12)
    for z in (-.42, -.24, -.06): a.add(curve([(1.30, 1.62, z), (1.35, 1.42, z - .04), (1.28, 1.26, z - .06)], [.10, .095, .08], 4), 'skin', .04)
    a.add(curve([(1.20, 1.76, -.42), (1.08, 1.62, -.52), (1.06, 1.48, -.50)], [.095, .09, .075], 4), 'skin', .04); return a
aR = arm('R'); aL = arm('L'); aL = m.mirror(aL, 'ArmL')
aR.add(ring((1.28, 2.0, -.12), .20, .07, squash=1.4), 'leather', .01); aL.paint(grad('y', 1.75, 1.35), 'soot', amount=.85)              # burnt left hand

# --- legs
def leg(name, sx, bare):
    l = m.seg(name, 'Torso', (.42 * sx, 1.40, .02), 230, res=.0275); s = lambda x, y, z: (x * sx, y, z)
    l.add(cap(s(.42, 1.36, .02), s(.46, .80, .02), .38, .33), 'pants'); l.cut(around(prism([(-.14, .3), (.14, .3), (0, .72)], -.6, 0, .01), 6).move(*s(.46, 0, .02)), 'pants2', .01)
    l.add(cap(s(.46, .8, .02), s(.46, .28, .03), .19), 'skin', .02)
    if bare:
        l.add(egg(s(.46, .17, -.16), (.25, .17, .42)), 'skin', .1)
        for i, x in enumerate((.28, .43, .57)): l.add(ball(s(x, .12, -.54 + .03 * i), .12 - .01 * i), 'skin', .04)
    else: l.add(box(s(.46, .24, -.14), (.54, .40, .90), .18), 'boot', .05).add(cyl(s(.46, .30, .06), s(.46, .56, .06), .26, .05), 'boot', .03).add(box(s(.46, .06, -.15), (.58, .12, .98), .05), 'sole', .01)
    l.paint(both_masks(noise(2, 2, 7), grad('y', 1.4, .7)), 'pants2', amount=.6)
leg('LegR', 1, False); leg('LegL', -1, True)

# --- the bomb: a leaking powder keg on his back
k = m.seg('Bomb', 'Torso', (0, 3.0, .85), 400); R = lambda q: q.rot(8, 0, -7, (0, 3.3, 1.25))
keg = R(cap((0, 2.62, 1.30), (0, 3.98, 1.30), .60).meet(half((0, 1, 0), 4.36), .06).meet(half((0, -1, 0), -2.18), .06).join(egg((0, 3.28, 1.30), (.70, 1.02, .70)), .1)); k.add(keg, 'red')
for y, r in ((2.50, .64), (3.02, .71), (3.62, .71), (4.10, .62)): k.add(R(ring((0, y, 1.30), r - .02, .055, squash=1.6)), 'brass' if y in (3.02, 3.62) else 'soot', .01)
k.paint(masks(lambda P: clamp(np.sin((P[:, 0] + P[:, 1] * .9) * 9) * 4 + .5, 0, 1), grad('y', 3.70, 3.74), grad('y', 4.02, 3.98), lambda P: (P[:, 2] > .3) * 1.), 'brass')
skull = R(egg((0, 3.42, 1.98), (.27, .22, .3)).join(box((0, 3.19, 1.98), (.26, .16, .4), .04), .04)); k.paint(skull, 'cream', .015)
k.paint(R(ball((-.10, 3.41, 2.02), .075).join(ball((.10, 3.41, 2.02), .075), 0).join(box((0, 3.18, 2.0), (.03, .12, .4), .01), 0)), 'soot', .01)
k.add(R(cyl((0, 4.34, 1.30), (0, 4.50, 1.30), .17, .04)), 'soot', .02)
fuse = curve([(.12, 4.44, 1.20), (.16, 4.84, 1.18), (.44, 5.08, 1.05), (.66, 4.98, .88), (.76, 5.10, .72)], .06, 9); k.add(fuse, 'fuse', .01); k.paint(masks(stripes(5, 'x', .4), lambda P: (fuse(P) < .02) * 1.), 'leather', amount=.6)
sp = m.seg('Spark', 'Bomb', (.76, 5.10, .72), 110, glow='#ffd23c'); S0 = v3((.78, 5.16, .68))
sp.add(ball(S0, .15), 'fire')
for d in ((0, 1, 0), (.8, .55, .2), (-.75, .5, .3), (.5, -.35, -.75), (-.45, .1, -.85), (.3, .3, .9), (.75, -.5, .4)): sp.add(cone(S0, S0 + v3(d) / np.linalg.norm(d) * (.36 if d[1] == 1 else .32), .10, .012, .01), 'fire', .02)

# --- clips -----------------------------------------------------------------------------------
P = lambda torso, r=(0, 0), l=(0, 0), **k: {'Torso': torso, 'LegR': plant(m, torso, 'LegR', *r, x=.06, heel=.34, toe=-.62), 'LegL': plant(m, torso, 'LegL', *l, x=-.06, heel=.26, toe=-.62), **k}
Z = (0,) * 6; REST = dict(Belly=Z, Bomb=Z, Spark=Z, Core=Z)
I = P((-3, 0, 2, 0, -.05, 0), (.12, 0), (-.08, 0), Head=(2, 5, -4), ArmR=(34, 0, 16), ArmL=(24, 0, -22), **REST)
m.clip('idle', 2.2, [(0, 'spline', I), (.45, 'spline', P((-6, 4, -3, .05, -.10, 0), (.12, 0), (-.08, 0), Head=(8, -14, 6), ArmR=(48, 0, 10), ArmL=(34, 0, -14), Belly=(0, 0, 0, 0, -.03, -.05), Spark=(20, 90, 30))),
    (.8, 'spline', dict(Head=(12, 20, -8), Spark=(-20, 200, -20))), (1.1, 'spline', P((-1, -2, 3, -.05, -.03, 0), (.12, 0), (-.08, 0), Head=(10, 34, -6), ArmR=(26, 0, 22), ArmL=(16, 0, -28), Belly=(0, 0, 0, 0, .02, 0))),
    (1.4, 'spline', dict(Head=(14, 32, 4), Spark=(20, 290, 20))), (1.65, 'spline', P((-6, -4, -2, .04, -.11, 0), (.12, 0), (-.08, 0), Head=(0, -12, 5), ArmR=(46, 0, 12), ArmL=(40, 0, -16), Belly=(0, 0, 0, 0, -.03, -.05))),
    (2.2, 'spline', {**I, 'Spark': (0, 360, 0)})], loop=True)
D, N, S = .5, 12, .88; keys = []
for i in range(N + 1):
    u = i / N; sn = lambda n=1, g=0.: math.sin(2 * math.pi * (n * u - g))
    to = (-9 + 4 * wave(u, 2, .1), 12 * wave(u), 13 * sn(1, -.02), .10 * sn(), .02 - .17 * wave(u, 2, .06), 0)
    keys.append((D * u, 'spline', P(to, stride(u, S, .42, .40), stride(u + .5, S, .42, .40), Head=(8 - 5 * wave(u, 2, .2), -9 * wave(u), -12 * sn(1, .05)), Belly=(3 * wave(u, 2, .2), 0, -4 * sn(1, .1), 0, .06 * wave(u, 2, .25), -.03),
        Bomb=(4 * wave(u, 2, .25), 0, -6 * sn(1, .12)), Spark=(30 * sn(2), 360 * u, 0), Core=Z, ArmR=(118 + 22 * wave(u, 1, .1), 0, 34 + 16 * sn(2, .1)), ArmL=(58 + 48 * wave(u, 1, .08), 0, -36 - 12 * sn(1, .1)))))
m.clip('walk', D, keys, loop=True, events={'step': .02, 'step2': .27})
# fuse panic: looks up at the spark, flaps, shakes harder and harder, belly bursts open over the fire, hit on the last frame
at = [(0, 'spline', I), (.12, 'out', P((-16, 0, -4, 0, -.26, 0), (.2, 0), (-.2, 0), Head=(-6, 0, 6), ArmR=(20, 0, 34), ArmL=(10, 0, -40), Belly=(0, 0, 0, 0, 0, .04)))]
for i in range(10):
    x = i / 9; s = 1 if i % 2 else -1; A = .4 + x
    at.append((.24 + .62 * x, 'linear', P((2 + 7 * x, 5 * s * A, 5 * s * A, .06 * s * A, -.05 + .10 * x, 0), (.05, 0), (-.05, 0), Head=(16 + 10 * x, 14 * (1 - x) - 6 * s * A, -8 * s * A), ArmR=(158 + 6 * s, 0, 46 + 14 * s * A), ArmL=(150 - 6 * s, 0, -50 + 14 * s * A),
        Belly=(-4 * x, 0, -3 * s * A, 0, .05 * x, -.02 - .50 * x), Bomb=(-6 * x, 0, -5 * s * A, 0, .10 * x, .16 * x), Core=(0, 0, 0, 0, .02 * x, -.10 * x), Spark=(40 * s, 400 * x, 40 * s, -.10 * x, -.12 * x, 0))))
at.append((.9, 'out', P((12, 0, 0, 0, .22, 0), (.1, .05), (-.1, .05), Head=(34, 0, 0), ArmR=(150, 0, 62), ArmL=(150, 0, -62), Belly=(-6, 0, 0, 0, .08, -.62), Bomb=(-8, 0, 0, 0, .16, .24), Core=(0, 0, 0, 0, .03, -.16))))
m.clip('attack', .9, at, events={'hit': .88})
m.clip('hit', .3, [(0, 'spline', I), (.07, 'out', P((14, -10, 5, 0, -.03, .14), (.05, 0), (-.25, 0), Head=(20, 14, 8), ArmR=(70, 0, 46), ArmL=(60, 0, -50), Belly=(0, 0, 0, 0, 0, .10))), (.16, 'smooth', dict(Belly=(0, 0, 0, 0, 0, -.10))), (.3, 'smooth', I)])
m.clip('death', 1.2, [(0, 'spline', I),
    (.10, 'out', P((14, -10, 5, 0, .02, .1), (.05, 0), (-.2, 0), Head=(24, 12, 8), ArmR=(130, 0, 50), ArmL=(120, 0, -56))),
    (.42, 'in', {'Torso': (-82, 12, 6, 0, -.42, -.5), 'Head': (30, 16, 0), 'ArmR': (120, 0, 60), 'ArmL': (90, 0, -70), 'LegR': (-4, 0, 14, 0, 0, 0), 'LegL': (-10, 0, -16, 0, 0, 0), 'Belly': (0, 0, 0, 0, 0, .10), 'Bomb': (0, 0, 0)}),
    (.55, 'out', {'Torso': (-70, 10, 9, 0, -.10, -.75), 'LegR': (-34, 0, 14, 0, 0, 0), 'LegL': (-46, 0, -16, 0, 0, 0), 'Belly': (0, 0, 0, 0, 0, -.05), 'Bomb': (10, 0, 6, 0, .1, .05)}),
    (.68, 'in', {'Torso': (-84, 12, 4, 0, -.42, -.9), 'LegR': (-2, 0, 16, 0, 0, 0), 'LegL': (-6, 0, -18, 0, 0, 0), 'ArmR': (100, 0, 76), 'ArmL': (70, 0, -84), 'Bomb': (0, 0, -3), 'Head': (22, 22, 0)}),
    (.84, 'linear', {'Torso': (-84, 12, 4, 0, -.46, -.9)}), (1.2, 'in', {'Torso': (-84, 12, 4, 0, -3.9, -.9)})], events={'fall': .42})
m.clip('spawn', .9, [(0, 'hold', {'Torso': (-8, 24, 0, 0, -6.1, 0), 'Head': (-10, 0, 0), 'ArmR': (168, 0, 12), 'ArmL': (150, 0, -14), 'LegR': Z, 'LegL': Z, **REST}),
    (.34, 'out', {'Torso': (-6, -16, 10, 0, -2.6, 0), 'Head': (10, 14, -8), 'ArmR': (172, 0, 30), 'ArmL': (120, 0, -40), 'LegR': Z, 'LegL': Z}),
    (.60, 'out', {**P((8, 6, -5, 0, .42, 0), (.3, .35), (-.2, .25)), 'Head': (18, -8, 8), 'ArmR': (120, 0, 56), 'ArmL': (110, 0, -60), 'Belly': (0, 0, 0, 0, .08, 0), 'Bomb': (6, 0, 4, 0, .06, 0)}),
    (.72, 'in', P((-12, 0, 0, 0, -.24, 0), (.12, 0), (-.08, 0), Head=(-4, 0, 0), ArmR=(30, 0, 30), ArmL=(20, 0, -36), Belly=(0, 0, 0, 0, -.07, -.06), Bomb=(-4, 0, 0, 0, -.05, 0))), (.9, 'smooth', I)], events={'burst': .2})

if __name__ == '__main__': run(m)
