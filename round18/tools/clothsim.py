"""The look of the tablecloth: a sheet of particles whose front hem is tied to a rod that moves the way the rope pulled it (runs/<tag>/phys.npy).
python tools/clothsim.py cloth0|cloth1 <seconds> -> data/<tag>_cloth.bin (int16, millimetres / 2) and data/<tag>_cloth.json"""
import sys, json, numpy as np; tag, DUR = sys.argv[1], float(sys.argv[2]); TOP, TL, OV, SD, HW = .76, 2.4, .30, .24, .45
P = np.load(f'runs/{tag}/phys.npy'); t = P[:, 0]; pull = P[:, 41]; j = np.where(pull > .002)[0][0]; T0 = t[j]; h = .036
nx, ny = int(round((TL+OV)/h))+1, int(round(2*(HW+SD)/h))+1; N = nx*ny; gx = -np.arange(nx)*(TL+OV)/(nx-1); gy = np.linspace(-HW-SD, HW+SD, ny); hx, hy = (TL+OV)/(nx-1), gy[1]-gy[0]; X0, Y0 = np.meshgrid(gx, gy, indexing='ij'); I = np.arange(N).reshape(nx, ny)
rod = lambda s: np.array([np.interp(T0+s, t, P[:, 34]), np.interp(T0+s, t, P[:, 35]), max(.03, -np.interp(T0+s, t, P[:, 36])+.004)])
vd = lambda s: np.array([np.interp(T0+s, t, P[:, 1]), np.interp(T0+s, t, P[:, 2]), -np.interp(T0+s, t, P[:, 3])])
x = np.stack([X0, Y0, np.full_like(X0, TOP+.004)], -1)
ov = np.maximum(np.abs(Y0)-HW, 0); x[..., 1] -= np.sign(Y0)*ov*.93; x[..., 2] -= ov*.98; bk = np.maximum(-X0-TL, 0); x[..., 0] += bk*.93; x[..., 2] -= bk*.98; x = x.reshape(-1, 3); v = np.zeros_like(x); w = np.ones(N); w[I[0]] = 0
C = []
def fam(A, B, L, k):
    A, B = A.ravel(), B.ravel(); C.append((A, B, L, k))
for s in (0, 1): fam(I[s:-1:2], I[s+1::2], hx, 1.); fam(I[:, s:-1:2], I[:, s+1::2], hy, 1.)
dg = np.hypot(hx, hy)
for s in (0, 1): fam(I[s:-1:2, :-1], I[s+1::2, 1:], dg, .35); fam(I[s:-1:2, 1:], I[s+1::2, :-1], dg, .35)
for s in (0, 1, 2, 3):
    A = np.array([i for i in range(nx-2) if i % 4 == s]); fam(I[A], I[A+2], 2*hx, .06); A = np.array([i for i in range(ny-2) if i % 4 == s]); fam(I[:, A], I[:, A+2], 2*hy, .06)
g = np.array([0, 0, -9.81]); R = .02; EPS = .004
def col(x, xo, s):
    # table top as a box with slightly round edges
    c = np.array([-TL/2, 0, TOP-.02]); b = np.array([TL/2, HW, .02])-.012; d = x-c; q = np.abs(d)-b; m = np.maximum(q, 0); L = np.linalg.norm(m, axis=1); r = .012+EPS
    o = (L < r) & (L > 1e-9); n = np.sign(d[o])*m[o]/L[o][:, None]; pen = (r-L[o])[:, None]; x[o] += n*pen; dx = x[o]-xo[o]; dn = (dx*n).sum(1)[:, None]*n; x[o] -= (dx-dn)*np.minimum(1, .18*pen/(np.linalg.norm(dx-dn, axis=1)[:, None]+1e-9))
    ins = L <= 1e-9; x[ins, 2] = TOP+EPS
    f = x[:, 2] < .012; x[f, 2] = .012; x[f, :2] -= (x[f, :2]-xo[f, :2])*.25
dt = 1/2400; out, tt = [], []; k0 = -int(.25/dt); nxt = -.05; rw = (gy-gy.mean())
for k in range(k0, int(DUR/dt)):
    s = k*dt; c = rod(max(s, 0)); d = vd(max(s, 0))-c; u = d/np.linalg.norm(d); fwd = np.array([u[0], u[1], 0]); fwd /= np.linalg.norm(fwd)+1e-9; sd = np.array([-fwd[1], fwd[0], 0]) if s > .3 else np.array([0, 1., 0])
    # air: each bit of cloth is pushed along its own normal
    if k % 4 == 0:
        Q = x.reshape(nx, ny, 3); V_ = v.reshape(nx, ny, 3); a = np.gradient(Q, axis=0); b = np.gradient(Q, axis=1); n = np.cross(a, b); ar = np.linalg.norm(n, axis=-1, keepdims=True)+1e-9; n /= ar; wv = V_-np.array([0, 0, 0]); vn = (wv*n).sum(-1, keepdims=True); fa = (-.6*1.2*np.abs(vn)*vn*n-.02*wv*np.linalg.norm(wv, axis=-1, keepdims=True))/.20; fa = np.clip(fa, -400, 400).reshape(-1, 3)
    xo = x.copy(); v += (g+fa)*dt; v *= .9998; x = x+v*dt
    tuck = np.maximum(np.abs(rw)-HW, 0); rr = np.sign(rw)*np.minimum(np.abs(rw), HW); hem = c+rr[:, None]*sd; hem[:, 2] -= tuck*.98; x[I[0]] = hem
    for A, B, L, kk in C:
        d = x[B]-x[A]; l = np.linalg.norm(d, axis=1); ws = w[A]+w[B]; m = ws > 0; cc = np.where(m, kk*(l-L)/(l*np.maximum(ws, 1e-9)), 0)
        if kk < .2: cc = np.where(l < L, cc, 0)
        d *= cc[:, None]; x[A] += d*w[A][:, None]; x[B] -= d*w[B][:, None]
    col(x, xo, s); v = (x-xo)/dt; sp = np.linalg.norm(v, axis=1); f = sp > 40; v[f] *= (40/sp[f])[:, None]
    if s < -.02: v *= .98
    if s >= nxt: out.append(np.round(x*500).astype(np.int16)); tt.append(round(s, 4)); nxt = s+(1/240 if s < .5 else 1/60)
A = np.array(out); A.tofile(f'data/{tag}_cloth.bin'); json.dump(dict(nx=nx, ny=ny, t=tt, u=float(TL+OV), w=float(2*(HW+SD))), open(f'data/{tag}_cloth.json', 'w')); Q = A/500.; print(tag, A.shape, [(tt[i], Q[i, :, 0].min().round(2), Q[i, :, 0].max().round(2), Q[i, :, 2].min().round(2), Q[i, :, 2].max().round(2)) for i in range(0, len(tt), max(1, len(tt)//12))])
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; fig = plt.figure(figsize=(16, 8))
for i, s in enumerate((0, .06, .12, .18, .3, .6, 1., min(DUR-.05, 2.5))):
    q = Q[min(np.searchsorted(tt, s), len(tt)-1)].reshape(nx, ny, 3); ax = fig.add_subplot(2, 4, i+1, projection='3d'); ax.plot_surface(q[..., 0], q[..., 1], q[..., 2], rstride=2, cstride=2, color='#ddd', edgecolor='#666', lw=.2); m = q.reshape(-1, 3).mean(0); ax.set_xlim(m[0]-1.4, m[0]+1.4); ax.set_ylim(-1.4, 1.4); ax.set_zlim(0, 2.8); ax.view_init(18, -70); ax.set_title(f'{s}')
fig.tight_layout(); fig.savefig(f'/tmp/{tag}.png', dpi=60)
