from icerig import *

m = Monster('IceKing', 22, dict(steel='#33456b', steel2='#1b2540', steel3='#5673a6', edge='#a3bfe0', cloth='#1a46c4', cloth2='#102a7a', under='#0b1228', bone='#d5e8f0', bone2='#86a9bf', dark='#070b18',
    ice='#8deaff', ice2='#3f9cf0', ice3='#1c4fc4', frost='#e4f6ff', fur='#dcebf5', fur2='#8fb0cc', orange='#ff9a3c', orange2='#b5551f', leather='#2a2f45', tooth='#f4fbff'), atlas=1024)
on = lambda sh, w=.04: (lambda P: clamp(.5 - sh(P) / w, 0, 1))
def crystal(s, sh, lo, hi, k=.02, ax=None):
    s.add(sh, 'ice', k); ax = ax or (lambda P: P[:, 1]); g = lambda P: on(sh)(P) * clamp((hi - ax(P)) / (hi - lo), 0, 1) ** .8; s.paint(g, 'ice3', amount=.95)
def frosty(s, y0, y1, f=.8, seed=1, amt=.7):
    """snow and rime, thicker towards y1"""
    s.paint(lambda P: clamp(noise(f, 3, seed)(P) * .9 - .1 + clamp((P[:, 1] - y0) / (y1 - y0), 0, 1) * .7, 0, 1), 'frost', amount=amt)
mir = lambda p, s: (p[0] * s, p[1], p[2])

# --- torso: barrel breastplate with a keel, layered belly plates, war belt, fur mantle ----------------------------
t = m.seg('Torso', None, (0, 9.0, 0), 3000)
t.add(egg((0, 9.0, .1), (2.35, 1.35, 1.75)), 'under'); t.add(cap((0, 9.3, .1), (0, 12.0, .1), 1.95, 2.1), 'under', .3)
chest = egg((0, 13.1, -.05), (3.75, 2.75, 2.55)).meet(half((0, -1, .25), -11.1), .5).join(box((0, 13.4, -1.55), (4.3, 2.7, 1.9), .8).rot(-8, 0, 0, (0, 13.4, -1.5)), .9)
chest = chest.join(cap((-3.0, 14.35, .1), (3.0, 14.35, .1), 1.25), .8); keel = prism([(-3.05, 14.9), (-3.4, 13.2), (-2.55, 11.6), (-2.0, 11.2), (-1.5, 14.9)], -.22, .22, .12, 'zy')
t.add(chest, 'steel', .1).add(keel, 'edge', .25)
for i, (y, r) in enumerate(((11.35, 2.36), (10.65, 2.3), (9.98, 2.28))):                                                                    # belly lames
    b = Cloth([y - .55, y + .45], [r + .10, r - .22], .84, 1, (0, 0), cz=.0); t.add(b.panel(0, [(0, 180), (20, 180)], y - .5, 0, .24, 0, 1, 0), 'steel' if i % 2 else 'steel3', .02)
t.add(ring((0, 9.25, .1), 1.95, .42, squash=1.25).meet(egg((0, 9.25, .1), (2.75, .9, 2.25)), .05), 'leather', .02)
for a in (38, 66, 114, 150, -38, -66, -114, -150): q = math.radians(a); t.add(ball((2.42 * math.sin(q), 9.25, .1 - 2.2 * math.cos(q)), .2), 'edge', .02)
buck = around(prism([(-.42, 0), (0, 1.25), (.42, 0)], -.2, .2, .05), 6, axis='z').move(0, 9.25, -2.25).join(cyl((0, 9.25, -2.6), (0, 9.25, -2.0), .72, .08), .02)
t.add(buck, 'edge', .02); t.add(shard((0, 8.6, -2.62), (0, 9.95, -2.62), .42, 6, .5, .2, .2), 'orange', .01)
# chest edge plates and rivets
for s in (-1, 1):
    t.add(curve([(2.75 * s, 14.9, -1.55), (2.9 * s, 13.3, -2.0), (2.15 * s, 11.75, -1.95), (.3 * s, 11.05, -2.05)], .17, 10), 'edge', .05)
    for y, x, z in ((14.3, 2.45, -2.2), (13.4, 2.45, -2.45), (12.5, 2.15, -2.45)): t.add(ball((x * s, y, z), .17), 'edge', .01)
t.add(cap((0, 14.8, 0), (0, 16.0, -.25), 1.15, .95), 'under', .1)
random = np.random.RandomState(4); tufts = []
for row, (y, R, n, L, r) in enumerate(((15.0, 2.25, 17, 1.75, .55), (15.45, 1.7, 13, 1.35, .5))):
    for i in range(n):
        q = 2 * math.pi * (i + .5 * row) / n; d = np.array([math.sin(q) * 1.28, 0, -math.cos(q) * .86]); f = random.uniform(.8, 1.15); front = clamp(math.cos(q), 0, 1)
        a = np.array([0, y, .1]) + d * (R - .7); b = np.array([0, y - .15, .1]) + d * (R + .25); e = np.array([0, y - L * f * (1 - .25 * front), .1]) + d * (R + .72) + np.array([random.uniform(-.25, .25), 0, 0]); tufts.append(curve([a, b, e], [r * .9, r, .05], 5))
fur = union(*tufts, k=.12); t.add(fur, 'fur', .06); t.paint(lambda P: on(fur, .1)(P) * clamp((14.9 - P[:, 1]) / 1.5, 0, 1), 'fur2', amount=.85); t.paint(both_masks(on(fur, .1), stripes(1.6, 'x', .35, .8)), 'fur2', amount=.35)
for s in (-1, 1): t.add(cyl((1.75 * s, 14.5, -2.75), (1.75 * s, 14.5, -2.1), .5, .1), 'edge', .02).add(shard((1.75 * s, 14.05, -2.86), (1.75 * s, 14.95, -2.86), .27, 6, .5, .2, .2), 'orange', .01)
t.add(curve([(-1.7, 14.4, -2.7), (-.8, 13.85, -2.95), (0, 13.7, -3.0), (.8, 13.85, -2.95), (1.7, 14.4, -2.7)], .14, 12), 'edge', .02)
frosty(t, 12.6, 15.2, .8, 3, .55); t.paint(cracks(.55, .05, 3), 'steel2', amount=.6)

def onto(seg, pts, out=.02):
    P = np.array(pts, F)
    for _ in range(12): P = P - sdf_normal(seg.d, P, .05) * (seg.d(P) - out)[:, None] * .7
    return P
def crack(seg, pts, r):
    n = len(pts); return curve(onto(seg, pts), np.r_[np.full(n - 1, r), r * .3] if np.isscalar(r) else r, 2 * n)
r = m.seg('Runes', 'Torso', (0, 13, -2.4), 330, res=.06, glow='#4fe3ff')
for p, w in (([(-.42, 14.1, -4), (-.75, 13.6, -4), (-.55, 13.1, -4), (-1.0, 12.6, -4), (-.8, 12.0, -4), (-1.05, 11.6, -4)], .13), ([(-.75, 13.6, -4), (-1.35, 13.75, -4), (-1.75, 13.45, -4), (-2.3, 13.6, -4)], .11), ([(-1.0, 12.6, -4), (-1.55, 12.45, -4), (-1.9, 12.0, -4)], .10),
             ([(.45, 13.2, -4), (.95, 12.85, -4), (.85, 12.35, -4), (1.4, 11.95, -4)], .13), ([(.95, 12.85, -4), (1.55, 13.15, -4), (2.05, 12.95, -4), (2.3, 13.3, -4)], .11), ([(.45, 13.2, -4), (.6, 13.75, -4), (1.0, 14.0, -4)], .1)): r.add(crack(t, p, w), 'ice')

# --- head: skull with heavy brow; the crown has grown into the bone ----------------------------------------------
h = m.seg('Head', 'Torso', (0, 15.5, -.2), 4000, res=.062)
h.add(cap((0, 15.0, -.1), (0, 16.4, -.4), .8, .85), 'under')
h.add(egg((0, 17.75, -.55), (1.72, 1.55, 1.72)), 'bone', .1); h.add(box((0, 16.72, -1.25), (1.95, 1.35, 1.7), .55), 'bone', .45)
for s in (-1, 1):
    h.add(egg((1.12 * s, 16.95, -1.5), (.5, .36, .62)).rot(0, 0, 18 * s, (1.12 * s, 16.95, -1.5)), 'bone', .2)
    h.add(curve([(.22 * s, 17.42, -2.3), (.8 * s, 17.82, -2.22), (1.6 * s, 18.35, -1.3)], [.30, .34, .16], 8), 'bone', .15)          # brow, angry
    c = (.72 * s, 17.2, -2.1); h.cut(egg(c, (.52, .40, .75)).rot(0, 0, 18 * s, c), 'dark', .10)
h.cut(prism([(-.32, 16.55), (0, 17.12), (.32, 16.55), (.08, 16.66), (-.08, 16.66)], -3, -1.75, .03), 'dark', .04)
h.cut(egg((0, 15.98, -1.7), (.95, .30, 1.0)), 'dark', .05)
for i, x in enumerate((-.78, -.52, -.26, 0, .26, .52, .78)): h.add(cone((x, 16.32, -2.0 + abs(x) * .42), (x, 15.86 - .10 * (i % 2), -2.05 + abs(x) * .42), .15, .06, .03), 'tooth', .01)
for s in (-1, 1):                                                                                                            # frozen moustache
    for a, b, w in (((.3, 16.5, -2.1), (.62, 14.6, -2.75), .24), ((.6, 16.55, -2.0), (1.35, 14.9, -2.3), .24), ((.95, 16.6, -1.7), (1.85, 15.3, -1.65), .22)): h.add(shard(mir(a, s), mir(b, s), w, 5, .25, .7), 'ice', .05)
mus = lambda P: (P[:, 1] < 16.5) & (P[:, 2] < -1.4) & (np.abs(P[:, 0]) > .3)
h.add(ring((0, 18.35, -.5), 1.62, .30, squash=1.7).rot(-6, 0, 0, (0, 18.35, -.5)), 'steel', .12)
for y in (-.42, .42): h.add(ring((0, 18.35 + y, -.5), 1.76, .11).rot(-6, 0, 0, (0, 18.35, -.5)), 'edge', .02)
cs, ci = [], []
for i, (a, L, ti, w) in enumerate(((0, 3.55, 5, .56), (36, 2.6, 16, .44), (-36, 2.75, 16, .46), (72, 3.0, 27, .5), (-72, 2.55, 29, .47), (110, 2.2, 34, .44), (-110, 2.4, 32, .45), (180, 2.4, 28, .5), (146, 1.8, 34, .4), (-146, 1.9, 34, .4))):
    q = math.radians(a); d = np.array([math.sin(q), 0, -math.cos(q)]); u = d * math.sin(math.radians(ti)) + np.array([0, math.cos(math.radians(ti)), 0]); b = np.array([0, 18.45, -.5]) + d * 1.6 + np.array([0, .18 * math.cos(q), 0])
    cs.append(shard(b - u * .5, b + u * L * .62, w, 4, .35, .8, .25, turn=45)); ci.append(shard(b + u * L * .28, b + u * L, w * .72, 6, .25, .5, turn=15 * i))
h.add(union(*cs), 'steel3', .06); ci = union(*ci); crystal(h, ci, 19.2, 20.9)
h.add(shard((0, 17.85, -2.33), (0, 19.15, -2.42), .34, 4, .5, .2), 'orange', .01)
for a, b in (((-.95, 18.0, -2.0), (-1.05, 17.35, -2.6)), ((1.2, 18.0, -1.8), (1.35, 17.0, -2.3)), ((-1.6, 18.0, -.9), (-1.85, 16.6, -1.1)), ((1.65, 18.0, -.7), (1.9, 16.9, -.8))): h.add(shard(a, b, .19, 5, .3, .8), 'steel', .12)   # metal running down into the bone
face = lambda P: (P[:, 1] < 17.95) & (P[:, 1] > 15.7) & (np.abs(P[:, 0]) < 1.55)
h.paint(lambda P: cracks(.8, .05, 6)(P) * face(P) * (np.abs(P[:, 0]) > .2), 'ice3', amount=.9); h.paint(lambda P: clamp(noise(1.1, 3, 2)(P), 0, 1) * face(P), 'bone2', amount=.6)
for s in (-1, 1): h.paint(egg((.74 * s, 17.15, -2.2), (.78, .62, .9)).rot(0, 0, 18 * s, (.74 * s, 17.15, -2.2)), 'ice3', .35, .5)

j = m.seg('Jaw', 'Head', (0, 16.3, -.7), 1250, res=.07)
j.add(egg((0, 15.6, -1.5), (.88, .42, .72)), 'bone')
for s in (-1, 1): j.add(cap((1.05 * s, 16.35, -.85), (.72 * s, 15.6, -1.4), .30), 'bone', .2)
j.cut(egg((0, 15.98, -1.35), (.62, .26, .8)), 'dark', .04)
for i, x in enumerate((-.6, -.36, -.12, .12, .36, .6)): j.add(cone((x, 15.7, -1.98 + abs(x) * .45), (x, 16.08 + .08 * (i % 2), -2.0 + abs(x) * .45), .14, .05, .03), 'tooth', .01)
bd = []
for x, y, z, L, w, lean in ((0, 15.6, -1.95, 3.9, .46, 0), (-.42, 15.55, -1.85, 3.2, .4, -.10), (.44, 15.55, -1.85, 3.4, .4, .10), (-.82, 15.75, -1.5, 2.6, .37, -.22), (.84, 15.75, -1.5, 2.3, .37, .22), (-1.1, 16.1, -1.05, 1.7, .32, -.32), (1.1, 16.1, -1.05, 1.9, .32, .32), (-.2, 15.4, -1.4, 2.9, .36, -.05), (.25, 15.4, -1.4, 2.7, .36, .06)):
    bd.append(shard((x, y, z), (x + lean * L, y - L, z - .30 * L * (1 - abs(lean) * 1.8)), w, 6, .25, .8, turn=x * 60))
bd = union(*bd, k=.05); j.add(bd, 'ice', .05); j.paint(lambda P: on(bd)(P) * clamp((14.3 - P[:, 1]) / 2.4, 0, 1), 'ice2', amount=.9); j.paint(lambda P: on(bd)(P) * clamp((P[:, 1] - 14.4) / 1.2, 0, 1), 'frost', amount=.8)

e = m.seg('Eyes', 'Head', (0, 17.2, -1.9), 160, res=.05, glow='#4fe3ff')
for s in (-1, 1): e.add(egg((.72 * s, 17.2, -1.85), (.34, .19, .24)).rot(0, -16 * s, 22 * s, (.72 * s, 17.2, -1.85)), 'ice')

# --- arms -------------------------------------------------------------------------------------------------------
def arm(sx):
    X = lambda x, y, z: (x * sx, y, z); a = m.seg('ArmR' if sx > 0 else 'ArmL', 'Torso', X(4.0, 14.1, 0), 1250 if sx > 0 else 1500, atlas=1)
    a.add(cap(X(4.05, 13.9, 0), X(4.9, 10.7, .1), 1.05, .92), 'under').add(ball(X(4.9, 10.7, .1), .98), 'under', .1)
    for y, x in ((12.35, 4.45), (11.6, 4.66)): a.add(ring(X(x, y, .03), .82, .3, squash=1.5).rot(0, 0, -14 * sx, X(x, y, .03)), 'steel3', .02)
    P0 = X(4.35, 14.3, 0)
    for i, (R, dy, tl) in enumerate(((1.78, -.95, 32), (1.95, -.35, 22), (2.05, .35, 10))):                                  # stacked pauldron plates
        pl = egg((P0[0] + .12 * sx * (2 - i), P0[1] + dy - .1, 0), (R * 1.02, R * .86, R * 1.05)).cut(egg((P0[0] + .12 * sx * (2 - i), P0[1] + dy - .55, 0), (R * .86, R * .84, R * .9))).meet(half((0, -1, 0), -(P0[1] + dy - .25)), .06).rot(0, 0, -tl * sx, P0)
        a.add(pl, 'steel' if i != 1 else 'steel3', .02); a.paint(half((0, 1, 0), P0[1] + dy + .02).rot(0, 0, -tl * sx, P0).meet(pl.grow(.04)), 'edge', .04)
    if sx > 0:                                                                                                              # right: three steel blades
        for z, L in ((-1.0, 1.7), (0, 2.5), (1.05, 1.9)): a.add(shard((4.9, 15.3, z), (4.9 + L * .75, 15.5 + L, z * 1.25), .42, 4, .25, .9, flat=.6), 'edge', .05)
        frosty(a, 13.6, 16.4, .8, 5, .6)
    else:                                                                                                                   # left: overgrown by a glacier
        frosty(a, 13.4, 16.0, .8, 7, .7)
        ic = union(*[shard((-4.5 + x * .4, 15.2, z * .6), (-4.5 + x, 15.4 + L, z), w, 6, .3, .8, turn=30 * x) for x, z, L, w in ((-.9, -.1, 3.9, .78), (-2.2, .5, 2.9, .62), (.3, .9, 2.8, .58), (-1.7, -1.4, 2.4, .56), (-3.0, -.5, 1.7, .5), (-.5, -1.3, 2.1, .46), (-1.5, 1.8, 2.2, .5))]); crystal(a, ic, 15.4, 18.2)
arm(1); arm(-1)
GX, GY, GZ = 5.2, 6.85, -.1
def fore(sx):
    X = lambda x, y, z: (x * sx, y, z); f = m.seg('ForeR' if sx > 0 else 'ForeL', 'ArmR' if sx > 0 else 'ArmL', X(4.9, 10.7, .1), 1150, atlas=1)
    f.add(ball(X(4.9, 10.7, .1), .95), 'under'); f.add(cone(X(4.95, 10.4, .05), X(5.15, 7.7, -.05), 1.22, .86, .15), 'steel', .05); f.add(cone(X(4.94, 10.75, .05), X(4.98, 9.95, .05), 1.52, 1.18, .12), 'edge', .02)
    f.add(shard(X(5.1, 10.4, .9), X(5.35, 12.0, 1.9), .5, 4, .3, .8, flat=.6), 'steel3', .04)                                  # elbow fin
    f.add(ring(X(5.14, 7.85, -.05), .82, .24, squash=1.4), 'edge', .02)
    f.add(egg(X(GX + .1, GY + .1, GZ), (.92, .95, 1.15)), 'steel2', .15)
    for i in range(4):
        z = GZ - .85 + i * .56; f.add(curve([X(GX + .55, GY + .75, z), X(GX + 1.02, GY + .1, z), X(GX + .72, GY - .72, z), X(GX - .15, GY - .85, z), X(GX - .5, GY - .4, z)], [.30, .32, .30, .28, .22], 9), 'steel', .03); f.add(shard(X(GX + .75, GY + .5, z), X(GX + 1.62, GY + .5, z), .24, 4, .2, 1), 'edge', .02)
    f.add(curve([X(GX - .3, GY + .7, GZ - .8), X(GX - .75, GY + .05, GZ - .95), X(GX - .45, GY - .6, GZ - .8)], [.34, .32, .24], 6), 'steel', .04)
    f.add(prism([(-.95, 8.3), (-1.32, 9.2), (-1.35, 10.2), (-.9, 10.2), (-.85, 8.3)], -.14, .14, .05, 'zy').move(5.05 * sx, 0, 0), 'edge', .05); frosty(f, 7.5, 13.5, .9, 4, .6)
fore(1); fore(-1)

# --- legs ---------------------------------------------------------------------------------------------------------
def leg(sx):
    X = lambda x, y, z: (x * sx, y, z); S = 'R' if sx > 0 else 'L'
    a = m.seg('Thigh' + S, 'Torso', X(1.65, 8.7, .1), 560, atlas=1); a.add(cap(X(1.65, 8.6, .1), X(2.05, 4.9, -.05), 1.32, 1.0), 'under')
    a.add(cone(X(1.8, 8.0, -.05), X(2.03, 5.5, -.1), 1.48, 1.18, .2), 'steel', .05)
    a.add(prism([(-1.35, 9.4), (1.3, 9.4), (1.5, 7.3), (.1, 6.35), (-1.45, 7.3)], -.22, .22, .15, 'zy').rot(0, 0, 9 * sx).move((3.95 if sx > 0 else -3.95), .1 if sx > 0 else .1, .1).meet(half((1, 0, 0), 4.2).both() if False else ball((0, 8, 0), 9)), 'steel3', .02)
    frosty(a, 5.5, 12, .8, 6, .5)
    b = m.seg('Shin' + S, 'Thigh' + S, X(2.05, 4.9, -.05), 760, atlas=1); b.add(ball(X(2.05, 4.9, -.05), 1.05), 'under').add(cap(X(2.05, 4.8, -.05), X(2.3, 1.3, .15), 1.0, .85), 'under', .1)
    b.add(cone(X(2.1, 4.4, -.05), X(2.28, 1.25, .1), 1.38, 1.12, .15), 'steel', .05); b.add(prism([(-1.15, 1.3), (-1.65, 2.6), (-1.75, 4.2), (-1.0, 4.2), (-.9, 1.3)], -.2, .2, .08, 'zy').move(2.2 * sx, 0, 0), 'edge', .08)
    b.add(egg(X(2.05, 5.0, -.75), (1.08, .98, .85)), 'steel3', .02); b.add(shard(X(2.05, 5.0, -1.3), X(2.1, 6.1, -2.45), .42, 4, .25, .9), 'edge', .04); b.add(ring(X(2.28, 1.5, .1), 1.08, .22, squash=1.3), 'edge', .02); frosty(b, 7, 1.0, .8, 8, .7)
    f = m.seg('Foot' + S, 'Shin' + S, X(2.3, 1.2, .15), 560, atlas=1); f.add(ball(X(2.3, 1.15, .15), 1.0), 'under'); f.add(box(X(2.3, .55, -.3), (2.15, 1.1, 2.9), .4), 'steel', .15)
    for i, (z, w, y) in enumerate(((-.7, 1.18, 1.05), (-1.35, 1.12, .8), (-1.95, 1.0, .55))): f.add(egg(X(2.3, y * .45, z), (w, y * .72, .72)), 'steel3' if i % 2 == 0 else 'steel', .02)
    f.add(shard(X(2.3, .42, -2.1), X(2.3, .62, -3.35), .52, 4, .2, 1), 'edge', .05); f.add(box(X(2.3, .16, -.45), (2.35, .32, 3.4), .1), 'steel2', .02); f.cut(half((0, 1, 0), 0.)); frosty(f, 2.5, .2, .9, 9, .75)
leg(1); leg(-1)

# --- torn cape in six hinged pieces, front tabard ----------------------------------------------------------------
YS = [.3, 4, 8, 11.5, 14.0, 15.0]; RS = [5.6, 5.0, 4.35, 3.75, 3.2, 2.2]
cp = Cloth(YS, RS, .8, 13, (.05, .30), 1, cz=-.2)
def cape(name, parent, th, hw, top, y0, off, jag, teeth, tris, c, holes=()):
    q = Cloth([y for y in YS if y < top] + [top], [r for y, r in zip(YS, RS) if y < top] + [float(np.interp(top, YS, RS))], .8, 13, (.05 + .25 * (15 - top) / 15, .30), 1, cz=-.2); a = math.radians(th); R = float(np.interp(top - .2, YS, RS)) + off
    s = m.seg(name, parent, (R * math.sin(a), top - .2, -.2 - .8 * R * math.cos(a)), tris, atlas=1); H = [(0, hw), (15, hw * .92)]; g = q.edge(th, H, y0, jag, teeth); s.add(q.panel(th, H, y0, off, .3, jag, teeth), c)
    for T, y, rr in holes:
        b = math.radians(T); rad = float(np.interp(y, YS, RS)) + off; s.cut(egg((rad * math.sin(b), y, -.2 - .8 * rad * math.cos(b)), (rr * .6, rr, rr * 1.2)).displace(noise(1.6, 1), .2), 'cloth2', .02)
    s.paint(band(g, .22, .5, .06), 'edge', amount=.85); s.paint(lambda P: q.polar(P)[1] < q.R(q.polar(P)[0], P[:, 1]) + off - .05, 'cloth2')
    s.paint(lambda P: clamp(noise(.8, 3, 3)(P) * .9 + .35 - (P[:, 1] - y0) * .16, 0, 1), 'frost', amount=.75 if y0 < 3 else .4); return s
cape('CapeC', 'Torso', 180, 27, 15.0, 6.6, .30, 1.3, 40, 700, 'cloth'); cape('CapeR', 'Torso', 131, 24, 14.8, 7.0, .12, 1.4, 44, 520, 'cloth'); cape('CapeL', 'Torso', -131, 24, 14.8, 6.3, .12, 1.4, 44, 520, 'cloth')
cape('CapeC2', 'CapeC', 180, 25, 9.6, .5, -.02, 1.9, 38, 620, 'cloth', [(172, 5.0, .9), (190, 3.2, .6)]); cape('CapeR2', 'CapeR', 131, 22, 9.8, 1.6, -.18, 2.1, 40, 480, 'cloth', [(136, 4.6, .7)]); cape('CapeL2', 'CapeL', -131, 22, 9.4, .9, -.18, 2.1, 40, 480, 'cloth', [(-127, 5.4, .8)])
tb = Cloth([2.2, 5, 9.2], [2.7, 2.45, 2.15], .95, 9, (0, .16), 2); s = m.seg('Tabard', 'Torso', (0, 8.9, -1.95), 480, atlas=1); H = [(0, 27), (10, 27)]; g = tb.edge(0, H, 2.6, .8, 60, 1.0)
s.add(tb.panel(0, H, 2.6, .12, .28, .8, 60, 1.0), 'cloth'); s.paint(band(g, .18, .38, .05), 'edge')
em = around(prism([(-.12, 0), (-.12, 1.15), (0, 1.35), (.12, 1.15), (.12, 0)], -9, 9, .01), 6, axis='z').join(around(prism([(0, .55), (.42, .95), (.36, 1.03), (0, .72), (-.36, 1.03), (-.42, .95)], -9, 9, .01), 6, axis='z')).move(0, 6.3, 0); s.paint(em, 'ice', .04); s.paint(lambda P: clamp(noise(1, 3, 3)(P) * .8 + .5 - (P[:, 1] - 3) * .35, 0, 1), 'frost', amount=.8)

# --- greatsword. Rest pose: blade along -Z from the right fist, flat side up ----------------------------------------
w = m.seg('Sword', 'ForeR', (GX, GY, GZ), 1500, atlas=1); Z = lambda z: GZ - z
w.add(cyl((GX, GY, Z(-2.9)), (GX, GY, Z(1.4)), .30, .05), 'leather')
for i in range(7): w.add(ring((GX, GY, Z(-2.6 + i * .6)), .27, .10, 'z').rot(14, 0, 0, (GX, GY, Z(-2.6 + i * .6))), 'steel3', .02)
w.add(ball((GX, GY, Z(-3.1)), .52), 'edge', .05); w.add(shard((GX, GY, Z(-3.2)), (GX, GY, Z(-4.4)), .4, 6, .3, .8), 'orange', .02)
for s in (-1, 1):
    w.add(curve([(GX, GY, Z(1.35)), (GX + 1.5 * s, GY, Z(1.4)), (GX + 2.5 * s, GY, Z(2.0)), (GX + 3.0 * s, GY, Z(3.1))], [.62, .5, .38, .05], 9), 'steel', .08); w.add(shard((GX + 1.2 * s, GY, Z(1.5)), (GX + 1.75 * s, GY, Z(3.6)), .36, 5, .3, .8), 'ice', .03); w.add(ball((GX + 1.5 * s, GY, Z(1.4)), .56), 'edge', .04)
w.add(cyl((GX, GY - .72, Z(1.5)), (GX, GY + .72, Z(1.5)), .8, .12), 'edge', .03); w.add(cyl((GX, GY - .84, Z(1.5)), (GX, GY + .84, Z(1.5)), .42, .08), 'orange', .01)
R_ = [(1.6, .95), (3.2, 1.15), (3.7, 1.65), (4.3, 1.28), (6.6, 1.22), (7.0, 1.62), (7.7, 1.2), (9.8, 1.16), (10.3, 1.48), (11.0, 1.12), (13.0, 1.02)]; L_ = [(1.6, .95), (2.6, 1.15), (3.0, 1.55), (3.7, 1.25), (5.3, 1.22), (5.8, 1.72), (6.4, 1.22), (8.7, 1.18), (9.1, 1.5), (9.8, 1.14), (13.0, 1.02)]
pol = [(GX + x, Z(z)) for z, x in R_] + [(GX, Z(15.8))] + [(GX - x, Z(z)) for z, x in L_[::-1]]
flat_ = prism(pol, GY - 2, GY + 2, .01, 'xz'); blade = Shape(lambda P: np.maximum(flat_(P), (np.abs(P[:, 1] - GY) + .30 * np.abs(P[:, 0] - GX) - .52) * .95), (GX - 1.8, GY - .55, Z(15.8)), (GX + 1.8, GY + .55, Z(1.6)))
w.add(blade, 'ice', .03); w.paint(lambda P: on(blade)(P) * (P[:, 2] < Z(1.9)) * clamp((1.05 - np.abs(P[:, 0] - GX)) / .7, 0, 1), 'ice3', amount=.9); w.paint(both_masks(on(blade), cracks(.7, .06, 3)), 'frost', amount=.6)
spine = prism([(GX - .42, Z(1.6)), (GX - .34, Z(11.0)), (GX, Z(12.6)), (GX + .34, Z(11.0)), (GX + .42, Z(1.6))], GY - .62, GY + .62, .06, 'xz'); w.add(spine, 'steel2', .02)
sg = m.seg('SwordGlow', 'Sword', (GX, GY, Z(6)), 420, res=.06, glow='#4fe3ff')
for i in range(5):
    z = 3.0 + i * 1.7; k = [[(-.2, 0), (.2, .35), (-.2, .7), (.2, 1.05)], [(0, 0), (0, 1.1)], [(-.2, 1.0), (0, 0), (.2, 1.0)], [(.2, 0), (-.2, .5), (.2, 1.0)], [(0, 0), (0, 1.2)]][i]
    for s in (-1, 1): sg.add(tube([(GX + x, GY + .62 * s, Z(z + y)) for x, y in k], .085), 'ice')
    if i in (1, 4):
        for s in (-1, 1): sg.add(tube([(GX - .22, GY + .62 * s, Z(z + .3)), (GX, GY + .62 * s, Z(z + .62)), (GX + .22, GY + .62 * s, Z(z + .3))], .08), 'ice')
if __name__ == '__main__':
    from PIL import Image
    q = sys.argv[1]; load(m) if q == 'anim' else build(m, q == 'draft')
    B = P6({'ArmR': (15, 0, 14), 'ForeR': (45, 0, 0), 'Sword': (10, 0, -20), 'ArmL': (5, 0, -14), 'ForeL': (20, 0, 0), 'ThighR': (6, 0, 6), 'ThighL': (-6, 0, -6), 'FootL': (6, 0, 6), 'FootR': (-6, 0, -6)})
    sheet(m, '/tmp/k.png', pose=B, size=(480, 600), zoom=.95); Image.fromarray(np.hstack([shot(m, B, y, pitch=0, size=(600, 600), zoom=2.6, center=(0, 17, 0)) for y in (8, -45)])).save('/tmp/k2.png')
