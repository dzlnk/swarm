from firekit import *

m = Monster('MagmaBrute', 9, dict(rock='#85747f', rock2='#5a485c', rock3='#a8959b', lava='#ff7a1c', lava2='#c9360f', fire='#ffd84a', cloth='#b0232a', cloth2='#6d1220', gold='#f0b23c', gem='#a24bf0', gem2='#6c26b8',
    tooth='#e9d6b4', chain='#5c5866'))
def rock(c, size, rx=0, ry=0, rz=0, r=.22, n=.05, sd=1):
    """Chipped boulder plate."""
    return box(c, size, r).rot(rx, ry, rz, c).displace(noise(1.6, 1, sd), n)
def heat(seg, core, reach=.34, amt=.95):
    """Rock glows where it is close to the molten core."""
    seg.paint(lambda P: clamp(1 - core(P) / reach, 0, 1) ** 1.4, 'lava2', amount=amt); seg.paint(lambda P: clamp(1 - core(P) / (reach * .45), 0, 1), 'lava')
def crystal(a, b, r): return cone(a, tuple(v3(a) + (v3(b) - v3(a)) * .72), r * .8, r, .02).join(cone(tuple(v3(a) + (v3(b) - v3(a)) * .70), b, r, .03, .02), 0)

# --- torso: molten core inside a cage of boulders
core = egg((0, 5.0, .0), (1.62, 1.75, 1.18)).join(egg((0, 6.0, -.1), (1.75, .95, 1.10)), .4)
t = m.seg('Torso', None, (0, 2.9, 0), 620)
t.add(core.grow(-.10), 'lava'); t.add(rock((0, 3.05, 0), (2.6, 1.15, 1.8), 0, 0, 2, .40), 'rock', .05)
plates = [rock((.98, 5.98, -.92), (1.72, 1.30, .85), 8, -14, -8, .28, sd=2), rock((-.92, 5.92, -.92), (1.62, 1.42, .85), 8, 14, 10, .28, sd=3),       # chest
    rock((.52, 4.72, -1.05), (1.02, .88, .60), -4, -10, 6, .2, sd=4), rock((-.60, 4.66, -1.02), (1.06, .80, .60), -4, 12, -8, .2, sd=5),            # belly
    rock((.06, 3.86, -.92), (1.60, .62, .66), -8, 0, -3, .2, sd=6), rock((1.40, 4.62, -.18), (.72, 1.35, 1.30), 0, 0, 6, .24, sd=7), rock((-1.42, 4.55, -.10), (.70, 1.25, 1.35), 0, 0, -8, .24, sd=8),
    rock((0, 6.62, .15), (2.9, .95, 1.75), 6, 0, -2, .35, sd=9), rock((.72, 5.55, .92), (1.55, 1.60, .85), -6, 10, 5, .3, sd=10), rock((-.82, 5.50, .92), (1.50, 1.45, .85), -6, -10, -7, .3, sd=11), rock((0, 4.12, .85), (1.9, 1.0, .75), 8, 0, 3, .28, sd=12)]
for i, p in enumerate(plates): t.add(p, 'rock' if i not in (3, 5, 9) else 'rock2', .02)
for a, b, r in (((-.75, 6.7, .75), (-1.25, 8.05, 1.25), .32), ((-.25, 6.8, .85), (-.35, 7.75, 1.45), .24), ((-1.15, 6.3, 1.0), (-1.85, 7.05, 1.65), .22)): t.add(crystal(a, b, r), 'gem', .02)
t.add(ring((0, 3.38, 0), 1.0, .14).rot(0, 0, 0), 'chain', .02) if 0 else None
# torn war banner tied round the hips
belt = box((0, 3.36, 0), (2.96, .36, 2.16), .17).displace(stripes(1.4, 'x', .5), .02); t.add(belt, 'gold', .02)
ban = prism([(-.62, 3.4), (.62, 3.4), (.66, 1.75), (.36, 2.05), (.14, 1.45), (-.16, 1.95), (-.40, 1.60), (-.64, 2.0)], -1.18, -1.06, .03).rot(4, 0, 0, (0, 3.4, -1.1)); t.add(ban, 'cloth', .02)
fl = prism([(0, 3.05), (.12, 2.78), (.30, 2.88), (.26, 2.45), (0, 2.24), (-.26, 2.45), (-.30, 2.88), (-.12, 2.78)], -1.40, -.8, .01).rot(4, 0, 0, (0, 3.4, -1.1)); t.paint(fl, 'gold', .02)
sk = off(ban, belt, *[cap(a, b, r + .16) for a, b, r in (((-.75, 6.7, .75), (-1.25, 8.05, 1.25), .32), ((-.25, 6.8, .85), (-.35, 7.75, 1.45), .24), ((-1.15, 6.3, 1.0), (-1.85, 7.05, 1.65), .22))])
t.paint(masks(noise(1.1, 2, 4), sk), 'rock2', amount=.55); t.paint(masks(noise(1.3, 2, 14), sk, grad('y', 5.5, 7)), 'rock3', amount=.6); heat(t, core, .30)
g = m.seg('Lava', 'Torso', (0, 5, 0), 150, glow='#ff6a1a'); g.add(core.grow(.03), 'lava')

# --- head: anvil brow, stone underbite, crown of frozen flames
h = m.seg('Head', 'Torso', (0, 6.75, -.75), 650)
h.add(rock((0, 7.52, -1.10), (1.85, 1.30, 1.55), 0, 0, 0, .42, .04, 3), 'rock')
h.add(cap((0, 6.7, -.7), (0, 7.2, -.9), .62), 'rock2', .1)
h.cut(box((0, 7.02, -1.75), (1.45, .60, 1.0), .12), 'cloth2', .03)
brow = rock((.02, 7.82, -1.80), (1.75, .42, .62), 14, 0, -4, .14, .03, 5); 
for s in (-1, 1): h.cut(egg((.42 * s, 7.55, -1.95), (.33, .22, .34)), 'cloth2', .04)
h.add(brow, 'rock2', .03).add(rock((0, 7.42, -1.98), (.34, .42, .34), 10, 0, 4, .10, .02), 'rock', .03)
jaw = rock((0, 6.66, -1.50), (1.95, .62, 1.55), 5, 0, 3, .20, .04, 6); h.add(jaw, 'rock3', .02)
for s in (-1, 1): h.add(rock((.90 * s, 7.02, -1.12), (.36, .85, .80), 0, 0, -6 * s, .13, .02), 'rock2', .03)
teeth = [((-.70, 6.90, -2.10), (-.76, 7.42, -2.16), .20), ((-.28, 6.92, -2.16), (-.28, 7.16, -2.18), .15), ((.12, 6.94, -2.16), (.12, 7.18, -2.18), .15), ((.66, 6.94, -2.08), (.74, 7.62, -2.16), .23)]
for a, b, r in teeth: h.add(cone(a, b, r, .04, .03), 'tooth', .02)
flame = lambda l, w: prism([(-w, 0), (w, 0), (w * 1.15, l * .30), (w * .45, l * .62), (w * .70, l), (-w * .35, l * .72), (-w * 1.05, l * .34)], -.13, .13, .06)
crown = []
for a, l, w in ((0, 1.05, .30), (42, .78, .25), (-42, .84, .25), (88, .66, .24), (-88, .62, .24), (140, .74, .26), (-140, .70, .26)):
    crown.append(flame(l, w).rot(12, 0, 0).move(0, 8.02, -.68).rot(0, a, 0).move(0, 0, -1.02))
crown = union(*crown)
h.add(crown, 'rock2', .03)
h.paint(masks(noise(1.4, 2, 4), off(crown, *[cap(a, b, r + .05) for a, b, r in teeth])), 'rock3', amount=.45)
h.paint(masks(grad('y', 8.15, 8.55), lambda P: (crown(P) < .03) * 1.), 'lava2'); h.paint(masks(grad('y', 8.35, 8.75), lambda P: (crown(P) < .03) * 1.), 'lava'); h.paint(masks(grad('y', 8.6, 9.0), lambda P: (crown(P) < .03) * 1.), 'fire')
lava(h, .75, .07, 5, masks(off(jaw, crown, brow, *[cap(a, b, r + .05) for a, b, r in teeth]), grad('z', -1.6, -1.2)))
e = m.seg('Eyes', 'Head', (0, 7.5, -1.8), 120, glow='#ffc02e')
for s, r in ((-1, .22), (1, .19)): e.add(ball((.42 * s, 7.54, -1.82), r).meet(half((-.5 * s, 1, 0), (7.64 - .21) / 1.118), .02), 'fire')
e.add(box((0, 6.98, -1.50), (1.30, .34, .5), .10), 'fire')

# --- right arm: the big molten fist
a = m.seg('ArmR', 'Torso', (2.0, 6.25, 0), 240)
a.add(cap((2.0, 6.25, 0), (2.62, 4.6, 0), .55, .50), 'lava'); up = cap((2.0, 6.25, 0), (2.62, 4.6, 0), .58, .53)
a.add(rock((2.25, 6.42, 0), (1.75, 1.35, 1.75), 0, 8, -16, .42, .06, 21), 'rock', .02).add(rock((2.62, 5.42, -.12), (1.15, .85, 1.25), 0, 0, 14, .28, .05, 22), 'rock2', .02)
a.add(cone((2.55, 6.95, .1), (3.0, 7.75, .2), .34, .05, .04), 'rock3', .05).add(cone((2.95, 6.55, -.2), (3.55, 7.0, -.25), .27, .04, .04), 'rock3', .05); a.paint(noise(1.2, 2, 3), 'rock3', amount=.45); heat(a, up, .3)
f = m.seg('ForeR', 'ArmR', (2.68, 4.55, 0), 480)
fist = egg((2.92, 2.28, -.18), (1.06, 1.02, 1.08)); arm = cap((2.68, 4.55, 0), (2.85, 3.0, -.1), .50, .62)
f.add(arm, 'lava').add(fist.grow(-.08), 'lava', .1)
f.add(rock((2.98, 3.92, .02), (1.30, 1.05, 1.40), 0, 0, 5, .3, .05, 23), 'rock', .02).add(rock((2.55, 3.62, -.28), (.80, .8, 1.0), 0, 0, 0, .22, .05, 24), 'rock2', .02)
C = (2.92, 0, -.18)                                                                       # armour of the fist: two rows of plates with fire between
for k in range(5): f.add(rock((2.92, 2.62, -1.10), (.98, .84, .42), -8, 0, 5 * (k % 2) - 2, .13, .03, 25 + k).rot(0, 12 + 72 * k, 0, C), 'rock' if k % 2 else 'rock2', .02)
for k in range(4): f.add(rock((2.92, 1.62, -.84), (.94, .62, .42), 40, 0, 4 - 8 * (k % 2), .12, .03, 35 + k).rot(0, 40 + 90 * k, 0, C), 'rock', .02).add(cone((2.92, 1.62, -.98), (2.92, 1.40, -1.32), .17, .04, .03).rot(0, 40 + 90 * k, 0, C), 'rock3', .02)
f.paint(noise(1.2, 2, 8), 'rock3', amount=.45); heat(f, union(fist, arm), .34)
q = m.seg('Fist', 'ForeR', (2.9, 2.3, -.2), 120, glow='#ff7a1c'); q.add(fist.grow(.02), 'lava')

# --- left arm: smaller, one piece, bent, with a snapped chain
l = m.seg('ArmL', 'Torso', (-1.95, 6.2, 0), 380)
bone = tube([(-1.95, 6.2, 0), (-2.55, 4.75, .12), (-2.55, 3.45, -.35)], [.48, .42, .40]); l.add(bone, 'lava')
l.add(rock((-2.12, 6.28, 0), (1.45, 1.15, 1.5), 0, -8, 14, .38, .06, 31), 'rock', .02).add(rock((-2.50, 5.20, .05), (.98, .95, 1.05), 0, 0, -16, .26, .05, 32), 'rock2', .02)
l.add(rock((-2.60, 4.05, -.14), (1.08, 1.05, 1.12), -14, 0, 0, .28, .05, 33), 'rock', .02).add(ring((0, 0, 0), .56, .13).rot(-14, 0, 0).move(-2.60, 3.62, -.26), 'chain', .02)
l.add(ring((-3.2, 3.42, -.22), .20, .075, 'z'), 'chain', .01).add(ring((-3.25, 3.10, -.22), .20, .075, 'x'), 'chain', .01)
l.add(rock((-2.56, 2.98, -.42), (.92, .80, .98), -8, 0, 0, .26, .04, 34), 'rock2', .02)
for z in (-.80, -.42, -.04): l.add(rock((-2.62, 2.42, z - .05), (.42, .72, .34), 0, 0, 10, .13, .02, 35), 'rock', .02)
l.add(rock((-2.12, 2.72, -.74), (.34, .66, .36), 10, 0, 16, .12, .02, 36), 'rock', .02)
l.paint(masks(noise(1.2, 2, 5), off(ring((-3.2, 3.3, -.22), .2, .3, 'z'))), 'rock3', amount=.45); heat(l, bone, .22)

# --- legs: short pillars
def leg(name, sx, sd):
    l = m.seg(name, 'Torso', (.95 * sx, 2.85, 0), 215); s = lambda x, y, z: (x * sx, y, z); c = cap(s(.95, 2.75, 0), s(1.06, .7, .05), .52, .46); l.add(c, 'lava')
    l.add(rock(s(1.02, 2.22, -.02), (1.32, 1.05, 1.38), 0, 0, 4 * sx, .34, .05, sd), 'rock', .02).add(rock(s(1.08, 1.10, .02), (1.22, .85, 1.22), 0, 6 * sx, -3 * sx, .26, .05, sd + 1), 'rock2', .02)
    l.add(rock(s(1.10, .36, -.18), (1.52, .72, 1.95), 0, -4 * sx, 0, .2, .03, sd + 2).meet(half((0, -1, 0), 0), .03), 'rock', .02)
    for x in (.62, 1.1, 1.56): l.add(rock(s(x, .24, -1.12), (.42, .46, .46), 0, 0, 0, .12, .02, sd).meet(half((0, -1, 0), 0), .03), 'rock3', .02)
    if sx > 0: l.add(rock(s(1.08, 1.68, -.66), (.85, .72, .32), -8, 0, 6, .12, .03, 44), 'rock3', .02)
    l.paint(noise(1.2, 2, sd), 'rock3', amount=.4); heat(l, c, .28)
leg('LegR', 1, 41); leg('LegL', -1, 51)

# --- clips -----------------------------------------------------------------------------------
P = lambda torso, r=(0, 0), l=(0, 0), **k: {'Torso': torso, 'LegR': plant(m, torso, 'LegR', *r, x=.12, tip=-5 * r[0], heel=.75, toe=-1.2), 'LegL': plant(m, torso, 'LegL', *l, x=-.12, tip=-5 * l[0], heel=.75, toe=-1.2), **k}
I = P((-6, 0, -3, 0, -.06, 0), (.15, 0), (-.25, 0), Head=(4, 5, 3), ArmR=(10, 0, 5), ForeR=(14, 0, 0), ArmL=(14, 0, -10))
m.clip('idle', 3.0, [(0, 'spline', I), (.9, 'spline', P((-10, 3, -4, 0, -.18, 0), (.15, 0), (-.25, 0), Head=(9, -5, 4))), (1.2, 'spline', dict(ArmR=(5, 0, 8), ForeR=(20, 0, 0), ArmL=(20, 0, -14))),
    (1.9, 'spline', P((-4, -3, -1, 0, -.02, 0), (.15, 0), (-.25, 0), Head=(0, -9, -3))), (2.2, 'spline', dict(ArmR=(14, 0, 3), ForeR=(9, 0, 0), ArmL=(9, 0, -7))), (3.0, 'spline', I)], loop=True)
D, N, S = 1.7, 16, 1.95; keys = []
def pound(u): u %= 1; return math.exp(-((u - .055) / .05) ** 2)            # weight drops just after each footfall
for i in range(N + 1):
    u = i / N; dip = pound(u) + .8 * pound(u + .5)
    to = (-12 - 6 * dip, 13 * wave(u, 1, .02), -7 * math.sin(2 * math.pi * u), .22 * math.sin(2 * math.pi * u), -.30 - .20 * wave(u, 2, .05) - .10 * dip, 0)
    keys.append((D * u, 'spline', P(to, stride(u, S, .75, .52), stride(u + .5, S, .6, .52), Head=(9 + 7 * dip, -10 * wave(u, 1, .05), 5 * math.sin(2 * math.pi * (u - .06))),
        ArmR=(12 - 30 * wave(u, 1, .07), 0, 7 + 4 * math.sin(2 * math.pi * u)), ForeR=(22 - 16 * wave(u, 1, .14), 0, 0), ArmL=(14 + 28 * wave(u, 1, .06), 0, -12 + 4 * math.sin(2 * math.pi * u)))))
m.clip('walk', D, keys, loop=True, events={'step': .04, 'step2': .89})
m.clip('attack', .9, [(0, 'spline', I),
    (.14, 'smooth', P((-14, -8, -2, 0, -.30, .05), (.1, 0), (-.3, 0), Head=(10, 6, 0), ArmR=(-14, 0, 12), ForeR=(30, 0, 0), ArmL=(-4, 0, -16))),
    (.40, 'out', P((15, -14, -4, 0, .02, .30), (-.35, 0), (.25, 0), Head=(8, 8, 0), ArmR=(152, 0, 16), ForeR=(38, 0, 0), ArmL=(140, 0, -12))),
    (.47, 'linear', P((17, -15, -4, 0, .02, .33), (-.35, 0), (.25, 0), ArmR=(158, 0, 18))),
    (.58, 'in', P((-40, 10, 5, 0, -.62, -.85), (1.5, 0), (-.5, 0), Head=(30, -8, 0), ArmR=(78, 0, -8), ForeR=(4, 0, 0), ArmL=(72, 0, 2))),
    (.66, 'out', P((-43, 12, 6, 0, -.72, -.85), (1.5, 0), (-.5, 0), Head=(22, -10, 0), ArmR=(72, 0, -10))),
    (.78, 'smooth', P((-26, 5, 2, 0, -.36, -.45), (.8, .2), (-.4, 0), Head=(14, 0, 0), ArmR=(36, 0, 2), ForeR=(16, 0, 0), ArmL=(36, 0, -6))), (.9, 'smooth', I)], events={'hit': .57})
m.clip('hit', .3, [(0, 'spline', I), (.08, 'out', P((5, 9, 1, 0, -.05, .12), (.15, 0), (-.25, 0), Head=(16, -12, -5), ArmR=(18, 0, 14), ArmL=(20, 0, -20))), (.3, 'smooth', I)])
m.clip('death', 1.4, [(0, 'spline', I),
    (.12, 'out', P((10, 9, 4, 0, -.05, .2), (.15, 0), (-.35, 0), Head=(24, -12, 6), ArmR=(30, 0, 30), ArmL=(46, 0, -34))),
    (.44, 'in', {'Torso': (-8, 4, -6, 0, -1.75, 0), 'LegR': (-74, 0, 14, 0, .2, 0), 'LegL': (-80, 0, -14, 0, .2, 0), 'Head': (-14, 4, -4), 'ArmR': (8, 0, 26), 'ForeR': (30, 0, 0), 'ArmL': (10, 0, -24)}),
    (.54, 'out', {'Torso': (-2, 4, -5, 0, -1.65, 0), 'Head': (6, 0, 6)}),
    (.86, 'in', {'Torso': (-78, 8, 4, 0, -1.55, -.9), 'LegR': (-8, 0, 12, 0, .1, 0), 'LegL': (-10, 0, -14, 0, .1, 0), 'Head': (34, 18, 0), 'ArmR': (120, 0, 44), 'ForeR': (14, 0, 0), 'ArmL': (56, 0, -52)}),
    (.94, 'out', {'Torso': (-75, 8, 4, 0, -1.42, -.92)}), (1.02, 'in', {'Torso': (-78, 8, 4, 0, -1.58, -.92), 'Head': (30, 22, 0)}), (1.08, 'linear', {'Torso': (-78, 8, 4, 0, -1.60, -.92)}), (1.4, 'in', {'Torso': (-80, 8, 4, 0, -6.8, -.92)})], events={'fall': .85})
m.clip('spawn', .9, [(0, 'hold', {'Torso': (-10, 20, 0, 0, -9.6, 0), 'Head': (-20, 0, 0), 'ArmR': (165, 0, 0), 'ForeR': (10, 0, 0), 'ArmL': (120, 0, -10), 'LegR': (0,) * 6, 'LegL': (0,) * 6}),
    (.26, 'out', {'Torso': (-14, 14, 4, 0, -5.4, 0), 'Head': (-10, 0, 0), 'ArmR': (172, 0, 4), 'ArmL': (150, 0, -10)}),
    (.40, 'in', {'Torso': (-26, 0, 0, 0, -4.4, 0), 'ArmR': (92, 0, 10), 'ArmL': (84, 0, -16), 'Head': (20, 0, 0)}),
    (.66, 'out', P((4, -4, -2, 0, .06, .05), (.15, .1), (-.25, 0), Head=(18, 4, 0), ArmR=(22, 0, 22), ForeR=(28, 0, 0), ArmL=(24, 0, -28))),
    (.76, 'in', P((-15, 0, -3, 0, -.34, 0), (.15, 0), (-.25, 0), Head=(4, 4, 0), ArmR=(8, 0, 10), ArmL=(10, 0, -14))), (.9, 'smooth', I)], events={'burst': .2})

if __name__ == '__main__': run(m)
