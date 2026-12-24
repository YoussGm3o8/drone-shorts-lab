"""Choreography for 100 drones: ground grid -> giant quadcopter with turning rotors -> heart that beats -> back to the grid. x east, y north, z up. plan(t) -> (100, 3)."""
import numpy as np
from scipy.optimize import linear_sum_assignment as lsa
N = 100; SP = 3.0; T = dict(up=6, a=20, b=50, c=66, d=86, e=104, end=112); Zc = 62.
grid = np.array([[(i - 4.5) * SP, (j - 4.5) * SP, 0] for j in range(10) for i in range(10)], float)
sm = lambda a, b, x: (lambda u: u * u * u * (u * (6 * u - 15) + 10))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
def rx(a): c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def ry(a): c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rz(a): c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def quad(t):
    'the giant drone in its own frame: 4 rings of 15 (turning), 4 arms of 7, body of 12'
    P = []; A = 25.0; R = 12.5; w = 6.5 * sm(T['a'], T['b'], t)
    for k in range(4):
        a = np.pi / 4 + k * np.pi / 2; c = np.array([np.cos(a), np.sin(a), 0]) * A; s = 1 if k % 2 else -1
        for i in range(15): b = i * 2 * np.pi / 15 + s * w; P.append(c + [R * np.cos(b), R * np.sin(b), 3.6])
        for i in range(7): P.append(c * (.30 + .70 * i / 6))
    for i in range(12): b = i * 2 * np.pi / 12; P.append([5.2 * np.cos(b) * 1.15, 5.2 * np.sin(b), -3.2])
    return np.array(P)
def quadw(t):
    u = t - T['a']; tilt = np.radians(52) - np.radians(20) * sm(4, 14, u) * (1 - sm(16, 26, u)); roll = np.radians(17) * np.sin(2 * np.pi * u / 15) * sm(0, 7, u) * (1 - sm(22, 29.5, u)); yaw = np.radians(10) + np.radians(50) * sm(3, 27, u)
    return quad(t) @ (rx(tilt) @ ry(roll) @ rz(yaw)).T + [10 * np.sin(2 * np.pi * u / 15) * sm(0, 7, u) * (1 - sm(22, 29.5, u)), 0, Zc + 4 * np.sin(2 * np.pi * u / 10) * sm(0, 7, u) * (1 - sm(22, 29.5, u))]
def _heart():
    'outline of 44 and an even fill of 56 (k-means on the inside)'
    a = np.linspace(0, 2 * np.pi, 4001); f = lambda a: np.array([16 * np.sin(a)**3, 13 * np.cos(a) - 5 * np.cos(2*a) - 2 * np.cos(3*a) - np.cos(4*a)]).T * 2.0; C = f(a); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; O = f(np.interp(np.arange(44) / 44 * L[-1], L, a))
    from matplotlib.path import Path as MP
    gx, gy = np.meshgrid(np.linspace(-34, 34, 170), np.linspace(-36, 28, 160)); Z = np.c_[gx.ravel(), gy.ravel()]; Z = Z[MP(C).contains_points(Z)]; rnd = np.random.default_rng(2); K = Z[rnd.choice(len(Z), 56, False)]
    for _ in range(60): A = np.vstack([K, O]); j = np.argmin(((Z[:, None] - A[None])**2).sum(2), 1); K = np.array([Z[j == i].mean(0) if (j == i).any() else K[i] for i in range(56)])
    P = np.vstack([O, K]); dist = np.min(np.linalg.norm(P[:, None] - C[None, ::20], axis=2), 1); return np.c_[P[:, 0], -np.minimum(dist, 9) * .5, P[:, 1] + 3]
HEART = _heart()
def heart(t):
    u = t - T['c']; b = 1 + .09 * np.sin(2 * np.pi * u / 5) * sm(1, 5, u) * (1 - sm(14, 19.5, u)); yaw = np.radians(26) * np.sin(2 * np.pi * u / 18) * sm(0, 6, u) * (1 - sm(13, 19.5, u)); return HEART * b @ rz(yaw).T + [0, 0, Zc]
hi = grid + [0, 0, 14]
i1 = lsa(np.linalg.norm(hi[:, None] - quadw(T['a'])[None], axis=2)**2)[1]
i2 = lsa(np.linalg.norm(quadw(T['b'])[i1][:, None] - heart(T['c'])[None], axis=2)**2)[1]
i3 = lsa(np.linalg.norm(heart(T['d'])[i2][:, None] - hi[None], axis=2)**2)[1]     # every drone lands on the nearest free spot
def bumps(A, B, n=60):
    'side steps (m) that keep the drones apart while they swap places'
    rnd = np.random.default_rng(1); b = np.zeros(N); kk = np.linspace(0.03, .97, 41); K = sm(0, 1, kk)[:, None, None]; Q = A[None] * (1 - K) + B[None] * K; S2 = np.sin(np.pi * sm(0, 1, kk))[:, None]**2
    ax = np.array([0, 1, 0]); 
    def dmin(i, bi): q = Q[:, i] + ax * (S2 * bi); o = Q + ax * (S2 * b)[..., None]; d = np.linalg.norm(o - q[:, None], axis=2); d[:, i] = 99; return d.min()
    for it in range(n):
        d = np.array([dmin(i, b[i]) for i in range(N)]); j = np.argsort(d)[:12]
        if d.min() > 2.6: break
        for i in j: c = np.r_[b[i], rnd.uniform(-9, 9, 14)]; b[i] = c[int(np.argmax([dmin(i, x) - .02 * abs(x) for x in c]))]
    return b
b1, b2, b3 = (bumps(A, B) for A, B in ((hi, quadw(T['a'])[i1]), (quadw(T['b'])[i1], heart(T['c'])[i2]), (heart(T['d'])[i2], hi[i3])))
def go(A, B, b, a, c, t): u = (t - a) / (c - a); k = float(sm(0, 1, u)); return A * (1 - k) + B * k + np.array([0, 1, 0]) * (b * np.sin(np.pi * k)**2)[:, None]
def plan(t):
    if t < T['up']: return grid + [0, 0, 14 * float(sm(0, T['up'], t))]
    if t < T['a']: return go(hi, quadw(T['a'])[i1], b1, T['up'], T['a'], t)
    if t < T['b']: return quadw(t)[i1]
    if t < T['c']: return go(quadw(T['b'])[i1], heart(T['c'])[i2], b2, T['b'], T['c'], t)
    if t < T['d']: return heart(t)[i2]
    if t < T['e']: return go(heart(T['d'])[i2], hi[i3], b3, T['d'], T['e'], t)
    return grid[i3] + [0, 0, 14 - 12.5 * float(sm(T['e'], T['end'], t))]
def pva(i, t, h=.1): a, b, c = plan(t - h)[i], plan(t)[i], plan(t + h)[i]; return b, (c - a) / 2 / h, (c - 2 * b + a) / h / h
if __name__ == '__main__':
    from scipy.spatial.distance import pdist
    tt = np.arange(0, T['end'], .1); Q = np.array([plan(t) for t in tt]); V = np.linalg.norm(np.diff(Q, axis=0), axis=2) / .1; A = np.linalg.norm(np.diff(Q, 2, axis=0), axis=2) / .01
    d = [pdist(q).min() for q in Q]; print('min separation %.2f at %.1f' % (min(d), tt[int(np.argmin(d))]), 'per phase', [round(min(x for x, t in zip(d, tt) if a <= t < b), 2) for a, b in zip([0, 6, 20, 50, 64, 84, 100], [6, 20, 50, 64, 84, 100, 108])]); print('vmax %.1f amax %.1f zmin %.1f' % (V.max(), A.max(), Q[80:-80, :, 2].min()))
