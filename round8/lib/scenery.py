"""Round 8 scenery pieces (render worlds only): distant hill rings, fields, fences, hay bales, roads, water, ice."""
import math
from pathlib import Path
import numpy as np
import sim
from sim import mat, TEX, W

MESH = W / 'assets' / 'mesh' / 'r8'; MESH.mkdir(parents=True, exist_ok=True)

def tex_mat(tex, col=(1, 1, 1), rough=0.95, metal=0.0, spec=0.03):
    r, g, b = col
    return (f'<material><diffuse>{r} {g} {b} 1</diffuse><ambient>{r} {g} {b} 1</ambient><specular>{spec} {spec} {spec} 1</specular>'
            f'<pbr><metal><albedo_map>{TEX}/{tex}</albedo_map><roughness>{rough}</roughness><metalness>{metal}</metalness></metal></pbr></material>')

def grid_obj(path, X, Y, Z, uv_scale=12.0):
    nx, ny = X.shape
    gx, gy = np.gradient(Z, axis=0), np.gradient(Z, axis=1)
    dx = np.gradient(X, axis=0); dy = np.gradient(Y, axis=1)
    N = np.dstack([-gx / np.where(np.abs(dx) < 1e-6, 1, dx), -gy / np.where(np.abs(dy) < 1e-6, 1, dy), np.ones_like(Z)])
    N /= np.linalg.norm(N, axis=2, keepdims=True)
    with open(path, 'w') as f:
        for i in range(nx):
            for j in range(ny): f.write(f'v {X[i,j]:.2f} {Y[i,j]:.2f} {Z[i,j]:.3f}\n')
        for i in range(nx):
            for j in range(ny): f.write(f'vt {X[i,j]/uv_scale:.3f} {Y[i,j]/uv_scale:.3f}\n')
        for i in range(nx):
            for j in range(ny): f.write(f'vn {N[i,j,0]:.4f} {N[i,j,1]:.4f} {N[i,j,2]:.4f}\n')
        for i in range(nx - 1):
            for j in range(ny - 1):
                a = i * ny + j + 1; b = (i + 1) * ny + j + 1; c = (i + 1) * ny + j + 2; d = i * ny + j + 2
                f.write(f'f {a}/{a}/{a} {b}/{b}/{b} {c}/{c}/{c}\nf {a}/{a}/{a} {c}/{c}/{c} {d}/{d}/{d}\n')
    return str(path)

def _fbm(x, y, seed, oct=4):
    rng = np.random.default_rng(seed); out = np.zeros_like(x)
    for o in range(oct):
        f = 2 ** o; ph = rng.uniform(0, 6.28, 4)
        out += (np.sin(x * 0.011 * f + ph[0]) * np.cos(y * 0.013 * f + ph[1]) + 0.5 * np.sin((x + y) * 0.007 * f + ph[2])) / f
    return out

def terrain(name, seed=1, r_flat=120.0, r_out=900.0, hmax=45.0, tex='grass.png', col=(1, 1, 1), step=None, flat_z=0.0, shape=None, uv=18):
    """polar terrain: flat inside r_flat (the ground plane shows there), rising rolling hills outside."""
    rs = np.r_[np.linspace(r_flat * 0.9, r_flat * 1.6, 8), np.geomspace(r_flat * 1.7, r_out, 26)]
    th = np.linspace(0, 2 * math.pi, 181)
    Rr, T = np.meshgrid(rs, th, indexing='ij')
    X = Rr * np.cos(T); Y = Rr * np.sin(T)
    rise = np.clip((Rr - r_flat) / (r_flat * 1.5), 0, 1) ** 1.6
    n = _fbm(X, Y, seed) * 0.5 + 0.5
    Z = flat_z - 0.3 + rise * hmax * (0.35 + 0.9 * n) * (shape(T) if shape else 1)
    p = grid_obj(MESH / f'{name}.obj', X, Y, Z, uv_scale=uv)
    return (f'<model name="{name}"><static>true</static><link name="l"><visual name="v"><cast_shadows>false</cast_shadows>'
            f'<geometry><mesh><uri>{p}</uri></mesh></geometry>{tex_mat(tex, col)}</visual></link></model>')

def ground(tex='grass.png', size=800, col=(1, 1, 1), name='ground', z=0.0, uv=12.0):
    p = MESH / f'plane_{int(size)}_{int(uv)}.obj'
    if not p.exists():
        h = size / 2; k = size / uv
        p.write_text(f'v {-h} {-h} 0\nv {h} {-h} 0\nv {h} {h} 0\nv {-h} {h} 0\nvt 0 0\nvt {k} 0\nvt {k} {k}\nvt 0 {k}\nvn 0 0 1\nf 1/1/1 2/2/1 3/3/1\nf 1/1/1 3/3/1 4/4/1\n')
    return (f'<model name="{name}"><static>true</static><pose>0 0 {z} 0 0 0</pose><link name="l"><visual name="v"><cast_shadows>false</cast_shadows>'
            f'<geometry><mesh><uri>{p}</uri></mesh></geometry>{tex_mat(tex, col)}</visual></link></model>')

def hay_bale(name, x, y, yaw=0.0, r=0.75, L=1.2):
    g = f'<geometry><cylinder><radius>{r}</radius><length>{L}</length></cylinder></geometry>'
    return (f'<model name="{name}"><static>true</static><pose>{x} {y} {r} 1.5708 0 {yaw}</pose><link name="l">'
            f'<visual name="v">{g}{mat((0.78, 0.62, 0.32), rough=0.95)}</visual>'
            f'<visual name="e"><pose>0 0 0 0 0 0</pose><geometry><cylinder><radius>{r*0.985}</radius><length>{L+0.01}</length></cylinder></geometry>{mat((0.62, 0.48, 0.24), rough=1.0)}</visual>'
            f'</link></model>')

def fence(name, p0, p1, spacing=3.0, h=1.2, col=(0.42, 0.32, 0.22)):
    p0 = np.array(p0, float); p1 = np.array(p1, float); L = np.linalg.norm(p1 - p0); n = max(2, int(L / spacing) + 1)
    yaw = math.atan2(*(p1 - p0)[::-1]); out = ''
    for i in range(n):
        q = p0 + (p1 - p0) * i / (n - 1)
        out += f'<visual name="p{i}"><pose>{q[0]} {q[1]} {h/2} 0 0 0</pose><geometry><box><size>0.12 0.12 {h}</size></box></geometry>{mat(col, rough=0.9)}</visual>'
    c = (p0 + p1) / 2
    for k, z in enumerate((h * 0.45, h * 0.85)):
        out += f'<visual name="r{k}"><pose>{c[0]} {c[1]} {z} 0 0 {yaw}</pose><geometry><box><size>{L} 0.05 0.1</size></box></geometry>{mat(col, rough=0.9)}</visual>'
    return f'<model name="{name}"><static>true</static><link name="l">{out}</link></model>'

def pine(name, x, y, h=12.0, col=(0.10, 0.22, 0.14), snow=False):
    out = f'<visual name="t"><pose>0 0 {h*0.2} 0 0 0</pose><geometry><cylinder><radius>{h*0.025}</radius><length>{h*0.4}</length></cylinder></geometry>{mat((0.25, 0.18, 0.12))}</visual>'
    for k in range(4):
        z = h * (0.22 + 0.19 * k); r = h * (0.26 - 0.05 * k); hh = h * 0.32
        c = (0.9, 0.93, 0.96) if (snow and k % 2) else col
        out += f'<visual name="c{k}"><pose>0 0 {z + hh/2} 0 0 0</pose><geometry><mesh><uri>{cone_obj()}</uri><scale>{r} {r} {hh}</scale></mesh></geometry>{mat(c, rough=0.9)}</visual>'
    return f'<model name="{name}"><static>true</static><pose>{x} {y} 0 0 0 0</pose><link name="l">{out}</link></model>'

def cone_obj():
    p = MESH / 'cone.obj'
    if not p.exists():
        import trimesh
        m = trimesh.creation.cone(radius=1.0, height=1.0, sections=24); m.apply_translation([0, 0, -0.5]); m.export(str(p), include_normals=True)
    return str(p)

def forest_ring(seed, r0, r1, n, kind='pine', keep_out=None, h=(9, 16), snow=False, col=None):
    rng = np.random.default_rng(seed); out = ''
    import render as R
    for i in range(n):
        a = rng.uniform(0, 2 * math.pi); r = rng.uniform(r0, r1); x, y = r * math.cos(a), r * math.sin(a)
        if keep_out and keep_out(x, y): continue
        if kind == 'pine': out += pine(f'pn{seed}_{i}', round(x, 1), round(y, 1), rng.uniform(*h), col or (0.09, 0.2 + 0.05 * rng.random(), 0.12), snow)
        else: out += R.mesh_tree(f'tr{seed}_{i}', round(x, 1), round(y, 1), k=int(rng.integers(0, 6)), yaw=rng.uniform(0, 6.28), scale=round(rng.uniform(1.0, 1.6), 2))
    return out

# ---------------- arctic: textures, icebergs, sea ----------------
def vnoise(x, y, seed=0, oct=5, base=1.0):
    """value-noise fbm on arrays x, y (any units; base is the first octave frequency)."""
    out = np.zeros_like(x, float); amp = 1.0; tot = 0
    for o in range(oct):
        rng = np.random.default_rng(seed * 31 + o); g = rng.random((257, 257))
        f = base * 2 ** o; u = x * f; v = y * f
        i0 = np.floor(u).astype(int); j0 = np.floor(v).astype(int); fu = u - i0; fv = v - j0
        fu = fu * fu * (3 - 2 * fu); fv = fv * fv * (3 - 2 * fv)
        i0 %= 256; j0 %= 256
        a = g[i0, j0]; b = g[i0 + 1, j0]; c = g[i0, j0 + 1]; d = g[i0 + 1, j0 + 1]
        out += amp * (a + (b - a) * fu + (c - a) * fv + (a - b - c + d) * fu * fv); tot += amp; amp *= 0.5
    return out / tot

def make_tex(name, size=512):
    """procedural tiling-ish textures for the arctic short."""
    p = TEX / name
    if p.exists(): return name
    from PIL import Image, ImageFilter
    y, x = np.mgrid[0:size, 0:size] / size
    if name == 'ice.png':
        # glacial ice: soft white-blue, fine banding, a few hairline cracks, low contrast
        n = vnoise(x * 3, y * 3, 3, 5); band = vnoise(x * 1.5, y * 40, 5, 3); fine = vnoise(x * 30, y * 30, 6, 3)
        cr = vnoise(x * 4, y * 4, 9, 5); crack = np.exp(-((cr - 0.5) / 0.006) ** 2)
        c0 = np.array([238, 245, 251.]); c1 = np.array([196, 222, 240.]); c2 = np.array([150, 190, 222.])
        k = np.clip((n - 0.4) * 1.1 + (band - 0.5) * 0.5, 0, 1)[..., None] * 0.7
        img = c0 * (1 - k) + c1 * k + (fine[..., None] - 0.5) * 10
        img = img * (1 - 0.55 * crack[..., None]) + c2 * 0.55 * crack[..., None]
    elif name == 'snow.png':
        n = vnoise(x * 10, y * 10, 7, 6); img = np.array([240, 244, 250]) + (n[..., None] - 0.5) * np.array([30, 26, 18])
    elif name == 'water.png':
        n = vnoise(x * 6, y * 22, 11, 6); m = vnoise(x * 18, y * 50, 12, 3)
        img = np.array([22, 56, 82]) + (n[..., None] - 0.5) * np.array([26, 44, 56]) + (m[..., None] > 0.68) * np.array([70, 90, 100])
    elif name == 'lake.png':
        # calm alpine lake: deep teal, long soft wind streaks, very low contrast so it doesn't tile visibly
        n = vnoise(x * 2, y * 2, 13, 5); m = vnoise(x * 3, y * 30, 14, 4); f = vnoise(x * 40, y * 40, 15, 2)
        img = np.array([30, 78, 92.]) + (n[..., None] - 0.5) * np.array([10, 18, 18]) + (m[..., None] - 0.5) * np.array([14, 22, 24]) + (f[..., None] - 0.5) * 6
    elif name == 'sand.png':
        # desert floor: warm tan sand, faint wind ripples, darker grit and a few pale salt patches
        n = vnoise(x * 3, y * 3, 41, 6); r = vnoise(x * 6, y * 60, 42, 3); g = vnoise(x * 50, y * 50, 43, 2)
        img = np.array([196, 150, 104.]) + (n[..., None] - 0.5) * np.array([40, 34, 28]) + (r[..., None] - 0.5) * 14 + (g[..., None] - 0.5) * 22
        k = np.clip((vnoise(x * 2, y * 2, 44, 4) - 0.62) * 5, 0, 1)[..., None] * 0.35
        img = img * (1 - k) + np.array([226, 204, 172.]) * k
    elif name == 'alp.png':
        # alpine rock with snow fields: grey-brown rock, snow where the noise is high
        n = vnoise(x * 3, y * 3, 25, 6); r = vnoise(x * 20, y * 20, 26, 3); k = np.clip((n - 0.52) * 6, 0, 1)[..., None]
        rock = np.array([118, 112, 104.]) + (r[..., None] - 0.5) * 40
        img = rock * (1 - k) + np.array([240, 244, 250.]) * k
    elif name == 'rock_snow.png':
        n = vnoise(x * 4, y * 4, 21, 6); k = np.clip((n - 0.5) * 4, 0, 1)[..., None] * 0.55
        img = np.array([236, 241, 247.]) * (1 - k) + np.array([120, 128, 140.]) * k + (vnoise(x * 24, y * 24, 22, 3)[..., None] - 0.5) * 12
    elif name == 'asphalt.png':
        n = vnoise(x * 6, y * 6, 31, 5); f = vnoise(x * 90, y * 90, 32, 2); g = (vnoise(x * 160, y * 160, 33, 1) > 0.72)
        img = np.array([58, 58, 61.]) + (n[..., None] - 0.5) * 16 + (f[..., None] - 0.5) * 22 + g[..., None] * 18
    elif name == 'desert.png':
        n = vnoise(x * 5, y * 5, 41, 6); m = vnoise(x * 22, y * 22, 42, 3); d = (vnoise(x * 12, y * 12, 43, 4) > 0.62)
        k = np.clip((n - 0.35) * 1.6, 0, 1)[..., None]
        img = np.array([196, 168, 124.]) * (1 - k) + np.array([158, 140, 96.]) * k + (m[..., None] - 0.5) * 20 - d[..., None] * np.array([40, 30, 34.])
    elif name == 'desert_mtn.png':
        n = vnoise(x * 4, y * 4, 51, 6); k = np.clip((n - 0.45) * 2.5, 0, 1)[..., None]
        img = np.array([186, 150, 112.]) * (1 - k) + np.array([132, 104, 86.]) * k + (vnoise(x * 24, y * 24, 52, 3)[..., None] - 0.5) * 14
    elif name == 'concrete.png':
        n = vnoise(x * 5, y * 5, 61, 6); f = vnoise(x * 70, y * 70, 62, 2); st = (vnoise(x * 30, y * 30, 63, 2) > 0.78)
        img = np.array([176, 174, 168.]) + (n[..., None] - 0.5) * 26 + (f[..., None] - 0.5) * 14 - st[..., None] * 16
    elif name == 'gravel.png':
        n = vnoise(x * 6, y * 6, 71, 5); f = vnoise(x * 120, y * 120, 72, 2); k = np.clip((n - 0.4) * 1.8, 0, 1)[..., None]
        img = np.array([150, 140, 126.]) * (1 - k) + np.array([112, 104, 94.]) * k + (f[..., None] - 0.5) * 46
    elif name.startswith('facade'):
        # office facade: window grid (cols x floors per tile), glass with a sky gradient, a few lit or blinded panes
        seed = sum(map(ord, name)); rng = np.random.default_rng(seed)
        cols, rows = 8, 8; base = np.array(rng.choice([[208, 204, 196], [120, 124, 132], [182, 160, 138], [86, 92, 102]]), float)
        u = (x * cols) % 1; v = (y * rows) % 1; ci = (x * cols).astype(int); ri = (y * rows).astype(int)
        win = (u > 0.14) & (u < 0.86) & (v > 0.2) & (v < 0.84)
        glass = np.array([70, 100, 130.]) + (1 - v[..., None]) * np.array([60, 70, 70.])
        pick = rng.random((rows, cols)); tint = np.where(pick[ri, ci] > 0.85, 1.35, np.where(pick[ri, ci] < 0.15, 0.7, 1.0))[..., None]
        img = np.where(win[..., None], glass * tint, base + (vnoise(x * 20, y * 20, seed, 2)[..., None] - 0.5) * 10)
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6)).save(p)
    return name

def iceberg_main(slope_deg=60.0, name='berg_main'):
    """the landing iceberg: an exact plane at slope_deg for x in [0, 5] (the physics box face), a lumpy top and cliffs."""
    p = MESH / f'{name}.obj'; tn = math.tan(math.radians(slope_deg)); ztop = 5 * tn
    if not p.exists():
        xs = np.r_[np.linspace(-1.5, -0.01, 6), np.linspace(0, 5, 70), np.linspace(5.08, 14, 70)]
        ys = np.linspace(-11, 11, 200)
        X, Y = np.meshgrid(xs, ys, indexing='ij')
        face = np.clip(X, 0, 5) * tn
        lump = (vnoise(X * 0.35 + 20, Y * 0.35, 4, 5) - 0.5)
        top = ztop + np.clip(X - 5, 0, None) * 0.18 + lump * 2.2 * np.clip((X - 5) / 1.5, 0, 1)
        Z = np.where(X <= 5, face, top)
        # side fall-off: wide flat-faced middle, ragged cliffs to the sides and the back
        wy = 3.4 + 2.4 * vnoise(X * 0.25, np.zeros_like(X) + 3, 8, 3)
        side = np.clip((np.abs(Y) - wy) / (1.2 + 2.5 * vnoise(X * 0.4, Y * 0.4, 9, 3)), 0, 1)
        back = np.clip((X - 11.5) / 2.0, 0, 1)
        fall = 1 - np.clip(side + back, 0, 1) ** 0.7
        Z = Z * fall + (vnoise(X * 0.9, Y * 0.9, 10, 4) - 0.5) * 0.5 * (1 - fall)
        # small ridges on the face away from the landing strip
        rid = (vnoise(X * 1.1, Y * 1.6, 12, 4) - 0.5) * np.clip((np.abs(Y) - 1.6) / 2.0, 0, 1) * 0.5 * (X > 0.2) * (X < 4.9)
        Z = Z + np.maximum(rid, 0)
        Z = np.where(X < 0, -0.6 * (1 - np.abs(X) / 1.5) - 0.2, Z) - 0.008
        grid_obj(p, X, Y, Z, uv_scale=4.0)
    return (f'<model name="{name}"><static>true</static><link name="l"><visual name="v"><geometry><mesh><uri>{p}</uri></mesh></geometry>'
            f'{tex_mat(make_tex("ice.png"), (1, 1, 1), rough=0.55, spec=0.35)}</visual></link></model>')

def iceberg(name, x, y, r, h, seed, yaw=0.0):
    p = MESH / f'{name}.obj'
    if not p.exists():
        n = 90; u = np.linspace(-1.3, 1.3, n); U, V = np.meshgrid(u, u, indexing='ij')
        R = np.sqrt(U ** 2 + V ** 2) + (vnoise(U * 2 + seed, V * 2, seed, 4) - 0.5) * 0.5
        Z = np.clip(1 - R, 0, None) ** 0.45 * h * (0.75 + 0.5 * vnoise(U * 3, V * 3 + seed, seed + 1, 4))
        Z = np.where(R > 1, -0.5, Z)
        grid_obj(p, U * r, V * r, Z, uv_scale=6.0)
    return (f'<model name="{name}"><static>true</static><pose>{x} {y} 0 0 0 {yaw}</pose><link name="l"><visual name="v"><geometry><mesh><uri>{p}</uri></mesh></geometry>'
            f'{tex_mat(make_tex("ice.png"), (0.96, 0.98, 1.0), rough=0.6, spec=0.3)}</visual></link></model>')

def sea(size=3000):
    return ground(make_tex('water.png'), size, (0.75, 0.85, 0.95), name='sea', uv=10.0).replace('<roughness>0.95</roughness>', '<roughness>0.18</roughness>')

def floe(name, x, y, sx, sy, z=0.4):
    return (f'<model name="{name}"><static>true</static><pose>{x} {y} {z - 0.4} 0 0 0</pose><link name="l"><visual name="v"><geometry><box><size>{sx} {sy} 0.8</size></box></geometry>'
            f'{tex_mat(make_tex("snow.png"), (1, 1, 1), rough=0.8)}</visual></link></model>')

# ---------------- alpine valley (short 9) ----------------
def alpine(name, seed=9, r_lake=430.0, r_out=8000.0, h_shore=260.0, h_alps=1350.0, tex='alp_grad.png'):
    """lake in the middle, forested shore rising to h_shore by ~1 km, alps behind. Texture v follows height
    (alp_grad.png: forest at the bottom, rock, snow on top), so the snow line sits on the peaks."""
    rs = np.r_[np.linspace(r_lake * 0.92, r_lake * 1.4, 10), np.geomspace(r_lake * 1.45, r_out, 90)]
    th = np.linspace(0, 2 * math.pi, 721)
    Rr, T = np.meshgrid(rs, th, indexing='ij'); X = Rr * np.cos(T); Y = Rr * np.sin(T)
    def zfun(X, Y):
        r = np.hypot(X, Y)
        def ss(a, b): u = np.clip((r - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)
        n = _fbm(X, Y, seed) * 0.5 + 0.5; n2 = _fbm(X * 0.37, Y * 0.37, seed + 1) * 0.5 + 0.5
        ridge = 1 - np.abs(np.sin(X * 0.0011 + np.sin(Y * 0.0007) * 2.0) * np.cos(Y * 0.0013 + n2 * 2))
        return -0.4 + h_shore * ss(r_lake, r_lake * 2.3) * (0.45 + 0.8 * n) + h_alps * ss(1300, 4200) * (0.3 + 0.75 * n2 + 0.45 * ridge), n
    Z, n = zfun(X, Y)
    nx, ny = X.shape; p = MESH / f'{name}.obj'
    gx, gy = np.gradient(Z, axis=0), np.gradient(Z, axis=1)
    N = np.cross(np.dstack([np.gradient(X, axis=0), np.gradient(Y, axis=0), gx]), np.dstack([np.gradient(X, axis=1), np.gradient(Y, axis=1), gy]))
    N /= np.linalg.norm(N, axis=2, keepdims=True); N *= np.sign(N[..., 2:3] + 1e-9)
    slope = 1 - N[..., 2]
    V = np.clip(Z / (h_alps * 1.25) + (n - 0.5) * 0.08 - slope * 0.25, 0.005, 0.995)   # steep faces stay rock
    U = (X + Y) / 400.0
    with open(p, 'w') as f:
        for i in range(nx):
            for j in range(ny): f.write(f'v {X[i,j]:.1f} {Y[i,j]:.1f} {Z[i,j]:.2f}\n')
        for i in range(nx):
            for j in range(ny): f.write(f'vt {U[i,j]:.4f} {V[i,j]:.4f}\n')
        for i in range(nx):
            for j in range(ny): f.write(f'vn {N[i,j,0]:.4f} {N[i,j,1]:.4f} {N[i,j,2]:.4f}\n')
        for i in range(nx - 1):
            for j in range(ny - 1):
                a = i * ny + j + 1; b = (i + 1) * ny + j + 1; c = (i + 1) * ny + j + 2; d = i * ny + j + 2
                f.write(f'f {a}/{a}/{a} {b}/{b}/{b} {c}/{c}/{c}\nf {a}/{a}/{a} {c}/{c}/{c} {d}/{d}/{d}\n')
    _alp_grad(tex)
    return (f'<model name="{name}"><static>true</static><link name="l"><visual name="v"><cast_shadows>false</cast_shadows>'
            f'<geometry><mesh><uri>{p}</uri></mesh></geometry>{tex_mat(tex)}</visual></link></model>'), (lambda x, y: zfun(np.asarray(x, float), np.asarray(y, float))[0])

def _alp_grad(name):
    p = TEX / name
    if p.exists(): return
    from PIL import Image, ImageFilter
    H_, W_ = 512, 512
    v, u = np.mgrid[0:H_, 0:W_] / np.array([H_, W_])[:, None, None]
    h = 1 - v                                    # image row 0 is the top of the texture: v (texture) = 1 - row
    nz = vnoise(u * 8, h * 3, 81, 5); st = vnoise(u * 40, h * 6, 82, 3)
    forest = np.array([34, 58, 34.]) + (vnoise(u * 60, h * 60, 83, 3)[..., None] - 0.5) * 30
    meadow = np.array([92, 112, 62.]) + (nz[..., None] - 0.5) * 30
    rock = np.array([112, 106, 100.]) + (st[..., None] - 0.5) * 46
    snow = np.array([238, 242, 248.]) + (st[..., None] - 0.5) * 12
    def band(a, b): return np.clip((h - a) / (b - a), 0, 1)[..., None]
    img = forest
    img = img * (1 - band(0.20, 0.26)) + meadow * band(0.20, 0.26)
    img = img * (1 - band(0.30, 0.38)) + rock * band(0.30, 0.38)
    k = band(0.52 + (nz - 0.5) * 0.12, 0.60 + (nz - 0.5) * 0.12)
    img = img * (1 - k) + snow * k
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8)).save(p)

def forest_on(seed, r0, r1, n, zfn, h=(14, 24), zmax=420.0, z_min=1.0):
    """pines scattered on a height field (zfn(x, y)), only between the shore and the tree line."""
    rng = np.random.default_rng(seed); out = ''
    for i in range(n):
        a = rng.uniform(0, 2 * math.pi); r = rng.uniform(r0, r1); x, y = r * math.cos(a), r * math.sin(a)
        z = float(zfn(x, y))
        if z < z_min or z > zmax: continue
        out += pine(f'pf{seed}_{i}', round(x, 1), round(y, 1), rng.uniform(*h), (0.07, 0.17 + 0.05 * rng.random(), 0.1)).replace(f'<pose>{round(x, 1)} {round(y, 1)} 0 0 0 0</pose>', f'<pose>{round(x, 1)} {round(y, 1)} {z - 0.5:.1f} 0 0 0</pose>', 1)
    return out

def desert(name, seed=10, r_flat=520.0, r_out=9000.0, n_mesa=26, tex='mesa_grad.png'):
    """open desert floor (the ground plane shows inside r_flat) with flat-topped mesas and buttes from ~0.8 to 6 km,
    sandstone strata in bands that follow height (mesa_grad.png), talus slopes at their feet."""
    rng = np.random.default_rng(seed)
    M = []
    for i in range(n_mesa):
        a = rng.uniform(0, 2 * math.pi); r = rng.uniform(900, 6000) if i > 5 else rng.uniform(800, 1600)
        M.append((r * math.cos(a), r * math.sin(a), rng.uniform(90, 520) * (0.4 if r < 1200 else 1.0), rng.uniform(140, 420) * (1 + r / 6000), rng.uniform(0, 6.28)))
    rs = np.r_[np.linspace(r_flat * 0.95, r_flat * 1.5, 10), np.geomspace(r_flat * 1.55, r_out, 120)]
    th = np.linspace(0, 2 * math.pi, 1081)
    Rr, T = np.meshgrid(rs, th, indexing='ij'); X = Rr * np.cos(T); Y = Rr * np.sin(T)
    def zfun(X, Y):
        r = np.hypot(X, Y)
        z = -0.3 + 6 * (_fbm(X, Y, seed) * 0.5 + 0.5) * np.clip((r - r_flat) / 400, 0, 1)
        for (mx, my, rp, h, ph) in M:
            d = np.hypot(X - mx, Y - my); ang = np.arctan2(Y - my, X - mx)
            wob = 1 + 0.18 * np.sin(3 * ang + ph) + 0.1 * np.sin(7 * ang + 2 * ph) + 0.05 * np.sin(13 * ang + ph)
            u = d / (rp * wob)
            cap = np.clip((1.06 - u) / 0.08, 0, 1)                                   # steep cliff band
            talus = np.clip((1.45 - u) / 0.4, 0, 1) ** 2 * 0.28                      # scree apron
            step = np.clip((0.78 - u) / 0.05, 0, 1) * 0.12                           # a second, higher tier
            z = np.maximum(z, h * (np.maximum(cap ** 0.6, talus) + step * (ph > 3)))
        return z
    Z = zfun(X, Y)
    nx, ny = X.shape; p = MESH / f'{name}.obj'
    gx, gy = np.gradient(Z, axis=0), np.gradient(Z, axis=1)
    N = np.cross(np.dstack([np.gradient(X, axis=0), np.gradient(Y, axis=0), gx]), np.dstack([np.gradient(X, axis=1), np.gradient(Y, axis=1), gy]))
    N /= np.linalg.norm(N, axis=2, keepdims=True); N *= np.sign(N[..., 2:3] + 1e-9)
    V = np.clip(Z / 620.0 + 0.004, 0.003, 0.997)
    U = (X + Y) / 500.0
    with open(p, 'w') as f:
        for i in range(nx):
            for j in range(ny): f.write(f'v {X[i,j]:.1f} {Y[i,j]:.1f} {Z[i,j]:.2f}\n')
        for i in range(nx):
            for j in range(ny): f.write(f'vt {U[i,j]:.4f} {V[i,j]:.4f}\n')
        for i in range(nx):
            for j in range(ny): f.write(f'vn {N[i,j,0]:.4f} {N[i,j,1]:.4f} {N[i,j,2]:.4f}\n')
        for i in range(nx - 1):
            for j in range(ny - 1):
                a = i * ny + j + 1; b = (i + 1) * ny + j + 1; c = (i + 1) * ny + j + 2; d = i * ny + j + 2
                f.write(f'f {a}/{a}/{a} {b}/{b}/{b} {c}/{c}/{c}\nf {a}/{a}/{a} {c}/{c}/{c} {d}/{d}/{d}\n')
    _mesa_grad(tex)
    return (f'<model name="{name}"><static>true</static><link name="l"><visual name="v"><cast_shadows>false</cast_shadows>'
            f'<geometry><mesh><uri>{p}</uri></mesh></geometry>{tex_mat(tex)}</visual></link></model>')

def _mesa_grad(name):
    p = TEX / name
    if p.exists(): return
    from PIL import Image, ImageFilter
    H_, W_ = 1024, 512
    v, u = np.mgrid[0:H_, 0:W_] / np.array([H_, W_])[:, None, None]
    h = 1 - v
    wob = (vnoise(u * 6, h * 2, 91, 4) - 0.5) * 0.012
    hh = h + wob
    sand = np.array([196, 148, 100.]) + (vnoise(u * 40, h * 40, 92, 3)[..., None] - 0.5) * 24
    # sandstone strata: alternating red, orange and cream bands of uneven thickness
    rng = np.random.default_rng(93); edges = np.cumsum(rng.uniform(0.012, 0.05, 80)); cols = []
    pal = [(172, 80, 48), (184, 92, 55), (194, 104, 62), (166, 74, 46), (180, 88, 52), (202, 120, 74), (214, 150, 104)]
    wt = np.array([5, 6, 5, 4, 6, 3, 1.0]); wt /= wt.sum()
    k = np.searchsorted(edges, hh)
    lut = np.array([pal[rng.choice(len(pal), p=wt)] for _ in range(len(edges) + 1)], float)
    rock = lut[np.clip(k, 0, len(lut) - 1)] + (vnoise(u * 30, h * 160, 94, 3)[..., None] - 0.5) * 22
    rock *= (0.9 + 0.2 * vnoise(u * 10, h * 10, 95, 3))[..., None]
    # desert varnish: dark streaks running down the cliff faces
    streak = np.clip((vnoise(u * 90, h * 2.5, 96, 3) - 0.45) * 2.2, 0, 1) * np.clip((vnoise(u * 7, h * 4, 97, 2) - 0.3) * 2, 0, 1)
    rock *= (1 - 0.32 * streak)[..., None]
    t = np.clip((h - 0.012) / 0.03, 0, 1)[..., None]
    img = sand * (1 - t) + rock * t
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6)).save(p)

def blob_obj():
    p = MESH / 'blob.obj'
    if not p.exists():
        import trimesh
        m = trimesh.creation.icosphere(subdivisions=2, radius=1.0); m.export(str(p), include_normals=True)
    return str(p)

def shrubs(seed, r0, r1, n, keep_out=None, h=(1.2, 2.6)):
    """juniper and sage clumps on the desert floor: a few squashed blobs each."""
    rng = np.random.default_rng(seed); out = ''; b = blob_obj()
    for i in range(n):
        a = rng.uniform(0, 2 * math.pi); r = r0 + (r1 - r0) * math.sqrt(rng.random()); x, y = r * math.cos(a), r * math.sin(a)
        if keep_out and keep_out(x, y): continue
        g = 0.2 + 0.09 * rng.random(); hh = rng.uniform(*h); vis = ''
        for k in range(3):
            ox, oy = rng.normal(0, hh * 0.35, 2); rr = hh * rng.uniform(0.45, 0.7)
            c = (g * 0.82, g, g * 0.6) if k else (g * 0.7, g * 0.86, g * 0.55)
            vis += f'<visual name="b{k}"><pose>{ox:.2f} {oy:.2f} {rr * 0.55:.2f} 0 0 0</pose><geometry><mesh><uri>{b}</uri><scale>{rr:.2f} {rr:.2f} {rr * 0.75:.2f}</scale></mesh></geometry>{mat(c, rough=0.95)}</visual>'
        out += f'<model name="sb{seed}_{i}"><static>true</static><pose>{x:.1f} {y:.1f} 0 0 0 0</pose><link name="l">{vis}</link></model>'
    return out
