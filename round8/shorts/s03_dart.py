"""Short 3 v2: landing on a car at 110 km/h, the DART way (Isaac Tunney, John Bass, Prof. Alexis Lussier Desbiens,
Universite de Sherbrooke; talk "High-Speed Landing Design", ArduPilot DevCon 2026; J. Field Robotics, DOI 10.1002/rob.70069).
Three real SITL + Gazebo runs (fly.py car_dart dart|early|late): track the car's beacon at 4 m, dive at 3 m/s, level pitch and
roll at a set height, and on impact push down (the team reverses the motors; my sim applies a 30 N push) while the motors stop.
2D explainers (lib/carpanels.py): the beacon link, why it flies tilted, when to level out."""
import sys, os, math, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import numpy as np
import trimesh
from trimesh import creation as TC
from shapely.geometry import Polygon
import render as R, kit, look, looks, scenery as S, music as Mu, comp as C, sim, carpanels as CP
from kit import Shot, Vec, window, fade_in
from sim import mat

NAME = 's03_dart'
PAD_Z = 1.55; PAD_X = -0.3
def load(run):
    tr = {k: R.Track(v) for k, v in R.load_poses(f'{sim.W}/runs/{run}/poses.csv').items()}
    return tr, json.load(open(f'{sim.W}/runs/{run}/events.json'))
RUNS = {k: load(f'cardart_{k}') for k in ('dart', 'early', 'late')}
TRD, EV = RUNS['dart']
BD, CT = TRD['d0__base_link'], TRD['car__l']
TDV, TLV, TTD = EV['dive'], EV['level'], EV['touchdown']
xs = CT.p[:, 0]; XSTOP = xs[-1]
TSTOP = CT.t[np.flatnonzero(np.abs(xs - XSTOP) > 0.05)[-1]]
def tend(ev): return ev.get('touchdown', ev.get('missed'))
print('dive', TDV, 'level', TLV, 'td', TTD, 'stop', round(TSTOP, 2), {k: (e.get('level'), tend(e), round(e.get('rel_x', 0), 2)) for k, (_, e) in RUNS.items()})

def vel(tr, ts, k=0.05):
    a = tr.pos(ts - k); b = tr.pos(ts + k); return (b - a) / (2 * k)
def pitch(tr, ts): return tr.rot(ts).as_euler('xyz', degrees=True)[:, 1]

BPM = 174; BEAT = 60 / BPM
sh = kit.Short(NAME, 'morning', hfov=0.85)
def P(B, ts, k=1): return kit.smooth(B.pos(ts), k)
def add(shot, run): shot.run = run; sh.add(shot); return shot
def seg(t0, t1, beats): return [(t0, t1, (t1 - t0) / (beats * BEAT))]

# 0 hook: low chase beside the car, the drone tilted hard over the roof (16 beats, real time)
L0 = 16 * BEAT; T0b = TDV - 0.4
def c0(ts):
    c = P(CT, ts, 3); n = len(ts)
    cam = c + kit.ease_path((2.2, -4.6, 1.9), (-0.8, -4.2, 3.4), n)
    tg = (c + [PAD_X, 0, PAD_Z]) * 0.45 + P(BD, ts, 9) * 0.55 + [0, 0, -0.3]
    return cam, kit.smooth(tg, 15)
add(Shot([(T0b - L0, T0b, 1.0)], c0), 'dart')
# 1, 2 panel backgrounds: slow high chase (28 + 20 beats)
def cbg(ts):
    c = P(CT, ts, 5); n = len(ts)
    cam = c + kit.ease_path((-9.0, -8.0, 6.5), (-4.0, -9.0, 5.5), n)
    return cam, kit.smooth(c + [2.0, 0, 1.5], 15)
add(Shot(seg(TDV - 12.0, TDV - 9.0, 28), cbg), 'dart')
add(Shot(seg(TDV - 9.0, TDV - 6.5, 20), cbg), 'dart')
# 3 the dive: tracking beside the roof, half speed (20 beats)
T3a, T3b = TDV - 0.8, TTD + 0.6
def c3(ts):
    c = CT.pos(ts); n = len(ts)
    cam = c + kit.ease_path((-3.2, -4.6, 3.6), (-1.6, -3.6, 2.3), n)
    tg = c + kit.ease_path((PAD_X + 0.6, 0, PAD_Z + 2.4), (PAD_X + 0.3, 0, PAD_Z + 0.3), n)
    return cam, kit.smooth(tg, 9)
add(Shot(seg(T3a, T3b, 20), c3), 'dart')
# 4 panel background (28 beats)
add(Shot(seg(TDV - 6.5, TDV - 3.5, 28), cbg), 'dart')
# 5, 6 the two bad timings, from beside the car (10 beats each)
def cside(run):
    tr, ev = RUNS[run]; ct = tr['car__l']
    def f(ts):
        c = ct.pos(ts); n = len(ts)
        cam = c + kit.ease_path((-2.6, -4.2, 2.6), (-2.2, -3.9, 2.2), n)
        return cam, c + [PAD_X - 0.2, 0, PAD_Z + 0.4]
    return f
for run in ('early', 'late'):
    ev = RUNS[run][1]; tl0 = ev.get('level', ev['dive'] + 0.5); te = tend(ev)
    add(Shot(seg(min(tl0, te - 0.6) - 0.4, te + 0.9, 10), cside(run)), run)
# 7 touchdown in slow motion, camera on the roof behind the pad (16 beats)
T7a, T7b = TTD - 0.45, TTD + 0.9
def c7(ts):
    c = CT.pos(ts); n = len(ts)
    cam = c + kit.ease_path((-2.4, -1.3, 2.1), (-2.2, -1.1, 1.95), n)
    return cam, c + [PAD_X + 0.3, 0.05, PAD_Z + 0.25]
add(Shot(seg(T7a, T7b, 16), c7), 'dart')
# 8 hero: the car brakes to a stop toward the camera with the drone still on the roof (16 beats)
T8a = TSTOP - 6.5; T8b = TSTOP + 1.6
CAM8 = np.array([XSTOP + 6.2, -3.6, 1.3])
def c8(ts):
    n = len(ts); s = np.linspace(0, 1, n); s = s * s * (3 - 2 * s)
    cam = CAM8 + np.c_[np.zeros(n), -0.8 * s, 2.4 * s]
    return cam, kit.smooth(P(CT, ts) + [PAD_X, 0, 1.2], 15)
add(Shot(seg(T8a, T8b, 16), c8), 'dart')
print('frames', sh.n, 'secs', round(sh.n / 30, 1))

# ---------------- world: desert drag strip at sunrise ----------------
MD = S.MESH
def mesh_model(name, meshes, material, cast=True):
    p = MD / f'{name}.obj'
    trimesh.util.concatenate(meshes).export(str(p), file_type='obj', include_normals=True)
    return (f'<model name="{name}"><static>true</static><link name="l"><visual name="v"><cast_shadows>{"true" if cast else "false"}</cast_shadows>'
            f'<geometry><mesh><uri>{p}</uri></mesh></geometry>{material}</visual></link></model>')
def bx(sx, sy, sz, x, y, z):
    m = TC.box([sx, sy, sz]); m.apply_translation([x, y, z]); return m
def strip_obj(name, x0, x1, y0, y1, z, uv):
    X, Y = np.meshgrid(np.linspace(x0, x1, 60), np.linspace(y0, y1, 3), indexing='ij')
    return S.grid_obj(MD / f'{name}.obj', X, Y, np.full_like(X, z), uv_scale=uv)
def tex_model(name, path, tex, col, rough=0.9):
    return (f'<model name="{name}"><static>true</static><link name="l"><visual name="v"><cast_shadows>false</cast_shadows>'
            f'<geometry><mesh><uri>{path}</uri></mesh></geometry>{S.tex_mat(tex, col, rough=rough)}</visual></link></model>')

X0R, X1R = -420.0, 1420.0; HW = 7.0
asph = S.make_tex('asphalt.png')
scene = tex_model('road', strip_obj('road', X0R, X1R, -HW, HW, 0.02, 9.0), asph, (0.95, 0.95, 0.97), rough=0.75)
scene += ''.join(tex_model(f'rubber{i}', strip_obj(f'rubber{i}', -330, 260, y - 0.9, y + 0.9, 0.025, 9.0), asph, (0.55, 0.55, 0.57), rough=0.6) for i, y in enumerate((-2.2, 2.2)))
scene += tex_model('apron', strip_obj('apron', X0R, X1R, -HW - 2.6, -HW, 0.015, 12.0), S.make_tex('desert.png'), (0.78, 0.74, 0.66))
scene += tex_model('apron2', strip_obj('apron2', X0R, X1R, HW, HW + 2.6, 0.015, 12.0), S.make_tex('desert.png'), (0.78, 0.74, 0.66))
lines = [bx(X1R - X0R, 0.2, 0.01, (X0R + X1R) / 2, s * (HW - 0.35), 0.03) for s in (-1, 1)]
lines += [bx(3.0, 0.15, 0.01, x, 0, 0.03) for x in np.arange(X0R, X1R, 12.0)]
lines += [bx(0.6, 2 * HW, 0.012, -300 + 2.6, 0, 0.031)]          # start line
scene += mesh_model('lines', lines, mat((0.95, 0.95, 0.92), rough=0.6, spec=0.2), cast=False)
walls = []
for s in (-1, 1):
    for x in np.arange(X0R, X1R, 6.0): walls.append(bx(5.9, 0.6, 0.95, x + 3, s * (HW + 2.9), 0.475))
scene += mesh_model('walls', walls, mat((0.78, 0.77, 0.74), rough=0.85, spec=0.08))
poles, heads, lamps = [], [], []
for s in (-1, 1):
    for x in np.arange(X0R + 20, X1R, 55.0):
        c = TC.cylinder(radius=0.12, height=10.0, sections=12); c.apply_translation([x, s * (HW + 4.2), 5.0]); poles.append(c)
        heads.append(bx(0.5, 1.6, 0.25, x, s * (HW + 3.6), 10.0)); lamps.append(bx(0.45, 1.4, 0.05, x, s * (HW + 3.6), 9.86))
scene += mesh_model('poles', poles + heads, mat((0.35, 0.36, 0.38), rough=0.5, metal=0.6, spec=0.4))
scene += mesh_model('lamps', lamps, looks.Multirotor._emit((1.0, 0.86, 0.6), 0.6), cast=False)
boards = {}
for k, x in enumerate(np.arange(-240, X1R, 90.0)):
    col = [(1.0, 0.45, 0.08), (0.08, 0.62, 0.70), (0.95, 0.95, 0.93), (0.12, 0.14, 0.18)][k % 4]
    for s in (-1, 1): boards.setdefault(col, []).append(bx(7.5, 0.08, 0.7, x + s * 20, s * (HW + 2.55), 0.55))
scene += ''.join(mesh_model(f'boards{i}', m, mat(c, rough=0.45, spec=0.3)) for i, (c, m) in enumerate(boards.items()))
# start gantry with its lights, and a small grandstand
g = [bx(0.3, 0.3, 6.5, -296, s * (HW + 0.8), 3.25) for s in (-1, 1)] + [bx(0.4, 2 * HW + 2, 0.6, -296, 0, 6.5)]
scene += mesh_model('gantry', g, mat((0.15, 0.15, 0.17), rough=0.4, metal=0.5))
scene += mesh_model('tree_lights', [bx(0.2, 0.35, 0.35, -296.3, y, 6.0) for y in np.linspace(-1.2, 1.2, 5)], looks.Multirotor._emit((0.2, 1.0, 0.35), 1.0), cast=False)
stand = [bx(70, 2.2, 0.6 + 0.6 * k, -320, -(HW + 7 + 2.2 * k), 0.3 + 0.3 * k) for k in range(7)] + [bx(72, 17, 0.25, -320, -(HW + 13.6), 7.5)]
stand += [bx(0.3, 0.3, 7.2, -320 + x, -(HW + 5.3 + 15.4 * j), 3.6) for x in (-34, -12, 12, 34) for j in (0, 1)]
scene += mesh_model('stand', stand, mat((0.62, 0.64, 0.68), rough=0.7, spec=0.15))
scene += S.terrain('desert_mtn', seed=33, r_flat=1500, r_out=6000, hmax=420, tex=S.make_tex('desert_mtn.png'), uv=160)
sh.scene = scene; sh.ground_xml = S.ground(S.make_tex('desert.png'), 3400, (0.86, 0.8, 0.7), uv=14.0)

# ---------------- car: a hatchback with a roof pad (visual only; sim used boxes) ----------------
CAR_MESH = MD / 'car'; CAR_MESH.mkdir(exist_ok=True)
def side_extrude(pts, w, y0=0.0):
    poly = Polygon(pts).buffer(-0.06).buffer(0.06, quad_segs=6)
    m = TC.extrude_polygon(poly, w)
    m.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0]))
    m.apply_translation([0, w / 2 + y0, 0]); return m
body = side_extrude([(2.2, 0.32), (2.25, 0.62), (2.15, 0.86), (1.25, 1.04), (-2.05, 1.12), (-2.22, 0.96), (-2.22, 0.32)], 1.8)
glass = side_extrude([(1.05, 1.03), (0.35, 1.42), (-1.55, 1.42), (-2.0, 1.12), (-2.0, 1.03)], 1.56)
roof = bx(1.95, 1.5, 0.05, -0.6, 0, 1.43)
pillars = [bx(0.12, 1.6, 0.4, x, 0, 1.24) for x in (-0.15, -1.25)]
under = bx(4.1, 1.6, 0.25, 0, 0, 0.33)
rack = [bx(0.06, 1.3, 0.04, PAD_X + s * 0.45, 0, 1.47) for s in (-1, 1)]
padm = bx(1.0, 1.0, 0.06, PAD_X, 0, PAD_Z - 0.03)
hmk = [bx(0.08, 0.6, 0.004, PAD_X + s * 0.2, 0, PAD_Z + 0.002) for s in (-1, 1)] + [bx(0.4, 0.08, 0.004, PAD_X, 0, PAD_Z + 0.002)]
ring = TC.annulus(r_min=0.4, r_max=0.45, height=0.004); ring.apply_translation([PAD_X, 0, PAD_Z + 0.002])
tires, rims = [], []
for x in (1.38, -1.4):
    for s in (-1, 1):
        t_ = TC.cylinder(radius=0.34, height=0.26, sections=36); t_.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0])); t_.apply_translation([x, s * 0.8, 0.34]); tires.append(t_)
        r_ = TC.cylinder(radius=0.22, height=0.02, sections=36); r_.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0])); r_.apply_translation([x, s * 0.935, 0.34]); rims.append(r_)
head = [bx(0.06, 0.38, 0.1, 2.2, s * 0.62, 0.78) for s in (-1, 1)]
tail = [bx(0.05, 1.5, 0.08, -2.22, 0, 0.92)]
stripe = [bx(4.3, 0.28, 0.004, 0.0, s * 0.18, 1.122) for s in (-1, 1)]
parts = dict(body=([body, roof] + pillars, mat((0.92, 0.93, 0.95), rough=0.22, metal=0.3, spec=0.8)),
             stripe=(stripe, mat((0.95, 0.38, 0.06), rough=0.3, spec=0.6)),
             glass=([glass], mat((0.04, 0.06, 0.09), rough=0.04, metal=0.2, spec=0.95)),
             dark=([under] + rack + tires, mat((0.05, 0.05, 0.06), rough=0.7)),
             rims=(rims, mat((0.7, 0.72, 0.75), rough=0.25, metal=0.9, spec=0.8)),
             pad=([padm], mat((0.08, 0.08, 0.09), rough=0.9)),
             mark=(hmk + [ring], mat((1.0, 0.55, 0.06), rough=0.5, spec=0.3)),
             head=(head, looks.Multirotor._emit((1.0, 0.97, 0.88), 1.0)),
             tail=(tail, looks.Multirotor._emit((1.0, 0.08, 0.05), 1.0)))
vis = ''
for k, (ms, m_) in parts.items():
    p = CAR_MESH / f'{k}.obj'; trimesh.util.concatenate(ms).export(str(p), file_type='obj', include_normals=True)
    vis += f'<visual name="{k}"><geometry><mesh><uri>{p}</uri></mesh></geometry>{m_}</visual>'
car_model = f'<model name="car"><static>false</static><link name="l"><gravity>false</gravity>{vis}</link></model>'

mr = looks.Multirotor('deadcat7', 'racer')
models = mr.models('d0') + [car_model]
HIDE = np.array([0.0, 0.0, -300.0])
ts_all = sh.all_ts(); runs = np.concatenate([np.full(s.n, s.run, dtype=object) for s in sh.shots])
ents = {}
for run, (tr, ev) in RUNS.items():
    on = runs == run
    spin = ts_all < tend(ev)
    e = mr.entries(tr, 'd0', 'd0', ts_all, spinning=spin, rate=1.1)
    ct = tr['car__l']; q = ct.rot(ts_all).as_quat(); e['car'] = (ct.pos(ts_all), np.c_[q[:, 3], q[:, :3]])
    for k, (Pk, Qk) in e.items():
        if k not in ents: ents[k] = (np.tile(HIDE, (len(ts_all), 1)), Qk.copy())
        ents[k][0][on] = Pk[on]; ents[k][1][on] = Qk[on]
sh.render(models, ents)
sh.render_mask(models, ents)

# vertical acceleration of the drone (what the IMU would feel), from the recorded poses
_ta = np.arange(TTD - 0.6, TTD + 1.0, 0.004)
_vz = np.gradient(BD.pos(_ta)[:, 2], _ta); AZ = np.gradient(_vz, _ta) / 9.81 + 1.0
AZ = np.convolve(AZ, np.ones(5) / 5, 'same')

# ---------------- overlays ----------------
st0 = sh.starts(); shot_t = [s / 30 for s in st0]
WH = (255, 255, 255); ORA = (255, 140, 40); TEAL = (60, 220, 230); GRN = (120, 240, 140); GRY = (190, 196, 206); RED = (255, 92, 80); BLUE = (110, 200, 255)

def caption(img, text, t, t0, t1, y=1160, size=76, hl=None):
    if window(t, t0, t1, 0.12) <= 0: return
    C.caption(img, text, y=y, size=size, t=t - t0, hl=hl)

def hud(v, tr, ts, a):
    b = tr['d0__base_link']; c = tr['car__l']
    h = max(0.0, b.pos([ts])[0][2] - 0.07 - PAD_Z - c.pos([ts])[0][2]); p = abs(float(pitch(b, np.array([ts]))[0]))
    x0, y0, w = 60, 180, 960
    v.rrect(x0, y0, w, 150, 28, (12, 14, 20), 0.8 * a)
    v.text('HEIGHT', x0 + 34, y0 + 30, 30, GRY, a, 'ExtraBold'); v.text(f'{h:4.1f} m', x0 + 34, y0 + 72, 50, WH, a, 'Black', mono=True)
    v.text('TILT', x0 + 380, y0 + 30, 30, GRY, a, 'ExtraBold'); v.text(f'{p:4.0f}°', x0 + 380, y0 + 72, 50, ORA if p > 8 else GRN, a, 'Black', mono=True)
    v.text('CAR', x0 + 680, y0 + 30, 30, GRY, a, 'ExtraBold'); v.text(f'{abs(vel(c, np.array([ts]))[0][0]) * 3.6:3.0f} km/h', x0 + 680, y0 + 72, 50, WH, a, 'Black', mono=True)

def imu_graph(v, ts, a):
    x0, y0, w, h = 90, 1290, 900, 230
    v.rrect(x0 - 30, y0 - 70, w + 60, h + 110, 26, (12, 14, 20), 0.82 * a)
    v.text('vertical accel the IMU feels (g)', x0, y0 - 52, 28, GRY, a, 'Bold')
    gmax = max(4.0, float(AZ.max()) * 1.05)
    def px(t_, g): return (x0 + w * (t_ - _ta[0]) / (_ta[-1] - _ta[0]), y0 + h - h * np.clip(g / gmax, -0.1, 1.0))
    thr = 2.5
    v.line([px(_ta[0], thr), px(_ta[-1], thr)], RED, 2, a * 0.7); v.text('impact threshold', x0 + w, px(0, thr)[1] - 8, 24, RED, a, 'Bold', anchor='rb')
    m = _ta <= ts
    if m.sum() > 1: v.line([px(t_, g) for t_, g in zip(_ta[m], AZ[m])], TEAL, 5, a)

def draw(i, sh):
    k, s, j, ts = sh.frame_info(i); t = i / 30; tl = t - shot_t[k]
    img = sh.base(i)
    v = Vec()
    run = sh.shots[k].run; tr = RUNS[run][0]
    if k == 1: CP.panel_beacon(v, tl, fade_in(tl, 0.0, 0.3))
    if k == 2: CP.panel_tilt(v, tl, fade_in(tl, 0.0, 0.3))
    if k == 4: CP.panel_level(v, tl, fade_in(tl, 0.0, 0.3))
    if k == 3:
        a = fade_in(tl, 0.2, 0.35); hud(v, tr, ts, a)
        ph = 0 if ts < TDV else (1 if ts < TLV else (2 if ts < TTD else 3))
        kit.step_pills(v, ['Track', 'Dive', 'Level', 'Impact'], ph, y=1600, a=a)
    if k in (5, 6):
        hud(v, tr, ts, fade_in(tl, 0.1, 0.3))
    if k == 7:
        a = fade_in(tl, 0.2, 0.3); imu_graph(v, ts, a)
        ph = -1 if ts < TTD else (0 if ts < TTD + 0.08 else (1 if ts < EV['rvt_off'] else 2))
        kit.step_pills(v, ['Impact', 'Push down', 'Hold'], ph, y=1640, a=a)
        if TTD <= ts < EV['rvt_off']:
            p = BD.pos([ts])[0]; uv = sh.pz(i, [p + [0, 0, 0.55], p + [0, 0, 0.12]])
            v.arrow(tuple(uv[0]), tuple(uv[1]), BLUE, w=14, head=40, a=float(np.clip((ts - TTD) / 0.04, 0, 1)))
    img = v.over(img)
    if k == 0: caption(img, 'Land a drone on a car at 110 km/h?', t, 0.15, shot_t[1] - 0.05, y=1250, size=86, hl={'110': ORA, 'km/h': ORA})
    if k == 3:
        caption(img, 'Dive at 3 m/s', t, shot_t[3] + 0.3, shot_t[3] + 2.6, y=420, size=78, hl={'3': TEAL})
        tlv = shot_t[3] + (TLV - T3a) / sh.shots[3].segs[0][2]
        caption(img, 'Level out just above the pad', t, tlv - 0.2, shot_t[4] - 0.05, y=420, size=70, hl={'level': GRN})
    if k == 5: caption(img, 'Level too early: drag pulls it back', t, shot_t[5] + 0.1, shot_t[6] - 0.05, y=420, size=64, hl={'early': RED})
    if k == 6: caption(img, 'Too late: it hits at a 50° tilt', t, shot_t[6] + 0.1, shot_t[7] - 0.05, y=420, size=66, hl={'late': ORA, '50°': ORA})
    if k == 7:
        caption(img, 'IMU feels the hit, motors push it down', t, shot_t[7] + 1.0, shot_t[7] + 4.0, y=360, size=60, hl={'down': BLUE})
        caption(img, 'The team reverses the props. My sim: a 30 N push', t, shot_t[7] + 4.1, shot_t[8] - 0.05, y=360, size=50)
    if k == 8:
        a = fade_in(tl, 1.4, 0.35); v2 = Vec()
        kit.credit_card(v2, [('DART: high-speed landing', 50, WH), ('Isaac Tunney, John Bass, Prof. Alexis Lussier Desbiens', 30, (220, 228, 238)),
                             ('Université de Sherbrooke, ArduPilot DevCon 2026', 26, (220, 228, 238)),
                             ('Their tests: 38/38 landings, 10 to 110 km/h', 24, (220, 228, 238)),
                             ('Recreated in SITL + Gazebo. Beacon = true car position, push = my model', 24, (170, 180, 195)),
                             ('Airframe: ArduMorph 7-inch quad', 24, (170, 180, 195))], y=1230, a=a, title='CREDIT', col=ORA)
        img = v2.over(img)
        caption(img, '110 to 0. Still on the roof.', t, shot_t[8] + 0.2, shot_t[8] + 30, y=330, size=84, hl={'110': ORA, 'roof': ORA})
    look.vignette(img, 0.3)
    return look.grain(img, t, 3.0)

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'check':
        kit.contact(sh, draw, [int(x) for x in sys.argv[2:]] or None); sys.exit()
    sh.compose(draw, workers=int(os.environ.get('WORKERS', 4)))


    # ---------------- audio: liquid drum and bass, F minor, 174 bpm, arranged to the shots ----------------
    dur = sh.n / 30
    s = Mu.Song(BPM, 'F', True)
    prog = [0, 3, 6, 2]            # i iv VII III
    keys = s.part('rhodes', 4, vol=84, pan=52, rev=80, cho=40); strings = s.part('strings', 50, vol=76, rev=100)
    bass = s.part('reese', 39, vol=104, rev=8); stab = s.part('stab', 61, vol=86, pan=76, rev=60); lead = s.part('lead', 81, vol=74, pan=44, rev=70, cho=20)
    dr = s.drums(Mu.KIT_ELECTRONIC, vol=114)
    b = [int(round(x / BEAT)) for x in shot_t] + [int(round(dur / BEAT))]
    B = [x // 4 for x in b]
    bars = B[-1] + 1
    BREAK = {Mu.KICK: 'x.........x.....', Mu.SNARE: '....x.......x...', Mu.HHC: 'x.x.x.xxx.x.x.x.', Mu.SHAKER: '.x.x.x.x.x.x.x.x'}
    GHOST = {Mu.SNARE: '.......x.x....x.'}
    THIN = {Mu.HHC: 'x.x.x.x.x.x.x.x.', Mu.RIM: '....x.......x...'}
    HALF = {Mu.KICK: 'x...............', Mu.SNARE: '........x.......', Mu.HHC: 'x...x...x...x...'}
    def crash(bar, vel=104): dr.pattern([bar], 16, {Mu.CRASH: 'x...............'}, vel=vel)
    Mu.pads(strings, s, 0, bars, prog, center=60, vel=56)
    # 0 hook: full break
    dr.pattern(range(B[0], B[1]), 16, BREAK, vel=104); dr.pattern(range(B[0], B[1]), 16, GHOST, vel=52); crash(B[0], 100)
    Mu.bassline(bass, s, b[0], B[1] - B[0], prog, rhythm='x.....x...x.....', octave=-1, vel=98)
    # 1, 2 explainers: hats and rim, rhodes chords, quiet bass
    dr.pattern(range(B[1], B[3]), 16, THIN, vel=78)
    for bb in range(B[1], B[3]):
        d_ = prog[bb % 4]; keys.chord(bb * 4, 1.5, s.voice(d_, center=64, seventh=True), vel=68, strum=0.02); keys.chord(bb * 4 + 2.5, 1.0, s.voice(d_, center=64, seventh=True), vel=56, strum=0.02)
    Mu.bassline(bass, s, b[1], B[3] - B[1], prog[1:] + prog[:1], rhythm='x...............', octave=-1, vel=88)
    s.cue(b[3], 'riser', beats=4, amp=0.16)
    # 3 the dive: full groove with stabs
    dr.pattern(range(B[3], B[4]), 16, BREAK, vel=108, humanize=3); dr.pattern(range(B[3], B[4]), 16, GHOST, vel=50); crash(B[3])
    Mu.bassline(bass, s, b[3], B[4] - B[3], prog, rhythm='x.....x...x...x.', octave=-1, vel=102)
    Mu.arp(stab, s, b[3], B[4] - B[3], prog, rate=1.0, pattern=(0,), octave=0, vel=68)
    # 4 level explainer: thin again, rhodes arp
    dr.pattern(range(B[4], B[5]), 16, THIN, vel=76)
    Mu.arp(keys, s, b[4], B[5] - B[4], prog, rate=0.5, pattern=(0, 1, 2, 3), octave=1, vel=60)
    Mu.bassline(bass, s, b[4], B[5] - B[4], prog, rhythm='x.......x.......', octave=-1, vel=86)
    # 5, 6 the bad timings: half time
    dr.pattern(range(B[5], B[7]), 16, HALF, vel=100)
    Mu.bassline(bass, s, b[5], B[7] - B[5], prog, rhythm='x.......x.......', octave=-1, vel=98)
    # 7 slow motion: drums drop out, strings and a soft arp, riser into the hero
    Mu.arp(keys, s, b[7], B[8] - B[7], prog, rate=0.5, pattern=(0, 2, 1, 3), octave=1, vel=56)
    s.cue(b[8] - 8, 'riser', beats=8, amp=0.2)
    # 8 hero: full with the lead hook
    dr.pattern(range(B[8], bars), 16, BREAK, vel=110, humanize=3); dr.pattern(range(B[8], bars), 16, GHOST, vel=54); crash(B[8], 110)
    Mu.bassline(bass, s, b[8], bars - B[8], prog, rhythm='x.....x...x...x.', octave=-1, vel=104)
    Mu.melody(lead, s, b[8], [(0, 1.5, 4), (1.5, 0.5, 3), (2, 2, 2), (4, 1, 0), (5, 1, 2), (6, 2, 4), (8, 1.5, 5), (9.5, 0.5, 4), (10, 2, 2)], octave=1, vel=92)
    s.cue(b[8], 'impact', amp=0.5)
    mus = s.render(dur, sidechain=(b[1], b[3], 0.25))

    # sound: rotor noise only while a drone is in frame and flying, one thud per visible touchdown, tyres on the stop
    SR = C.SR; tl_ = np.arange(int(dur * SR)) / SR
    def at(kk, sim_t):
        sg = sh.shots[kk].segs[0]; return shot_t[kk] + (sim_t - sg[0]) / sg[2]
    tds = [(3, TTD, 0.5), (7, TTD, 0.7)]
    lt = RUNS['late'][1]
    if 'touchdown' in lt: tds.append((6, lt['touchdown'], 0.45))
    t_d3, t_d7 = at(3, TTD), at(7, TTD)
    def rpm(tt):
        r = np.ones_like(tt)
        for td in (t_d3, t_d7): r = np.where((tt >= td) & (tt < td + 1.2), np.clip(1.0 - (tt - td) / 0.35, 0, 1), r)
        return r
    mot = C.motor_audio(dur, rpm) * 0.34
    g = np.zeros_like(tl_)
    for kk, gg in ((0, 0.6), (3, 1.0), (5, 0.7), (6, 0.7), (7, 0.8)): g[(tl_ >= shot_t[kk]) & (tl_ < shot_t[kk + 1])] = gg
    g = np.convolve(g, np.ones(2400) / 2400, 'same'); mot *= g
    fx = sum(C.thud(dur, [at(kk, tt)], amp=amp, seed=6 + kk) for kk, tt, amp in tds)
    sk = np.zeros_like(tl_); t0, t1 = at(8, TSTOP - 4.5), at(8, TSTOP); m = (tl_ > t0) & (tl_ < t1)
    sk[m] = np.random.default_rng(8).normal(0, 1, m.sum()) * 0.05 * np.sin(np.pi * (tl_[m] - t0) / (t1 - t0))
    fx = fx + np.convolve(sk, np.ones(12) / 12, 'same')
    mix = mus * 0.95 + np.c_[mot, mot] + np.c_[fx, fx]
    out = sim.W / 'out'; out.mkdir(exist_ok=True)
    sh.finish(mix, out / f'{NAME}.mp4'); print('done', out / f'{NAME}.mp4')
