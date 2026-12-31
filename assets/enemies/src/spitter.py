from kit import *
from footik import plant, gait, only

m = Monster('Spitter', 5.5, dict(skin='#7fcf35', skin2='#4f9a2c', belly='#c3e768', wound='#6d8f1e', coat='#f4f0e4', coat2='#cfcab8', stain='#9ccb2e', pants='#5d4a7d', pants2='#44345f',
    boot='#2b6f7c', sole='#1f3f4a', glove='#25a9bd', glove2='#177f93', bone='#f4eccb', mouth='#2f3a10', gum='#b5487a', tongue='#d9558c', hair='#e9e6f0', eye='#fbf8dc', nail='#e5dc9a',
    strap='#3b3440', lens='#ff9b2f', metal='#c6ccd6', ink='#3a3550', badge='#ff5a4a', pus='#d9ff5a'))
S3 = lambda s: (lambda x, y, z: (x * s, y, z))

# --- torso: a barrel of a belly bursting out of a stained lab coat
t = m.seg('Torso', None, (0, 1.6, 0), 735)
t.add(egg((0, 1.72, .05), (.72, .42, .62)), 'pants')
t.add(egg((0, 2.35, -.12), (.98, .92, .95)), 'belly', .06)
t.add(cap((-.36, 3.12, .0), (.36, 3.12, .0), .50), 'skin', .5).add(cap((0, 3.2, -.1), (0, 3.7, -.3), .48, .44), 'skin', .2)
body = union(egg((0, 2.35, -.10), (1.06, 1.02, 1.03)), cap((-.42, 3.12, .02), (.42, 3.12, .02), .56), k=.5)
skirt = cone((0, 2.35, .0), (0, 1.12, .12), 1.0, 1.20, .05)
coat = union(body, skirt, k=.15).cut(prism([(-.50, .5), (.56, .5), (.66, 2.3), (.40, 3.2), (.42, 5), (-.42, 5), (-.38, 3.2), (-.60, 2.3)], -4, -.1, .05), .03)
coat = coat.cut(cone((0, 1.9, .08), (0, .9, .16), .84, 1.10, .02), .02).cut(around(prism([(-.17, .8), (.17, .8), (.05, 1.5)], -2, 0, .02), 9, start=15), .02).cut(prism([(-.12, .8), (.12, .8), (0, 1.95)], 0, 2, .02), .02)
t.add(coat, 'coat', .02)
for s in (1, -1):                                                                                 # lapels, standing collar
    t.add(prism([(.36 * s, 3.62), (.62 * s, 3.45), (.80 * s, 2.92), (.60 * s, 2.80), (.52 * s, 2.45)], -.98, -.62, .03).rot(-8, 12 * s, 0, (.5 * s, 3, -.7)).meet(body.grow(.07), .02), 'coat2', .01)
t.add(ring((0, 3.55, .0), .56, .10, squash=1.7).rot(-16, 0, 0, (0, 3.55, 0)).cut(half((0, 0, 1), -.22)), 'coat2', .03)
P = lambda q: q.rot(4, 42, 0, (-.74, 2.6, -.80))                                                       # breast pocket with pens, badge
t.add(P(cap((-.84, 2.6, -.84), (-.84, 2.98, -.86), .065)), 'badge', .01).add(P(cap((-.66, 2.6, -.84), (-.66, 2.92, -.86), .065)), 'glove', .01)
t.add(P(box((-.74, 2.56, -.84), (.46, .38, .16), .05)), 'coat2', .01)
t.add(box((.83, 2.58, -.76), (.36, .44, .12), .04).rot(4, -48, 7, (.83, 2.58, -.76)), 'badge', .01).add(box((.85, 2.54, -.78), (.24, .20, .13), .03).rot(4, -48, 7, (.83, 2.58, -.76)), 'coat', .0)
# dark strands that hold the sac in, and boils on the belly
for x in (-.36, 0, .36): t.add(curve([(x * .8, 3.86, -.62), (x * 1.25, 3.55, -1.12), (x * 1.15, 3.22, -1.18), (x * .9, 2.92, -.92)], [.06, .055, .055, .05], 8), 'skin2', .03)
for x, y, r in ((.38, 2.62, .17), (-.36, 2.24, .20), (.24, 1.98, .14)):
    z = -.12 - .95 * math.sqrt(max(0, 1 - (x / .98) ** 2 - ((y - 2.35) / .92) ** 2)); t.add(ring((0, 0, 0), r, .055, 'z').rot(math.degrees(math.asin((y - 2.35) / .92)) * .8, -math.degrees(math.asin(x / .98)), 0).move(x, y, z), 'skin2', .05)
for x, y, z, r in ((.45, 2.9, .74, .23), (-.35, 3.25, .56, .19), (-.55, 2.42, .84, .27)): t.add(ball((x, y, z), r), 'pus', .03)
t.paint(only(t, both_masks(noise(1.5, 2, 4), grad('y', 3.1, 1.6)), 'coat'), 'stain', amount=.9)
t.paint(only(t, spots(2.2, .3, 2), 'coat'), 'stain', amount=.55)

# --- head: toad-wide jaw, goggles pushed up, mad-scientist hair at the sides
h = m.seg('Head', 'Torso', (0, 3.72, -.2), 860)
h.add(egg((0, 4.52, -.38), (.76, .60, .70)), 'skin').add(egg((0, 4.12, -.60), (.95, .44, .76)), 'skin', .25)
h.cut(egg((0, 4.10, -1.12), (.74, .25, .52)), 'mouth', .05)
h.add(ring((0, 4.10, 0), .70, .085, 'y').scale(1).meet(half((0, 0, 1), 9)).rot(0).move(0, -.27, -.62).meet(half((0, 0, 1), -.7), .05), 'skin2', .06)
for i, x in enumerate((-.5, -.3, -.09, .13, .34, .53)): h.add(cone((x, 4.38, -1.06 + x * x * .8), (x, 4.12 + .05 * (i % 2), -1.10 + x * x * .8), .085, .03, .01), 'bone', .01)
for i, x in enumerate((-.42, -.18, .24, .46)): h.add(cone((x, 3.86, -1.12 + x * x * .8), (x, 4.08 - .04 * (i % 2), -1.14 + x * x * .8), .08, .025, .01), 'bone', .01)
h.add(curve([(.02, 3.95, -.8), (.06, 3.99, -1.2), (.12, 3.88, -1.45), (.14, 3.68, -1.50)], [.17, .17, .15, .10], 7), 'tongue', .02)
for s, r in ((-1, .26), (1, .21)): h.add(ball((.38 * s, 4.66, -.86), r + .07), 'skin', .08).cut(ball((.38 * s, 4.66, -1.10), r), 'mouth', .03).add(ball((.38 * s, 4.66, -.92), r), 'eye')
h.add(cap((-.66, 4.84, -.90), (-.12, 4.78, -1.16), .10, .09), 'skin2', .04).add(cap((.62, 4.90, -.88), (.12, 4.76, -1.14), .10, .09), 'skin2', .04)
for s in (1, -1): h.cut(ball((.09 * s, 4.46, -1.14), .05), 'mouth', .02)
band = egg((0, 4.52, -.38), (.83, .67, .77)).meet(box((0, 4.98, -.30), (3, .17, 3), .03).rot(12, 0, 5, (0, 4.98, -.3)), .02)
h.add(band, 'strap', .01)
for s in (1, -1):
    G = lambda q: q.rot(28, 0, 5, (0, 5.02, -.78))
    h.add(G(cyl((.27 * s, 5.02, -.62), (.27 * s, 5.02, -.98), .25, .04)), 'metal', .02).cut(G(cyl((.27 * s, 5.02, -.92), (.27 * s, 5.02, -1.2), .185, .01)), 'lens', .01)
for s in (1, -1):
    for y, z, l in ((4.45, -.05, .42), (4.68, .0, .5), (4.86, .08, .36)): h.add(curve([(.60 * s, y, z), (.60 * s + l * .6 * s, y + .06, z + .08), (.60 * s + l * s, y + .28, z + .16)], [.16, .13, .02], 5), 'hair', .04)
h.add(curve([(.05, 5.0, -.15), (.0, 5.28, -.10), (.16, 5.50, .0)], [.10, .08, .02], 5), 'hair', .03)
h.paint(only(h, spots(2.0, .27, 5), 'skin'), 'skin2', amount=.65)

e = m.seg('Eyes', 'Head', (0, 4.6, -1), 50, glow='#ff7a1f')
e.add(ball((-.35, 4.63, -1.155), .062), 'eye').add(ball((.35, 4.64, -1.105), .055), 'eye')
g = m.seg('Sac', 'Torso', (0, 3.4, -.7), 260, glow='#b8ff25')
g.add(egg((0, 3.36, -.72), (.62, .47, .48)), 'eye')
for x, y, r in ((.38, 2.62, .15), (-.36, 2.24, .18), (.24, 1.98, .12)):                         # long, so they stay rooted when the sac pumps
    z = -.07 - .95 * math.sqrt(max(0, 1 - (x / .98) ** 2 - ((y - 2.35) / .92) ** 2)); g.add(cap((x, y, z), (x, y, z + .45), r), 'eye')
g.add(cap((0, 3.2, -.45), (0, 2.2, -.45), .16), 'eye', .02).add(cap((-.36, 2.3, -.5), (.36, 2.3, -.5), .16), 'eye', .02)     # hidden core: one mesh
# --- arms: right in a long rubber glove, left with a ripped sleeve and a bare claw
def arm(name, sx, glove):
    s = S3(sx); a = m.seg('Arm' + name, 'Torso', s(.80, 3.12, 0), 130)
    a.add(ball(s(.84, 3.10, 0), .34), 'coat').add(cap(s(.90, 3.02, 0), s(1.06, 2.42, 0), .29, .24), 'coat', .08)
    f = m.seg('Fore' + name, 'Arm' + name, s(1.06, 2.40, 0), 330)
    f.add(ball(s(1.06, 2.40, 0), .265), 'coat')
    if glove:
        f.add(cap(s(1.06, 2.4, 0), s(1.08, 2.1, -.02), .25, .27), 'coat', .03).add(cone(s(1.08, 2.14, -.02), s(1.08, 1.6, -.05), .31, .21, .04), 'glove', .02).add(ring(s(1.08, 2.10, -.02), .27, .065), 'glove2', .02); c = 'glove'
    else:
        f.add(cap(s(1.06, 2.4, 0), s(1.08, 1.95, -.02), .25, .29), 'coat', .03).cut(around(prism([(-.11, 1.6), (.11, 1.6), (0, 2.12)], -.6, 0, .01), 6).move(*s(1.08, 0, -.02)), 'coat2', .01)
        f.add(cap(s(1.07, 2.2, -.01), s(1.08, 1.55, -.05), .17, .18), 'skin', .02); c = 'skin'
    f.add(egg(s(1.08, 1.42, -.08), (.19, .24, .26)), c, .1)
    for i, z in enumerate((-.29, -.11, .07)):
        f.add(curve([s(1.10, 1.30, z), s(1.14, 1.08, z - .03), s(1.04, .90, z - .06)], [.10, .095, .08], 5), c, .04)
        if not glove: f.add(cone(s(1.05, .93, z - .055), s(.98, .77, z - .08), .06, .015, .01), 'nail', .01)
    f.add(curve([s(1.0, 1.46, -.28), s(.90, 1.30, -.40), s(.90, 1.13, -.40)], [.11, .10, .075], 5), c, .04)
    for q in (a, f): q.paint(only(q, spots(2.2, .3, 6), 'coat'), 'stain', amount=.7)
    if not glove: f.paint(only(f, spots(2.6, .22, 3), 'skin'), 'skin2', amount=.6)
arm('R', 1, True); arm('L', -1, False)

# --- short legs in rubber boots
def leg(name, sx):
    s = S3(sx); l = m.seg('Leg' + name, 'Torso', s(.38, 1.55, .04), 190, res=.0237)   # odd grid: flat soles exactly on grid nodes tear the mesh
    l.add(cap(s(.38, 1.5, .04), s(.42, .75, .02), .37, .30), 'pants')
    l.add(cone(s(.42, .82, .02), s(.42, .25, .03), .37, .28, .05), 'boot', .02).add(ring(s(.42, .80, .02), .33, .065), 'glove', .02)
    l.add(box(s(.42, .24, -.14), (.52, .40, .92), .19), 'boot', .08).add(box(s(.42, .07, -.15), (.58, .14, .98), .05), 'sole', .01)
    l.paint(only(l, spots(1.8, .33, 4), 'boot'), 'stain', amount=.8)
leg('R', 1); leg('L', -1)
LEGS = {'Leg' + n: dict(sole=[(.42 * s, 0, -.12), (.42 * s, 0, -.62), (.42 * s, 0, .33)], reach=.4) for n, s in (('R', 1), ('L', -1))}

# --- clips
def still(pr=(.50, 0, -.22, -10), pl=(-.50, 0, .12, 14)): return lambda n, t: pr if n == 'LegR' else pl
def clip(name, dur, keys, feet=still(), n=12, loop=False, events=None, spans=None):
    out = list(keys)
    for t0, t1, k in spans or [(0, dur, n)]: out += [x for x in plant(m, dur, keys, feet, LEGS, k, loop, t0=t0, t1=t1) if x not in out]
    m.clip(name, dur, out, loop=loop, events=events)
I = {'Torso': (-6, 4, 2, 0, -.06, 0), 'Head': (4, -6, -5), 'Sac': (0, 0, 0), 'ArmR': (28, 0, 12), 'ForeR': (48, 0, -8), 'ArmL': (14, 0, -16), 'ForeL': (30, 0, 6)}
clip('idle', 2.6, [(0, 'spline', I), (.6, 'spline', {'Torso': (-3, 2, 1, 0, .0, 0), 'Sac': (0, 0, 0, 0, -.02, -.12), 'Head': (12, 6, 6), 'ArmR': (24, 0, 17), 'ArmL': (10, 0, -22)}), (1.1, 'spline', {'Torso': (-9, -2, -2, 0, -.10, 0), 'Sac': (0, 0, 0, 0, 0, .06), 'Head': (0, 12, 9)}),
    (1.7, 'spline', {'Torso': (-3, 0, 0, 0, -.01, 0), 'Sac': (0, 0, 0, 0, -.03, -.16), 'Head': (14, -10, -4), 'ArmR': (32, 0, 16), 'ForeR': (62, 0, -8), 'ArmL': (18, 0, -20)}), (1.9, 'spline', {'Head': (6, -12, -9)}), (2.6, 'spline', I)], n=12, loop=True)
D = .76
W0 = {'Torso': (-13, 15, 7, -.08, -.10, 0), 'Head': (11, -13, -5), 'ArmR': (-14, 0, 22), 'ForeR': (40, 0, -4), 'ArmL': (52, 0, -14), 'ForeL': (44, 0, 6), 'Sac': (0, 0, 0, 0, .02, .02)}
W1 = {'Torso': (-13, -15, -7, .08, -.10, 0), 'Head': (11, 13, 6), 'ArmR': (54, 0, 10), 'ForeR': (62, 0, -4), 'ArmL': (-18, 0, -28), 'ForeL': (18, 0, 6), 'Sac': (0, 0, 0, 0, .02, .02)}
gr, gl = gait(D, 9, .40, .45, .02, .40, .06, yaw=-10), gait(D, 9, .40, .42, .52, -.40, .06, yaw=12)
clip('walk', D, [(0, 'spline', W0), (.08, 'spline', {'Torso': (-16, 9, 3, .06, -.20, 0), 'Sac': (0, 0, 0, 0, -.08, -.04), 'Head': (6, -8, 0)}), (.22, 'spline', {'Torso': (-9, 0, -9, .16, .08, 0), 'Sac': (0, 0, 0, 0, .06, 0), 'Head': (13, 0, 9)}), (.38, 'spline', W1),
    (.46, 'spline', {'Torso': (-16, -9, -3, -.06, -.20, 0), 'Sac': (0, 0, 0, 0, -.08, -.04), 'Head': (6, 8, 0)}), (.60, 'spline', {'Torso': (-9, 0, 9, -.16, .08, 0), 'Sac': (0, 0, 0, 0, .06, 0), 'Head': (13, 0, -9)}), (D, 'spline', W0)], lambda n, t: gr(t) if n == 'LegR' else gl(t), 16, True, {'step': .02, 'step2': .40})
# the spit: throat pumps up while it rears back, then head and body whip forward and the throat empties
clip('attack', .9, [(0, 'spline', I), (.16, 'smooth', {'Torso': (6, 6, 0, 0, -.06, .12), 'Head': (10, -4, 0), 'Sac': (0, 0, 0, 0, -.02, -.12)}), (.36, 'out', {'Torso': (24, 8, 3, 0, -.06, .34), 'Head': (22, -6, -4, 0, .04, .10), 'Sac': (0, 0, 0, 0, -.02, -.26), 'ArmR': (-24, 0, 46), 'ForeR': (30, 0, 0), 'ArmL': (-30, 0, -50), 'ForeL': (24, 0, 0)}),
    (.42, 'linear', {'Torso': (26, 8, 3, 0, -.05, .37), 'Head': (25, -6, -4, 0, .04, .11), 'Sac': (0, 0, 0, 0, 0, -.29)}), (.50, 'in', {'Torso': (-30, -4, -2, 0, -.16, -.32), 'Head': (22, 3, 2, 0, -.02, -.28), 'Sac': (0, 0, 0, 0, .10, .10), 'ArmR': (-40, 0, 34), 'ArmL': (-48, 0, -38)}),
    (.58, 'out', {'Torso': (-38, -6, -3, 0, -.22, -.40), 'Head': (18, 4, 4, 0, -.04, -.30), 'Sac': (0, 0, 0, 0, .10, .16), 'ArmR': (4, 0, 30), 'ArmL': (-6, 0, -34)}), (.9, 'smooth', I)], n=18, events={'hit': .49})
clip('hit', .3, [(0, 'spline', I), (.07, 'out', {'Torso': (13, -14, 6, 0, -.04, .18), 'Head': (18, 16, 10), 'Sac': (0, 0, 0, 0, .04, -.16), 'ArmR': (50, 0, 34), 'ArmL': (44, 0, -38)}), (.3, 'smooth', I)], n=6)
# topples backwards on the round back, belly up, rocks once, deflates
clip('death', 1.3, [(0, 'spline', I), (.12, 'out', {'Torso': (16, 16, 5, 0, -.02, .15), 'Head': (22, -14, -10), 'Sac': (0, 0, 0, 0, 0, -.28), 'ArmR': (80, 0, 50), 'ArmL': (70, 0, -56)}),
    (.46, 'in', {'Torso': (92, 12, 4, 0, -.48, .9), 'Head': (-24, 10, 8), 'Sac': (0, 0, 0, 0, 0, -.10), 'ArmR': (96, 0, 60), 'ForeR': (20, 0, 0), 'ArmL': (90, 0, -66), 'ForeL': (16, 0, 0), 'LegR': (26, 0, 12), 'LegL': (12, 0, -10)}),
    (.60, 'out', {'Torso': (106, 12, 7, 0, -.40, .95), 'Head': (-10, 16, 10), 'Sac': (0, 0, 0, 0, 0, .12), 'LegR': (34, 0, 14), 'LegL': (24, 0, -12), 'ArmR': (120, 0, 64), 'ArmL': (110, 0, -70)}),
    (.80, 'smooth', {'Torso': (88, 12, 3, 0, -.54, .95), 'Head': (4, 26, 8), 'Sac': (0, 0, 0, 0, 0, .26), 'LegR': (2, 0, 14), 'LegL': (-2, 0, -12), 'ArmR': (6, 0, 74), 'ArmL': (4, 0, -78)}), (.92, 'linear', {'Torso': (88, 12, 3, 0, -.54, .95)}), (1.3, 'in', {'Torso': (88, 12, 3, 0, -3.9, .95)})], spans=[(0, .14, 3)], events={'fall': .46})
clip('spawn', .9, [(0, 'hold', {'Torso': (-6, 24, 0, 0, -6.2, 0), 'Head': (10, 0, 0), 'Sac': (0, 0, 0), 'ArmR': (165, 0, 10), 'ForeR': (12, 0, 0), 'ArmL': (150, 0, -12), 'ForeL': (12, 0, 0), 'LegR': (0, 0, 0), 'LegL': (0, 0, 0)}),
    (.32, 'out', {'Torso': (-10, -12, -5, 0, -2.9, 0), 'Head': (22, 8, 8), 'Sac': (0, 0, 0, 0, 0, -.2), 'ArmR': (110, 0, 34), 'ArmL': (150, 0, -20), 'LegR': (0, 0, 0), 'LegL': (0, 0, 0)}),
    (.62, 'out', {'Torso': (4, 6, 4, 0, .38, 0), 'Head': (18, -6, -8), 'Sac': (0, 0, 0, 0, .06, 0), 'ArmR': (60, 0, 48), 'ArmL': (70, 0, -46), 'LegR': (22, 0, 8), 'LegL': (-6, 0, -10)}),
    (.74, 'in', {'Torso': (-14, 4, 0, 0, -.24, 0), 'Head': (4, 0, 0), 'Sac': (0, 0, 0, 0, -.08, -.10)}), (.9, 'smooth', I)], spans=[(.72, .9, 5)], events={'burst': .18})

if __name__ == '__main__': main(m)
