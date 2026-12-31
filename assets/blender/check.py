"""python check.py <piece>[,<piece>] [render_dir]  -  build pieces alone, check the limits, render previews."""
import sys, os, importlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swarmkit as sk, lots


def build(names):
    sk.reset(); out = {}
    for n in names:
        k = sk.Kit(n); importlib.import_module('pieces.' + n).build(k); out[n] = k
    import bpy; bpy.context.view_layer.update()
    return out


def problems(n, k):
    L, bad = lots.PIECES[n], []
    parts = [o for o in k.items if o['kind'] == 'part']
    if len(parts) > L['parts']: bad.append(f'{len(parts)} parts, limit {L["parts"]}')
    for o in k.items:
        lo, hi = sk.bounds(o); m = 0 if o['kind'] == 'part' else (4 if n.startswith(('inner_', 'outer_')) else 0)
        if not any(a + m - .01 <= lo[0] and hi[0] <= b - m + .01 and c + m - .01 <= lo[2] and hi[2] <= d - m + .01 for a, b, c, d in L['lots']):
            bad.append(f'{o.name}: outside lot (margin {m}) x {lo[0]:.1f}..{hi[0]:.1f} z {lo[2]:.1f}..{hi[2]:.1f}')
        if o['kind'] == 'part' and hi[1] > L['height'] + .01: bad.append(f'{o.name}: top {hi[1]:.1f} > {L["height"]}')
        if o['kind'] == 'obstacle' and lots.PLACE_OF[n] != 'Lobby' and (max(lo[0], min(0, hi[0])) ** 2 + max(lo[2], min(0, hi[2])) ** 2 < 30 ** 2 or lo[0] < 20 and hi[0] > -20 and lo[2] < 20 and hi[2] > -20):
            bad.append(f'{o.name}: obstacle inside the centre circle (radius 30)')
    # solid looking parts at body height that have no obstacle around them
    if lots.PLACE_OF[n] != 'Lobby':
        obs = [sk.bounds(o) for o in k.items if o['kind'] == 'obstacle']
        for o in parts:
            lo, hi = sk.bounds(o)
            if lo[1] < 4 and hi[1] > 1.5 and (hi[0] - lo[0]) * (hi[2] - lo[2]) > 1.5 and not o['collide']:
                x, z = (lo[0] + hi[0]) / 2, (lo[2] + hi[2]) / 2
                if not any(a[0] - .6 <= x <= b[0] + .6 and a[2] - .6 <= z <= b[2] + .6 for a, b in obs):
                    bad.append(f'{o.name}: solid prop without an obstacle at x {x:.1f} z {z:.1f}')
    return bad, len(parts)


def pockets(objs, area=lots.CITY, boss=14):
    """Free floor that a boss-wide square cannot cover: gaps that are too narrow. Returns [(size, x, z)]."""
    import numpy as np
    X0, X1, Z0, Z1 = area; w, h = int(X1 - X0), int(Z1 - Z0); g = np.zeros((w, h), bool)
    for o in objs:
        lo, hi = sk.bounds(o)
        g[max(0, round(lo[0] - X0)):round(hi[0] - X0), max(0, round(lo[2] - Z0)):round(hi[2] - Z0)] = True
    s = np.pad(g.astype(int).cumsum(0).cumsum(1), ((1, 0), (1, 0))); b = boss
    fit = (s[b:, b:] - s[:-b, b:] - s[b:, :-b] + s[:-b, :-b]) == 0
    cov = np.zeros_like(g)
    for i, j in zip(*np.nonzero(fit)): cov[i:i + b, j:j + b] = True
    left, out = ~g & ~cov, []
    seen = np.zeros_like(g)
    for i, j in zip(*np.nonzero(left)):
        if seen[i, j]: continue
        st, c = [(i, j)], []; seen[i, j] = True
        while st:
            a, d = st.pop(); c.append((a, d))
            for p, q in ((a + 1, d), (a - 1, d), (a, d + 1), (a, d - 1)):
                if 0 <= p < w and 0 <= q < h and left[p, q] and not seen[p, q]: seen[p, q] = True; st.append((p, q))
        if len(c) > 60: out.append((len(c), sum(p for p, _ in c) / len(c) + X0, sum(q for _, q in c) / len(c) + Z0))
    return out


def shot(name, path, cam, target, res=(1120, 630), lens=22):
    sk.render(path, cam, target, res, lens, samples=6, look=lots.PLACE_OF[name].lower())


if __name__ == '__main__':
    # check.py <piece>[,<piece>...]|<Place> [out_dir [x,z,yaw ...]]   yaw: 0 looks north (-Z), 90 east (+X)
    a = sys.argv[1]; names = list(lots.PLACES[a]) if a in lots.PLACES else a.split(',')
    names = [n for n in names if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pieces', n + '.py'))]
    K = build(names)
    for n, k in K.items():
        bad, c = problems(n, k)
        print(f'== {n}: {c} parts, {sum(o["kind"] == "obstacle" for o in k.items)} obstacles, {len(bad)} problems')
        if bad: print('\n'.join(bad[:25]))
    if all(lots.PLACE_OF[n] != 'Lobby' for n in names):
        for s, x, z in pockets([o for k in K.values() for o in k.items if o['kind'] == 'obstacle']):
            print(f'narrow gap (<14 studs, {s} sq studs) around x {x:.0f} z {z:.0f}: close it with an obstacle or widen it')
    if len(sys.argv) > 2:
        import math
        d = sys.argv[2]; os.makedirs(d, exist_ok=True)
        for i, v in enumerate(sys.argv[3:]):  # the game camera: 6.5 studs up, 11 behind a 5-stud figure standing at x, z
            x, z, yaw = map(float, v.split(',')); w = math.radians(yaw); f = (math.sin(w), -math.cos(w))
            g = sk.Kit(f'figure{i}')
            for nm, s, y, c in (('legs', (2, 2, 1), 1, '#24407a'), ('body', (2, 2, 1), 3, '#c23a3a'), ('head', (1.2, 1.2, 1.2), 4.6, '#f0c090')):
                g.box(nm, s, (x, y, z), (0, -yaw, 0), color=c)
            shot(names[0], os.path.join(d, f'g{i}.png'), (x - f[0] * 11 - f[1] * -2, 7.5, z - f[1] * 11 + f[0] * -2), (x + f[0] * 20, 5.5, z + f[1] * 20))
        if len(sys.argv) == 3 or os.environ.get('TOP'):
            for n in names[:1]:
                for i, (a, b, c, e) in enumerate(lots.PIECES[n]['lots']):
                    x, z, w = (a + b) / 2, (c + e) / 2, max(b - a, e - c)
                    shot(n, os.path.join(d, f'top{i}.png'), (x + w * .5, w * .8, z + w * .95), (x, 3, z), lens=35)
        print('previews in', d)
