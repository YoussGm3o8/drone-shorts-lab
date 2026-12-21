"""Short 8: side thrusters against crosswind on a 20 kg powerline drone.
After Marc-Antoine Leclerc, David Rancourt and Alexis Lussier Desbiens (Universite de Sherbrooke),
"Multirotor UAS Wind Disturbances Rejection Using Dedicated Lateral Thrusters with Frequency-Split Control",
VFS Forum 81 (2025), and his ArduPilot DevCon 2026 lightning talk "Disturbance-Rejection Control and Side-Thruster
Integration". The drone is modelled on NADILE (Hydro-Quebec / Sherbrooke, arXiv 2309.05467): 20 kg, coaxial octo,
flat-plate drag area 0.512 m^2, inertia 3.5/3.3/3.8 kg m^2, it has to sit down on a live conductor.

All three flights are real ArduCopter SITL runs (thrusters/fly_wind.py) with a 12-motor frame added to SITL
(thrusters/octa_quad_lat.patch: the octa-quad plus four side thrusters whose position and thrust direction come
from thrusters/nadile.json) and the same deterministic gusty crosswind (thrusters/gusts.json: 20 km/h mean, gusts
to 32 km/h) written into SIM_WIND_SPD by the controller script (thrusters/split.lua.in), so both drones see the
exact same air. This is a re-implementation for SITL, not the authors' code:
  tilt:    the whole lateral demand goes to roll, gains as high as it stays calm (KP 1.3)
  tilt_hi: the same at KP 2.5: it rocks
  split:   low-pass part of the demand to roll, high-pass part to the side thrusters (KP 6, thrusters 16 N a side)
Rendered in Gazebo on an ArduMorph x8_coax frame dressed as the powerline drone; overlays drawn from the logs."""
import sys, os, math, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import numpy as np
import trimesh
from scipy.spatial.transform import Rotation as Rot
import render as R, kit, look, looks, scenery as S, music as Mu, comp as C, sim
import swarmpanels as SW
from kit import Shot, Vec, window, fade_in
from sim import mat

NAME = 's08_thrusters'
RUNS = sim.W / 'runs'
G = json.load(open(sim.W / 'thrusters' / 'gusts.json')); GDT = G['dt']; GSPD = np.array(G['spd'])
def wind(T): return np.interp(T, np.arange(len(GSPD)) * GDT, GSPD)

# ---------------- flights ----------------
D = {}
for v in ('tilt', 'tilt_hi', 'split'):
    z = np.load(RUNS / f'wind_{v}' / 'series.npz'); W_, S_, A_ = z['W'], z['S'], z['A']
    tz = W_[0, 0] - W_[0, 1]                 # log time of wind-run time 0
    n0 = np.interp(tz, S_[:, 0], S_[:, 1])
    D[v] = dict(W=W_, tS=S_[:, 0] - tz, pos=np.c_[S_[:, 2] - float(z['e0']), S_[:, 1] - n0, -S_[:, 3]],
                tA=A_[:, 0] - tz, att=A_[:, 2:5], T=W_[:, 1])
def pose(v, T):
    d = D[v]; T = np.atleast_1d(T)
    p = np.stack([np.interp(T, d['tS'], d['pos'][:, c]) for c in range(3)], 1)
    rpy = np.stack([np.interp(T, d['tA'], np.unwrap(np.radians(d['att'][:, c]))) for c in range(3)], 1)
    r = Rot.from_euler('ZYX', np.c_[math.pi / 2 - rpy[:, 2], -rpy[:, 1], rpy[:, 0]])   # NED/FRD -> ENU/FLU
    return p, r
def wrj(v, T, col):   # columns of WRJ: 1 T, 2 wind, 3 E, 4 VE, 5 ac, 6 alp, 7 F, 8 roll
    d = D[v]; return np.interp(T, d['W'][:, 1], d['W'][:, col])
def lat_err(v, T): return pose(v, T)[0][:, 0]

TT = np.arange(8.0, 75.0, 0.05)
RMS = {v: float(np.sqrt(np.mean(lat_err(v, TT) ** 2))) for v in D}
MAX = {v: float(np.abs(lat_err(v, TT)).max()) for v in D}
LESS = 1 - RMS['split'] / RMS['tilt']
print('rms', {k: round(x, 3) for k, x in RMS.items()}, 'max', {k: round(x, 3) for k, x in MAX.items()}, 'less %.0f%%' % (100 * LESS))

# ---------------- scene: a powerline corridor through snowy spruce, Quebec, winter afternoon ----------------
MD = S.MESH / 's08'; MD.mkdir(parents=True, exist_ok=True)
def exp(name, meshes):
    p = MD / f'{name}.obj'; trimesh.util.concatenate(meshes).export(str(p), include_normals=True); return str(p)
def rod(p0, p1, r, sec=8):
    p0 = np.asarray(p0, float); p1 = np.asarray(p1, float)
    return trimesh.creation.cylinder(radius=r, segment=[p0, p1], sections=sec)
def vis(name, p, material): return f'<visual name="{name}"><geometry><mesh><uri>{p}</uri></mesh></geometry>{material}</visual>'
def static(name, visuals): return f'<model name="{name}"><static>true</static><link name="l">{visuals}</link></model>'

PH = 2.6                                   # phase spacing: tilt drone over x=-PH, split drone over x=+PH
XT, XS = -PH, PH
TOWERS = [-180.0, -60.0, 60.0, 180.0, 300.0, 420.0]
Z_ATT = 14.4; Z_MID = 10.82; Z_SH = 19.6
def sag_z(y, zatt, zmid):
    """parabolic sag between neighbouring towers (span 120 m)"""
    y = np.asarray(y, float); k = np.clip(np.searchsorted(TOWERS, y) - 1, 0, len(TOWERS) - 2)
    y0 = np.array(TOWERS)[k]; u = (y - y0) / 120.0 * 2 - 1
    return zmid + (zatt - zmid) * u ** 2
def tower(y):
    m = []; top = 17.0
    def leg(sx, sy, z): f = 3.0 - 2.25 * z / top; return np.array([sx * f, y + sy * f, z])
    lv = [0, 5, 9.5, 13.5, 17.0]
    for sx, sy in ((1, 1), (1, -1), (-1, -1), (-1, 1)): m.append(rod(leg(sx, sy, 0), leg(sx, sy, top), 0.09))
    faces = [((1, 1), (1, -1)), ((1, -1), (-1, -1)), ((-1, -1), (-1, 1)), ((-1, 1), (1, 1))]
    for a, b in faces:
        for z0, z1 in zip(lv[:-1], lv[1:]):
            m += [rod(leg(*a, z0), leg(*b, z1), 0.04), rod(leg(*b, z0), leg(*a, z1), 0.04), rod(leg(*a, z1), leg(*b, z1), 0.045)]
    za = 15.6
    for sy in (-0.6, 0.6):                                   # cross-arm
        m += [rod((-4.6, y + sy, za), (4.6, y + sy, za), 0.07), rod((-4.6, y + sy, za), (-1.2, y + sy, za + 1.4), 0.05), rod((4.6, y + sy, za), (1.2, y + sy, za + 1.4), 0.05)]
    for x in (-4.4, -2.0, 2.0, 4.4): m.append(rod((x, y - 0.6, za), (x, y + 0.6, za), 0.05))
    m += [rod(leg(1, 1, top), (0, y, Z_SH + 0.3), 0.06), rod(leg(-1, -1, top), (0, y, Z_SH + 0.3), 0.06),
          rod(leg(1, -1, top), (0, y, Z_SH + 0.3), 0.06), rod(leg(-1, 1, top), (0, y, Z_SH + 0.3), 0.06)]
    return m
def insulators(y):
    out = []
    for x in (-PH, 0.0, PH):
        for k in range(9): d = trimesh.creation.cylinder(radius=0.13, height=0.05, sections=20); d.apply_translation((x, y, 15.5 - 0.12 - k * 0.125)); out.append(d)
        out.append(rod((x, y, 15.6), (x, y, Z_ATT), 0.02))
    return out
def wires():
    out = []; ys = np.linspace(TOWERS[0], TOWERS[-1], 600)
    for x in (-PH, 0.0, PH):
        z = sag_z(ys, Z_ATT, Z_MID)
        out += [rod((x, ys[k], z[k]), (x, ys[k + 1], z[k + 1]), 0.032, 8) for k in range(len(ys) - 1)]
    z = sag_z(ys, Z_SH, Z_SH - 2.6)
    out += [rod((0, ys[k], z[k]), (0, ys[k + 1], z[k + 1]), 0.014, 6) for k in range(len(ys) - 1)]
    return out
STEEL = mat((0.55, 0.57, 0.6), rough=0.45, metal=0.7, spec=0.6)
scene = static('towers', vis('t', exp('towers', sum((tower(y) for y in TOWERS), [])), STEEL) +
               vis('i', exp('insul', sum((insulators(y) for y in TOWERS), [])), mat((0.42, 0.55, 0.5), rough=0.2, spec=0.9)) +
               vis('w', exp('wires', wires()), mat((0.38, 0.38, 0.4), rough=0.35, metal=0.8, spec=0.7)))
GROUND = S.ground(S.make_tex('snow.png'), size=900, uv=18.0)
scene += S.terrain('hills8', seed=8, r_flat=160, r_out=900, hmax=70, tex=S.make_tex('rock_snow.png'), col=(0.95, 0.97, 1.0))
corr = lambda x, y: abs(x) < 17
scene += S.forest_ring(81, 22, 70, 120, h=(9, 16), snow=True, keep_out=corr)
scene += S.forest_ring(82, 70, 160, 170, h=(11, 19), snow=True, keep_out=corr)
scene += S.forest_ring(83, 160, 260, 90, h=(12, 20), keep_out=corr)

# ---------------- the drone: ArduMorph x8_coax, with a cage, line guides and (split drone only) side thrusters ----------------
AL = (0.78, 0.8, 0.83)
THR = [(0.30, -0.47, -0.52, +1), (-0.30, -0.47, -0.52, +1), (0.30, 0.47, -0.52, -1), (-0.30, 0.47, -0.52, -1)]   # body x, y(left), z; side
# FLU body: x forward along the line, y left. Thruster on the drone's left side (y>0 here is left) blows left, pushes right.
def dress(thrusters):
    def f(mr, parts):
        cage = []; z0, z1 = -0.22, -0.86; c = 0.30
        for sx in (-1, 1):
            for sy in (-1, 1): cage.append(rod((sx * c, sy * c, z0), (sx * c, sy * c, z1), 0.016))
        for z in (z0, -0.55, z1):
            for a, b in (((c, c), (c, -c)), ((c, -c), (-c, -c)), ((-c, -c), (-c, c)), ((-c, c), (c, c))): cage.append(rod((*a, z), (*b, z), 0.014))
        cage.append(rod((0, 0, -0.08), (0, 0, z0), 0.03))
        parts['cage'] = cage
        g = []
        for sy in (-1, 1):                    # two V guides along the line: the conductor slides up between them
            for sx in (-1, 1):
                g += [rod((sx * c, sy * c, z1), (sx * 0.34, sy * 0.10, -1.02), 0.014), rod((sx * 0.34, sy * 0.10, -1.02), (sx * 0.34, sy * 0.36, -1.16), 0.014)]
            g += [rod((-0.34, sy * 0.10, -1.02), (0.34, sy * 0.10, -1.02), 0.016), rod((-0.34, sy * 0.36, -1.16), (0.34, sy * 0.36, -1.16), 0.016)]
        sens = trimesh.creation.box((0.22, 0.14, 0.08)); sens.apply_translation((0, 0, -0.93)); g.append(sens)
        parts['guide'] = g
        if thrusters:
            du, hb, arm = [], [], []
            for x, y, zz, side in THR:
                d = trimesh.creation.annulus(r_min=0.085, r_max=0.10, height=0.09, sections=36); d.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0]))
                d.apply_translation((x, y, zz)); du.append(d)
                h = trimesh.creation.cylinder(radius=0.022, height=0.06, sections=16); h.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0])); h.apply_translation((x, y, zz)); hb.append(h)
                for k in range(3):
                    a = 2 * math.pi * k / 3 + 0.4; bl = rod((x, y, zz), (x + 0.075 * math.cos(a), y, zz + 0.075 * math.sin(a)), 0.012, 6); hb.append(bl)
                arm += [rod((x, np.sign(y) * 0.30, zz), (x, y - np.sign(y) * 0.10, zz), 0.014)]
            parts['duct'] = du; parts['thub'] = hb; parts['cage'] += arm
    return f
class Drone(looks.Multirotor):
    def _mats(self):
        m = super()._mats()
        m.update(cage=mat(AL, rough=0.3, metal=0.85, spec=0.8), guide=mat((0.95, 0.75, 0.1), rough=0.35, spec=0.6),
                 duct=mat((1.0, 0.42, 0.06), rough=0.3, spec=0.7), thub=mat((0.12, 0.12, 0.13), rough=0.4, metal=0.5))
        return m
mr_t = Drone('x8_coax', 'lab', tag='x8_line_plain', extra=[dress(False)])
mr_s = Drone('x8_coax', 'arctic', tag='x8_line_thr', extra=[dress(True)])
models = mr_t.models('d0', led=(0.6, 0.85, 1.0), props=False) + mr_s.models('d1', led=(1.0, 0.8, 0.3), props=False)
sh = kit.Short(NAME, 'arctic', hfov=0.85, scene=scene, ground_xml=GROUND)

BPM = 116; BEAT = 60 / BPM
def seg(t0, beats, speed=1.0): return [(t0, t0 + beats * BEAT * speed, speed)]
POS = {'tilt': XT, 'tilt_hi': XT, 'split': XS}
def dpos(v, ts, k=0.8):
    """drone position in the world, smoothed (camera targets)"""
    p = pose(v, np.arange(ts[0] - 2, ts[-1] + 2, 0.05))[0]; w = int(k / 0.05)
    ker = np.ones(2 * w + 1) / (2 * w + 1); ps = np.stack([np.convolve(np.pad(p[:, c], w, mode='edge'), ker, 'valid') for c in range(3)], 1)
    tt = np.arange(ts[0] - 2, ts[-1] + 2, 0.05)[:len(ps)]
    return np.stack([np.interp(ts, tt, ps[:, c]) for c in range(3)], 1) + [POS[v], 0, 0]
SHOTRUNS = []
def add(shot, runs): sh.add(shot); SHOTRUNS.append(runs)
# 0 hook: same gust, two drones, from behind along the line (8 beats, real time)
def c0(ts):
    n = len(ts); return kit.ease_path((0.0, -7.6, 13.6), (0.0, -6.6, 13.3), n), np.tile([0.0, 2.0, 11.9], (n, 1))
add(Shot(seg(4.6, 8), c0, name='both'), ('tilt', 'split'))
# 1 the job: the cable has to slide up between the guides (12 beats)
def c1(ts):
    n = len(ts); P = dpos('split', ts, 1.5); return P + kit.ease_path((2.2, -2.9, -0.2), (1.6, -2.3, -0.35), n), P + [0.0, 0.4, -0.95]
add(Shot(seg(27.0, 12), c1, name='split'), (None, 'split'))
# 2 a normal multirotor: to push sideways it has to lean first (12 beats)
def c2(ts):
    n = len(ts); return kit.ease_path((XT + 0.4, -5.6, 11.2), (XT + 0.2, -5.0, 11.3), n), np.tile([XT, 1.0, 11.9], (n, 1))
add(Shot(seg(17.6, 12), c2, name='tilt'), ('tilt', None))
# 3 more gain: it rocks (8 beats)
def c3(ts):
    n = len(ts); return kit.ease_path((XT + 0.6, -6.6, 11.0), (XT + 0.3, -6.2, 11.2), n), np.tile([XT, 1.0, 11.9], (n, 1))
add(Shot(seg(24.0, 8), c3, name='tilt_hi'), ('tilt_hi', None))
# 4 the fix: four little side thrusters (12 beats), slow orbit
def c4(ts):
    n = len(ts); P = dpos('split', ts, 2.0); a = np.radians(np.linspace(-150, -60, n))
    return P + np.c_[3.6 * np.cos(a), 3.6 * np.sin(a), np.linspace(-0.6, -0.3, n)], P + [0.0, 0.0, -0.45]
add(Shot(seg(36.0, 12), c4, name='split'), (None, 'split'))
# 5 how the split works: slow part leans, fast part pushes (12 beats)
def c5(ts):
    n = len(ts); return kit.ease_path((XS - 0.2, -5.4, 11.3), (XS - 0.1, -4.9, 11.4), n), np.tile([XS, 1.0, 11.9], (n, 1))
add(Shot(seg(44.6, 12), c5, name='split'), (None, 'split'))
# 6 same gusts, both drones (12 beats)
def c6(ts):
    n = len(ts); return kit.ease_path((0.0, -8.0, 13.4), (0.0, -7.2, 13.2), n), np.tile([0.0, 2.0, 11.8], (n, 1))
add(Shot(seg(57.0, 12), c6, name='both'), ('tilt', 'split'))
# 7 credit: wide, low, towers marching off (12 beats)
def c7(ts):
    n = len(ts); return kit.ease_path((9.5, -15.0, 6.5), (8.0, -12.5, 7.4), n), np.tile([0.0, 3.0, 12.6], (n, 1))
add(Shot(seg(63.2, 12), c7, name='both'), ('tilt', 'split'))

# ---------------- poses per frame ----------------
ts_all = sh.all_ts(); HIDE = np.array([0, 0, -300.0])
PP = np.zeros((sh.n, 2, 3)); RR = [None, None]
quat = np.zeros((sh.n, 2, 4)); quat[:, :, 3] = 1
FR = []   # (k, run0, run1) per frame
st0 = sh.starts()
for k, s in enumerate(sh.shots):
    a, b = st0[k], st0[k + 1]
    for d, v in enumerate(SHOTRUNS[k]):
        if v is None: PP[a:b, d] = HIDE; continue
        p, r = pose(v, s.ts); PP[a:b, d] = p + [POS[v], 0, 0]; quat[a:b, d] = r.as_quat()
ents = {}
for d, mr in enumerate((mr_t, mr_s)):
    Rb = Rot.from_quat(quat[:, d])
    ents.update(mr.entries(None, None, f'd{d}', ts_all, spinning=PP[:, d, 2] > 0, base=(PP[:, d], Rb)))
sh.render(models, ents)
sh.render_mask(models, ents)
print('starts', sh.starts(), 'secs', round(sh.n / 30, 1))
shot_t = [x / 30 for x in st0] + [sh.n / 30]

WH = (255, 255, 255); YEL = SW.YEL; RED = SW.RED; GRN = SW.GRN; CYA = SW.CYA; GRY = SW.GRY; BG = SW.BG
ORA = (255, 150, 50); BLU = (110, 180, 255); TILTC = (255, 110, 100); SPLC = (120, 235, 150)
def caption(img, text, t, t0, t1, y=250, size=70, hl=None):
    if window(t, t0, t1, 0.12) <= 0: return
    C.caption(img, text, y=y, size=size, t=t - t0, hl=hl)

# snow: particles carried by the same wind table as the sim (toward -x), drawn as streaks
SN = np.random.default_rng(8).uniform([-14, -6, 3], [14, 30, 22], (1600, 3))
GCUM = np.r_[0, np.cumsum(GSPD) * GDT]
def gust_x(T): return np.interp(T, np.arange(len(GCUM)) * GDT, GCUM)
def snow(v, i, T, a=1.0):
    k, s, j, _ = sh.frame_info(i); cam = s.cam[j]
    dx = gust_x(T); P = SN.copy(); P[:, 0] = (P[:, 0] - dx + 14) % 28 - 14; P[:, 2] = (P[:, 2] - 0.9 * T - 3) % 19 + 3
    P[:, 1] = (P[:, 1] + 0.25 * np.sin(P[:, 2] * 1.7 + T))
    P[:, :2] += [cam[0], cam[1] + 2]
    w = wind(T); tail = P + [w * 0.07, 0, 0.9 * 0.07]
    u0 = sh.pz(i, P); u1 = sh.pz(i, tail); _, ok, _ = sh.proj(i, P); ok = np.asarray(ok, bool)
    dist = np.linalg.norm(P - cam, axis=1)
    for p0, p1, o, dd in zip(u0, u1, ok, dist):
        if not o or dd < 1.2: continue
        wdt = float(np.clip(9.0 / dd, 0.8, 5.0)); v.line([tuple(p0[:2]), tuple(p1[:2])], WH, wdt, a * float(np.clip(1.4 - dd / 14, 0.15, 0.8)))

def body_pts(d, i, pts):
    """body FLU points of drone d at frame i, to world"""
    return Rot.from_quat(quat[i, d]).apply(np.asarray(pts, float)) + PP[i, d]
def jets(v, i, T, run, a=1.0):
    F = float(wrj(run, T, 7))
    for x, y, zz, side in THR:
        f = max(0.0, F * side) / 16.0          # this pair's share, 0..1 (side +1 pushes right... see below)
        if f < 0.02: continue
        # FLU: y>0 is the drone's left. A left-side thruster blows further left (+y) and pushes the drone right.
        p0 = body_pts(1, i, [(x, y, zz)])[0]; p1 = body_pts(1, i, [(x, y + np.sign(y) * (0.25 + 1.4 * f), zz)])[0]
        u = sh.pz(i, np.array([p0, p1]))
        for kk in range(5):
            q = u[0][:2] + (u[1][:2] - u[0][:2]) * (0.2 + 0.16 * kk)
            v.circle(tuple(q), 6 + 9 * kk * f, (200, 230, 255), a * 0.32 * (1 - kk / 5) * min(1, f * 2.2), fill=True)
        v.line([tuple(u[0][:2]), tuple(u[1][:2])], (210, 235, 255), 4 + 10 * f, a * 0.25 * min(1, 2 * f), glow=1)
def side_glow(i, T, run):
    F = float(wrj(run, T, 7)); pts, cols, rad = [], [], []
    for x, y, zz, side in THR:
        f = max(0.0, F * side) / 16.0
        if f < 0.02: continue
        u = sh.pz(i, body_pts(1, i, [(x, y, zz)]))[0]; pts.append(u[:2]); cols.append(ORA); rad.append(6 + 10 * f)
    return pts, cols, rad

def line_marker(v, i, x, a, col=GRN):
    """dashed vertical through the conductor: where the drone has to be"""
    ys = 0.0; z0 = sag_z(ys, Z_ATT, Z_MID)
    pts = sh.pz(i, np.array([[x, ys, z0 + 0.2 + 0.25 * k] for k in range(12)]))
    for k in range(0, 11, 2): v.line([tuple(pts[k][:2]), tuple(pts[k + 1][:2])], col, 5, a * 0.8)

def wind_pill(v, T, a, y=1560):
    w = float(wind(T)) * 3.6; col = WH if w < 24 else (YEL if w < 28 else RED)
    SW.pill(v, f'wind {w:4.1f} km/h', 540, y, col, a, size=44)

def roll_arrow(v, i, d, a, col=YEL):
    """thrust direction (body up), and its sideways part"""
    c = PP[i, d] + Rot.from_quat(quat[i, d]).apply([0, 0, -0.1]); up = Rot.from_quat(quat[i, d]).apply([0, 0, 1.0])
    p = sh.pz(i, np.array([c, c + up * 1.6, c + np.r_[np.clip(up[0] * 1.6 * 3, -1.4, 1.4), 0, 0]]))
    v.arrow(p[0][:2], p[1][:2], col, 8, 30, a)
    if abs(up[0]) > 0.012: v.arrow(p[0][:2], p[2][:2], CYA, 7, 26, a * 0.9)

def demand_graph(v, x, y, w, h, a, T, run='split', span=8.0):
    """lateral demand split live: total (white), slow part to tilt (blue), fast part to thrusters (orange), in newtons"""
    v.rrect(x, y, w, h, 26, BG, 0.88 * a, stroke=(46, 52, 90), sw=2)
    v.text('sideways push the drone asks for, N', x + 30, y + 20, 27, GRY, a, 'Bold')
    gx0, gx1, gy0, gy1 = x + 30, x + w - 30, y + h * 0.58, y + 70; ymax = 40.0
    v.line([(gx0, gy0), (gx1, gy0)], (60, 66, 84), 2, a)
    tt = np.arange(max(0, T - span), T, 0.05)
    if len(tt) < 3: return
    ac = wrj(run, tt, 5) * 20; alp = wrj(run, tt, 6) * 20; F = wrj(run, tt, 7)
    def pts(yv): return [(gx0 + (gx1 - gx0) * (t_ - (T - span)) / span, gy0 - (gy0 - gy1) * y_ / ymax) for t_, y_ in zip(tt, yv)]
    v.line(pts(ac), WH, 4, a * 0.9); v.line(pts(alp), BLU, 6, a, glow=1); v.line(pts(F), ORA, 6, a, glow=1)
    ly = y + h - 92
    v.rrect(x + 30, ly + 10, 26, 8, 3, BLU, a); v.text('slow part: lean', x + 70, ly, 32, BLU, a, 'Black')
    v.rrect(x + 30, ly + 58, 26, 8, 3, ORA, a); v.text('fast part: side thrusters', x + 70, ly + 48, 32, ORA, a, 'Black')

def err_graph(v, x, y, w, h, a, T):
    v.rrect(x, y, w, h, 26, BG, 0.88 * a, stroke=(46, 52, 90), sw=2)
    v.text('distance off the line, cm', x + 30, y + 20, 27, GRY, a, 'Bold')
    gx0, gx1, gy0, gy1 = x + 80, x + w - 30, y + h - 40, y + 76; ymax = 60.0
    for yv in (0, 30, 60):
        yy = gy0 + (gy1 - gy0) * yv / ymax; v.line([(gx0, yy), (gx1, yy)], (60, 66, 84), 2, a); v.text(f'{yv}', x + 30, yy, 24, GRY, a, 'Bold', anchor='lm')
    tt = np.arange(4.0, 75.0, 0.1)
    for run, col in (('tilt', TILTC), ('split', SPLC)):
        e = np.abs(lat_err(run, tt)) * 100; m = tt <= T
        pp = [(gx0 + (gx1 - gx0) * (t_ - 4) / 71, gy0 + (gy1 - gy0) * min(e_, ymax) / ymax) for t_, e_ in zip(tt[m], e[m])]
        if len(pp) > 1: v.line(pp, col, 5, a, glow=1)

def tag(v, i, d, text, col, a, dy=-150):
    u = sh.pz(i, PP[i, d][None] + [0, 0, 0.6])[0]
    SW.pill(v, text, float(np.clip(u[0], 220, 860)), u[1] + dy, col, a, size=38)

def draw(i, sh):
    k, s, j, T = sh.frame_info(i); t = i / 30; tl = t - shot_t[k]; L = shot_t[k + 1] - shot_t[k]
    r0, r1 = SHOTRUNS[k]
    img = sh.base(i, haze=0.55)
    v0 = Vec()
    snow(v0, i, T, 0.85 if k != 1 else 0.6)
    if r1: jets(v0, i, T, r1, 1.0)
    if k in (2, 3): line_marker(v0, i, XT, fade_in(tl, 0.4, 0.3))
    if k in (0, 6): line_marker(v0, i, XT, 0.6, TILTC); line_marker(v0, i, XS, 0.6, SPLC)
    if k == 5: line_marker(v0, i, XS, fade_in(tl, 0.3, 0.3))
    img = v0.over(img)
    pts, cols, rad = [], [], []
    if r1:
        p_, c_, r_ = side_glow(i, T, r1); pts += p_; cols += c_; rad += r_
    if pts: img = SW.glow(img, np.array(pts), np.array(cols, float), np.array(rad) * s.zoom, k=0.9)
    v = Vec()
    if k == 0:
        a = fade_in(tl, 1.0, 0.3)
        tag(v, i, 0, 'tilt only', TILTC, a); tag(v, i, 1, 'side thrusters', SPLC, a)
        wind_pill(v, T, fade_in(tl, 0.3, 0.3))
    if k == 1:
        a = fade_in(tl, 0.8, 0.3)
        SW.pill(v, '20 kg  ·  8 lift props', 540, 1500, WH, a, size=40)
        SW.pill(v, 'the cable goes between the yellow guides', 540, 1610, YEL, a * fade_in(tl, 1.8, 0.3), size=34)
    if k == 2:
        a = fade_in(tl, 0.6, 0.3); roll_arrow(v, i, 0, a)
        e = float(lat_err('tilt', [T])[0]) * 100; rl = float(np.degrees(Rot.from_quat(quat[i, 0]).as_euler('ZYX')[2]))
        SW.pill(v, f'lean {abs(rl):3.1f}°', 300, 1480, YEL, a, size=40); SW.pill(v, f'off the line {abs(e):2.0f} cm', 700, 1480, TILTC, a, size=40)
        wind_pill(v, T, a, 1600)
    if k == 3:
        a = fade_in(tl, 0.2, 0.3); roll_arrow(v, i, 0, a)
        e = float(lat_err('tilt_hi', [T])[0]) * 100
        SW.pill(v, f'off the line {abs(e):3.0f} cm', 540, 1500, RED, a, size=44)
    if k == 4:
        a = fade_in(tl, 1.0, 0.3)
        for n_, (x, y, zz, side) in enumerate(THR[:2] if tl < L * 0.5 else THR):
            u = sh.pz(i, body_pts(1, i, [(x, y, zz)]))[0]
            if not (0 < u[0] < 1080 and 0 < u[1] < 1920): continue
            v.circle(tuple(u[:2]), 34 * s.zoom, ORA, a * 0.8, w=4)
        SW.pill(v, '4 side thrusters, 8 N each', 540, 1530, ORA, a, size=40)
        SW.pill(v, 'they push sideways, no leaning', 540, 1640, WH, a * fade_in(tl, 2.0, 0.3), size=36)
    if k == 5:
        a = fade_in(tl, 0.3, 0.3) * (1 - fade_in(tl, L - 0.25, 0.25))
        demand_graph(v, 40, 1290, 1000, 520, a, T)
    if k == 6:
        a = fade_in(tl, 0.3, 0.3)
        tag(v, i, 0, f'{RMS["tilt"] * 100:.0f} cm avg', TILTC, a); tag(v, i, 1, f'{RMS["split"] * 100:.1f} cm avg', SPLC, a)
        err_graph(v, 40, 1360, 1000, 330, a, T)
        SW.pill(v, f'{LESS * 100:.0f}% less sideways error', 540, 1760, SPLC, a * fade_in(tl, 1.6, 0.3), size=44)
    if k == 7:
        a = fade_in(tl, 0.3, 0.3)
        kit.credit_card(v, [('Side thrusters + frequency-split control', 40, WH),
                            ('Marc-Antoine Leclerc · Université de Sherbrooke', 32, (200, 210, 230)),
                            ('with David Rancourt, Alexis Lussier Desbiens', 28, (170, 180, 195)),
                            ('VFS Forum 81, 2025 · ArduPilot DevCon 2026 talk', 26, (170, 180, 195)),
                            ('Their tests: 67% less lateral error in high wind', 26, (170, 180, 195)),
                            ('Rebuilt here in ArduPilot SITL, not their code · frames: ArduMorph', 24, (150, 160, 178))], y=1150, a=a, title='CREDIT', col=YEL)
    img = v.over(img)
    if k == 0:
        caption(img, 'Same drone. Same gusts', t, 0.12, 2.0, size=78, hl={'gusts': YEL})
        caption(img, 'One of them has a trick', t, 2.05, shot_t[1] - 0.05, size=74, hl={'trick': GRN})
    if k == 1:
        caption(img, 'Its job: sit down on a live power line', t, shot_t[1] + 0.1, shot_t[1] + 3.0, size=66, hl={'live': YEL})
        caption(img, 'In wind', t, shot_t[1] + 3.1, shot_t[2] - 0.05, size=90, hl={'wind': RED})
    if k == 2:
        caption(img, 'A normal drone has to lean to push sideways', t, shot_t[2] + 0.1, shot_t[2] + 3.3, size=62, hl={'lean': YEL})
        caption(img, 'Leaning a 20 kg drone takes time', t, shot_t[2] + 3.4, shot_t[3] - 0.05, size=66, hl={'time': TILTC})
    if k == 3: caption(img, 'Turn the gains up? It starts to rock', t, shot_t[3] + 0.1, shot_t[4] - 0.05, size=66, hl={'rock': RED})
    if k == 4:
        caption(img, "Marc-Antoine's fix: side thrusters", t, shot_t[4] + 0.1, shot_t[4] + 3.2, size=66, hl={'side': ORA, 'thrusters': ORA})
        caption(img, 'They push it sideways right away', t, shot_t[4] + 3.3, shot_t[5] - 0.05, size=66, hl={'right': GRN, 'away': GRN})
    if k == 5:
        caption(img, 'Slow wind: lean', t, shot_t[5] + 0.1, shot_t[5] + 2.9, size=80, hl={'lean': BLU})
        caption(img, 'Fast gusts: thrusters', t, shot_t[5] + 3.0, shot_t[6] - 0.05, size=80, hl={'thrusters': ORA})
    if k == 6: caption(img, 'Same gusts, the whole flight', t, shot_t[6] + 0.1, shot_t[7] - 0.05, size=70, hl={'Same': YEL})
    if k == 7: caption(img, 'Steady enough to land on a wire', t, shot_t[7] + 0.1, shot_t[7] + 3.4, size=68, hl={'wire': YEL})
    look.vignette(img, 0.26)
    return look.grain(img, t, 3.0)

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'check':
        kit.contact(sh, draw, [int(x) for x in sys.argv[2:]] or None); sys.exit()
    if os.environ.get('AUDIO_ONLY') != '1': sh.compose(draw, workers=int(os.environ.get('WORKERS', 4)))
    import s08_music
    wind_f = np.array([wind(sh.frame_info(i)[3]) for i in range(sh.n)])
    thr_f = np.zeros(sh.n)
    for i in range(sh.n):
        k_, _, _, T_ = sh.frame_info(i)
        if SHOTRUNS[k_][1]: thr_f[i] = abs(float(wrj('split', T_, 7))) * (1.0 if k_ in (1, 4, 5) else 0.35)
    mix = s08_music.mix(sh.n / 30, shot_t, BEAT, wind_f, thr_f)
    out = sim.W / 'out'; out.mkdir(exist_ok=True)
    sh.finish(mix, out / f'{NAME}.mp4'); print('done', out / f'{NAME}.mp4')
