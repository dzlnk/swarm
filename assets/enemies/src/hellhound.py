"""Hellhound: three-headed lava hound, boss of wave 25 in the volcano fortress."""
from volcano_help import *
from sdf import _len

m = Monster('Hellhound', 11, dict(hide='#8e2620', hide2='#40161c', dark='#34171b', belly='#c4552c', rock='#6a5c66', rock2='#463b45', lava='#ff6a1a', hot='#ffc23a', ember='#d8380f',
    bone='#f3dfb4', claw='#e9cf9a', gum='#7a1420', mouth='#ff7a20', nose='#1f1318', iron='#8f8a99', iron2='#5b5664', gold='#e0a23c', gem='#b04cff', scar='#e0805a', tongue='#c93a3a'))
GLOW = '#ff8a1e'; EYE = '#ffd23c'

H = ('hide', 'hide2', 'dark')
# --- torso ------------------------------------------------------------------------------------------
t = m.seg('Torso', None, (0, 6.1, 1.0), 2700)
t.add(egg((0, 6.35, -2.3), (2.75, 2.75, 3.3)), 'hide')
t.add(cap((0, 6.5, -1), (0, 6.35, 4.2), 2.0, 1.55), 'hide', .9)
t.add(egg((0, 6.35, 4.4), (1.95, 1.85, 2.0)), 'hide', .7)
t.add(egg((1.45, 7.6, -2.6), (1.35, 1.3, 1.7)).both(), 'hide', .6)                       # shoulder hump
t.add(egg((0, 5.0, -4.0), (1.35, 1.5, 1.3)), 'hide', .6)                                  # breast bone
t.add(cap((0, 7.0, -3.6), (0, 7.8, -4.7), 1.7, 1.35), 'hide', .5)
t.add(cap((1.0, 6.7, -3.6), (2.1, 6.9, -4.6), 1.45, 1.15).both(), 'hide', .5)
for i, (y, z) in enumerate(((6.9, .9), (6.8, 2.0), (6.7, 3.0))): t.add(curve([(1.2, y + 1.2, z), (1.95, y, z - .15), (1.2, y - 1.4, z - .6)], [.16, .24, .12], 6), 'hide', .25)   # ribs, right flank
wound = egg((-2.0, 6.5, 1.3), (1.15, 1.25, 1.75)).displace(noise(1.7, 1, 3), .22)         # left flank burnt open: molten core behind stone ribs
t.cut(wound, 'dark', .12)
for i, z in enumerate((.1, 1.0, 1.9, 2.75)): t.add(curve([(-1.2, 8.0, z + .1), (-2.05, 7.3, z), (-2.1, 6.3, z - .15), (-1.3, 5.2, z - .3)], [.2, .26, .24, .14], 8), 'bone', .04)
# spine: rows of rock shards, tallest over the shoulders
for i, (z, h, w) in enumerate(((-3.0, 1.3, .62), (-1.9, 1.75, .75), (-.7, 1.5, .7), (.5, 1.2, .62), (1.6, 1.05, .55), (2.7, .95, .52), (3.8, .85, .5), (4.9, .7, .45))):
    y = 8.55 - .13 * max(z + 1, 0) - (.05 if z > -2 else 0.1); t.add(shard((0, y - .45, z), (.1 * (-1) ** i, y + h * .9, z + .75), w, i), 'rock', .02)
    for sx in (-1, 1): t.add(shard((sx * w * 1.0, y - .6, z + .35), (sx * w * 1.75, y + h * .42, z + 1.0), w * .75, i * 3 + sx + 20), 'rock2', .02)
for i, (x, y, z, s) in enumerate(((2.5, 7.9, -2.4, 1.7), (2.35, 8.3, -1.2, 1.2), (2.05, 7.3, 4.2, 1.5), (1.65, 7.95, 3.3, 1.0), (2.5, 6.9, -.5, 1.0), (1.0, 7.75, 5.2, 1.15), (1.55, 6.9, 5.75, 1.0))):
    for sx in (-1, 1):
        if sx < 0 and i == 4: continue
        t.add(rock((sx * x, y, z), (s * .8, s, s * 1.15), i * 2 + (sx > 0)), 'rock', .03)
t.paint(both_masks(lambda P: clamp((5.6 - P[:, 1]) * .9, 0, 1), lambda P: (P[:, 1] < 6).astype(F)), 'belly', amount=.75)
tint(t, H, lambda P: (P[:, 1] - 6.7) / 1.3 + noise(.8, 2, 4)(P) * .5, 'hide2', .95)

CR = voronoi(.56, 5)
zone = lambda P: clamp(noise(.45, 1, 8)(P) * 2.2 + 1.0, 0, 1)
bodyonly = lambda P: clamp(1 - (P[:, 1] - 8.6) * 2, 0, 1)
tint(t, H, lambda P: clamp(1 - (CR(P)[1] - .05) / .13, 0, 1) * zone(P) * bodyonly(P), 'dark', .75)
tint(t, H, lambda P: clamp(1 - (CR(P)[1] - .02) / .06, 0, 1) * zone(P) * bodyonly(P), 'lava')

lv = m.seg('Lava', 'Torso', (0, 6.1, 1.0), 1250, res=.045, glow=GLOW)
td = [o for o in t.ops[:7]]
def tdist(P):
    out = None
    for kind, sh, _, k, _ in td: e = sh(P); out = e if out is None else smin(out, e, k)
    return smax(out, -wound(P), .12)
def crack(P):
    a, b = CR(P); w = .062 * zone(P) - .008; return np.maximum(np.maximum(tdist(P) - .055, -tdist(P) - .16), (b - w) / 1.12).astype(F)
lv.add(Shape(crack, (-3.2, 4.0, -5.4), (3.2, 9.2, 6.8)).meet(half((0, -1, 0), -4.3)), 'lava')
lv.add(egg((-1.25, 6.5, 1.35), (.62, .95, 1.35)).displace(noise(1.6, 1, 2), .14), 'lava')  # molten core

# --- necks and heads ----------------------------------------------------------------------------------
NECK = {'M': ((0, 7.5, -4.3), (0, 8.55, -6.0), 1.22, 1.0), 'R': ((1.95, 6.8, -4.1), (3.0, 7.0, -5.7), 1.02, .82), 'L': ((-1.95, 6.8, -4.1), (-3.0, 7.0, -5.7), 1.02, .82)}
for k, (a, b, s, r) in NECK.items():
    a, b = v3(a), v3(b); u = (b - a) / np.linalg.norm(b - a); mid = k == 'M'
    n = m.seg('Neck' + k, 'Torso', a, 1250 if mid else 820)
    n.add(cap(a - u * .1, b + u * .1, 1.5 * r + .12, 1.18 * r), 'hide'); n.add(ball(b, 1.2 * r), 'hide', .2)
    side = np.cross(u, (0, 1, 0)); side /= np.linalg.norm(side); up = np.cross(side, u); rs = np.random.RandomState(7 if mid else 3 + (k == 'L'))
    for row, (q, L, cnt, spread) in enumerate(((.0, 2.3, 6, 205), (.45, 2.35, 7, 215), (1.0, 1.9, 6, 200))):
        for j in range(cnt):
            an = math.radians((j / (cnt - 1) - .5) * spread + rs.uniform(-6, 6) + (row % 2) * 5); out = math.cos(an) * up + math.sin(an) * side
            p = a + (b - a) * q + out * (1.15 * r); LL = L * s * .86 * (1.0 if abs(an) < .9 else .78) * rs.uniform(.82, 1.15)
            n.add(flame(p, out * .95 - u * .8, LL, .44 * s, .2, up=out), 'lava', .05)
    def heat(P, a=a, b=b, u=u, r=r, s=s):
        q = P - a; ax = clamp(q @ u, -.6, 2.6); return _len(q - ax[:, None] * u) / r
    mk = [None]; keep = lambda P, mk=mk: 1. if mk[0] is None else clamp(mk[0](P) * 25 - .3, 0, 1)
    n.paint(lambda P, h=heat, g=keep: clamp((h(P) - 1.36) * 6, 0, 1) * g(P), 'ember'); n.paint(lambda P, h=heat, g=keep: clamp((h(P) - 1.62) * 2.6, 0, 1) * g(P), 'lava'); n.paint(lambda P, h=heat, g=keep: clamp((h(P) - 2.05) * 2.2, 0, 1) * g(P), 'hot')
    if mid:
        n0 = len(n.ops)
    if mid:                                                                              # spiked iron collar with a torn chain
        c = a + u * .72; tilt = math.degrees(math.atan2(-u[2], u[1]))
        T = lambda sh: sh.rot(-tilt).move(*c)
        n.add(T(cyl((0, -.36, 0), (0, .36, 0), 1.62, .08).cut(cyl((0, -1, 0), (0, 1, 0), 1.32))), 'iron', .02)
        n.add(T(ring((0, .36, 0), 1.6, .1)), 'gold').add(T(ring((0, -.36, 0), 1.6, .1)), 'gold')
        for j in range(9):
            an = math.radians(-160 + j * 40); d = v3((math.sin(an), 0, -math.cos(an)))
            if abs(j - 4) > 0: n.add(T(cone(d * 1.5, d * 2.45, .3, .02)), 'iron', .02)
        n.add(T(rock((0, 0, -1.72), (.7, .7, .45), 4)), 'gem', .01)
        T2 = lambda sh: sh.move(*(c + v3((.75, -1.25, -1.15))))
        for j in range(4): n.add(T2(ring((0, -.42 * j, 0), .24, .085, 'xz'[j % 2]).rot(0, 20, 0)), 'iron', .0)
        n.add(T2(ring((.05, -1.72, 0), .24, .085, 'x').cut(box((.0, -1.98, .0), (.6, .22, .22)))), 'iron')
        mk[0] = union(*[fast(o[1]) for o in n.ops[n0:]])

def head(k, piv, s, tr):
    mid = k == 'M'; h = m.seg('Head' + k, 'Neck' + k, piv, tr); C = lambda sh: place(sh, s, piv); A = lambda sh, c, k=0., **q: h.add(C(sh), c, k * s, **q)
    A(egg((0, .1, -.7), (1.12, 1.0, 1.15)), 'hide'); A(egg((.72, -.12, -.95), (.52, .62, .75)).both(), 'hide', .25)
    A(cap((0, .12, -1.2), (0, -.02, -3.05), .80, .52), 'hide', .3); A(egg((.36, -.08, -2.95), (.34, .36, .55)).both(), 'hide', .15)
    A(box((0, .62, -2.2), (.5, .3, 1.9), .14).rot(9, 0, 0, (0, .6, -1.4)), 'hide2', .15)                    # bridge
    for i, z in enumerate((-1.95, -2.25, -2.55)): A(curve([(.12, .78 + i * -.07, z + .12), (.48, .52 - i * .05, z), (.64, .16, z + .22)], [.07, .09, .05], 5).both(), 'hide', .06)   # snarl folds
    A(egg((0, .24, -3.42), (.40, .27, .27)), 'nose', .03)
    h.cut(C(egg((.19, .2, -3.66), (.1, .08, .12)).both()), 'dark', .02)
    h.cut(C(box((0, -.95, -2.6), (2.6, 1.14, 3.1), .1).rot(-3, 0, 0, (0, -.4, -1.2))), 'gum', .05)                # underside of the upper jaw
    h.cut(C(egg((0, -.4, -2.1), (.42, .28, 1.4))), 'mouth', .04)
    for sx in (-1, 1):
        A(curve([(sx * .46, -.2, -3.18), (sx * .55, -.7, -3.3), (sx * .5, -1.12, -3.12)], [.21, .15, .045], 6), 'bone', .02)       # fangs
        for z, x, L in ((-2.78, .54, .36), (-2.42, .56, .5), (-2.05, .58, .34), (-1.7, .6, .28)): A(cone((sx * x, -.28, z), (sx * (x + .03), -.40 - L, z - .03), .15, .02), 'bone', .02)
    A(cone((.16, -.25, -3.42), (.16, -.62, -3.45), .1, .02).both(), 'bone', .02)
    h.cut(C(egg((.60, .43, -1.62), (.40, .27, .32)).rot(0, 0, 22, (.6, .43, -1.6)).both()), 'nose', .06)       # sockets
    A(box((.62, .76, -1.56), (1.1, .36, .78), .09).rot(-10, -14, 28, (.62, .76, -1.56)).both(), 'rock', .03)      # angry stone brow
    A(shard((0, .8, -1.55), (0, 1.35, -.75), .34, 5), 'rock2', .03); A(rock((0, 1.02, -.55), (1.05, .6, 1.2), 9 + ord(k)), 'rock', .04)
    A(rock((1.12, .12, -.85), (.45, .8, .95), 3).both(), 'rock2', .04)
    for sx in (-1, 1):                                                                                                 # ears, the left one of the right head is torn
        e = curve([(sx * .8, .75, -.25), (sx * 1.25, 1.35, .1), (sx * 1.5, 1.95, .75)], [.36, .27, .03], 6)
        if k == 'R' and sx < 0: e = e.cut(ball((-1.45, 1.75, .45), .38))
        A(e, 'hide2', .1)
    if mid:                                                                                                            # horns, left one broken off
        A(curve([(.62, .95, -.75), (1.2, 1.55, -.55), (1.42, 2.12, -.95), (1.2, 2.5, -1.45)], [.34, .29, .19, .03], 9), 'rock2', .03)
        A(curve([(-.62, .95, -.75), (-1.2, 1.55, -.55), (-1.36, 1.85, -.7)], [.34, .29, .24], 6).cut(half((.55, -1, .4), -2.55)), 'rock2', .03)
    else: A(shard((0, .9, -.9), (0, 1.75, -.35), .3, 8), 'rock2', .03)
    for sx in (-1, 1):
        for y, z, L in ((.3, -.35, .9), (-.35, -.4, .85)): A(flame((sx * .85, y, z), (sx * .75, y * .5, .8), L, .27, .2, up=(sx, .3, 0)), 'ember', .05)     # cheek ruff
    pv = v3(piv); h.paint(lambda P: clamp(np.abs((P - pv)[:, 0] / s) * 2.6 - 2.95, 0, 1) * clamp((P - pv)[:, 2] / s * 3 + 1.2, 0, 1) * clamp(1.6 - (P - pv)[:, 1] / s * 1.6, 0, 1), 'lava')
    tint(h, ('hide',), lambda P: noise(1.1, 2, 6)(P) * .5 + clamp(((P - pv)[:, 1] / s - .2) * 1.8, 0, 1), 'hide2', .85)
    if k == 'L': h.paint(C(cap((-.95, 1.0, -1.5), (-.35, -.2, -2.4), .09).grow(.05)), 'scar', .03)
    j = m.seg('Jaw' + k, 'Head' + k, pv + v3((0, -.42, -1.0)) * s, 480 if mid else 380); J = lambda sh, c, k=0.: j.add(C(sh), c, k * s)
    J(ball((0, -.45, -1.05), .5), 'hide2'); J(cap((.42, -.45, -1.0), (.34, -.82, -1.7), .32, .3).both(), 'hide2', .2)
    J(box((0, -.92, -2.05), (1.0, .5, 2.25), .22).rot(-6, 0, 0, (0, -.9, -1)), 'hide2', .2); J(egg((0, -1.12, -3.0), (.42, .3, .36)), 'hide2', .15)
    j.cut(C(egg((0, -.62, -2.1), (.36, .24, 1.05))), 'mouth', .05); J(egg((0, -.72, -2.0), (.26, .16, .95)).rot(4, 0, 0, (0, -.7, -1.2)), 'tongue', .03)
    for sx in (-1, 1):
        J(curve([(sx * .32, -.95, -2.98), (sx * .38, -.55, -3.1), (sx * .36, -.3, -3.1)], [.17, .12, .04], 4), 'bone', .02)
        for z, L in ((-2.6, .34), (-2.25, .42), (-1.9, .3)): J(cone((sx * .42, -.82, z), (sx * .45, -.62 + L * .6, z), .13, .02), 'bone', .02)
    J(flame((0, -1.05, -2.2), (0, -.8, .7), .7, .2, 0), 'ember', .05); J(flame((0, -.95, -1.6), (0, -.8, .8), .75, .22, 0), 'ember', .05)
    g = m.seg('Eyes' + k, 'Head' + k, piv, 230 if mid else 170, res=.035, glow=EYE)
    for sx in (-1, 1): g.add(C(egg((sx * .60, .42, -1.72), (.32, .125, .17)).rot(0, sx * -14, sx * 27, (sx * .6, .42, -1.7)).cut(half((sx * -.42, -.9, 0), -99))), 'hot')
    g.add(C(egg((0, -.42, -1.5), (.36, .2, .34))), 'hot')                                                           # fire in the throat
    return h
HP = {'M': (NECK['M'][1], NECK['M'][2], 1700), 'R': (NECK['R'][1], NECK['R'][2], 1300), 'L': (NECK['L'][1], NECK['L'][2], 1300)}
for k, (p, s, tr) in HP.items(): head(k, p, s, tr)

# --- legs -------------------------------------------------------------------------------------------------
def paw(l, x, z, w=1.):
    l.add(egg((x, .62, z + .1), (.92 * w, .62, 1.05)), 'dark', .25)
    for i, (dx, dz) in enumerate(((-.68, -.55), (-.24, -.92), (.24, -.92), (.68, -.55))):
        l.add(egg((x + dx * w, .46, z + dz), (.31, .46, .52)), 'dark', .08)
        l.add(curve([(x + dx * w, .55, z + dz - .3), (x + dx * w * 1.05, .5, z + dz - .7), (x + dx * w * 1.05, .06, z + dz - .95)], [.17, .15, .03], 4), 'claw', .02)
SOLE = lambda x, z: [(x - .7, .02, z - 1.0), (x + .7, .02, z - 1.0), (x, .06, z - 1.85), (x - .5, .05, z + .75), (x + .5, .05, z + .75)]
FH, FK, FA = (2.35, 6.3, -3.0), (2.6, 3.65, -1.9), (2.65, .3, -2.9)
BH, BK, BA = (2.0, 6.1, 4.5), (2.35, 3.9, 3.3), (2.5, .3, 4.6)
u = m.seg('LegFR', 'Torso', FH, 560, atlas=1)
u.add(egg((2.45, 6.3, -3.0), (1.2, 1.55, 1.45)), 'hide').add(cap((2.5, 5.9, -2.9), FK, 1.12, .82), 'hide', .4)
u.add(rock((3.35, 6.75, -3.1), (.95, 1.7, 1.9), 21), 'rock', .03).add(rock((3.35, 5.45, -2.9), (.75, 1.1, 1.35), 22), 'rock2', .03)
u.add(shard((3.35, 7.2, -2.9), (4.15, 8.3, -2.3), .45, 2), 'rock2', .02)
l = m.seg('ShinFR', 'LegFR', FK, 640, atlas=1)
l.add(ball(FK, .84), 'hide').add(cap(FK, (2.65, 1.2, -2.75), .84, .58), 'hide', .2).add(shard((2.6, 3.7, -1.5), (2.7, 4.15, -.35), .4, 3), 'rock', .03)
l.add(rock((2.75, 2.75, -2.75), (1.25, 1.75, .9), 31), 'rock', .04); paw(l, 2.65, -2.9)
u2 = m.seg('LegBR', 'Torso', BH, 520, atlas=1)
u2.add(egg((2.05, 5.75, 4.3), (1.15, 1.75, 1.75)), 'hide').add(cap((2.2, 5.2, 4.0), BK, 1.15, .8), 'hide', .4)
u2.add(rock((3.0, 5.9, 4.3), (.8, 1.7, 1.8), 41), 'rock', .03).add(rock((2.45, 4.05, 2.65), (1.0, 1.05, .8), 42), 'rock2', .04)
l2 = m.seg('ShinBR', 'LegBR', BK, 620, atlas=1)
l2.add(ball(BK, .8), 'hide').add(tube([BK, (2.45, 2.35, 5.0), (2.5, 1.1, 4.75)], [.8, .55, .5]), 'hide', .1).add(shard((2.45, 2.4, 5.2), (2.5, 3.05, 6.3), .36, 6), 'rock', .03)
l2.add(rock((2.5, 1.65, 4.45), (.95, .95, .75), 43), 'rock2', .03); paw(l2, 2.5, 4.6, .95)
for s in (u, l, u2, l2):
    tint(s, H, lambda P: clamp((P[:, 1] - 5.6) / 1.4, 0, 1) + noise(.9, 2, 12)(P) * .45, 'hide2', .8)
    tint(s, H, lambda P: clamp(cracks(.6, .16, 9)(P) * 1.4, 0, 1) * clamp((P[:, 1] - .9) * 2, 0, 1), 'dark', .7)
    s.paint(lambda P: clamp((3.6 - P[:, 1]) / 1.8, 0, 1) * (P[:, 1] > 1.1), 'dark', amount=.85)
    tint(s, H, lambda P: clamp(cracks(.6, .07, 9)(P) * 1.6, 0, 1) * clamp((6.4 - P[:, 1]) * .8, 0, 1) * clamp((P[:, 1] - .9) * 2, 0, 1), 'lava')
for a, b, par in (('LegFR', 'LegFL', 'Torso'), ('ShinFR', 'ShinFL', 'LegFL'), ('LegBR', 'LegBL', 'Torso'), ('ShinBR', 'ShinBL', 'LegBL')): m.mirror(m.segs[a], b, par)
for a in ('ShinFL',):                                                                                               # torn shackle on one front leg
    m.segs[a].add(cyl((-2.65, 1.5, -2.75), (-2.65, 2.05, -2.7), .92, .06), 'iron', .02).add(ring((-2.65, 1.5, -2.75), .92, .08), 'gold').add(ring((-2.65, 2.05, -2.7), .92, .08), 'gold')
    m.segs[a].add(ring((-3.72, 1.6, -2.75), .22, .08, 'z'), 'iron').add(ring((-3.8, 1.25, -2.75), .22, .08, 'x'), 'iron')

# --- tail: stone whip ending in fire
T1, T2 = (0, 6.9, 5.8), (0, 7.7, 7.9)
a = m.seg('Tail1', 'Torso', T1, 420, atlas=1); a.add(curve([(0, 6.5, 5.2), (0, 7.15, 6.8), T2], [.85, .62, .5], 6), 'hide')
b = m.seg('Tail2', 'Tail1', T2, 820, atlas=1); b.add(curve([T2, (0, 8.6, 8.55), (0, 9.5, 8.4), (0, 10.0, 8.0)], [.5, .44, .4, .4], 8), 'hide')
for i, p in enumerate(((0, 7.5, 6.0), (0, 7.85, 6.9))): a.add(shard((0, p[1] - .4, p[2]), (0, p[1] + .6, p[2] + .5), .38, i), 'rock', .02)
for sh in (shard((0, 8.5, 8.75), (0, 8.95, 9.65), .34, 5), shard((0, 9.3, 8.6), (0, 10.0, 9.4), .32, 7)): b.add(sh, 'rock', .02)
for i, (x, y, z, q, qz, L) in enumerate(((0, 9.8, 8.0, 0, -.25, 1.75), (.2, 9.9, 8.0, .75, -.2, 1.5), (-.2, 9.9, 8.1, -.8, 0, 1.6), (.1, 9.9, 8.2, .3, .55, 1.45), (-.05, 9.9, 7.8, -.25, -1.0, 1.4), (.25, 9.7, 8.0, 1.3, .3, 1.1), (-.25, 9.7, 8.0, -1.4, -.3, 1.1))): b.add(flame((x, y, z), (q, 1, qz), L, .34, .28, up=(-q * .6, .6, -.3)), 'lava', .08)
FT = v3((0, 9.8, 8.05)); b.paint(lambda P: clamp((_len(P - FT) - .1) * 3, 0, 1) * (P[:, 1] > 9.55) * (P[:, 2] < 9.0), 'ember'); b.paint(lambda P: clamp((_len(P - FT) - .5) * 2, 0, 1) * (P[:, 1] > 9.5) * (P[:, 2] < 9.0), 'lava'); b.paint(lambda P: clamp((_len(P - FT) - .85) * 1.6, 0, 1) * (P[:, 1] > 9.6) * (P[:, 2] < 9.0), 'hot')
boost(m)

exec(open(os.path.join(HERE, 'hellhound_clips.py')).read()) if os.path.exists(os.path.join(HERE, 'hellhound_clips.py')) else None
if __name__ == '__main__':
    a = sys.argv[1] if len(sys.argv) > 1 else 'draft'
    if a == 'anim': load(m)
    else: build(m, a == 'draft')
    P = m.pose('idle', 0) if 'idle' in m.clips else six({'HeadR': (0, -20, 0), 'HeadL': (0, 20, 0), 'JawM': (-22, 0, 0), 'JawR': (-10, 0, 0), 'JawL': (-15, 0, 0)})
    if a != 'anim': print(sheet(m, pose=P, size=(620, 480), zoom=.72))
    for c in sys.argv[2:]:
        if c == 'face': print(big(m, 'face', P, [(18, 4, 2.0, (0, 7.2, -5)), (80, 6, 1.7, (0, 7, -5)), (-150, 20, 1.3, (0, 6, 0))]))
        elif c == 'check': check(m)
        elif c == "intro": strip(m, c, times=[.4, 1.05, 1.3, 1.6, 2.0, 2.4], yaw=30, pitch=2, size=(420, 330), zoom=.8, center=(0, 5.5, 2), path=os.path.join(PREV, "Hellhound_intro.png")); strip(m, c, times=[3.1, 3.35, 3.9, 4.45, 4.62, 4.74], yaw=30, pitch=2, size=(420, 330), zoom=.7, center=(0, 7, 0), path=os.path.join(PREV, "Hellhound_intro2.png")); strip(m, c, times=[5.16, 5.32, 5.6, 6.05, 6.6, 7.0], yaw=30, pitch=2, size=(420, 330), zoom=.8, center=(0, 5.5, 0), path=os.path.join(PREV, "Hellhound_intro3.png"))
        else: strip(m, c, n=7, yaw=60, size=(340, 300), zoom=.72)
