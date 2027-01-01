from kit import *
from sdf import _len
import kit

# kit.polygonize simplifies in repeated passes, which can squash thin segments flat (LegL lost 90% of its volume).
# This version simplifies once from the dense mesh and keeps the attempt that preserves the volume best.
_poly = kit.polygonize
def solid_polygonize(s, draft=False):
    import fast_simplification
    t, s.tris = s.tris, 10 ** 7; v0, f0 = _poly(s, draft); s.tris = t; vol = lambda v, f: abs((v[f][:, 0] * np.cross(v[f][:, 1], v[f][:, 2])).sum()); best = None; res = s.res * (2 if draft else 1)
    if len(f0) <= t: return v0, f0
    simp = lambda v, f, n, agg: fast_simplification.simplify(np.ascontiguousarray(v, F), np.ascontiguousarray(f, np.int32), target_count=n, agg=agg)
    def halve(v, f, g):                                  # gentle: never drop more than half of the faces per pass
        while len(f) > t * 2.2:
            n = len(f); v, f = simp(v, f, max(t * 2, n // 2), g)
            if len(f) > n * .95: break
        return v, f
    def tries():
        for g in (3, 5):
            x = halve(v0, f0, g)
            for agg in (2, 3, 5, 7): yield (*simp(*x, t, agg), .06)
        t2, s.tris = s.tris, 10 ** 7; x = _poly(s, True); s.tris = t2                  # last resort: start from a coarser mesh
        for g in (3, 5):
            y = halve(*x, g)
            for agg in (2, 3, 5, 7): yield (*simp(*y, t, agg), .08)
    for v, f, good in tries():
        v = v.astype(F)
        for _ in range(2): v = v - sdf_normal(s.d, v, res * .5) * clamp(s.d(v), -2 * res, 2 * res)[:, None] * .8
        if len(f) < 8: continue
        c = abs(1 - vol(v, f) / vol(v0, f0)) + 2 * max(0, len(f) / t - 1.03)
        if best is None or c < best[0]: best = c, v, f
        if best[0] < good: break
    if best[0] > .12: print('   %s: rough simplification (%.2f)' % (s.name, best[0]))
    v, f = best[1:]; a = v[f]; f = f[_len(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])) > 1e-7]; a = v[f]
    return v, f[:, ::-1] if (a[:, 0] * np.cross(a[:, 1], a[:, 2])).sum() < 0 else f
kit.polygonize = solid_polygonize

# --- helpers shared by the four frozen-arena enemies (they import them from here) ----------------
def crystal(a, b, r, n=6, tip=.38, base=1., spin=12):
    """Faceted ice crystal from a (flat, buried end) to b (point). base < 1 narrows the root."""
    a, b = v3(a), v3(b); L = float(_len(b - a)); u = (b - a) / L; w = np.cross(u, v3((0, 0, 1) if abs(u[2]) < .8 else (1, 0, 0))); w /= _len(w); q = np.cross(u, w); N, D = [], []
    for i in range(n):
        t = math.radians(spin + 360 * i / n); o = w * math.cos(t) + q * math.sin(t); k = r * (1 + .14 * math.sin(i * 2.4 + spin))
        for y, z in (((0, k * base), (L * (1 - tip), k)), ((L * (1 - tip), k), (L, .0))):          # side facet, then tip facet
            dy, dr = z[0] - y[0], z[1] - y[1]; nn = o * dy - u * dr; nn = nn / np.linalg.norm(nn); N.append(nn); D.append(float(nn @ (a + u * y[0] + o * y[1])))
    N.append(-u); D.append(float(-u @ a)); N, D = np.array(N, F), np.array(D, F)
    return Shape(lambda P: (P @ N.T - D).max(1), np.minimum(a, b) - r * 1.2, np.maximum(a, b) + r * 1.2)
def add_ice(s, a, b, r, c='ice', ct='ice3', k=.01, **kw):
    """Crystal with a pale tip and a deep root."""
    x = crystal(a, b, r, **kw); s.add(x, c, k); a, b = v3(a), v3(b); u = (b - a) / _len(b - a); g = x.grow(.015)
    s.paint(lambda P: (g(P) < 0) * clamp(((P - a) @ u / _len(b - a) - .45) * 1.8, 0, 1), ct); return x
def euler(R):
    return math.degrees(math.asin(max(-1, min(1, -R[1, 2])))), math.degrees(math.atan2(R[0, 2], R[2, 2])), math.degrees(math.atan2(R[1, 0], R[1, 1]))
def planted(m, name, dur, keys, feet, sole, step=.06, loop=False, events=None, until=None, maxoff=.22):
    """clip() whose legs are solved so that the soles sit on the ground whatever the torso does.
    feet = {'LegR': [(t, ease, (dx, z, lift, yaw)), ...]}; sole = {'LegR': (x, ztoe, zheel)} in the rest pose."""
    m.clip(name, dur, keys, loop, events); tr = m.tracks(name)['Torso']; tp = m.segs['Torso'].pivot.astype(float); until = dur if until is None else until
    n = max(2, int(round(until / step))); ts = sorted({*np.linspace(0, until, n + 1).tolist(), *[k[0] for k in keys if k[0] <= until]}); ts = [t for i, t in enumerate(ts) if i == 0 or t - ts[i - 1] > .012]; new, worst = [], 0
    if ts[-1] < until: ts[-1] = until
    for t in ts:
        v = sample(tr, t, dur, loop); Rt = rotm(v[:3]).astype(float); pz = {}
        for leg, fk in feet.items():
            x0, zt, zh = sole[leg]; P = m.segs[leg].pivot.astype(float); g = sample([(a, e, np.array(b, float)) for a, e, b in fk], t, dur, loop); hip = Rt @ (P - tp) + tp + v[3:6]
            zc = (zt + zh) / 2; tgt = np.array([x0 + g[0], 0, zc + g[1]]); pts = np.array([[x0, 0, zt], [x0, 0, zh], [x0, 0, zc]]) - P; yaw = g[3]; rx = rz = 0.
            for _ in range(12):
                R = rotm((rx, yaw, rz)).astype(float); q = pts @ R.T; low = g[2] - q[:, 1].min(); H = max(hip[1], low * .6 + hip[1] * .4)
                e = hip + q[2] - tgt; L = P[1]; rx += math.degrees(e[2] / L) * .8 * math.cos(math.radians(yaw)); rz -= math.degrees(e[0] / L) * .8; rx, rz = max(-75, min(75, rx)), max(-35, min(35, rz))
            R = rotm((rx, yaw, rz)).astype(float); q = pts @ R.T; want = hip.copy(); want[1] = g[2] - q[:, 1].min(); worst = max(worst, abs(want[1] - hip[1])) if g[2] < .02 else worst
            want[1] = hip[1] + max(-maxoff, min(maxoff, want[1] - hip[1])); off = Rt.T @ (want - hip); pz[leg] = (*euler(Rt.T @ R), *off)
        new.append((t, 'spline', pz))
    c = m.clips[name]; c['keys'] = sorted([(t, e, {b: x for b, x in p.items() if t > until + 1e-6 or b not in feet}) for t, e, p in keys] + new, key=lambda k: k[0])
    if worst > maxoff: print('   %s: leg would need %.2f studs at the hip' % (name, worst))
def peek(m, args):
    """python x.py look walk@50 death@120 -> extra strips from the last build in /tmp/ice."""
    os.makedirs('/tmp/ice', exist_ok=True); load(m)
    for a in args:
        c, y = a.split('@') if '@' in a else (a, '50')
        if c == 'face': sheet(m, '/tmp/ice/%s_face.png' % m.key, yaws=(0, 35, -50), size=(560, 560), zoom=2.3, center=(0, m.height * .77, 0))
        elif c == 'body': sheet(m, '/tmp/ice/%s_body.png' % m.key, yaws=(20, 200, -60), size=(560, 640), pose=m.pose('idle', 0), zoom=1.15)
        else: strip(m, c, n=10, yaw=int(y), size=(200, 270), path='/tmp/ice/%s_%s_%s.png' % (m.key, c, y))
def run(m): peek(m, sys.argv[2:]) if len(sys.argv) > 1 and sys.argv[1] == 'look' else main(m)
ICE = dict(ice='#56bdf2', ice2='#2f7fd6', ice3='#d8f7ff')

m = Monster('Frozen', 5.5, dict(skin='#7d9cc6', skin2='#5674a6', coat='#f07c22', coat2='#b84a1c', fur='#f0dcb8', fur2='#c9a878', pants='#2b3f74', pants2='#1d2b54', boot='#6b4128', boot2='#46291c',
    rope='#5a3a78', wood='#ffd257', trim='#24407e', mouth='#26142c', tooth='#f6eed6', eye='#f4f8ff', beard='#e9f6ff', beard2='#a9d2f0', fish='#4a8f9e', fish2='#c8e8dc', nail='#33476f', **ICE))

# --- torso: bell-shaped parka with a fur hem, toggles, rope belt with a frozen catch
t = m.seg('Torso', None, (0, 1.7, 0), 680)
t.add(egg((0, 1.75, .03), (.6, .42, .44)), 'pants')
t.add(cone((0, 1.78, .02), (0, 2.75, 0), .80, .60, .12), 'coat', .05)
t.add(egg((0, 2.85, -.02), (.72, .55, .55)), 'coat', .25)
t.add(ring((0, 1.80, .02), .76, .17, squash=1), 'fur', .03)
for i in range(16):                                                                          # shaggy hem, longer on one side
    a = 2 * math.pi * i / 16; x, z = .78 * math.sin(a), .75 * math.cos(a) + .02; l = .10 + .07 * (i % 3 == 0)
    t.add(cap((x, 1.78, z), (x * 1.05 + .05, 1.68 - l, z * 1.05), .16, .10), 'fur', .04)
t.cut(prism([(-.16, 1.3), (-.6, 1.3), (-.36, 2.12)], -1.2, -.4, .02), 'coat2', .02)              # rip in the hem
t.add(box((0, 2.45, -.57), (.24, 1.0, .16), .05).rot(9, 0, 0, (0, 2.3, -.6)), 'coat2', .02)
for y in (2.86, 2.56): t.add(cap((-.15, y, -.65 - (2.9 - y) * .16), (.15, y + .03, -.65 - (2.9 - y) * .16), .08), 'wood', .01)
t.add(ring((0, 2.2, .01), .71, .075), 'rope', .02).add(ball((-.18, 2.2, -.74), .12), 'rope', .02)
# fish hanging from the rope at his right hip
fx, fz = .50, -.66
t.add(egg((fx, 1.86, fz), (.13, .36, .19)), 'fish', .01).add(prism([(fz - .03, 1.60), (fz + .03, 1.60), (fz + .2, 1.36), (fz, 1.42), (fz - .2, 1.36)], fx - .05, fx + .05, .02, 'zy'), 'fish', .03)
t.paint(egg((fx, 1.86, fz - .15), (.2, .34, .15)), 'fish2')
t.paint(ball((fx - .1, 2.03, fz - .02), .055).join(ball((fx + .1, 2.03, fz - .02), .055)), 'mouth', .01)
t.add(ring((0, 3.22, -.08), .46, .24, squash=.95).displace(noise(4, 1), .06), 'fur', .04).add(cap((0, 3, -.05), (0, 3.6, -.1), .4), 'coat2', .02)
# ice breaking through the back and left shoulder
for a, b, r in (((-.4, 2.8, .3), (-.85, 3.75, .75), .22), ((-.1, 2.6, .35), (-.12, 3.25, 1.08), .2), ((-.5, 2.5, .3), (-.95, 2.85, .85), .15)): add_ice(t, a, b, r)
t.paint(both_masks(noise(1.7, 2, 4), grad('y', 2.8, 1.9)), 'coat2', amount=.8)
t.paint(lambda P: clamp(noise(2.4, 2, 8)(P) * 7 - 2.5 + (P[:, 1] - 3.0) * 4, 0, 1) * (P[:, 1] > 2.6) * (P[:, 2] > -.3), 'beard', amount=.9)   # snow on the shoulders

# --- head: fur-ringed hood, frost-bitten face, beard frozen into icicles
h = m.seg('Head', 'Torso', (0, 3.25, -.1), 1040)
h.add(egg((0, 4.45, -.02), (.92, .95, .84)), 'coat').add(egg((0, 4.75, .55), (.5, .5, .42)), 'coat', .3)
h.paint(box((0, 4.4, 1), (.36, 2.4, 2), .02), 'trim')
for y, z in ((4.22, .85), (4.62, .93)): h.add(cap((-.26, y + .03, z), (.26, y - .03, z), .075), 'wood', .01)
h.cut(egg((0, 4.36, -.95), (.68, .74, .62)), 'coat2', .04)
h.add(egg((0, 4.35, -.45), (.66, .72, .60)), 'skin', .02)
for i in range(17):
    a = 2 * math.pi * i / 17; x, y = math.sin(a), math.cos(a); l = 1 + .06 * (i * 7 % 3 - 1)
    h.add(cap((.72 * x, 4.40 + .76 * y, -.66), (.89 * l * x + .03, 4.40 + .91 * l * y, -.74), .20, .14), 'fur', .04)
h.add(cap((-.36, 4.66, -.99), (-.07, 4.56, -1.07), .10), 'beard', .04).add(cap((.36, 4.74, -.99), (.07, 4.58, -1.07), .10), 'beard', .04)     # angry frost brows
for s, r in ((-1, .19), (1, .22)):
    h.cut(ball((.27 * s, 4.44, -1.02), r), 'mouth', .05); h.add(ball((.27 * s, 4.44, -.91), r * .9), 'eye')
h.add(egg((0, 4.30, -1.08), (.15, .15, .17)), 'skin2', .05)
h.cut(box((0, 3.98, -1.0), (.66, .36, .5), .1), 'mouth', .04)
for x, y in ((-.2, 4.07), (0, 4.08), (.2, 4.06), (-.1, 3.86), (.12, 3.87)): h.add(box((x, y, -1.0), (.16, .16, .14), .03), 'tooth', .01)
h.add(curve([(0, 4.17, -1.08), (.24, 4.14, -1.06), (.46, 3.92, -.96)], [.10, .11, .05], 5).both(), 'beard', .03)                # moustache
h.add(curve([(-.55, 4.12, -.75), (-.42, 3.78, -.92), (0, 3.68, -1.0), (.42, 3.78, -.92), (.55, 4.12, -.75)], [.15, .19, .2, .19, .15], 8), 'beard', .04)
for x, y, l, r in ((-.42, 3.72, .32, .11), (-.2, 3.62, .55, .13), (.03, 3.6, .42, .13), (.24, 3.64, .62, .13), (.44, 3.74, .28, .1)):
    h.add(cone((x, y, -.97), (x * .95, y - l, -1.0), r, .015, .01), 'beard2', .03)
h.paint(lambda P: clamp((P[:, 1] - 5.05 + .25 * noise(2.5, 1, 5)(P)) * 14, 0, 1), 'beard')     # snow cap
h.paint(ball((-.27, 4.43, -1.12), .085).join(ball((.27, 4.44, -1.14), .085)), 'mouth', .02)

e = m.seg('Eyes', 'Head', (0, 4.44, -.95), 60, glow='#4fe3ff')
e.add(ball((-.265, 4.435, -1.075), .065), 'eye').add(ball((.265, 4.445, -1.10), .065), 'eye')

# --- arms. In the zombie pose the back (+Z) of the arm is its underside, so icicles hang there
def arm(n):
    a = m.seg('Arm' + n, 'Torso', (.74, 2.98, -.04), 160)
    a.add(ball((.78, 2.95, -.04), .37), 'coat').add(cap((.84, 2.9, -.04), (.93, 2.3, -.03), .31, .29), 'coat', .1)
    for y, l in ((2.62, .34), (2.36, .24)): a.add(cone((.9, y, .18), (.93, y - .12, .22 + l), .085, .012, .01), 'ice3', .02)
    a.paint(both_masks(noise(2, 2, 3), grad('y', 2.9, 2.2)), 'coat2', amount=.7); return a
arm('R'); aL = arm('L'); m.mirror(aL, 'ArmL')
f = m.seg('ForeR', 'ArmR', (.94, 2.2, -.03), 360)
f.add(cap((.94, 2.2, -.03), (.96, 1.75, -.08), .27, .25), 'coat').add(ring((.96, 1.62, -.09), .2, .12, squash=1).displace(noise(6, 1), .04), 'fur', .03)
f.add(egg((.97, 1.36, -.12), (.19, .27, .26)), 'skin', .06)
for i, z in enumerate((-.32, -.15, .02)):
    f.add(curve([(.99, 1.24, z), (1.03, 1.02, z - .04), (.94, .84, z - .07)], [.095, .09, .07], 5), 'skin', .05).add(cone((.95, .88, z - .07), (.87, .70, z - .09), .065, .015, .01), 'ice3', .01)
f.add(curve([(.9, 1.42, -.3), (.79, 1.24, -.42), (.77, 1.08, -.42)], [.1, .09, .07], 5), 'skin', .05)
f.add(cone((.95, 1.95, .16), (.98, 1.8, .48), .08, .012, .01), 'ice3', .02); f.paint(ball((1.0, .9, -.15), .3), 'skin2', .3, .8)
g = m.seg('ForeL', 'ArmL', (-.94, 2.2, -.03), 260)                                              # hand frozen in a block
g.add(cap((-.94, 2.2, -.03), (-.96, 1.7, -.08), .27, .25), 'coat').add(ring((-.96, 1.68, -.08), .2, .12, squash=1).displace(noise(6, 1), .04), 'fur', .03)
block = box((-.98, 1.16, -.12), (.80, .84, .84), .03).rot(8, 14, -7, (-.98, 1.16, -.12)).meet(half((-.5, -.6, -.6), .13)).meet(half((.7, -.5, .4), -.93)); g.add(block, 'ice', .01)
add_ice(g, (-1.05, 1.15, 0), (-1.5, .72, .2), .17); add_ice(g, (-.95, 1.2, .1), (-.9, .9, .72), .17); add_ice(g, (-.85, 1.1, -.2), (-.62, .55, -.4), .16)
g.paint(egg((-.98, 1.22, -.12), (.26, .32, .6)), 'ice2', .25, .75); g.paint(both_masks(cracks(1.7, .07, 3), grad('y', 1.6, 1.5)), 'ice3', amount=.55)

# --- legs: quilted trousers; his right foot dragged along in a block of ice
def leg(name, sx, frozen):
    l = m.seg(name, 'Torso', (.34 * sx, 1.6, .03), 260); s = lambda x, y, z: (x * sx, y, z)
    l.add(cap(s(.34, 1.55, .03), s(.37, .55, .03), .33, .30), 'pants')
    for y in (1.16, .86): l.paint(box(s(.36, y, 0), (1, .05, 1), .01), 'pants2', .03)
    if frozen:
        b = box(s(.37, .3, -.12), (.78, .6, 1.05), .03).meet(half(s(.6, .7, -.4), .62)).meet(half(s(-.7, .5, .3), .13)).meet(half(s(0, .75, -.66), .58)); l.add(b, 'ice', .01)
        add_ice(l, s(.5, .35, .1), s(.92, .92, .25), .15); add_ice(l, s(.2, .35, -.3), s(.12, .85, -.62), .14); l.paint(egg(s(.37, .2, -.25), (.22, .2, .8)), 'ice2', .25, .75); l.paint(both_masks(cracks(1.7, .07, 5), grad('y', .7, .6)), 'ice3', amount=.55)
    else:
        l.add(ring(s(.37, .56, .03), .26, .12, squash=1).displace(noise(6, 1), .04), 'fur', .03).add(cap(s(.37, .45, .03), s(.37, .25, .03), .25), 'boot', .05)
        l.add(box(s(.37, .21, -.14), (.54, .38, .92), .17), 'boot', .08).add(box(s(.37, .06, -.14), (.58, .12, .98), .04), 'boot2', .01)
        for z in (-.24, -.4): l.add(box(s(.37, .40 + z * .06, z), (.34, .06, .07), .02), 'rope', .01)
leg('LegR', 1, True); leg('LegL', -1, False)

# --- clips: everything is stiff; motion comes in jerks with frozen pauses in between
SOLE = dict(LegR=(.37, -.6, .36), LegL=(-.37, -.6, .33)); ST = dict(LegR=[(0, 'spline', (.02, -.1, 0, -6))], LegL=[(0, 'spline', (-.02, .12, 0, 8))])
A = dict(ArmR=(66, 0, 8), ArmL=(38, 0, -12), ForeR=(26, 0, 0), ForeL=(24, 0, 0)); T0 = {**A, 'Torso': (-6, 0, -2, 0, -.03, 0), 'Head': (2, 6, -5)}
planted(m, 'idle', 2.6, [(0, 'spline', T0), (.8, 'spline', {'Torso': (-11, 8, -6, 0, -.08, 0), 'Head': (0, -9, 10), 'ArmR': (54, 0, 14), 'ArmL': (30, 0, -16)}),
    (1.3, 'spline', {'Torso': (-6, 6, -1, 0, -.04, 0), 'Head': (8, -14, 2), 'ForeR': (36, 0, 0)}), (1.36, 'linear', {'Head': (6, -22, 12), 'Torso': (-6, 9, -1, 0, -.04, 0)}), (1.42, 'linear', {'Head': (6, -8, 1), 'Torso': (-6, 4, -1, 0, -.04, 0)}),
    (1.48, 'linear', {'Head': (6, -20, 14), 'Torso': (-6, 9, -1, 0, -.04, 0), 'ArmR': (62, 0, 13)}), (1.6, 'out', {'Head': (5, -14, 9), 'Torso': (-6, 6, -1, 0, -.04, 0)}), (2.6, 'smooth', T0)], ST, SOLE, .26, True)
# walk 1.0 s: the sound left leg takes a quick step, then the ice block is hauled round
W0 = {'Torso': (-9, 13, 6, .06, -.09, 0), 'Head': (5, -10, -9), 'ArmR': (74, 0, 6), 'ArmL': (22, 0, -14), 'ForeR': (24, 0, 0), 'ForeL': (30, 0, 0)}
W1 = {'Torso': (-12, -14, -8, -.08, -.09, 0), 'Head': (6, 12, 9), 'ArmR': (56, 0, 12), 'ArmL': (58, 0, -9), 'ForeR': (34, 0, 0), 'ForeL': (14, 0, 0)}
planted(m, 'walk', 1.0, [(0, 'spline', W0), (.10, 'out', {**W0, 'Torso': (-8, 11, 8, .08, -.07, 0)}), (.24, 'smooth', {'Torso': (-4, 2, 11, .12, .02, 0), 'Head': (0, -2, -12)}),
    (.42, 'in', {**W1, 'Torso': (-13, -14, -6, -.05, -.12, 0)}), (.5, 'out', W1), (.6, 'linear', {'Torso': (-11, -12, -10, -.1, -.07, 0), 'Head': (4, 10, 11)}),
    (.78, 'smooth', {'Torso': (-3, 0, -14, -.15, .04, 0), 'Head': (-3, 2, 12), 'ArmL': (52, 0, -12)}), (1.0, 'in', W0)],
    dict(LegL=[(0, 'linear', (-.02, .78, 0, 8)), (.12, 'smooth', (-.02, .85, .08, 8)), (.27, 'linear', (-.05, 0, .3, 6)), (.42, 'out', (-.02, -.78, 0, 4)), (1.0, 'linear', (-.02, .78, 0, 8))],
         LegR=[(0, 'linear', (.02, -.72, 0, -6)), (.5, 'linear', (.02, .72, 0, -6)), (.62, 'smooth', (.06, .74, .06, -10)), (.8, 'linear', (.26, .02, .16, -16)), (.95, 'in', (.02, -.74, 0, -6)), (1.0, 'linear', (.02, -.72, 0, -6))]),
    SOLE, .05, True, {'step': .95, 'step2': .42})
# attack: swings the frozen block down like a hammer
planted(m, 'attack', .85, [(0, 'spline', T0), (.27, 'out', {'Torso': (12, -26, -8, -.05, .03, .16), 'Head': (6, 22, 4), 'ArmL': (172, 0, -16), 'ForeL': (34, 0, 0), 'ArmR': (50, 0, 26), 'ForeR': (40, 0, 0)}),
    (.35, 'linear', {'Torso': (14, -29, -8, -.05, .03, .18), 'ArmL': (178, 0, -16)}), (.44, 'in', {'Torso': (-30, 22, 6, 0, -.17, -.32), 'Head': (18, -14, 0), 'ArmL': (52, 0, 6), 'ForeL': (4, 0, 0), 'ArmR': (20, 0, 34), 'ForeR': (30, 0, 0)}),
    (.54, 'out', {'Torso': (-34, 26, 7, 0, -.2, -.36), 'ArmL': (40, 0, 8), 'Head': (22, -18, 0)}), (.60, 'linear', {'Torso': (-33, 25, 7, 0, -.2, -.35)}), (.85, 'smooth', T0)],
    dict(LegR=ST['LegR'], LegL=[(0, 'spline', ST['LegL'][0][2]), (.33, 'linear', ST['LegL'][0][2]), (.38, 'smooth', (-.03, -.2, .16, 8)), (.44, 'in', (-.04, -.55, 0, 6)), (.62, 'linear', (-.04, -.55, 0, 6)), (.72, 'smooth', (-.03, -.2, .12, 8)), (.85, 'smooth', ST['LegL'][0][2])]), SOLE, .05, events={'hit': .43})
planted(m, 'hit', .3, [(0, 'spline', T0), (.07, 'out', {'Torso': (15, -14, 5, 0, 0, .14), 'Head': (22, 16, 9), 'ArmR': (44, 0, 26), 'ArmL': (24, 0, -34)}), (.3, 'smooth', T0)], ST, SOLE, .05)
# death: goes rigid, tips over backwards like a statue, rocks once
D0 = {'LegR': (6, -6, 0), 'LegL': (4, 8, 0)}
planted(m, 'death', 1.3, [(0, 'spline', T0), (.09, 'out', {'Torso': (12, 10, 4, 0, .0, .1), 'Head': (18, -10, 8), 'ArmR': (100, 0, 30), 'ArmL': (74, 0, -34)}), (.2, 'smooth', {'Torso': (9, 8, 6, 0, 0, .1), 'Head': (14, -8, 10), 'ArmR': (104, 0, 28), 'ArmL': (78, 0, -30)}),
    (.55, 'in', {'Torso': (84, 8, 4, 0, -.9, 1.1), 'Head': (6, -6, 8), 'ArmR': (96, 0, 30), 'ArmL': (84, 0, -32), 'LegR': (8, -6, 4), 'LegL': (-2, 8, -6)}),
    (.66, 'out', {'Torso': (78, 8, 1, 0, -.72, 1.15), 'LegR': (18, -6, 6), 'LegL': (10, 8, -8), 'ArmR': (108, 0, 34)}), (.78, 'in', {'Torso': (87, 8, 4, 0, -.9, 1.15), 'LegR': (3, -6, 6), 'LegL': (0, 8, -8), 'ArmR': (70, 0, 44), 'ArmL': (60, 0, -48), 'Head': (4, 16, 6)}),
    (.92, 'linear', {'Torso': (87, 8, 4, 0, -.9, 1.15)}), (1.3, 'in', {'Torso': (87, 8, 4, 0, -4.2, 1.15)})], ST, SOLE, .05, events={'fall': .55}, until=.2)
planted(m, 'spawn', .9, [(0, 'hold', {'Torso': (-10, 24, 0, 0, -5.8, 0), 'Head': (-20, 0, 0), 'ArmR': (172, 0, 8), 'ArmL': (168, 0, -8), 'ForeR': (8, 0, 0), 'ForeL': (6, 0, 0), 'LegR': (0, 0, 0), 'LegL': (0, 0, 0)}),
    (.32, 'out', {'Torso': (-6, -12, 6, 0, -2.5, 0), 'Head': (8, 8, 12), 'ArmR': (174, 0, 14), 'ArmL': (150, 0, -14)}), (.62, 'out', {'Torso': (8, 6, -4, 0, .16, 0), 'Head': (16, -8, -8), 'ArmR': (110, 0, 16), 'ArmL': (80, 0, -20), 'LegR': (-8, -6, 3), 'LegL': (-8, 8, -3)}),
    (.74, 'in', {'Torso': (-10, 3, 0, 0, -.09, 0), 'LegR': (13, -6, 0), 'LegL': (6, 8, 0)}), (.9, 'smooth', {**T0, **{k: v for k, v in m.pose('idle', 0).items() if k[:3] == 'Leg'}})], {}, SOLE, events={'burst': .2})

if __name__ == '__main__': run(m)
