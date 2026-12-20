"""Render-only visual models for ArduMorph airframes: carbon frames, motor bells, batteries, canopies,
LEDs and props, built as OBJ meshes from the airframe's rotor layout. The sim keeps ArduMorph's own model;
these replace its grey boxes only in the render world.

Each airframe becomes several visual models posed from the recorded links:
  <dst>__base_link   frame, motors, battery, canopy, LEDs (one model, several meshes, each its own material)
  <dst>__rotor_i     spinning prop: faint disc + blurred blade ghosts (yawed per frame)
  <dst>__prop_i      stopped prop: solid blades
"""
import math, os
from pathlib import Path
import numpy as np
import trimesh
from trimesh import creation as C
from shapely.geometry import Polygon, Point, box as sbox
from shapely.ops import unary_union
from scipy.spatial.transform import Rotation as Rot
import sim, am
from sim import mat, W

MESH = W / 'assets' / 'mesh' / 'am'

def _rz(a): return trimesh.transformations.rotation_matrix(a, [0, 0, 1])
def _ry(a): return trimesh.transformations.rotation_matrix(a, [0, 1, 0])
def _rx(a): return trimesh.transformations.rotation_matrix(a, [1, 0, 0])
def _t(x, y, z): return trimesh.transformations.translation_matrix([x, y, z])

def _plate(poly, z0, th):
    m = C.extrude_polygon(poly.buffer(0), th); m.apply_translation([0, 0, z0]); return m

def _cyl(r, h, x=0, y=0, z=0, sections=40):
    m = C.cylinder(radius=r, height=h, sections=sections); m.apply_translation([x, y, z]); return m

def _rbox(sx, sy, sz, r=None, x=0, y=0, z=0):
    """box with rounded vertical edges."""
    r = min(sx, sy) * 0.18 if r is None else r
    p = sbox(-sx / 2 + r, -sy / 2 + r, sx / 2 - r, sy / 2 - r).buffer(r, quad_segs=6)
    m = C.extrude_polygon(p, sz); m.apply_translation([x, y, z - sz / 2]); return m

def _save(m, path):
    if isinstance(m, list): m = trimesh.util.concatenate([q for q in m if q is not None])
    m.export(str(path), file_type='obj', include_normals=True)
    return str(path)

def _arm_poly(p0, p1, w0, w1):
    d = np.asarray(p1[:2]) - np.asarray(p0[:2]); L = np.linalg.norm(d); u = d / L; n = np.array([-u[1], u[0]])
    a = np.asarray(p0[:2]); b = np.asarray(p1[:2])
    return Polygon([a + n * w0 / 2, b + n * w1 / 2, b - n * w1 / 2, a - n * w0 / 2])

STYLES = {
    'racer':  dict(frame=(0.05, 0.05, 0.055), accent=(1.0, 0.32, 0.06), bell=(1.0, 0.36, 0.08), wrap=(0.10, 0.10, 0.11), strap=(1.0, 0.32, 0.06), prop=(1.0, 0.42, 0.10), canopy='racer'),
    'lab':    dict(frame=(0.07, 0.07, 0.08), accent=(0.10, 0.65, 0.95), bell=(0.75, 0.76, 0.80), wrap=(0.12, 0.14, 0.18), strap=(0.1, 0.55, 0.95), prop=(0.08, 0.08, 0.09), canopy='shell', shell=(0.93, 0.94, 0.96)),
    'arctic': dict(frame=(0.06, 0.06, 0.07), accent=(1.0, 0.42, 0.05), bell=(0.20, 0.22, 0.25), wrap=(0.12, 0.14, 0.18), strap=(1.0, 0.42, 0.05), prop=(0.08, 0.08, 0.09), canopy='shell', shell=(1.0, 0.45, 0.08)),
    'heavy':  dict(frame=(0.06, 0.06, 0.07), accent=(1.0, 0.78, 0.05), bell=(0.15, 0.15, 0.17), wrap=(0.12, 0.14, 0.18), strap=(1.0, 0.78, 0.05), prop=(0.08, 0.08, 0.09), canopy='shell', shell=(1.0, 0.78, 0.08)),
    'show':   dict(frame=(0.08, 0.08, 0.09), accent=(0.9, 0.9, 0.95), bell=(0.30, 0.30, 0.33), wrap=(0.12, 0.14, 0.18), strap=(0.2, 0.2, 0.22), prop=(0.12, 0.12, 0.13), canopy='mini', shell=(0.92, 0.92, 0.95)),
    'cf':     dict(frame=(0.10, 0.45, 0.25), accent=(0.95, 0.95, 0.95), bell=(0.70, 0.70, 0.72), wrap=(0.9, 0.9, 0.92), strap=(0.9, 0.9, 0.92), prop=(0.85, 0.85, 0.88), canopy='pcb'),
}

class Multirotor:
    """build(kind, style) writes meshes; models(dst) gives the visual model XML; entries(...) the replay poses."""
    def __init__(self, kind, style='racer', tag=None, legs=False, gps=None, scale_body=1.0, extra=None):
        self.kind = kind; self.st = dict(STYLES[style]) if isinstance(style, str) else dict(style)
        self.tag = tag or f'{kind}_{style if isinstance(style, str) else "c"}'
        self.rot = am.rotors(kind); self.n = len(self.rot)
        self.dir = MESH / self.tag; self.dir.mkdir(parents=True, exist_ok=True)
        self.legs = legs; self.gps = gps; self.extra = extra or []
        self.build()

    def build(self):
        st = self.st; P = [np.array(p[:3]) for _, p, _ in self.rot]; R = self.rot[0][2]
        L = float(np.mean([np.linalg.norm(p[:2]) for p in P])); self.L = L; self.R = R
        s = L / 0.113          # 1.0 for a 5-inch racer (motor at 113 mm from the centre)
        self.s = s
        mz = 0.0                # motor mount height in base_link frame (rotor link z is the prop plane)
        zprop = float(np.mean([p[2] for p in P]))
        racer = st['canopy'] in ('racer', 'pcb')
        th = 0.004 * s ** 0.6 if racer else 0.003 * s ** 0.6
        parts = {}
        # ---- frame: plates + arms ----
        if racer:
            core = sbox(-0.045 * s, -0.024 * s, 0.045 * s, 0.024 * s).buffer(0.008 * s)
            arms = [_arm_poly((0, 0), p, 0.020 * s, 0.017 * s) for p in P]
            pads = [Point(p[0], p[1]).buffer(0.016 * s, quad_segs=10) for p in P]
            bottom = unary_union([core] + arms + pads)
            # lightening holes in the arms
            holes = [Point(*(p[:2] * 0.62)).buffer(0.0045 * s) for p in P] + [Point(*(p[:2] * 0.42)).buffer(0.004 * s) for p in P]
            bottom = bottom.difference(unary_union(holes))
            top = sbox(-0.040 * s, -0.021 * s, 0.040 * s, 0.021 * s).buffer(0.006 * s)
            self.zb = zprop - 0.024 * s     # bottom plate under the motors
            zb = self.zb; zt = zb + 0.026 * s
            parts['frame'] = [_plate(bottom, zb - th, th), _plate(top, zt, th * 0.6)]
            # standoffs
            parts['accent'] = [_cyl(0.0028 * s, zt - zb, x, y, (zb + zt) / 2, 16) for x in (-0.034 * s, 0.034 * s) for y in (-0.016 * s, 0.016 * s)]
            # FPV camera between the plates, tilted up 25 deg
            cam = _rbox(0.016 * s, 0.019 * s, 0.019 * s, 0.003 * s)
            lens = _cyl(0.0065 * s, 0.010 * s, 0, 0, 0, 24); lens.apply_transform(_ry(math.pi / 2)); lens.apply_translation([0.011 * s, 0, 0])
            camm = trimesh.util.concatenate([cam, lens]); camm.apply_transform(_ry(-math.radians(25))); camm.apply_translation([0.040 * s, 0, (zb + zt) / 2])
            parts['cam'] = [camm]
            glass = _cyl(0.0048 * s, 0.0015 * s, 0, 0, 0, 24); glass.apply_transform(_ry(math.pi / 2)); glass.apply_translation([0.0165 * s, 0, 0])
            glass.apply_transform(_ry(-math.radians(25))); glass.apply_translation([0.040 * s, 0, (zb + zt) / 2]); parts['glass'] = [glass]
            # battery on top with a strap
            bx, by, bz = 0.075 * s, 0.036 * s, 0.034 * s
            parts['battery'] = [_rbox(bx, by, bz, 0.005 * s, -0.004 * s, 0, zt + th * 0.6 + bz / 2)]
            parts['strap'] = [_rbox(0.016 * s, by + 0.003 * s, bz + 0.003 * s, 0.003 * s, -0.004 * s, 0, zt + th * 0.6 + bz / 2)]
            # VTX antenna at the rear
            ant = _cyl(0.0022 * s, 0.05 * s, 0, 0, 0.025 * s, 12); ant.apply_transform(_ry(-math.radians(35))); ant.apply_translation([-0.045 * s, 0, zt])
            cap = C.icosphere(2, 0.006 * s); cap.apply_translation([-0.045 * s - 0.05 * s * math.sin(math.radians(35)), 0, zt + 0.05 * s * math.cos(math.radians(35))])
            parts['ant'] = [ant, cap]
            led_z = zb - th - 0.001
        else:
            hub_r = max(0.06 * s ** 0.8, 0.05)
            self.zb = mz - zprop - 0.030 * s ** 0.7
            zb = self.zb
            hub = Point(0, 0).buffer(hub_r, quad_segs=24)
            # arm clamps on the hub rim
            clamps = [Point(*(p[:2] / np.linalg.norm(p[:2]) * hub_r)).buffer(0.018 * s ** 0.7) for p in P]
            plate = unary_union([hub] + clamps)
            parts['frame'] = [_plate(plate, zb - th, th), _plate(plate, zb + 0.032 * s ** 0.7, th)]
            # round carbon tube arms
            tr = 0.010 * s ** 0.75
            tubes = []
            for p in P:
                d = p[:2]; Lr = np.linalg.norm(d); a = math.atan2(d[1], d[0])
                t = _cyl(tr, Lr - 0.01, 0, 0, 0, 20); t.apply_transform(_ry(math.pi / 2)); t.apply_translation([(Lr - 0.01) / 2, 0, 0])
                t.apply_transform(_rz(a)); t.apply_translation([0, 0, zb + 0.016 * s ** 0.7]); tubes.append(t)
                # motor mount block at the tip
                mm = _rbox(0.04 * s ** 0.7, 0.04 * s ** 0.7, 0.012 * s ** 0.7, 0.006, 0, 0, 0); mm.apply_transform(_rz(a)); mm.apply_translation([d[0], d[1], zb + 0.016 * s ** 0.7 + tr]); tubes.append(mm)
            parts['frame'] += tubes
            # canopy shell / mini dome
            sh = C.icosphere(4, 1.0); v = sh.vertices; keep = v[:, 2] > -0.15
            sh.update_faces(keep[sh.faces].all(1)); sh.remove_unreferenced_vertices()
            rr = hub_r * (0.95 if st['canopy'] == 'shell' else 0.7)
            sh.apply_scale([rr * 1.25, rr, rr * 0.55]); sh.apply_translation([0, 0, zb + 0.032 * s ** 0.7 + th])
            parts['shell'] = [sh]
            # battery under the hub
            bx, by, bz = hub_r * 1.5, hub_r * 0.7, 0.04 * s ** 0.7
            parts['battery'] = [_rbox(bx, by, bz, 0.008, 0, 0, zb - th - bz / 2 - 0.004)]
            parts['strap'] = [_rbox(0.02 * s ** 0.6, by + 0.004, bz + 0.004, 0.004, 0, 0, zb - th - bz / 2 - 0.004)]
            parts['accent'] = []
            if self.gps or st['canopy'] == 'shell':
                h = 0.09 * s ** 0.6; zt = zb + 0.032 * s ** 0.7 + th + rr * 0.55
                parts['accent'] += [_cyl(0.004 * s ** 0.6, h, -hub_r * 0.5, 0, zt + h / 2 - rr * 0.3, 12)]
                parts['gps'] = [_cyl(0.028 * s ** 0.6, 0.012 * s ** 0.6, -hub_r * 0.5, 0, zt + h - rr * 0.3, 30)]
            led_z = zb + 0.016 * s ** 0.7 - tr - 0.002
            if self.legs:
                lg = []
                hl = 0.12 * s ** 0.7 + bz
                for sy in (-1, 1):
                    for sx in (-1, 1):
                        leg = _cyl(0.005 * s ** 0.7, hl, 0, 0, -hl / 2, 12); leg.apply_transform(_rx(sy * math.radians(14))); leg.apply_transform(_ry(-sx * math.radians(8)))
                        leg.apply_translation([sx * hub_r * 0.55, sy * hub_r * 0.5, zb - th]); lg.append(leg)
                    sk = _cyl(0.006 * s ** 0.7, hub_r * 2.4, 0, 0, 0, 12); sk.apply_transform(_ry(math.pi / 2))
                    sk.apply_translation([0, sy * (hub_r * 0.5 + hl * math.sin(math.radians(14))), zb - th - hl * math.cos(math.radians(14))]); lg.append(sk)
                parts['legs'] = lg
                self.foot_z = zb - th - hl * math.cos(math.radians(14))
        # ---- motors ----
        sr = 0.0135 * s ** 0.8; bell, base, cap = [], [], []
        for p in P:
            x, y, zp = p; z0 = zb if racer else zb + 0.016 * s ** 0.7 + 0.01 * s ** 0.75 + 0.012 * s ** 0.7
            hgt = zp - 0.004 - z0
            base.append(_cyl(sr * 1.05, hgt * 0.35, x, y, z0 + hgt * 0.175, 32))
            bell.append(_cyl(sr * 1.1, hgt * 0.55, x, y, z0 + hgt * 0.35 + hgt * 0.275, 40))
            cap.append(_cyl(sr * 0.45, hgt * 0.18, x, y, z0 + hgt * 0.9 + hgt * 0.09, 24))
        parts['bell'] = bell; parts['mbase'] = base; parts['mcap'] = cap
        # ---- LEDs under the arm tips: front white/green, rear red ----
        fl, rl = [], []
        for p in P:
            d = p[:2] * 0.82; led = _rbox(0.012 * s ** 0.7, 0.006 * s ** 0.7, 0.003 * s ** 0.7, 0.002, d[0], d[1], led_z)
            (fl if p[0] > 0 else rl).append(led)
        parts['led_f'] = fl; parts['led_r'] = rl
        for e in self.extra: e(self, parts)
        self.files = {k: _save(v, self.dir / f'{k}.obj') for k, v in parts.items() if v}
        # ---- props ----
        self.zp = zprop
        nb = 3 if racer else 2
        self.nb = nb
        blades = []
        for k in range(nb):
            bl = C.extrude_polygon(Polygon([(0.012 * s, -0.006 * s), (R * 0.55, -0.011 * s), (R * 0.97, -0.006 * s), (R, 0.0), (R * 0.97, 0.004 * s), (R * 0.55, 0.008 * s), (0.012 * s, 0.006 * s)]).buffer(0), 0.0018 * s ** 0.6)
            bl.apply_transform(_rx(math.radians(12))); bl.apply_transform(_rz(2 * math.pi * k / nb)); blades.append(bl)
        hub = _cyl(0.008 * s ** 0.8, 0.008 * s ** 0.7, 0, 0, 0.004, 24)
        self.files['blades'] = _save(blades + [hub], self.dir / 'blades.obj')
        disc = _cyl(R, 0.0012, 0, 0, 0.002, 64); self.files['disc'] = _save(disc, self.dir / 'disc.obj')
        ring = trimesh.creation.annulus(R * 0.93, R, 0.0014, sections=64); ring.apply_translation([0, 0, 0.002]); self.files['ring'] = _save(ring, self.dir / 'ring.obj')

    # ---------------- models ----------------
    def _mats(self):
        st = self.st
        carbon = mat(st['frame'], rough=0.32, metal=0.25, spec=0.55)
        return dict(frame=carbon, accent=mat(st['accent'], rough=0.3, metal=0.25, spec=0.7), cam=mat((0.08, 0.08, 0.09), rough=0.5),
                    glass=mat((0.05, 0.08, 0.12), rough=0.05, metal=0.1, spec=0.95), battery=mat(st['wrap'], rough=0.4, spec=0.5),
                    strap=mat(st['strap'], rough=0.7), ant=mat((0.12, 0.12, 0.13), rough=0.6), shell=mat(st.get('shell', (0.9, 0.9, 0.92)), rough=0.18, metal=0.05, spec=0.9),
                    gps=mat((0.12, 0.12, 0.13), rough=0.3, spec=0.6), legs=carbon, bell=mat(st['bell'], rough=0.3, metal=0.25, spec=0.8),
                    mbase=mat((0.10, 0.10, 0.11), rough=0.4, metal=0.5), mcap=mat((0.75, 0.75, 0.78), rough=0.2, metal=0.9),
                    led_f=self._emit((0.85, 1.0, 0.9)), led_r=self._emit((1.0, 0.12, 0.08)))

    @staticmethod
    def _emit(c, k=1.0):
        r, g, b = c
        return (f'<material><ambient>{r} {g} {b} 1</ambient><diffuse>{r} {g} {b} 1</diffuse><specular>0 0 0 1</specular>'
                f'<emissive>{r*k} {g*k} {b*k} 1</emissive></material>')

    def body_model(self, name, led=None, extra_vis=''):
        M = self._mats()
        if led is not None: M['led_f'] = self._emit(led); M['led_r'] = self._emit(led)
        vis = ''.join(f'<visual name="{k}"><geometry><mesh><uri>{f}</uri></mesh></geometry>{M.get(k, M["frame"])}</visual>'
                      for k, f in self.files.items() if k not in ('blades', 'disc', 'ring'))
        return f'<model name="{name}"><static>false</static><link name="l"><gravity>false</gravity>{vis}{extra_vis}</link></model>'

    def rotor_model(self, name):
        """spinning prop: faint disc, tip ring and translucent blade ghosts."""
        c = self.st['prop']
        def tm(col, tr):
            return f'<material><ambient>{col[0]} {col[1]} {col[2]} 1</ambient><diffuse>{col[0]} {col[1]} {col[2]} 1</diffuse><specular>0.3 0.3 0.3 1</specular></material><transparency>{tr}</transparency>'
        return (f'<model name="{name}"><static>false</static><link name="l"><gravity>false</gravity>'
                f'<visual name="d"><cast_shadows>false</cast_shadows><geometry><mesh><uri>{self.files["disc"]}</uri></mesh></geometry>{tm(c, 0.82)}</visual>'
                f'<visual name="r"><cast_shadows>false</cast_shadows><geometry><mesh><uri>{self.files["ring"]}</uri></mesh></geometry>{tm(c, 0.6)}</visual>'
                f'<visual name="b"><cast_shadows>true</cast_shadows><geometry><mesh><uri>{self.files["blades"]}</uri></mesh></geometry>{tm(c, 0.5)}</visual>'
                f'</link></model>')

    def prop_model(self, name):
        return (f'<model name="{name}"><static>false</static><link name="l"><gravity>false</gravity>'
                f'<visual name="b"><geometry><mesh><uri>{self.files["blades"]}</uri></mesh></geometry>{mat(self.st["prop"], rough=0.45, spec=0.5)}</visual>'
                f'</link></model>')

    def models(self, dst, led=None, props=True, extra_vis=''):
        out = [self.body_model(f'{dst}__base_link', led, extra_vis)] + [self.rotor_model(f'{dst}__rotor_{i}') for i in range(self.n)]
        if props: out += [self.prop_model(f'{dst}__prop_{i}') for i in range(self.n)]
        return out

    def entries(self, tracks, src, dst, ts, spinning=None, base=None, rate=0.7, prop_yaw=None, blade_yaw=None):
        """poses per frame. spinning: bool per frame (None = always). rate: blade ghost turn per frame (rad), sign by spin dir."""
        HIDE = np.array([0.0, 0.0, -300.0])
        if base is None:
            b = tracks[f'{src}__base_link']; P = b.pos(ts); Rb = b.rot(ts)
        else:
            P, Rb = base   # positions Nx3, scipy Rotation
        q = Rb.as_quat(); Q = np.c_[q[:, 3], q[:, :3]]
        e = {f'{dst}__base_link': (P, Q)}
        sp = np.ones(len(ts), bool) if spinning is None else np.asarray(spinning, bool)
        for i, (idx, p, r) in enumerate(self.rot):
            off = Rb.apply(np.array(p[:3]))
            pos = P + off
            ang = (np.arange(len(ts)) * rate * (1 if i % 2 == 0 else -1) + i * 0.9) if prop_yaw is None else prop_yaw[:, i]
            qq = (Rb * Rot.from_euler('z', np.asarray(ang, float)[:, None])).as_quat(); QQ = np.c_[qq[:, 3], qq[:, :3]]
            e[f'{dst}__rotor_{i}'] = (np.where(sp[:, None], pos, HIDE), QQ)
            by = np.full(len(ts), i * 0.7) if blade_yaw is None else np.asarray(blade_yaw[:, i], float)   # sharp blades: fixed, or turned per frame
            qs = (Rb * Rot.from_euler('z', by[:, None])).as_quat(); QS = np.c_[qs[:, 3], qs[:, :3]]
            e[f'{dst}__prop_{i}'] = (np.where(sp[:, None], HIDE, pos), QS)
        return e
