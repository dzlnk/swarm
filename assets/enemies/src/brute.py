from kit import *
from footik import plant, gait, only

m = Monster('Brute', 8.5, dict(skin='#9a86b5', skin2='#75609a', wound='#8e2f4a', vest='#ff8a1f', vest2='#c95f12', refl='#d9ff3f', refl2='#f4f7e6', pants='#3e4a63', pants2='#28314a',
    boot='#6b4a34', sole='#2a2730', tyre='#2c2b33', tyre2='#45434f', rim='#b9b0a4', bone='#f1e6c8', mouth='#33142a', gum='#b0506a', stitch='#2b1f33', eye='#f4f1d8', nail='#d8cda0', metal='#c3c8d2', rust='#a2502c', belt='#7a4a2a', helmet='#ffd02e', helmet2='#d99a10', wrap='#e6dcc4'))

# --- torso: a wall of shoulders over a stitched belly, open hi-vis vest, tyre as a collar
t = m.seg('Torso', None, (0, 2.75, 0), 760)
t.add(egg((0, 2.95, .05), (1.22, .78, 1.0)), 'pants')
t.add(egg((0, 3.95, -.22), (1.55, 1.35, 1.38)), 'skin', .12)
t.add(cap((-1.15, 5.55, .15), (1.15, 5.65, .15), 1.12), 'skin', .8)
t.add(egg((.62, 5.35, -.72), (.80, .62, .5)).both(), 'skin', .25)
t.add(egg((0, 6.0, .75), (1.3, .75, .7)), 'skin', .5)                                          # hump
vest = union(egg((0, 3.95, -.18), (1.66, 1.5, 1.46)), cap((-1.15, 5.55, .15), (1.15, 5.65, .15), 1.22), egg((.62, 5.35, -.72), (.88, .70, .58)).both(), egg((0, 6.0, .75), (1.38, .83, .78)), k=.8)
gap = prism([(-.62, 2.0), (.75, 2.0), (1.05, 3.8), (.62, 5.3), (.5, 7.5), (-.55, 7.5), (-.7, 5.3), (-1.0, 3.8)], -4, -.2, .05)
rag = around(prism([(-.42, 2.4), (.42, 2.4), (.1, 3.35)], -3, 0, .03), 9, start=20)
vest = vest.meet(half((0, -1, 0), -2.75), .03).cut(gap, .03).cut(rag, .03)
t.add(vest, 'vest', .02)
t.paint(only(t, box((0, 4.15, 0), (9, .36, 9), .02), 'vest', 'refl'), 'refl2').paint(only(t, box((0, 4.15, 0), (9, .16, 9), .02), 'vest'), 'refl')
for s in (1, -1): t.paint(only(t, box((1.05 * s, 5.6, 0), (.36, 2.5, 9), .02), 'vest'), 'refl2').paint(only(t, box((1.05 * s, 5.6, 0), (.16, 2.5, 9), .02), 'vest'), 'refl')
t.add(ring((0, 2.98, .03), 1.17, .16, squash=1.3), 'belt', .02).add(box((.1, 2.98, -1.12), (.62, .46, .2), .06), 'metal', .01).cut(box((.1, 2.98, -1.25), (.34, .2, .2), .03), 'belt', .01)
# stitched belly
st = [(-.52, 4.75), (-.22, 4.35), (.12, 4.0), (.36, 3.55)]; zf = lambda x, y: -.22 - 1.38 * math.sqrt(max(0, 1 - (x / 1.55) ** 2 - ((y - 3.95) / 1.35) ** 2))
t.cut(curve([(x, y, zf(x, y) - .03) for x, y in st], .07, 9), 'wound', .05)
for i in range(6):
    u = i / 5 * 2.6 + .2; j = min(int(u), 2); w = u - j; x = st[j][0] * (1 - w) + st[j + 1][0] * w; y = st[j][1] * (1 - w) + st[j + 1][1] * w
    a, b = (x - .19, y - .15), (x + .19, y + .15); t.add(curve([(a[0], a[1], zf(*a) + .02), (x, y, zf(x, y) - .07), (b[0], b[1], zf(*b) + .02)], .052, 4), 'stitch', .01)

# rebar with a lump of concrete, stuck in the left shoulder blade
t.add(curve([(-1.0, 5.9, .9), (-1.25, 7.0, 1.35), (-1.55, 7.75, 1.45)], .085, 5), 'rust', .02).add(curve([(-.7, 6.0, 1.0), (-.95, 6.9, 1.6), (-.80, 7.5, 2.0)], .085, 5), 'rust', .02)
t.add(box((-1.36, 7.25, 1.42), (.72, .6, .66), .10).rot(20, 30, 20, (-1.36, 7.25, 1.42)).displace(noise(2.2, 1, 3), .12), 'rim', .02)
# --- tyre collar with tread, worn like a necklace, plus the chain that holds it
y0 = m.seg('Tyre', 'Torso', (0, 6.05, -.2), 360)
ty = ring((0, 0, 0), 1.08, .37, squash=1.15).cut(cyl((0, -1, 0), (0, 1, 0), .83, .02), .06)
tread = around(box((1.43, 0, 0), (.22, .66, .24), .04).rot(18, 0, 0, (1.43, 0, 0)), 13)
T = lambda s: s.rot(-26, 0, 7).move(0, 6.5, -.5)
y0.add(T(ty), 'tyre').add(T(tread), 'tyre2', .02).add(T(ring((0, .33, 0), 1.0, .06)), 'refl2', .02)

# --- head: tiny, sunk between the shoulders, underbite, dented hard hat
h = m.seg('Head', 'Torso', (0, 6.35, -.35), 640)
H = lambda s: s.move(0, .02, 0)
h.add(egg((0, 7.05, -.62), (.62, .66, .64)), 'skin').add(box((0, 6.62, -.86), (1.16, .62, .92), .26), 'skin', .25)
h.add(cap((0, 6.2, -.2), (0, 6.7, -.4), .55), 'skin', .3)
h.cut(box((0, 6.78, -1.32), (.84, .24, .42), .09), 'mouth', .04)
for x, l, r in ((-.33, .36, .12), (.35, .26, .11)): h.add(curve([(x, 6.62, -1.22), (x * 1.1, 6.62 + l * .6, -1.33), (x * 1.02, 6.62 + l, -1.28)], [r, r * .8, .03], 5), 'bone', .01)
for x in (-.12, .06, .19): h.add(box((x, 6.70, -1.2), (.14, .16, .12), .03), 'bone', .01)
for x in (-.2, .0, .2): h.add(box((x, 6.87, -1.2), (.15, .13, .12), .03), 'bone', .01)
for s in (1, -1): h.cut(ball((.27 * s, 7.10, -1.20), .22), 'mouth', .05).add(ball((.27 * s, 7.10, -1.10), .2), 'eye')
h.add(egg((0, 6.98, -1.27), (.16, .13, .13)), 'skin2', .06)
h.add(cap((-.52, 7.40, -1.02), (-.03, 7.26, -1.26), .12, .10), 'skin2', .04).add(cap((.52, 7.38, -1.02), (.03, 7.26, -1.26), .12, .10), 'skin2', .04)
h.add(egg((.62, 6.98, -.55), (.12, .19, .15)).both(), 'skin', .05)
hat = egg((0, 7.52, -.60), (.80, .86, .86)).meet(half((0, -1, 0), -7.42), .03).cut(egg((.62, 8.35, -.9), (.42, .4, .4)).displace(noise(3, 1), .05), .05)
tilt = lambda s: s.rot(5, 0, -9, (0, 7.4, -.6))
h.add(tilt(hat), 'helmet', .02).add(tilt(egg((0, 7.44, -.74), (.93, .075, 1.06))), 'helmet2', .03).add(tilt(cap((0, 8.36, -.95), (0, 8.36, -.2), .10).join(cap((0, 8.36, -.2), (0, 7.75, .24), .10), .05)), 'helmet2', .04)
h.paint(only(h, spots(1.5, .25, 5), 'skin'), 'skin2', amount=.5)

e = m.seg('Eyes', 'Head', (0, 7.1, -1.2), 60, glow='#b6ff2e')
e.add(ball((-.25, 7.09, -1.27), .075), 'eye').add(ball((.24, 7.09, -1.27), .075), 'eye')

# --- arms: thin at the shoulder, monstrous at the fist
a = m.seg('ArmR', 'Torso', (1.95, 5.6, .1), 125)
a.add(egg((2.05, 5.6, .1), (.88, .92, .92)), 'skin').add(cap((2.2, 5.3, .1), (2.42, 4.0, .05), .66, .46), 'skin', .3)
f = m.seg('ForeR', 'ArmR', (2.42, 3.95, .05), 330)
f.add(ball((2.42, 4.0, .05), .64), 'skin').add(cap((2.45, 3.4, 0), (2.5, 2.45, -.1), .72, .66), 'skin', .3)
f.add(egg((2.45, 1.62, -.16), (.72, .74, .84)), 'skin', .25)
for i, z in enumerate((-.72, -.29, .14, .52)): f.add(curve([(2.72, 1.55, z), (2.86, 1.12, z * .95), (2.45, .88, z * .92), (2.12, 1.12, z * .9)], [.30, .30, .27, .22], 7), 'skin', .04)
f.add(curve([(2.1, 1.75, -.75), (1.90, 1.35, -.78), (2.05, 1.08, -.55)], [.29, .27, .23], 5), 'skin', .05)
l = m.mirror(a, 'ArmL'); g = m.mirror(f, 'ForeL', 'ArmL')
# right: spiked leather cuff; left: dirty knuckle wrap and stitches
f.add(cone((2.47, 3.45, -.02), (2.49, 2.62, -.07), .76, .72, .06), 'belt', .02)                    # spiked cuff
for y in (3.36, 2.71): f.paint(cyl((2.48, y - .05, -.04), (2.48, y + .05, -.04), 1.2), 'stitch', .02)
f.add(around(cone((.66, 0, 0), (1.12, 0, 0), .2, .02), 6, start=10).move(2.48, 3.04, -.04), 'metal', .015)
for y, r in ((2.75, .69), (2.45, .68), (2.15, .68)): g.add(ring((-2.48, y, -.08), r, .13, squash=1.5).rot(0, 0, 7 if y != 2.45 else -8, (-2.48, y, -.08)), 'wrap', .03)
for q in (a, l, f, g): q.paint(only(q, spots(1.2, .25, 9), 'skin'), 'skin2', amount=.5)
f.paint(only(f, box((2.95, 1.3, 0), (.5, .5, 3), .1), 'skin'), 'wound', .25, .45)

# --- short legs, work boots with steel caps
def leg(side, sx):
    s = lambda x, y, z: (x * sx, y, z); l = m.seg('Leg' + side, 'Torso', s(.72, 2.65, .05), 190)
    l.add(cap(s(.72, 2.55, .05), s(.80, 1.0, .02), .72, .60), 'pants')
    l.add(cap(s(.80, 1.0, .05), s(.80, .5, .05), .46), 'boot', .02)
    l.cut(around(prism([(-.2, .3), (.2, .3), (0, .98)], -1.5, 0, .02), 7, start=12).move(*s(.80, 0, .04)), 'pants2', .02)
    l.add(box(s(.80, .36, -.22), (.94, .62, 1.55), .28), 'boot', .08).add(box(s(.80, .11, -.24), (1.02, .22, 1.68), .08), 'sole', .02)
    l.add(egg(s(.80, .40, -.78), (.46, .32, .36)).meet(half((0, 0, 1), -.62), .03), 'metal', .02)
    for z in (-.34, -.52): l.add(box(s(.80, .70 + (z + .34) * .3, z), (.52, .09, .12), .03), 'wrap', .01)
    if sx > 0: l.add(box(s(.88, 1.72, -.60), (.52, .5, .14), .04).rot(0, 0, 10, s(.88, 1.72, -.6)), 'vest2', .02)
    else: l.cut(egg(s(.78, 1.62, -.62), (.3, .22, .2)).displace(noise(3, 1), .06), 'skin2', .03)
    l.paint(only(l, both_masks(noise(1.2, 2, 7), grad('y', 2.2, .8)), 'pants'), 'pants2', amount=.8)
leg('R', 1); leg('L', -1)
LEGS = {'Leg' + n: dict(sole=[(.8 * s, 0, -.15), (.8 * s, 0, -1.05), (.8 * s, 0, .56)], reach=.6) for n, s in (('R', 1), ('L', -1))}

# --- clips
def still(pr=(1.0, 0, -.35, -10), pl=(-1.0, 0, .15, 14)): return lambda n, t: pr if n == 'LegR' else pl
def clip(name, dur, keys, feet=still(), n=12, loop=False, events=None, spans=None):
    out = list(keys)
    for t0, t1, k in spans or [(0, dur, n)]: out += [x for x in plant(m, dur, keys, feet, LEGS, k, loop, t0=t0, t1=t1) if x not in out]
    m.clip(name, dur, out, loop=loop, events=events)
I = {'Torso': (-12, 5, 1, 0, -.12, .1), 'Head': (12, -5, -3), 'Tyre': (0, 0, 0), 'ArmR': (18, 0, 12), 'ForeR': (24, 0, -6), 'ArmL': (10, 0, -14), 'ForeL': (30, 0, 6)}
clip('idle', 3.0, [(0, 'spline', I), (.8, 'spline', {'Torso': (-8, 3, 0, 0, -.03, .1), 'Head': (6, 10, 5), 'ArmR': (15, 0, 17), 'ArmL': (7, 0, -19), 'Tyre': (2, 0, -1)}), (1.6, 'spline', {'Torso': (-13, -4, -2, 0, -.15, .1), 'Head': (14, -12, 8), 'ArmR': (21, 0, 11), 'ArmL': (15, 0, -12), 'ForeR': (34, 0, -6), 'Tyre': (-1, 0, 1)}),
    (2.3, 'spline', {'Torso': (-9, 0, 0, 0, -.05, .1), 'Head': (8, -14, -6), 'ArmR': (16, 0, 16), 'ArmL': (9, 0, -18)}), (3.0, 'spline', I)], n=12, loop=True)
D = 1.6
W0 = {'Torso': (-15, 13, 5, -.12, -.24, 0), 'Head': (15, -11, -3), 'ArmR': (-20, 0, 13), 'ForeR': (18, 0, -4), 'ArmL': (40, 0, -8), 'ForeL': (38, 0, 4), 'Tyre': (0, 0, 0)}
W1 = {'Torso': (-15, -13, -5, .12, -.24, 0), 'Head': (15, 11, 3), 'ArmR': (42, 0, 7), 'ForeR': (40, 0, -4), 'ArmL': (-18, 0, -14), 'ForeL': (16, 0, 4), 'Tyre': (0, 0, 0)}
gr, gl = gait(D, 7.5, .47, .75, .02, .85, .1, yaw=-6), gait(D, 7.5, .47, .7, .52, -.85, .1, yaw=8)
clip('walk', D, [(0, 'spline', W0), (.13, 'spline', {'Torso': (-19, 9, 3, .1, -.42, 0), 'Head': (8, -8, 4), 'Tyre': (4, 0, 2)}), (.42, 'spline', {'Torso': (-11, 0, -6, .32, .02, 0), 'Head': (14, 0, 7), 'Tyre': (-2, 0, -2)}), (.8, 'spline', W1),
    (.93, 'spline', {'Torso': (-19, -9, -3, -.1, -.42, 0), 'Head': (8, 8, -4), 'Tyre': (4, 0, -2)}), (1.22, 'spline', {'Torso': (-11, 0, 6, -.32, .02, 0), 'Head': (14, 0, -7), 'Tyre': (-2, 0, 2)}), (D, 'spline', W0)], lambda n, t: gr(t) if n == 'LegR' else gl(t), 20, True, {'step': .03, 'step2': .83})

# two-fist overhead smash
A0 = {'ArmR': (18, 0, 12)}
clip('attack', .9, [(0, 'spline', I), (.32, 'out', {'Torso': (14, 0, 0, 0, .02, .5), 'Head': (6, 0, 0), 'Tyre': (4, 0, 0), 'ArmR': (168, 0, -6), 'ForeR': (42, 0, -14), 'ArmL': (164, 0, 6), 'ForeL': (46, 0, 14)}),
    (.40, 'linear', {'Torso': (17, 0, 0, 0, .04, .56), 'ArmR': (174, 0, -7), 'ArmL': (170, 0, 7)}),
    (.51, 'in', {'Torso': (-44, 0, 0, 0, -.62, -.55), 'Head': (34, 0, 4), 'Tyre': (-6, 0, 0), 'ArmR': (76, 0, -14), 'ForeR': (12, 0, -10), 'ArmL': (75, 0, 14), 'ForeL': (13, 0, 10)}),
    (.58, 'out', {'Torso': (-49, 0, 0, 0, -.74, -.6), 'Tyre': (7, 0, 0), 'ArmR': (72, 0, -14), 'ArmL': (71, 0, 14)}), (.66, 'linear', {'Torso': (-47, 0, 0, 0, -.70, -.58)}), (.9, 'smooth', I)], n=18, events={'hit': .5})
clip('hit', .3, [(0, 'spline', I), (.08, 'out', {'Torso': (-1, 14, 3, 0, -.10, .25), 'Head': (22, -16, 8), 'Tyre': (5, 0, 3), 'ArmR': (28, 0, 24), 'ArmL': (30, 0, -20)}), (.3, 'smooth', I)], n=8)
# staggers, knees give way, then the whole wall comes down forward
clip('death', 1.4, [(0, 'spline', I), (.14, 'out', {'Torso': (10, -14, 6, .1, -.05, .4), 'Head': (30, 16, 10), 'ArmR': (50, 0, 46), 'ArmL': (30, 0, -44), 'Tyre': (4, 0, 4)}),
    (.42, 'smooth', {'Torso': (-4, -8, -7, -.1, -.75, .2), 'Head': (-14, 10, -8), 'ArmR': (14, 0, 24), 'ArmL': (30, 0, -20), 'ForeR': (20, 0, 0), 'ForeL': (24, 0, 0), 'LegR': (-46, 0, 8, 0, .75, .1), 'LegL': (-34, 0, -10, 0, .7, .1)}),
    (.72, 'in', {'Torso': (-76, 6, 5, 0, -1.55, -1.2), 'Head': (40, 10, 10), 'ArmR': (128, 0, 42), 'ArmL': (112, 0, -52), 'ForeR': (24, 0, 0), 'ForeL': (30, 0, 0), 'LegR': (-24, 0, 12, 0, .1, 0), 'LegL': (-18, 0, -14, 0, .1, 0)}),
    (.84, 'out', {'Torso': (-72, 6, 5, 0, -1.30, -1.3), 'Tyre': (-7, 0, 4), 'ArmR': (134, 0, 46), 'ArmL': (118, 0, -56)}), (.94, 'in', {'Torso': (-76, 7, 4, 0, -1.55, -1.35), 'Tyre': (0, 0, 0), 'Head': (30, 24, 8), 'ArmR': (124, 0, 46), 'ArmL': (108, 0, -58), 'LegR': (-10, 0, 12), 'LegL': (-10, 0, -14)}),
    (1.04, 'linear', {'Torso': (-76, 7, 4, 0, -1.55, -1.35)}), (1.4, 'in', {'Torso': (-76, 7, 4, 0, -6.6, -1.35)})], spans=[(0, .16, 3)], events={'fall': .72})
clip('spawn', .9, [(0, 'hold', {'Torso': (-6, -20, 0, 0, -10.6, 0), 'Head': (0, 0, 0), 'Tyre': (0, 0, 0), 'ArmR': (165, 0, 8), 'ForeR': (10, 0, 0), 'ArmL': (150, 0, -10), 'ForeL': (10, 0, 0), 'LegR': (0, 0, 0), 'LegL': (0, 0, 0)}),
    (.30, 'out', {'Torso': (-14, 10, 5, 0, -5.4, 0), 'Head': (22, 8, 8), 'ArmR': (150, 0, 26), 'ForeR': (24, 0, 0), 'ArmL': (96, 0, -34), 'ForeL': (30, 0, 0)}),
    (.42, 'smooth', {'Torso': (-22, 6, 3, 0, -4.9, 0), 'ArmR': (84, 0, 34), 'ArmL': (74, 0, -36), 'LegR': (0, 0, 0), 'LegL': (0, 0, 0)}),
    (.66, 'out', {'Torso': (-6, -4, -3, 0, .30, .05), 'Head': (20, -6, -8), 'ArmR': (50, 0, 40), 'ArmL': (44, 0, -44), 'Tyre': (6, 0, 0), 'LegR': (14, 0, 6), 'LegL': (-8, 0, -8)}),
    (.76, 'in', {'Torso': (-20, 2, 0, 0, -.48, .1), 'Head': (16, 0, 0), 'ArmR': (20, 0, 20), 'ArmL': (14, 0, -24), 'Tyre': (-5, 0, 0)}), (.9, 'smooth', I)], spans=[(.74, .9, 5)], events={'burst': .2})

if __name__ == '__main__': main(m)
