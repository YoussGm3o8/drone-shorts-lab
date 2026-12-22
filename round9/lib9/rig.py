"""Generic jointed render model. A rig is a set of parts; each part is meshes grouped by material, attached to the
body at a pivot, turning about one axis by a per-frame angle (or sliding by a per-frame offset). Every part becomes
one Gazebo model <dst>__<part>, posed per frame by entries(). Parts can be hidden per frame (parked far below)."""
import math
import numpy as np
import trimesh
from trimesh import creation as C
from scipy.spatial.transform import Rotation as Rot
import r9
from sim import mat
from qplane import loft, _tube, _rx, _ry, _rz

def box(sx, sy, sz, x=0, y=0, z=0):
    m = C.box([sx, sy, sz]); m.apply_translation([x, y, z]); return m
def cyl(p0, p1, r, sec=20): return _tube(p0, p1, r, sec)
def sphere(r, c=(0, 0, 0), sub=3):
    m = C.icosphere(subdivisions=sub, radius=r); m.apply_translation(c); return m
def ellipsoid(a, b, c, ctr=(0, 0, 0), sub=3):
    m = C.icosphere(subdivisions=sub, radius=1.0); m.apply_scale([a, b, c]); m.apply_translation(ctr); return m
def disc(r, h, c=(0, 0, 0), axis='z', sec=40):
    m = C.cylinder(radius=r, height=h, sections=sec)
    if axis == 'x': m.apply_transform(_ry(math.pi / 2))
    elif axis == 'y': m.apply_transform(_rx(math.pi / 2))
    m.apply_translation(c); return m
def torus(R, r, c=(0, 0, 0), axis='z'):
    m = C.torus(major_radius=R, minor_radius=r, major_sections=48, minor_sections=12)
    if axis == 'x': m.apply_transform(_ry(math.pi / 2))
    elif axis == 'y': m.apply_transform(_rx(math.pi / 2))
    m.apply_translation(c); return m
def xf(m, R=None, t=(0, 0, 0)):
    m = m.copy()
    if R is not None: T = np.eye(4); T[:3, :3] = R; m.apply_transform(T)
    m.apply_translation(t); return m
def blade(R0, R1, c0, c1, th=0.006, twist=0.0, n=8):
    """flat tapered blade along +x from R0 to R1 (chord along y), thickness th."""
    xs = np.linspace(R0, R1, n); V = []; F = []
    for i, x in enumerate(xs):
        c = c0 + (c1 - c0) * i / (n - 1); a = twist * (1 - i / (n - 1))
        for (yy, zz) in ((-c / 2, -th / 2), (c / 2, -th / 2), (c / 2, th / 2), (-c / 2, th / 2)):
            V.append([x, yy * math.cos(a) - zz * math.sin(a), yy * math.sin(a) + zz * math.cos(a)])
    for i in range(n - 1):
        b = 4 * i
        for k in range(4):
            a0, a1 = b + k, b + (k + 1) % 4
            F += [[a0, a1, a1 + 4], [a0, a1 + 4, a0 + 4]]
    F += [[0, 2, 1], [0, 3, 2], [4 * (n - 1), 4 * (n - 1) + 1, 4 * (n - 1) + 2], [4 * (n - 1), 4 * (n - 1) + 2, 4 * (n - 1) + 3]]
    m = trimesh.Trimesh(np.array(V), np.array(F)); m.fix_normals(); return m

class Rig:
    def __init__(self, tag, mats):
        """mats: name -> sdf material xml (sim.mat(...)) or (rgb, transparency) for see-through parts."""
        self.tag = tag; self.dir = r9.MESH9 / tag; self.dir.mkdir(parents=True, exist_ok=True)
        self.mats = mats; self.parts = {}
    def add(self, name, meshes, pivot=(0, 0, 0), axis=(0, 0, 1), cast=True):
        """meshes: {mat: [trimesh in body frame]}; stored relative to pivot."""
        self.parts[name] = dict(meshes=meshes, pivot=np.asarray(pivot, float), axis=np.asarray(axis, float) / np.linalg.norm(axis), cast=cast)
        return self
    def save(self):
        for pn, p in self.parts.items():
            p['files'] = {}
            for mk, ms in p['meshes'].items():
                if not ms: continue
                m = trimesh.util.concatenate(ms); m.apply_translation(-p['pivot'])
                f = self.dir / f'{pn}_{mk}.obj'; m.export(str(f), file_type='obj', include_normals=True); p['files'][mk] = str(f)
        return self
    def _mat(self, mk):
        m = self.mats[mk]
        if isinstance(m, tuple):
            col, tr = m
            return (f'<material><ambient>{col[0]} {col[1]} {col[2]} 1</ambient><diffuse>{col[0]} {col[1]} {col[2]} 1</diffuse>'
                    f'<specular>0.3 0.3 0.3 1</specular></material><transparency>{tr}</transparency>')
        return m
    def models(self, dst):
        out = []
        for pn, p in self.parts.items():
            sh = '' if p['cast'] else '<cast_shadows>false</cast_shadows>'
            vis = ''.join(f'<visual name="{mk}">{sh}<geometry><mesh><uri>{f}</uri></mesh></geometry>{self._mat(mk)}</visual>' for mk, f in p['files'].items())
            out.append(f'<model name="{dst}__{pn}"><static>false</static><link name="l"><gravity>false</gravity>{vis}</link></model>')
        return out
    def entries(self, dst, P, Rb, ang=None, off=None, hide=None, park=(0, 0, -5000.0)):
        """P Nx3 ENU, Rb Rotation (N) body->ENU. ang: part -> N angles (rad) about its axis. off: part -> Nx3 body offsets.
        hide: part -> N bool."""
        ang = ang or {}; off = off or {}; hide = hide or {}; n = len(P); e = {}
        for pn, p in self.parts.items():
            a = np.asarray(ang.get(pn, np.zeros(n)), float)
            Rp = Rb * Rot.from_rotvec(a[:, None] * p['axis'][None, :])
            loc = p['pivot'] + (np.asarray(off[pn], float) if pn in off else 0.0)
            pos = P + Rb.apply(np.broadcast_to(loc, (n, 3)) if np.ndim(loc) == 1 else loc)
            q = Rp.as_quat(); q = np.c_[q[:, 3], q[:, :3]]
            if pn in hide:
                h = np.asarray(hide[pn], bool); pos = pos.copy(); pos[h] = park
            e[f'{dst}__{pn}'] = (pos, q)
        return e
