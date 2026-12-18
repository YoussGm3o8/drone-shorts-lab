"""Writes bird_body.obj (unit-length loft, smooth teardrop) and bird_wing.obj (tapered swept wing, span 1 along +y)."""
import numpy as np, sys
out = sys.argv[1] if len(sys.argv) > 1 else '.'
def write(path, V, F, N=None):
    with open(path, 'w') as f:
        for v in V: f.write('v %.5f %.5f %.5f\n' % tuple(v))
        if N is not None:
            for n in N: f.write('vn %.5f %.5f %.5f\n' % tuple(n))
            for a, b, c in F: f.write(f'f {a+1}//{a+1} {b+1}//{b+1} {c+1}//{c+1}\n')
        else:
            for a, b, c in F: f.write(f'f {a+1} {b+1} {c+1}\n')
# body: x from -0.5 (tail) to 0.5 (chest); radius profile
nx, nt = 28, 20
xs = np.linspace(-0.5, 0.5, nx)
u = (xs + 0.5)                        # 0 tail .. 1 chest
ry = 0.5 * np.sqrt(np.clip(np.sin(np.pi * np.clip(u, 0, 1) ** 0.75), 0, 1)) * (0.25 + 0.75 * np.clip(u * 1.6, 0, 1))
rz = ry * 0.95
V = []; N = []
for i, x in enumerate(xs):
    for j in range(nt):
        a = 2 * np.pi * j / nt; cy, sz = np.cos(a), np.sin(a)
        z_off = -0.06 * np.sin(np.pi * u[i])           # belly a bit lower
        V.append((x, ry[i] * cy, rz[i] * sz + z_off)); N.append((0, cy, sz))
V.append((-0.5, 0, 0)); N.append((-1, 0, 0)); V.append((0.5, 0, 0)); N.append((1, 0, 0))
F = []
for i in range(nx - 1):
    for j in range(nt):
        a = i * nt + j; b = i * nt + (j + 1) % nt; c = (i + 1) * nt + j; d = (i + 1) * nt + (j + 1) % nt
        F += [(a, c, b), (b, c, d)]
t0, t1 = len(V) - 2, len(V) - 1
for j in range(nt):
    F.append((t0, j, (j + 1) % nt)); F.append((t1, (nx - 1) * nt + (j + 1) % nt, (nx - 1) * nt + j))
write(f'{out}/bird_body.obj', V, F, N)
# wing: planform points (x forward, y span), two-sided thin plate
LE = [(0.35, 0.0), (0.38, 0.45), (0.15, 0.8), (-0.25, 1.0)]
TE = [(-0.65, 0.0), (-0.55, 0.45), (-0.5, 0.8), (-0.42, 1.0)]
V = []; F = []
for (xl, yl), (xt, yt) in zip(LE, TE):
    for zz in (0.02, -0.02): V.append((xl, yl, zz)); V.append((xt, yt, zz))
for k in range(len(LE) - 1):
    a = 4 * k; b = 4 * (k + 1)
    F += [(a, a + 1, b), (a + 1, b + 1, b)]                       # top
    F += [(a + 2, b + 2, a + 3), (a + 3, b + 2, b + 3)]           # bottom
    F += [(a, b, a + 2), (a + 2, b, b + 2), (a + 1, a + 3, b + 1), (a + 3, b + 3, b + 1)]  # edges
V = np.array(V, float)
with open(f'{out}/bird_wing.obj', 'w') as f:      # flat shading: one normal per face
    for v in V: f.write('v %.5f %.5f %.5f\n' % tuple(v))
    for a, b, c in F:
        n = np.cross(V[b] - V[a], V[c] - V[a]); n /= np.linalg.norm(n) + 1e-9; f.write('vn %.5f %.5f %.5f\n' % tuple(n))
    for k, (a, b, c) in enumerate(F): f.write(f'f {a+1}//{k+1} {b+1}//{k+1} {c+1}//{k+1}\n')
print('ok')
