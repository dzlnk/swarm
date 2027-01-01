"""The Reaper: floating lord of ash, boss of wave 50 in the volcano fortress."""
from volcano_help import *
from sdf import _len
from scipy.spatial.transform import Rotation, Slerp

m = Monster('Reaper', 18, dict(cloth='#43285f', cloth2='#241436', lining='#7d35ad', deep='#120a1a', bone='#eadcb8', bone2='#b99f78', ember='#ff6a1a', hot='#ffc04a', red='#8f1f2a', red2='#5c1420',
    gold='#d9963a', steel='#8b8a9e', steel2='#545267', wood='#3d2a33', gem='#b04cff'))
EYE, SOUL, EDGE = '#ff9a26', '#b455ff', '#ff7a1e'

# --- cloth ---------------------------------------------------------------------------------------------
def sheet_(prof, a0, a1, hem, jag, folds=9, amp=.16, th=.13, seed=0, cz=0., top=None, solid=False):
    """Part of a hanging cone of cloth. prof = [(y, radius)] top to bottom, angles from the front (-Z), + = right."""
    ys = np.array([p[0] for p in prof][::-1], float); rs = np.array([p[1] for p in prof][::-1], float); mid, hw = math.radians((a0 + a1) / 2), math.radians((a1 - a0) / 2); top = prof[0][0] if top is None else top; r_ = np.random.RandomState(seed); ph = r_.uniform(0, 6, 4)
    def co(P):
        x, z = P[:, 0], P[:, 2] - cz; a = (np.arctan2(x, -z) - mid + np.pi) % (2 * np.pi) - np.pi; r = np.hypot(x, z); k = clamp((top - P[:, 1]) / 3.5, 0, 1)
        R = np.interp(P[:, 1], ys, rs) + amp * k * (np.cos(a * folds + ph[0]) + .4 * np.cos(a * folds * 1.7 + ph[1])); return a, r, R
    tri = lambda v: np.abs((v / np.pi) % 2 - 1)
    def low(a): return hem + jag * (.62 * tri(a * 5.2 + ph[2]) ** 1.5 + .38 * tri(a * 11.3 + ph[3]))
    def f(P):
        a, r, R = co(P); d = (r - R) * .8 if solid else np.abs(r - R) * .8 - th; d = smax(d, (np.abs(a) - hw) * np.maximum(r, .5) * .85, .06) if hw < 3.1 else d
        d = smax(d, P[:, 1] - top, .1); return smax(d, (low(a) - P[:, 1]) * .38, .04).astype(F)
    M = max(rs) + amp * 1.5 + th; s = Shape(f, (-M, hem - .1, cz - M), (M, top + .1, cz + M)); s.co, s.low = co, low; return s
def dress(seg, sh, inv=lambda P: P, lining=True):
    """Folds, lining and a smouldering hem painted on a sheet; inv maps segment points back to the sheet."""
    ok = only(seg, ('cloth', 'cloth2'))
    def fold(P): a, r, R = sh.co(inv(P)); y = inv(P)[:, 1]; k = np.interp(y, [2, 13], [1, .3]); return clamp(noise(.55, 2, 3)(P) * .7 + .25 * k + clamp((4.5 - y) / 4, 0, 1) * .5, 0, 1) * ok(P)
    seg.paint(fold, 'cloth2', amount=.9)
    if lining: seg.paint(lambda P: clamp((lambda c: (c[2] - c[1]) * 14)(sh.co(inv(P))), 0, 1) * ok(P), 'lining', amount=.85)
    def hemd(P): Q = inv(P); a, r, R = sh.co(Q); return Q[:, 1] - sh.low(a) + 9 * (np.abs(r - R) > .45)
    seg.paint(lambda P: clamp(1.5 - np.abs(hemd(P)) / .55, 0, 1) * ok(P), 'red2'); seg.paint(lambda P: clamp(1.4 - np.abs(hemd(P)) / .22, 0, 1) * ok(P), 'ember')

# --- torso: open ribcage over a burning soul, layered mantle, inner robe
t = m.seg('Torso', None, (0, 8.6, 0), 3300)
robe = sheet_([(9.2, 1.35), (8, 1.6), (4.5, 2.05), (0, 2.5)], -180, 180, .9, 2.4, 11, .17, seed=4, cz=.25, solid=True)
t.add(robe, 'cloth')
t.add(tube([(0, 8.8, .5), (0, 10.4, 1.0), (0, 12.2, .95), (0, 13.6, .3)], [.42, .42, .42, .4]), 'bone2', .1)
for i in range(6): t.add(shard((0, 9.2 + i * .68, 1.15), (0, 9.1 + i * .68, 1.75), .28, i), 'bone2', .03)
for i in range(5):                                                                         # ribs, one broken
    y = 12.75 - i * .68; w = (1.75, 1.95, 1.95, 1.8, 1.5)[i]
    for sx in (-1, 1):
        pts = [(0, y + .1, .95), (sx * w * .85, y + .12, .7), (sx * w, y - .2, -.35), (sx * w * .62, y - .5, -1.25), (sx * .22, y - .55, -1.5)]; rr = [.2, .25, .25, .22, .17]
        if sx > 0 and i == 2: pts, rr = pts[:4], [.2, .25, .23, .05]
        t.add(curve(pts, rr, 9), 'bone', .05)
t.add(tube([(0, 12.6, -1.5), (0, 11.4, -1.68), (0, 10.0, -1.45)], [.26, .24, .12]), 'bone', .08)
back = sheet_([(13.4, 1.9), (11, 2.25), (8.4, 2.1)], 82, 278, 8.3, .1, 8, .06, .16, 2, cz=.1); t.add(back, 'cloth2', .05)          # cloth behind the ribs
for sx in (-1, 1): t.add(curve([(sx * .15, 13.1, -1.25), (sx * 1.3, 13.5, -1.15), (sx * 2.7, 13.3, -.3)], [.2, .23, .28], 6), 'bone', .08)
mant = sheet_([(14.4, 1.35), (13.7, 2.35), (12.9, 3.35), (11.9, 3.75)], 42, 318, 11.6, 1.5, 11, .13, .16, 6, cz=.1); t.add(mant, 'cloth', .05)
t.add(ring((0, 14.25, .1), 1.5, .32, squash=.9), 'cloth2', .15)
t.add(ring((0, 9.0, .25), 1.45, .28, squash=1.2), 'red2', .02)
for j in range(9): a = math.radians(j * 40 + 20); t.add(ball((math.sin(a) * 1.72, 9.0, .25 - math.cos(a) * 1.72), .17), 'gold', .01)
t.add(egg((0, 9.05, -1.42), (.5, .5, .3)), 'gold', .02).add(egg((0, 9.02, -1.62), (.36, .34, .24)), 'bone', .02).cut(ball((.13, 9.06, -1.86), .1).both(), 'deep')
ban = prism([(-.75, 8.9), (.75, 8.9), (.85, 5.0), (.45, 4.2), (.2, 4.9), (-.15, 3.7), (-.45, 4.6), (-.8, 4.1)], -.09, .09, .04).rot(5.5, 0, 0, (0, 8.9, 0)).move(0, 0, -1.55); t.add(ban, 'red', .02)
bf = lambda P: only(t, ('red',))(P)
rune = union(cap((0, 7.9, -1.7), (0, 5.9, -1.9), .08), cap((-.35, 7.3, -1.7), (.35, 6.9, -1.7), .08), cap((-.35, 6.4, -1.8), (.35, 6.8, -1.8), .08)).grow(.02)
t.paint(lambda P: clamp(.5 - Shape(lambda Q: rune.f(np.stack([Q[:, 0], Q[:, 1], np.interp(Q[:, 1], [5.9, 7.9], [-1.9, -1.7])], 1).astype(F)), rune.lo, rune.hi)(P) / .04, 0, 1) * bf(P) * (P[:, 2] < -1.2), 'hot')
t.paint(lambda P: clamp((np.abs(P[:, 0]) - .58) * 14, 0, 1) * bf(P), 'gold', amount=.9)
# shoulders: a horned beast skull on the right, a fan of bone spikes on the left
sk = v3((3.35, 13.75, -.25)); S = lambda sh: sh.rot(8, -28, -14).move(*sk)
t.add(S(egg((0, 0, 0), (1.15, .95, 1.25))), 'bone', .05).add(S(box((0, -.3, -1.25), (1.05, .75, 1.2), .3)), 'bone', .3).add(S(cap((-.6, .45, -.75), (.6, .45, -.75), .24)), 'bone', .12)
for sx in (-1, 1):
    t.cut(S(egg((sx * .5, .1, -1.0), (.3, .26, .4))), 'deep', .04); t.cut(S(egg((sx * .17, -.2, -1.85), (.1, .17, .2))), 'deep', .02)
    t.add(S(curve([(sx * .75, .5, .0), (sx * 1.5, 1.05, .15), (sx * 1.6, 1.9, -.2), (sx * 1.2, 2.5, -.7)], [.34, .3, .2, .05], 9)), 'bone2', .04)
    for z in (-1.7, -1.4, -1.1): t.add(S(cone((sx * .4, -.6, z), (sx * .42, -.95, z), .13, .03)), 'bone', .01)
t.add(rock((-3.2, 13.45, -.1), (1.9, 1.35, 2.2), 5), 'steel2', .03).add(ring((-3.2, 13.1, -.1), 1.12, .16, squash=1.3).rot(0, 0, 12, (-3.2, 13.1, -.1)), 'gold', .02)
for j, (dx, dz, L) in enumerate(((-.9, -.9, 1.5), (-1.0, .0, 2.0), (-.65, .95, 1.6), (-.2, .3, 2.3))): t.add(shard((-3.3 + dx * .35, 13.6, -.1 + dz * .5), (-3.3 + dx * 1.25, 13.7 + L, -.1 + dz * 1.0), .36, j + 3), 'bone', .03)
dress(t, robe, lining=False)
dress(t, mant, lining=False)

# --- head: skull deep in a heavy hood
HP = (0, 13.9, -.1); h = m.seg('Head', 'Torso', HP, 2900, res=.055)
h.add(egg((0, 15.35, -.15), (1.95, 2.05, 1.95)), 'cloth').add(curve([(0, 16.6, .1), (0, 17.35, .75), (0, 17.6, 1.75), (0, 17.15, 2.7)], [1.35, .85, .42, .08], 8), 'cloth', .6)
h.add(curve([(0, 17.35, -1.1), (0, 17.3, -1.9), (0, 16.95, -2.5)], [.55, .42, .14], 6), 'cloth', .5)                      # beak of the hood
h.add(curve([(1.25, 16.6, -1.35), (1.72, 15.4, -1.75), (1.45, 14.1, -1.6), (.9, 13.5, -1.2)], [.35, .32, .32, .3], 8).both(), 'cloth', .25)
h.add(egg((0, 13.8, .1), (1.75, .75, 1.5)), 'cloth', .4)
h.cut(egg((0, 15.2, -1.45), (1.42, 1.85, 1.9)), 'deep', .12)
hf = only(h, ('cloth',))
h.paint(lambda P: clamp(noise(.7, 2, 5)(P) * .8 + .25, 0, 1) * hf(P), 'cloth2', amount=.8)
rim = lambda P: _len((P - v3((0, 15.2, -1.45))) / v3((1.42, 1.85, 1.9)))
h.paint(lambda P: clamp((1.17 - rim(P)) * 14, 0, 1) * clamp((rim(P) - .985) * 40, 0, 1) * (P[:, 2] < -.9) * hf(P), 'gold')
h.add(egg((0, 15.75, -1.05), (1.12, 1.0, 1.1)), 'bone', .02); h.add(box((0, 14.95, -1.55), (1.25, .85, 1.0), .28), 'bone', .28)
h.add(egg((.78, 15.12, -1.6), (.34, .24, .42)).both(), 'bone', .12); h.add(cap((.14, 15.75, -2.02), (.82, 16.12, -1.72), .2, .17).both(), 'bone', .1)
h.cut(egg((.47, 15.5, -1.98), (.37, .33, .42)).rot(0, 0, 18, (.47, 15.5, -2)).both(), 'deep', .06)
h.cut(prism([(-.2, 14.95), (.2, 14.95), (0, 15.36)], -2.6, -1.7, .03), 'deep', .03)
h.add(egg((0, 14.45, -1.0), (.62, .55, .7)), 'deep', .02)
for i in range(6): x = -.5 + i * .2; h.add(box((x, 14.48, -2.0 + abs(x) * .45), (.165, .5 + (.2 if i in (1, 4) else 0), .24), .06), 'bone', .0)
h.cut(curve([(-.2, 16.75, -1.6), (-.45, 16.35, -2.0), (-.32, 16.05, -2.1)], .035, 6), 'deep', .02)
h.paint(lambda P: clamp(noise(1.6, 2, 7)(P), 0, 1) * only(h, ('bone',))(P), 'bone2', amount=.6)
j = m.seg('Jaw', 'Head', (0, 14.75, -1.05), 560, res=.05)
j.add(curve([(.72, 14.85, -1.05), (.68, 14.3, -1.25), (.42, 13.95, -1.75)], [.2, .22, .22], 6).both(), 'bone').add(cap((-.42, 13.95, -1.78), (.42, 13.95, -1.78), .25), 'bone', .15).add(egg((0, 13.8, -1.95), (.3, .25, .2)), 'bone', .1)
for i in range(5): x = -.4 + i * .2; j.add(box((x, 14.24, -1.94 + abs(x) * .4), (.16, .42, .2), .05), 'bone', .0)
j.paint(lambda P: clamp(noise(1.6, 2, 9)(P), 0, 1), 'bone2', amount=.5)
e = m.seg('Eyes', 'Head', (0, 15.5, -1.8), 200, res=.03, glow=EYE)
for sx in (-1, 1): e.add(egg((sx * .46, 15.48, -1.86), (.23, .16, .16)).rot(0, 0, sx * 22, (sx * .46, 15.48, -1.86)), 'hot').add(flame((sx * .55, 15.55, -1.9), (sx * .75, .75, .15), .55, .1, .25), 'hot', .05)
so = m.seg('Soul', 'Torso', (0, 11.2, -.25), 420, res=.05, glow=SOUL)
so.add(ball((0, 10.9, -.25), .72), 'gem')
for a, L, w in ((0, 1.9, .5), (75, 1.3, .36), (150, 1.55, .36), (225, 1.2, .36), (300, 1.4, .36)): x, z = math.sin(math.radians(a)), math.cos(math.radians(a)); so.add(flame((x * .35, 11.1, -.25 + z * .3), (x * .35, 1, z * .3), L, w, .1, up=(-x, .2, -z)), 'gem', .15)

# --- arms: torn sleeves, bare bone, long claws closed around a grip (axis along Z in the rest pose)
AH, AK, AW, AG = (3.0, 12.9, 0), (3.5, 9.95, .55), (3.65, 7.05, -.25), (3.7, 6.05, -.45)
a = m.seg('ArmR', 'Torso', AH, 620, atlas=1)
a.add(ball(AH, .95), 'cloth').add(cone((3.05, 12.7, .05), (3.52, 9.6, .5), .9, 1.05, .2), 'cloth', .2).cut(cone((3.45, 10.0, .45), (3.55, 9.2, .55), .55, .92, .05), 'deep', .05).add(cap((3.3, 11, .3), AK, .3, .34), 'bone', .02).add(ball(AK, .42), 'bone', .1)
f = m.seg('ForeR', 'ArmR', AK, 640, atlas=1)
f.add(ball(AK, .4), 'bone').add(cap((3.42, 9.8, .5), (3.52, 7.2, -.1), .2, .19), 'bone', .1).add(cap((3.7, 9.8, .6), (3.82, 7.2, -.3), .16, .17), 'bone', .1).add(egg(AW, (.34, .3, .34)), 'bone', .12)
f.add(cyl((3.6, 8.75, .3), (3.64, 7.55, -.02), .52, .08), 'steel2', .02).add(ring((3.6, 8.75, .3), .52, .1).rot(-15, 0, 0, (3.6, 8.75, .3)), 'gold', .01).add(ring((3.64, 7.55, -.02), .52, .1).rot(-15, 0, 0, (3.64, 7.55, -.02)), 'gold', .01)
for q in (8.5, 8.0): f.add(shard((3.95, q, .1), (4.65, q + .45, .15), .22, int(q * 2)), 'steel2', .02)
hd = m.seg('HandR', 'ForeR', AW, 760, atlas=1)
hd.add(egg((3.78, 6.6, -.35), (.34, .5, .56)), 'bone').add(ball(AW, .32), 'bone', .1)
for i, dz in enumerate((-.52, -.17, .18, .52)):
    c = v3(AG) + v3((0, 0, dz)); L = (1, 1.08, 1.0, .85)[i]; P_ = [c + v3((.52 * math.cos(q) + .02, .52 * math.sin(q) * L, dz * .1)) for q in np.radians((70, 5, -60, -125))]
    hd.add(curve([tuple(x) for x in P_], [.17, .165, .14, .12], 6), 'bone', .03); hd.add(cone(tuple(P_[-1]), tuple(P_[-1] + v3((-.38, .22, 0))), .13, .02), 'bone2', .02)
    for q in (0, 1, 2): hd.add(ball(tuple(P_[q]), .185), 'bone', .03)
hd.add(curve([(3.6, 6.65, -.75), (3.2, 6.35, -.95), (3.22, 5.95, -.8)], [.17, .15, .1], 5), 'bone', .04)
for s in (a, f, hd): tint(s, ('bone',), lambda P: noise(1.3, 2, 4)(P) * .8, 'bone2', .7)
tint(a, ('cloth',), lambda P: noise(.8, 2, 4)(P) * .7 + clamp((10.6 - P[:, 1]) * .6, 0, .6), 'cloth2', .9); tint(a, ('cloth',), lambda P: clamp((9.8 - P[:, 1]) * 6, 0, 1), 'ember')
m.mirror(a, 'ArmL'); m.mirror(f, 'ForeL', 'ArmL'); m.mirror(hd, 'HandL', 'ForeL')

# --- scythe: pivot = right-hand grip; shaft along Y, blade towards -Z
SP = (5.6, 8.0, -1.5); sx, _, sz = SP; s = m.seg('Scythe', 'Torso', SP, 2100, atlas=1); Z = lambda z: z + sz
s.add(curve([(sx, .9, sz), (sx + .05, 4, sz + .1), (sx, 8, sz), (sx, 12, sz - .08), (sx, 16.2, sz)], [.2, .22, .22, .24, .27], 12), 'wood')
s.add(cone((sx, 1.3, sz), (sx, .1, sz), .3, .03), 'steel', .02).add(ring((sx, 1.35, sz), .26, .1), 'gold', .01)
for y in (3.7, 4.0, 4.3, 4.6, 7.4, 7.7, 8.0, 8.3, 8.6): s.add(ring((sx, y, sz), .19, .11, squash=1.3).rot(9 * (-1) ** int(y * 3), 0, 6, (sx, y, sz)), 'red', .02)
for i in range(6): y = 10.2 + i * .78; s.add(rock((sx, y, sz + .05), (.72, .55, .8), i, 9), 'bone', .03).add(shard((sx, y, sz + .3), (sx, y + .15, sz + .95), .2, i), 'bone', .02)
OUTER = [(.75, 15.2), (.95, 16.7), (.2, 17.7), (-1.6, 18.15), (-3.6, 17.85), (-5.5, 16.6), (-7.0, 14.6), (-7.9, 11.7)]; INNER = [(-7.9, 11.7), (-6.6, 13.55), (-5.1, 14.9), (-3.4, 15.6), (-1.7, 15.65), (-.5, 15.1)]
bl = prism([(Z(z), y) for z, y in OUTER + INNER[1:]], sx - .24, sx + .24, .05, 'zy')
dI = Shape(lambda P: Shape(prism([(Z(z), y) for z, y in OUTER + INNER[1:]], -9e3, 9e3, 0., 'zy').f, bl.lo, bl.hi)(P), bl.lo, bl.hi)
s.add(Shape(lambda P: np.maximum(bl.f(P), (np.abs(P[:, 0] - sx) + dI.f(P) * .42 - .05) * .9), bl.lo, bl.hi), 'steel', .02)
for z, y, a_ in ((-1.4, 18.0, 25), (-3.3, 17.8, 5), (-5.1, 16.8, -20)): s.add(shard((sx, y - .4, Z(z)), (sx, y + .55, Z(z) + .75), .34, int(y * 9)), 'steel2', .02)
s.add(rock((sx, 16.35, sz + .1), (1.15, 1.5, 1.4), 12), 'steel2', .04); s.add(egg((sx, 16.35, Z(-.55)), (.62, .72, .5)), 'bone', .03)
for q in (-1, 1): s.cut(egg((sx + q * .27, 16.45, Z(-1.0)), (.17, .19, .2)), 'deep', .02); s.add(ball((sx + q * .56, 15.75, sz + .1), .24), 'gem', .01)
s.paint(lambda P: clamp(1 - (-dI.f(P) - .1) / .5, 0, 1) * only(s, ('steel',))(P) * (P[:, 1] > 11), 'red2', amount=.55); tint(s, ('steel',), lambda P: noise(1.2, 2, 3)(P) * .7, 'steel2', .8)
g = m.seg('Edge', 'Scythe', SP, 560, res=.045, glow=EDGE)
g.add(curve([(sx, y, Z(z)) for z, y in INNER[::-1]], [.1, .16, .18, .18, .16, .04], 14), 'hot')
for z, y in ((-2.0, 16.8), (-3.3, 16.75), (-4.5, 16.15), (-5.6, 15.15)):
    for q in (-1, 1): g.add(shard((sx + q * .1, y - .28, Z(z)), (sx + q * .22, y + .4, Z(z) + .1), .2, 3, 4), 'hot').add(box((sx + q * .22, y - .1, Z(z)), (.16, .14, .5), .03), 'hot')

# --- cloak panels
PAN = {}
def panel(name, a0, a1, prof, hem, jag, piv, tris, folds=10, seed=0, open_=0., cz=.1, amp=.17):
    sh = sheet_(prof, a0, a1, hem, jag, folds, amp, .12, seed, cz); s = m.seg(name, 'Torso', piv, tris, atlas=1); R = rotm((0, open_, 0)); c = v3(piv); s.add(sh.rot(0, open_, 0, piv) if open_ else sh, 'cloth')
    dress(s, sh, (lambda P: (P - c) @ R + c) if open_ else (lambda P: P)); mid = math.radians((a0 + a1) / 2); PAN[name] = dict(a=mid, open=open_, piv=np.array(piv, float), L=piv[1] - hem, seed=seed); return s
LONG = [(13.2, 2.45), (11, 2.85), (7, 3.3), (0, 4.3)]
panel('BackM', 148, 212, LONG, .5, 3.0, (0, 12.8, 2.5), 800, 9, 1); panel('BackR', 100, 152, [(y, r - .14) for y, r in LONG], .9, 2.6, (2.1, 12.8, 1.5), 740, 9, 2); panel('BackL', -152, -100, [(y, r - .14) for y, r in LONG], 1.3, 3.2, (-2.1, 12.8, 1.5), 740, 9, 3)
SIDE = [(9.0, 1.9), (6, 2.7), (0, 3.7)]
panel('SideR', 52, 106, SIDE, 1.5, 2.4, (1.75, 8.8, 0), 560, 9, 4); panel('SideL', -106, -52, SIDE, 1.0, 2.2, (-1.75, 8.8, 0), 560, 9, 5)
FR_ = [(9.5, 2.75), (6, 3.2), (0, 4.0)]; hx, hz = 2.75 * math.sin(math.radians(66)), .1 - 2.75 * math.cos(math.radians(66))
panel('FrontR', -2, 66, FR_, 1.2, 3.0, (hx, 9.3, hz), 820, 9, 6, -104); panel('FrontL', -66, 6, [(y, r + .2) for y, r in FR_], 1.6, 2.6, (-hx, 9.3, hz), 820, 9, 7, 104)
boost(m)

# --- clips: arms hold the scythe by IK, the cloak is a spring simulation on top of authored shapes -------------------
ARM = {q: Limb('Arm' + n, 'Fore' + n, *[(x[0] * q, x[1], x[2]) for x in (AH, AK, AW)]) for q, n in ((1, 'R'), (-1, 'L'))}
def unit(v): v = np.asarray(v, float); return v / np.linalg.norm(v)
def frame(u, b):
    """Rotation with rest +Y -> u (towards the blade) and rest -Z -> b."""
    u = unit(u); b = np.asarray(b, float); z = -unit(b - u * (b @ u)); return np.stack([np.cross(u, z), u, z], 1)
def euler(R, prev=None):
    x = math.asin(max(-1, min(1, -R[1, 2]))); y = math.atan2(R[0, 2], R[2, 2]); z = math.atan2(R[1, 0], R[1, 1]); c = [np.degrees((x, y, z)), np.degrees((math.pi - x, y + math.pi, z + math.pi))]
    if prev is None: return (c[0] + 180) % 360 - 180
    c = [q + 360 * np.round((prev - q) / 360) for q in c]; return min(c, key=lambda q: np.abs(q - prev).sum())
def chan(ks, t, dur, loop): return sample([(a, e, np.array(v, float)) for a, e, v in ks], t, dur, loop)
def scy(ks, t):
    if t <= ks[0][0]: return np.array(ks[0][2], float), frame(*ks[0][3:5])
    if t >= ks[-1][0]: return np.array(ks[-1][2], float), frame(*ks[-1][3:5])
    i = next(i for i in range(len(ks) - 1) if t < ks[i + 1][0]); A, B = ks[i], ks[i + 1]; x = EASES[B[1]]((t - A[0]) / (B[0] - A[0])); R0, R1 = frame(*A[3:5]), frame(*B[3:5])
    v = Rotation.from_matrix(R0.T @ R1).as_rotvec(); return np.array(A[2], float) * (1 - x) + np.array(B[2], float) * x, R0 @ Rotation.from_rotvec(v * x).as_matrix()
LH0 = (0, -5.0, 8.6, -2.7, 35, 10, -20); RH0 = (1, 5, 8.6, -2, 0, 0, 0); CL0 = (1, 9, 0, 1)
def clip(name, dur, keys, sc, lh=None, rh=None, cloth=None, loop=False, events=None, fps=30, tol=.6, grip=-3.7):
    """sc: [(t, ease, grip position, shaft direction, blade direction)] in torso space. lh/rh: [(t, ease, (on the shaft 0..1, x, y, z, hand rx, ry, rz))].
    cloth: [(t, ease, (open 0..1, flare degrees, trail degrees, flutter))]."""
    m.clip(name, dur, keys, loop, events); tr = m.tracks(name)['Torso']; lh = lh or [(0, 'linear', LH0)]; rh = rh or [(0, 'linear', RH0)]; cloth = cloth or [(0, 'linear', CL0)]
    ts = [round(i / fps, 4) for i in range(int(dur * fps + 1e-6) + 1)]; ts += [dur] if ts[-1] < dur - 1e-4 else []; ts = sorted(set(ts) | {round(k[0], 4) for k in sc})
    rec = {}; prev = {}; worst = (0, 0, '')
    def put(seg, t, R, p=(0, 0, 0)): rec.setdefault(seg, []).append((R, p))
    for t in ts:
        p, SR = scy(sc, t); put('Scythe', t, SR, p - np.array(SP))
        for q, n, ks, along in ((1, 'R', rh, 0.), (-1, 'L', lh, grip)):
            c = chan(ks, t, dur, loop); w = c[0]; L = ARM[q]; gr = np.array((AG[0] * q, AG[1], AG[2])) - L.a; wr = p + SR @ np.array((0, along, 0)); up, lo = (0, 0, 0), (0, 0, 0)
            tgt = c[1:4].copy()
            for it in range(6):
                u, l, err = L.solve(tgt); Ru = rotm(u).astype(float); Rf = Ru @ rotm(l).astype(float); free = Rf @ rotm((c[4], c[5], c[6])).astype(float)
                el = L.h + Ru @ (L.k - L.h); d = SR[:, 1]; y = -(wr - el); y = y - d * (y @ d)
                H = np.stack([np.cross(unit(y), -d), unit(y), -d], 1) if np.linalg.norm(y) > 1e-3 else free
                Hm = Rotation.from_matrix(np.stack([free, H])); H = Slerp([0, 1], Hm)(max(0, min(1, w))).as_matrix(); tgt = c[1:4] * (1 - w) + (wr - H @ gr) * w
            u, l, err = L.solve(tgt); Rf = rotm(u).astype(float) @ rotm(l).astype(float)
            if err * w > worst[0]: worst = (err * w, t, n)
            put(L.up, t, rotm(u).astype(float)); put(L.lo, t, rotm(l).astype(float)); put('Hand' + n, t, Rf.T @ H)
    for seg, V in rec.items():                                                              # unwrap from the end that must match the idle pose
        out, e = [], None; back = name in ('intro', 'spawn')
        for R, p in (V[::-1] if back else V): e = euler(R, e); out.append(np.r_[e, p])
        rec[seg] = out[::-1] if back else out
    # cloak
    dt = 1 / 60; N = int(round(dur / dt)); wrld = lambda t: (lambda v: (rotm(v[:3]).astype(float), v[3:]))(sample(tr, t, dur, loop)); tp = np.array(m.segs['Torso'].pivot, float); P_ = [wrld(i * dt) for i in range(N + 1)]
    for n, a_ in PAN.items():
        hem = np.array((math.sin(a_['a']) * 3.6, a_['piv'][1] - a_['L'] * .9, -math.cos(a_['a']) * 3.6)); X = np.array([R @ (hem - tp) + tp + T for R, T in P_]); x = X[0].copy(); v = np.zeros(3); om = 7.5 - .4 * (a_['seed'] % 3); O = np.zeros((N + 1, 3))
        for cyc in range(3 if loop else 1):
            for i in range(N + 1):
                for _ in range(2): v += (om * om * (X[i] - x) - 2 * .42 * om * v) * dt / 2; x = x + v * dt / 2
                O[i] = P_[i][0].T @ (x - X[i])
        for t in ts:
            i = min(N, int(round(t / dt))); o, fl, trl, flu = chan(cloth, t, dur, loop); D = O[i] / a_['L']; k = 1 if loop else min(1, (dur - t) / .35 + (0 if name not in ('death', 'charge') else 1), t / .1 + (0 if name != 'death' else 1)); D = np.clip(D * k, -.6, .6)
            an = a_['a'] if not a_['open'] else a_['a'] - math.radians(a_['open']) * .55 * o; dx, dz = math.sin(an), -math.cos(an); w = 2 * math.pi * (round(dur * .9) or 1) / dur; ph = a_['seed'] * 1.7
            f1, f2 = math.sin(w * t + ph) - (0 if loop else math.sin(ph)) , math.sin(2 * w * t + ph * 2.1) - (0 if loop else math.sin(ph * 2.1)); fu = flu * k
            rx = -dz * fl - trl - math.degrees(D[2]) + fu * (1.6 * f1 + .8 * f2); rz = dx * fl + math.degrees(D[0]) + fu * 1.2 * f2; q0 = np.array((rx, -a_['open'] * (1 - o) + fu * f1 * (1.5 if a_['open'] else .5), rz, 0, 2.9 * (1 - o) if a_['open'] else 0, 0)); a_.setdefault('i0', q0 - np.array((-dz * fl - trl, 0, dx * fl, 0, 0, 0))); rec.setdefault(n, []).append(q0 + (0 if loop else (1 - k) * a_['i0']))
    c = m.clips[name]; c['keys'] = list(keys)
    for seg, V in rec.items():
        V = np.array(V); c['keys'] += [(ts[i], 'linear', {seg: tuple(float(x) for x in V[i])}) for i in thin(ts, V * np.array((1, 1, 1, 20, 20, 20)), tol)]
    if worst[0] > .25: print('  %s: hand %s misses the grip by %.2f at t=%.2f' % (name, worst[2], worst[0], worst[1]))
def B(T, H=None, J=None, eyes=None, soul=None):
    d = {'Torso': T}
    if H is not None: d['Head'] = H
    if J is not None: d['Jaw'] = (-J, 0, 0)
    if eyes is not None: d['Eyes'] = (0, 0, 0, 0, 0, 0) if eyes else (0, 0, 0, 0, .2, 1.0)
    return d
HOLD = ((5.3, 8.7, -2.0), (.13, 1, -.06), (.8, 0, -.6))
def S0(t, e='smooth'): return (t, e) + HOLD
I0 = B((-3, 4, 0, 0, .1, 0), (-4, 4, -5), 5); I0['Soul'] = (0, 0, 0)

clip('idle', 3.0, [(0, 'spline', I0), (.8, 'spline', {**B((-4, 1, 1, .1, .55, 0), (-7, -6, 3), 9), 'Soul': (0, 40, 0, 0, .12, 0)}), (1.7, 'spline', {**B((-2, 5, -1, 0, .75, .1), (-2, 8, 6), 3), 'Soul': (0, -30, 0, 0, -.05, 0)}), (2.4, 'spline', B((-3, 6, -1, -.05, .4, 0))), (3.0, 'spline', I0)],
    [S0(0), (1.5, 'smooth', (5.35, 8.4, -2.0), (.16, 1, -.02), (.75, 0, -.66)), S0(3.0)],
    [(0, 'spline', LH0), (1.0, 'spline', (0, -5.3, 9.2, -2.9, 50, 0, -10)), (2.1, 'spline', (0, -4.8, 8.2, -3.1, 25, 15, -28)), (3.0, 'spline', LH0)], loop=True)
W0 = B((-15, 5, 3, .3, .1, 0), (8, -5, -4), 8)
clip('walk', 1.6, [(0, 'spline', W0), (.4, 'spline', B((-18, 0, 0, 0, .75, 0), (12, 0, 0), 14)), (.8, 'spline', B((-15, -5, -3, -.3, .1, 0), (8, 5, 4), 8)), (1.2, 'spline', B((-18, 0, 0, 0, .75, 0), (12, 0, 0), 14)), (1.6, 'spline', W0)],
    [(0, 'smooth', (4.5, 8.6, .2), (.42, .12, .9), (.1, -1, 0)), (.8, 'smooth', (4.7, 8.9, -.2), (.5, .02, .87), (.15, -1, 0)), (1.6, 'smooth', (4.5, 8.6, .2), (.42, .12, .9), (.1, -1, 0))],
    [(0, 'spline', (0, -3.6, 10.2, -4.6, 25, 0, -10)), (.8, 'spline', (0, -3.2, 10.9, -4.9, 45, 0, 0)), (1.6, 'spline', (0, -3.6, 10.2, -4.6, 25, 0, -10))], cloth=[(0, 'spline', (1, 3, 20, 2.2)), (.8, 'spline', (1, 6, 26, 2.2)), (1.6, 'spline', (1, 3, 20, 2.2))], loop=True)
FREE = [(0, 'linear', LH0)]
def lh2(t0, t1, t2, t3, dur): return [(0, 'linear', LH0), (t0, 'linear', LH0), (t1, 'smooth', (1,) + LH0[1:]), (t2, 'linear', (1,) + LH0[1:]), (t3, 'smooth', LH0), (dur, 'linear', LH0)]
clip('attack', .9, [(0, 'spline', I0), (.3, 'out', B((4, -42, -6, .3, .7, .6), (-4, 34, 6), 4)), (.36, 'linear', B((5, -46, -6, .3, .75, .7))), (.46, 'in', B((-20, 34, 6, -.2, -.1, -1.4), (10, -24, -8), 40)), (.58, 'out', B((-17, 58, 7, -.3, -.1, -1.2), (6, -44, -6), 26)), (.9, 'smooth', I0)],
    [S0(0), (.3, 'out', (3.7, 11.2, -1.6), (.85, .6, .2), (.1, .1, -1)), (.36, 'linear', (3.7, 11.3, -1.5), (.86, .62, .3), (.1, .1, -1)), (.46, 'in', (1.6, 9.3, -3.7), (.35, -.35, -.9), (-1, -.1, -.3)), (.58, 'out', (.2, 9.0, -3.6), (-.7, -.25, -.65), (-.7, -.1, .7)), S0(.9)], lh2(.05, .22, .62, .85, .9),
    cloth=[(0, 'linear', CL0), (.3, 'out', (1, 8, -6, 1)), (.5, 'out', (1, 18, 12, 1)), (.9, 'smooth', CL0)], events={'hit': .45})
clip('hit', .3, [(0, 'spline', I0), (.07, 'out', B((13, 12, 5, 0, .3, .7), (16, -16, 10), 30)), (.3, 'smooth', I0)], [S0(0), (.08, 'out', (5.5, 9.0, -1.6), (.3, 1, .15), (.8, 0, -.6)), S0(.3)], [(0, 'linear', LH0), (.08, 'out', (0, -5.4, 10, -1.8, 50, 0, -30)), (.3, 'smooth', LH0)])
# roar: closes, then everything bursts open
CLO = (0, -6, 0, .6); BUR = (1, 30, 4, 1.4)
OUTS = ((6.3, 10.6, -1.8), (.55, .85, -.1), (.85, -.5, -.3)); LOUT = (0, -6.9, 11.4, -2.6, 70, 0, -20)
R0_ = B((8, 0, 0, 0, 1.2, -.3), (12, 0, 5), 46); SHK = {'Torso': .9, 'Head': 2.8, 'Jaw': 3}
clip('roar', 2.0, [(0, 'spline', I0), (.42, 'smooth', B((-20, 0, 0, 0, -.2, .4), (-26, 0, 0), 2)), (.53, 'linear', B((-21, 0, 0, 0, -.25, .4), (-27, 0, 0), 2)), (.66, 'back', R0_)] + tremble(.66, 1.5, R0_, SHK) + [(2.0, 'smooth', I0)],
    [S0(0), (.42, 'smooth', (3.4, 9.4, -3.0), (.1, 1, -.1), (.7, 0, -.7)), (.53, 'linear', (3.4, 9.4, -3.0), (.1, 1, -.1), (.7, 0, -.7)), (.68, 'out') + OUTS, (1.5, 'linear', (6.4, 10.8, -1.7), (.6, .8, -.1), (.8, -.55, -.3)), S0(2.0)],
    [(0, 'linear', LH0), (.42, 'smooth', (0, -1.6, 9.6, -3.6, 40, 0, 30)), (.53, 'linear', (0, -1.6, 9.6, -3.6, 40, 0, 30)), (.68, 'out', LOUT), (1.5, 'linear', LOUT), (2.0, 'smooth', LH0)], cloth=[(0, 'linear', CL0), (.42, 'smooth', (.25, -3, 0, .6)), (.53, 'linear', (.2, -4, 0, .6)), (.72, 'out', BUR), (1.5, 'linear', (1, 24, 4, 1.8)), (2.0, 'smooth', CL0)], events={'roar': .6})
# slam: overhead chop, blade bites the ground in front
CH = ((.9, 9.6, -4.0), (-.05, .02, -1), (0, -1, -.05))
clip('slam', 2.2, [(0, 'spline', I0), (.75, 'smooth', B((17, -10, 0, 0, 2.2, 1.2), (4, 8, 0), 6)), (1.0, 'linear', B((20, -11, 0, 0, 2.6, 1.4), (4, 8, 0), 14)), (1.13, 'in', B((-30, 3, 0, 0, -.9, -1.6), (20, 0, 0), 44)), (1.24, 'out', B((-33, 3, 0, 0, -1.2, -1.7), (14, 0, 0), 30)), (1.55, 'smooth', B((-30, 3, 0, 0, -1.0, -1.6), (18, 0, 0), 20)), (2.2, 'smooth', I0)],
    [S0(0), (.45, 'smooth', (2.6, 11.2, -3.6), (.15, .97, .1), (.2, .1, -1)), (.75, 'out', (1.9, 14.6, -2.2), (.1, .8, .6), (0, .6, -.8)), (1.0, 'linear', (1.8, 14.9, -2.0), (.08, .72, .7), (0, .7, -.72)), (1.13, 'in') + CH, (1.6, 'linear') + CH, (1.85, 'smooth', (3.6, 9.6, -3.2), (.2, .75, -.6), (.3, -.6, -.7)), S0(2.2)], lh2(.42, .78, 1.55, 1.8, 2.2),
    cloth=[(0, 'linear', CL0), (.9, 'smooth', (1, 6, 6, 1)), (1.2, 'out', (1, 26, 4, 1)), (2.2, 'smooth', CL0)], events={'hit': 1.13})
# charge: gathers behind the scythe, then a flying reap
RS = ((4.6, 9.6, -.4), (.9, -.1, .42), (.25, -.1, -1))
clip('charge', 2.6, [(0, 'spline', I0), (.55, 'smooth', B((9, -30, -4, 0, 1.6, 2.2), (-6, 26, 4), 4)), (.88, 'linear', B((11, -34, -4, 0, 1.8, 2.7), (-8, 30, 4), 6)), (1.04, 'in', B((-34, -14, -5, 0, .3, -1.2), (28, 10, 4), 46)), (1.3, 'out', B((-37, -10, -3, 0, .1, -1.4), (30, 8, 2), 40)), (1.75, 'spline', B((-35, -12, -5, .1, .45, -1.3), (28, 9, 4), 46)), (2.2, 'spline', B((-38, -9, -3, -.1, .1, -1.4), (31, 7, 2), 38)), (2.6, 'spline', B((-36, -11, -4, 0, .3, -1.3), (29, 9, 3), 44))],
    [S0(0), (.55, 'smooth', (3.8, 9.8, -1.0), (.75, .25, .6), (.4, .2, -.9)), (.88, 'linear', (3.7, 9.8, -.7), (.7, .2, .7), (.5, .2, -.85)), (1.04, 'in') + RS, (2.6, 'linear') + RS],
    [(0, 'linear', LH0), (.55, 'smooth', (0, -3.6, 11.5, -4.0, 40, 0, 0)), (.88, 'linear', (0, -3.6, 11.6, -4.0, 40, 0, 0)), (1.04, 'in', (0, -3.4, 11.8, -5.0, 60, 0, 10)), (2.6, 'linear', (0, -3.4, 11.8, -5.0, 50, 0, 10))], cloth=[(0, 'linear', CL0), (.85, 'smooth', (.6, 0, -8, 1)), (1.15, 'out', (1, 8, 26, 2.6)), (2.6, 'linear', (1, 8, 28, 2.6))], events={'hit': 1.0})
UPS = ((3.6, 16.1, -1.8), (.12, 1, -.05), (.75, 0, -.66)); LUP = (0, -4.6, 16.2, -2.2, 40, 0, 0)
N1 = B((12, 0, 0, 0, 2.3, .2), (24, 0, 0), 46)
clip('rain', 2.2, [(0, 'spline', I0), (.65, 'smooth', B((-20, 6, 0, 0, -.7, .4), (-20, 0, 0), 3)), (.95, 'linear', B((-22, 6, 0, 0, -.8, .4), (-22, 0, 0), 3)), (1.14, 'in', N1)] + tremble(1.14, 1.65, N1, SHK) + [(2.2, 'smooth', I0)],
    [S0(0), (.65, 'smooth', (4.2, 8.5, -3.2), (.2, 1, -.25), (.6, 0, -.8)), (.95, 'linear', (4.2, 8.3, -3.2), (.2, 1, -.25), (.6, 0, -.8)), (1.16, 'smooth') + UPS, (1.65, 'linear') + UPS, S0(2.2)],
    [(0, 'linear', LH0), (.65, 'smooth', (0, -3.4, 8.3, -3.8, 20, 0, 10)), (.95, 'linear', (0, -3.4, 8.2, -3.8, 20, 0, 10)), (1.14, 'in', LUP), (1.65, 'linear', LUP), (2.2, 'smooth', LH0)], cloth=[(0, 'linear', CL0), (.9, 'smooth', (.5, -2, 0, .8)), (1.25, 'out', BUR), (2.2, 'smooth', CL0)], events={'hit': 1.14})
clip('summon', 2.2, [(0, 'spline', I0), (.6, 'smooth', B((-14, 12, -3, 0, 1.3, .2), (-14, -8, 0), 3)), (.98, 'smooth', B((-10, 10, -3, 0, 2.0, .3), (-8, -8, 0), 8)), (1.14, 'in', B((-4, 2, 2, 0, -.55, 0), (-4, 0, 0), 24)), (1.6, 'out', B((6, -5, 2, 0, .5, .1), (12, 4, 0), 34)), (2.2, 'smooth', I0)],
    [S0(0), (.98, 'smooth', (5.2, 9.7, -2.4), (.05, 1, -.04), (.8, 0, -.6)), (1.14, 'in', (5.2, 8.35, -2.4), (.05, 1, -.02), (.8, 0, -.6)), (1.6, 'linear', (5.2, 8.0, -2.3), (.05, 1, .08), (.8, 0, -.6)), S0(2.2)],
    [(0, 'linear', LH0), (.6, 'smooth', (0, -4.2, 6.9, -3.0, 10, 0, 0)), (1.05, 'smooth', (0, -4.3, 7.0, -3.4, 0, 0, 0)), (1.6, 'out', (0, -4.8, 14.8, -3.6, 60, 0, 0)), (1.75, 'linear', (0, -4.8, 15.0, -3.6, 60, 0, 0)), (2.2, 'smooth', LH0)], cloth=[(0, 'linear', CL0), (1.0, 'smooth', (.7, 0, 0, 1)), (1.3, 'out', (1, 24, 2, 1.2)), (2.2, 'smooth', CL0)], events={'hit': 1.14})
clip('spawn', .9, [(0, 'hold', B((-20, -200, 0, 0, -20.5, 0), (-25, 0, 0), 2)), (.62, 'out', B((8, -10, 0, 0, 1.6, 0), (10, 0, 0), 34)), (.9, 'smooth', I0)], [(0, 'hold', (3.4, 9.0, -3.0), (.1, 1, 0), (.7, 0, -.7)), (.6, 'smooth') + OUTS, S0(.9)], [(0, 'hold', (0, -2, 10, -3.6, 40, 0, 30)), (.6, 'smooth', LOUT), (.9, 'smooth', LH0)],
    cloth=[(0, 'hold', (.1, 0, 0, .6)), (.6, 'smooth', (1, 24, 0, 1)), (.9, 'smooth', CL0)], events={'burst': .12})
def toworld(T, p, u, b):
    """World placement -> torso space for a torso key."""
    R = rotm(T[:3]).astype(float); c = np.array(m.segs['Torso'].pivot, float); return tuple(R.T @ (np.array(p) - c - np.array(T[3:])) + c), tuple(R.T @ np.array(u, float)), tuple(R.T @ np.array(b, float))
LIE = lambda y=.45: toworld((-31, -8, -13, .2, -6.75, -.6), (7.6, y, -3.2), (.72, .0, -.7), (-.7, .02, -.72))
D1 = B((18, 14, 6, 0, 1.4, 1.0), (28, -14, 12), 50); FALL = ((6.2, 3.9, -2.6), (.95, .02, -.3), (.3, -.25, -.95))
clip('death', 2.9, [(0, 'spline', {**I0, 'Eyes': (0, 0, 0, 0, 0, 0)}), (.3, 'out', D1)] + tremble(.3, .95, D1, SHK, drift=B((10, -12, -6, 0, 2.2, .6), (30, 14, -8), 52)) + [(1.25, 'in', {**B((-26, -6, -10, .2, -6.2, -.4), (-24, 8, 14), 12), 'Soul': (0, 0, 0, 0, -.2, 0)}), (1.38, 'out', B((-22, -6, -9, .2, -5.7, -.4), (-12, 8, 10), 24)), (1.6, 'in', B((-30, -8, -13, .2, -6.6, -.6), (-32, 10, 18), 8)),
     (1.8, 'hold', {'Eyes': (0, 0, 0, 0, .2, 1.0)}), (1.5, 'linear', {'Soul': (0, 90, 0, 0, -.2, 0)}), (2.05, 'in', {'Soul': (0, 200, 0, 0, -5, .8)}), (2.2, 'linear', B((-31, -8, -13, .2, -6.75, -.6), (-33, 10, 18), 8)), (2.9, 'in', B((-31, -8, -13, .2, -20, -.6)))],
    [S0(0), (.3, 'out', (5.8, 10.4, -1.4), (.4, .9, .1), (.8, 0, -.6)), (.8, 'smooth', (5.9, 10.4, -1.8), (.45, .9, -.1), (.8, 0, -.6)), (1.25, 'in', (6.4, 9.2, -3.0), (.9, .75, -.5), (.4, -.3, -.9)), (1.52, 'in') + LIE(), (1.62, 'out') + LIE(.75), (1.74, 'in') + LIE(), (2.9, 'linear') + LIE()],
    [(0, 'linear', LH0), (.3, 'out', (0, -6.4, 13.0, -2.0, 70, 0, -30)), (.9, 'smooth', (0, -2.4, 12.6, -3.4, 20, 0, 30)), (1.25, 'in', (0, -4.6, 9.0, -4.0, 30, 0, 0)), (1.6, 'in', (0, -4.4, 8.2, -4.4, 60, 0, 0))], [(0, 'linear', RH0), (.85, 'linear', RH0), (1.25, 'in', (0, 4.4, 9.0, -4.2, 40, 0, 0))],
    cloth=[(0, 'linear', CL0), (.3, 'out', (1, 22, 0, 2)), (.95, 'smooth', (1, 10, 0, 2.5)), (1.3, 'in', (1, 24, -14, .4)), (1.6, 'out', (1, 32, -20, 0)), (2.9, 'linear', (1, 32, -20, 0))], events={'fall': 1.25})

# intro
C0 = B((-9, 0, 0, 0, 5.0, 2.0), (-46, 0, 0), 0, eyes=0); CO = B((-24, 0, 0, 0, -.6, .8), (-28, 0, 0), 1)
UP = B((9, 0, 0, 0, 2.6, -.5), (8, 0, 6), 50); UP2 = B((5, 5, -2, 0, 3.0, -1.2), (14, -4, -5), 46); HERO = B((-7, -6, 0, 0, .5, -.4), (-7, 6, -8), 12)
RCL = (0, 2.2, 9.6, -2.3, 30, 0, -30); LCL = (0, -1.7, 9.9, -2.3, 30, 0, 30); PT = ((2.8, 11.0, -4.4), (-.2, .24, -1), (1, -.35, 0))
HID = ((1.5, 10.6, 3.5), (.24, -1, .1), (-1, -.24, 0)); EX = ((3.7, 10.2, -1.0), (.93, .05, -.1), (.12, -.1, -1))
clip('intro', 7.0, [(0, 'spline', C0), (.8, 'smooth', B((-9, 3, 0, 0, 4.7, 2.0), (-46, 0, 0), 0)), (1.7, 'smooth', B((-7, -5, 2, 0, 2.6, 1.5), (-42, 4, 0), 0)), (2.25, 'hold', {'Eyes': (0, 0, 0, 0, 0, 0)}), (2.45, 'smooth', B((-10, 0, 0, 0, .8, .8), (-12, 0, 0), 2)), (2.88, 'smooth', CO), (3.18, 'linear', B((-24.6, 0, 0, 0, -.7, .85), (-28.5, 0, 0), 1)), (3.34, 'back', UP)] + tremble(3.36, 4.2, UP, SHK, drift=UP2)
    + [(4.58, 'smooth', B((3, -62, -6, .3, .8, .8), (-4, 48, 4), 6)), (4.68, 'linear', B((3, -66, -6, .3, .75, .9), (-4, 50, 4), 8)), (5.0, 'linear', B((-9, 170, 5, 0, .6, -.2), (0, 20, 0), 40)), (5.2, 'out', B((-13, 366, 4, 0, .5, -1.4), (4, -6, 0), 30)), (5.38, 'smooth', B((-12, 360, 2, 0, .45, -1.2), (2, 0, 0), 24)), (5.382, 'hold', B((-12, 0, 2, 0, .45, -1.2))),
       (6.0, 'smooth', HERO), (6.6, 'smooth', B((-5, -3, 0, 0, .8, -.3), (-9, 4, -6), 6)), (7.0, 'smooth', {**I0, 'Eyes': (0, 0, 0, 0, 0, 0)})],
    [(0, 'linear') + HID, (.9, 'linear') + HID, (1.45, 'in', (5.6, 8.4, 2.6), (.95, -.4, .15), (-.4, -1, 0)), (1.75, 'linear', (6.3, 8.6, 1.2), (.95, .45, .05), (.4, -1, -.1)), (2.15, 'out', (6.2, 8.8, -.6), (.2, 1, 0), (1, -.2, -.2)), (2.5, 'smooth', (4.6, 9.4, -2.7), (.1, 1, -.1), (.95, 0, -.2)), (2.88, 'smooth', (3.2, 9.2, -3.3), (.06, 1, -.12), (.9, 0, -.4)), (3.18, 'linear', (3.2, 9.1, -3.3), (.06, 1, -.12), (.9, 0, -.4)), (3.36, 'out', (6.5, 11.6, -1.8), (.5, .87, -.05), (.85, -.5, -.3)), (4.2, 'smooth', (6.6, 12.0, -1.5), (.58, .82, .05), (.8, -.55, -.3)),
     (4.58, 'smooth', (3.9, 10.3, -.6), (.9, .1, .3), (.35, -.05, -1)), (4.68, 'linear', (3.9, 10.3, -.5), (.88, .1, .36), (.38, -.05, -1)), (4.85, 'smooth') + EX, (5.06, 'linear') + EX, (5.24, 'out') + PT, (5.9, 'linear', (2.8, 10.8, -4.5), (-.2, .2, -1), (1, -.35, 0)), (6.35, 'smooth', (4.6, 9.9, -3.6), (.1, .8, -.6), (.7, -.4, -.6)), S0(7.0)],
    [(0, 'linear', LCL), (2.55, 'linear', LCL), (2.88, 'smooth', (0, -1.4, 10.0, -3.4, 40, 0, 30)), (3.18, 'linear', (0, -1.4, 10.0, -3.4, 40, 0, 30)), (3.34, 'out', (0, -7.0, 12.4, -2.4, 70, 0, -20)), (4.2, 'smooth', (0, -6.6, 13.4, -2.6, 80, 0, -10)), (4.5, 'smooth', (1,) + LH0[1:]), (5.1, 'linear', (1,) + LH0[1:]), (5.35, 'smooth', (0, -6.0, 11.0, -.6, 60, 0, -30)), (6.0, 'smooth', (0, -5.6, 9.6, -2.0, 50, 0, -20)), (7.0, 'smooth', LH0)],
    [(0, 'linear', RCL), (1.65, 'linear', RCL), (2.12, 'smooth', (1,) + RCL[1:]), (7.0, 'linear', (1,) + RCL[1:])],
    cloth=[(0, 'linear', (0, -3, 0, .5)), (1.4, 'linear', (0, -3, 0, .7)), (2.1, 'smooth', (.28, 0, 0, .7)), (2.88, 'smooth', (.05, -5, 0, .4)), (3.18, 'linear', (.05, -5, 0, .25)), (3.4, 'out', (1, 40, 4, 1.5)), (4.2, 'linear', (1, 28, 4, 2)), (4.6, 'smooth', (.8, 6, 0, 1)), (4.95, 'out', (1, 38, 0, 1)), (5.3, 'linear', (1, 30, 0, 1)), (6.1, 'smooth', (1, 8, 2, 1)), (7.0, 'smooth', CL0)], events={'rise': .8, 'whoosh': 1.1, 'burst': 3.2, 'roar': 3.35, 'signature': 5.0, 'land': 5.24}, grip=-3.4)

if __name__ == '__main__':
    A = sys.argv[1] if len(sys.argv) > 1 else 'draft'
    if A == 'anim': load(m)
    else: build(m, A == 'draft')
    P = m.pose('idle', 0)
    if A != 'anim': print(sheet(m, pose=P, size=(480, 520), zoom=.85))
    for c in sys.argv[2:]:
        if c == 'face': print(big(m, 'face', P, [(20, 2, 2.6, (0, 14.2, -1)), (12, -6, 1.15, (.5, 9, 0)), (-140, 12, 1.05, (0, 9, 0))]))
        elif c == 'check': check(m)
        else: strip(m, c, n=7, yaw=30, size=(300, 330), zoom=.75)
