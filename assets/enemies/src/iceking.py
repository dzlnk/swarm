from icerig import *

m = Monster('IceKing', 22, dict(steel='#1e3568', steel2='#0f1b3c', steel3='#2f5cb0', edge='#86c2f2', cloth='#1a46c4', cloth2='#102a7a', under='#0b1228', bone='#d5e8f0', bone2='#86a9bf', dark='#070b18',
    ice='#84dcff', ice2='#4fb0ff', ice3='#2563e8', frost='#e4f6ff', fur='#dcebf5', fur2='#8fb0cc', orange='#7cecff', orange2='#b5551f', leather='#2a2f45', tooth='#f4fbff'), atlas=1024)
on = lambda sh, w=.04: (lambda P: clamp(.5 - sh(P) / w, 0, 1))
def crystal(s, sh, lo, hi, k=.02, ax=None):
    s.add(sh, 'ice', k); ax = ax or (lambda P: P[:, 1]); g = lambda P: on(sh)(P) * clamp((hi - ax(P)) / (hi - lo), 0, 1) ** .8; s.paint(g, 'ice3', amount=.95)
def frosty(s, y0, y1, f=.8, seed=1, amt=.7):
    """snow and rime, thicker towards y1"""
    s.paint(lambda P: clamp(noise(f, 3, seed)(P) * .9 - .1 + clamp((P[:, 1] - y0) / (y1 - y0), 0, 1) * .7, 0, 1), 'frost', amount=amt * .55)
mir = lambda p, s: (p[0] * s, p[1], p[2])

# --- torso: barrel breastplate with a keel, layered belly plates, war belt, fur mantle ----------------------------
t = m.seg('Torso', None, (0, 9.0, 0), 2800)
t.add(egg((0, 9.0, .1), (2.35, 1.35, 1.75)), 'under'); t.add(cap((0, 9.3, .1), (0, 12.0, .1), 1.95, 2.1), 'under', .3)
chest = egg((0, 13.1, -.05), (3.75, 2.75, 2.55)).meet(half((0, -1, .25), -11.1), .5).join(box((0, 13.4, -1.55), (4.3, 2.7, 1.9), .8).rot(-8, 0, 0, (0, 13.4, -1.5)), .9)
chest = chest.join(cap((-3.0, 14.35, .1), (3.0, 14.35, .1), 1.25), .8); keel = prism([(-2.75, 13.75), (-3.3, 12.9), (-2.55, 11.6), (-2.0, 11.2), (-1.5, 13.75)], -.22, .22, .12, 'zy')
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
        if math.cos(q) > (.80 if row else .72): continue
        a = np.array([0, y, .1]) + d * (R - .7); b = np.array([0, y - .15, .1]) + d * (R + .25); e = np.array([0, y - L * f * (1 - .25 * front), .1]) + d * (R + .72) + np.array([random.uniform(-.25, .25), 0, 0]); tufts.append(curve([a, b, e], [r * .9, r, .05], 5))
fur = union(*tufts, k=.12); t.add(fur, 'fur', .06); t.paint(lambda P: on(fur, .1)(P) * clamp((14.9 - P[:, 1]) / 1.5, 0, 1), 'fur2', amount=.85); t.paint(both_masks(on(fur, .1), stripes(1.6, 'x', .35, .8)), 'fur2', amount=.35)
for s in (-1, 1): t.add(cyl((1.75 * s, 14.5, -2.75), (1.75 * s, 14.5, -2.1), .5, .1), 'edge', .02).add(shard((1.75 * s, 14.05, -2.86), (1.75 * s, 14.95, -2.86), .27, 6, .5, .2, .2), 'orange', .01)
t.add(curve([(-1.7, 14.4, -2.7), (-.8, 13.85, -2.95), (0, 13.7, -3.0), (.8, 13.85, -2.95), (1.7, 14.4, -2.7)], .14, 12), 'edge', .02)
frosty(t, 12.6, 15.2, .8, 3, .55); t.paint(cracks(.55, .05, 3), 'steel2', amount=.6)

def onto(seg, pts, out=.02):
    P = np.array(pts, F)
    for _ in range(40): P[:, 2] += (seg.d(P) - out) * .7
    return P
def crack(seg, pts, r):
    n = len(pts); return curve(onto(seg, pts), np.r_[np.full(n - 1, r), r * .3] if np.isscalar(r) else r, 2 * n)
r = m.seg('Runes', 'Torso', (0, 13, -2.4), 300, res=.06, glow='#4fe3ff')
for p, w in (([(-.42, 14.1, -4), (-.75, 13.6, -4), (-.55, 13.1, -4), (-1.0, 12.6, -4), (-.8, 12.0, -4), (-1.05, 11.6, -4)], .13), ([(-.75, 13.6, -4), (-1.35, 13.75, -4), (-1.75, 13.45, -4), (-2.3, 13.6, -4)], .11), ([(-1.0, 12.6, -4), (-1.55, 12.45, -4), (-1.9, 12.0, -4)], .10),
             ([(.45, 13.2, -4), (.95, 12.85, -4), (.85, 12.35, -4), (1.4, 11.95, -4)], .13), ([(.95, 12.85, -4), (1.55, 13.15, -4), (2.05, 12.95, -4), (2.3, 13.3, -4)], .11), ([(.45, 13.2, -4), (.6, 13.75, -4), (1.0, 14.0, -4)], .1)): r.add(crack(t, p, w), 'ice')

# --- head: skull with heavy brow; the crown has grown into the bone ----------------------------------------------
h = m.seg('Head', 'Torso', (0, 15.5, -.2), 3700, res=.062)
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
    for a, b, w in (((.45, 16.62, -2.1), (1.75, 15.35, -2.75), .22), ((.9, 16.6, -1.8), (2.15, 15.75, -1.9), .22)): h.add(shard(mir(a, s), mir(b, s), w, 5, .25, .7), 'ice', .05)
mus = lambda P: (P[:, 1] < 16.5) & (P[:, 2] < -1.4) & (np.abs(P[:, 0]) > .3)
h.add(egg((0, 18.05, -.45), (1.72, 1.42, 1.68)).meet(half((0, -1, 0), -18.2), .05), 'steel2', .02); h.add(union(*[shard((x, 18.9, z), (x * 1.5, 18.9 + L, z * 1.3 - .1), .38, 5, .3, .9) for x, z, L in ((.1, -.4, 1.5), (-.7, -.2, 1.0), (.75, .2, 1.1), (-.1, .6, 1.2))]), 'ice2', .05)
h.add(ring((0, 18.35, -.5), 1.62, .30, squash=1.7).rot(-6, 0, 0, (0, 18.35, -.5)), 'steel', .12)
for y in (-.42, .42): h.add(ring((0, 18.35 + y, -.5), 1.76, .11).rot(-6, 0, 0, (0, 18.35, -.5)), 'edge', .02)
cs, ci = [], []
for i, (a, L, ti, w) in enumerate(((0, 3.55, 5, .56), (36, 2.6, 16, .44), (-36, 2.75, 16, .46), (72, 3.0, 27, .5), (-72, 2.55, 29, .47), (110, 2.2, 34, .44), (-110, 2.4, 32, .45), (180, 2.4, 28, .5), (146, 1.8, 34, .4), (-146, 1.9, 34, .4))):
    q = math.radians(a); d = np.array([math.sin(q), 0, -math.cos(q)]); u = d * math.sin(math.radians(ti)) + np.array([0, math.cos(math.radians(ti)), 0]); b = np.array([0, 18.45, -.5]) + d * 1.6 + np.array([0, .18 * math.cos(q), 0])
    cs.append(shard(b - u * .5, b + u * L * .62, w, 4, .35, .8, .25, turn=45)); ci.append(shard(b + u * L * .28, b + u * L, w * .72, 6, .25, .5, turn=15 * i))
h.add(union(*cs), 'steel3', .06); ci = union(*ci); crystal(h, ci, 19.2, 20.9)
h.add(shard((0, 17.8, -2.42), (0, 19.2, -2.62), .38, 4, .5, .2), 'orange', .01)
for a, b in (((-.95, 18.0, -2.0), (-1.05, 17.35, -2.6)), ((1.2, 18.0, -1.8), (1.35, 17.0, -2.3)), ((-1.6, 18.0, -.9), (-1.85, 16.6, -1.1)), ((1.65, 18.0, -.7), (1.9, 16.9, -.8))): h.add(shard(a, b, .19, 5, .3, .8), 'steel', .12)   # metal running down into the bone
face = lambda P: (P[:, 1] < 17.9) & (P[:, 1] > 15.7) & (np.abs(P[:, 0]) < 1.55)
h.paint(lambda P: cracks(.8, .05, 6)(P) * face(P) * (np.abs(P[:, 0]) > .2), 'ice3', amount=.9); h.paint(lambda P: clamp(noise(1.1, 3, 2)(P), 0, 1) * face(P), 'bone2', amount=.6)
for s in (-1, 1): h.paint(egg((.74 * s, 17.15, -2.2), (.78, .62, .9)).rot(0, 0, 18 * s, (.74 * s, 17.15, -2.2)), 'ice3', .35, .5)

j = m.seg('Jaw', 'Head', (0, 16.3, -.7), 1000, res=.07)
j.add(egg((0, 15.6, -1.5), (.88, .42, .72)), 'bone')
for s in (-1, 1): j.add(cap((1.05 * s, 16.35, -.85), (.72 * s, 15.6, -1.4), .30), 'bone', .2)
j.cut(egg((0, 15.98, -1.35), (.62, .26, .8)), 'dark', .04)
for i, x in enumerate((-.6, -.36, -.12, .12, .36, .6)): j.add(cone((x, 15.7, -1.98 + abs(x) * .45), (x, 16.08 + .08 * (i % 2), -2.0 + abs(x) * .45), .14, .05, .03), 'tooth', .01)
bd = []
for x, y, z, L, w, lean in ((0, 15.6, -1.95, 3.9, .46, 0), (-.42, 15.55, -1.85, 3.2, .4, -.10), (.44, 15.55, -1.85, 3.4, .4, .10), (-.82, 15.75, -1.5, 2.6, .37, -.22), (.84, 15.75, -1.5, 2.3, .37, .22), (-1.1, 16.1, -1.05, 1.7, .32, -.32), (1.1, 16.1, -1.05, 1.9, .32, .32), (-.2, 15.4, -1.4, 2.9, .36, -.05), (.25, 15.4, -1.4, 2.7, .36, .06)):
    bd.append(shard((x, y, z), (x + lean * L, y - L, z - .25 - .62 * L * (1 - abs(lean) * 1.8)), w, 6, .25, .8, turn=x * 60))
bd = union(*bd, k=.05); j.add(bd, 'ice', .05); j.paint(lambda P: on(bd)(P) * clamp((14.3 - P[:, 1]) / 2.4, 0, 1), 'ice2', amount=.9); j.paint(lambda P: on(bd)(P) * clamp((P[:, 1] - 14.4) / 1.2, 0, 1), 'frost', amount=.8)

e = m.seg('Eyes', 'Head', (0, 17.2, -1.9), 120, res=.05, glow='#4fe3ff')
for s in (-1, 1): e.add(egg((.72 * s, 17.2, -1.85), (.34, .19, .24)).rot(0, -16 * s, 22 * s, (.72 * s, 17.2, -1.85)), 'ice')

# --- arms -------------------------------------------------------------------------------------------------------
def arm(sx):
    X = lambda x, y, z: (x * sx, y, z); a = m.seg('ArmR' if sx > 0 else 'ArmL', 'Torso', X(4.0, 14.1, 0), 1050 if sx > 0 else 1350, atlas=1)
    a.add(cap(X(4.05, 13.9, 0), X(4.9, 10.7, .1), 1.05, .92), 'under').add(ball(X(4.9, 10.7, .1), .98), 'under', .1)
    for y, x in ((12.35, 4.45), (11.6, 4.66)): a.add(ring(X(x, y, .03), .82, .3, squash=1.5).rot(0, 0, -14 * sx, X(x, y, .03)), 'steel3', .02)
    P0 = X(4.35, 14.3, 0)
    for i, (R, dy, tl) in enumerate(((1.78, -.95, 32), (1.95, -.35, 22), (2.05, .35, 10))):                                  # stacked pauldron plates
        pl = egg((P0[0] + .12 * sx * (2 - i), P0[1] + dy - .1, 0), (R * 1.02, R * .86, R * 1.05)).cut(egg((P0[0] + .12 * sx * (2 - i), P0[1] + dy - .55, 0), (R * .86, R * .84, R * .9))).meet(half((0, -1, 0), -(P0[1] + dy - .25)), .06).rot(0, 0, -tl * sx, P0)
        a.add(pl, 'steel' if i != 1 else 'steel3', .02); a.paint(half((0, 1, 0), P0[1] + dy + .02).rot(0, 0, -tl * sx, P0).meet(pl.grow(.04)), 'edge', .04)
    if sx > 0:                                                                                                              # right: three steel blades
        for z, L in ((-1.0, 1.7), (0, 2.5), (1.05, 1.9)): a.add(shard((4.9, 15.3, z), (4.9 + L * .75, 15.5 + L, z * 1.25), .52, 5, .25, .9), 'ice', .05)
        frosty(a, 13.6, 16.4, .8, 5, .6)
    else:                                                                                                                   # left: overgrown by a glacier
        frosty(a, 13.4, 16.0, .8, 7, .7)
        ic = union(*[shard((-4.5 + x * .4, 15.2, z * .6), (-4.5 + x, 15.4 + L, z), w, 6, .3, .8, turn=30 * x) for x, z, L, w in ((-.9, -.1, 3.9, .78), (-2.2, .5, 2.9, .62), (.3, .9, 2.8, .58), (-1.7, -1.4, 2.4, .56), (-3.0, -.5, 1.7, .5), (-.5, -1.3, 2.1, .46), (-1.5, 1.8, 2.2, .5))]); crystal(a, ic, 15.4, 18.2)
arm(1); arm(-1)
veins = lambda g, f, seed: g.paint(cracks(f, .05, seed), 'ice', amount=.95)      # ice breaking through the plates
for q_ in ('ArmR', 'ArmL'): veins(m.segs[q_], .42, 4)
WX, WZ = 1.36, 1.25
GX, GY, GZ = 5.2, 6.85, -.1
def fore(sx):
    X = lambda x, y, z: (x * sx, y, z); f = m.seg('ForeR' if sx > 0 else 'ForeL', 'ArmR' if sx > 0 else 'ArmL', X(4.9, 10.7,   .1), 950, atlas=1)
    f.add(ball(X(4.9, 10.7, .1), .95), 'under'); f.add(cone(X(4.95, 10.4, .05), X(5.15, 7.7, -.05), 1.22, .86, .15), 'steel', .05); f.add(cone(X(4.94, 10.75, .05), X(4.98, 9.95, .05), 1.52, 1.18, .12), 'edge', .02)
    f.add(shard(X(5.1, 10.4, .9), X(5.35, 12.0, 1.9), .55, 5, .3, .8), 'ice', .04)                                  # elbow fin
    f.add(ring(X(5.14, 7.85, -.05), .82, .24, squash=1.4), 'edge', .02)
    f.add(egg(X(GX + .1, GY + .1, GZ), (.92, .95, 1.15)), 'steel2', .15)
    for i in range(4):
        z = GZ - .85 + i * .56; f.add(curve([X(GX + .55, GY + .75, z), X(GX + 1.02, GY + .1, z), X(GX + .72, GY - .72, z), X(GX - .15, GY - .85, z), X(GX - .5, GY - .4, z)], [.30, .32, .30, .28, .22], 9), 'steel', .03); f.add(shard(X(GX + .75, GY + .5, z), X(GX + 1.7, GY + .5, z), .27, 5, .2, 1), 'ice', .02)
    f.add(curve([X(GX - .3, GY + .7, GZ - .8), X(GX - .75, GY + .05, GZ - .95), X(GX - .45, GY - .6, GZ - .8)], [.34, .32, .24], 6), 'steel', .04)
    f.add(prism([(-.95, 8.3), (-1.32, 9.2), (-1.35, 10.2), (-.9, 10.2), (-.85, 8.3)], -.14, .14, .05, 'zy').move(5.05 * sx, 0, 0), 'edge', .05); frosty(f, 7.5, 13.5, .9, 4, .6)
fore(1); fore(-1)
for q_ in ('ForeR', 'ForeL'): veins(m.segs[q_], .5, 6)

# --- legs ---------------------------------------------------------------------------------------------------------
def leg(sx):
    X = lambda x, y, z: (x * sx, y, z); S = 'R' if sx > 0 else 'L'
    a = m.seg('Thigh' + S, 'Torso', X(1.65, 8.7, .1), 450, atlas=1); a.add(cap(X(1.65, 8.6, .1), X(2.05, 4.9, -.05), 1.32, 1.0), 'under')
    a.add(cone(X(1.8, 8.0, -.05), X(2.03, 5.5, -.1), 1.48, 1.18, .2), 'steel', .05)
    a.add(prism([(-1.35, 9.4), (1.3, 9.4), (1.5, 7.3), (.1, 6.35), (-1.45, 7.3)], -.22, .22, .15, 'zy').rot(0, 0, 9 * sx).move((3.95 if sx > 0 else -3.95), .1 if sx > 0 else .1, .1).meet(half((1, 0, 0), 4.2).both() if False else ball((0, 8, 0), 9)), 'steel3', .02)
    frosty(a, 5.5, 12, .8, 6, .5)
    b = m.seg('Shin' + S, 'Thigh' + S, X(2.05, 4.9, -.05), 600, atlas=1); b.add(ball(X(2.05, 4.9, -.05), 1.05), 'under').add(cap(X(2.05, 4.8, -.05), X(2.3, 1.3, .15), 1.0, .85), 'under', .1)
    b.add(cone(X(2.1, 4.4, -.05), X(2.28, 1.25, .1), 1.38, 1.12, .15), 'steel', .05); b.add(prism([(-1.15, 1.3), (-1.65, 2.6), (-1.75, 4.2), (-1.0, 4.2), (-.9, 1.3)], -.2, .2, .08, 'zy').move(2.2 * sx, 0, 0), 'edge', .08)
    b.add(egg(X(2.05, 5.0, -.75), (1.08, .98, .85)), 'steel3', .02); b.add(shard(X(2.05, 5.0, -1.3), X(2.1, 6.3, -2.5), .5, 5, .25, .9), 'ice', .04); b.add(ring(X(2.28, 1.5, .1), 1.08, .22, squash=1.3), 'edge', .02); frosty(b, 7, 1.0, .8, 8, .7)
    f = m.seg('Foot' + S, 'Shin' + S, X(2.3, 1.2, .15), 450, atlas=1); f.add(ball(X(2.3, 1.15, .15), 1.0), 'under'); f.add(box(X(2.3, .55, -.3), (2.15, 1.1, 2.9), .4), 'steel', .15)
    for i, (z, w, y) in enumerate(((-.7, 1.18, 1.05), (-1.35, 1.12, .8), (-1.95, 1.0, .55))): f.add(egg(X(2.3, y * .45, z), (w, y * .72, .72)), 'steel3' if i % 2 == 0 else 'steel', .02)
    f.add(shard(X(2.3, .42, -2.1), X(2.3, .62, -3.35), .52, 4, .2, 1), 'edge', .05); f.add(box(X(2.3, .16, -.45), (2.35, .32, 3.4), .1), 'steel2', .02); f.cut(half((0, 1, 0), 0.)); frosty(f, 2.5, .2, .9, 9, .75)
leg(1); leg(-1)
for q_ in ('ShinR', 'ShinL', 'ThighR', 'ThighL'): veins(m.segs[q_], .5, 9)

# --- torn cape in six hinged pieces, front tabard ----------------------------------------------------------------
YS = [.3, 4, 8, 11.5, 14.0, 15.0]; RS = [5.0, 4.6, 4.15, 3.7, 3.2, 2.2]
cp = Cloth(YS, RS, .8, 13, (.05, .30), 1, cz=-.2)
def cape(name, parent, th, hw, top, y0, off, jag, teeth, tris, c, holes=()):
    q = Cloth([y for y in YS if y < top] + [top], [r for y, r in zip(YS, RS) if y < top] + [float(np.interp(top, YS, RS))], .8, 13, (.05 + .25 * (15 - top) / 15, .30), 1, cz=-.2); a = math.radians(th); R = float(np.interp(top - .2, YS, RS)) + off
    s = m.seg(name, parent, (R * math.sin(a), top - .2, -.2 - .8 * R * math.cos(a)), tris, atlas=1); H = [(0, hw), (15, hw * .92)]; g = q.edge(th, H, y0, jag, teeth); s.add(q.panel(th, H, y0, off, .3, jag, teeth), c)
    for T, y, rr in holes:
        b = math.radians(T); rad = float(np.interp(y, YS, RS)) + off; s.cut(egg((rad * math.sin(b), y, -.2 - .8 * rad * math.cos(b)), (rr * .6, rr, rr * 1.2)).displace(noise(1.6, 1), .2), 'cloth2', .02)
    s.paint(band(g, .22, .5, .06), 'edge', amount=.85); s.paint(lambda P: q.polar(P)[1] < q.R(q.polar(P)[0], P[:, 1]) + off - .05, 'cloth2')
    s.paint(lambda P: clamp(noise(.8, 3, 3)(P) * .9 + .35 - (P[:, 1] - y0) * .16, 0, 1), 'frost', amount=.75 if y0 < 3 else .4); return s
cape('CapeC', 'Torso', 180, 27, 15.0, 6.6, .30, 1.3, 40, 560, 'cloth'); cape('CapeR', 'Torso', 131, 24, 14.8, 7.0, .12, 1.4, 44, 400, 'cloth'); cape('CapeL', 'Torso', -131, 24, 14.8, 6.3, .12, 1.4, 44, 400, 'cloth')
cape('CapeC2', 'CapeC', 180, 25, 9.6, .5, -.02, 1.9, 38, 520, 'cloth', [(172, 5.0, .9), (190, 3.2, .6)]); cape('CapeR2', 'CapeR', 131, 22, 9.8, 1.6, -.18, 2.1, 40, 380, 'cloth', [(136, 4.6, .7)]); cape('CapeL2', 'CapeL', -131, 22, 9.4, .9, -.18, 2.1, 40, 380, 'cloth', [(-127, 5.4, .8)])
tb = Cloth([2.2, 5, 9.2], [2.7, 2.45, 2.15], .95, 9, (0, .16), 2); s = m.seg('Tabard', 'Torso', (0, 8.9, -1.95), 380, atlas=1); H = [(0, 27), (10, 27)]; g = tb.edge(0, H, 2.6, .8, 60, 1.0)
s.add(tb.panel(0, H, 2.6, .12, .28, .8, 60, 1.0), 'cloth'); s.paint(band(g, .18, .38, .05), 'edge')
em = around(prism([(-.12, 0), (-.12, 1.15), (0, 1.35), (.12, 1.15), (.12, 0)], -9, 9, .01), 6, axis='z').join(around(prism([(0, .55), (.42, .95), (.36, 1.03), (0, .72), (-.36, 1.03), (-.42, .95)], -9, 9, .01), 6, axis='z')).move(0, 6.3, 0); s.paint(em, 'ice', .04); s.paint(lambda P: clamp(noise(1, 3, 3)(P) * .8 + .5 - (P[:, 1] - 3) * .35, 0, 1), 'frost', amount=.8)

# --- greatsword. Rest pose: blade along -Z from the right fist, flat side up ----------------------------------------
GX *= WX; w = m.seg('Sword', 'ForeR', (GX, GY, GZ), 1350, atlas=1); Z = lambda z: GZ - z
w.add(cyl((GX, GY, Z(-2.9)), (GX, GY, Z(1.4)), .30, .05), 'leather')
for i in range(7): w.add(ring((GX, GY, Z(-2.6 + i * .6)), .27, .10, 'z').rot(14, 0, 0, (GX, GY, Z(-2.6 + i * .6))), 'steel3', .02)
w.add(ball((GX, GY, Z(-3.1)), .52), 'edge', .05); w.add(shard((GX, GY, Z(-3.2)), (GX, GY, Z(-4.4)), .4, 6, .3, .8), 'orange', .02)
for s in (-1, 1):
    w.add(curve([(GX, GY, Z(1.35)), (GX + 1.5 * s, GY, Z(1.4)), (GX + 2.5 * s, GY, Z(2.0)), (GX + 3.0 * s, GY, Z(3.1))], [.62, .5, .38, .05], 9), 'steel', .08); w.add(shard((GX + 1.2 * s, GY, Z(1.5)), (GX + 1.75 * s, GY, Z(3.6)), .36, 5, .3, .8), 'ice', .03); w.add(ball((GX + 1.5 * s, GY, Z(1.4)), .56), 'edge', .04)
w.add(cyl((GX, GY - .72, Z(1.5)), (GX, GY + .72, Z(1.5)), .8, .12), 'edge', .03); w.add(cyl((GX, GY - .84, Z(1.5)), (GX, GY + .84, Z(1.5)), .42, .08), 'orange', .01)
R_ = [(1.6, .95), (3.2, 1.15), (3.7, 1.65), (4.3, 1.28), (6.6, 1.22), (7.0, 1.62), (7.7, 1.2), (9.8, 1.16), (10.3, 1.48), (11.0, 1.12), (13.0, 1.02)]; L_ = [(1.6, .95), (2.6, 1.15), (3.0, 1.55), (3.7, 1.25), (5.3, 1.22), (5.8, 1.72), (6.4, 1.22), (8.7, 1.18), (9.1, 1.5), (9.8, 1.14), (13.0, 1.02)]
R_, L_ = [[(z, x * 1.3) for z, x in q_] for q_ in (R_, L_)]
pol = [(GX + x, Z(z)) for z, x in R_] + [(GX, Z(15.8))] + [(GX - x, Z(z)) for z, x in L_[::-1]]
flat_ = prism(pol, GY - 2, GY + 2, .01, 'xz'); blade = Shape(lambda P: np.maximum(flat_(P), (np.abs(P[:, 1] - GY) +   .23 * np.abs(P[:, 0] - GX) - .56) * .95), (GX - 2.4, GY - .6, Z(15.8)), (GX + 2.4, GY + .6, Z(1.6)))
w.add(blade, 'ice', .03); w.paint(lambda P: on(blade)(P) * (P[:, 2] < Z(1.9)) * clamp((1.35 - np.abs(P[:, 0] - GX)) / .9, 0, 1), 'ice3', amount=.9); w.paint(both_masks(on(blade), cracks(.7, .06, 3)), 'frost', amount=.6)
spine = prism([(GX - .52, Z(1.6)), (GX - .42, Z(11.0)), (GX, Z(12.6)), (GX + .42, Z(11.0)), (GX + .52, Z(1.6))], GY - .66, GY + .66, .06, 'xz'); w.add(spine, 'steel2', .02)
sg = m.seg('SwordGlow', 'Sword', (GX, GY, Z(6)), 380, res=.06, glow='#4fe3ff')
for i in range(5):
    z = 3.0 + i * 1.7; k = [[(-.2, 0), (.2, .35), (-.2, .7), (.2, 1.05)], [(0, 0), (0, 1.1)], [(-.2, 1.0), (0, 0), (.2, 1.0)], [(.2, 0), (-.2, .5), (.2, 1.0)], [(0, 0), (0, 1.2)]][i]
    for s in (-1, 1): sg.add(tube([(GX + x, GY + .66 * s, Z(z + y)) for x, y in k], .085), 'ice')
    if i in (1, 4):
        for s in (-1, 1): sg.add(tube([(GX - .22, GY + .66 * s, Z(z + .3)), (GX, GY + .66 * s, Z(z + .62)), (GX + .22, GY + .66 * s, Z(z + .3))], .08), 'ice')

def widen(g, kx, kz):
    f = v3((kx, 1, kz)); g.pivot = g.pivot * f; W = lambda h: Shape(lambda P: h.f(P / f) * 1.03, h.lo * f, h.hi * f)
    g.ops = [(o, W(h), c, r, x) for o, h, c, r, x in g.ops]; g.paints = [(W(q) if isinstance(q, Shape) else (lambda P, q=q: q(P / f)), c, a, b) for q, c, a, b in g.paints]
def bulk(g, cx, k, cy=0, ky=1.):
    c, f = v3((cx, cy, 0)), v3((k, ky, k)); W = lambda h: Shape(lambda P: h.f((P - c) / f + c) * 1.05, (h.lo - c) * f + c, (h.hi - c) * f + c)
    g.ops = [(o, W(h), q, a, x) for o, h, q, a, x in g.ops]; g.paints = [(W(q) if isinstance(q, Shape) else (lambda P, q=q: q((P - c) / f + c)), h, a, b) for q, h, a, b in g.paints]
for s_, x_ in (('R', 1), ('L', -1)): bulk(m.segs['Fore' + s_], 5.2 * x_, 1.2, 6.85, 1.04); bulk(m.segs['Arm' + s_], 4.1 * x_, 1.12, 14.1, 1.12)
for n_, g_ in m.segs.items():
    if n_ in ('Head', 'Jaw', 'Eyes'): widen(g_, 1.14, 1.12)
    elif n_ not in ('Sword', 'SwordGlow'): widen(g_, WX, WZ)

# === animation ====================================================================================================
# '@FootR/L': ankle position in the world, pitch, yaw. '@HandR/L': fist in torso rest coordinates + elbow direction.
# '@Sword': world orientation (90 = point up, -90 = point down, y turns). '@Grip': world place of the grip + weight. '@LW': left hand on the grip.
AX, AZ, SPEED, ST = 2.3 * WX, .15 * WZ, 8.5, .62
worst = {}; HS = np.array([1.16, 1, 1.14])
def solve(s):
    t = s.t; k = s.aux['@Shake'][0]; n = lambda f, q: math.sin(t * f + q) * k
    if k:
        for seg, a in (('Torso', .7), ('Head', 1.5), ('Jaw', 1.6)): s.pose[seg] = s.pose[seg] + np.array([a * n(57, 0), a * .6 * n(47, 2), a * .8 * n(52, 1), 0, 0, 0])
    R, T = s.W()['Torso']; tab = 0
    for S, sx in (('R', 1), ('L', -1)):
        x, y, z, pitch, yaw = s.aux['@Foot' + S][:5]; x = x * 1.22
        if s.name == 'walk':
            p = (t / s.dur + (0 if sx > 0 else .5)) % 1; x, yaw, D = 3.3 * sx, -9 * sx, SPEED * s.dur
            if p < ST: u = p / ST; z = -4.0 + D * p; pitch = 14 * max(0, 1 - u / .14) - 38 * max(0, (u - .68) / .32) ** 1.5; y = 1.2
            else: q = (p - ST) / (1 - ST); e = q * q * (3 - 2 * q); z = -4.0 + D * ST * (1 - e); pitch = -38 + 52 * min(1, q * 1.25) ** 1.3; y = 1.2 + 1.9 * math.sin(math.pi * q) ** 1.2
        F_ = R3((pitch, yaw, 0)); low = min((F_ @ np.array(p_))[1] for p_ in ((0, -1.2, -2.3 * WZ), (0, -1.2, 1.1 * WZ))); y = y + max(0, -1.2 - low)
        kp = R3((0, yaw, 0)) @ np.array([.12 * sx, 0, -1.]); er = s.reach('Thigh' + S, 'Shin' + S, (AX * sx, 1.2, AZ), (x, y, z), kp)
        if s.name not in ('death', 'spawn') and er > worst.get(s.name, (.05,))[0]: worst[s.name] = (round(er, 2), round(t, 2), S)
        s.turn('Foot' + S, F_); knee = R.T @ (s.at('Shin' + S, m.segs['Shin' + S].pivot) - T); hip = m.segs['Thigh' + S].pivot; tab = max(tab, math.degrees(math.atan2(hip[2] - knee[2], max(hip[1] - knee[1], .3))))
    s.pose['Tabard'] = s.pose['Tabard'] + np.array([.75 * max(0, tab - 4), 0, 0, 0, 0, 0])
    v = s.aux['@HandR']; g = s.aux['@Grip']; H = R @ (v[:3] * HS + np.array([n(61, 1), n(50, 0), 0]) * .06) + T; H = H + (g[:3] - H) * g[3]; s.reach('ArmR', 'ForeR', (GX, GY, GZ), H, R @ v[3:6], rest=(0, 0, 1)); s.turn('Sword', R3(s.aux['@Sword'][:3]))
    v = s.aux['@HandL']; H = R @ (v[:3] * HS + np.array([n(55, 3), n(63, 0), 0]) * .06) + T; w = s.aux['@LW'][0]; H = H + (s.at('Sword', (GX, GY, GZ + 2.0)) - H) * w; s.reach('ArmL', 'ForeL', (-GX, GY, GZ), H, R @ v[3:6], rest=(0, 0, 1))
    f = 2 * math.pi * max(1, round(s.dur * .9)) / s.dur; w = s.aux['@Wind']; a = .3 * abs(w[2]) + 4; w += np.array([a * math.sin(f * t + 1), 0, a * math.sin(f * t), 0, 0, 0])
def dyn(seg, tip, lim, **k): return dict(seg=seg, tip=(tip[0] * WX, tip[1], tip[2] * WZ), lim=lim, **{**dict(k=11, g=16, c=3.2), **k})
c_ = lambda th, r, y: (r * math.sin(math.radians(th)), y, -.2 - .8 * r * math.cos(math.radians(th)))
bk = Baker(m, {}, solve, [dyn('CapeC', c_(180, 4.4, 7), (-60, 2, 14, 8)), dyn('CapeR', c_(131, 4.4, 7), (-48, 2, (-2, 28), 8)), dyn('CapeL', c_(-131, 4.4, 7), (-48, 2, (-28, 2), 8)),
    dyn('CapeC2', c_(180, 5.0, .8), (-34, 10, 12, 6), k=9), dyn('CapeR2', c_(131, 4.9, 1.6), (-30, 8, 12, 6), k=9), dyn('CapeL2', c_(-131, 4.9, 1.2), (-30, 8, 12, 6), k=9), dyn('Tabard', (0, 2.8, -2.6), (-4, 30, 12, 6), k=30, g=10, c=6)])
bk.touched = ('ThighR', 'ThighL', 'ShinR', 'ShinL', 'FootR', 'FootL', 'ArmR', 'ArmL', 'ForeR', 'ForeL', 'Sword')
O = lambda **k: {('@' + a if a in ('HandR', 'HandL', 'FootR', 'FootL', 'Sword', 'Grip', 'LW', 'Wind', 'Shake') else a): v for a, v in k.items()}
FR, FL = (3.1, 1.2, -.9, 0, -14), (-3.1, 1.2, 1.0, 0, 18)
I = O(Torso=(-5, -4, 0, 0, -.45, 0), Head=(-2, 4, 0), Jaw=(0, 0, 0), Eyes=(0, 0, 0), Runes=(0, 0, 0), FootR=FR, FootL=FL, HandR=(6.5, 9.0, -3.0, .8, -.6, .8), HandL=(-6.6, 8.3, -2.0, -.9, -.3, .8), Sword=(64, -38, 0), Grip=(6, 8.5, -3.4, 0), LW=(0,), Wind=(0, 0, 0), Shake=(0,))
bk.base = I
bk.clip('idle', 4.0, [(0, 'spline', I), (1.1, 'spline', O(Torso=(-3, -5, 1, .12, -.25, 0), Head=(-5, 8, -3), HandR=(6.6, 9.4, -2.9, .8, -.6, .8), HandL=(-6.8, 8.7, -1.8, -.9, -.3, .8), Sword=(67, -36, 0))),
    (2.2, 'spline', O(Torso=(-5, -2, -1, -.05, -.4, 0), Head=(-1, -6, 2), HandR=(6.5, 9.1, -3.1, .8, -.6, .8), HandL=(-6.5, 8.4, -2.4, -.9, -.3, .8), Sword=(62, -40, 0))), (3.1, 'spline', O(Torso=(-7, -3, -.5, -.1, -.62, 0), Head=(1, -2, 3), Sword=(60, -40, 0))), (4.0, 'spline', I)], loop=True)
W0 = O(Torso=(-11, -8, 0, 0, -1.3, 0), Head=(6, 6, 0), HandR=(6.7, 8.5, -1.6, .8, -.6, .8), HandL=(-6.3, 8.6, -3.4, -.9, -.4, .7), Sword=(50, -46, 0), Wind=(0, 0, 38))
bk.clip('walk', 1.6, [(0, 'spline', W0), (.16, 'spline', O(Torso=(-13, -6, -3, .3, -1.5, 0), Head=(9, 4, 2))), (.45, 'spline', O(Torso=(-9, 0, -4, .5, -.75, 0), Head=(4, 0, 3))),
    (.8, 'spline', O(Torso=(-11, 8, 0, 0, -1.3, 0), Head=(6, -6, 0), HandR=(6.5, 9.2, -3.4, .8, -.6, .8), HandL=(-6.7, 8.2, -.2, -.9, -.4, .7), Sword=(57, -36, 0))), (.96, 'spline', O(Torso=(-13, 6, 3, -.3, -1.5, 0), Head=(9, -4, -2))), (1.25, 'spline', O(Torso=(-9, 0, 4, -.5, -.75, 0), Head=(4, 0, -3))), (1.6, 'spline', W0)], loop=True, events={'step': .03, 'step2': .83})
bk.clip('attack', .95, [(0, 'spline', I), (.34, 'out', O(Torso=(4, -40, -3, .5, -.8, .7), Head=(-4, 34, 0), HandR=(7.6, 11.2, 1.0, .5, -.6, .8), HandL=(-3.4, 10.4, -4.6, -.9, -.4, .4), Sword=(26, -128, 0), Jaw=(-6, 0, 0))), (.40, 'linear', O(Torso=(5, -43, -3, .55, -.8, .75), Sword=(28, -134, 0))),
    (.50, 'in', O(Torso=(-17, 8, 0, -.1, -1.3, -.8), HandR=(3.6, 9.6, -6.0, .9, -.3, .3), HandL=(-7, 9.4, -.6, -.9, -.3, .8), Sword=(-10, -18, 0), Head=(10, -6, 0), Jaw=(-22, 0, 0))), (.60, 'out', O(Torso=(-20, 36, 5, -.5, -1.3, -.9), HandR=(-.6, 9.4, -5.6, .9, -.4, .2), Sword=(-2, 74, 0), Head=(10, -28, 0))), (.68, 'out', O(Torso=(-19, 40, 5, -.5, -1.3, -.9), Sword=(2, 88, 0))), (.95, 'smooth', I)], events={'hit': .5})
bk.clip('hit', .35, [(0, 'spline', I), (.09, 'out', O(Torso=(5, 7, 3, 0, -.6, .3), Head=(12, -10, 5), Jaw=(-14, 0, 0), HandL=(-7, 9.4, -1.2, -.9, -.3, .8), Sword=(72, -40, 0))), (.35, 'smooth', I)])
bk.clip('roar', 2.0, [(0, 'spline', I), (.5, 'smooth', O(Torso=(-24, 6, 0, 0, -1.7, .4), Head=(-12, 0, 0), HandR=(5.0, 8.2, -4.4, .8, -.6, .6), HandL=(-4.4, 8.4, -4.6, -.9, -.4, .6), Sword=(38, -20, 0))), (.6, 'linear', O(Torso=(-26, 6, 0, 0, -1.8, .4))),
    (.76, 'out', O(Torso=(13, 0, 0, 0, -.7, .2), Head=(22, 0, 0), Jaw=(-34, 0, 0), HandR=(10.0, 12.8, -1.8, .2, -1, .6), HandL=(-9.8, 14.2, -1.8, -.2, -1, .6), Sword=(66, -78, 0), Shake=(1,))), (1.4, 'linear', O(Torso=(10, 0, 0, 0, -.8, .2), Head=(24, 4, 0), Jaw=(-31, 0, 0), HandR=(9.8, 12.4, -2.0, .2, -1, .6), HandL=(-9.7, 13.8, -2.0, -.2, -1, .6), Shake=(.9,))), (2.0, 'smooth', I)], events={'roar': .74})
SL = [(.35, 'smooth', O(Torso=(-10, -14, 0, .3, -1.3, 0), Head=(0, 10, 0), HandR=(4.6, 9.0, -4.8, .9, -.5, .4), Sword=(48, -20, 0), LW=(.7,))), (.9, 'smooth', O(Torso=(15, 0, 0, 0, -.7, .7), Head=(2, 0, 0), HandR=(1.6, 18.2, -2.6, 1, .1, -.1), Sword=(118, 0, 0), LW=(1,), Jaw=(-10, 0, 0))), (1.02, 'linear', O(Torso=(17, 0, 0, 0, -.75, .8), HandR=(1.5, 18.3, -2.0, 1, .1, -.1), Sword=(126, 0, 0)))]
bk.clip('slam', 2.2, [(0, 'spline', I)] + SL + [(1.16, 'in', O(Torso=(-34, 0, 0, 0, -2.2, -.9), Head=(18, 0, 0), HandR=(1.1, 10.8, -6.2, 1, -.1, .3), Sword=(-27, 0, 0), Jaw=(-30, 0, 0))), (1.26, 'out', O(Torso=(-37, 0, 0, 0, -2.4, -1.0), Sword=(-29, 0, 0))), (1.6, 'smooth', O(Torso=(-35, 0, 0, 0, -2.3, -.9), LW=(1,), HandR=(1.1, 10.8, -6.2, 1, -.1, .3), Sword=(-28, 0, 0), Jaw=(-12, 0, 0))), (2.2, 'smooth', I)], events={'hit': 1.15})
bk.clip('charge', 1.6, [(0, 'spline', I), (.8, 'smooth', O(Torso=(2, -34, 0, .3, -1.9, 1.4), Head=(-6, 30, 0), HandR=(7.8, 9.4, 2.4, .6, -.4, .8), HandL=(-3.6, 9.6, -4.8, -.9, -.4, .5), Sword=(4, -140, 0), FootL=(-3.1, 1.2, -2.2, 0, 10), FootR=(3.3, 1.2, 3.0, 0, -30))), (1.0, 'linear', O(Torso=(4, -36, 0, .3, -2.1, 1.7))),
    (1.14, 'in', O(Torso=(-40, -30, 0, 0, -2.0, -1.4), Head=(30, 26, 0), HandR=(7.6, 9.6, 2.6, .6, -.2, .8), HandL=(-4.0, 11.6, -5.0, -.9, -.5, .3), Sword=(6, -152, 0), FootL=(-2.7, 1.2, -4.4, 0, 6), FootR=(2.8, 1.5, 4.6, -45, -10), Jaw=(-26, 0, 0), Wind=(0, 0, 80), Shake=(.4,))), (1.6, 'smooth', O(Torso=(-42, -30, 0, 0, -2.0, -1.5)))], events={'hit': 1.02}, hold=True)
bk.clip('rain', 2.2, [(0, 'spline', I), (.6, 'smooth', O(Torso=(-20, 14, 0, -.2, -1.5, .2), Head=(-8, -10, 0), HandR=(4.6, 7.8, -4.6, .9, -.4, .5), HandL=(-4.6, 8.6, -4.4, -.9, -.4, .5), Sword=(48, -10, 0))), (.72, 'linear', O(Torso=(-22, 15, 0, -.2, -1.6, .2))),
    (1.05, 'in', O(Torso=(13, -10, 3, .1, -.4, .2), Head=(26, 8, 0), HandR=(5.6, 20.2, -1.8, .8, 0, .6), HandL=(-8.4, 10.6, -1.6, -.4, -1, .6), Sword=(92, 0, 0), Jaw=(-32, 0, 0), Shake=(.8,))), (1.65, 'linear', O(Torso=(12, -8, 3, .1, -.45, .2), Head=(28, 6, 0), HandR=(5.6, 20.3, -1.6, .8, 0, .6), Sword=(95, 0, 0), Shake=(.7,), Jaw=(-28, 0, 0))), (2.2, 'smooth', I)], events={'hit': 1.07})
bk.clip('summon', 2.2, [(0, 'spline', I), (.7, 'smooth', O(Torso=(-34, -18, 0, 0, -2.4, .3), Head=(14, 12, 0), HandL=(-4.6, 6.0, -5.0, -1, -.2, .5), HandR=(7.2, 9.0, -.6, .8, -.6, .8), Sword=(34, -80, 0))), (.92, 'linear', O(Torso=(-37, -20, 0, 0, -2.6, .3))),
    (1.2, 'smooth', O(Torso=(9, 14, -3, 0, -.6, .1), Head=(14, -10, 0), HandL=(-6.8, 17.6, -4.2, -1, -.7, .3), HandR=(7.6, 9.6, -1.4, .8, -.6, .8), Sword=(56, -70, 0), Jaw=(-26, 0, 0), Shake=(.6,))), (1.65, 'linear', O(Torso=(8, 12, -3, 0, -.65, .1), HandL=(-6.9, 17.9, -4.0, -1, -.7, .3), Shake=(.5,))), (2.2, 'smooth', I)], events={'hit': 1.12})
dn = lambda f, d: (f[0], f[1] + d) + f[2:]
bk.clip('spawn', .9, [(0, 'hold', O(Torso=(-20, 0, 0, 0, -30, 0), FootR=dn(FR, -29.5), FootL=dn(FL, -29.5), HandR=(4.6, 9, -4.4, .8, -.6, .6), Sword=(90, 0, 0))), (.6, 'out', O(Torso=(5, -4, 0, 0, .3, 0), FootR=dn(FR, .5), FootL=dn(FL, .5), Head=(12, 0, 0), HandL=(-8, 10, -1.5, -.9, -.3, .8), Sword=(74, -40, 0))), (.72, 'in', O(FootR=FR, FootL=FL, Torso=(-10, -4, 0, 0, -1.0, 0))), (.9, 'smooth', I)], events={'burst': .15})
KR, KL = (2.6, 1.5, 4.1, -62, -6), (-3.0, 1.2, -3.3, 0, 10)
OFF = dict(Eyes=(0, 0, 0, 0, 0, 1.3), Runes=(0, 0, 0, 0, 0, 1.0))
bk.clip('death', 3.0, [(0, 'spline', I), (.15, 'out', O(Torso=(14, 10, 4, 0, -.7, .7), Head=(24, -12, 8), Jaw=(-34, 0, 0), HandL=(-8.4, 11.4, -1.6, -.4, -1, .6), Sword=(78, -60, 0), Shake=(1,))),
    (.55, 'smooth', O(Torso=(-6, -12, -6, .6, -1.6, 1.2), Head=(6, 14, -10), HandL=(-1.6, 11.6, -4.0, -1, -.5, .2), FootR=(3.6, 1.2, 1.6, 0, -24), HandR=(6.8, 10.5, -3.4, .8, -.5, .8), Sword=(30, -30, 0), Jaw=(-18, 0, 0), Shake=(.6,), Grip=(3.6, 8.4, -5.4, 0))),
    (1.0, 'in', O(Torso=(-18, 0, 4, 0, -4.2, .3), Head=(-18, 0, 6), Grip=(3.0, 7.4, -5.6, 1), Sword=(-88, 0, 0), FootR=(2.8, 1.5, 4.4, -62, -8), FootL=(-3.0, 1.2, -2.8, 0, 10))), (1.1, 'out', O(Torso=(-21, 0, 4, 0, -4.35, .3))), (1.55, 'smooth', O(Torso=(-14, 0, 5, 0, -4.2, .3), Head=(10, 10, 0), Jaw=(-28, 0, 0), HandL=(-1.6, 11.6, -4.0, -1, -.5, .2), Shake=(.8,), **{k: (0,) * 6 for k in OFF}, FootL=(-3.0, 1.2, -2.8, 0, 10))),
    (1.75, 'smooth', O(Head=(-26, 0, 6), Torso=(-16, 0, 5, 0, -4.2, .3), Shake=(0,), Jaw=(-8, 0, 0), Grip=(3.0, 7.4, -5.6, 1), FootR=(2.8, 1.5, 4.4, -62, -8), Sword=(-88, 0, 0), **OFF)), (2.18, 'in', O(Torso=(-82, 6, 4, 0, -5.7, -1.4), Head=(20, 22, 0), Sword=(-3, 34, 0), Grip=(5.2, 1.5, -10.5, 1), HandL=(-7.0, 17.0, -2.4, -1, 0, .5), FootL=(-3.0, 1.4, 5.4, -75, 8), FootR=(2.8, 1.4, 6.0, -75, -8))),
    (2.28, 'out', O(Torso=(-79, 6, 4, 0, -5.35, -1.4))), (2.4, 'in', O(Torso=(-82, 6, 4, 0, -5.7, -1.4), Head=(18, 24, 0), Grip=(5.2, 1.3, -10.5, 1), Sword=(-3, 34, 0), FootL=(-3.0, 1.4, 5.4, -75, 8), FootR=(2.8, 1.4, 6.0, -75, -8))), (3.0, 'in', O(Torso=(-82, 6, 4, 0, -17.5, -1.4), Grip=(5.2, -9, -10.5, 1), FootL=(-3.0, -10.5, 5.4, -75, 8), FootR=(2.8, -10, 6.0, -75, -8)))], events={'step': 1.0, 'fall': 2.17}, hold=True)
G0 = (0, 7.2, -7.2, 1); DN = (-90, 0, 0); K0 = O(Torso=(-27, 0, 0, 0, -4.45, .7), Head=(-34, 0, 0), Sword=DN, Grip=G0, LW=(1,), FootR=KR, FootL=KL, HandR=(5, 9, -4, 1, -.5, .3), HandL=(-5, 9, -4, -1, -.5, .3), **OFF)
UP = O(HandR=(5.4, 20.4, -1.6, .8, 0, .6), Sword=(92, 0, 0))
bk.clip('intro', 7.0, [(0, 'hold', K0), (.8, 'linear', K0), (1.25, 'smooth', O(Torso=(-33, 0, 0, 0, -4.1, .3), Head=(-30, 0, 0), FootR=KR, FootL=KL)), (1.75, 'smooth', O(Torso=(-32, 2, 2, -.7, -2.4, -.9), FootR=(2.8, 1.9, 3.7, -58, -8), FootL=KL)), (2.1, 'smooth', O(Torso=(-24, 0, 1, -.4, -1.3, -1.0), Head=(-26, 0, 0), FootR=(3.2, 1.2, .2, 0, -14))),
    (2.55, 'smooth', O(Torso=(-10, 0, 0, 0, -.75, -.9), Head=(-28, 0, 0), FootL=KL, FootR=(3.2, 1.2, .2, 0, -14), **OFF)), (2.72, 'out', O(Eyes=(0, 0, 0), Runes=(0, 0, 0), Head=(-8, 0, 0))), (2.9, 'smooth', O(Torso=(-34, 0, 0, 0, -2.5, -.3), Head=(20, 0, 0), Shake=(0,), Jaw=(0, 0, 0))), (3.2, 'linear', O(Torso=(-35, 0, 0, 0, -2.6, -.3), Head=(21, 0, 0), Grip=G0, LW=(1,), Sword=DN, Shake=(.3,), HandR=(4, 14, -6, 1, -.5, .3), HandL=(-5, 13, -5, -1, -.5, .3))),
    (3.33, 'out', O(Torso=(16, 0, 0, 0, -.9, -.5), Head=(24, 0, 0), Jaw=(-38, 0, 0), Grip=(8, 13, -3, 0), LW=(0,), HandR=(10.2, 13.0, -2.2, .2, -1, .6), HandL=(-10.0, 14.6, -2.0, -.2, -1, .6), Sword=(66, -80, 0), Shake=(1.3,), Wind=(0, 10, 40))), (3.48, 'out', O(Torso=(12, 0, 0, 0, -1.1, -.5), Jaw=(-35, 0, 0))), (4.15, 'linear', O(Torso=(9, 0, 0, 0, -1.2, -.5), Head=(27, 0, 0), Jaw=(-34, 0, 0), HandR=(10.0, 12.6, -2.4, .2, -1, .6), HandL=(-9.8, 14.2, -2.2, -.2, -1, .6), Sword=(63, -76, 0), Shake=(1,), Wind=(0, 10, 30))),
    (4.62, 'smooth', O(Torso=(12, -10, 3, 0, -.75, -.6), Head=(24, 8, 0), Jaw=(-8, 0, 0), HandL=(-7.6, 10.4, -2.6, -.4, -1, .6), Shake=(.2,), Wind=(0, 0, 0), **UP)), (4.95, 'smooth', O(Torso=(16, 0, 0, 0, -.8, .1), Head=(20, 0, 0), HandR=(1.6, 18.6, -2.2, 1, .1, -.1), Sword=(108, 0, 0), LW=(1,), Shake=(.4,))),
    (5.12, 'in', O(Torso=(-38, 0, 0, 0, -3.0, -1.0), Head=(22, 0, 0), Jaw=(-34, 0, 0), HandR=(1.0, 11.0, -6.0, 1, -.1, .3), Sword=(-52, 0, 0))), (5.22, 'out', O(Torso=(-41, 0, 0, 0, -3.2, -1.1), Sword=(-54, 0, 0), Shake=(1,))), (5.7, 'smooth', O(Torso=(-38, 0, 0, 0, -3.0, -1.0), Head=(26, 0, 0), HandR=(1.0, 11.0, -6.0, 1, -.1, .3), Sword=(-53, 0, 0), LW=(1,), Jaw=(-14, 0, 0), Shake=(0,), FootL=KL, FootR=(3.2, 1.2, .2, 0, -14))),
    (6.05, 'smooth', O(Torso=(-14, -8, 0, 0, -1.7, -.6), HandR=(4.6, 10.2, -5.0, .9, -.4, .4), Sword=(20, -16, 0), LW=(0,), FootL=(-3.1, 2.1, -1.0, 0, 14))), (6.35, 'smooth', O(Torso=(-6, -7, -1, .2, -.8, -.1), Head=(-10, 7, 0), Jaw=(0, 0, 0), HandR=(6.8, 9.6, -3.0, .8, -.6, .8), HandL=(-6.9, 8.6, -2.2, -.9, -.3, .8), Sword=(66, -40, 0), FootL=FL, FootR=(3.2, 1.2, .2, 0, -14))),
    (6.55, 'smooth', O(FootR=(3.15, 1.9, -.4, 0, -14))), (6.72, 'smooth', O(Torso=(-8, -5, 0, 0, -.7, 0), Head=(-9, 6, 0), FootR=FR)), (7.0, 'smooth', I)], events={'rise': .8, 'step': 2.1, 'burst': 3.2, 'roar': 3.35, 'whoosh': 5.0, 'signature': 5.12})
print('  IK out of reach:', worst)

if __name__ == '__main__':
    from PIL import Image
    q = sys.argv[1]; load(m) if q == 'anim' else build(m, q == 'draft'); I0 = m.pose('idle', 0); S = (250, 300)
    if q != 'anim': sheet(m, pose=I0, size=(480, 560), zoom=.86)
    row = lambda c, ts, yaw=35, **k: [shot(m, m.pose(c, t), yaw, size=S, **{**dict(zoom=.72, center=(0, 12, 0)), **k}) for t in ts]
    top = np.hstack([shot(m, I0, y, size=(500, 500), zoom=z, center=c, pitch=p) for y, z, c, p in ((25, .82, (0, 11, 0), -4), (180, .82, (0, 11, 0), 8), (8, 2.6, (0, 16.8, 0), 0), (-60, .82, (0, 11, 0), 8))])
    g1 = row('intro', (.5, 1.5, 2.1, 2.55, 3.1, 3.27, 3.4, 4.1, 4.62, 4.95, 5.05, 5.12, 5.6, 6.05, 6.35, 7), 25, pitch=-4)
    g2 = row('walk', (0, .2, .4, .6), 80) + row('attack', (.4, .5, .6)) + row('slam', (.35,)) + row('slam', (1.0, 1.16)) + row('charge', (.95, 1.3)) + row('rain', (1.2,)) + row('summon', (.9, 1.3)) + row('roar', (.9,)); g3 = row('death', (.15, .55, 1.05, 1.55, 1.75, 2.0, 2.18, 2.8), 60)
    G = lambda l: np.vstack([np.hstack(l[i:i + 8]) for i in range(0, len(l), 8)]); Image.fromarray(np.vstack([top, G(g1)])).save(os.path.join(PREV, 'IceKing_intro.png')); Image.fromarray(G(g2 + g3)).save(os.path.join(PREV, 'IceKing_clips.png'))
