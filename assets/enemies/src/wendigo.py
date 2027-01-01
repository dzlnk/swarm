"""Wendigo, wave 50 boss of the Frost arena: starved giant with a deer skull, icicle antlers, open ribs around a glowing heart, very long claws."""
from kit import *
from frost import *

m = Monster('Wendigo', 16, dict(hide='#2c3558', hide2='#1c2240', hide3='#41507f', furD='#231a2c', fur='#5a4348', furL='#d9e8f7', bone='#efe3c6', bone2='#b79f7c', dark='#0f1024', antler='#6a4a3a', antler2='#3d2a2c', antT='#e6cfa6',
    ice='#bfeeff', ice2='#5fc4f2', rag='#2a4f9e', rag2='#1b2f66', orange='#f08a2c', orange2='#b4551c', claw='#d9c9a4', clawD='#171a30', gum='#5a2440', wood='#8a5a34'))
def furry(s, f, k=.08): s.add(f, 'fur', k); s.paint(f.dark(), 'furD'); s.paint(f.light(), 'furL')
def P2(p, s): return (p[0] * s, p[1], p[2])

# --- pelvis, waist, spine
t = m.seg('Torso', None, (0, 6.9, .5), 1000, atlas=0)
t.add(egg((0, 7.0, .5), (1.25, .75, .85)), 'hide').add(cap((0, 7.2, .55), (0, 8.6, .6), .78, .82), 'hide', .3)
t.add(curve([(1.2, 7.75, .0), (1.45, 7.2, .1), (.9, 6.75, -.3), (.35, 6.6, -.35)], [.2, .3, .24, .14], 8).both(), 'bone', .05)      # hip bones push through
for i in range(3): t.add(egg((0, 7.4 + i * .5, 1.34 - .02 * i), (.27, .22, .34)), 'bone', .06)
for i in range(2): t.add(egg((.36, 7.75 + i * .5, -.12), (.34, .24, .2)).both(), 'hide3', .08)
t.add(ring((0, 7.05, .48), 1.12, .2).rot(0, 0, -5, (0, 7, .5)), 'rag2', .03)
hips = union(egg((0, 7.0, .5), (1.4, .8, 1.0)), k=0)
furry(t, fur(scatter(hips, (0, 7.2, .5), (0, 6.6, .5), 2, 8, start=40, sweep=280, L=1.55, W=.42, lift=.3, droop=.3, tone=lambda u, a: .45 - .2 * u, seed=3)))
lo = m.seg('Loin', 'Torso', (0, 7.05, -.45), 380, atlas=0)
def rag(poly, z, th=.1): return prism(poly, z - th, z + th, .06)
lo.add(rag([(-.75, 7.25), (.8, 7.2), (.72, 5.4), (.45, 4.5), (.28, 5.15), (.02, 3.75), (-.2, 4.9), (-.48, 4.2), (-.66, 5.5)], -.62, .12).displace(noise(.9, 1, 5), .1), 'rag')
lo.paint(grad('y', 5.6, 3.9), 'rag2'); lo.add(box((.1, 7.0, -.74), (.62, .5, .2), .08), 'bone', .02); lo.cut(ball((.1, 7.0, -.9), .13), 'dark')

# --- rib cage, hollow, with a heart of cold fire
c = m.seg('Chest', 'Torso', (0, 8.5, .6), 3550, atlas=0)
cage = egg((0, 10.15, .1), (1.95, 1.95, 1.6)); sh = union(cap((-1.9, 11.05, .3), (1.9, 11.05, .3), .85), cage, k=.5)
c.add(cap((0, 8.4, .6), (0, 9.2, .65), .75), 'hide').add(sh, 'hide', .3)
c.cut(union(egg((0, 9.95, -.55), (1.5, 1.5, 1.45)), box((0, 9.6, -1.4), (2.3, 2.3, 1.6), .5), k=.3), 'dark', .12)
c.add(cap((0, 8.6, .75), (0, 11.0, .8), .3), 'bone2', .1)
for i in range(4):
    y = 10.9 - i * .62; w = (1.55, 1.86, 1.9, 1.6)[i]; o = (.18, .24, .5, .8)[i]
    c.add(curve([(w * .8, y + .28, .7), (w * 1.03, y + .08, -.1), (w * .86, y - .14, -1.08), (o, y - .28 + (.14 if i > 2 else 0), -1.58 + .05 * i)], [.2, .25, .23, .17 if i < 2 else .05], 8).both(), 'bone', .03)
c.add(tube([(0, 10.95, -1.32), (.02, 10.3, -1.52), (0, 9.72, -1.48)], [.27, .24, .13]), 'bone', .06)
c.add(cap((-1.7, 11.25, -.5), (1.7, 11.25, -.5), .22), 'bone', .1)                                              # collar bones
c.add(cap((0, 10.9, .1), (0, 11.75, -.75), .72, .56), 'hide2', .25)                                             # neck root
clear = box((0, 9.4, -1.6), (3.3, 2.6, 1.9), .4)
mb = union(sh, cap((0, 10.9, .1), (0, 11.75, -.75), .74, .58), k=.4)
furry(c, fur(scatter(mb, (0, 11.6, .2), (0, 9.9, .4), 4, lambda u: 9 + 3 * u, start=78, sweep=204, L=lambda u, a: 1.75 + .5 * u, W=.52, lift=.3, droop=.25, tone=lambda u, a: .92 - .5 * u, seed=7),
    scatter(sh, (-2.5, 11.05, .3), (2.5, 11.05, .3), 6, 5, start=-65, sweep=230, L=2.1, W=.62, lift=.6, droop=.3, down=(0, -1, .15), tone=lambda u, a: .95, seed=9), clear=clear, bend=.12))
hrt = m.seg('Heart', 'Chest', (0, 9.9, -.45), 260, glow='#4fe3ff', atlas=0)
hrt.add(egg((-.2, 10.05, -.55), (.62, .72, .58)), 'ice').add(egg((.32, 9.8, -.5), (.48, .55, .5)), 'ice', .1).add(cap((-.1, 10.5, -.4), (.15, 11.0, .1), .2, .16), 'ice', .05).add(cap((.2, 9.5, -.4), (.5, 8.95, .1), .18, .08), 'ice', .05)

# --- fur cloak hanging from the shoulders
cp = m.seg('Cape', 'Chest', (0, 11.1, 1.1), 1100, atlas=0)
slab = union(box((0, 9.6, 1.55), (3.0, 3.6, .7), .3), k=0); cp.add(slab, 'furD')
furry(cp, fur(*[scatter(slab, (0, 11.0, 1.4), (0, 8.1, 1.45), 4, 7, start=105, sweep=150, L=lambda u, a: 1.9 + .9 * u * (1 + .4 * math.sin(a * .3)), W=.56, lift=.2, droop=.3, tone=lambda u, a: .8 - .62 * u, seed=12)], bend=.1))

# --- deer skull
h = m.seg('Head', 'Chest', (0, 11.6, -.6), 3800, atlas=0)
h.add(cap((0, 11.5, -.5), (0, 12.35, -1.5), .62, .72), 'hide2')
h.add(egg((0, 12.75, -1.95), (1.08, .92, 1.15)), 'bone', .12)
sn = union(cap((0, 12.62, -2.5), (0, 11.9, -4.45), .80, .46), box((0, 11.95, -3.6), (1.05, .5, 1.9), .2).rot(-18, 0, 0, (0, 11.95, -3.6)), k=.3); h.add(sn, 'bone', .35)
h.add(curve([(-1.22, 12.75, -2.2), (-.85, 13.2, -2.72), (0, 13.02, -2.95), (.85, 13.2, -2.72), (1.22, 12.75, -2.2)], [.2, .27, .2, .27, .2], 10), 'bone', .14)      # brow ridge
h.add(cap((1.0, 12.3, -2.0), (.72, 11.95, -3.2), .2, .16).both(), 'bone', .12)                                   # cheek bones
for s in (-1, 1): h.cut(egg((.86 * s, 12.68, -2.72), (.56, .48, .56)).rot(0, 24 * s, 14 * s, (.86 * s, 12.68, -2.72)), 'dark', .06)
h.cut(egg((.2, 12.1, -4.62), (.17, .38, .42)).rot(-20, 0, 0, (.2, 12.1, -4.6)).both(), 'dark', .04)
h.cut(box((0, 11.42, -3.4), (.72, .5, 2.3), .15).rot(-18, 0, 0, (0, 11.4, -3.4)), 'gum', .04)
for i in range(5):
    z = -4.55 + i * .42; y = 11.66 + (z + 4.4) * .3; x = .30 + .06 * i; l = (.62, .85, .42, .4, .36)[i]
    h.add(cone((x, y, z), (x * 1.05, y - l, z - .06), .17, .03, .03).both(), 'bone2' if i > 1 else 'bone', .01)
crk = curve([(.35, 13.62, -1.7), (.5, 13.4, -2.4), (.28, 12.95, -3.0), (.4, 12.5, -3.4)], [.02, .07, .06, .02], 9); h.cut(crk, 'dark', .02)
h.paint(both_masks(noise(1.3, 2, 4), grad('z', -4.2, -1.2)), 'bone2', amount=.8)
h.paint(egg((0, 12.75, -2.0), (1.3, 1.2, 1.4)).cut(half((0, -1, .25), -12.6)), 'bone')
hbase = union(cap((0, 11.5, -.5), (0, 12.35, -1.5), .7, .8), egg((0, 12.75, -1.7), (1.0, .85, 1.0)), k=.2)
furry(h, fur(scatter(hbase, (0, 13.0, -1.3), (0, 11.8, -.8), 3, 8, start=80, sweep=200, L=1.45, W=.42, lift=.35, droop=.2, down=(0, -1, .35), tone=lambda u, a: .7 - .25 * u, seed=21), bend=.12))
h.add(egg((1.35, 12.75, -1.35), (.62, .2, .3)).rot(0, 0, -22, (1.0, 12.8, -1.3)).both(), 'hide', .06)          # torn ears
def antler(s, tines, beam, rad):
    B = [P2(p, s) for p in beam]; h.add(curve(B, rad, 14), 'antler', .08); h.add(ring(B[0], .36, .12).rot(0, 0, -30 * s, B[0]), 'antler2', .04)
    for (a, b, c_, r) in tines: h.add(curve([P2(a, s), P2(b, s), P2(c_, s)], [r, r * .72, .04], 6), 'antler', .08)
BM = [(.55, 13.35, -1.55), (1.5, 13.75, -1.0), (2.75, 14.0, -.75), (3.85, 14.55, -1.15), (4.35, 15.45, -1.95)]
TN = [((1.1, 13.6, -1.2), (1.25, 14.0, -1.9), (1.0, 14.75, -2.5), .22), ((1.7, 13.8, -.95), (1.75, 14.9, -.8), (1.45, 15.95, -1.2), .27), ((2.7, 14.0, -.75), (2.95, 14.95, -.55), (2.75, 15.98, -.95), .25), ((3.5, 14.35, -.95), (4.4, 14.55, -.5), (5.15, 15.2, -.5), .2), ((3.0, 14.1, -.85), (3.3, 14.2, -1.7), (3.35, 14.8, -2.4), .18)]
antler(1, TN, BM, [.36, .34, .30, .23, .05]); antler(-1, [TN[0], TN[1], TN[3], ((2.55, 13.98, -.75), (2.7, 14.4, -.65), (2.72, 14.75, -.7), .25)], BM, [.36, .34, .30, .23, .05])
h.paint(lambda P: clamp((P[:, 1] - 14.75) / 1.0, 0, 1), 'antT')
for x, y, z, l, r in ((1.35, 13.6, -1.05, .8, .17), (2.05, 13.78, -.85, 1.25, .21), (2.6, 13.85, -.75, .8, .16), (3.3, 14.15, -.95, 1.35, .2), (3.75, 14.4, -1.1, .75, .15), (4.5, 14.6, -.5, .8, .14),
        (-1.6, 13.7, -.95, 1.0, .19), (-2.2, 13.8, -.8, .7, .15), (-3.55, 14.25, -1.0, 1.05, .18), (-4.05, 14.75, -1.4, .85, .15), (-4.6, 14.7, -.5, .7, .14)): h.add(cone((x, y, z), (x, y - l, z + .02), r, .02, .02), 'ice', .05)
h.add(ring((-2.85, 14.05, -.78), .34, .13, 'x'), 'orange2', .02)
ey = m.seg('Eyes', 'Head', (0, 12.65, -2.6), 160, glow='#4fe3ff', atlas=0)
for s in (-1, 1): ey.add(egg((.80 * s, 12.66, -2.80), (.23, .25, .25)), 'ice').add(cap((.76 * s, 12.66, -2.7), (.42 * s, 12.66, -2.35), .15), 'ice', .05).add(cone((.95 * s, 12.8, -2.8), (1.4 * s, 13.2, -2.45), .1, .02, .02), 'ice', .05)
rg = m.seg('AntlerRag', 'Head', (-2.85, 14.0, -.78), 300, atlas=0)
rg.add(prism([(-3.15, 14.05), (-2.55, 14.1), (-2.5, 12.9), (-2.2, 11.9), (-2.62, 12.3), (-2.85, 11.2), (-3.05, 12.2), (-3.35, 11.8), (-3.22, 13.0)], -.88, -.66, .06).displace(noise(1.2, 1, 3), .08), 'orange'); rg.paint(grad('y', 12.8, 11.3), 'orange2')
j = m.seg('Jaw', 'Head', (0, 12.05, -2.1), 700, atlas=0)
j.add(tube([(.72, 12.1, -2.0), (.62, 11.45, -2.45), (.36, 11.12, -3.9), (0, 11.12, -4.3)], [.22, .27, .23, .24]).both(), 'bone', .1).add(box((0, 11.2, -3.2), (.7, .16, 1.7), .06).rot(-10, 0, 0, (0, 11.2, -3.2)), 'gum', .08)
for i in range(4): z = -4.25 + i * .46; j.add(cone((.24 + .1 * i, 11.2 + .05 * i, z), (.26 + .1 * i, 11.2 + (.6, .36, .34, .3)[i], z - .05), .14, .03, .03).both(), 'bone2' if i else 'bone', .01)

# --- arms: skin and bone, claws as long as a man
a = m.seg('ArmR', 'Chest', (2.15, 11.05, .25), 700, atlas=1)
a.add(ball((2.2, 11.05, .25), .85), 'hide').add(tube([(2.3, 10.9, .25), (2.65, 9.6, .35), (2.95, 7.85, .5)], [.72, .56, .44]), 'hide', .2).add(cap((2.5, 10.2, -.12), (2.72, 9.1, .0), .3, .16), 'hide3', .15)
sb = union(ball((2.2, 11.05, .25), .9), cap((2.3, 10.9, .25), (2.6, 9.8, .3), .74, .58), k=.2)
furry(a, fur(scatter(sb, (2.1, 11.7, .25), (2.6, 9.9, .3), 3, 7, L=lambda u, g: 1.9 + .3 * u, W=.58, lift=.32, droop=.35, tone=lambda u, g: .95 - .35 * u, seed=31), bend=.12))
f = m.seg('ForeR', 'ArmR', (2.95, 7.8, .5), 650, atlas=1)
f.add(ball((2.95, 7.8, .5), .56), 'hide').add(tube([(2.95, 7.8, .5), (3.08, 6.7, .4), (3.3, 4.7, .05)], [.44, .5, .32]), 'hide', .1)
f.add(curve([(2.98, 7.7, .85), (3.02, 7.95, 1.35), (3.05, 8.6, 1.85)], [.3, .22, .03], 6), 'bone', .06)          # elbow spike
f.add(curve([(3.4, 7.4, .3), (3.56, 6.6, .25), (3.55, 5.9, .15)], [.05, .24, .08], 6), 'bone', .08)               # bare ulna
for y in (6.0, 5.65, 5.3): f.add(ring((3.2 + (5.6 - y) * .1, y, .22), .44, .12).rot(6, 0, 8 * (y - 5.6), (3.2, y, .2)), 'rag', .02)
hd = m.seg('HandR', 'ForeR', (3.3, 4.65, .05), 480, atlas=1)
hd.add(ball((3.3, 4.65, .05), .42), 'hide2').add(box((3.35, 3.95, .02), (1.35, 1.15, .6), .26), 'hide2', .2)
for i in range(4): hd.add(ball((2.9 + i * .33, 3.45, -.12), .25), 'hide3', .08)
hd.add(curve([(2.72, 4.1, .0), (2.25, 3.55, -.1), (2.1, 2.95, .1)], [.26, .23, .18], 6), 'hide2', .06).add(curve([(2.1, 3.0, .08), (2.0, 2.4, .25), (2.15, 1.75, .6)], [.19, .16, .02], 6), 'claw', .02)
cl = m.seg('ClawR', 'HandR', (3.38, 3.42, 0), 720, atlas=1)
for i in range(4):
    x = 2.85 + i * .36; sx = (i - 1.5) * .2; l = (.9, 1.05, 1.0, .82)[i]
    cl.add(tube([(x, 3.45, 0), (x + sx * .5, 3.45 - .85 * l, -.12), (x + sx, 3.45 - 1.6 * l, .02)], [.22, .2, .19], k=.1), 'hide2', .03)
    cl.add(curve([(x + sx * .95, 3.45 - 1.5 * l, .0), (x + sx * 1.3, 3.45 - 2.4 * l, .12), (x + sx * 1.4, 3.45 - 3.3 * l, .62)], [.24, .17, .02], 8), 'claw', .02)
cl.paint(grad('y', 1.5, .4), 'ice2', amount=.8)
for n in ('Arm', 'Fore', 'Hand', 'Claw'): m.mirror(m.segs[n + 'R'], n + 'L', dict(Arm='Chest', Fore='ArmL', Hand='ForeL', Claw='HandL')[n])
m.segs['HandL'].add(ring((-3.3, 4.75, .05), .5, .13).rot(0, 0, 10, (-3.3, 4.75, .05)), 'orange', .02)

# --- legs of a stag
l = m.seg('LegR', 'Torso', (1.0, 6.9, .5), 620, atlas=1)
l.add(ball((1.05, 6.85, .5), .8), 'hide').add(tube([(1.05, 6.8, .5), (1.3, 5.6, .0), (1.4, 4.35, -.6)], [.78, .66, .42]), 'hide', .2).add(egg((1.42, 4.5, -.85), (.42, .5, .36)), 'bone', .06)
lb = tube([(1.05, 6.8, .5), (1.3, 5.6, .0), (1.4, 4.35, -.6)], [.78, .66, .42])
furry(l, fur(scatter(lb, (1.05, 6.8, .4), (1.32, 5.5, .0), 2, 7, start=20, sweep=300, L=1.5, W=.44, lift=.2, droop=.3, tone=lambda u, g: .4 - .1 * u, seed=41)))
s_ = m.seg('ShinR', 'LegR', (1.4, 4.35, -.6), 480, atlas=1)
s_.add(ball((1.4, 4.35, -.6), .45), 'hide'); [s_.add(ring((1.45, 2.95 - .3 * i, .4 + .2 * i), .42, .11).rot(-38, 0, 7 * (i - .5), (1.45, 2.95 - .3 * i, .4 + .2 * i)), 'rag2') for i in range(2)]; s_.add(tube([(1.4, 4.35, -.6), (1.45, 3.4, .1), (1.45, 2.1, .95)], [.42, .42, .3]), 'hide', .05).add(curve([(1.4, 4.55, -1.0), (1.45, 3.7, -.62), (1.48, 2.7, .1)], [.1, .25, .08], 6), 'bone', .06)
ft = m.seg('FootR', 'ShinR', (1.45, 2.05, .95), 620, atlas=1)
ft.add(ball((1.45, 2.05, .95), .38), 'hide').add(tube([(1.45, 2.05, .95), (1.45, 1.2, .45), (1.45, .62, .02)], [.33, .3, .36]), 'hide2', .05)
fb = cap((1.45, 1.6, .7), (1.45, .75, .1), .36, .40); furry(ft, fur(scatter(fb, (1.45, 1.35, .55), (1.45, .85, .2), 2, 6, L=.75, W=.32, lift=.4, droop=.3, tone=lambda u, g: .75, seed=43)))
for s in (-1, 1): ft.add(curve([(1.45 + .2 * s, .62, .05), (1.45 + .34 * s, .3, -.35), (1.45 + .3 * s, .14, -1.05)], [.36, .33, .1], 6).meet(half((0, -1, 0), 0), .03), 'clawD', .03)
for n in ('Leg', 'Shin', 'Foot'): m.mirror(m.segs[n + 'R'], n + 'L', dict(Leg='Torso', Shin='LegL', Foot='ShinL')[n])

# --- clips --------------------------------------------------------------------------------------
LIMBS = dict(legR=('LegR', 'ShinR', 'FootR', (1.45, 2.05, .95), (.12, 0, -1)), legL=('LegL', 'ShinL', 'FootL', (-1.45, 2.05, .95), (-.12, 0, -1)),
    armR=('ArmR', 'ForeR', 'HandR', (3.3, 4.65, .05), (.6, 0, 1)), armL=('ArmL', 'ForeL', 'HandL', (-3.3, 4.65, .05), (-.6, 0, 1)))
def hoof(x, z, lift=0, rx=0, ry=0):
    """Target of the hock for a hoof at (x, lift, z), pitched rx about the hoof (negative = heel up)."""
    o = rotm((rx, ry, 0)) @ v3((0, 2.05, 1.15)); return (x + float(o[0]), lift + float(o[1]), z + float(o[2]), rx, ry, 0, 1)
def FR(z=-1.0, lift=0, rx=0, x=1.75, ry=-12): return hoof(x, z, lift, rx, ry)
def FL(z=.5, lift=0, rx=0, x=-1.85, ry=16): return hoof(x, z, lift, rx, ry)
def H(x, y, z, rx=0, ry=0, rz=0, w=1): return (x, y, z, rx, ry, rz, w)
OFF = H(0, 6, -2, w=0)
IDLE = dict(Torso=(-15, 6, 0, .1, -.95, .1), Chest=(-22, 6, 3), Head=(24, -16, 10), Jaw=(-10, 0, 0), ArmR=(38, 0, 16), ForeR=(46, 0, -6), HandR=(-28, 0, -6), ClawR=(6, 0, 0), ArmL=(16, 0, -22), ForeL=(62, 0, 8), HandL=(-30, 0, 6), ClawL=(-14, 0, 0),
    Cape=(0, 0, 0), Loin=(0, 0, 0), AntlerRag=(0, 0, 0), legR=FR(), legL=FL(), armR=OFF, armL=OFF)
mv = Mover(m, LIMBS, IDLE, lag=dict(ForeR=.05, ForeL=.05, HandR=.1, HandL=.1, ClawR=.15, ClawL=.15, Jaw=.05),
    cloth=dict(Cape=dict(tip=(0, 6.9, 1.6), stiff=45, damp=5, grav=35, rx=(-55, 5)), Loin=dict(tip=(0, 4.2, -.6), stiff=8, damp=4, grav=60, rx=(-8, 60)), AntlerRag=dict(tip=(-2.85, 11.4, -.78), stiff=4, damp=2.5, grav=60, max=80)),
    tips=dict(armR=('ClawR', [(2.45, .3, .6), (3.0, .05, .62), (3.7, .1, .62), (4.2, .5, .6), (2.8, 1.8, 0), (3.95, 1.8, 0)]), armL=('ClawL', [(-2.45, .3, .6), (-3.0, .05, .62), (-3.7, .1, .62), (-4.2, .5, .6), (-2.8, 1.8, 0), (-3.95, 1.8, 0)])))
B = lambda t, e, **k: (t, e, k)

# breathing in jerks, the head snaps from one angle to the next like an insect's
mv.clip('idle', 3.0, [B(0, 'spline', **IDLE), B(.75, 'linear', Head=(23, -15, 11)), B(.83, 'out', Head=(17, 10, -20)), B(1.0, 'linear', Head=(18, 9, -19)), B(1.06, 'out', Head=(21, 17, -27)), B(2.0, 'linear', Head=(23, 15, -25)), B(2.1, 'out', Head=(26, -6, 4)), B(3.0, 'spline', Head=IDLE['Head']),
    B(1.4, 'spline', Torso=(-13, 2, 1, -.12, -.75, .1), Chest=(-17, -2, -3), ArmR=(32, 0, 21), ArmL=(24, 0, -25), ForeR=(56, 0, -6), ForeL=(54, 0, 8)), B(.8, 'spline', ClawR=(-26, 0, 0), ClawL=(12, 0, 0)), B(1.7, 'spline', ClawR=(14, 0, 0), ClawL=(-30, 0, 0), Jaw=(-18, 0, 0)), B(3.0, 'spline', **IDLE)], loop=True)

# long loping stride, 15 studs in 1.25 s
W0 = dict(Torso=(-25, -8, -2, 0, -1.45, 0), Chest=(-20, 16, 4), Head=(38, -10, 6), ArmR=(-8, 0, 16), ForeR=(30, 0, 0), HandR=(-12, 0, 0), ArmL=(74, 0, -14), ForeL=(40, 0, 0), HandL=(-34, 0, 0), Jaw=(-12, 0, 0))
mv.clip('walk', 1.25, [B(0, 'spline', **W0), B(.24, 'spline', Torso=(-22, 0, 3, .2, -.85, 0), Chest=(-22, 2, -2), Head=(36, 0, -4)), B(.625, 'spline', Torso=(-25, 8, 2, 0, -1.45, 0), Chest=(-20, -16, -4), Head=(36, 12, -12), ArmR=(70, 0, 14), ForeR=(48, 0, 0), HandR=(-34, 0, 0), ArmL=(-12, 0, -18), ForeL=(26, 0, 0), HandL=(-12, 0, 0), Jaw=(-18, 0, 0)), B(.865, 'spline', Torso=(-22, 0, -3, -.2, -.85, 0), Chest=(-22, -2, 2), Head=(38, 0, 4)), B(1.25, 'spline', **W0),
    B(0, 'spline', legR=FR(-4.3, ry=0, x=1.2)), B(.48, 'linear', legR=FR(1.46, ry=0, x=1.2)), B(.65, 'linear', legR=FR(3.5, 0, -34, 1.2, 0)), B(.84, 'spline', legR=FR(1.4, 2.2, -62, 1.5, 0)), B(1.06, 'spline', legR=FR(-3.4, 1.6, -6, 1.4, 0)), B(1.25, 'spline', legR=FR(-4.3, ry=0, x=1.2)),
    B(0, 'linear', legL=FL(3.2, 0, -28, -1.2, 0)), B(.025, 'linear', legL=FL(3.5, 0, -34, -1.2, 0)), B(.215, 'spline', legL=FL(1.4, 2.2, -62, -1.5, 0)), B(.435, 'spline', legL=FL(-3.4, 1.6, -6, -1.4, 0)), B(.625, 'spline', legL=FL(-4.3, ry=0, x=-1.2)), B(1.105, 'linear', legL=FL(1.46, ry=0, x=-1.2)), B(1.25, 'linear', legL=FL(3.2, 0, -28, -1.2, 0))],
    loop=True, events={'step': .02, 'step2': .63})

def slashR(t0, t1, deep=1.):
    """Right claw: wind up over the shoulder until t0, rip across at t1."""
    return [B(t0, 'out', Torso=(-2, -20, 3, .2, -.7, .4), Chest=(-2, -34, 6), Head=(12, 40, 0), Jaw=(-20, 0, 0), ArmR=(150, 0, 58), ForeR=(62, 0, 0), HandR=(30, 0, 0), ClawR=(26, 0, 0), ArmL=(20, 0, -34), ForeL=(70, 0, 0)), B(t0 + .06, 'linear', Chest=(-1, -36, 6)),
        B(t1, 'in', Torso=(-26, 22, -4, -.1, -1.4, -.6), Chest=(-24, 36, -6), Head=(38, -40, 0), Jaw=(-30, 0, 0), ArmR=(62, 30, 6), ForeR=(12, 0, 0), HandR=(-8, 0, 0), ClawR=(-16, 0, 0), ArmL=(-20, 0, -38), ForeL=(40, 0, 0)), B(t1 + .11, 'out', Torso=(-29, 28, -5, -.2, -1.5, -.7), Chest=(-25, 44, -6), ArmR=(36, 44, -8), ForeR=(30, 0, 0))]
def slashL(t0, t1):
    return [B(t0, 'out', Torso=(-4, 22, -3, -.2, -.75, .2), Chest=(-2, 36, -6), Head=(12, -44, 0), ArmL=(150, 0, -58), ForeL=(62, 0, 0), HandL=(30, 0, 0), ClawL=(26, 0, 0), ArmR=(10, 0, 34), ForeR=(70, 0, 0)), B(t0 + .05, 'linear', Chest=(-1, 38, -6)),
        B(t1, 'in', Torso=(-26, -22, 4, .1, -1.4, -.8), Chest=(-24, -36, 6), Head=(38, 40, 0), Jaw=(-30, 0, 0), ArmL=(62, -30, -6), ForeL=(12, 0, 0), HandL=(-8, 0, 0), ClawL=(-16, 0, 0), ArmR=(-20, 0, 38), ForeR=(40, 0, 0)), B(t1 + .1, 'out', Torso=(-28, -27, 5, .2, -1.5, -.9), Chest=(-25, -42, 6), ArmL=(36, -44, 8), ForeL=(30, 0, 0))]
mv.clip('attack', .85, slashR(.3, .47), events={'hit': .45})
mv.clip('hit', .3, [B(.07, 'out', Torso=(0, -4, 3, 0, -.8, .4), Chest=(2, -12, 6), Head=(30, 26, 24), Jaw=(-32, 0, 0), ArmR=(24, 0, 34), ArmL=(6, 0, -40))])

GR = dict(armR=H(2.5, 3.1, -6.0, 48, 6), armL=H(-2.5, 3.1, -5.8, 48, -6))
UP = dict(Torso=(4, 0, 0, 0, -.45, .5), Chest=(16, 0, 0), Head=(12, 0, 0), Jaw=(-34, 0, 0), ArmR=(166, 0, 18), ForeR=(20, 0, 0), HandR=(24, 0, 0), ClawR=(24, 0, 0), ArmL=(158, 0, -22), ForeL=(28, 0, 0), HandL=(24, 0, 0), ClawL=(24, 0, 0), armR=H(3.4, 13, -4.5, 120, w=0), armL=H(-3.4, 13, -4.3, 120, w=0))
SM = dict(Torso=(-46, 0, 0, 0, -2.4, .3), Chest=(-26, 0, 0), Head=(56, 0, 6), Jaw=(-30, 0, 0), ClawR=(-10, 0, 0), ClawL=(-10, 0, 0), ArmR=(70, 0, 0), ArmL=(70, 0, 0), **GR)
def slam(t0, t1):
    return [B(t0 + .22, 'smooth', Torso=(-28, 0, 0, 0, -1.7, .3), Chest=(-28, 0, 0), Head=(28, 0, -8), ArmR=(-20, 0, 18), ArmL=(-26, 0, -22)), B(t1 - .34, 'smooth', **UP), B(t1 - .14, 'linear', **{**UP, 'Torso': (6, 0, 0, 0, -.35, .6), 'Chest': (20, 0, 0)}), B(t1, 'in', **SM), B(t1 + .13, 'out', Torso=(-49, 0, 0, 0, -2.65, .25)),
        B(t1 + .5, 'smooth', Torso=(-42, 0, 0, 0, -2.2, .4), Chest=(-24, 0, 0), Head=(54, 0, -14), **{k: H(v[0], v[1], v[2] + 1.7, 36, v[4]) for k, v in GR.items()})]     # claws rake back through the ice
mv.clip('slam', 2.2, slam(0, 1.12), events={'hit': 1.1})

COIL = dict(Torso=(-34, 0, 0, 0, -2.0, .5), Chest=(-42, 0, 0), Head=(4, 0, 0), Jaw=(0, 0, 0), ArmR=(66, 30, -4), ForeR=(104, 0, -10), HandR=(-30, 0, 0), ClawR=(-40, 0, 0), ArmL=(60, -30, 4), ForeL=(110, 0, 10), HandL=(-30, 0, 0), ClawL=(-40, 0, 0), armR=OFF, armL=OFF)
WIDE = dict(Torso=(6, 0, 0, 0, -.25, .2), Chest=(20, 0, 0), Head=(18, 0, -8), Jaw=(-46, 0, 0), ArmR=(28, -30, 92), ForeR=(48, 0, 0), HandR=(34, 0, 10), ClawR=(20, 0, 0), ArmL=(20, 30, -100), ForeL=(56, 0, 0), HandL=(34, 0, -10), ClawL=(20, 0, 0), armR=OFF, armL=OFF)
SH = ('Chest', 'Head', 'ArmR', 'ArmL', 'ClawR', 'ClawL')
mv.clip('roar', 2.0, [B(.42, 'smooth', **COIL), B(.52, 'linear', **COIL), B(.65, 'out', **WIDE), B(1.45, 'linear', Chest=(24, -4, 0), Head=(22, 10, 14), Jaw=(-50, 0, 0))], shake=[(.65, 1.5, 2., 10, SH)], events={'roar': .6})

# drops on all fours, antlers down, then bolts
RU = dict(Torso=(-52, 6, 0, 0, -1.9, -.6), Chest=(-20, 6, 0), Head=(34, -6, 0), Jaw=(-26, 0, 0), ArmR=(-24, 0, 26), ForeR=(12, 0, 0), HandR=(-14, 0, 0), ArmL=(-34, 0, -30), ForeL=(18, 0, 0), HandL=(-14, 0, 0))
R1, R2 = dict(legR=FR(3.6, .5, -48, 1.2, 0), legL=FL(-4.0, .3, 0, -1.2, 0)), dict(legR=FR(-4.0, .3, 0, 1.2, 0), legL=FL(3.6, .5, -48, -1.2, 0))
mv.clip('charge', 1.6, [B(.3, 'smooth', Torso=(-48, 0, 0, 0, -2.5, .8), Chest=(-30, 0, 0), Head=(52, 0, 0), Jaw=(-6, 0, 0), **GR), B(.42, 'linear', Head=(50, 0, 0)), B(.47, 'out', Head=(48, 14, 26)), B(.62, 'linear', Head=(48, 14, 26)), B(.67, 'out', Head=(48, -10, -24)), B(.92, 'smooth', Torso=(-44, 0, 0, 0, -3.0, 2.0), Chest=(-34, 0, 0), Head=(46, 0, 0), Jaw=(-20, 0, 0), **GR), B(1.0, 'linear', Torso=(-44, 0, 0, 0, -3.05, 2.1)),
    B(1.12, 'in', **RU, **R1, armR=OFF, armL=OFF), B(1.24, 'spline', Torso=(-50, 0, 0, 0, -1.3, -.6), legR=FR(-.5, 2.2, -50, 1.4, 0), legL=FL(-.6, 0, 0, -1.2, 0)), B(1.36, 'spline', Torso=(-52, -6, 0, 0, -1.9, -.6), Chest=(-20, -6, 0), **R2), B(1.48, 'spline', Torso=(-50, 0, 0, 0, -1.3, -.6), legL=FL(-.5, 2.2, -50, -1.4, 0), legR=FR(-.6, 0, 0, 1.2, 0)), B(1.6, 'spline', **RU, **R1)], end=False, lag=.5, events={'hit': 1.02})
mv.clip('rain', 2.2, [B(.5, 'smooth', **{**COIL, 'Head': (-6, 0, 10)}), B(.64, 'linear', **{**COIL, 'Head': (-6, 0, 10)}), B(.98, 'in', **{**UP, 'Torso': (6, 0, 0, 0, -.2, .3), 'Chest': (22, 0, 0), 'Head': (44, 0, 0), 'Jaw': (-46, 0, 0), 'ArmR': (160, 0, 38), 'ArmL': (152, 0, -44)}), B(1.08, 'out', ArmR=(170, 0, 48), ArmL=(162, 0, -54), Chest=(26, 0, 0)), B(1.6, 'linear', ArmR=(166, 0, 50), ArmL=(158, 0, -56), ClawR=(-10, 0, 0), ClawL=(-10, 0, 0))], shake=[(1.0, 1.7, 1.8, 10, SH)], events={'hit': 1.0})
mv.clip('summon', 2.2, [B(.45, 'smooth', **{**SM, 'Head': (20, 0, 0)}), B(.85, 'linear', Torso=(-50, 4, 0, 0, -2.7, .3), Head=(16, 0, 16)), B(1.25, 'smooth', Torso=(-14, 0, 0, 0, -.8, .3), Chest=(-6, 0, 0), Head=(14, 0, -10), Jaw=(-34, 0, 0), armR=H(4.4, 8.5, -5.2, 150, w=0), armL=H(-4.4, 8.5, -5.2, 150, w=0), ArmR=(84, 0, 34), ArmL=(78, 0, -38), ForeR=(48, 0, 0), ForeL=(54, 0, 0), HandR=(60, 0, 0), HandL=(60, 0, 0), ClawR=(-24, 0, 0), ClawL=(-24, 0, 0)), B(1.42, 'out', Chest=(8, 0, 0), Head=(20, 0, 8), ArmR=(118, 0, 40), ArmL=(110, 0, -44), ClawR=(20, 0, 0), ClawL=(20, 0, 0)), B(1.75, 'linear', ArmR=(114, 0, 42), ArmL=(106, 0, -46))], shake=[(.5, 1.0, 1.2, 9, ('Chest', 'Head')), (1.35, 1.85, 1.6, 10, SH)], events={'hit': 1.3})

# clutches its heart, folds joint by joint, the skull hits the snow last
mv.clip('death', 2.9, [B(.14, 'out', Torso=(6, 10, 4, .1, -.6, .6), Chest=(20, 14, 6), Head=(34, -20, 26), Jaw=(-46, 0, 0), ArmR=(40, 0, 76), ArmL=(30, 0, -84)), B(.6, 'smooth', Torso=(-20, -6, -5, -.2, -1.5, .4), Chest=(-34, -10, -6), Head=(10, 10, -20), Jaw=(-16, 0, 0), ArmR=(58, 34, 0), ForeR=(104, 0, -10), ClawR=(-40, 0, 0), ArmL=(36, 0, -20)), B(.9, 'linear', Torso=(-22, -6, -5, -.2, -1.6, .4), Head=(8, 14, -26)),
    B(1.25, 'in', Torso=(-22, -8, -4, 0, -3.9, .3), Chest=(-30, -8, -6), Head=(4, 10, -16), legR=hoof(1.8, 2.6, .1, -88, -10), legL=hoof(-1.9, 2.8, .1, -88, 12), ArmL=(20, 0, -24)), B(1.36, 'out', Torso=(-24, -8, -4, 0, -4.1, .3)), B(1.7, 'smooth', Torso=(-20, -10, -8, 0, -4.0, .3), Chest=(-16, -10, -8), Head=(30, 0, -30), Jaw=(-40, 0, 0)),
    B(2.05, 'in', Torso=(-80, -10, -4, .2, -5.55, -1.2), Chest=(-8, -6, -2), Head=(42, 20, 10), Jaw=(-20, 0, 0), ArmR=(150, 0, 34), ForeR=(20, 0, 0), HandR=(16, 0, 0), ClawR=(0, 0, 0), ArmL=(60, 0, -60), ForeL=(20, 0, 0), HandL=(16, 0, 0), legR=hoof(1.8, 4.2, .1, -92, -10), legL=hoof(-1.9, 4.4, .1, -92, 12)), B(2.15, 'out', Torso=(-76, -10, -4, .2, -5.25, -1.2), Head=(50, 20, 4)), B(2.27, 'in', Torso=(-80, -10, -4, .2, -5.55, -1.2), Head=(36, 26, 14)),
    B(2.45, 'linear', Torso=(-80, -10, -4, .2, -5.55, -1.2), legR=hoof(1.8, 4.2, .1, -92, -10), legL=hoof(-1.9, 4.4, .1, -92, 12)), B(2.9, 'in', Torso=(-80, -10, -4, .2, -12.5, -1.2), legR=hoof(1.8, 4.2, -6.9, -92, -10), legL=hoof(-1.9, 4.4, -6.9, -92, 12))], end=False, lag=.6, floor=2.5, events={'fall': 2.03})
def up(d, dy): return {k: (v[0], v[1] + dy) + tuple(v[2:]) if k[:3] in ('leg', 'arm') and len(v) == 7 else v[:3] + (v[3], v[4] + dy, v[5]) if k == 'Torso' else v for k, v in d.items()}
mv.clip('spawn', .9, [B(0, 'linear', **up({**UP, 'legR': FR(), 'legL': FL(), 'Head': (0, 0, 0)}, -17)), B(.4, 'out', **up({**UP, 'legR': FR(-1, 0, -30), 'legL': FL(.5, 0, -30), 'ArmR': (140, 0, 46), 'ArmL': (134, 0, -50)}, .9)), B(.58, 'in', Torso=(-34, 0, 0, 0, -2.2, .3), Chest=(-30, 0, 0), Head=(44, 0, 0), ArmR=(50, 0, 40), ArmL=(44, 0, -44), legR=FR(), legL=FL()), B(.66, 'out', Torso=(-35, 0, 0, 0, -2.4, .3))], floor=-1., events={'burst': .15, 'land': .57})

# the entrance: a heap with its back turned; the head turns all the way round; it unfolds, screams, slashes
K180 = lambda f, x, z, ry=180, lift=0, rx=0: hoof(x, z, lift, rx, ry)
BACK = dict(Torso=(-52, 180, 0, 0, -3.7, -.6), Chest=(-46, 0, 0), look=(-50, 180, 0, 1), Jaw=(0, 0, 0), legR=K180(0, -1.7, -.6, 192), legL=K180(0, 1.8, .2, 166), armR=H(-2.7, 3.0, 3.4, 40, 172), armL=H(2.6, 3.0, 3.7, 40, 188), ClawR=(-10, 0, 0), ClawL=(-10, 0, 0))
mv.clip('intro', 7.0, [B(0, 'linear', **BACK), B(.8, 'linear', **BACK), B(.95, 'out', look=(-34, 160, 8, 1)), B(1.12, 'linear', look=(-34, 158, 8, 1)), B(1.2, 'out', look=(-16, 96, 30, 1)), B(1.42, 'linear', look=(-15, 92, 32, 1)), B(1.5, 'out', look=(-4, 22, 52, 1), Jaw=(-14, 0, 0)), B(1.72, 'linear', look=(-4, 18, 56, 1)), B(1.8, 'out', look=(-10, 4, 34, 1)),
    B(1.1, 'linear', Torso=(-52, 180, 0, 0, -3.7, -.6), Chest=(-46, 0, 0)), B(1.5, 'smooth', Torso=(-40, 180, 0, 0, -3.3, -.6), Chest=(-14, 0, 0)), B(1.75, 'smooth', Torso=(-42, 180, 0, 0, -3.25, -.6), Chest=(-18, 0, 0)), B(1.84, 'linear', legL=K180(0, 1.8, .2, 166), armR=BACK['armR']), B(1.99, 'linear', legL=K180(0, .6, -1.6, 90, 1.3, -30), legR=K180(0, -1.7, -.6, 192)), B(2.0, 'smooth', Torso=(-44, 118, 0, 0, -3.0, -.2), Chest=(-46, 0, 0), look=(-14, 2, 28, 1), armL=H(4.6, 5.5, 1.0, 60, 110)), B(2.14, 'linear', legL=K180(0, -1.85, .5, 16), armR=H(-2.0, 5.0, 4.2, 60, 100, 0, .6)), B(2.29, 'linear', legR=K180(0, .3, .6, 90, 1.3, -30)), B(2.4, 'smooth', Torso=(-34, 28, 0, 0, -2.0, .1), Chest=(-46, 4, 0), armL=H(0, 6, -2, 0, 0, 0, 0)), B(2.44, 'linear', legR=FR(), armR=H(0, 6, -2, 0, 0, 0, 0)), B(2.62, 'smooth', Torso=(-26, 0, 0, 0, -1.5, .3), Chest=(-46, 0, 0), look=(-22, 0, 16, 1), ArmR=(44, 0, 22), ArmL=(30, 0, -26)),
    B(2.92, 'out', **COIL, look=(-34, 0, 0, 1)), B(3.2, 'linear', **COIL, look=(-34, 0, 0, 1)), B(3.34, 'out', **{**WIDE, 'Torso': (4, 0, 0, 0, .05, .1)}, look=(34, 0, -8, 1)), B(3.7, 'linear', look=(38, 6, 12, 1)), B(4.1, 'linear', **{**WIDE, 'Chest': (24, 0, 0)}, look=(34, -6, -12, 1)), B(4.35, 'smooth', look=(6, 0, 0, 0))] + slashR(4.42, 4.62) + slashL(4.88, 5.06) +
    [B(5.34, 'smooth', **UP), B(5.44, 'linear', **{**UP, 'Chest': (20, 0, 0)}), B(5.56, 'in', **{**SM, 'Head': (60, 0, 0)}), B(5.68, 'out', Torso=(-49, 0, 0, 0, -2.65, .25)), B(5.95, 'smooth', **{k: H(v[0], v[1], v[2] + 1.6, 40, v[4]) for k, v in GR.items()}), B(6.4, 'smooth', Torso=(-20, 10, 0, .1, -1.1, 0), Chest=(-24, 10, 3), Head=(32, -22, 0), Jaw=(-24, 0, 0), ArmR=(48, 0, 30), ArmL=(28, 0, -36), ForeR=(50, 0, -6), ForeL=(66, 0, 8), HandR=(-10, 0, 0), HandL=(-10, 0, 0), ClawR=(16, 0, 0), ClawL=(16, 0, 0), armR=OFF, armL=OFF), B(6.62, 'linear', Head=(32, -22, 0)), B(6.68, 'out', Head=(26, -14, 24))],
    shake=[(3.3, 4.2, 2.2, 10, SH)], events={'step': 2.14, 'step2': 2.44, 'burst': 3.2, 'roar': 3.35, 'whoosh': 4.55, 'whoosh2': 5.0, 'signature': 5.55})

if __name__ == '__main__': main(m); audit(m); floaters(m)
