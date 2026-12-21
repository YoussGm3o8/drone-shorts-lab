"""Render-only visual model of the ArduMorph fixed-wing (examples/plane.toml, build-fixes branch), dressed as an
aerobatic sport plane: 1.8 m wing (0.42 m^2, 2 deg incidence), 0.56 m tailplane at x -0.68 (0.08 m^2), 0.26 m fin
at x -0.70 (0.04 m^2), ailerons from 45 to 90 % of the half span (25 % chord, 20 deg), elevator over 95 % of the
tailplane (35 % chord, 22 deg), rudder over 95 % of the fin (35 % chord, 25 deg). plane.toml has no motor entry, so
a 12 inch tractor prop sits at the nose. Symmetric section, as aerobatic wings use.

Body frame FLU, origin at the wing's aero centre. Models: <dst>__base_link, <dst>__ail_l, __ail_r, __elev, __rud,
<dst>__prop (blades) and <dst>__disc (blur), each posed every frame so the surfaces move with the logged servo outputs."""
import math
import numpy as np
import trimesh
from trimesh import creation as C
from shapely.geometry import Polygon
from scipy.spatial.transform import Rotation as Rot
import sim
from sim import mat, W
from qplane import loft, _tube, _save, _rx, _ry, _rz

MESH = W / 'assets' / 'mesh' / 'aplane'

def section(chord, s0, s1, t=0.13, n=14):
    """closed symmetric (NACA 00xx) section between chord fractions s0..s1, x = -s * chord (LE at 0, x forward)."""
    s = s0 + (s1 - s0) * (1 - np.cos(np.linspace(0, math.pi, n))) / 2
    yt = 5 * t * (0.2969 * np.sqrt(s) - 0.126 * s - 0.3516 * s ** 2 + 0.2843 * s ** 3 - 0.1036 * s ** 4)
    yt = np.maximum(yt, 0.0012 / max(chord, 1e-3))                    # keep a finite trailing edge
    up = np.c_[-s * chord, yt * chord]; lo = np.c_[-s * chord, -yt * chord]
    if s0 < 1e-6: return np.r_[up, lo[::-1][1:-1]]
    return np.r_[up, lo[::-1]]

def part(stations, s0, s1, t=0.13, incidence=0.0, vertical=False, x_hinge=None):
    """stations: (span, x_le, chord, z). If x_hinge is given the mesh is moved so the hinge line (s0 of each
    station, assumed straight) passes through the origin: then the part rotates about its hinge."""
    secs = []
    for y, xle, ch, z in stations:
        af = section(ch, s0, s1, t); c, s_ = math.cos(math.radians(incidence)), math.sin(math.radians(incidence))
        xz = np.c_[af[:, 0] * c - af[:, 1] * s_, af[:, 0] * s_ + af[:, 1] * c]
        if vertical: secs.append(np.c_[xle + xz[:, 0], xz[:, 1], np.full(len(af), y) + z])
        else: secs.append(np.c_[xle + xz[:, 0], np.full(len(af), y), z + xz[:, 1]])
    n = len(secs[0]); V = np.concatenate(secs); F = []
    for i in range(len(secs) - 1):
        for j in range(n):
            a = i * n + j; b = i * n + (j + 1) % n; c = (i + 1) * n + (j + 1) % n; d = (i + 1) * n + j; F += [(a, b, c), (a, c, d)]
    for k, s in ((0, secs[0]), (len(secs) - 1, secs[-1])):
        ci = len(V); V = np.r_[V, [s.mean(0)]]
        for j in range(n): F.append((ci, k * n + j, k * n + (j + 1) % n))
    m = trimesh.Trimesh(V, np.array(F), process=True)
    if m.volume < 0: m.invert()
    return m

class AeroPlane:
    SPAN = 1.8; RT = 0.265; TT = 0.202            # root/tip chord: (0.265 + 0.202) / 2 * 1.8 = 0.42 m^2
    AIL = (0.45, 0.90, 0.25, 20.0); ELEV = (0.95, 0.35, 22.0); RUDD = (0.95, 0.35, 25.0)
    HT = (0.56, 0.143, -0.68); FIN = (0.26, 0.154, -0.70, 0.10)
    RP = 0.152; XP = 0.47
    def __init__(self, tag='ap_red', body=(0.96, 0.96, 0.97), red=(0.84, 0.06, 0.09), blue=(0.05, 0.10, 0.32)):
        self.dir = MESH / tag; self.dir.mkdir(parents=True, exist_ok=True)
        self.body, self.red, self.blue = body, red, blue
        self.build()
    # wing planform: LE line (slight sweep from the taper), quarter chord at x -0.03 at the mean chord
    def chord(self, y): return self.RT - (self.RT - self.TT) * abs(y) / (self.SPAN / 2)
    def xle(self, y): return -0.03 + 0.25 * 0.2335 + 0.25 * (0.2335 - self.chord(y))
    def build(self):
        P = {}
        b2 = self.SPAN / 2; inc = 2.0; zw = 0.012
        def st(y0, y1, n): return [(y, self.xle(y), self.chord(y), zw) for y in np.linspace(y0, y1, n)]
        a0, a1, af, _ = self.AIL
        P['body'] = []; P['red'] = []; P['blue'] = []
        # main wing: full chord inboard and at the tips, front 75 % where the ailerons are
        for sgn in (-1, 1):
            segs = [(0.0, a0 * b2, 0.0, 1.0, 'body'), (a0 * b2, a1 * b2, 0.0, 1 - af, 'body'), (a1 * b2, 0.93 * b2, 0.0, 1.0, 'blue'), (0.93 * b2, b2, 0.0, 1.0, 'red')]
            for y0, y1, s0, s1, mk in segs:
                ss = st(sgn * y0, sgn * y1, 4)
                if sgn < 0: ss = ss[::-1]
                P[mk].append(part(ss, s0, s1, 0.14, inc))
            # red sunburst stripe on the inner wing
            ss = [(sgn * y, self.xle(y) + 0.0008, self.chord(y) * 0.55, zw) for y in np.linspace(0.16, 0.30, 3)]
            if sgn < 0: ss = ss[::-1]
            P['red'].append(part(ss, 0.0, 1.0, 0.146, inc))
        # fuselage: rounded box-ish sport body, canopy, cowl
        xs = np.array([0.455, 0.45, 0.42, 0.36, 0.25, 0.10, -0.05, -0.20, -0.38, -0.55, -0.70, -0.78])
        hw = np.array([0.0, 0.040, 0.055, 0.062, 0.064, 0.062, 0.056, 0.046, 0.034, 0.024, 0.016, 0.008])
        hh = np.array([0.0, 0.040, 0.058, 0.072, 0.080, 0.082, 0.076, 0.064, 0.048, 0.034, 0.024, 0.012])
        zc = np.array([0.0, 0.0, 0.0, 0.002, 0.004, 0.006, 0.010, 0.016, 0.022, 0.028, 0.032, 0.034])
        P['body'].append(loft(xs, hw, hh, zc))
        cow = loft(np.array([0.462, 0.455, 0.43, 0.38, 0.30]), np.array([0.0, 0.041, 0.057, 0.064, 0.066]), np.array([0.0, 0.041, 0.059, 0.074, 0.081]), np.zeros(5) + 0.001)
        P['red'].append(cow)
        P['glass'] = [loft(np.array([0.24, 0.20, 0.12, 0.02, -0.08, -0.14]), np.array([0.0, 0.034, 0.046, 0.044, 0.030, 0.0]),
                           np.array([0.0, 0.03, 0.05, 0.052, 0.036, 0.0]), np.array([0.072, 0.074, 0.082, 0.086, 0.080, 0.070]))]
        # red belly-to-tail flash and blue spine stripe
        P['red'].append(loft(np.array([-0.30, -0.40, -0.55, -0.70, -0.77]), np.array([0.0, 0.036, 0.026, 0.0175, 0.0]), np.array([0.0, 0.051, 0.037, 0.026, 0.0]), np.array([0.019, 0.023, 0.028, 0.032, 0.034])))
        # tailplane (front 65 % fixed) and its tips
        hs, hc, hx = self.HT; e_sp, e_cf, _ = self.ELEV; hle = hx + 0.25 * hc
        P['body'].append(part([(y, hle, hc, 0.032) for y in np.linspace(-e_sp * hs / 2, e_sp * hs / 2, 5)], 0.0, 1 - e_cf, 0.10))
        for sgn in (-1, 1):
            ss = [(sgn * y, hle, hc, 0.032) for y in (e_sp * hs / 2, hs / 2)]
            if sgn < 0: ss = ss[::-1]
            P['red'].append(part(ss, 0.0, 1.0, 0.10))
        # fin (front 65 %) with a blue cap
        fh, fc, fx, fz = self.FIN; fle = fx + 0.25 * fc; r_sp, r_cf, _ = self.RUDD
        P['body'].append(part([(z, fle - 0.04 * (z / fh), fc * (1.15 - 0.3 * z / fh), 0.03) for z in np.linspace(0.0, r_sp * fh, 4)], 0.0, 1 - r_cf, 0.10, vertical=True))
        P['blue'].append(part([(z, fle - 0.04 * (z / fh), fc * (1.15 - 0.3 * z / fh), 0.03) for z in (r_sp * fh, fh)], 0.0, 1.0, 0.10, vertical=True))
        # main gear: aluminium bow + spats, tail wheel
        for sgn in (-1, 1):
            P.setdefault('metal', []).append(_tube((0.16, sgn * 0.03, -0.06), (0.17, sgn * 0.17, -0.24), 0.006))
            sp = loft(np.array([0.24, 0.22, 0.17, 0.11, 0.08]), np.array([0.0, 0.016, 0.022, 0.016, 0.0]), np.array([0.0, 0.03, 0.04, 0.03, 0.0]), np.full(5, -0.255))
            sp.apply_translation([0.0, sgn * 0.17, 0.0]); P['red'].append(sp)
        P['metal'].append(_tube((-0.74, 0, 0.0), (-0.78, 0, -0.04), 0.003))
        # spinner and motor stub
        spn = C.cone(radius=0.034, height=0.07, sections=40); spn.apply_transform(_ry(math.pi / 2)); spn.apply_translation([self.XP + 0.004, 0, 0.0]); P['metal'].append(spn)
        # smoke pipe under the tail
        P['dark'] = [_tube((-0.50, 0, -0.03), (-0.80, 0, -0.012), 0.008)]
        # nav lights: red left tip (y+), green right tip (y-), white tail
        P['led_r'] = [C.icosphere(2, 0.011).apply_translation([self.xle(b2) - 0.05, b2 + 0.004, zw])]
        P['led_g'] = [C.icosphere(2, 0.011).apply_translation([self.xle(b2) - 0.05, -b2 - 0.004, zw])]
        P['led_w'] = [C.icosphere(2, 0.009).apply_translation([fle - fc * 0.6, 0, fh + 0.04])]
        self.files = {k: _save(v, self.dir / f'{k}.obj') for k, v in P.items()}
        # moving surfaces, each with its hinge line through the origin
        def hinge_mesh(m, hinge): m.apply_translation(-np.asarray(hinge)); return m
        self.hinges = {}
        for nm, sgn in (('ail_l', 1), ('ail_r', -1)):
            ys = np.linspace(sgn * a0 * b2, sgn * a1 * b2, 4)
            if sgn < 0: ys = ys[::-1]
            ss = [(y, self.xle(y), self.chord(y), zw) for y in ys]
            hp = np.array([self.xle(sgn * a0 * b2) - (1 - af) * self.chord(a0 * b2), sgn * a0 * b2, zw])
            hq = np.array([self.xle(sgn * a1 * b2) - (1 - af) * self.chord(a1 * b2), sgn * a1 * b2, zw])
            self.hinges[nm] = (hp, (hq - hp) / np.linalg.norm(hq - hp))
            self.files[nm] = _save(hinge_mesh(part(ss, 1 - af, 1.0, 0.14, inc), hp), self.dir / f'{nm}.obj')
        hp = np.array([hle - (1 - e_cf) * hc, 0, 0.032]); self.hinges['elev'] = (hp, np.array([0, 1.0, 0]))
        self.files['elev'] = _save(hinge_mesh(part([(y, hle, hc, 0.032) for y in np.linspace(-e_sp * hs / 2, e_sp * hs / 2, 5)], 1 - e_cf, 1.0, 0.10), hp), self.dir / 'elev.obj')
        h0 = np.array([fle - (1 - r_cf) * fc * 1.15, 0, 0.03]); h1 = np.array([fle - 0.04 * r_sp - (1 - r_cf) * fc * (1.15 - 0.3 * r_sp), 0, 0.03 + r_sp * fh])
        self.hinges['rud'] = (h0, (h1 - h0) / np.linalg.norm(h1 - h0))
        rm = part([(z, fle - 0.04 * (z / fh), fc * (1.15 - 0.3 * z / fh), 0.03) for z in np.linspace(0.0, r_sp * fh, 4)], 1 - r_cf, 1.0, 0.10, vertical=True)
        self.files['rud'] = _save(hinge_mesh(rm, h0), self.dir / 'rud.obj')
        # prop: two blades in the body y-z plane, axis along x
        bl = []
        for k in range(2):
            b = C.extrude_polygon(Polygon([(0.02, -0.012), (self.RP * 0.4, -0.02), (self.RP * 0.95, -0.011), (self.RP, 0), (self.RP * 0.95, 0.008), (self.RP * 0.4, 0.014), (0.02, 0.012)]), 0.005)
            b.apply_transform(_rx(math.radians(14))); b.apply_transform(_rz(math.pi * k)); bl.append(b)
        pm = trimesh.util.concatenate(bl); pm.apply_transform(_ry(math.pi / 2))
        self.files['prop'] = _save(pm, self.dir / 'prop.obj')
        dm = C.cylinder(radius=self.RP, height=0.002, sections=64); dm.apply_transform(_ry(math.pi / 2)); self.files['disc'] = _save(dm, self.dir / 'disc.obj')

    @staticmethod
    def _emit(c):
        r, g, b = c
        return f'<material><ambient>{r} {g} {b} 1</ambient><diffuse>{r} {g} {b} 1</diffuse><specular>0 0 0 1</specular><emissive>{r} {g} {b} 1</emissive></material>'
    def mats(self, ghost=None):
        if ghost is not None:
            g = f'<material><ambient>{ghost[0]} {ghost[1]} {ghost[2]} 1</ambient><diffuse>{ghost[0]} {ghost[1]} {ghost[2]} 1</diffuse><specular>0.2 0.2 0.2 1</specular><emissive>{ghost[0] * 0.6} {ghost[1] * 0.6} {ghost[2] * 0.6} 1</emissive></material><transparency>0.55</transparency>'
            return {k: g for k in ('body', 'red', 'blue', 'glass', 'metal', 'dark')}
        return dict(body=mat(self.body, rough=0.18, metal=0.05, spec=0.9), red=mat(self.red, rough=0.22, spec=0.85), blue=mat(self.blue, rough=0.25, spec=0.8),
                    glass=mat((0.04, 0.06, 0.09), rough=0.04, metal=0.2, spec=1.0), metal=mat((0.7, 0.71, 0.74), rough=0.2, metal=0.9, spec=0.9),
                    dark=mat((0.12, 0.12, 0.13), rough=0.4, metal=0.4), led_r=self._emit((1, 0.1, 0.08)), led_g=self._emit((0.15, 1, 0.3)), led_w=self._emit((1, 1, 1)))
    def models(self, dst, ghost=None):
        M = self.mats(ghost); sh = '' if ghost is None else '<cast_shadows>false</cast_shadows>'
        def v(k, m): return f'<visual name="{k}">{sh}<geometry><mesh><uri>{self.files[k]}</uri></mesh></geometry>{m}</visual>'
        vis = ''.join(v(k, M[k]) for k in M)
        out = [f'<model name="{dst}__base_link"><static>false</static><link name="l"><gravity>false</gravity>{vis}</link></model>']
        surf = M['body'] if ghost is not None else mat(self.body, rough=0.2, spec=0.85)
        surf_r = M['red'] if ghost is not None else mat(self.red, rough=0.22, spec=0.85)
        for k in ('ail_l', 'ail_r', 'elev', 'rud'):
            out.append(f'<model name="{dst}__{k}"><static>false</static><link name="l"><gravity>false</gravity>{v(k, surf_r if k == "rud" else surf)}</link></model>')
        if ghost is None:
            pc = (0.07, 0.07, 0.08)
            out.append(f'<model name="{dst}__prop"><static>false</static><link name="l"><gravity>false</gravity>{v("prop", mat(pc, rough=0.4, spec=0.5))}</link></model>')
            out.append(f'<model name="{dst}__disc"><static>false</static><link name="l"><gravity>false</gravity><visual name="d"><cast_shadows>false</cast_shadows><geometry><mesh><uri>{self.files["disc"]}</uri></mesh></geometry>'
                       f'<material><ambient>{pc[0]} {pc[1]} {pc[2]} 1</ambient><diffuse>{pc[0]} {pc[1]} {pc[2]} 1</diffuse></material><transparency>0.8</transparency></visual></link></model>')
        return out

    def entries(self, dst, P, Rb, defl, prop_ang=None, ghost=False):
        """P Nx3 world ENU, Rb Rotation body FLU -> ENU, defl dict ail/elev/rud in degrees per frame
        (ail positive = right roll: left aileron down; elev positive = nose up: trailing edge up; rud positive =
        nose left: trailing edge left)."""
        n = len(P); q = Rb.as_quat(); e = {f'{dst}__base_link': (P, np.c_[q[:, 3], q[:, :3]])}
        def hinge(nm, ang):
            hp, ax = self.hinges[nm]
            Rh = Rb * Rot.from_rotvec(np.radians(ang)[:, None] * ax[None, :])
            qq = Rh.as_quat(); return P + Rb.apply(hp), np.c_[qq[:, 3], qq[:, :3]]
        a = np.asarray(defl['ail'], float); el = np.asarray(defl['elev'], float); ru = np.asarray(defl['rud'], float)
        # a positive rotation about +y lifts a trailing edge (it sits at -x from the hinge). Left aileron axis is +y,
        # right aileron axis -y: -a puts the left TE down and the right TE up for a right roll.
        e[f'{dst}__ail_l'] = hinge('ail_l', -a)
        e[f'{dst}__ail_r'] = hinge('ail_r', -a)
        e[f'{dst}__elev'] = hinge('elev', el)           # TE up, nose up
        e[f'{dst}__rud'] = hinge('rud', -ru)            # TE left (+y) = negative about +z
        if not ghost:
            pa = np.zeros(n) if prop_ang is None else prop_ang
            Rp = Rb * Rot.from_euler('x', np.asarray(pa)[:, None]); qp = Rp.as_quat()
            pp = P + Rb.apply([self.XP - 0.01, 0, 0])
            e[f'{dst}__prop'] = (pp, np.c_[qp[:, 3], qp[:, :3]])
            e[f'{dst}__disc'] = (pp, np.c_[q[:, 3], q[:, :3]])
        return e
