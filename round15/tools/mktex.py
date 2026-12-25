# Tiling detail textures, from two CC0 photos that ship with scikit-image (grass, gravel) plus generated patterns.
# Each file: R = brightness, G = variation, B,A = surface normal x,y (0.5 = flat)
import os, numpy as np, skimage
from PIL import Image
from scipy.ndimage import gaussian_filter as gf, map_coordinates, zoom
D = os.path.dirname(skimage.__file__) + '/data/'; O = os.path.join(os.path.dirname(__file__), '../engine/tex/'); rng = np.random.default_rng(4)
load = lambda n: np.asarray(Image.open(D + n).convert('L'), float) / 255
def flat(a, s=70): m = gf(a, s, mode='reflect'); return a - m + a.mean()
def noise(n, f, seed, octv=5):  # tiling value fbm
    r = np.random.default_rng(seed); out = np.zeros((n, n)); amp = 1; t = 0
    for k in range(octv):
        g = f * 2 ** k
        if g > n // 2: break
        v = r.random((g, g)); y, x = np.mgrid[0:n, 0:n] * g / n; i, j = y.astype(int), x.astype(int); u, w = y - i, x - j; u = u*u*(3-2*u); w = w*w*(3-2*w); q = lambda a, b: v[a % g, b % g]
        out += amp * ((q(i, j)*(1-w) + q(i, j+1)*w)*(1-u) + (q(i+1, j)*(1-w) + q(i+1, j+1)*w)*u); t += amp; amp *= .5
    out /= t; return (out - out.min()) / (out.max() - out.min())
def quilt(src, n, size, count, scale=(1, 1), soft=.32):  # soft edged, rotated patches of the photo, kept at full contrast
    H = src.shape[0]; acc = np.zeros((n, n)); wt = np.full((n, n), 1e-6); w2 = acc.copy(); mean = src.mean(); hue = acc.copy(); s = size // 2; yy, xx = np.mgrid[-s:s, -s:s]
    g = int(np.ceil(np.sqrt(count))); pts = [((i + rng.random()) * n / g, (j + rng.random()) * n / g) for i in range(g) for j in range(g)]; rng.shuffle(pts)
    for cy, cx in pts:
        a = rng.random() * 6.28; sc = rng.uniform(*scale); rr = s * sc * 1.42; m = max(0, H / 2 - rr); oy, ox = H/2 + rng.uniform(-m, m), H/2 + rng.uniform(-m, m); fl = rng.choice([-1, 1])
        Y = oy + sc * (np.cos(a) * yy + np.sin(a) * xx * fl); X = ox + sc * (-np.sin(a) * yy + np.cos(a) * xx * fl); p = map_coordinates(src, [Y, X], order=1, mode='reflect')
        d = np.hypot(yy, xx) / s + .10 * (noise_p(yy + cy, xx + cx)); w = np.clip((1 - d) / soft, 0, 1) ** 2 * (3 - 2 * np.clip((1 - d) / soft, 0, 1)); w = w ** 3
        I = (yy + int(cy)) % n; J = (xx + int(cx)) % n; np.add.at(acc, (I, J), w * (p - mean)); np.add.at(wt, (I, J), w); np.add.at(w2, (I, J), w * w); np.add.at(hue, (I, J), w * rng.random())
    return mean + acc / np.sqrt(np.maximum(w2, 1e-9)) * np.clip(wt * 4, 0, 1), hue / wt
_np = None
def noise_p(y, x):
    global _np
    if _np is None: _np = noise(512, 16, 9, 4) * 2 - 1
    return _np[y.astype(int) % 512, x.astype(int) % 512]
def normal(h, k): gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k; gy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) * k; z = 1 / np.sqrt(1 + gx*gx + gy*gy); return .5 - .5 * gx * z, .5 - .5 * gy * z   # y up (flipY)
def save(name, r, g, nx, ny): Image.fromarray((np.clip(np.stack([r, g, nx, ny], -1), 0, 1) * 255 + .5).astype(np.uint8), 'RGBA').save(O + name + '.png'); print(name, r.shape, 'mean %.2f sd %.2f' % (r.mean(), r.std()))
norm = lambda a, m=.5, s=.17: np.clip(m + (a - a.mean()) / a.std() * s, 0, 1)
tile = lambda f: (lambda a: gf(a, f, mode='wrap'))
if __name__ == '__main__':
    n = 2048; G = flat(load('grass.png')); a, hue = quilt(G, n, 420, 170); b = norm(a, .48, .18); hv = .55 * hue + .45 * noise(n, 24, 3, 5); nx, ny = normal(gf(b, .9, mode='wrap'), 2.2); save('grass', b, norm(hv, .5, .2), nx, ny)
    V = flat(load('gravel.png')); n = 1024; small = np.asarray(Image.fromarray((V * 255).astype(np.uint8)).resize((150, 150), Image.LANCZOS), float) / 255; small = np.tile(small, (4, 4)); a, _ = quilt(small, n, 260, 120, scale=(.8, 1.1)); fine = rng.standard_normal((n, n)); fine = gf(fine, .8, mode='wrap'); fine /= fine.std()
    st = norm(a, .5, .13) + fine * .035; cr = noise(n, 5, 21, 6); crack = np.exp(-((cr - .5) / .0035) ** 2) * (noise(n, 3, 8, 3) > .48); hgt = st - crack * .5; nx, ny = normal(gf(hgt, .7, mode='wrap'), 2.4); save('asphalt', np.clip(st - crack * .28, 0, 1), crack, nx, ny)
    a, h = quilt(np.tile(np.asarray(Image.fromarray((V * 255).astype(np.uint8)).resize((230, 230), Image.LANCZOS), float) / 255, (3, 3)), n, 300, 90, scale=(.7, 1.2)); m = noise(n, 9, 5, 6); peb = np.clip((norm(a, .5, .2) - .55) * 2.2, 0, 1) * (noise(n, 12, 6, 4) > .52); soil = .42 + .32 * (m - .5) + fine * .05; r = soil * (1 - peb) + peb * (.4 + norm(a, .5, .2) * .5); nx, ny = normal(gf(r, .9, mode='wrap'), 2.6); save('dirt', r, peb, nx, ny)
    n = 512; Image.fromarray((np.stack([norm(noise(n, 4, 31, 7), .5, .2), norm(noise(n, 8, 32, 6), .5, .2), norm(noise(n, 16, 33, 5), .5, .2), norm(noise(n, 48, 34, 4), .5, .2)], -1) * 255).astype(np.uint8), 'RGBA').save(O + 'noise.png')
    # carbon 2x2 twill, 8 threads per tile side
    n = 512; t = 8; y, x = np.mgrid[0:n, 0:n] / n * t; i, j = np.floor(y), np.floor(x); u, v = y - i, x - j; over = ((i + j) % 4) < 2; along = np.where(over, v, u); acr = np.where(over, u, v); q = np.where(over, (i + j) % 2, (i + j) % 2); L = (along + np.where((i + j) % 2 < 1, 0, 1)) / 2; prof = np.sin(np.pi * np.clip(acr, 0, 1)) ** .5; bend = np.sin(np.pi * L); fib = gf(rng.standard_normal((n, n)), (0, 6), mode='wrap'); fib2 = gf(rng.standard_normal((n, n)), (6, 0), mode='wrap'); f = np.where(over, fib / fib.std(), fib2 / fib2.std()); hgt = prof * .5 + bend * .5; nx, ny = normal(hgt * 1.4, 1.2); nx = np.where(over, .5 + (nx - .5) * 1.0, nx); save('carbon', np.clip(.35 + .35 * hgt * 1 + f * .05, 0, 1), over * .8 + .1, nx, ny)
    # expanded foam: packed beads, and film covering with faint wrinkles
    n = 1024; c = 44; p = np.array([((a + rng.uniform(.1, .9)) / c, (b + rng.uniform(.1, .9)) / c) for a in range(c) for b in range(c)]); from scipy.spatial import cKDTree; tr = cKDTree(p % 1, boxsize=1); y, x = np.mgrid[0:n, 0:n] / n; d, _ = tr.query(np.stack([y.ravel(), x.ravel()], -1), k=2); e = ((d[:, 1] - d[:, 0]) * c).reshape(n, n); bead = np.clip(e / .35, 0, 1); bead = bead * (2 - bead); nx, ny = normal(gf(bead, 1.5, mode='wrap'), 3.0); save('foam', .72 + .2 * bead + fine * .02, noise(n, 6, 12, 5), nx, ny)
