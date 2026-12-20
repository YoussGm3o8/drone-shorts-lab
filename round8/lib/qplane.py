"""Render-only visual model of the ArduMorph quadplane (examples/quadplane.toml, build-fixes branch):
2.0 m wing (0.48 m^2, 2.5 deg incidence), 0.6 m tailplane at x -0.72, 0.28 m fin at x -0.74, four 11 inch lift
props at (+-0.2546, +-0.2546) on two booms, tractor cruise prop at the nose. Body frame FLU, origin at the CG.
Models: <dst>__base_link (airframe), <dst>__rotor_i / __prop_i (i 0..3 lift, 4 cruise)."""
import math
import numpy as np
import trimesh
from trimesh import creation as C
from shapely.geometry import Polygon
from scipy.spatial.transform import Rotation as Rot
import sim
from sim import mat, W

MESH = W / 'assets' / 'mesh' / 'qplane'
def _rz(a): return trimesh.transformations.rotation_matrix(a, [0, 0, 1])
def _ry(a): return trimesh.transformations.rotation_matrix(a, [0, 1, 0])
def _rx(a): return trimesh.transformations.rotation_matrix(a, [1, 0, 0])
def _save(ms, p):
    m = trimesh.util.concatenate(ms) if isinstance(ms, list) else ms
    m.export(str(p), file_type='obj', include_normals=True); return str(p)
def _tube(p0, p1, r, sec=20):
    p0 = np.asarray(p0, float); p1 = np.asarray(p1, float); d = p1 - p0; L = np.linalg.norm(d)
    m = C.cylinder(radius=r, height=L, sections=sec); z = np.array([0, 0, 1.0]); u = d / L; ax = np.cross(z, u)
    if np.linalg.norm(ax) > 1e-9: m.apply_transform(trimesh.transformations.rotation_matrix(math.acos(np.clip(u @ z, -1, 1)), ax))
    m.apply_translation((p0 + p1) / 2); return m

def loft(xs, half_w, half_h, z_c, n=28):
    """closed body of elliptic sections along x (x descending or ascending), capped."""
    V = []; F = []
    th = np.linspace(0, 2 * math.pi, n, endpoint=False)
    for x, w, h, zc in zip(xs, half_w, half_h, z_c):
        for a in th: V.append((x, max(w, 1e-4) * math.cos(a), zc + max(h, 1e-4) * math.sin(a)))
    m = len(xs)
    for i in range(m - 1):
        for j in range(n):
            a = i * n + j; b = i * n + (j + 1) % n; c = (i + 1) * n + (j + 1) % n; d = (i + 1) * n + j
            F += [(a, b, c), (a, c, d)]
    V.append((xs[0], 0, z_c[0])); V.append((xs[-1], 0, z_c[-1])); c0 = len(V) - 2; c1 = len(V) - 1
    for j in range(n):
        F.append((c0, (j + 1) % n, j)); F.append((c1, (m - 1) * n + j, (m - 1) * n + (j + 1) % n))
    t = trimesh.Trimesh(np.array(V), np.array(F), process=True)
    if t.volume < 0: t.invert()
    return t

def airfoil(chord, t=0.12, n=24):
    """NACA 4-digit-ish (2412) section in (x along chord from LE, z), LE at 0, TE at -chord (x points forward)."""
    s = (1 - np.cos(np.linspace(0, math.pi, n))) / 2
    yt = 5 * t * (0.2969 * np.sqrt(s) - 0.126 * s - 0.3516 * s ** 2 + 0.2843 * s ** 3 - 0.1036 * s ** 4)
    m, p = 0.02, 0.4; yc = np.where(s < p, m / p ** 2 * (2 * p * s - s ** 2), m / (1 - p) ** 2 * ((1 - 2 * p) + 2 * p * s - s ** 2))
    up = np.c_[-s * chord, (yc + yt) * chord]; lo = np.c_[-s * chord, (yc - yt) * chord]
    return np.r_[up, lo[::-1][1:-1]]

def wing(stations, t=0.12, incidence=0.0, vertical=False):
    """stations: list of (y, x_le, chord, z). Returns a closed mesh with tips capped."""
    secs = []
    for y, xle, ch, z in stations:
        af = airfoil(ch, t); c, s_ = math.cos(math.radians(incidence)), math.sin(math.radians(incidence))
        xz = np.c_[af[:, 0] * c - af[:, 1] * s_, af[:, 0] * s_ + af[:, 1] * c]   # nose up incidence about LE
        if vertical: secs.append(np.c_[xle + xz[:, 0], xz[:, 1], np.full(len(af), y) + z])
        else: secs.append(np.c_[xle + xz[:, 0], np.full(len(af), y), z + xz[:, 1]])
    n = len(secs[0]); V = np.concatenate(secs); F = []
    for i in range(len(secs) - 1):
        for j in range(n):
            a = i * n + j; b = i * n + (j + 1) % n; c = (i + 1) * n + (j + 1) % n; d = (i + 1) * n + j; F += [(a, b, c), (a, c, d)]
    for k, s in ((0, secs[0]), (len(secs) - 1, secs[-1])):
        cidx = len(V); V = np.r_[V, [s.mean(0)]]
        for j in range(n): F.append((cidx, k * n + j, k * n + (j + 1) % n))
    t_ = trimesh.Trimesh(V, np.array(F), process=True)
    if t_.volume < 0: t_.invert()
    return t_

class QuadPlane:
    ROT = [(0.2546, -0.2546), (-0.2546, 0.2546), (0.2546, 0.2546), (-0.2546, -0.2546)]   # ArduPilot quad X order (FLU y left)
    SPIN = [1, 1, -1, -1]
    R = 0.1397; RC = 0.115; ZP = 0.115; XC = 0.272
    GEAR = 0.15     # CG height above the gear's feet
    def __init__(self, tag='qp_mdt', body=(0.95, 0.96, 0.97), accent=(1.0, 0.42, 0.06)):
        self.dir = MESH / tag; self.dir.mkdir(parents=True, exist_ok=True); self.body = body; self.accent = accent
        self.build()
    def build(self):
        P = {}
        # fuselage pod + tail boom
        xs = np.array([0.255, 0.245, 0.22, 0.17, 0.10, 0.0, -0.10, -0.18, -0.26, -0.32])
        hw = np.array([0.0, 0.030, 0.050, 0.068, 0.075, 0.076, 0.070, 0.056, 0.034, 0.016])
        hh = np.array([0.0, 0.028, 0.048, 0.062, 0.068, 0.068, 0.062, 0.050, 0.030, 0.016])
        zc = np.array([0.0, 0.0, 0.004, 0.008, 0.01, 0.01, 0.012, 0.016, 0.022, 0.026])
        P['body'] = [loft(xs, hw, hh, zc)]
        P['carbon'] = [_tube((-0.30, 0, 0.026), (-0.80, 0, 0.032), 0.0125)]
        # canopy hatch (dark glass) and camera ball
        P['glass'] = [loft(np.array([0.21, 0.19, 0.12, 0.04, -0.02]), np.array([0.0, 0.03, 0.045, 0.04, 0.0]), np.array([0.0, 0.02, 0.03, 0.026, 0.0]), np.array([0.05, 0.055, 0.062, 0.064, 0.06]))]
        ball = C.icosphere(3, 0.032); ball.apply_translation([0.14, 0, -0.06]); P['dark'] = [ball]
        # main wing: 2.0 m, 0.48 m^2, taper 0.28 -> 0.20, 2.5 deg incidence, 2 deg dihedral, shoulder mounted
        st = []
        for y in np.linspace(-1.0, 1.0, 21):
            ch = 0.28 - 0.08 * abs(y); xle = 0.10 - 0.06 * abs(y) * 0.5
            st.append((y, xle, ch, 0.064 + abs(y) * math.tan(math.radians(2))))
        P['body'].append(wing(st, 0.13, 2.5))
        # wingtip stripes, tail stripes (accent)
        for sgn in (-1, 1):
            tip = [(sgn * y, 0.10 - 0.03 * y, 0.28 - 0.08 * y + 0.004, 0.0645 + y * math.tan(math.radians(2))) for y in (0.86, 1.003)]
            if sgn < 0: tip = tip[::-1]
            P.setdefault('accent', []).append(wing(tip, 0.135, 2.5))
        # tailplane 0.6 x 0.15 at x -0.72 (LE -0.645), fin 0.28 tall x 0.16 at x -0.74
        P['body'].append(wing([(y, -0.645, 0.15, 0.034) for y in np.linspace(-0.3, 0.3, 5)], 0.09))
        P['body'].append(wing([(0.0, -0.66, 0.18, 0.03), (0.14, -0.69, 0.15, 0.03), (0.27, -0.75, 0.11, 0.03)], 0.09, vertical=True))
        P['accent'].append(wing([(0.21, -0.7175, 0.13, 0.03), (0.272, -0.749, 0.112, 0.03)], 0.095, vertical=True))
        # booms under the wing with lift motors on pylons
        for y in (-0.2546, 0.2546):
            P['carbon'].append(_tube((0.33, y, 0.035), (-0.38, y, 0.035), 0.011))
            for x in (-0.2546, 0.2546):
                P['carbon'].append(_tube((x, y, 0.035), (x, y, 0.08), 0.009))
                P.setdefault('motor', []).append(C.cylinder(radius=0.019, height=0.03, sections=32).apply_translation([x, y, 0.095]))
            # boom end caps
            P['accent'].append(C.icosphere(2, 0.013).apply_translation([0.33, y, 0.035]))
        # cruise motor + spinner at the nose
        cm = C.cylinder(radius=0.02, height=0.03, sections=32); cm.apply_transform(_ry(math.pi / 2)); cm.apply_translation([0.262, 0, 0]); P['motor'].append(cm)
        sp = C.cone(radius=0.018, height=0.035, sections=32); sp.apply_transform(_ry(math.pi / 2)); sp.apply_translation([0.282, 0, 0]); P['accent'].append(sp)
        # landing gear: two carbon skids
        for y in (-0.12, 0.12):
            P['carbon'].append(_tube((0.06, y * 0.5, -0.05), (0.06, y, -self.GEAR + 0.008), 0.006))
            P['carbon'].append(_tube((-0.10, y * 0.5, -0.05), (-0.10, y, -self.GEAR + 0.008), 0.006))
            P['carbon'].append(_tube((0.13, y, -self.GEAR + 0.008), (-0.17, y, -self.GEAR + 0.008), 0.007))
        P['carbon'].append(_tube((-0.79, 0, 0.02), (-0.79, 0, -0.03), 0.004))   # tail skid
        # nav lights: red left tip (y+), green right tip (y-), white tail
        P['led_r'] = [C.icosphere(2, 0.012).apply_translation([0.02, 1.0, 0.1])]
        P['led_g'] = [C.icosphere(2, 0.012).apply_translation([0.02, -1.0, 0.1])]
        P['led_w'] = [C.icosphere(2, 0.01).apply_translation([-0.805, 0, 0.04])]
        self.files = {k: _save(v, self.dir / f'{k}.obj') for k, v in P.items()}
        # props
        def blades(R, nb=2, th=0.0035, axis='z'):
            out = []
            for k in range(nb):
                b = C.extrude_polygon(Polygon([(0.012, -0.008), (R * 0.45, -0.016), (R * 0.97, -0.008), (R, 0), (R * 0.97, 0.005), (R * 0.45, 0.011), (0.012, 0.008)]), th)
                b.apply_transform(_rx(math.radians(10))); b.apply_transform(_rz(2 * math.pi * k / nb)); out.append(b)
            out.append(C.cylinder(radius=0.01, height=0.012, sections=24))
            return out
        self.files['blades'] = _save(blades(self.R), self.dir / 'blades.obj')
        self.files['disc'] = _save(C.cylinder(radius=self.R, height=0.0012, sections=64), self.dir / 'disc.obj')
        self.files['ring'] = _save(trimesh.creation.annulus(self.R * 0.93, self.R, 0.0014, sections=64), self.dir / 'ring.obj')
        self.files['cblades'] = _save(blades(self.RC), self.dir / 'cblades.obj')
        self.files['cdisc'] = _save(C.cylinder(radius=self.RC, height=0.0012, sections=64), self.dir / 'cdisc.obj')
        self.files['cring'] = _save(trimesh.creation.annulus(self.RC * 0.93, self.RC, 0.0014, sections=64), self.dir / 'cring.obj')

    @staticmethod
    def _emit(c):
        r, g, b = c
        return f'<material><ambient>{r} {g} {b} 1</ambient><diffuse>{r} {g} {b} 1</diffuse><specular>0 0 0 1</specular><emissive>{r} {g} {b} 1</emissive></material>'
    def models(self, dst):
        M = dict(body=mat(self.body, rough=0.22, metal=0.05, spec=0.8), carbon=mat((0.07, 0.07, 0.08), rough=0.3, metal=0.3, spec=0.55),
                 accent=mat(self.accent, rough=0.3, spec=0.6), glass=mat((0.05, 0.08, 0.12), rough=0.05, metal=0.1, spec=0.95),
                 dark=mat((0.1, 0.1, 0.11), rough=0.2, metal=0.3, spec=0.8), motor=mat((0.2, 0.2, 0.22), rough=0.3, metal=0.6, spec=0.8),
                 led_r=self._emit((1, 0.1, 0.08)), led_g=self._emit((0.15, 1, 0.3)), led_w=self._emit((1, 1, 1)))
        vis = ''.join(f'<visual name="{k}"><geometry><mesh><uri>{self.files[k]}</uri></mesh></geometry>{M[k]}</visual>' for k in M)
        out = [f'<model name="{dst}__base_link"><static>false</static><link name="l"><gravity>false</gravity>{vis}</link></model>']
        def tm(col, tr): return f'<material><ambient>{col[0]} {col[1]} {col[2]} 1</ambient><diffuse>{col[0]} {col[1]} {col[2]} 1</diffuse><specular>0.3 0.3 0.3 1</specular></material><transparency>{tr}</transparency>'
        pc = (0.08, 0.08, 0.09)
        for i in range(5):
            d, r, b = ('disc', 'ring', 'blades') if i < 4 else ('cdisc', 'cring', 'cblades')
            out.append(f'<model name="{dst}__rotor_{i}"><static>false</static><link name="l"><gravity>false</gravity>'
                       f'<visual name="d"><cast_shadows>false</cast_shadows><geometry><mesh><uri>{self.files[d]}</uri></mesh></geometry>{tm(pc, 0.84)}</visual>'
                       f'<visual name="r"><cast_shadows>false</cast_shadows><geometry><mesh><uri>{self.files[r]}</uri></mesh></geometry>{tm(pc, 0.62)}</visual>'
                       f'<visual name="b"><geometry><mesh><uri>{self.files[b]}</uri></mesh></geometry>{tm(pc, 0.55)}</visual></link></model>')
            out.append(f'<model name="{dst}__prop_{i}"><static>false</static><link name="l"><gravity>false</gravity>'
                       f'<visual name="b"><geometry><mesh><uri>{self.files[b]}</uri></mesh></geometry>{mat(pc, rough=0.45, spec=0.5)}</visual></link></model>')
        return out

    def entries(self, dst, P, Rb, lift_on, cruise_on, rate=0.8):
        """P Nx3, Rb scipy Rotation (body FLU -> world ENU), lift_on/cruise_on bool per frame."""
        HIDE = np.array([0.0, 0.0, -300.0]); n = len(P)
        q = Rb.as_quat(); e = {f'{dst}__base_link': (P, np.c_[q[:, 3], q[:, :3]])}
        for i in range(5):
            if i < 4:
                x, y = self.ROT[i]; off = np.array([x, y, self.ZP]); base = Rb; sgn = self.SPIN[i]; on = lift_on
            else:
                off = np.array([self.XC, 0, 0]); base = Rb * Rot.from_euler('y', math.pi / 2); sgn = 1; on = cruise_on
            pos = P + Rb.apply(off)
            ang = np.arange(n) * rate * sgn + i * 0.9
            qq = (base * Rot.from_euler('z', ang[:, None])).as_quat()
            qs = (base * Rot.from_euler('z', np.full((n, 1), 0.6 + i * 0.7))).as_quat()
            on = np.asarray(on, bool)
            e[f'{dst}__rotor_{i}'] = (np.where(on[:, None], pos, HIDE), np.c_[qq[:, 3], qq[:, :3]])
            e[f'{dst}__prop_{i}'] = (np.where(on[:, None], HIDE, pos), np.c_[qs[:, 3], qs[:, :3]])
        return e
