from kit import *
from sdf import _len
from frozen import crystal, add_ice, planted, run, euler, ICE

m = Monster('IceSpitter', 6., dict(skin='#86a6d8', skin2='#4c6bab', robe='#5a37b8', robe2='#3a2282', inner='#241652', trim='#ff9a3c', trim2='#ffd257', fur='#cfd9ea', fur2='#8f9fc4', bone='#efe3c4', bone2='#b89a6c', mouth='#141034', wrap='#d9c9a4', eye='#e8fbff', **ICE))

# --- torso: a tall narrow robe that flares at the hem, slit in front, crystals tearing out of the spine
t = m.seg('Torso', None, (0, 2.3, 0), 800)
t.add(cone((0, .98, .04), (0, 2.7, .02), .82, .45, .06), 'robe').add(egg((0, 3.2, 0), (.56, .80, .46)), 'robe', .2).add(cap((-.42, 3.72, -.02), (.42, 3.72, -.02), .26), 'robe', .15)
t.cut(cone((0, .85, .04), (0, 2.0, .03), .74, .40, .05), 'inner', .02)
t.cut(prism([(-.30, .6), (.36, .6), (.05, 2.0)], -1.4, -.2, .02), 'inner', .02)                                                    # front slit
t.cut(around(prism([(-.13, .6), (.13, .6), (.02, 1.30)], -1.3, -.3, .01), 9, (0, 0, .04), start=20), 'robe2', .01)                       # ragged hem
t.paint(lambda P: clamp(1 - np.abs(P[:, 1] - 1.52) * 16 + .3, 0, 1), 'trim').paint(lambda P: clamp(1 - np.abs(P[:, 1] - 1.38 - .05 * np.sign(np.sin(np.arctan2(P[:, 0], P[:, 2]) * 14))) * 30, 0, 1), 'trim2')
t.add(ring((0, 2.62, .02), .47, .085, squash=1.3), 'trim', .02).add(ball((.12, 2.62, -.50), .12), 'trim2', .02)
for x, l in ((.05, .62), (.20, .46)): t.add(cap((x, 2.58, -.53), (x * 1.3, 2.58 - l, -.60), .05, .07), 'trim', .02)
for i in range(9):                                                                                                                 # fur mantle
    a = 2 * math.pi * i / 9; x, z = .55 * math.sin(a), .42 * math.cos(a); t.add(cap((x * .8, 3.92, z * .8), (x * 1.32, 3.56 - .07 * (i % 2), z * 1.30), .21, .10), 'fur' if i % 2 else 'fur2', .06)
for x, l in ((-.24, .22), (0, .30), (.24, .22)): t.add(cone((x, 3.52 - .10 * (x == 0), -.56), (x, 3.30 - .10 * (x == 0) - l + .1, -.58), .075, .012, .01), 'bone', .01)      # tooth necklace
t.add(curve([(-.42, 3.68, -.44), (0, 3.46, -.58), (.42, 3.68, -.44)], .035, 6), 'bone2', .01)
for a, b, r in (((.05, 3.5, .2), (.22, 5.25, 1.12), .25), ((-.18, 3.2, .25), (-.62, 4.35, 1.12), .19), ((.2, 2.95, .25), (.62, 3.75, 1.10), .17), ((0, 2.6, .28), (-.1, 2.95, 1.05), .14)): add_ice(t, a, b, r)
t.paint(both_masks(noise(1.6, 2, 4), grad('y', 2.6, 1.4)), 'robe2', amount=.8)

# --- head: gaunt face in a deep hood with reindeer antlers, jaw hanging open round a glowing crystal
h = m.seg('Head', 'Torso', (0, 3.95, -.05), 900)
h.add(cap((0, 3.8, -.02), (0, 4.3, -.12), .24), 'skin')
h.add(egg((0, 4.78, -.05), (.66, .74, .66)), 'robe').add(curve([(0, 5.25, .1), (0, 5.42, .48), (.06, 5.26, .82)], [.36, .22, .06], 6), 'robe', .15)
h.cut(egg((0, 4.70, -.72), (.47, .62, .50)), 'inner', .04)
h.add(egg((0, 4.82, -.42), (.45, .45, .42)), 'skin', .02).add(egg((0, 4.38, -.52), (.30, .40, .30)), 'skin', .15)                             # long skull and jaw
for i in range(13):
    a = 2 * math.pi * i / 13; x, y = math.sin(a), math.cos(a); h.add(cap((.50 * x, 4.72 + .64 * y, -.50), (.60 * x, 4.72 + .74 * y, -.60), .115, .09), 'trim' if i % 2 else 'trim2', .02)
h.add(cap((-.32, 5.00, -.78), (-.06, 4.90, -.86), .09).both(), 'skin2', .05)
for s in (-1, 1):
    h.cut(egg((.19 * s, 4.82, -.86), (.135, .12, .16)), 'mouth', .04); h.cut(egg((.31 * s, 4.50, -.72), (.09, .17, .12)), 'skin2', .06)
h.add(cone((0, 4.90, -.80), (0, 4.62, -1.02), .055, .085, .03), 'skin', .06)                                                            # long nose
h.cut(egg((0, 4.33, -.82), (.17, .23, .26)), 'mouth', .03)
for x, y, l in ((-.10, 4.53, -.13), (.10, 4.53, -.13), (-.09, 4.14, .10), (.09, 4.14, .12)): h.add(cone((x, y, -.79), (x, y + l, -.81), .05, .01, .01), 'bone', .01)
for x, l in ((-.13, .26), (.02, .48), (.15, .32)): h.add(cone((x, 4.08, -.66), (x, 4.0 - l, -.72), .085, .012, .01), 'ice3', .03)
for s in (-1, 1):                                                                                                                 # antlers, the left one broken
    A = [(.38 * s, 5.18, -.06), (.62 * s, 5.42, .02), (.86 * s, 5.58, .0), (.98 * s, 5.95, -.10)]; h.add(curve(A if s > 0 else A[:3], [.105, .09, .08, .03][:4 if s > 0 else 3], 6), 'bone', .04)
    h.add(curve([(.62 * s, 5.42, .02), (.60 * s, 5.66, -.14), (.50 * s, 5.90, -.20)], [.08, .065, .03], 4), 'bone', .03)
    if s > 0: h.add(curve([(.84, 5.56, 0), (1.08, 5.62, -.10), (1.22, 5.76, -.22)], [.07, .06, .025], 4), 'bone', .03)
    else: h.add(ball((-.86, 5.58, 0), .10), 'bone2', .02)
h.paint(lambda P: clamp((P[:, 1] - 5.36 + .15 * noise(3, 1, 5)(P)) * 14, 0, 1) * (np.abs(P[:, 0]) < .42), 'ice3')
e = m.seg('Eyes', 'Head', (0, 4.7, -.7), 90, glow='#4fe3ff')
e.add(ball((-.185, 4.815, -.80), .075), 'eye').add(ball((.185, 4.815, -.80), .06), 'eye').add(crystal((0, 4.14, -.70), (.01, 4.52, -.74), .095, n=5, base=.5), 'eye')

# --- the ice shard: hidden inside the chest until the attack
sh = m.seg('Shard', 'Torso', (0, 3.2, 0), 60, glow='#4fe3ff'); sh.add(crystal((0, 3.2, .34), (0, 3.2, -.42), .15, n=5, tip=.6, base=.35), 'ice')

# --- arms: bell sleeves and long bony hands tipped with ice
a = m.seg('ArmR', 'Torso', (.56, 3.68, -.02), 130)
a.add(ball((.60, 3.64, -.02), .25), 'robe').add(cap((.62, 3.6, -.02), (.74, 2.98, 0), .22, .19), 'robe', .06)
f = m.seg('ForeR', 'ArmR', (.74, 2.96, 0), 350)
f.add(cone((.74, 3.10, 0), (.78, 2.36, .02), .17, .35, .04), 'robe', .02).cut(cone((.77, 2.6, .01), (.785, 2.2, .02), .15, .34, .02), 'inner', .01)
f.paint(lambda P: clamp(1 - np.abs(P[:, 1] - 2.43) * 18 + .2, 0, 1) * (np.hypot(P[:, 0] - .78, P[:, 2]) > .22), 'trim')
f.add(cap((.76, 2.8, 0), (.78, 2.2, -.03), .10, .09), 'skin', .02).add(egg((.79, 2.06, -.05), (.115, .18, .20)), 'skin', .06)
for i, z in enumerate((-.20, -.06, .09)): f.add(curve([(.80, 1.98, z), (.83, 1.76, z - .03), (.77, 1.60 + .03 * abs(i - 1), z - .05)], [.068, .062, .05], 4), 'skin', .03); f.add(cone((.775, 1.64, z - .05), (.71, 1.42, z - .07), .055, .01, .01), 'ice3', .01)
f.add(curve([(.74, 2.1, -.2), (.66, 1.94, -.30), (.64, 1.80, -.30)], [.065, .06, .04], 4), 'skin', .03)
m.mirror(a, 'ArmL'); fL = m.mirror(f, 'ForeL', 'ArmL'); add_ice(fL, (-.78, 2.1, 0), (-1.02, 1.95, .42), .10)

# --- legs: thin, wrapped in rags, bare frozen feet
def leg(n, sx):
    l = m.seg(n, 'Torso', (.24 * sx, 2.2, .02), 190); s = lambda x, y, z: (x * sx, y, z)
    l.add(cap(s(.24, 2.1, .02), s(.28, 1.0, .02), .20, .15), 'inner').add(cap(s(.28, 1.05, .02), s(.29, .22, .05), .13, .12), 'skin', .02)
    for i, y in enumerate((.86, .68, .50)): l.add(ring(s(.285, y, .03), .115, .055, squash=1.4).rot(0, 0, 9 * (-1) ** i, s(.285, y, .03)), 'wrap', .02)
    l.add(egg(s(.29, .13, -.12), (.17, .13, .34)), 'skin', .10)
    for x in (.18, .29, .40): l.add(cone(s(x, .12, -.36), s(x * 1.02, .05, -.60), .08, .015, .01), 'ice3', .02)
leg('LegR', 1); leg('LegL', -1)

# --- clips: slow, floating gestures; hands always weaving
SOLE = dict(LegR=(.29, -.45, .18), LegL=(-.29, -.45, .18)); ST = dict(LegR=[(0, 'spline', (.03, -.18, 0, -8))], LegL=[(0, 'spline', (-.03, .16, 0, 10))]); S0 = (0, 0, 0)
T0 = {'Torso': (-9, -5, 1, 0, -.04, 0), 'Head': (6, 6, -5), 'ArmR': (48, 0, 16), 'ForeR': (54, 0, -14), 'ArmL': (30, 0, -20), 'ForeL': (72, 0, 16), 'Shard': S0}
planted(m, 'idle', 2.8, [(0, 'spline', T0), (.7, 'spline', {'Torso': (-6, -2, 3, 0, 0, 0), 'Head': (2, -6, 6), 'ArmR': (62, 0, 22), 'ForeR': (38, 0, -10), 'ArmL': (24, 0, -14), 'ForeL': (88, 0, 20)}), (1.4, 'spline', {'Torso': (-11, 4, 0, 0, -.06, 0), 'Head': (10, -12, 9), 'ArmR': (40, 0, 14), 'ForeR': (74, 0, -18), 'ArmL': (44, 0, -26), 'ForeL': (52, 0, 12)}),
    (2.1, 'spline', {'Torso': (-7, 1, -2, 0, -.01, 0), 'Head': (3, 9, -9), 'ArmR': (54, 0, 20), 'ForeR': (60, 0, -14), 'ArmL': (38, 0, -16), 'ForeL': (64, 0, 18)}), (2.8, 'spline', T0)], ST, SOLE, .28, True)
W0 = {'Torso': (-13, 9, 4, .04, -.12, 0), 'Head': (9, -8, -6), 'ArmR': (28, 0, 16), 'ForeR': (62, 0, -12), 'ArmL': (62, 0, -16), 'ForeL': (44, 0, 12), 'Shard': S0}
W1 = {'Torso': (-13, -9, -4, -.04, -.12, 0), 'Head': (9, 8, 6), 'ArmR': (66, 0, 18), 'ForeR': (40, 0, -12), 'ArmL': (22, 0, -20), 'ForeL': (76, 0, 16), 'Shard': S0}
planted(m, 'walk', 1.0, [(0, 'spline', W0), (.25, 'spline', {'Torso': (-9, 1, 5, .08, .02, 0), 'Head': (4, 0, -8)}), (.5, 'spline', W1), (.75, 'spline', {'Torso': (-9, -1, -5, -.08, .02, 0), 'Head': (4, 0, 8)}), (1.0, 'spline', W0)],
    dict(LegR=[(0, 'linear', (-.08, -.88, 0, -3)), (.55, 'linear', (-.08, .88, 0, -3)), (.64, 'smooth', (-.06, .85, .12, -4)), (.80, 'linear', (.02, 0, .30, -6)), (.94, 'smooth', (-.06, -.94, .10, -4)), (1.0, 'in', (-.08, -.88, 0, -3))],
         LegL=[(0, 'linear', (.08, .72, 0, 3)), (.05, 'linear', (.08, .88, 0, 3)), (.14, 'smooth', (.06, .85, .12, 4)), (.30, 'linear', (-.02, 0, .30, 6)), (.44, 'smooth', (.06, -.94, .10, 4)), (.5, 'in', (.08, -.88, 0, 3)), (1.0, 'linear', (.08, .72, 0, 3))]), SOLE, .05, True, {'step': .02, 'step2': .52}, maxoff=.3)
AT = [(0, 'spline', {k: v for k, v in T0.items() if k != 'Shard'}), (.30, 'out', {'Torso': (12, -30, -5, 0, .02, .14), 'Head': (0, 27, 4), 'ArmR': (132, 0, 38), 'ForeR': (62, 0, 0), 'ArmL': (84, 0, -8), 'ForeL': (12, 0, 0)}), (.38, 'linear', {'Torso': (14, -34, -5, 0, .02, .17), 'ArmR': (138, 0, 40), 'ForeR': (72, 0, 0)}),
    (.47, 'in', {'Torso': (-25, 24, 5, 0, -.10, -.26), 'Head': (20, -20, 0), 'ArmR': (104, 0, -4), 'ForeR': (4, 0, 0), 'ArmL': (-14, 0, -30), 'ForeL': (40, 0, 0)}), (.57, 'out', {'Torso': (-30, 32, 6, 0, -.13, -.32), 'ArmR': (62, 0, -20), 'ForeR': (6, 0, 0), 'Head': (24, -27, 0)}), (.85, 'smooth', {k: v for k, v in T0.items() if k != 'Shard'})]
planted(m, 'attack', .85, AT, ST, SOLE, .05, events={'hit': .47}, maxoff=.3)
def in_hand(ts):
    """Shard keys (relative to Torso) that keep it in the right palm, pointing forward."""
    out = []
    for i, x in enumerate(ts):
        W = m.world(m.pose('attack', x)); (Rt, Tt), (Rf, Tf) = W['Torso'], W['ForeR']; p = Rf @ v3((.62, 1.72, -.12)) + Tf; q = Rt.T @ (p - Tt); aim = rotm((6, 0, 0)).astype(float); out.append((x, 'hold' if i == 0 else 'linear', {'Shard': (*euler(Rt.T @ aim), *(q - m.segs['Shard'].pivot))}))
    W = m.world(m.pose('attack', .55)); Rt, Tt = W['Torso']; p0 = m.world(m.pose('attack', .47))['ForeR']; p = p0[0] @ v3((.62, 1.72, -.12)) + p0[1] + v3((0, .2, -4.5))
    out.append((.55, 'linear', {'Shard': (*euler(Rt.T @ rotm((6, 0, 0)).astype(float)), *(Rt.T @ (p - Tt) - m.segs['Shard'].pivot))})); out.append((.56, 'hold', {'Shard': S0})); return out
m.clips['attack']['keys'] = sorted([(0, 'spline', {'Shard': S0})] + in_hand((.14, .18, .22, .26, .30, .34, .38, .40, .42, .44, .455, .47)) + m.clips['attack']['keys'], key=lambda k: k[0])
planted(m, 'hit', .3, [(0, 'spline', T0), (.07, 'out', {'Torso': (14, 14, 5, 0, 0, .16), 'Head': (24, -16, 9), 'ArmR': (30, 0, 40), 'ArmL': (16, 0, -46)}), (.3, 'smooth', T0)], ST, SOLE, .05, maxoff=.3)
planted(m, 'death', 1.3, [(0, 'spline', T0), (.10, 'out', {'Torso': (14, -12, -5, 0, .04, .14), 'Head': (32, 12, -10), 'ArmR': (130, 0, 44), 'ArmL': (118, 0, -48), 'ForeR': (30, 0, 0), 'ForeL': (30, 0, 0)}), (.24, 'smooth', {'Torso': (10, -20, -8, 0, .02, .14), 'Head': (36, 4, -14), 'ArmR': (140, 0, 36)}),
    (.62, 'in', {'Torso': (84, -24, -6, 0, -1.70, .95), 'Head': (2, 10, -8), 'ArmR': (110, 0, 70), 'ArmL': (70, 0, -74), 'ForeR': (10, 0, 0), 'ForeL': (14, 0, 0), 'LegR': (10, 0, 8), 'LegL': (-2, 0, -8)}), (.72, 'out', {'Torso': (80, -24, -5, 0, -1.58, 1.0), 'LegR': (22, 0, 10), 'LegL': (10, 0, -9), 'ArmR': (118, 0, 74)}),
    (.84, 'in', {'Torso': (86, -24, -6, 0, -1.72, 1.0), 'LegR': (2, 0, 10), 'LegL': (0, 0, -9), 'ArmR': (12, 0, 82), 'ArmL': (8, 0, -84), 'Head': (4, -20, -6)}), (.95, 'linear', {'Torso': (86, -24, -6, 0, -1.72, 1.0)}), (1.3, 'in', {'Torso': (86, -24, -6, 0, -4.6, 1.0)})], ST, SOLE, .06, events={'fall': .62}, until=.24, maxoff=.3)
planted(m, 'spawn', .9, [(0, 'hold', {'Torso': (0, 70, 0, 0, -6.4, 0), 'Head': (-10, 0, 0), 'ArmR': (172, 0, 6), 'ArmL': (168, 0, -6), 'ForeR': (6, 0, 0), 'ForeL': (6, 0, 0), 'LegR': (0, 0, 0), 'LegL': (0, 0, 0), 'Shard': S0}), (.36, 'out', {'Torso': (-4, 10, 5, 0, -2.4, 0), 'Head': (12, -8, 8), 'ArmR': (160, 0, 26), 'ArmL': (150, 0, -30)}),
    (.64, 'out', {'Torso': (6, -8, -3, 0, .20, 0), 'Head': (18, 6, -6), 'ArmR': (100, 0, 54), 'ArmL': (90, 0, -56), 'ForeR': (30, 0, 0), 'ForeL': (30, 0, 0), 'LegR': (-6, -8, 4), 'LegL': (-6, 10, -4)}), (.76, 'in', {'Torso': (-13, -5, 0, 0, -.10, 0), 'LegR': (18, -8, 0), 'LegL': (8, 10, 0)}), (.9, 'smooth', {**T0, **{k: v for k, v in m.pose('idle', 0).items() if k[:3] == 'Leg'}})], {}, SOLE, events={'burst': .22})

if __name__ == '__main__': run(m)
