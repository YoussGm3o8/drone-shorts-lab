"""Render-only model of ArduPilot's SITL glider (libraries/SITL/SIM_Glider.h: 9.07 kg, 0.928 m^2 wing, 1.827 m span,
0.508 m mean chord) as a high-altitude drop glider, plus the latex balloon that carries it. The sim hangs the glider
from a 50 m tether tied 1 m behind its centre of gravity, so it rides up nose-down.

Models: <dst>__base_link, __ail_l, __ail_r, __elev, __rud (surfaces hinge from the logged servo outputs),
<dst>__balloon_k for k in range(NB): the balloon in size steps (a pose can't scale a mesh), all parked far below
except the one in use; <dst>__tether (50 m line); <dst>__shred_k (burst pieces)."""
import math
import numpy as np
import trimesh
from trimesh import creation as C
from scipy.spatial.transform import Rotation as Rot
import r9
from sim import mat
from qplane import loft, _tube, _save, _ry
from aplane import part

class Glider:
    SPAN = 1.827; RT = 0.585; TT = 0.431          # (0.585 + 0.431) / 2 = 0.508 m mean chord, 0.928 m^2
    AIL = (0.42, 0.92, 0.26); ELEV_CF = 0.38; RUD_CF = 0.40
    HT = (0.62, 0.20, -0.92); FIN = (0.30, 0.22, -0.95)
    NB = 24; D0 = 2.0                              # balloon size steps, launch diameter (m)
    def __init__(self, tag='glider', body=(0.95, 0.95, 0.96), accent=(1.0, 0.36, 0.05), dark=(0.10, 0.11, 0.13)):
        self.dir = r9.MESH9 / tag; self.dir.mkdir(parents=True, exist_ok=True)
        self.body, self.accent, self.dk = body, accent, dark
        self.build()
    def chord(self, y): return self.RT - (self.RT - self.TT) * abs(y) / (self.SPAN / 2)
    def xle(self, y): return 0.25 * 0.508 + 0.03 - 0.0 * abs(y)       # straight leading edge, CG near the quarter chord
    def build(self):
        P = {'body': [], 'accent': [], 'dark': [], 'glass': []}
        b2 = self.SPAN / 2; zw = 0.045; inc = 1.5
        def st(y0, y1, n): return [(y, self.xle(y), self.chord(y), zw + 0.03 * abs(y) / b2) for y in np.linspace(y0, y1, n)]
        a0, a1, af = self.AIL
        for sgn in (-1, 1):
            segs = [(0.0, a0 * b2, 0.0, 1.0, 'body'), (a0 * b2, a1 * b2, 0.0, 1 - af, 'body'), (a1 * b2, b2, 0.0, 1.0, 'accent')]
            for y0, y1, s0, s1, mk in segs:
                ss = st(sgn * y0, sgn * y1, 4)
                if sgn < 0: ss = ss[::-1]
                P[mk].append(part(ss, s0, s1, 0.13, inc))
        # slender pod-and-boom fuselage, orange nose cone, dark sensor window
        xs = np.array([0.62, 0.60, 0.55, 0.45, 0.30, 0.12, -0.08, -0.25, -0.45, -0.70, -0.95, -1.06])
        hw = np.array([0.0, 0.035, 0.055, 0.072, 0.080, 0.080, 0.070, 0.050, 0.034, 0.026, 0.022, 0.0])
        hh = np.array([0.0, 0.035, 0.058, 0.080, 0.092, 0.094, 0.082, 0.058, 0.038, 0.028, 0.024, 0.0])
        zc = np.array([0.0, 0.0, 0.002, 0.004, 0.008, 0.010, 0.012, 0.016, 0.020, 0.024, 0.028, 0.03])
        P['body'].append(loft(xs, hw, hh, zc))
        P['accent'].append(loft(np.array([0.63, 0.61, 0.56, 0.48, 0.40]), np.array([0.0, 0.036, 0.057, 0.074, 0.078]),
                                np.array([0.0, 0.036, 0.060, 0.082, 0.090]), np.array([0.0, 0.0, 0.002, 0.004, 0.006])))
        P['glass'].append(loft(np.array([0.36, 0.33, 0.24, 0.15, 0.10]), np.array([0.0, 0.03, 0.04, 0.03, 0.0]),
                               np.array([0.0, 0.02, 0.03, 0.025, 0.0]), np.full(5, 0.085)))
        P['accent'].append(loft(np.array([-0.40, -0.55, -0.75, -0.92, -1.02]), np.array([0.0, 0.031, 0.027, 0.024, 0.0]),
                                np.array([0.0, 0.034, 0.030, 0.026, 0.0]), np.array([0.019, 0.021, 0.024, 0.027, 0.029])))
        # tailplane, fin
        hs, hc, hx = self.HT; hle = hx + 0.25 * hc
        P['body'].append(part([(y, hle, hc, 0.05) for y in np.linspace(-hs / 2, hs / 2, 5)], 0.0, 1 - self.ELEV_CF, 0.10))
        fh, fc, fx = self.FIN; fle = fx + 0.25 * fc
        def fst(z): return (z, fle - 0.10 * (z / fh), fc * (1.2 - 0.4 * z / fh), 0.03)
        P['body'].append(part([fst(z) for z in np.linspace(0.0, fh, 4)], 0.0, 1 - self.RUD_CF, 0.10, vertical=True))
        # tether ring under the boom, 1 m behind the c.g. (SIM_Glider tether_pos_bf)
        ring = C.torus(major_radius=0.025, minor_radius=0.005, major_sections=24, minor_sections=8); ring.apply_transform(_ry(math.pi / 2))
        ring.apply_translation([-1.0, 0, -0.035]); P['dark'].append(ring)
        P['dark'].append(_tube((-1.0, 0, -0.01), (-1.0, 0, -0.03), 0.006))
        self.files = {k: _save(v, self.dir / f'{k}.obj') for k, v in P.items() if v}
        def hinge_mesh(m, hinge): m.apply_translation(-np.asarray(hinge)); return m
        self.hinges = {}
        for nm, sgn in (('ail_l', 1), ('ail_r', -1)):
            ys = np.linspace(sgn * a0 * b2, sgn * a1 * b2, 4)
            if sgn < 0: ys = ys[::-1]
            ss = [(y, self.xle(y), self.chord(y), zw + 0.03 * abs(y) / b2) for y in ys]
            hp = np.array([self.xle(a0 * b2) - (1 - af) * self.chord(a0 * b2), sgn * a0 * b2, zw + 0.03 * a0])
            hq = np.array([self.xle(a1 * b2) - (1 - af) * self.chord(a1 * b2), sgn * a1 * b2, zw + 0.03 * a1])
            self.hinges[nm] = (hp, (hq - hp) / np.linalg.norm(hq - hp))
            self.files[nm] = _save(hinge_mesh(part(ss, 1 - af, 1.0, 0.13, inc), hp), self.dir / f'{nm}.obj')
        hp = np.array([hle - (1 - self.ELEV_CF) * hc, 0, 0.05]); self.hinges['elev'] = (hp, np.array([0, 1.0, 0]))
        self.files['elev'] = _save(hinge_mesh(part([(y, hle, hc, 0.05) for y in np.linspace(-hs / 2, hs / 2, 5)], 1 - self.ELEV_CF, 1.0, 0.10), hp), self.dir / 'elev.obj')
        h0 = np.array([fle - (1 - self.RUD_CF) * fc * 1.2, 0, 0.03]); h1 = np.array([fle - 0.10 - (1 - self.RUD_CF) * fc * 0.8, 0, 0.03 + fh])
        self.hinges['rud'] = (h0, (h1 - h0) / np.linalg.norm(h1 - h0))
        self.files['rud'] = _save(hinge_mesh(part([fst(z) for z in np.linspace(0.0, fh, 4)], 1 - self.RUD_CF, 1.0, 0.10, vertical=True), h0), self.dir / 'rud.obj')
        # balloon: latex envelope (slightly teardrop) with its neck at the origin, pointing down; NB size steps
        u = np.linspace(0, math.pi, 40)
        self.bsizes = self.D0 * np.geomspace(1.0, 4.4, self.NB)
        for k, D in enumerate(self.bsizes):
            r = D / 2
            prof_r = r * np.sin(u) * (1 - 0.10 * np.cos(u)); prof_z = r * (1 - np.cos(u)) * 1.05
            prof_r[-1] = 0.0; prof_r[0] = 0.0
            neck = [(0.0, 0.0), (0.06 * r, 0.0), (0.05 * r, 0.12 * r)]
            pts = np.r_[np.array(neck), np.c_[prof_r, prof_z + 0.12 * r][1:]]
            m = trimesh.creation.revolve(np.c_[pts[:, 0], pts[:, 1]], sections=48)
            self.files[f'balloon_{k}'] = _save(m, self.dir / f'balloon_{k}.obj')
        self.files['tether'] = _save(_tube((0, 0, 0), (0, 0, 50.0), 0.006, sec=6), self.dir / 'tether.obj')   # sim tether: 50 m, stretches ~6 cm
        # burst shreds: a few torn latex curls
        sh = []
        rng = np.random.default_rng(4)
        for k in range(14):
            a = rng.uniform(0.3, 0.9); m = C.icosphere(1, 1.0); m.vertices *= [a, a * 0.6, 0.05]
            self.files[f'shred_{k}'] = _save(m, self.dir / f'shred_{k}.obj')
        self.nshred = 14

    def mats(self):
        latex = (0.97, 0.96, 0.92)
        return dict(body=mat(self.body, rough=0.25, spec=0.8), accent=mat(self.accent, rough=0.3, spec=0.7),
                    dark=mat(self.dk, rough=0.4, metal=0.5), glass=mat((0.03, 0.04, 0.06), rough=0.05, metal=0.3, spec=1.0),
                    latex=mat(latex, rough=0.35, spec=0.9), line=mat((0.9, 0.9, 0.85), rough=0.8))
    def models(self, dst):
        M = self.mats()
        def v(k, m, nm=None): return f'<visual name="{nm or k}"><geometry><mesh><uri>{self.files[k]}</uri></mesh></geometry>{m}</visual>'
        def mod(name, vis): return f'<model name="{dst}__{name}"><static>false</static><link name="l"><gravity>false</gravity>{vis}</link></model>'
        out = [mod('base_link', ''.join(v(k, M[k]) for k in ('body', 'accent', 'dark', 'glass')))]
        for k in ('ail_l', 'ail_r', 'elev', 'rud'): out.append(mod(k, v(k, M['body'])))
        for k in range(self.NB): out.append(mod(f'balloon_{k}', v(f'balloon_{k}', M['latex'])))
        out.append(mod('tether', v('tether', M['line'])))
        for k in range(self.nshred): out.append(mod(f'shred_{k}', v(f'shred_{k}', M['latex'])))
        return out

    def balloon_index(self, D):
        return int(np.clip(np.searchsorted(self.bsizes, D), 0, self.NB - 1))

    def entries(self, dst, P, Rb, defl, bal=None, shreds=None, park=(0, 0, -5000.0)):
        """P Nx3 ENU, Rb body FLU->ENU, defl ail/elev/rud degrees per frame.
        bal: None or dict(P=Nx3 balloon neck ENU (NaN when gone), D=N diameters) -> balloon and tether.
        shreds: None or (K, N, 3) positions and (K, N, 4) quats (wxyz) of the burst pieces."""
        n = len(P); q = Rb.as_quat(); e = {f'{dst}__base_link': (P, np.c_[q[:, 3], q[:, :3]])}
        def hinge(nm, ang):
            hp, ax = self.hinges[nm]; Rh = Rb * Rot.from_rotvec(np.radians(ang)[:, None] * ax[None, :]); qq = Rh.as_quat()
            return P + Rb.apply(hp), np.c_[qq[:, 3], qq[:, :3]]
        a = np.asarray(defl['ail'], float); el = np.asarray(defl['elev'], float); ru = np.asarray(defl['rud'], float)
        e[f'{dst}__ail_l'] = hinge('ail_l', -a); e[f'{dst}__ail_r'] = hinge('ail_r', -a)
        e[f'{dst}__elev'] = hinge('elev', el); e[f'{dst}__rud'] = hinge('rud', -ru)
        I = np.tile([1.0, 0, 0, 0], (n, 1)); far = np.tile(np.asarray(park, float), (n, 1))
        bp = {k: far.copy() for k in range(self.NB)}
        tp = far.copy(); tq = I.copy()
        if bal is not None:
            att = P + Rb.apply([-1.0, 0, -0.035])
            for i in range(n):
                if np.all(np.isfinite(bal['P'][i])):
                    k = self.balloon_index(bal['D'][i]); bp[k][i] = bal['P'][i]
                    d = bal['P'][i] - att[i]; L = np.linalg.norm(d)
                    if L > 0.1:
                        r = Rot.align_vectors([d / L], [[0, 0, 1.0]])[0]
                        qq = r.as_quat(); tq[i] = [qq[3], qq[0], qq[1], qq[2]]; tp[i] = att[i]
        for k in range(self.NB): e[f'{dst}__balloon_{k}'] = (bp[k], I)
        e[f'{dst}__tether'] = (tp, tq)
        for k in range(self.nshred):
            if shreds is None: e[f'{dst}__shred_{k}'] = (far, I)
            else: e[f'{dst}__shred_{k}'] = (shreds[0][k], shreds[1][k])
        return e
