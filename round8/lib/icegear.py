"""3D model of an Ice-Dart style friction landing leg, built from the team's published description:
an X of four legs on pivots, each pivot a stack of friction disks squeezed to a set friction (here by a servo
lever, as described to me), a torsion spring that resets the leg, and a foot with two opposed spines.
Leg meshes are in the leg link frame (origin at the hip, same rest orientation as base_link) of the v1 Gazebo run."""
import math
import numpy as np
import trimesh
from trimesh import creation as TC
from pathlib import Path
import sim
from sim import mat

LEG_L = 0.2; LEG_A = math.radians(25)
HIPS = [(1, 1), (1, -1), (-1, 1), (-1, -1)]
OUT = sim.W / 'meshes' / 'icegear'; OUT.mkdir(parents=True, exist_ok=True)
N_DISK = 38

def _frame(i):
    sx, sy = HIPS[i]
    r = np.array([sx, sy, 0.0]) / math.sqrt(2)                      # outward, horizontal
    ax = np.array([sy, -sx, 0.0]) / math.sqrt(2)                    # hinge axis
    f = r * LEG_L * math.sin(LEG_A) - np.array([0, 0, 1.0]) * LEG_L * math.cos(LEG_A)
    return r, ax, f

def _align(m, z_to, at=(0, 0, 0)):
    """rotate a mesh built along +z so +z points along z_to, then move it to at."""
    z_to = np.asarray(z_to, float); z_to = z_to / np.linalg.norm(z_to)
    T = trimesh.geometry.align_vectors([0, 0, 1], z_to); m.apply_transform(T); m.apply_translation(at); return m

def _coil(r, pitch, turns, wire, axis, at):
    pts = []
    n = int(turns * 40)
    for k in range(n + 1):
        q = 2 * math.pi * k / 40; pts.append((r * math.cos(q), r * math.sin(q), pitch * k / 40 - pitch * turns / 2))
    pts = np.array(pts); segs = []
    for a, b in zip(pts[:-1], pts[1:]):
        c = TC.cylinder(wire, np.linalg.norm(b - a), sections=8); _align(c, b - a, (a + b) / 2); segs.append(c)
    m = trimesh.util.concatenate(segs); return _align(m, axis, at)

def leg_parts(i):
    r, ax, f = _frame(i); d = f / np.linalg.norm(f)
    parts = {}
    # friction disk stack on the hinge axis: alternating steel and bronze, total ~28 mm
    th = 0.028 / N_DISK; steel, bronze = [], []
    for k in range(N_DISK):
        dsk = TC.cylinder(0.019 if k % 2 == 0 else 0.0165, th * 0.92, sections=48)
        _align(dsk, ax, ax * ((k - N_DISK / 2 + 0.5) * th))
        (steel if k % 2 == 0 else bronze).append(dsk)
    parts['disk_steel'] = trimesh.util.concatenate(steel); parts['disk_bronze'] = trimesh.util.concatenate(bronze)
    # end plates and clamp bolt
    plates = [_align(TC.cylinder(0.021, 0.003, sections=48), ax, ax * s * 0.0155) for s in (-1, 1)]
    bolt = _align(TC.cylinder(0.004, 0.046, sections=16), ax, (0, 0, 0))
    parts['plate'] = trimesh.util.concatenate(plates + [bolt])
    # torsion reset spring beside the stack
    parts['spring'] = _coil(0.011, 0.004, 3.5, 0.0013, ax, ax * 0.026)
    # carbon leg tube from the hub to the foot, and a hub lug
    tube = TC.cylinder(0.0065, LEG_L - 0.02, sections=24); _align(tube, d, d * (LEG_L / 2 + 0.01))
    lug = TC.box((0.02, 0.02, 0.03)); _align(lug, d, d * 0.016)
    parts['tube'] = trimesh.util.concatenate([tube, lug])
    # foot: a small block with two opposed spines (one bites sliding downhill, one uphill)
    foot = TC.box((0.03, 0.022, 0.016)); _align(foot, d, f + d * 0.004)
    parts['foot'] = foot
    sp = []
    for sgn, ln, rad in ((1, 0.026, 0.0022), (-1, 0.018, 0.0015)):
        tip_dir = d * 0.8 + r * 0.6 * sgn; tip_dir /= np.linalg.norm(tip_dir)
        c = TC.cone(rad, ln, sections=12); _align(c, tip_dir, f + d * 0.010 + r * 0.008 * sgn); sp.append(c)
    parts['spines'] = trimesh.util.concatenate(sp)
    return parts

def body_parts():
    """servo at each hip on the frame, with a lever that presses the disk stack (base_link frame)."""
    servos, horns = [], []
    for i, (sx, sy) in enumerate(HIPS):
        r, ax, f = _frame(i); hip = np.array([sx * 0.09, sy * 0.09, -0.03])
        sv = TC.box((0.023, 0.012, 0.022)); sv.apply_translation(hip - r * 0.03 + np.array([0, 0, 0.012]) + ax * 0.03)
        servos.append(sv)
        hn = TC.box((0.004, 0.004, 0.026)); _align(hn, ax * 0.3 + np.array([0, 0, -1.0]), hip + ax * 0.024 - r * 0.012)
        horns.append(hn)
    return {'servo': trimesh.util.concatenate(servos), 'horn': trimesh.util.concatenate(horns)}

MATS = dict(disk_steel=mat((0.78, 0.80, 0.84), rough=0.22, metal=0.95, spec=0.9), disk_bronze=mat((0.80, 0.52, 0.22), rough=0.3, metal=0.9, spec=0.8),
            plate=mat((0.62, 0.64, 0.68), rough=0.25, metal=0.9, spec=0.85), spring=mat((0.85, 0.86, 0.9), rough=0.15, metal=1.0, spec=0.95),
            tube=mat((0.05, 0.05, 0.06), rough=0.3, metal=0.2, spec=0.6), foot=mat((0.12, 0.12, 0.13), rough=0.45, spec=0.3),
            spines=mat((0.86, 0.88, 0.92), rough=0.12, metal=1.0, spec=0.95), servo=mat((0.10, 0.25, 0.75), rough=0.4, spec=0.5),
            horn=mat((0.95, 0.95, 0.95), rough=0.4, spec=0.4))

def _vis(parts, tag):
    out = ''
    for k, m in parts.items():
        p = OUT / f'{tag}_{k}.obj'; m.export(str(p), file_type='obj', include_normals=True)
        out += f'<visual name="{k}"><geometry><mesh><uri>{p}</uri></mesh></geometry>{MATS[k]}</visual>'
    return out

def leg_model(name, i):
    return f'<model name="{name}"><static>false</static><link name="l"><gravity>false</gravity>{_vis(leg_parts(i), f"leg{i}")}</link></model>'

def body_extra():
    return _vis(body_parts(), 'body')

def hub_point(i):
    """hip position in base_link frame (for overlays)."""
    sx, sy = HIPS[i]; return np.array([sx * 0.09, sy * 0.09, -0.03])
