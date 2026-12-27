# The countryside round the field: a patchwork of fields (land.png, 7168 m wide, alpha = wood) and a list of trees for hedges and woods (land.json)
import numpy as np, json, os
from PIL import Image; from scipy.spatial import cKDTree; from scipy.ndimage import gaussian_filter as gf, zoom
O = os.path.join(os.path.dirname(__file__), '../engine/tex/'); r = np.random.default_rng(21); N = 2048; S = 7168.; px = S / N
c = 215.; a0 = .31; K = 40; P = []
for i in range(-K//2, K//2):
    for j in range(-K//2, K//2): u, v = (i + .5*(j % 2) + r.uniform(-.28, .28)) * c * 1.35, (j + r.uniform(-.28, .28)) * c * .95; P.append((np.cos(a0)*u - np.sin(a0)*v, np.sin(a0)*u + np.cos(a0)*v))
P = np.array(P); T = cKDTree(P); y, x = np.mgrid[0:N, 0:N]; X = (x + .5) * px - S/2; Y = (y + .5) * px - S/2; w = lambda s, k: (lambda n: gf(n, s) / gf(n, s).std())(r.standard_normal((N, N))) * k
Xw, Yw = X + w(40, 9), Y + w(40, 9); d, k = T.query(np.stack([Xw.ravel(), Yw.ravel()], -1), k=2); i1, i2 = k[:, 0].reshape(N, N), k[:, 1].reshape(N, N)
A, B = P[i1], P[i2]; M = (A + B) / 2; n = B - A; n /= np.linalg.norm(n, axis=-1, keepdims=True); edge = np.abs((M[..., 0] - Xw) * n[..., 0] + (M[..., 1] - Yw) * n[..., 1])
R = np.hypot(P[:, 0], P[:, 1]); big = gf(r.standard_normal((64, 64)), 3); big = (big - big.mean()) / big.std(); wb = np.array([big[int(np.clip((q[1] + S/2) / S * 64, 0, 63)), int(np.clip((q[0] + S/2) / S * 64, 0, 63))] for q in P])
kind = r.choice(6, len(P), p=[.30, .20, .16, .12, .12, .10]); wood = ((wb > .55) & (r.random(len(P)) < .85)) | (r.random(len(P)) < .06); wood &= R > 420; kind[R < 400] = 0
col = np.array([[96, 116, 56], [128, 136, 72], [176, 158, 104], [150, 142, 86], [122, 100, 74], [82, 104, 48]], float); C = (col[kind] * r.uniform(.90, 1.08, (len(P), 1)))[i1]
# working lines of the tractor, soft patches
ang = r.uniform(0, np.pi, len(P)); u = X * np.cos(ang[i1]) + Y * np.sin(ang[i1]); tram = np.exp(-((((u / 21.) % 1) - .5) * 21 / 2.3) ** 2) * np.isin(kind, [2, 3, 4, 5])[i1]; fine = np.sin(u * 2*np.pi / 10.6) * np.isin(kind, [4, 5, 2])[i1]
C *= (1 - .16 * tram + .035 * fine + w(5, .045) + w(24, .055))[..., None]; m = w(60, 1.)[..., None] * 4; C += m * [1, .3, 0]
hedge = np.random.default_rng(3).random((len(P), len(P))) < .62; hs = hedge[np.minimum(i1, i2), np.maximum(i1, i2)]; h = np.exp(-(edge / 5.5) ** 2) * np.where(hs, .85, .30); C = C * (1 - h[..., None]) + np.array([52, 66, 32]) * h[..., None]
rd = np.random.default_rng(5).random((len(P), len(P))) < .10; rs = rd[np.minimum(i1, i2), np.maximum(i1, i2)]; q = np.exp(-(edge / 3.4) ** 2) * rs; C = C * (1 - q[..., None]) + np.array([150, 143, 130]) * q[..., None]
W = wood[i1]; al = gf(np.where(W & (edge > 5), 1., 0.), .8); im = np.concatenate([np.clip(C, 0, 255), al[..., None] * 255], -1).astype(np.uint8); Image.fromarray(im, 'RGBA').save(O + 'land.png')   # row 0 is south: loaded with flipY, so flip here
Image.fromarray(im[::-1], 'RGBA').save(O + 'land.png')
tr = []; at = lambda gx, gy: (int(np.clip((gy + S/2) / px, 0, N-1)), int(np.clip((gx + S/2) / px, 0, N-1)))
for step, r0, r1, sc in ((9.5, 0, 1050, 1.), (15, 1050, 1900, 1.35), (26, 1900, 3100, 1.9)):
    m = int(2 * r1 / step)
    for i in range(m):
        for j in range(m):
            gx, gy = -r1 + (i + r.uniform(-.1, 1.1)) * step, -r1 + (j + r.uniform(-.1, 1.1)) * step; q = np.hypot(gx, gy)
            if not r0 <= q < r1 or q < 330: continue
            a, b = at(gx, gy)
            if W[a, b]: s = big[int(a / N * 64), int(b / N * 64)]; L = int(r.choice([4, 5, 4, 0, 2])) if s > 1.15 else int(r.choice([0, 1, 2, 3, 0, 1, 4])); tr.append([gx, gy, sc * r.uniform(.8, 1.35), L])
            elif hs[a, b] and edge[a, b] < step * .30: tr.append([gx, gy, sc * r.uniform(.55, 1.15), int(r.choice([0, 1, 1, 0, 2, 3]))])
bs = []
for i in range(60000):
    q = 330 + 700 * r.random(); t = r.uniform(0, 6.2832); gx, gy = q * np.cos(t), q * np.sin(t); a, b = at(gx, gy)
    if hs[a, b] and edge[a, b] < 3.2 or (W[a, b] and edge[a, b] < 12): bs.append([gx, gy, r.uniform(.7, 1.5), int(r.integers(6, 8))])
fm = []
for t in range(4000):
    q = r.uniform(520, 2600); t = r.uniform(0, 6.2832); gx, gy = q * np.cos(t), q * np.sin(t); a, b = at(gx, gy)
    if len(fm) < 26 and not W[a, b] and 22 < edge[a, b] < 40 and all(np.hypot(gx - f[0], gy - f[1]) > 420 for f in fm): fm.append([round(gx, 1), round(gy, 1), round(float(r.uniform(0, 3.1)), 2)])
rd2 = lambda L: [[round(float(p[0]), 1), round(float(p[1]), 1), round(float(p[2]), 2), p[3]] for p in L]; json.dump({'trees': rd2(tr), 'bushes': rd2(bs), 'farms': fm}, open(O + 'land.json', 'w')); print('trees', len(tr), 'bushes', len(bs), 'farms', len(fm), 'wood %.2f' % W.mean())
