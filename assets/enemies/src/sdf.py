"""Small SDF modelling library. Roblox space: studs, Y up, character faces -Z, its right hand is +X.

Every shape is a function P (n,3) -> signed distance (n,), wrapped in Shape so it can be moved,
rotated (degrees, Roblox Orientation order), mirrored, rounded, bent and displaced.
"""
import math
import numpy as np

F = np.float32
def v3(a): return np.asarray(a, F)
def _len(a): return np.sqrt((a * a).sum(-1))
def clamp(a, lo, hi): return np.minimum(np.maximum(a, lo), hi)

def rotm(r):
    """Ry * Rx * Rz, degrees: same as CFrame.fromOrientation / Part.Orientation."""
    x, y, z = (math.radians(a) for a in r)
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]); Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return (Ry @ Rx @ Rz).astype(F)

class Shape:
    def __init__(self, f, lo, hi):
        self.f, self.lo, self.hi = f, v3(lo), v3(hi)       # lo/hi: bounding box
    def __call__(self, P): return self.f(P)
    def move(self, x, y=None, z=None):
        t = v3(x if y is None else (x, y, z)); return Shape(lambda P: self.f(P - t), self.lo + t, self.hi + t)
    def rot(self, rx=0, ry=0, rz=0, about=(0, 0, 0)):
        """Rotate by degrees about a point. +rx tips the front (-Z) up / swings a hanging arm forward."""
        R, c = rotm((rx, ry, rz)), v3(about)
        cs = np.array([[a, b, d] for a in (self.lo[0], self.hi[0]) for b in (self.lo[1], self.hi[1]) for d in (self.lo[2], self.hi[2])], F)
        cs = (cs - c) @ R.T + c
        return Shape(lambda P: self.f((P - c) @ R + c), cs.min(0), cs.max(0))
    def scale(self, s): return Shape(lambda P: self.f(P / s) * s, self.lo * s, self.hi * s)
    def flip(self):
        """Mirror image in X."""
        m = v3((-1, 1, 1)); return Shape(lambda P: self.f(P * m), (-self.hi[0], self.lo[1], self.lo[2]), (-self.lo[0], self.hi[1], self.hi[2]))
    def both(self):
        """This shape plus its mirror image in X."""
        return union(self, self.flip())
    def grow(self, r): return Shape(lambda P: self.f(P) - r, self.lo - r, self.hi + r)      # also rounds corners
    def shell(self, t): return Shape(lambda P: np.abs(self.f(P)) - t / 2, self.lo - t, self.hi + t)
    def displace(self, g, amp):
        """Push the surface out by amp * g(P); keep amp small compared with g's feature size."""
        return Shape(lambda P: (self.f(P) - amp * g(P)) * .8, self.lo - abs(amp), self.hi + abs(amp))
    def twist(self, deg_per_stud, about=(0, 0)):
        k = math.radians(deg_per_stud); ax, az = about
        def f(P):
            a = k * P[:, 1]; c, s = np.cos(a), np.sin(a); x, z = P[:, 0] - ax, P[:, 2] - az
            return self.f(np.stack([c * x - s * z + ax, P[:, 1], s * x + c * z + az], 1).astype(F)) * .8
        r = max(abs(self.lo[0] - ax), abs(self.hi[0] - ax), abs(self.lo[2] - az), abs(self.hi[2] - az)) * 1.42
        return Shape(f, (ax - r, self.lo[1], az - r), (ax + r, self.hi[1], az + r))
    def cut(self, o, k=.02): return Shape(lambda P: smax(self.f(P), -o.f(P), k), self.lo, self.hi)
    def meet(self, o, k=.02): return Shape(lambda P: smax(self.f(P), o.f(P), k), np.maximum(self.lo, o.lo), np.minimum(self.hi, o.hi))
    def join(self, o, k=.1): return union(self, o, k=k)

def smin(a, b, k):
    if k <= 0: return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * .25
def smax(a, b, k): return -smin(-a, -b, k)
def union(*s, k=0.):
    def f(P):
        d = s[0].f(P)
        for o in s[1:]: d = smin(d, o.f(P), k)
        return d
    return Shape(f, np.min([o.lo for o in s], 0) - k, np.max([o.hi for o in s], 0) + k)

# --- primitives -----------------------------------------------------------------------------
def ball(c, r): c = v3(c); return Shape(lambda P: _len(P - c) - r, c - r, c + r)
def egg(c, r):
    """Ellipsoid, r = (rx, ry, rz)."""
    c, r = v3(c), v3(r)
    def f(P):
        q = P - c; a = _len(q / r); b = _len(q / (r * r)); return np.where(b < 1e-6, -r.min(), a * (a - 1) / np.maximum(b, 1e-6))
    return Shape(f, c - r, c + r)
def box(c, size, r=.05):
    """Rounded box: centre, full size, edge radius."""
    c, h = v3(c), v3(size) / 2; r = min(r, float(h.min()) * .98)
    def f(P):
        q = np.abs(P - c) - (h - r); return _len(np.maximum(q, 0)) + np.minimum(q.max(1), 0) - r
    return Shape(f, c - h, c + h)
def cap(a, b, r1, r2=None):
    """Capsule from a to b; r2 gives a tapered limb."""
    a, b = v3(a), v3(b); r2 = r1 if r2 is None else r2; ba = b - a; L2 = float(ba @ ba) + 1e-9
    def f(P):
        q = P - a; t = clamp(q @ ba / L2, 0, 1); return _len(q - t[:, None] * ba) - (r1 + (r2 - r1) * t)
    m = max(r1, r2); return Shape(f, np.minimum(a, b) - m, np.maximum(a, b) + m)
def tube(pts, radii, k=None):
    """Smooth limb/horn/tentacle through points; radii one number or one per point."""
    n = len(pts); radii = [radii] * n if np.isscalar(radii) else list(radii)
    s = [cap(pts[i], pts[i + 1], radii[i], radii[i + 1]) for i in range(n - 1)]
    return union(*s, k=min(radii) * .5 if k is None else k)
def curve(pts, radii, n=10):
    """tube() through a Catmull-Rom curve: horns, tails, claws, straps."""
    p = np.asarray(pts, float); radii = np.full(len(p), radii, float) if np.isscalar(radii) else np.asarray(radii, float)
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); out, rr = [], []
    for u in np.linspace(0, len(p) - 1, n + 1):
        i = min(int(u), len(p) - 2); t = u - i; a, b, c, d = q[i], q[i + 1], q[i + 2], q[i + 3]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)); rr.append(radii[i] + (radii[i + 1] - radii[i]) * t)
    return tube(out, rr, k=0.02)
def cone(a, b, r1, r2=.02, r=.02):
    """Flat-ended cone/cylinder from a to b, edges rounded by r."""
    a, b = v3(a), v3(b); L = float(_len(b - a)); u = (b - a) / L; r1i, r2i, h = max(r1 - r, 1e-3), max(r2 - r, 1e-3), L / 2
    def f(P):
        q = P - (a + b) / 2; y = q @ u; x = np.sqrt(np.maximum((q * q).sum(1) - y * y, 0)); hh = h - r
        k2 = np.array([r2i - r1i, 2 * hh]); cax = x - np.minimum(x, np.where(y < 0, r1i, r2i)); cay = np.abs(y) - hh
        t = clamp(((r2i - x) * k2[0] + (hh - y) * k2[1]) / (k2 @ k2), 0, 1); cbx = x - r2i + k2[0] * t; cby = y - hh + k2[1] * t
        s = np.where((cbx < 0) & (cay < 0), -1, 1); return (s * np.sqrt(np.minimum(cax * cax + cay * cay, cbx * cbx + cby * cby)) - r).astype(F)
    m = max(r1, r2); return Shape(f, np.minimum(a, b) - m, np.maximum(a, b) + m)
def cyl(a, b, r, edge=.03): return cone(a, b, r, r, edge)
def ring(c, R, r, axis='y', squash=1.):
    """Torus around an axis; squash < 1 flattens it into a band along the axis direction."""
    c = v3(c); i = 'xyz'.index(axis); o = [j for j in range(3) if j != i]
    def f(P):
        q = P - c; return np.sqrt((np.sqrt(q[:, o[0]] ** 2 + q[:, o[1]] ** 2) - R) ** 2 + (q[:, i] / squash) ** 2) * min(1, squash) - r * min(1, squash)
    e = np.full(3, R + r); e[i] = r * max(1, squash); return Shape(f, c - e, c + e)
def prism(poly, z0, z1, r=.03, plane='xy'):
    """Extruded 2D polygon (list of points): blades, plates, shields, torn cloth, cleavers.
    plane 'xy' extrudes along z; 'zy' takes (z, y) points and extrudes along x; 'xz' extrudes along y."""
    p = np.asarray(poly, float); i, j, k = dict(xy=(0, 1, 2), zy=(2, 1, 0), xz=(0, 2, 1))[plane]
    def f(P):
        X = P[:, [i, j]]; d = ((X - p[0]) ** 2).sum(1); s = np.ones(len(X))
        for a in range(len(p)):
            b = a - 1; e = p[b] - p[a]; w = X - p[a]; t = clamp((w @ e) / (e @ e), 0, 1); q = w - t[:, None] * e; d = np.minimum(d, (q * q).sum(1))
            c1, c2, c3 = X[:, 1] >= p[a][1], X[:, 1] < p[b][1], e[0] * w[:, 1] > e[1] * w[:, 0]
            s = np.where((c1 & c2 & c3) | (~c1 & ~c2 & ~c3), -s, s)
        d2 = s * np.sqrt(d) + r; dz = np.abs(P[:, k] - (z0 + z1) / 2) - abs(z1 - z0) / 2 + r
        return (np.minimum(np.maximum(d2, dz), 0) + np.sqrt(np.maximum(d2, 0) ** 2 + np.maximum(dz, 0) ** 2) - r).astype(F)
    lo, hi = np.zeros(3), np.zeros(3); lo[[i, j]], hi[[i, j]] = p.min(0), p.max(0); lo[k], hi[k] = min(z0, z1), max(z0, z1); return Shape(f, lo, hi)
def half(n, d):
    """Half space: inside where P.n < d. Use with cut()/meet()."""
    n = v3(n) / np.linalg.norm(n); return Shape(lambda P: P @ n - d, (-99,) * 3, (99,) * 3)
def around(shape, n, c=(0, 0, 0), axis='y', start=0, sweep=360):
    """n copies turned around an axis through c."""
    out = []
    for i in range(n):
        a = start + sweep * i / n; out.append(shape.rot(**{'r' + axis: a}, about=c))
    return union(*out)

# --- patterns: functions P -> 0..1 (or -1..1 for noise) for displace() and paint() -----------
def _hash(i): 
    i = i.astype(np.int64); n = (i[..., 0] * 73856093) ^ (i[..., 1] * 19349663) ^ (i[..., 2] * 83492791); n = (n ^ (n >> 13)) * 1274126177 & 0x7fffffff
    return ((n ^ (n >> 16)) & 0xffff) / 65535.
def noise(freq=1., octaves=2, seed=0):
    """Smooth noise about -1..1."""
    def f(P):
        out, a, tot, q = 0, 1., 0, P * freq + seed * 17.3
        for _ in range(octaves):
            i = np.floor(q); t = q - i; t = t * t * (3 - 2 * t); r = 0
            for dx in (0, 1):
                for dy in (0, 1):
                    for dz in (0, 1):
                        w = (t[:, 0] if dx else 1 - t[:, 0]) * (t[:, 1] if dy else 1 - t[:, 1]) * (t[:, 2] if dz else 1 - t[:, 2]); r = r + w * _hash(i + (dx, dy, dz))
            out = out + a * (r * 2 - 1); tot += a * .7; a *= .5; q = q * 2.03 + 5.1
        return (out / tot).astype(F)
    return f
def voronoi(freq=1., seed=0):
    """(F1, F2-F1) cell distances. cracks() is built on it."""
    def f(P):
        q = P * freq + seed * 11.7; i = np.floor(q); a = np.full(len(P), 9.); b = a.copy()
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    c = i + (dx, dy, dz); o = np.stack([_hash(c), _hash(c + 57), _hash(c + 131)], -1); d = _len(c + o - q)
                    b = np.where(d < a, a, np.minimum(b, d)); a = np.minimum(a, d)
        return a, b - a
    return f
def cracks(freq=1., width=.08, seed=0):
    """1 on thin crack lines, 0 elsewhere. Rock, ice, lava, dried skin."""
    v = voronoi(freq, seed); return lambda P: clamp(1 - v(P)[1] / width, 0, 1)
def spots(freq=1., size=.3, seed=0):
    v = voronoi(freq, seed); return lambda P: clamp((size - v(P)[0]) * 8 + .5, 0, 1)
def stripes(freq=1., axis='y', duty=.5, wobble=.0):
    k = 'xyz'.index(axis); n = noise(1.5, 1, 3)
    def f(P): return clamp((np.sin((P[:, k] + (wobble * n(P) if wobble else 0)) * freq * 2 * np.pi) - np.cos(np.pi * duty)) * 4 + .5, 0, 1)
    return f
def grad(axis, a, b):
    """0 at coordinate a, 1 at coordinate b."""
    k = 'xyz'.index(axis); return lambda P: clamp((P[:, k] - a) / (b - a), 0, 1)
def both_masks(f, g): return lambda P: f(P) * g(P)
