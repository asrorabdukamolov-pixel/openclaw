"""Seamless material textures (albedo multipliers + normal maps). Usage: textures.py OUT_DIR"""
import sys, numpy as np
from PIL import Image
out = sys.argv[1]; rng = np.random.default_rng(7)

def noise(h, w, sy, sx):
    """Periodic noise; sy/sx are feature sizes in px."""
    f = np.fft.fft2(rng.standard_normal((h, w)))
    y = np.fft.fftfreq(h)[:, None]; x = np.fft.fftfreq(w)[None]
    n = np.fft.ifft2(f * np.exp(-2 * (np.pi ** 2) * ((y * sy) ** 2 + (x * sx) ** 2))).real
    return n / n.std()

def save(n, a, q=82): Image.fromarray((np.clip(a, 0, 1) * 255).astype('uint8')).save(f'{out}/{n}.webp', quality=q, method=6)
def normal(n, h, k, q=88):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * k
    v = np.stack([-dx, dy, np.ones_like(h)], -1); save(n, v / np.linalg.norm(v, axis=-1, keepdims=True) * .5 + .5, q)

def grain(h, w):
    warp = noise(h, w, 60, 320) * 1.2
    y = np.arange(h)[:, None] / h * 9
    rings = np.sin(2 * np.pi * (y + warp * .55))
    return .5 * rings * .5 + noise(h, w, 1.1, 60) * .34 + noise(h, w, 10, 200) * .3, noise(h, w, .7, 16)

g, pores = grain(512, 1024)
t = 1 + g * .085 - np.clip(pores - 1.3, 0, 2) * .11
save('wood', np.stack([t, t * .985 + .005, t * .96 + .01], -1) * .8)
normal('wood_n', g * .12 - np.clip(pores - 1.2, 0, 2) * .5, .35)

# floor: 8 planks across 1.6 m, staggered, 2.4 m long tile
H, W = 1024, 1536; g, pores = grain(H, W); im = np.zeros((H, W, 3)); ht = np.zeros((H, W)); n = 8; ph = H // n
for i in range(n):
    cut = int(rng.integers(0, W)); ys = slice(i * ph, (i + 1) * ph)
    for a, b in ((0, W // 2), (W // 2, W)):
        xs = (np.arange(a, b) + cut) % W; src = (xs + int(rng.integers(W))) % W; sy = (np.arange(ph) + int(rng.integers(H))) % H
        gg = g[np.ix_(sy, src)]; pp = np.clip(pores[np.ix_(sy, src)] - 1.3, 0, 2)
        tone = 1 + rng.normal(0, .055); warm = rng.normal(0, .012); v = tone * (1 + gg * .07 - pp * .1)
        im[np.ix_(np.arange(i * ph, (i + 1) * ph), xs)] = np.stack([v * (1 + warm), v, v * (1 - warm * 1.5)], -1)
        for e in (0, 1): im[ys, (b - 1 + cut - e) % W] *= .6; ht[ys, (b - 1 + cut - e) % W] = -1
    im[i * ph:i * ph + 2] *= .6; ht[i * ph:i * ph + 2] = -1
save('floor', im * .8, 80)

# plain weave, 16 x 16 threads
N = 512; y, x = np.mgrid[0:N, 0:N] / N * 16; w = ((np.floor(x) + np.floor(y)) % 2) > 0
fx, fy = x % 1 - .5, y % 1 - .5
h = np.where(w, np.cos(fy * np.pi) * (.55 + .45 * np.cos(fx * np.pi)), np.cos(fx * np.pi) * (.55 + .45 * np.cos(fy * np.pi)))
fib = np.where(w, noise(N, N, .8, 7), noise(N, N, 7, .8)); slub = np.where(w, noise(N, N, 6, 90), noise(N, N, 90, 6))
h = h * .9 + fib * .09; s = .74 + h * .27 + slub * .035 + fib * .02
save('weave', np.repeat((s * .8)[..., None], 3, 2)); normal('weave_n', h, 2.2)

# boucle
b = np.abs(noise(N, N, 5, 5)); b2 = np.abs(noise(N, N, 2.4, 2.4)); h = 1 - np.clip(b * .8, 0, 1) * .7 + b2 * .12
save('boucle', np.repeat(((.8 + h * .2) * .8)[..., None], 3, 2)); normal('boucle_n', h, 2.6)

# marble
v = 1 - np.exp(-np.abs(noise(N, N, 50, 50) + .35 * noise(N, N, 9, 9)) * 9); c = 1 + noise(N, N, 40, 40) * .02
m = (.78 + .22 * v) * c; save('marble', np.stack([m, m * .995, m * .985], -1) * .85)

# rug: looped pile with soft broken lines
h = np.abs(np.sin(np.arange(N) / N * np.pi * 32))[:, None] * np.ones((1, N)) + noise(N, N, 1.5, 3) * .18
save('rug', np.repeat(((.76 + h * .22 + noise(N, N, 20, 40) * .02) * .8)[..., None], 3, 2)); normal('rug_n', h, 1.6)

# square tiles, 4 x 4 per repeat
y, x = np.mgrid[0:N, 0:N] % 128; g_ = np.minimum(np.minimum(x, 127 - x), np.minimum(y, 127 - y)); tone = np.repeat(np.repeat(rng.normal(1, .012, (4, 4)), 128, 0), 128, 1)
save('tile', np.repeat((np.where(g_ < 1, .8, 1.) * tone * .8)[..., None], 3, 2)); normal('tile_n', np.clip(g_, 0, 3) / 3., 1.2)
