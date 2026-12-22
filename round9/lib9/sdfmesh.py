"""Soft, toy-like meshes from signed distance functions: shapes are blended with a smooth union, so a boom grows out
of a cabin with a fillet instead of two primitives poking through each other. Marching cubes (scikit-image), a light
Taubin smooth, then quadric decimation so SwiftShader stays fast. All coordinates in metres, body frame FLU."""
import numpy as np
import trimesh
from skimage import measure

# ---------- primitives: p is (..., 3) ----------
def ellipsoid(p, c, r):
    q = (p - np.asarray(c)) / np.asarray(r)
    k0 = np.linalg.norm(q, axis=-1); k1 = np.linalg.norm(q / np.asarray(r), axis=-1)
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)

def sphere(p, c, r): return np.linalg.norm(p - np.asarray(c), axis=-1) - r

def round_cone(p, a, b, ra, rb):
    """capsule whose radius goes from ra at a to rb at b (good enough for gentle tapers)."""
    a = np.asarray(a, float); b = np.asarray(b, float); ba = b - a; L2 = ba @ ba
    h = np.clip(((p - a) @ ba) / L2, 0, 1)
    return np.linalg.norm(p - a - h[..., None] * ba, axis=-1) - (ra + (rb - ra) * h)

def capsule(p, a, b, r): return round_cone(p, a, b, r, r)

def round_box(p, c, half, r):
    q = np.abs(p - np.asarray(c)) - (np.asarray(half) - r)
    return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r

def poly2d(u, v, pts):
    """signed distance to a closed polygon in the (u, v) plane (inside negative)."""
    pts = np.asarray(pts, float); n = len(pts)
    P = np.stack([u, v], -1); d = np.full(u.shape, np.inf); s = np.ones(u.shape)
    for i in range(n):
        a = pts[i]; b = pts[i - 1]; e = b - a; w = P - a
        h = np.clip((w @ e) / (e @ e), 0, 1); bb = w - h[..., None] * e
        d = np.minimum(d, (bb ** 2).sum(-1))
        c1 = P[..., 1] >= a[1]; c2 = P[..., 1] < b[1]; c3 = e[0] * w[..., 1] > e[1] * w[..., 0]
        flip = (c1 & c2 & c3) | (~c1 & ~c2 & ~c3); s = np.where(flip, -s, s)
    return s * np.sqrt(d)

def slab(d2, w, half_t, r):
    """extrude a 2D distance d2 along w (the off-plane coordinate) by +-half_t, rounding all edges by r."""
    q = np.stack([d2 + r, np.abs(w) - half_t + r], -1)
    return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - r

def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)

# ---------- meshing ----------
def mesh(fn, lo, hi, step, faces=None, smooth=6):
    """smooth: kept for call sites; the field is blurred a little before meshing (stable, unlike mesh smoothing on thin parts)."""
    from scipy.ndimage import gaussian_filter
    lo = np.asarray(lo, float); hi = np.asarray(hi, float)
    ax = [np.arange(lo[i], hi[i] + step, step) for i in range(3)]
    X, Y, Z = np.meshgrid(*ax, indexing='ij'); P = np.stack([X, Y, Z], -1)
    d = np.pad(fn(P), 2, constant_values=1.0); lo = lo - 2 * step
    if smooth: d = gaussian_filter(d, 0.6)   # closed surfaces even if a shape touches the box
    v, f, _, _ = measure.marching_cubes(d, 0.0, spacing=(step, step, step))
    m = trimesh.Trimesh(v + lo, f[:, ::-1], process=True)
    if m.volume < 0: m.invert()
    if faces and len(m.faces) > 2 * faces:   # only when far over: decimation tears thin parts
        m = m.simplify_quadric_decimation(face_count=faces)
    return m

def split(m, label_fn, n):
    """paint by region: face centroids -> label 0..n-1; returns one mesh per label (shared edges, so no gaps)."""
    lab = label_fn(m.triangles_center)
    out = []
    for k in range(n):
        sel = np.where(lab == k)[0]
        out.append(m.submesh([sel], append=True) if len(sel) else None)
    return out

def torus(p, c, R, r, axis=2):
    """ring of radius R (tube r) around `axis` (0 x, 1 y, 2 z) through c."""
    q = p - np.asarray(c, float); a = q[..., axis]; o = [q[..., k] for k in range(3) if k != axis]
    return np.hypot(np.hypot(o[0], o[1]) - R, a) - r

def cyl(p, c, r, h, axis=2, rr=0.0):
    """capped cylinder along `axis`, radius r, half height h, edges rounded by rr."""
    q = p - np.asarray(c, float); a = q[..., axis]; o = [q[..., k] for k in range(3) if k != axis]
    d = np.stack([np.hypot(o[0], o[1]) - r + rr, np.abs(a) - h + rr], -1)
    return np.minimum(np.maximum(d[..., 0], d[..., 1]), 0) + np.linalg.norm(np.maximum(d, 0), axis=-1) - rr
