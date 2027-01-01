"""Effect textures (white with alpha, tinted in game) -> out/Vfx/*.png"""
import os
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as G
from kit import OUT
D = os.path.join(OUT, 'Vfx'); os.makedirs(D, exist_ok=True); rnd = np.random.default_rng(7)
def grid(n): a = (np.arange(n) + .5) / n * 2 - 1; x, y = np.meshgrid(a, a); return x, y, np.hypot(x, y), np.arctan2(y, x)
def save(name, a, lum=None):
    a = np.clip(a, 0, 1); l = np.ones_like(a) if lum is None else np.clip(lum, 0, 1); Image.fromarray((np.dstack([l, l, l, a]) * 255 + .5).astype(np.uint8), 'RGBA').save('%s/%s.png' % (D, name))
def noise(n, s, seed=0, wrap=True): a = G(np.random.default_rng(seed).standard_normal((n, n)), s, mode='wrap'); return a / a.std()
def arc(r, R, w, soft=.012): return np.clip((w - np.abs(r - R)) / soft + .5, 0, 1)
x, y, r, t = grid(512)
save('glow', np.exp(-(r * 2.6) ** 2) * np.clip((1 - r) * 4, 0, 1))
save('star', np.clip(.012 / (np.abs(x) + .012) * np.clip(1 - np.abs(y), 0, 1) ** 3 + .012 / (np.abs(y) + .012) * np.clip(1 - np.abs(x), 0, 1) ** 3 + np.exp(-(r * 6) ** 2), 0, 1) * np.clip((1 - r) * 5, 0, 1))
wob = noise(512, 9, 1); save('shock', (np.exp(-((r - .86 + .015 * wob) / .035) ** 2) + .55 * np.clip((r - .35) / .5, 0, 1) ** 3 * (r < .87) * (.75 + .25 * wob)) * np.clip((.985 - r) * 30, 0, 1))
# rune circle: rings, ticks and invented glyphs
a = arc(r, .95, .012) + arc(r, .90, .004) + arc(r, .70, .008) + arc(r, .40, .006) + arc(r, .90 - .03, .025) * (np.cos(t * 72) > .55)
for k in range(12):
    c = 2 * np.pi * k / 12; u, v = (x - .8 * np.cos(c)), (y - .8 * np.sin(c)); p, q = u * -np.sin(c) + v * np.cos(c), u * np.cos(c) + v * np.sin(c); g = rnd.integers(0, 2, (3, 2, 2)); L = lambda A, B: np.clip((.007 - np.hypot(p - A[0] - np.clip(((p - A[0]) * (B[0] - A[0]) + (q - A[1]) * (B[1] - A[1])) / ((B[0] - A[0]) ** 2 + (B[1] - A[1]) ** 2 + 1e-9), 0, 1) * (B[0] - A[0]), q - A[1] - np.clip(((p - A[0]) * (B[0] - A[0]) + (q - A[1]) * (B[1] - A[1])) / ((B[0] - A[0]) ** 2 + (B[1] - A[1]) ** 2 + 1e-9), 0, 1) * (B[1] - A[1]))) / .008 + .5, 0, 1)
    pts = [(-.045, -.05), (.045, -.05), (0, 0), (-.045, .05), (.045, .05), (0, .055), (0, -.055)]; o = rnd.permutation(7)[:5]
    for i in range(4): a = np.maximum(a, L(pts[o[i]], pts[o[i + 1]]))
for m, R in ((3, .70), (3, .70)):
    pass
for off in (0, np.pi / 3):
    for k in range(3):
        n = off + 2 * np.pi * k / 3; d = np.abs(x * np.cos(n) + y * np.sin(n) - .35); a = np.maximum(a, np.clip((.007 - d) / .008 + .5, 0, 1) * (r < .70))
save('rune', np.clip(a, 0, 1) + .35 * G(np.clip(a, 0, 1), 7))
# ground cracks
a = np.zeros((512, 512))
def crack(px, py, ang, w, n):
    global a
    for _ in range(n):
        ang += rnd.normal(0, .33); s = rnd.uniform(.03, .06); qx, qy = px + np.cos(ang) * s, py + np.sin(ang) * s; dx, dy = qx - px, qy - py; h = np.clip(((x - px) * dx + (y - py) * dy) / (dx * dx + dy * dy), 0, 1); a = np.maximum(a, np.clip((w - np.hypot(x - px - h * dx, y - py - h * dy)) / .006 + .5, 0, 1)); px, py = qx, qy; w *= .9
        if rnd.random() < .22 and n > 4: crack(px, py, ang + rnd.choice([-1, 1]) * rnd.uniform(.5, 1), w * .7, n // 2)
        if np.hypot(px, py) > .93: break
for k in range(11): crack(0, 0, 2 * np.pi * k / 11 + rnd.normal(0, .12), .03, 20)
save('crack', a + .45 * G(a, 9))
# slash crescent
rr = np.hypot(x, y - .0); a = np.clip((.95 - rr) * 12, 0, 1) * np.clip((np.hypot(x * .98, y + .22) - .78) * 5, 0, 1) * np.clip((y + .25) * 2.2, 0, 1); save('slash', a)
# beam: bright core, streaks, tileable along the length
n1 = G(rnd.standard_normal((256, 256)), (3, 26), mode='wrap'); n1 /= n1.std(); yy = np.abs((np.arange(256) + .5) / 128 - 1)[:, None]; save('beam', np.rot90(np.exp(-(yy * 5) ** 2) + np.exp(-(yy * 1.9) ** 2) * np.clip(.35 + .35 * n1, 0, 1) * np.clip((1 - yy) * 4, 0, 1)))  # turned: Roblox runs the picture's height along a Beam
# lightning, tileable
a = np.zeros((256, 1024)); X = np.arange(1024)
for amp, w, al in ((38, 3.2, 1), (60, 1.6, .6), (75, 1.2, .45)):
    f = sum(rnd.standard_normal() / k * np.sin(2 * np.pi * k * X / 1024 + rnd.uniform(0, 6.28)) for k in range(1, 60)); f = f / np.abs(f).max() * amp * np.sin(np.pi * X / 1024) ** .4; d = np.abs(np.arange(256)[:, None] - 128 - f[None]); a = np.maximum(a, al * np.clip(w - d + .5, 0, 1))
save('bolt', np.rot90(a + .7 * G(a, (6, 6), mode='wrap') * 2))
# 4x4 flipbooks
def flip(name, fn, n=256):
    O = np.zeros((n * 4, n * 4)); Lm = np.ones_like(O)
    for i in range(16): A, l = fn(i / 15.); O[i // 4 * n:i // 4 * n + n, i % 4 * n:i % 4 * n + n] = A; Lm[i // 4 * n:i // 4 * n + n, i % 4 * n:i % 4 * n + n] = l
    save(name, O, Lm)
X2, Y2, R2, T2 = grid(256); N1, N2, N3 = noise(256, 14, 3), noise(256, 6, 4), noise(256, 3, 5)
def flame(u):
    s = int(u * 256); n = np.roll(N1, -s, 0) * .6 + np.roll(N2, -2 * s, 0) * .3; h = (Y2 + 1) / 2; w = .62 * h ** .55 * (1 - h) ** .28 * 1.5; d = np.abs(X2 + .16 * n * (1 - h) * 1.6) / np.maximum(w, 1e-3); fade = np.sin(np.pi * np.clip(u * .9 + .1, 0, 1)) ** .6
    return np.clip((1 - d) * 2.4 - (1 - h) * .5 + .25 * n, 0, 1) * np.clip((1 - np.abs(Y2)) * 6, 0, 1) * np.clip((1 - np.abs(X2)) * 6, 0, 1) * fade, np.clip(.72 + .5 * (1 - d), 0, 1)
def smoke(u):
    n = np.roll(N1, int(u * 40), 1) * .55 + N2 * .35 + N3 * .15; R = .42 + .42 * u ** .6; d = R2 + .13 * n; a = np.clip((R - d) * (4.5 - 2.5 * u), 0, 1) * (1 - u) ** .7; a *= np.clip(1.25 - 1.7 * u * (n > .2 + .8 * (1 - u)), 0, 1); return a * np.clip((1 - R2) * 6, 0, 1), np.clip(.72 + .13 * n - .22 * Y2 * .8, .3, 1)
flip('flame', flame); flip('smoke', smoke)
# shard and ember
save('shard', np.clip((1 - np.abs(x) * 4.2 - np.abs(y + .1) * 1.05) * 24, 0, 1), .62 + .38 * (x > 0) + .25 * np.exp(-(x * 25) ** 2))
save('skull', np.clip(np.clip((.62 - np.hypot(x * .95, y + .12)) * 40, 0, 1) + np.clip((.30 - np.maximum(np.abs(x), np.abs(y - .52) * 1.3)) * 40, 0, 1), 0, 1) * (1 - np.clip((.17 - np.hypot(np.abs(x) - .25, (y + .02) * .9)) * 40, 0, 1)) * (1 - np.clip((.055 - np.abs(x) - np.abs(y - .28) * .4) * 60, 0, 1)) * (1 - np.clip((.02 - np.abs(np.abs(x) - .1)) * 60, 0, 1) * (y > .5)))
names = sorted(f for f in os.listdir(D) if f.endswith('.png')); W = Image.new('RGB', (256 * 6, 256 * ((len(names) + 5) // 6)), (40, 30, 60))
for i, f in enumerate(names): im = Image.open(D + '/' + f); im.thumbnail((250, 250)); W.paste(im, (i % 6 * 256, i // 6 * 256), im)
W.save('/tmp/v.png'); print(names)
