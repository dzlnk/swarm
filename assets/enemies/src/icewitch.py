from icerig import *

m = Monster('IceWitch', 16, dict(robe='#1c3068', robe2='#0e1838', robe3='#2f57a8', lining='#070b1c', frost='#a9e4f7', trim='#8fb6d8', ice='#8deaff', ice2='#3f9cf0', ice3='#1c4fc4',
    face='#e2f3f8', face2='#8ebfd6', dark='#0a1024', hair='#dff2fb', hair2='#7fb2d6', metal='#a9bdd2', metal2='#4b5f82', wood='#27304d', orange='#ff9a3c', orange2='#c9551c', tooth='#f4fbff', hand='#9fc6d8', hand2='#4f7fa3', nail='#101a38'),
    atlas=1024)

LIP = lambda P: noise(1.3, 2, 6)(P)
def icy(s, sh, k=.0): s.add(sh, 'ice', k); return s
def crystal_paint(s, mask, lo, hi, axis=lambda P: P[:, 1]):
    """deep blue at the root of a crystal, pale at the tip"""
    s.paint(lambda P: mask(P) * clamp((hi - axis(P)) / (hi - lo), 0, 1) ** .8, 'ice3', amount=.95)

# --- torso: corset, brooch, layered mantle with frozen spikes, high crystal collar -----------------------------
t = m.seg('Torso', None, (0, 7.0, 0), 3300)
bod = Cloth([6.2, 7.0, 7.9, 8.9, 9.7, 10.2], [1.36, 1.05, 1.12, 1.45, 1.40, .75], .82, 10, (0, .05), 1)
t.add(bod.solid(6.2), 'robe2')
for i, sx in enumerate((-1, 1)):                                                                   # corset boning
    for x, w in ((.28, 9.3), (.66, 9.2)): t.add(curve([(sx * x * 1.0, w, -1.13 + x * .28), (sx * x * .80, 8.0, -.98 + x * .22), (sx * x * .85, 6.9, -.92 + x * .22)], [.07, .06, .06], 7), 'metal2', .02)
gir = Shape(lambda P: ring((0, 0, 0), 1.0, .16, squash=1.9)(np.stack([P[:, 0] / 1.42, P[:, 1] - 7.02 + .42 * clamp(-P[:, 2] - .3, 0, 2) ** 2, P[:, 2] / 1.32], 1).astype(F)), (-1.9, 5.8, -1.8), (1.9, 7.6, 1.8))
t.add(gir, 'metal', .02); t.add(cone((0, 6.5, 0), (0, 7.25, 0), 1.35, 1.12, .1), 'robe2')
for a in range(0, 360, 45):
    r = math.radians(a); t.add(ball((1.58 * math.sin(r), 7.02 - .42 * max(math.cos(r) * 1.3 - .3, 0) ** 2, -1.46 * math.cos(r)), .15), 'metal2', .02)
t.add(shard((0, 5.75, -1.62), (0, 7.45, -1.42), .36, 4, .6, .1), 'orange', .01)
mant = Cloth([8.0, 8.8, 9.4, 9.9, 10.35], [3.15, 2.9, 2.35, 1.5, .8], .62, 13, (0, .12), 2)
t.add(mant.panel(180, [(8, 180), (11, 180)], 7.75, 0, .28, 1.0, 13), 'robe', .04)
mant2 = Cloth([8.8, 9.4, 9.9, 10.35], [2.75, 2.25, 1.5, .82], .66, 13, (0, .08), 2)
t.add(mant2.panel(180, [(8, 180), (11, 180)], 8.65, .20, .2, .75, 13), 'robe3', .02)
hemA = mant.edge(180, [(8, 400), (11, 400)], 7.75, 1.0, 13); hemB = mant2.edge(180, [(8, 400), (11, 400)], 8.65, .75, 13)
# spikes of ice growing out of the shoulders
SP = [((2.0, 9.3, -.1), (4.1, 11.1, -.4), .42), ((2.3, 9.0, .25), (4.6, 9.75, .5), .33), ((1.6, 9.6, .3), (3.0, 12.0, .8), .36), ((2.1, 9.1, -.6), (3.5, 9.9, -1.75), .27)]
sp = union(*[shard(a, b, r, 5, .25) for a, b, r in SP]).join(union(*[shard((-a[0], a[1], a[2]), (-b[0] * w, b[1] + h, b[2]), r * 1.12, 5, .25) for (a, b, r), w, h in zip(SP, (1.12, 1.0, 1.15, 1), (1.0, .3, 1.0, 0))]), 0)
t.add(sp, 'ice', .02)
# collar: standing cloth fan with a crown of tall crystals behind the head
fan = []
for i in range(11):
    u = (i - 5) / 5; a = math.radians(90 + 90 * (u + 1)); x, z = math.sin(a), -math.cos(a); top = 14.35 - 2.6 * abs(u) ** 1.35 + (.42 if i % 2 else -.30)
    fan.append(shard((x * 1.0, 9.7, .25 + z * .62), (x * (2.45 + 1.0 * abs(u) + .1 * (i % 2)), top, .45 + z * 1.55), .36 if i % 2 else .44, 5, .55, .5, turn=20 * i))
fan = union(*fan); t.add(fan, 'ice', .02)
col = Shape(lambda P: (lambda th, r, y: smax(smax(np.abs(r - (.95 + (y - 9.6) * .46)) * .85 - .13, (y - (12.35 - 2.2 * np.abs((np.abs(th) - 180) / 125) ** 1.4 - .22 * tri(th / 22))) * .8, .05), (55 - np.abs(th)) * .02 * r, .05).astype(F))(*Cloth([0, 1], [1, 1], .9, cz=.12).polar(P), P[:, 1]), (-2.5, 9.6, -2.2), (2.5, 12.4, 2.4))
t.add(col.meet(half((0, -1, 0), -9.75)), 'robe', .02)
t.paint(band(lambda P: P[:, 1], 9.75, 10.3, .3), 'robe2', amount=0); t.paint(lambda P: band(hemA, .16, .30)(P) * (P[:, 1] < 8.62), 'trim'); t.paint(lambda P: band(hemB, .10, .2)(P) * (P[:, 1] > 8.62) * (hemB(P) < .4) * (np.abs(P[:, 0]) + np.abs(P[:, 2]) > 1.5), 'trim')
on = lambda sh, w=.03: (lambda P: clamp(.5 - sh(P) / w, 0, 1))
crystal_paint(t, on(sp), 9.3, 10.3); crystal_paint(t, on(fan), 10.2, 13.6)
t.paint(lambda P: both_masks(noise(1.7, 2, 3), grad('y', 9.2, 7.9))(P) * (np.abs(P[:, 0]) + np.abs(P[:, 2]) > 1.9), 'frost', amount=.55)

# --- skirt: wide folded robe, hollow and dark underneath --------------------------------------------------------
YS = [.3, 1.5, 3.2, 5.0, 6.3, 7.15]; RS = [4.75, 3.65, 2.65, 1.95, 1.55, 1.2]
sk = Cloth(YS, RS, .92, 11, (0, .30), 0)
s = m.seg('Skirt', 'Torso', (0, 7.0, 0), 1850, atlas=1)
s.add(sk.solid(.55, .75, 23), 'robe2')
s.cut(cone((0, -.6, 0), (0, 5.2, 0), 3.55, .9, .1), 'lining', .05)
hs = sk.edge(180, [(0, 400), (8, 400)], .55, .75, 23)
s.paint(lambda P: band(hs, .25, .42)(P), 'trim', amount=.8)
s.paint(lambda P: clamp(noise(1.1, 3, 8)(P) * .9 + .9 - (P[:, 1] - .6) * .55, 0, 1), 'frost', amount=.6)
s.paint(cone((0, -.6, 0), (0, 5.2, 0), 3.5, .85, .1), 'lining', .1)

# --- four hanging panels, each with its own swing ---------------------------------------------------------------
def panel(name, th, hw, y0, off, col, jag, teeth, spike=0, tris=850, motif=True):
    q = Cloth(YS, RS, .92, 11, (.02, .26), 0); a = math.radians(th); p = m.seg(name, 'Torso', (.95 * math.sin(a), 6.95, -.88 * math.cos(a)), tris, atlas=1)
    H = [(0, hw[0]), (4, hw[1]), (7, hw[2])]; g = q.edge(th, H, y0, jag, teeth, spike)
    p.add(q.panel(th, H, y0, off, .24, jag, teeth, spike), col); p.paint(band(g, .13, .29), 'trim'); p.paint(band(g, .42, .48), 'trim', amount=.8)
    def dia(P):                                                                                     # embroidered crystals down the middle
        T, r = q.polar(P); x = ((T - th + 180) % 360 - 180) * r * .01745; y = P[:, 1]; c = (y % 1.5) - .75; d = np.abs(x) * 1.7 + np.abs(c)
        return (clamp((.52 - d) / .05 + .5, 0, 1) - clamp((.36 - d) / .05 + .5, 0, 1) + clamp((.2 - d) / .05 + .5, 0, 1)) * (g(P) > .5) * clamp((6.3 - y), 0, 1)
    if motif: p.paint(dia, 'ice', amount=.85)
    p.paint(lambda P: clamp(noise(1.3, 3, 4 + th)(P) * .8 + .55 - (P[:, 1] - y0) * .42, 0, 1), 'frost', amount=.75)
    for i in range(3):                                                                              # icicles frozen to the hem
        b = math.radians(th + (i - 1) * hw[0] * .55); R = float(np.interp(y0 + .9, YS, RS)) + off; x, z = math.sin(b) * R, -math.cos(b) * R * .92; p.add(shard((x, y0 + 1.5, z), (x * 1.03, y0 + .15 + .2 * (i % 2), z * 1.03), .15, 5, .2), 'ice', .02)
    return p
panel('PanelF', 0, (17, 21, 44), .35, .42, 'robe', .35, 60, .9)
panel('PanelR', 88, (46, 43, 48), .9, .30, 'robe', .8, 26); panel('PanelL', -88, (46, 43, 48), 1.35, .30, 'robe', .8, 24)
panel('PanelB', 180, (44, 40, 46), .0, .40, 'robe3', .7, 26)

# --- head: porcelain mask of ice, dark coif, frozen hair, shard crown ------------------------------------------
h = m.seg('Head', 'Torso', (0, 10.15, .05), 4100, res=.05)
h.add(cap((0, 9.7, .05), (0, 10.7, -.1), .48, .5), 'dark')
h.add(egg((0, 12.05, .05), (1.32, 1.42, 1.28)), 'robe2', .1)                                       # coif
h.add(egg((0, 12.12, -.42), (1.07, 1.12, .98)), 'face', .02)
h.add(cap((0, 11.55, -.62), (0, 10.78, -.92), .74, .30), 'face', .35)
for sx in (-1, 1): h.add(egg((.62 * sx, 11.55, -1.08), (.32, .22, .3)).rot(0, 0, 22 * sx, (.62 * sx, 11.55, -1.08)), 'face', .22)   # cheekbones
h.add(curve([(0, 12.35, -1.33), (0, 11.95, -1.55), (0, 11.68, -1.62)], [.10, .11, .12], 6), 'face', .16)                 # nose
for sx in (-1, 1):
    h.add(curve([(.12 * sx, 12.18, -1.44), (.5 * sx, 12.42, -1.37), (.95 * sx, 12.78, -.95)], [.13, .13, .05], 7), 'face', .10)      # brows, swept up
    c = (.45 * sx, 12.02, -1.42); h.cut(egg(c, (.35, .25, .42)).rot(0, 0, 20 * sx, c), 'dark', .10)
    h.cut(curve([(.33 * sx, 11.88, -1.45), (.40 * sx, 11.5, -1.45), (.36 * sx, 11.12, -1.28)], [.07, .06, .015], 6), 'dark', .02)                 # black frozen tears
h.cut(egg((0, 11.17, -1.3), (.43, .17, .45)), 'dark', .04)                                          # mouth
for i, x in enumerate((-.3, -.18, -.06, .06, .18, .3)): h.add(cone((x, 11.32, -1.29 + abs(x) * .35), (x, 11.12 - .05 * (i % 2), -1.32 + abs(x) * .35), .065, .012, .008), 'tooth', .01)
# broken-out piece of the mask on her left temple
hole = egg((-.88, 12.55, -.95), (.42, .5, .45)).displace(lambda P: voronoi(3.1, 2)(P)[0] - .4, .22); h.cut(hole, 'dark', .02)
for a, b, r in (((-.75, 12.6, -.8), (-1.15, 13.1, -1.55), .12), ((-.95, 12.4, -.6), (-1.6, 12.6, -1.25), .11), ((-.7, 12.3, -.9), (-.98, 12.2, -1.6), .08)): h.add(shard(a, b, r, 5, .3), 'ice2', .01)
crk = both_masks(cracks(1.15, .05, 5), lambda P: (P[:, 2] < -.62) & (np.abs(P[:, 0]) < .98) & (P[:, 1] < 12.8) & (P[:, 1] > 10.6))
h.paint(crk, 'ice3', amount=.95)
h.paint(lambda P: clamp(noise(1.6, 2, 2)(P), 0, 1) * (P[:, 2] < -.5), 'face2', amount=.6)
for sx in (-1, 1): h.paint(egg((.46 * sx, 12.0, -1.4), (.52, .42, .6)).rot(0, 0, 20 * sx, (.46 * sx, 12.0, -1.4)), 'ice3', .22, .55)
h.paint(egg((0, 11.18, -1.4), (.46, .19, .5)), 'ice3', .08, .7)
# hair: long frozen locks, over the shoulders and down the back
def lock(x0, z0, x1, y1, z1, r, w=.25, seed=0): return curve([(x0, 12.6, z0), (x0 * 1.22, 11.5, z0 + .03), (x0 * 1.08 + w * .3, 10.3, z0 * .8 + z1 * .25 - .35), ((x0 + x1) / 2 + w, (10 + y1) / 2, z1 * .8 - .7), (x1, y1, z1 - .75)], [r * .8, r, r * 1.05, r * .8, .03], 14)
hair = union(*[lock(x, z, a, y, b, r, w) for x, z, a, y, b, r, w in ((1.12, -.52, 1.25, 7.5, -1.95, .24, .15), (-1.12, -.52, -1.35, 7.1, -1.95, .26, -.15), (1.22, -.22, 1.75, 8.2, -1.75, .20, .2), (-1.22, -.22, -1.8, 8.4, -1.75, .2, -.2), (1.05, -.72, .75, 8.7, -2.0, .11, .25), (-1.05, -.72, -.8, 8.3, -2.05, .12, -.3), (1.2, -.4, 1.5, 6.9, -2.0, .12, .4), (-1.2, -.4, -1.75, 6.5, -2.0, .12, -.3))])
h.add(hair, 'hair', .03)
h.paint(lambda P: on(hair, .04)(P) * clamp((10.6 - P[:, 1]) / 2.6, 0, 1), 'ice2', amount=.8); h.paint(lambda P: on(hair, .04)(P) * stripes(2.2, 'x', .4, .8)(P), 'hair2', amount=.5)
# crown: metal band, orange stone, blades of ice
h.add(ring((0, 12.98, -.02), 1.17, .16, squash=1.7).rot(-7, 0, 0, (0, 12.98, 0)), 'metal2', .02)
for y in (-.22, .22): h.add(ring((0, 12.98 + y, -.02), 1.22 - .05 * (y > 0), .07).rot(-7, 0, 0, (0, 12.98, 0)), 'metal', .01)
cr = []
for i, (a, L, tilt, r) in enumerate(((0, 2.95, 4, .36), (30, 2.15, 13, .25), (-30, 2.3, 13, .27), (58, 2.45, 22, .29), (-58, 2.05, 24, .27), (92, 1.75, 34, .25), (-92, 2.05, 32, .27), (130, 1.5, 34, .24), (-130, 1.35, 34, .24), (180, 1.9, 26, .3))):
    q = math.radians(a); d = v3((math.sin(q), 0, -math.cos(q))); b = v3((0, 12.95, 0)) + d * 1.12; ti = math.radians(tilt); cr.append(shard(b, b + (d * math.sin(ti) + v3((0, math.cos(ti), 0))) * L * 1.03, r, 5, .28, .6, turn=17 * i))
cr = union(*cr); h.add(cr, 'ice', .02); crystal_paint(h, on(cr), 13.0, 14.7)
h.add(shard((0, 12.45, -1.36), (0, 13.45, -1.34), .24, 4, .5, .1), 'orange', .01)
h.paint(ball((-.05, 13.05, -1.62), .1), 'tooth', .1, .8)

j = m.seg('Jaw', 'Head', (0, 11.35, -.55), 420, res=.045)
j.add(egg((0, 10.86, -.98), (.42, .30, .36)), 'face').add(cap((-.5, 11.2, -.72), (-.18, 10.8, -.98), .17), 'face', .15).add(cap((.5, 11.2, -.72), (.18, 10.8, -.98), .17), 'face', .15)
j.cut(egg((0, 11.18, -.95), (.33, .17, .5)), 'dark', .03); j.add(shard((0, 10.8, -1.05), (0, 10.1, -1.15), .13, 5, .15), 'ice', .02)
for i, x in enumerate((-.24, -.12, 0, .12, .24)): j.add(cone((x, 10.98, -1.24 + abs(x) * .4), (x, 11.17 + .04 * (i % 2), -1.26 + abs(x) * .4), .06, .012, .008), 'tooth', .01)
j.paint(cracks(1.4, .06, 9), 'ice3', amount=.7)

e = m.seg('Eyes', 'Head', (0, 12.0, -1.3), 160, res=.03, glow='#4fe3ff')
for sx in (-1, 1): e.add(egg((.44 * sx, 12.03, -1.22), (.26, .125, .14)).rot(0, -14 * sx, 24 * sx, (.44 * sx, 12.03, -1.22)), 'ice')
e.add(ball((-.80, 12.6, -.86), .13), 'ice')

# --- arms. Long bell sleeves; right hand closed around the staff, left hand all claws ---------------------------
a = m.seg('ArmR', 'Torso', (1.95, 9.3, 0), 420, atlas=1)
a.add(cap((1.95, 9.25, 0), (2.5, 7.35, 0), .68, .54).displace(stripes(1.1, 'y', .5, .4), .05), 'robe').add(ring((2.27, 8.15, 0), .60, .11, squash=1.3).rot(0, 0, -18, (2.27, 8.15, 0)), 'metal', .02)
a.paint(both_masks(noise(1.6, 2, 5), grad('y', 8.6, 7)), 'robe3', amount=.7)
m.mirror(a, 'ArmL')
def fore(name, sx, fist):
    f = m.seg(name, 'ArmR' if sx > 0 else 'ArmL', (2.3 * sx, 7.4, 0), 1050, atlas=1, res=.055); X = lambda x, y, z: (x * sx, y, z)
    f.add(cone(X(2.3, 7.55, .02), X(2.5, 5.55, .1), .52, .95, .1).displace(stripes(.9, 'x', .5), .04), 'robe', 0); f.add(ball(X(2.3, 7.4, 0), .52), 'robe', .1)
    f.cut(cone(X(2.44, 6.3, .08), X(2.52, 5.3, .1), .3, .92, .05), 'lining', .02)
    f.add(ring(X(2.5, 5.6, .1), .93, .10, squash=1.2).rot(0, 0, 6 * sx, X(2.5, 5.6, .1)), 'trim', .01)
    f.add(cap(X(2.4, 6.9, 0), X(2.58, 5.45, -.05), .27, .20), 'hand', .02); f.add(ring(X(2.56, 5.62, -.04), .24, .08, squash=1.5), 'metal', .01)
    if fist:
        f.add(egg((2.62, 5.0, -.12), (.27, .42, .36)), 'hand', .12)
        for i in range(4):
            z = -.42 + i * .215; f.add(curve([(2.78, 5.02, z), (2.98, 4.72, z), (2.82, 4.44, z - .02), (2.52, 4.46, z - .03), (2.42, 4.66, z - .03)], [.105, .11, .10, .09, .05], 8), 'hand', .03); f.add(ball((2.98, 4.74, z), .125), 'hand2', .02)
            f.add(shard((2.56, 4.44, z - .03), (2.30, 4.78, z - .06), .07, 4, .2), 'nail', .01)
        f.add(curve([(2.5, 5.05, -.35), (2.36, 4.78, -.52), (2.5, 4.55, -.55)], [.11, .1, .05], 5), 'hand', .04)
    else:
        f.add(egg(X(2.60, 5.0, -.05), (.17, .42, .34)), 'hand', .12)
        for i, (z, L, sp) in enumerate(((-.30, 1.0, -.30), (-.09, 1.18, -.08), (.12, 1.1, .12), (.30, .9, .32))):
            p = [X(2.62, 4.75, z), X(2.72, 4.75 - L * .42, z + sp * .4), X(2.60, 4.75 - L * .8, z + sp * .8), X(2.38, 4.75 - L * 1.05, z + sp)]
            f.add(curve(p, [.115, .10, .09, .06], 8), 'hand', .03); f.add(ball(p[1], .12), 'hand2', .02); f.add(shard(p[2], X(2.12, 4.75 - L * 1.45, z + sp * 1.15), .085, 5, .3), 'nail', .01)
        f.add(curve([X(2.52, 5.1, -.3), X(2.36, 4.85, -.58), X(2.2, 4.62, -.72)], [.11, .1, .07], 5), 'hand', .04); f.add(shard(X(2.24, 4.68, -.70), X(1.98, 4.28, -.85), .08, 5, .3), 'nail', .01)
    f.paint(spots(2.6, .2, 3), 'hand2', amount=.35)
fore('ForeR', 1, True); fore('ForeL', -1, False)
def sleeve(name, sx):
    w = m.seg(name, 'ForeR' if sx > 0 else 'ForeL', (2.45 * sx, 6.4, .35), 620, atlas=1); g = lambda P: P * v3((sx, 1, 1))
    poly = [(.1, 7.35), (.75, 7.2), (2.2, 6.75), (3.3, 6.35), (4.15, 6.3), (4.75, 5.9), (4.35, 5.75), (4.55, 5.35), (3.9, 5.3), (3.7, 4.95), (2.8, 5.2), (1.6, 5.4), (.5, 5.45), (.1, 5.5)]
    sh = prism(poly, -.62, .62, .12, 'zy').displace(lambda P: np.cos(P[:, 1] * 4.2 + P[:, 2]), .05); taper = Shape(lambda P: (np.abs(P[:, 0]) - (.68 - .10 * clamp(P[:, 2], 0, 5))) * .95, (-1, 4, -1), (1, 8, 6))
    w.add(sh.meet(taper, .1).move(2.45 * sx, 0, 0), 'robe'); inn = prism([(.3, 6.6), (3.6, 5.95), (3.9, 4.6), (.3, 4.9)], -.6, .6, .05, 'zy').meet(taper.grow(-.17), .05).move(2.45 * sx, 0, 0)
    w.cut(inn, 'lining', .02)
    ed = Shape(lambda P: prism(poly, -9, 9, .02, 'zy')(P), (0, 0, 0), (1, 1, 1)); w.paint(lambda P: band(lambda Q: -ed(Q), .14, .32)(P) * (P[:, 2] > 1.2) * (P[:, 1] < 6.7), 'trim')
    w.paint(lambda P: clamp(noise(1.5, 2, 5)(P) + (P[:, 2] - 3.1) * .9, 0, 1), 'frost', amount=.7)
sleeve('SleeveR', 1); sleeve('SleeveL', -1)

# --- staff, held at (2.68, 4.72): in the rest pose it points forward (-Z); the claws hold a floating crystal ----------
WIDE = 1.26
SX, SY = 2.68 * WIDE, 4.72
st = m.seg('Staff', 'ForeR', (SX, SY, -.12), 1500, atlas=1, res=.055)
st.add(curve([(SX, SY, 5.6), (SX + .05, SY + .04, 3), (SX - .03, SY, 0), (SX, SY - .04, -3), (SX, SY, -6.2)], [.13, .17, .16, .18, .2], 14), 'wood')
st.add(shard((SX, SY, 5.0), (SX, SY, 6.9), .27, 5, .2), 'ice2', .02)
for z, r in ((5.0, .26), (1.0, .23), (-1.15, .23), (-4.6, .28), (-6.0, .34)): st.add(ring((SX, SY, z), r - .06, .09, 'z', squash=1.4).join(cyl((SX, SY, z - .08), (SX, SY, z + .08), r - .05)), 'metal', .01)
pr = []
for i, (q, L) in enumerate(((0, 1), (120, .82), (240, .9))):
    r = math.radians(q); d = np.array([math.cos(r), math.sin(r), 0]); c = np.array([SX, SY, 0.]); P = lambda o, z: tuple(c + d * o + np.array([0, 0, z]))
    pr.append(curve([P(.12, -5.9), P(.95, -6.6), P(1.32, -7.7), P(1.05, -8.8 * (.96 + .04 * L)), P(.42, -8.8 - 1.0 * L)], [.23, .24, .2, .15, .03], 9)); st.add(shard(P(1.15, -7.1), P(2.05, -7.5 - .5 * L), .17, 5, .3), 'ice', .02)
pr = union(*pr); st.add(pr, 'metal2', .06); st.paint(lambda P: on(pr)(P) * clamp((-7.6 - P[:, 2]) / 1.4, 0, 1), 'frost', amount=.9)
for i in range(5): z = -5.4 + i * .42; st.add(shard((SX, SY, z), (SX + .55 * math.cos(i * 2.2), SY + .55 * math.sin(i * 2.2), z - .45), .12, 5, .3), 'ice', .01)
st.paint(both_masks(noise(1.4, 2, 2), lambda P: P[:, 2] < -3), 'frost', amount=.6)
c = m.seg('Crystal', 'Staff', (SX, SY, -7.75), 60, glow='#4fe3ff'); c.add(shard((SX, SY, -6.65), (SX, SY, -8.95), .52, 6, .45, .0), 'ice')

r = m.seg('Runes', 'Torso', (0, 8.6, -1.2), 200, res=.04, glow='#4fe3ff')
r.add(shard((0, 7.95, -1.18), (0, 9.35, -1.34), .27, 6, .55, .0), 'ice')
for sx in (-1, 1): r.add(shard((.22 * sx, 9.15, -1.28), (.85 * sx, 9.5, -1.17), .10, 4, .3), 'ice')
# --- orbiting shards: four big ones, each with a splinter; the pivot is her axis, so ry is the orbit ----------------
RAD = 6.4
for i in range(4):
    q = math.radians(90 * i + 45); y = (8.7, 7.5, 9.3, 7.9)[i]; x, z = RAD * math.sin(q), RAD * math.cos(q); g = m.seg('Shard%d' % (i + 1), 'Torso', (0, y, 0), 56, glow=('#4fe3ff', '#9defff')[i % 2])
    L = (1.35, 1.0, 1.15, 1.2)[i]; tx, tz = math.cos(q), -math.sin(q); g.add(shard((x - tx * .25, y - L, z - tz * .25), (x + tx * .25, y + L * 1.1, z + tz * .25), .36, 5, .45, 0), 'ice'); g.add(shard((x - tx * .8, y - .5, z - tz * .8), (x - tx * .95, y + .45, z - tz * .95), .16, 4, .5, 0), 'ice')

# --- a boss needs mass: everything below the neck is widened in one go ----------------------------------------------
def widen(g, k):
    f = v3((k, 1, k)); g.pivot = g.pivot * f; W = lambda h: Shape(lambda P: h.f(P / f) * 1.05, h.lo * f, h.hi * f)
    g.ops = [(o, W(h), c, r, x) for o, h, c, r, x in g.ops]; g.paints = [(W(q) if isinstance(q, Shape) else (lambda P, q=q: q(P / f)), c, a, b) for q, c, a, b in g.paints]
for n_, g_ in m.segs.items():
    if n_ not in ('Head', 'Jaw', 'Eyes', 'Staff', 'Crystal') and n_[:5] != 'Shard': widen(g_, WIDE)

# === animation ====================================================================================================
# '@HandR/@HandL': hand position in rest coordinates of the torso + direction the elbow points to; '@Staff': world
# orientation of the staff (90, 0, 0 = upright); '@Orb': shard orbit angle, extra radius, extra height; '@Shake'.
def solve(s):
    t = s.t; k = s.aux['@Shake'][0]
    if k:
        n = lambda f, q: math.sin(t * f + q) * k
        for seg, a in (('Torso', .9), ('Head', 1.6), ('Jaw', 1.5)): s.pose[seg] = s.pose[seg] + np.array([a * n(58, 0), a * .6 * n(47, 2), a * .8 * n(53, 1), 0, 0, 0])
    R, T = s.W()['Torso']
    for up, low, x, h in (('ArmR', 'ForeR', 2.62, '@HandR'), ('ArmL', 'ForeL', -2.6, '@HandL')):
        v = s.aux[h] * np.array([1.2, 1, 1.2, 1, 1, 1]); j = np.array([math.sin(t * 61 + x), math.sin(t * 52), 0]) * .05 * k; s.reach(up, low, (x * WIDE, 4.9, -.1), R @ (v[:3] + j) + T, R @ v[3:6], rest=(0, 0, 1))
    s.turn('Staff', R3(s.aux['@Staff'][:3]))
    s.pose['Crystal'] = np.array([0, 0, s.t / s.dur * 360. * max(1, round(s.dur / 4)), 0, 0, .12 * math.sin(2 * math.pi * s.t / s.dur * max(1, round(s.dur / 2)))])
    a, dr, dy = s.aux['@Orb'][:3]
    for i in range(4):
        q = math.radians(90 * i + 45 + a); b = 2 * math.pi * (s.t / s.dur * max(1, round(s.dur / 3.5)) + i / 4) if s.dur > 1.5 else 2 * math.pi * i / 4
        s.pose['Shard%d' % (i + 1)] = np.array([0, a, 0, dr * math.sin(q), dy + .35 * math.sin(b), dr * math.cos(q)])
    f = 2 * math.pi * max(1, round(s.dur * 1.3)) / s.dur; w = s.aux['@Wind']; g = .35 * abs(w[2]) + 4; w += np.array([g * math.sin(f * t + 1), 0, g * math.sin(f * t), 0, 0, 0])
def dyn(seg, tip, lim, **k): return dict(seg=seg, tip=(tip[0] * WIDE, tip[1], tip[2] * WIDE), lim=lim, **{**dict(k=26, g=6, c=4.5), **k})
bk = Baker(m, {}, solve, [dyn('Skirt', (0, .6, 0), (-13, 13, 13, 3), k=60, c=8), dyn('PanelF', (0, .5, -4.6), (-3, 42, 14, 8)), dyn('PanelB', (0, .4, 4.6), (-48, 3, 16, 8), k=18, c=3.6),
    dyn('PanelR', (4.6, 1, 0), (-14, 14, (-3, 42), 8)), dyn('PanelL', (-4.6, 1.2, 0), (-14, 14, (-42, 3), 8)),
    dyn('SleeveR', (2.5, 5.7, 4.1), (-10, 62, 30, 60), k=10, g=95, c=7), dyn('SleeveL', (-2.5, 5.7, 4.1), (-10, 62, 30, 60), k=10, g=95, c=7)])
bk.touched = ('ArmR', 'ArmL', 'ForeR', 'ForeL', 'Staff'); bk.spin = ('Shard1', 'Shard2', 'Shard3', 'Shard4', 'Crystal')
HR, HL = (3.9, 7.7, -2.6, .7, -1, .4), (-4.3, 8.0, -1.9, -.7, -1, .3)
I = {'Torso': (-4, 0, 0, 0, .7, 0), 'Head': (0, 0, 0), 'Jaw': (0, 0, 0), 'Eyes': (0, 0, 0), '@HandR': HR, '@HandL': HL, '@Staff': (86, 0, 0), '@Orb': (0, 0, 0), '@Wind': (0, 0, 0), '@Shake': (0,)}
bk.base = I
O = lambda **k: {('@' + a if a in ('HandR', 'HandL', 'Staff', 'Orb', 'Wind', 'Shake') else a): v for a, v in k.items()}
E = lambda n: {**I, '@Orb': (360 * n, 0, 0)}
def idle():
    k = [(0, 'spline', I), (1.0, 'spline', O(Torso=(-5, 3, 2, .08, 1.15, 0), Head=(3, 5, -5), HandL=(-4.4, 8.6, -2.0, -.7, -1, .3), HandR=(3.95, 7.55, -2.6, .7, -1, .4))),
        (2.1, 'spline', O(Torso=(-2, -2, -1, 0, 1.45, .1), Head=(-4, -6, 3), HandL=(-4.6, 8.3, -2.5, -.7, -1, .3), HandR=(3.9, 7.4, -2.5, .7, -1, .4), Staff=(89, 0, 0))),
        (3.1, 'spline', O(Torso=(-3, -3, -2, -.08, 1.0, 0), Head=(-2, -5, 5), HandL=(-4.2, 7.7, -2.2, -.7, -1, .3), Staff=(88, 0, 0))), (4.0, 'spline', {k: v for k, v in I.items() if k != '@Orb'}), (4.0, 'linear', {'@Orb': (360, 0, 0)})]
    bk.clip('idle', 4.0, k, loop=True)
idle()
W0 = O(Torso=(-15, 4, 3, .15, .9, 0), Head=(11, -3, -3), HandR=(3.9, 7.9, -2.4, .7, -1, .4), HandL=(-4.5, 7.2, -.6, -.7, -.6, .8), Staff=(72, 0, 0), Wind=(0, 0, 62))
bk.clip('walk', 2.4, [(0, 'spline', W0), (0, 'linear', {'@Orb': (0, 0, 0)}), (.6, 'spline', O(Torso=(-18, 0, 0, 0, 1.35, 0), Head=(15, 0, 2), HandL=(-4.7, 7.7, -.2, -.7, -.6, .8))),
    (1.2, 'spline', O(Torso=(-15, -5, -4, -.15, .95, 0), Head=(11, 5, 4), HandR=(4.0, 7.5, -2.6, .7, -1, .4), HandL=(-4.4, 7.9, -1.0, -.7, -.6, .8), Staff=(76, 0, 0))),
    (1.8, 'spline', O(Torso=(-18, -1, 0, 0, 1.4, 0), Head=(15, 1, 0), HandL=(-4.3, 7.4, -1.3, -.7, -.6, .8))), (2.4, 'spline', W0), (2.4, 'linear', {'@Orb': (360, 0, 0)})], loop=True)
bk.clip('attack', .9, [(0, 'spline', I), (.34, 'out', O(Torso=(6, 32, 4, 0, 1.2, .5), Head=(-2, -26, 0), HandL=(-3.9, 10.9, 1.6, -1, -.2, .6), HandR=(3.6, 7.2, -2.6, .7, -1, .4), Jaw=(-8, 0, 0))), (.40, 'linear', O(Torso=(7, 34, 4, 0, 1.2, .55))),
    (.52, 'in', O(Torso=(-22, -30, -6, 0, .7, -1.3), Head=(12, 22, 0), HandL=(-.2, 8.3, -4.4, -1, .2, .4), HandR=(4.3, 7.3, -1.4, .7, -1, .4), Jaw=(-24, 0, 0), Orb=(120, -1, 0))), (.64, 'out', O(Torso=(-24, -36, -8, 0, .7, -1.4), HandL=(1.2, 7.6, -3.8, -1, .2, .4))),
    (.9, 'smooth', E(1))], events={'hit': .5})
bk.clip('hit', .35, [(0, 'spline', I), (.08, 'out', O(Torso=(9, -10, -4, 0, .8, .5), Head=(14, 12, 6), Jaw=(-16, 0, 0), HandL=(-4.6, 9.2, -1.2, -.7, -1, .3))), (.35, 'smooth', I)])
bk.clip('roar', 2.0, [(0, 'spline', I), (.5, 'smooth', O(Torso=(-22, 6, 0, 0, .1, .2), Head=(-14, 0, 0), HandR=(2.6, 7.2, -3.0, 1, -.8, .2), HandL=(-1.6, 8.0, -3.2, -1, -.6, .2), Orb=(120, -1.8, 0), Staff=(82, 25, 0))), (.6, 'linear', O(Torso=(-23, 6, 0, 0, .1, .2))),
    (.74, 'out', O(Torso=(12, 0, 0, 0, 2.2, 0), Head=(16, 0, 0), Jaw=(-34, 0, 0), HandR=(5.6, 10.1, -.8, .4, -1, .5), HandL=(-5.6, 10.4, -.9, -.4, -1, .5), Orb=(260, 2.4, .8), Shake=(1,), Staff=(88, -30, 0))), (1.4, 'spline', O(Torso=(9, 0, 0, 0, 2.3, 0), Head=(18, 0, 0), Jaw=(-31, 0, 0), Orb=(440, 2.0, .6), Shake=(.8,))),
    (2.0, 'smooth', E(2))], events={'roar': .72})
bk.clip('slam', 2.2, [(0, 'spline', I), (.75, 'smooth', O(Torso=(14, 8, 0, 0, 3.6, .8), Head=(8, -6, 0), HandR=(2.3, 11.6, -2.2, 1, -.2, .5), HandL=(-1.2, 10.9, -2.5, -1, -.2, .5), Orb=(240, -.5, 2.5), Staff=(104, 0, 0), Jaw=(-10, 0, 0))), (1.0, 'linear', O(Torso=(17, 8, 0, 0, 3.9, 1.0), HandR=(2.4, 11.8, -1.9, 1, -.2, .5))),
    (1.14, 'in', O(Torso=(-26, -4, 0, 0, .15, -.6), Head=(14, 4, 0), HandR=(2.5, 7.6, -3.6, 1, -.3, .5), HandL=(-1.4, 7.8, -3.6, -1, -.3, .5), Staff=(84, 10, 0), Orb=(400, 2.6, -4.5), Jaw=(-32, 0, 0))), (1.28, 'out', O(Torso=(-30, -4, 0, 0, -.1, -.7))),
    (1.6, 'smooth', O(Torso=(-26, -3, 0, 0, .2, -.6), Orb=(480, 2.0, -3.5), Jaw=(-20, 0, 0), HandR=(2.6, 7.6, -3.6, 1, -.3, .5))), (2.2, 'smooth', E(2))], events={'hit': 1.13})
bk.clip('charge', 1.6, [(0, 'spline', I), (.8, 'smooth', O(Torso=(16, 26, 0, 0, 1.6, 1.8), Head=(-8, -24, 0), HandR=(4.6, 8.6, .9, 1, -.3, .5), HandL=(-3.2, 8.9, -2.9, -1, -.6, .2), Staff=(22, 6, 0), Orb=(180, -1.6, 0), Wind=(0, 0, -10))), (1.0, 'linear', O(Torso=(18, 28, 0, 0, 1.6, 2.1))),
    (1.16, 'in', O(Torso=(-46, -8, 0, 0, 1.4, -1.6), Head=(38, 8, 0), HandR=(3.0, 9.6, -3.4, 1, .1, .5), HandL=(-4.4, 7.4, 1.0, -1, .3, .5), Staff=(4, 0, 0), Orb=(330, -.8, 0), Jaw=(-28, 0, 0), Wind=(0, 6, 85), Shake=(.35,))), (1.6, 'smooth', O(Torso=(-48, -6, 0, 0, 1.4, -1.6), Orb=(540, -.8, 0)))], events={'hit': 1.02}, hold=True)
bk.clip('rain', 2.2, [(0, 'spline', I), (.6, 'smooth', O(Torso=(-16, 10, 0, 0, .3, 0), Head=(-8, -6, 0), HandR=(3.4, 7.0, -2.8, 1, -1, .3), HandL=(-2.4, 7.2, -3.0, -1, -1, .2), Orb=(120, -1.5, 0))),
    (1.05, 'in', O(Torso=(13, -8, 0, 0, 2.7, .2), Head=(24, 8, 0), HandR=(3.1, 13.0, -1.2, 1, 0, .6), HandL=(-4.4, 11.6, -1.0, -1, -.4, .5), Staff=(96, 0, 0), Orb=(360, .5, 4.8), Jaw=(-28, 0, 0), Shake=(.6,))), (1.2, 'out', O(HandR=(3.0, 13.4, -1.0, 1, 0, .6), Torso=(15, -9, 0, 0, 3.0, .2))),
    (1.65, 'linear', O(Torso=(14, -7, 0, 0, 3.0, .2), Head=(26, 6, 0), Orb=(650, .8, 5.2), Shake=(.5,), Jaw=(-26, 0, 0))), (2.2, 'smooth', E(2))], events={'hit': 1.08})
bk.clip('summon', 2.2, [(0, 'spline', I), (.7, 'smooth', O(Torso=(-28, 0, 0, 0, .2, .4), Head=(-6, 0, 0), HandR=(3.2, 6.0, -2.6, 1, -.4, .6), HandL=(-3.4, 5.4, -2.4, -1, -.3, .6), Orb=(140, 1.0, -5.0), Staff=(80, 0, 0))), (.95, 'linear', O(Torso=(-31, 0, 0, 0, .1, .4))),
    (1.25, 'smooth', O(Torso=(10, 0, 0, 0, 2.4, 0), Head=(10, 0, 0), HandR=(5.0, 10.6, -2.0, .8, -1, .3), HandL=(-4.7, 11.2, -2.2, -.8, -1, .3), Orb=(420, 2.6, 2.6), Jaw=(-22, 0, 0), Shake=(.5,))), (1.65, 'linear', O(Torso=(9, 0, 0, 0, 2.5, 0), Orb=(560, 2.4, 2.6), HandL=(-4.9, 11.3, -2.0, -.8, -1, .3), Shake=(.4,))), (2.2, 'smooth', E(2))], events={'hit': 1.15})
bk.clip('spawn', .9, [(0, 'hold', O(Torso=(-20, 0, 0, 0, -18.5, 0), Orb=(0, -3, 0), Head=(-20, 0, 0), HandR=(1.6, 8.0, -2.9, 1, -.6, .2), HandL=(-1.2, 8.6, -2.8, -1, -.6, .2))), (.6, 'out', O(Torso=(6, 0, 0, 0, 2.2, 0), Head=(10, 0, 0), HandR=(4.8, 9.4, -1.8, .7, -1, .4), HandL=(-5.0, 9.6, -1.6, -.7, -1, .3), Orb=(300, 1.4, 0))), (.9, 'smooth', E(1))], events={'burst': .2})
bk.clip('death', 2.9, [(0, 'spline', I), (.14, 'out', O(Torso=(20, 10, 5, 0, 1.6, .6), Head=(26, -10, 8), Jaw=(-34, 0, 0), HandR=(5.4, 9.9, -.6, .4, -1, .5), HandL=(-5.4, 10.2, -.4, -.4, -1, .5), Orb=(60, 2.5, .6), Shake=(1,))),
    (.85, 'smooth', O(Torso=(16, -8, -6, 0, 2.2, .6), Head=(30, 14, -10), HandL=(-1.0, 9.9, -2.6, -1, -.3, .3), HandR=(5.0, 8.8, -1.2, .4, -1, .5), Orb=(170, 1.2, 1.0), Shake=(1.2,), Staff=(80, -20, 0))),
    (1.3, 'in', O(Torso=(-12, 6, 4, 0, -3.4, 0), Head=(-24, 0, 6), HandR=(4.4, 6.4, -1.8, .7, -.6, .4), HandL=(-3.8, 6.0, -2.0, -.7, -.6, .4), Orb=(230, 1.5, -5.4), Shake=(0,), Staff=(66, -45, 0), Eyes=(0, 0, 0), Jaw=(-14, 0, 0))),
    (1.45, 'out', O(Torso=(-8, 6, 5, 0, -3.1, 0), Orb=(236, 1.7, -4.6))), (2.0, 'in', O(Torso=(-66, 14, 8, 0, -4.4, 1.4), Skirt=(46, 0, 0), PanelF=(20, 0, 0), PanelB=(30, 0, 0), PanelR=(46, 0, 0), PanelL=(46, 0, 0), Head=(16, 24, 10), HandR=(4.6, 9.8, -2.6, 1, .4, .3), HandL=(-4.0, 10.6, -2.4, -1, .4, .3), Staff=(8, -60, 0), Orb=(250, 2.2, -5.0), Eyes=(0, 0, 0, 0, 0, 1.0))),
    (2.12, 'out', O(Torso=(-63, 14, 8, 0, -4.1, 1.4))), (2.3, 'linear', O(Torso=(-66, 14, 8, 0, -4.4, 1.4))), (2.9, 'in', O(Torso=(-66, 14, 8, 0, -17.5, 1.4), Orb=(250, 2.2, -9.0)))], events={'fall': 1.98}, hold=True)
CR, CL = (-.5, 8.7, -2.35, 1, -.9, .1), (.9, 9.1, -2.0, -1, -.9, .1)
bk.clip('intro', 7.0, [(0, 'hold', O(Torso=(-16, -30, 0, 0, 27, 0), Head=(-26, 0, 0), Eyes=(0, 0, 0, 0, 0, 1.0), HandR=CR, HandL=CL, Staff=(64, 70, 0), Orb=(0, -2.3, 0), Wind=(0, 18, 0))), (.8, 'linear', O(Torso=(-16, -24, 0, 0, 21, 0), Orb=(100, -2.3, 0))),
    (2.45, 'out', O(Torso=(-18, 0, 0, 0, 1.7, 0), Head=(-28, 0, 0), HandR=CR, HandL=CL, Staff=(64, 70, 0), Orb=(400, -2.3, 0), Wind=(0, 8, 0), Eyes=(0, 0, 0, 0, 0, 1.0))), (2.62, 'out', O(Eyes=(0, 0, 0), Head=(-20, 0, 0))),
    (2.9, 'smooth', O(Torso=(-31, 0, 0, 0, .3, .5), Head=(4, 0, 0), HandR=(-.7, 8.3, -2.3, 1, -.5, .1), HandL=(1.1, 8.7, -2.0, -1, -.5, .1), Staff=(60, 74, 0), Orb=(450, -3.0, 0), Wind=(0, 0, 0))), (3.2, 'linear', O(Torso=(-32, 0, 0, 0, .25, .5), HandR=(-.7, 8.3, -2.3, 1, -.5, .1), HandL=(1.1, 8.7, -2.0, -1, -.5, .1), Staff=(60, 74, 0), Orb=(462, -3.1, 0), Head=(5, 0, 0), Jaw=(0, 0, 0), Shake=(.25,))),
    (3.33, 'out', O(Torso=(15, 0, 0, 0, 3.4, 0), Head=(14, 0, 0), Jaw=(-38, 0, 0), HandR=(5.9, 10.9, -.7, .4, -1, .5), HandL=(-5.9, 11.2, -.8, -.4, -1, .5), Staff=(84, -40, 0), Orb=(540, 3.6, 1.2), Shake=(1.3,), Wind=(0, 45, -20))), (3.5, 'out', O(Torso=(12, 0, 0, 0, 3.0, 0), Orb=(600, 3.0, .8))),
    (4.15, 'linear', O(Torso=(10, 0, 0, 0, 3.0, 0), Head=(18, 0, 0), Jaw=(-35, 0, 0), Orb=(760, 2.6, .8), Shake=(1,), HandR=(5.7, 10.7, -.9, .4, -1, .5), HandL=(-5.7, 11.0, -1.0, -.4, -1, .5), Wind=(0, 30, 0))),
    (4.62, 'smooth', O(Torso=(-22, 22, 0, 0, .4, .3), Head=(0, -16, 0), Jaw=(-4, 0, 0), HandR=(2.6, 6.8, -3.0, 1, -.8, .3), HandL=(-2.2, 8.4, -3.4, -1, -.6, .2), Staff=(78, 10, 0), Orb=(880, -1.4, -2), Shake=(0,), Wind=(0, 0, 0))), (4.8, 'linear', O(Torso=(-24, 24, 0, 0, .3, .3), Orb=(910, -1.6, -2))),
    (5.06, 'in', O(Torso=(12, -14, 3, 0, 3.8, 0), Head=(16, 10, 0), Jaw=(-30, 0, 0), HandR=(3.0, 13.2, -1.2, 1, 0, .6), HandL=(-5.0, 7.4, -1.4, -.6, -.8, .5), Staff=(94, 0, 0), Orb=(1080, .6, 5.0), Shake=(.8,), Wind=(0, 20, 0))), (5.2, 'out', O(HandR=(2.9, 13.5, -1.0, 1, 0, .6), Torso=(14, -15, 3, 0, 4.1, 0))),
    (5.75, 'linear', O(Torso=(13, -12, 3, 0, 4.0, 0), Head=(18, 8, 0), Orb=(1460, .8, 5.0), Jaw=(-26, 0, 0), Shake=(.5,), HandR=(2.9, 13.4, -1.0, 1, 0, .6))), (6.35, 'smooth', O(Torso=(-8, 5, 0, 0, 1.0, -.3), Head=(-7, -5, 0), Jaw=(0, 0, 0), HandR=(4.1, 8.0, -2.6, .7, -1, .4), HandL=(-4.7, 8.8, -2.5, -.7, -1, .3), Staff=(88, 0, 0), Orb=(1690, .3, 0), Shake=(0,), Wind=(0, 0, 0))),
    (6.7, 'smooth', O(Torso=(-8, 5, 0, 0, .9, -.3), Head=(-8, -5, 0), Orb=(1745, .1, 0))), (7.0, 'smooth', E(5))], events={'whoosh': .8, 'burst': 3.2, 'roar': 3.35, 'signature': 5.1})

def previews(clips):
    IN = [.8, 1.4, 2.0, 2.5, 2.7, 3.1, 3.27, 3.35, 3.8, 4.2, 4.7, 4.95, 5.1, 5.6, 6.3, 7.0]
    for c in clips:
        if c == 'intro': frames(m, c, IN, 20, rows=2, pitch=-6, zoom=.8, center=(0, 10, 0))
        else: d = m.clips[c]['dur']; frames(m, c, [d * i / 11 for i in range(12)], 40, rows=2, zoom=.8, center=(0, 9, 0))
if __name__ == '__main__':
    q = sys.argv[1] if len(sys.argv) > 1 else 'draft'; load(m) if q == 'anim' else build(m, q == 'draft')
    if q != 'anim': sheet(m, pose=m.pose('idle', 0), size=(420, 520), zoom=.95)
    previews(sys.argv[2:])
