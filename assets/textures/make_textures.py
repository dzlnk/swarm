"""Original tiling overlays (grey with alpha), tinted by the part colour underneath. python make_textures.py"""
import os, numpy as np
from PIL import Image
D = os.path.dirname(os.path.abspath(__file__)); N = 256


def save(name, light):
    """light: -1..1, darker or lighter than the part colour."""
    a = np.clip(np.abs(light), 0, 1); g = (light > 0) * 255
    Image.fromarray(np.dstack([g, g, g, a * 255]).astype('uint8')).save(os.path.join(D, name + '.png'), optimize=True)


    # opaque pair for a Roblox MaterialVariant: neutral colour map (tinted by Part.Color) and normal map
    c = np.clip(.88 * (1 + np.where(light > 0, light * .32, light)), 0, 1) * 255
    Image.fromarray(np.dstack([c] * 3).astype('uint8')).save(os.path.join(D, name + '_color.png'), optimize=True)


def normal(name, height, strength):
    gy, gx = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) / 2, (np.roll(height, -1, 1) - np.roll(height, 1, 1)) / 2
    n = np.dstack([-gx * strength, gy * strength, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    Image.fromarray(((n * .5 + .5) * 255).round().astype('uint8')).save(os.path.join(D, name + '_normal.png'), optimize=True)


def blur(a, n):
    for _ in range(n): a = (a + np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1)) / 5
    return a


# studs: 2 x 2 raised rounded squares per tile
y, x = np.mgrid[0:N, 0:N]; c = N // 2
u, v = (x % c) - c / 2 + .5, (y % c) - c / 2 + .5
q = np.maximum(np.abs(u) - 26, 0) ** 2 + np.maximum(np.abs(v) - 26, 0) ** 2
top = blur((q < 12 ** 2).astype(float), 6)
gy, gx = np.gradient(top)
edge = np.clip((gx + gy) * 5, -.42, .42)      # light from the top left, shade to the bottom right
shade = blur(np.roll((q < 12 ** 2).astype(float), (7, 7), (0, 1)), 14) * (1 - top)
save('studs', edge * .85 + top * .05 - shade * .13); normal('studs', top, 9)
# planks: 4 boards per tile with staggered joints
b = N // 4; r = np.random.default_rng(3); L = np.zeros((N, N))
for i in range(4):
    L[i * b:(i + 1) * b] += r.uniform(-.06, .06); L[i * b:i * b + 4] -= .3; L[i * b + 4:i * b + 8] += .12
    j = (i * 97 + 30) % N; L[i * b:(i + 1) * b, j:j + 4] -= .3
    for _ in range(5):
        k = i * b + r.integers(12, b - 6); s = r.integers(0, N); L[k:k + 2, np.arange(s, s + r.integers(40, 120)) % N] -= .1
save('planks', L); normal('planks', blur(L, 1), 5)
# tiles: 2 x 2 stone tiles with bevels and slightly different tones
L = np.zeros((N, N))
for i in range(2):
    for j in range(2):
        s = np.s_[i * c:(i + 1) * c, j * c:(j + 1) * c]; T = np.full((c, c), [[-.05, .05], [.06, -.03]][i][j])
        T[:5] += .16; T[:, :5] += .16; T[-5:] -= .16; T[:, -5:] -= .16; T[:2] = T[:, :2] = T[-2:] = T[:, -2:] = -.38; L[s] = T
save('tiles', L); normal('tiles', blur((L > -.3).astype(float), 3), 6)
