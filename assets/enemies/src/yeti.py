"""Yeti, wave 25 boss of the Frost arena: gorilla build, layered fur white to blue, ice knuckles, climbing gear stuck in its back."""
from kit import *
from frost import *

m = Monster('Yeti', 14, dict(furD='#23418f', fur='#6f9fe0', furL='#f3f8ff', skin='#22305f', skin2='#35508f', skin3='#141d40', mouth='#2a0f2c', tongue='#b8476e', tooth='#fff3d2',
    horn='#2b2e4c', horn2='#4a5480', hornT='#cfe9ff', ice='#a9e6ff', ice2='#4fb8ef', nail='#10162e', wood='#8a5a34', wood2='#5f3b23', steel='#b9c4d2', steel2='#5d6b80', rope='#f08a2c', rope2='#b85a18', flag='#ff8a2a', brass='#e0a83c'))
sym = lambda *p: p

def furry(s, f, k=.12):
    s.add(f, 'fur', k); s.paint(f.dark(), 'furD'); s.paint(f.light(), 'furL')

# --- hips and belly
t = m.seg('Torso', None, (0, 4.4, .7), 1200, atlas=0)
hip = union(egg((0, 4.75, .75), (2.35, 1.65, 1.95)), egg((0, 6.1, .2), (2.65, 1.9, 2.25)), k=.8)
t.add(hip, 'furD')
for i, (y, w) in enumerate(((6.75, 1.0), (5.75, .95), (4.85, .85))):                      # belly plates
    t.add(egg((.80 * w, y, -1.72 + .22 * i), (.86 * w, .56, .62)).both(), 'skin2', .12)
furry(t, fur(scatter(hip, (0, 7.2, .4), (0, 3.9, .7), 4, 10, start=52, sweep=256, L=2.0, W=.62, lift=.26, tone=lambda u, a: .62 - .55 * u, seed=3),
    scatter(hip, (0, 4.5, .7), (0, 3.6, .7), 2, 6, start=-58, sweep=116, L=1.7, W=.58, lift=.12, tone=lambda u, a: .35 - .25 * u, seed=4)))

# --- chest: barrel, silver back, bare pecs, rope sash
c = m.seg('Chest', 'Torso', (0, 6.2, .6), 3500, atlas=0)
rib = union(egg((0, 8.2, .1), (3.45, 2.75, 2.65)), egg((0, 9.7, 1.0), (3.0, 1.95, 2.25)), ball((3.0, 9.25, .1), 1.6).both(), k=.9)
c.add(rib, 'furD')
c.add(egg((1.38, 8.15, -1.95), (1.55, 1.18, 1.0)).rot(0, 0, -8, (1.4, 8.1, -2)).both(), 'skin', .12)
for y in (6.75,): c.add(egg((.80, y, -2.05), (.88, .55, .6)).both(), 'skin2', .1)
back = scatter(rib, (0, 11.0, .9), (0, 6.6, .2), 6, lambda u: 8 + 7 * math.sin(math.pi * min(1, u * .8 + .12)), start=74, sweep=212, L=lambda u, a: 2.15 + .3 * u, W=lambda u, a: .68 + .1 * u, lift=.26, sink=.2, tone=lambda u, a: 1.08 - .95 * u ** 1.3, seed=7)
mane = scatter(rib, (0, 10.7, -.6), (0, 9.2, -.7), 3, 9, down=(0, -1, -.25), start=-95, sweep=190, L=1.8, W=.6, lift=.3, tone=lambda u, a: 1.05 - .12 * u, seed=9, keep=lambda p, u, a: p[1] > 9.15)
top = scatter(rib, (0, 9.6, -.8), (0, 9.6, 1.9), 4, 9, down=(0, .1, 1), start=0, sweep=360, L=1.9, W=.62, lift=.35, tone=lambda u, a: 1.0, seed=11, keep=lambda p, u, a: p[1] > 10.6)
pec = union(egg((1.38, 8.15, -1.95), (1.55, 1.18, 1.0)).both(), box((0, 7.6, -2.4), (4, 4.4, 1.2), .4)).grow(.05); off = lambda g: (lambda P: g(P) * clamp(pec(P) * 6, 0, 1))
c.paint(off(grad('y', 7.4, 9.6)), 'fur'); c.paint(off(grad('y', 9.4, 10.8)), 'furL', amount=.8)
furry(c, fur(back, mane, top, bend=.14, clear=pec))
for i in range(3): c.paint(curve([(-2.35 + .5 * i, 9.0 + .1 * i, -3), (-1.75 + .5 * i, 8.2, -3), (-1.45 + .45 * i, 7.35, -2.8)], [.03, .11, .02], 6), 'ice2', .04)
# rope sash: over its left shoulder, under the right arm
ang = np.radians(np.linspace(0, 360, 25)); ax = nrm(np.array([.62, .78, .06])); u1 = nrm(np.cross(ax, [0, 0, 1])); u2 = np.cross(ax, u1)
O = np.tile(np.array([0, 8.35, 0.]), (25, 1)); D = np.array([u1 * math.cos(a) + u2 * math.sin(a) for a in ang]); H, N = ray(union(rib, egg((1.38, 8.15, -1.95), (1.55, 1.18, 1.0)).both(), k=.1), O, D); H = H + N * .2
for q, col in ((.0, 'rope'), (.34, 'rope2')): c.add(tube([tuple(x) for x in H + ax * (q - .17)], .185, k=.02), col, .02)
bk = H[int(np.argmin(np.where(N[:, 2] < -.5, np.abs(H[:, 0] + .2), 9)))]                    # buckle, where the sash crosses the sternum
c.add(ring((bk[0], bk[1], bk[2] - .12), .46, .12, 'z'), 'steel', .01)

# --- head
h = m.seg('Head', 'Chest', (0, 9.7, -1.7), 2700, atlas=0)
skull = union(egg((0, 10.45, -2.75), (1.6, 1.6, 1.55)), egg((0, 11.3, -2.2), (1.05, 1.0, 1.2)), k=.6)
h.add(cap((0, 9.7, -1.5), (0, 10.1, -2.4), 1.35), 'furD').add(skull, 'furD', .3)
h.add(egg((0, 10.35, -3.55), (1.34, 1.15, .95)), 'skin', .15)                                 # face mask
h.add(curve([(-1.32, 10.98, -3.75), (-.72, 10.86, -4.32), (0, 10.62, -4.42), (.72, 10.86, -4.32), (1.32, 10.98, -3.75)], [.32, .42, .36, .42, .32], 10), 'skin2', .14)
h.add(box((0, 9.62, -4.05), (2.15, 1.05, 1.5), .42), 'skin2', .3)                             # muzzle
h.add(egg((0, 10.02, -4.72), (.62, .34, .32)), 'skin3', .1)                                   # flat nose
h.cut(egg((.27, 9.98, -5.02), (.16, .13, .16)).both(), 'nail', .04)
for s in (-1, 1):
    h.cut(egg((.64 * s, 10.36, -4.42), (.40, .27, .40)).rot(0, 0, 16 * s, (.64 * s, 10.36, -4.4)), 'skin3', .08)
    h.add(curve([(.45 * s, 10.02, -4.55), (.95 * s, 9.92, -4.35), (1.22 * s, 9.45, -4.1)], [.1, .17, .1], 6), 'skin2', .12)   # snarl folds
h.cut(box((0, 9.12, -4.2), (1.72, .5, 1.5), .16), 'mouth', .05)
for x, l, r in ((-.86, .62, .19), (-.52, .36, .16), (-.18, .34, .17), (.17, .37, .17), (.51, .34, .16), (.86, .68, .19)):
    h.add(cone((x, 9.42, -4.70 + .22 * abs(x)), (x * .98, 9.42 - l, -4.76 + .22 * abs(x)), r, .05, .04), 'tooth', .01)
hf = scatter(skull, (0, 12.0, -2.3), (0, 9.6, -2.3), 4, 10, start=66, sweep=228, down=(0, -1, .5), L=1.55, W=.48, lift=.28, tone=lambda u, a: 1.0 - .55 * u, seed=21)
cr = dict(A=np.array([(x, y, z) for x, y, z in ((0, 11.55, -3.55), (.5, 11.5, -3.35), (-.5, 11.5, -3.35), (.05, 11.95, -3.0), (.5, 11.9, -2.6), (-.5, 11.9, -2.6), (0, 12.05, -2.2), (0, 11.9, -1.6))]), U=np.array([nrm(np.array(q)) for q in ((0, .8, .75), (.35, .7, .8), (-.35, .7, .8), (.1, .75, .8), (.4, .6, .9), (-.4, .6, .9), (0, .5, 1), (0, .2, 1))]), N=np.tile([0, .8, -.6], (8, 1)), L=np.full(8, 1.4), W=np.full(8, .5), tone=np.full(8, 1.1))
ck = dict(A=np.array([(s * x, y, z) for s in (1, -1) for x, y, z in ((1.3, 10.55, -3.5), (1.4, 10.0, -3.35), (1.32, 9.5, -3.3))]), U=np.array([nrm(np.array((s * a, b, .35))) for s in (1, -1) for a, b in ((.7, -.55), (.6, -.8), (.4, -1.))]), N=np.array([(s * .8, .1, -.6) for s in (1, -1) for _ in range(3)]), L=np.full(6, 1.35), W=np.full(6, .4), tone=np.full(6, .85))
furry(h, fur(hf, cr, ck, bend=.12), .08)
def horn(pts, rad, s):
    q = curve([(x * s, y, z) for x, y, z in pts], rad, 12); return q
HP = [(1.0, 11.3, -2.6), (2.2, 11.75, -2.25), (3.25, 12.35, -2.35), (3.62, 13.2, -3.05), (3.15, 13.85, -4.05)]; HR = [.72, .70, .56, .38, .07]
hn = horn(HP, HR, 1); h.add(hn, 'horn', .03)
hl = horn(HP[:3], HR[:3], -1).cut(egg((-3.75, 12.6, -2.35), (.55, .8, .8)).displace(noise(2.2, 1, 3), .22), .02); h.add(hl, 'horn', .03)
for s, n in ((1, 6), (-1, 4)):                                                                # growth rings
    for i in range(n):
        u = .75 + i * .42; j = min(int(u), 3); f = u - j; p = np.array(HP[j]) * (1 - f) + np.array(HP[j + 1]) * f; d = nrm(np.array(HP[j + 1]) - np.array(HP[j])); r = HR[j] * (1 - f) + HR[j + 1] * f
        p, d = p * (s, 1, 1), d * (s, 1, 1); h.add(cone(tuple(p - d * .11), tuple(p + d * .11), r + .09, r + .05, .05), 'horn2', .02)
h.paint(ball((3.1, 13.95, -4.1), 1.05), 'hornT', .9)
eye = m.seg('Eyes', 'Head', (0, 10.35, -4.3), 120, glow='#ffa52e', atlas=0)
for s in (-1, 1): eye.add(egg((.62 * s, 10.34, -4.38), (.33, .19, .22)).rot(0, 0, 20 * s, (.62 * s, 10.34, -4.38)), 'tooth')
hi = m.seg('HornIce', 'Head', (-3.1, 12.3, -2.4), 120, glow='#4fe3ff', atlas=0)
for a, b, r in (((-3.0, 12.2, -2.35), (-3.95, 13.6, -2.9), .40), ((-3.1, 12.2, -2.2), (-4.2, 12.75, -2.0), .28), ((-3.0, 12.3, -2.6), (-3.4, 13.1, -3.5), .24)): hi.add(cone(a, b, r, .04, .02), 'ice')

# --- jaw with the big tusks
j = m.seg('Jaw', 'Head', (0, 9.45, -2.9), 800, atlas=0)
j.add(box((0, 8.86, -3.75), (2.05, .72, 1.95), .3), 'skin2').add(egg((0, 8.68, -4.55), (.8, .42, .45)), 'skin2', .2)
j.cut(box((0, 9.28, -3.95), (1.5, .5, 1.5), .15), 'mouth', .04); j.add(egg((0, 9.02, -3.9), (.5, .16, .75)), 'tongue', .05)
j.add(curve([(1.02, 8.95, -4.45), (1.42, 9.35, -4.95), (1.40, 10.05, -5.15), (1.12, 10.55, -5.0)], [.30, .29, .21, .04], 9).both(), 'tooth', .03)
for x, l in ((-.62, .34), (-.3, .42), (.02, .32), (.33, .44), (.64, .33)): j.add(cone((x, 9.05, -4.62 + .15 * abs(x)), (x, 9.05 + l, -4.66 + .15 * abs(x)), .16, .05, .04), 'tooth', .01)
bd = [(-.95, 8.9, -3.4, 1.1), (-.72, 8.6, -4.2, 1.2), (-.3, 8.45, -4.6, 1.45), (.2, 8.42, -4.65, 1.6), (.65, 8.55, -4.3, 1.3), (.95, 8.9, -3.5, 1.1), (-.4, 8.5, -3.7, 1.3), (.4, 8.5, -3.7, 1.3)]
furry(j, Fur([b[:3] for b in bd], [nrm(np.array((b[0] * .25, -1, .22))) for b in bd], [(b[0] * .4, .1, -1) for b in bd], [b[3] for b in bd], .36, [.95, 1., 1.1, 1.1, 1., .95, .7, .7], bend=.12), .06)

# --- arms
a = m.seg('ArmR', 'Chest', (3.6, 9.3, .05), 950, atlas=1)
ab = union(ball((3.75, 9.2, .05), 1.62), cap((3.95, 9.1, .05), (4.95, 6.3, .2), 1.42, 1.08), k=.3); a.add(ab, 'furD')
furry(a, fur(scatter(ab, (3.4, 10.4, .05), (4.9, 6.5, .2), 5, lambda u: 7 + 2.4 * math.sin(3 * u), L=lambda u, g: 2.0, W=.66, lift=.12, droop=.5, down=(.06, -1, .06), tone=lambda u, g: 1.2 - .75 * u, seed=31)))
f = m.seg('ForeR', 'ArmR', (4.95, 6.3, .2), 850, atlas=1)
fb = union(ball((4.95, 6.3, .2), 1.06), cap((4.98, 5.9, .15), (5.05, 4.1, -.1), 1.2, 1.12), k=.3); f.add(fb, 'furD').add(cap((5.05, 4.2, -.1), (5.05, 3.4, -.12), .82), 'skin', .1)
furry(f, fur(scatter(fb, (4.95, 6.8, .2), (5.05, 3.95, -.1), 4, 8, L=lambda u, g: 1.7 + .15 * u, W=.62, lift=.2, droop=.4, tone=lambda u, g: .62 - .5 * u, seed=33), bend=.24))
hd = m.seg('HandR', 'ForeR', (5.05, 3.6, -.1), 1150, atlas=1)
hd.add(ball((5.05, 3.55, -.12), .9), 'skin').add(box((5.12, 2.45, -.2), (1.75, 1.95, 2.85), .6), 'skin', .3)
for i, z in enumerate((-1.32, -.53, .27, 1.02)):
    r = (.46, .50, .47, .41)[i]; hd.add(curve([(5.7, 2.4, z), (5.75, 1.42, z), (4.95, 1.05 + .04 * i, z), (4.25, 1.5, z), (4.45, 2.2, z)], [r, r * 1.08, r, r * .95, r * .8], 8), 'skin2', .05)
hd.add(curve([(5.0, 2.95, -1.45), (4.45, 2.2, -2.05), (4.15, 1.5, -1.7)], [.5, .47, .38], 6), 'skin2', .08)
crust = union(egg((5.85, 2.7, -.15), (.5, .95, 1.5)), egg((5.3, 2.75, -1.55), (.75, .8, .38)), k=.3).displace(cracks(1.0, .3, 4), -.09); hd.add(crust, 'ice', .04)
for q in ((5.7, 3.3, -1.0, 6.7, 4.1, -1.5), (5.8, 3.4, .0, 7.0, 4.5, .1), (5.7, 3.1, .9, 6.6, 3.8, 1.5), (5.3, 3.2, -1.6, 5.5, 4.1, -2.5)): hd.add(cone(q[:3], q[3:], .4, .05, .03), 'ice', .02)
ic = m.seg('IceR', 'HandR', (5.6, 2.1, 0), 130, glow='#4fe3ff', atlas=1)
for z, l, dz in ((-1.32, 1.0, -.45), (-.53, 1.35, -.1), (.27, 1.15, .1), (1.02, .8, .35)): ic.add(cone((5.9, 1.95, z), (6.15 + l * .7, 1.9 - l * .3, z + dz), .42, .03, .02), 'ice')
ic.add(cone((5.15, 2.55, -1.7), (5.1, 2.35, -2.75), .38, .03, .02), 'ice')
for n in ('Arm', 'Fore', 'Hand', 'Ice'): m.mirror(m.segs[n + 'R'], n + 'L', dict(Arm='Chest', Fore='ArmL', Hand='ForeL', Ice='HandL')[n])
wr = m.segs['ForeL']                                                                            # snapped rope and carabiner still tied round the left wrist
for i, y in enumerate((3.72, 3.98)): wr.add(ring((-5.05, y, -.1), .92 + .05 * i, .17).rot(4, 0, 6 - 9 * i, (-5.05, y, -.1)), ('rope', 'rope2')[i], .02)

# --- legs
l = m.seg('LegR', 'Torso', (1.55, 4.5, .7), 600, atlas=1)
lb = cap((1.6, 4.5, .7), (1.95, 2.6, .05), 1.32, 1.0); l.add(lb, 'furD')
furry(l, fur(scatter(lb, (1.6, 4.7, .6), (1.95, 2.7, .1), 3, 7, L=1.6, W=.6, lift=.25, tone=lambda u, g: .45 - .35 * u, seed=41)))
s_ = m.seg('ShinR', 'LegR', (1.95, 2.6, .05), 480, atlas=1)
sb = cap((1.95, 2.6, .05), (2.05, 1.1, .5), 1.0, .86); s_.add(sb, 'furD')
furry(s_, fur(scatter(sb, (1.95, 2.7, .1), (2.05, 1.35, .4), 3, 7, L=1.25, W=.54, lift=.32, tone=lambda u, g: .3 - .3 * u, seed=43)))
ft = m.seg('FootR', 'ShinR', (2.05, .95, .5), 600, atlas=1)
ft.add(ball((2.05, .95, .5), .78), 'skin').add(egg((2.1, .55, -.35), (1.05, .62, 1.5)).meet(half((0, -1, 0), 0), .1), 'skin', .25)
for i, (x, z, r) in enumerate(((1.35, -1.55, .42), (1.95, -1.85, .40), (2.5, -1.72, .37), (2.98, -1.35, .33))):
    ft.add(egg((x, r * .95, z), (r, r * .95, r * 1.35)), 'skin2', .08); ft.add(cone((x, r * 1.0, z - r * .95), (x + .03, .1, z - r * 2.25), r * .55, .04, .03), 'ice', .02)
for n in ('Leg', 'Shin', 'Foot'): m.mirror(m.segs[n + 'R'], n + 'L', dict(Leg='Torso', Shin='LegL', Foot='ShinL')[n])

# --- what is left of the expedition
g = m.seg('Gear', 'Chest', (0, 10, 1.8), 1300, atlas=0)
def shaft(p, q, r=.15): return cyl(p, q, r, .03)
def wound(p, r=.42): g.add(egg(p, (r, r * .6, r)).displace(noise(3, 1), .1), 'ice2', .03)
p, q = np.array((1.7, 9.6, 1.6)), np.array((4.0, 13.5, 3.4)); d = nrm(q - p)                      # long whaling harpoon with the lantern
g.add(shaft(tuple(p), tuple(q), .17), 'wood'); wound(p + d * .95, .5)
for k in (1.55, 4.35): g.add(cone(tuple(p + d * k), tuple(p + d * (k + .4)), .25, .25, .05), 'steel2')
g.add(ring(tuple(q + d * .15), .25, .08, 'x'), 'steel')
g.add(tube([tuple(q - d * .5), tuple(q - d * .5 + (0.05, -.3, .3)), tuple(q - d * .5 + (.05, -.75, .45))], .06), 'rope2', .01)
LN = q - d * .5 + (.05, -1.35, .45)
g.add(cone(tuple(LN + (0, .38, 0)), tuple(LN + (0, .7, 0)), .42, .14, .04), 'steel2').add(cyl(tuple(LN - (0, .55, 0)), tuple(LN - (0, .36, 0)), .42, .04), 'steel2')
for i in range(4): o = np.array((math.cos(i * 1.571 + .78), 0, math.sin(i * 1.571 + .78))) * .35; g.add(cyl(tuple(LN + o - (0, .45, 0)), tuple(LN + o + (0, .45, 0)), .06, .01), 'steel2')
p, q = np.array((-1.7, 9.6, 1.7)), np.array((-3.1, 12.6, 4.2)); d = nrm(q - p)                     # snapped harpoon with an orange tent rag
g.add(shaft(tuple(p), tuple(q), .17), 'wood2'); wound(p + d * .95, .5)
g.add(cone(tuple(q - d * .1), tuple(q + d * .55 + (.12, 0, 0)), .16, .03, .01), 'wood', .02).add(cone(tuple(q - d * .1), tuple(q + d * .3 - (.13, .06, 0)), .12, .02, .01), 'wood', .02)
g.add(ring(tuple(q - d * .45), .2, .09, 'y').scale(1), 'rope2', .01)
e = q - d * .4
g.add(prism([(e[2] - .1, e[1] + .12), (e[2] + .1, e[1] - 1.0), (e[2] + .75, e[1] - 1.55), (e[2] + .95, e[1] - 1.1), (e[2] + 1.45, e[1] - 1.75), (e[2] + 1.6, e[1] - .95), (e[2] + 2.05, e[1] - .9), (e[2] + 1.3, e[1] - .1)], e[0] - .13, e[0] + .13, .06, 'zy').displace(noise(.9, 1, 2), .07).rot(0, -24, 0, tuple(e)), 'flag', .02)
p, q = np.array((.1, 9.0, 2.9)), np.array((-.35, 9.9, 5.6)); d = nrm(q - p)                          # ice axe sunk in between the shoulder blades
g.add(shaft(tuple(p), tuple(q), .14), 'steel2'); g.add(cone(tuple(q - d * .8), tuple(q), .2, .2, .06), 'rope')
x = p + d * .85; g.add(curve([tuple(x + (0, 1.05, .35)), tuple(x + (0, .5, .02)), tuple(x + (0, -.1, -.05)), tuple(x + (0, -.7, -.35))], [.05, .17, .2, .1], 8), 'steel', .02)
for p, q in (((2.6, 8.5, 2.2), (3.9, 9.3, 4.0)), ((-2.9, 7.9, 1.9), (-4.2, 8.3, 3.7))): d = nrm(np.array(q) - p); g.add(shaft(p, q, .1), 'wood2').add(cone(tuple(np.array(q) - d * .55), q, .2, .2, .05), 'steel')
la = m.seg('Lantern', 'Gear', tuple(LN), 90, glow='#ffb03a', atlas=0); la.add(cyl(tuple(LN - (0, .34, 0)), tuple(LN + (0, .36, 0)), .27, .1), 'flag')

# --- clips --------------------------------------------------------------------------------------
LIMBS = dict(legR=('LegR', 'ShinR', 'FootR', (2.05, .95, .5), (.22, 0, -1)), legL=('LegL', 'ShinL', 'FootL', (-2.05, .95, .5), (-.22, 0, -1)),
    armR=('ArmR', 'ForeR', 'HandR', (5.05, 3.6, -.1), (.55, 0, 1)), armL=('ArmL', 'ForeL', 'HandL', (-5.05, 3.6, -.1), (-.55, 0, 1)))
G = 3.02                                                    # wrist height with the fist planted
def roll(y, rx): return y + (2.15 * math.sin(math.radians(-rx)) - .3 * (1 - math.cos(math.radians(rx))) if rx < 0 else .6 * math.sin(math.radians(rx)))   # pivot on toes / heel
def fR(x=2.35, z=.35, y=.95, rx=0, ry=-12): return (x, roll(y, rx), z, rx, ry, 0, 1)
def fL(x=-2.45, z=.95, y=.95, rx=0, ry=14): return (x, roll(y, rx), z, rx, ry, 0, 1)
def hR(x, z, y=G, rx=0, ry=0, rz=0, w=1): return (x, y, z, rx, ry, rz, w)
hL = hR; OFF = (0, 5, 0, 0, 0, 0, 0)
IDLE = dict(Torso=(-9, 3, 0, .05, -.62, .1), Chest=(-12, 5, 1), Head=(12, -8, 3), Jaw=(-5, 0, 0), ArmR=(18, 0, 13), ForeR=(26, 0, -4), HandR=(8, 0, -8), ArmL=(10, 0, -17), ForeL=(36, 0, 4), HandL=(6, 0, 8), Gear=(0, 0, 0),
    legR=fR(), legL=fL(), armR=(5.2, G, -2, 0, 0, 0, 0), armL=(-5.2, G, -2, 0, 0, 0, 0))
mv = Mover(m, LIMBS, IDLE, lag=dict(Head=.07, Jaw=.1, ForeR=.07, ForeL=.07, HandR=.13, HandL=.13),
    tips=dict(armR=('HandR', [(5.0, .6, -1.5), (5.0, .6, 1.2), (4.2, 1.1, 0), (5.9, 1.0, 0)]), armL=('HandL', [(-5.0, .6, -1.5), (-5.0, .6, 1.2), (-4.2, 1.1, 0), (-5.9, 1.0, 0)])))
B = lambda t, e, **k: (t, e, k)

mv.clip('idle', 3.0, [B(0, 'spline', **IDLE),
    B(1.3, 'spline', Torso=(-7, 1, 1, -.12, -.48, .08), Chest=(-6, 0, -2), Head=(5, 6, -4), Jaw=(-12, 0, 0), ArmR=(12, 0, 19), ArmL=(6, 0, -23), ForeR=(32, 0, -4), ForeL=(40, 0, 4)),
    B(2.0, 'spline', Head=(7, 14, -5), Chest=(-8, -3, -2)), B(3.0, 'spline', **IDLE)], loop=True)

# knuckle gallop: fists slam down, hips swing through, feet push off. 12 studs in 1.2 s
V = 10.; fl = lambda t: V * t
W0 = dict(Torso=(-27, 5, 3, 0, -.75, -.1), Chest=(-20, 7, -3), Head=(40, -6, 0), Jaw=(-9, 0, 0))
mv.clip('walk', 1.2, [B(0, 'spline', armR_pole=(.12, 0, 1), armL_pole=(-.12, 0, 1)), B(0, 'spline', **W0), B(.24, 'spline', Torso=(-33, 0, 0, 0, -.30, -.2), Chest=(-9, -2, 1), Head=(37, 2, 0), Jaw=(-16, 0, 0)), B(.52, 'spline', Torso=(-21, -5, -3, 0, -.85, -.1), Chest=(-9, -6, 2), Head=(28, 6, 0)),
    B(.80, 'spline', Torso=(-14, 0, 0, 0, -.55, 0), Chest=(-13, 0, 0), Head=(26, 0, 0), Jaw=(-6, 0, 0)), B(1.02, 'spline', Torso=(-18, 5, 3, 0, -.05, -.1), Chest=(-17, 7, -2), Head=(35, -5, 0)), B(1.2, 'spline', **W0),
    B(0, 'spline', armR=hR(4.15, -5.6)), B(.46, 'linear', armR=hR(4.15, -1.0)), B(.62, 'spline', armR=hR(4.4, .5, 4.1, -35)), B(.88, 'spline', armR=hR(4.6, -2.6, 5.4, 5)), B(1.09, 'spline', armR=hR(4.3, -6.0, 4.7, 22)), B(1.2, 'spline', armR=hR(4.15, -5.6)),
    B(0, 'spline', armL=hR(-4.3, -6.2, 4.3, 20)), B(.07, 'spline', armL=hR(-4.15, -5.2)), B(.52, 'linear', armL=hR(-4.15, -.7)), B(.68, 'spline', armL=hR(-4.4, .7, 4.2, -35)), B(.94, 'spline', armL=hR(-4.6, -2.6, 5.4, 5)), B(1.2, 'spline', armL=hR(-4.3, -6.2, 4.3, 20)),
    B(0, 'spline', legR=fR(2.3, 2.5, 1.35, -40, -6)), B(.24, 'spline', legR=fR(2.6, .9, 2.3, -12, -10)), B(.44, 'spline', legR=fR(2.4, -1.45, 1.35, 16, -10)), B(.52, 'spline', legR=fR(2.3, -1.4)), B(.86, 'linear', legR=fR(2.3, 2.0)), B(.98, 'linear', legR=fR(2.3, 2.75, .95, -24)), B(1.2, 'spline', legR=fR(2.3, 2.5, 1.35, -40, -6)),
    B(0, 'spline', legL=fL(-2.3, 2.6, 1.2, -36, 8)), B(.06, 'spline', legL=fL(-2.4, 2.3, 1.5, -36, 8)), B(.31, 'spline', legL=fL(-2.6, .7, 2.3, -10, 12)), B(.51, 'spline', legL=fL(-2.4, -1.2, 1.35, 16, 12)), B(.59, 'spline', legL=fL(-2.3, -1.1)), B(.93, 'linear', legL=fL(-2.3, 2.3)), B(1.05, 'linear', legL=fL(-2.3, 2.95, .95, -24)), B(1.2, 'spline', legL=fL(-2.3, 2.6, 1.2, -36, 8))],
    loop=True, events={'step': .02, 'step2': .55})

# right hook that would flatten a car
mv.clip('attack', .9, [B(.34, 'out', Torso=(-2, -24, 3, .2, -.7, .5), Chest=(0, -34, 4), Head=(4, 44, 0), Jaw=(-14, 0, 0), ArmR=(-22, 0, 62), ForeR=(85, 0, 0), HandR=(10, 0, 0), ArmL=(48, 0, -24), ForeL=(60, 0, 0), legR=fR(2.45, 1.2)),
    B(.40, 'linear', Torso=(-1, -26, 3, .2, -.72, .55), Chest=(0, -37, 4)), B(.52, 'in', Torso=(-20, 20, -4, -.1, -.95, -.7), Chest=(-18, 36, -6), Head=(24, -36, 0), Jaw=(-24, 0, 0), ArmR=(74, 34, 24), ForeR=(28, 0, 0), HandR=(4, 0, 0), ArmL=(-30, 0, -34), ForeL=(40, 0, 0), legR=fR(2.4, -.9)),
    B(.64, 'out', Torso=(-22, 27, -5, -.2, -.98, -.75), Chest=(-19, 44, -6), Head=(24, -46, 0), ArmR=(66, 52, 14), ForeR=(48, 0, 0))], events={'hit': .5})
mv.clip('hit', .3, [B(.08, 'out', Torso=(-2, -5, 2, 0, -.7, .3), Chest=(5, -9, 4), Head=(22, 16, 8), Jaw=(-18, 0, 0), ArmR=(8, 0, 26), ArmL=(2, 0, -30))])

CR = dict(Torso=(-34, 0, 0, 0, -1.2, .5), Chest=(-22, 0, 0), Head=(-4, 0, 0), Jaw=(0, 0, 0), legR=fR(2.7, -.2, ry=-20), legL=fL(-2.7, .6, ry=20), armR=hR(4.7, -4.6), armL=hR(-4.7, -4.3))
UP = dict(Torso=(9, 0, 0, 0, -.55, .5), Chest=(16, 0, 0), Head=(4, 0, 0), Jaw=(-22, 0, 0), ArmR=(172, 0, 14), ForeR=(38, 0, -8), HandR=(-12, 0, 0), ArmL=(166, 0, -16), ForeL=(44, 0, 8), HandL=(-12, 0, 0), armR=OFF, armL=OFF)
SM = dict(Torso=(-33, 0, 0, 0, -1.2, -.2), Chest=(-24, 0, 0), Head=(48, 0, 0), Jaw=(-26, 0, 0), armR=hR(2.7, -6.3), armL=hR(-2.7, -6.1), ArmR=(60, 0, 0), ArmL=(60, 0, 0), ForeR=(20, 0, 0), ForeL=(20, 0, 0))
def slam(t0, t1, up=None):
    """Rear up from t0, both fists strike the ground at t1."""
    U = {**UP, **(up or {}), 'armR': hR(4.2, -2.5, 12.5, 140, w=0), 'armL': hR(-4.2, -2.3, 12.5, 140, w=0)}
    return [B(t0 + .22, 'smooth', Torso=(-18, 0, 0, 0, -1.2, .3), Chest=(-16, 0, 0), Head=(10, 0, 0), ArmR=(-18, 0, 16), ArmL=(-22, 0, -20), ForeR=(30, 0, 0), ForeL=(34, 0, 0)), B(t1 - .32, 'smooth', **U),
        B(t1 - .16, 'linear', **{**U, 'Torso': (11, 0, 0, 0, -.45, .55), 'Chest': (20, 0, 0)}), B(t1, 'in', **SM), B(t1 + .14, 'out', Torso=(-36, 0, 0, 0, -1.45, -.25), Chest=(-28, 0, 0)), B(t1 + .42, 'smooth', Torso=(-31, 0, 0, 0, -1.15, -.1), Chest=(-22, 0, 0), Head=(50, 0, 0)), B(t1 + .45, 'linear', armR=SM['armR'], armL=SM['armL'])]
mv.clip('slam', 2.2, slam(0, 1.12), events={'hit': 1.1})

WIDE = dict(Torso=(6, 0, 0, 0, -.5, .2), Chest=(18, 0, 0), Head=(26, 0, 0), Jaw=(-38, 0, 0), ArmR=(20, -30, 74), ForeR=(62, 0, 0), HandR=(10, 0, 0), ArmL=(14, 30, -80), ForeL=(70, 0, 0), HandL=(10, 0, 0), armR=OFF, armL=OFF)
COIL = dict(Torso=(-30, 0, 0, 0, -1.2, .4), Chest=(-30, 0, 0), Head=(-10, 0, 0), Jaw=(0, 0, 0), ArmR=(40, 0, -6), ForeR=(112, 0, -14), HandR=(20, 0, 0), ArmL=(46, 0, 6), ForeL=(108, 0, 14), HandL=(20, 0, 0), armR=OFF, armL=OFF)
SH = ('Chest', 'Head', 'ArmR', 'ArmL')
mv.clip('roar', 2.0, [B(.16, 'out', ForeR=(85, 0, -8), ForeL=(90, 0, 8)), B(.42, 'smooth', **COIL), B(.52, 'linear', **COIL), B(.66, 'out', **WIDE), B(1.45, 'linear', Chest=(21, 4, 0), Head=(29, -8, 0), Jaw=(-41, 0, 0))], shake=[(.66, 1.5, 1.6, 9, SH)], events={'roar': .6})

# paws the ground, then gallops on all fours, shoulder first
RU = dict(Torso=(-40, 4, 0, 0, -1.05, -.6), Chest=(-20, 6, 4), Head=(16, -6, 0), Jaw=(-20, 0, 0))
mv.clip('charge', 1.6, [B(.22, 'smooth', Torso=(-28, 0, 0, 0, -1.3, .8), Chest=(-24, -6, 0), Head=(30, 4, 0), armL=hR(-4.6, -4.6)), B(.22, 'smooth', armR=hR(4.7, -5.0)), B(.36, 'smooth', armR=hR(4.8, -5.2, 5.0, 25)), B(.5, 'in', armR=hR(4.7, -4.9)), B(.62, 'out', armR=hR(4.8, -2.6, 3.25, -10)),
    B(.92, 'smooth', Torso=(-22, -6, 0, 0, -1.6, 1.6), Chest=(-30, -10, 0), Head=(26, 12, 0), Jaw=(-4, 0, 0), armR=hR(4.7, -3.0), armL=hR(-4.7, -3.8)), B(1.0, 'linear', Torso=(-22, -6, 0, 0, -1.65, 1.7)),
    B(1.12, 'in', **RU, armR=hR(4.9, -6.6, 4.4, 30), armL=hR(-5.2, .8, 4.8, -45), legR=fR(2.3, 2.8, 1.3, -42), legL=fL(-2.3, -1.6, 1.6, 12)), B(1.28, 'spline', Torso=(-37, -3, 0, 0, -.75, -.7), armR=hR(4.6, -3.4), armL=hR(-5.3, -3.4, 5.5, 5), legR=fR(2.4, 1.0, 2.2, -14), legL=fL(-2.3, .9)),
    B(1.44, 'spline', Torso=(-41, -5, 0, 0, -1.05, -.6), Chest=(-20, -7, -4), armR=hR(4.9, .6, 4.6, -45), armL=hR(-4.9, -6.5, 4.4, 30), legR=fR(2.3, -1.6, 1.6, 12), legL=fL(-2.3, 2.8, 1.3, -42)), B(1.6, 'spline', **RU, armR=hR(4.9, -6.6, 4.4, 30), armL=hR(-5.2, .8, 4.8, -45), legR=fR(2.3, 2.8, 1.3, -42), legL=fL(-2.3, -1.6, 1.6, 12))], end=False, lag=.5, events={'hit': 1.02})

# digs out a glacier with both hands and hurls it at the sky
mv.clip('rain', 2.2, [B(.22, 'smooth', armR=hR(4.6, -4.6, 4.8, 15), armL=hR(-4.6, -4.4, 4.8, 15)), B(.45, 'smooth', **{**CR, 'Head': (20, 0, 0), 'armR': hR(3.0, -4.9), 'armL': hR(-3.0, -4.7)}), B(.62, 'linear', armR=hR(3.0, -4.9), armL=hR(-3.0, -4.7), Torso=(-35, 0, 0, 0, -1.3, .6)),
    B(1.0, 'in', **{**UP, 'Torso': (10, 0, 0, 0, -.3, .3), 'Chest': (20, 0, 0), 'Head': (34, 0, 0), 'Jaw': (-34, 0, 0), 'ForeR': (12, 0, 0), 'ForeL': (14, 0, 0), 'ArmR': (165, 0, 26), 'ArmL': (160, 0, -28), 'armR': hR(4.5, -5, 11, 120, w=0), 'armL': hR(-4.5, -5, 11, 120, w=0)}), B(1.12, 'out', ArmR=(182, 0, 40), ArmL=(178, 0, -42), Chest=(25, 0, 0)), B(1.5, 'linear', ArmR=(176, 0, 44), ArmL=(172, 0, -46), Chest=(22, 0, 0), Head=(36, 0, 0))], shake=[(1.05, 1.6, 1.1, 9, SH)], events={'hit': 1.02})

# summons with a drum roll on its own chest
def beat(t, side, F0, F1):
    n, k = ('armR', 1) if side > 0 else ('armL', -1); return [B(t - .13, 'smooth', **{n: (5.0 * k, 8.2, -4.2, 0, 0, 0, 1)}), B(t, 'in', **{n: (3.1 * k, 7.1, -3.7, 0, 0, 0, 1)}), B(t + .05, 'linear', **{n: (3.15 * k, 7.1, -3.8, 0, 0, 0, 1)})]
FREE = dict(armR_free=(1, 0, 0), armL_free=(1, 0, 0), armR_pole=(1, -.1, .1), armL_pole=(-1, -.1, .1), HandR=(20, 0, 0), HandL=(20, 0, 0))
def drum(t0, n, dt=.19, s=1):
    out = [B(max(0, t0 - .3), 'linear', armR_pole=(.9, -.1, .4), armL_pole=(-.9, -.1, .4))]; out.append(B(t0 - .02, 'smooth', **{**FREE, 'Chest': (6, 0, 0), 'Torso': (0, 0, 0, 0, -.55, .3)}))
    for i in range(n): t = t0 + .16 + i * dt; k = s if i % 2 == 0 else -s; out += beat(t, k, 0, 0) + [B(t + .03, 'spline', Chest=(9, -9 * k, 2 * k), Torso=(1, -3 * k, 0, .1 * k, -.6, .3))]
    return out
mv.clip('summon', 2.2, [B(0, 'linear', armR=(5.4, 5, -3, 0, 0, 0, 0), armL=(-5.4, 5, -3, 0, 0, 0, 0))] + drum(.3, 5) + [B(.4, 'smooth', Head=(18, 0, 0), Jaw=(-16, 0, 0)), B(1.28, 'linear', Head=(16, 0, 0), Jaw=(-12, 0, 0)), B(1.45, 'out', **{**WIDE, 'Head': (34, 0, 0)}), B(1.8, 'linear', Head=(32, 0, 0), Jaw=(-40, 0, 0), Chest=(20, 0, 0))], shake=[(1.45, 1.9, 1.3, 9, SH)], events={'hit': 1.4})

# knees give way, props itself on one fist, crashes on its face
mv.clip('death', 2.9, [B(.16, 'out', Torso=(6, 10, 4, .1, -.4, .6), Chest=(16, 14, 6), Head=(30, -12, 10), Jaw=(-34, 0, 0), ArmR=(30, 0, 60), ArmL=(20, 0, -66), ForeR=(40, 0, 0), ForeL=(40, 0, 0)), B(.55, 'smooth', Torso=(-8, -8, -6, -.3, -.9, .4), Chest=(-14, -12, -8), Head=(-6, 10, -12), Jaw=(-14, 0, 0), ArmR=(24, 0, 20), ArmL=(34, 0, -14), legR=fR(2.6, .9)),
    B(.95, 'in', Torso=(-14, -6, -4, 0, -2.75, .1), Chest=(-22, -6, -4), Head=(-14, 8, -8), legR=fR(2.6, 2.2, .75, -62), legL=fL(-2.7, 2.4, .75, -62), armR=hR(4.6, -4.4), ArmL=(10, 0, -12)), B(1.08, 'out', Torso=(-16, -6, -4, 0, -2.9, 0)), B(1.5, 'smooth', Torso=(-20, -10, -8, .2, -2.8, 0), Chest=(-20, -10, -10), Head=(20, 6, -10), Jaw=(-26, 0, 0), armR=hR(4.6, -4.4)),
    B(1.95, 'in', Torso=(-76, -10, -6, .3, -2.95, -.6), Chest=(-12, -6, -4), Head=(26, 24, 8), Jaw=(-22, 0, 0), armR=hR(5.6, -6.5, 3.0, 60, 0, 0, 0), ArmR=(120, 0, 44), ForeR=(30, 0, 0), HandR=(20, 0, 0), ArmL=(20, 0, -50), ForeL=(24, 0, 0), legR=(2.4, 1.0, 4.2, -84, -14, 0, 1), legL=(-2.5, 1.0, 4.3, -84, 14, 0, 1)),
    B(2.07, 'out', Torso=(-72, -10, -6, .3, -2.6, -.6)), B(2.2, 'in', Torso=(-76, -10, -6, .3, -2.95, -.6)), B(2.4, 'linear', Torso=(-76, -10, -6, .3, -2.95, -.6), legR=(2.4, 1.0, 4.2, -84, -14, 0, 1), legL=(-2.5, 1.0, 4.3, -84, 14, 0, 1)), B(2.9, 'in', Torso=(-76, -10, -6, .3, -13, -.6), legR=(2.4, -9.05, 4.2, -84, -14, 0, 1), legL=(-2.5, -9.05, 4.3, -84, 14, 0, 1))],
    end=False, lag=.6, floor=2.4, events={'fall': 1.93})

# short entrance: bursts out of the snow
def up(d, dy): return {k: (v[0], v[1] + dy) + tuple(v[2:]) if k[:3] in ('leg', 'arm') and len(v) == 7 else v[:3] + (v[3], v[4] + dy, v[5]) if k == 'Torso' else v for k, v in d.items()}
mv.clip('spawn', .9, [B(0, 'linear', **up({**CR, 'armR': OFF, 'armL': OFF, 'ArmR': (150, 0, 10), 'ArmL': (150, 0, -10)}, -15)), B(.38, 'out', **up({**WIDE, 'legR': fR(rx=-30), 'legL': fL(rx=-30), 'ArmR': (150, 0, 30), 'ArmL': (150, 0, -30)}, 1.6)), B(.56, 'in', **CR), B(.64, 'out', Torso=(-36, 0, 0, 0, -1.4, .5))], floor=-1., events={'burst': .15, 'land': .55})

# the entrance: falls out of the sky, lifts its head, drums, coils, roars, breaks the ground
AIR = {**CR, 'Torso': (-6, 0, 0, 0, 0, .4), 'Chest': (4, 0, 0), 'Head': (-16, 0, 0), 'ArmR': (150, 0, 24), 'ArmL': (142, 0, -28), 'ForeR': (30, 0, 0), 'ForeL': (34, 0, 0), 'armR': hR(4.7, -4.6, G + 5, 60, w=0), 'armL': hR(-4.7, -4.3, G + 5, 60, w=0), 'legR': fR(2.4, 1.2, 1.2, -30), 'legL': fL(-2.4, 1.9, 1.6, -40)}
LAND = {**CR, 'Head': (-14, 6, 0)}
mv.clip('intro', 7.0, [B(0, 'linear', **up(AIR, 70)), B(.78, 'linear', **up(AIR, 62)), B(1.08, 'in', **LAND), B(1.18, 'out', Torso=(-37, 0, 0, 0, -1.5, .4), Chest=(-27, 0, 0)), B(1.42, 'smooth', Torso=(-34, 0, 0, 0, -1.25, .5), Chest=(-23, 0, 0)), B(1.62, 'linear', Head=(-12, 6, 0), Chest=(-24, 0, 0), Torso=(-34, 0, 0, 0, -1.25, .5)),
    B(1.98, 'smooth', Head=(44, -4, 0), Jaw=(-8, 0, 0), armR=CR['armR'], armL=CR['armL'], Torso=(-30, 0, 0, 0, -1.45, .5)), B(2.08, 'linear', armR_free=(0, 0, 0), armL_free=(0, 0, 0))] + drum(2.24, 2, .17) + [B(2.24, 'smooth', Head=(12, 0, 0)),
    B(2.62, 'linear', Head=(8, 0, 0)), B(2.92, 'out', **COIL), B(3.2, 'linear', **COIL), B(3.35, 'out', **WIDE), B(3.5, 'linear', Chest=(21, 0, 0), Head=(30, 0, 0)), B(4.1, 'linear', Chest=(19, 5, 0), Head=(28, -10, 0), Jaw=(-41, 0, 0), ArmR=(24, -30, 70), ArmL=(18, 30, -76), Torso=WIDE['Torso'], ForeR=(62, 0, 0), ForeL=(70, 0, 0), HandR=(10, 0, 0), HandL=(10, 0, 0))] + slam(4.12, 5.2) + [
    B(5.68, 'linear', Head=(44, 0, 0), Jaw=(-20, 0, 0)), B(6.25, 'smooth', Torso=(-12, 6, 0, .1, -.8, .1), Chest=(-16, 10, 2), Head=(14, -16, 4), Jaw=(-14, 0, 0), armR=OFF, armL=OFF, ArmR=(26, 0, 22), ArmL=(16, 0, -26), ForeR=(40, 0, -4), ForeL=(46, 0, 4), HandR=(8, 0, -8), HandL=(6, 0, 8)), B(6.7, 'linear', Torso=(-12, 6, 0, .1, -.75, .1), Chest=(-14, 10, 2), Head=(12, -16, 4))],
    shake=[(3.3, 4.2, 1.8, 9, SH)], events={'whoosh': .8, 'land': 1.07, 'step': 2.4, 'burst': 3.2, 'roar': 3.35, 'signature': 5.2})

if __name__ == '__main__': main(m); audit(m); floaters(m)
