"""Short 3: landing on a car at 110 km/h, after the Dart drone tests by 3IIT, Universite de Sherbrooke (ArduPilot DevCon 2026).
The flight is a real SITL + Gazebo run (fly.py car): a kinematic car drives a drag strip at 110 km/h, the ArduMorph quad
gets the car's true position over UDP (standing in for the team's 20 Hz radio beacon), matches speed, drops onto the roof
pad and cuts its motors. The car then brakes to a stop with the drone still on it."""
import sys, os, math, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import numpy as np
import trimesh
from trimesh import creation as TC
from shapely.geometry import Polygon
import render as R, kit, look, looks, scenery as S, music as Mu, comp as C, sim
from kit import Shot, Vec, window, fade_in
from sim import mat

NAME = 's03_car'
PAD_Z = 1.55; PAD_X = -0.3
TR = {k: R.Track(v) for k, v in R.load_poses(f'{sim.W}/runs/car_land/poses.csv').items()}
EV = json.load(open(f'{sim.W}/runs/car_land/events.json'))
BD, CT = TR['d0__base_link'], TR['car__l']
TS, TDS, TTD = EV['sprint'], EV['descend'], EV['touchdown']
xs = CT.p[:, 0]; XSTOP = xs[-1]
TSTOP = CT.t[np.flatnonzero(np.abs(xs - XSTOP) > 0.05)[-1]]
print('sprint', TS, 'descend', TDS, 'touchdown', TTD, 'stop', round(TSTOP, 2), 'x', round(XSTOP, 1))

def vel(tr, ts, k=0.25):
    a = tr.pos(ts - k); b = tr.pos(ts + k); return (b - a) / (2 * k)

BPM = 174; BEAT = 60 / BPM
sh = kit.Short(NAME, 'morning', hfov=0.85)
def P(B, ts, k=1): return kit.smooth(B.pos(ts), k)
def pad(ts): return CT.pos(ts) + [PAD_X, 0, PAD_Z]

# 1 hook: low chase camera beside the car, drone riding above the roof (8 beats, real time)
TP = 146.8; L1 = 8 * BEAT
def c1(ts):
    c = P(CT, ts, 3); n = len(ts)
    cam = c + kit.ease_path((2.5, -7.6, 2.2), (-1.0, -7.0, 2.6), n)
    tg = (c + [PAD_X, 0, PAD_Z]) * 0.5 + P(BD, ts, 9) * 0.5 + [0, 0, -0.4]
    return cam, kit.smooth(tg, 15)
sh.add(Shot([(TP - L1, TP, 1.0)], c1, zoom=1.0))
# 2 setup: behind the hovering drone, looking back down the strip at the car coming (12 beats)
T2a, T2b = 128.6, 134.6; SP2 = (T2b - T2a) / (12 * BEAT)
def c2(ts):
    d = P(BD, ts, 15); c = P(CT, ts, 15)
    cx = np.maximum(d[:, 0] + 2.4, 2.4); cam = np.c_[cx, np.full(len(ts), -0.45), np.full(len(ts), 4.1)]
    tg = d + [-6.0, 0.05, -0.35]
    return kit.smooth(cam, 31), kit.smooth(tg, 31)
sh.add(Shot([(T2a, T2b, SP2)], c2, zoom=1.0))
# 3 explainer: tracking alongside the car while the gap closes and the drone comes down (24 beats)
T3a, T3b = 134.8, 153.3; SP3 = (T3b - T3a) / (24 * BEAT)
def c3(ts):
    c = P(CT, ts, 5); d = P(BD, ts, 5); n = len(ts)
    off = kit.ease_path((-5.8, -5.6, 3.4), (-4.4, -3.9, 3.1), n)
    cam = c + off
    gap = np.clip(np.abs(d[:, 0] - c[:, 0]) / 30.0, 0, 1)[:, None]
    tg = (c + [PAD_X, 0, PAD_Z]) * (1 - 0.55 * gap) + d * (0.55 * gap)
    ahead = c + np.c_[PAD_X + 1.5 + 10 * gap[:, 0], np.zeros(n), np.full(n, PAD_Z + 1.0)]; tg = tg * 0.6 + ahead * 0.4
    return cam, kit.smooth(tg, 21)
sh.add(Shot([(T3a, T3b, SP3)], c3, zoom=1.12))
# 4 touchdown: camera on the roof behind the pad (12 beats, slow)
T4a, T4b = 152.9, TTD + 0.55; SP4 = (T4b - T4a) / (12 * BEAT)
def c4(ts):
    c = CT.pos(ts); n = len(ts)
    cam = c + kit.ease_path((-3.0, -1.35, 2.25), (-2.5, -1.1, 2.0), n)
    tg = c + kit.ease_path((PAD_X + 0.8, 0.1, PAD_Z + 1.0), (PAD_X + 0.4, 0.05, PAD_Z + 0.25), n)
    return cam, tg
sh.add(Shot([(T4a, T4b, SP4)], c4, zoom=1.0))
# 5 hero: the car brakes to a stop toward the camera with the drone still on the roof (12 beats)
T5a, T5b = 172.6, TSTOP + 1.6; SP5 = (T5b - T5a) / (12 * BEAT)
CAM5 = np.array([XSTOP + 6.2, -3.6, 1.3])
def c5(ts):
    n = len(ts); s = np.linspace(0, 1, n); s = s * s * (3 - 2 * s)
    cam = CAM5 + np.c_[np.zeros(n), -0.8 * s, 2.4 * s]
    return cam, kit.smooth(P(CT, ts) + [PAD_X, 0, 1.2], 15)
sh.add(Shot([(T5a, T5b, SP5)], c5, zoom=1.45))
print('frames', sh.n, 'secs', round(sh.n / 30, 1), 'speeds', round(SP2, 2), round(SP3, 2), round(SP4, 2), round(SP5, 2))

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
ts_all = sh.all_ts()
ents = mr.entries(TR, 'd0', 'd0', ts_all, spinning=ts_all < TTD, rate=1.1)
q = CT.rot(ts_all).as_quat(); ents['car'] = (CT.pos(ts_all), np.c_[q[:, 3], q[:, :3]])
sh.render(models, ents)
sh.render_mask(models, ents)

# ---------------- overlays ----------------
st0 = sh.starts(); shot_t = [s / 30 for s in st0]
WH = (255, 255, 255); ORA = (255, 140, 40); TEAL = (60, 220, 230); GRN = (120, 240, 140); GRY = (190, 196, 206)

def caption(img, text, t, t0, t1, y=1160, size=76, hl=None):
    if window(t, t0, t1, 0.12) <= 0: return
    C.caption(img, text, y=y, size=size, t=t - t0, hl=hl)

def hud(v, ts, a):
    vc = abs(vel(CT, np.array([ts]))[0][0]) * 3.6; vd = abs(vel(BD, np.array([ts]))[0][0]) * 3.6
    d = BD.pos([ts])[0]; p = pad(np.array([ts]))[0]
    gx = d[0] - p[0]; gz = max(0.0, d[2] - 0.07 - PAD_Z)
    x0, y0, w = 60, 180, 960
    v.rrect(x0, y0, w, 236, 28, (12, 14, 20), 0.8 * a)
    for j, (lab, val, col) in enumerate((('CAR', vc, ORA), ('DRONE', vd, TEAL))):
        yy = y0 + 36 + j * 72
        v.text(lab, x0 + 34, yy, 34, col, a, 'ExtraBold')
        v.rrect(x0 + 200, yy + 6, 480, 26, 13, (40, 44, 54), a)
        v.rrect(x0 + 200, yy + 6, max(26, 480 * min(val, 130) / 130), 26, 13, col, a)
        v.text(f'{val:5.0f} km/h', x0 + 700, yy, 36, WH, a, 'ExtraBold', mono=True)
    yy = y0 + 180
    gtxt = f'{abs(gx):.1f} m ahead' if abs(gx) > 0.25 else 'over the pad'
    v.text('GAP', x0 + 34, yy - 8, 34, GRY, a, 'ExtraBold')
    v.text(gtxt, x0 + 200, yy - 8, 36, GRN if abs(gx) <= 0.25 else WH, a, 'ExtraBold', mono=True)
    v.text(f'height {gz:.1f} m', x0 + 640, yy - 8, 32, GRY, a, 'Bold', mono=True)

def beacon(v, i, ts, a):
    """radio rings from the roof antenna toward the drone, a few per second on screen."""
    ant = CT.pos([ts])[0] + [-1.9, 0.0, 1.32]; u = sh.pz(i, [ant])[0]
    if not (0 < u[0] < 1080 and 0 < u[1] < 1920): return
    tt = i / 30
    for k in range(3):
        ph = (tt * 1.6 + k / 3) % 1.0
        v.arc(tuple(u), 20 + 150 * ph, -2.6, -0.5, TEAL, w=5, a=a * (1 - ph) * 0.9)
    v.circle(tuple(u), 8, TEAL, a, fill=True)

def draw(i, sh):
    k, s, j, ts = sh.frame_info(i); t = i / 30; tl = t - shot_t[k]
    img = sh.base(i)
    v = Vec()
    if k == 2:
        a = fade_in(tl, 0.2, 0.35)
        hud(v, ts, a); beacon(v, i, ts, a * window(t, shot_t[2], shot_t[2] + 3.6, 0.3))
        ph = 0 if ts < 139.0 else (1 if ts < TDS else 2)
        kit.step_pills(v, ['Beacon', 'Match', 'Descend', 'Cut'], ph, y=1580, a=a)
    if k == 3:
        hud(v, ts, 1.0)
        kit.step_pills(v, ['Beacon', 'Match', 'Descend', 'Cut'], 2 if ts < TTD else 3, y=1580, a=1.0)
    img = v.over(img)
    if k == 0: caption(img, 'Landing a drone on a car at 110 km/h', t, 0.15, shot_t[1] - 0.05, y=250, size=86, hl={'110': ORA, 'km/h': ORA})
    if k == 1: caption(img, 'It launches before the car arrives', t, shot_t[1] + 0.2, shot_t[2] - 0.1, y=1250, size=80, hl={'launches': TEAL})
    if k == 2:
        caption(img, 'The car sends its position 20× a second', t, shot_t[2] + 0.3, shot_t[2] + 3.0, y=1380, size=66, hl={'20×': TEAL})
        caption(img, 'The drone matches speed until the gap is zero', t, shot_t[2] + 3.1, shot_t[2] + 6.2, y=1380, size=66, hl={'zero': GRN})
        caption(img, 'Then it comes down onto the pad', t, shot_t[2] + 6.3, shot_t[3] - 0.05, y=1380, size=66, hl={'pad': ORA})
    if k == 3:
        caption(img, 'Motors off the moment it touches', t, shot_t[3] + (TTD - T4a) / SP4 - 0.1, shot_t[4] - 0.05, y=1380, size=72, hl={'off': ORA})
    if k == 4:
        a = fade_in(tl, 1.4, 0.35); v2 = Vec()
        kit.credit_card(v2, [('Landing on a moving car', 50, WH), ('Dart drone team, 3IIT, Université de Sherbrooke', 32, (220, 228, 238)),
                             ('ArduPilot DevCon 2026. Their tests: 38/38 landings, 10 to 110 km/h', 26, (220, 228, 238)),
                             ('Recreated in SITL + Gazebo, beacon simulated with the true car position', 25, (170, 180, 195)),
                             ('Airframe: ArduMorph quad', 25, (170, 180, 195))], y=1230, a=a, title='CREDIT', col=ORA)
        img = v2.over(img)
        caption(img, '110 to 0. Still on the roof.', t, shot_t[4] + 0.2, shot_t[4] + 30, y=330, size=84, hl={'110': ORA, 'roof': ORA})
    look.vignette(img, 0.3)
    return look.grain(img, t, 3.0)

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'check':
        kit.contact(sh, draw, [int(x) for x in sys.argv[2:]] or None); sys.exit()
    sh.compose(draw, workers=int(os.environ.get('WORKERS', 4)))

    # ---------------- audio: liquid drum and bass, F minor, 174 bpm ----------------
    dur = sh.n / 30
    s = Mu.Song(BPM, 'F', True)
    prog = [0, 3, 6, 2]            # i iv VII III
    keys = s.part('rhodes', 4, vol=84, pan=52, rev=80, cho=40); strings = s.part('strings', 50, vol=76, rev=100)
    bass = s.part('reese', 39, vol=104, rev=8); stab = s.part('stab', 61, vol=86, pan=76, rev=60); lead = s.part('lead', 81, vol=74, pan=44, rev=70, cho=20)
    dr = s.drums(Mu.KIT_ELECTRONIC, vol=114)
    b = [int(round(x / BEAT)) for x in shot_t] + [int(round(dur / BEAT))]
    B = [x // 4 for x in b]
    bars = B[-1] + 1
    Mu.pads(strings, s, 0, bars, prog, center=60, vel=58)
    for bb in range(0, bars):
        if B[3] <= bb < B[4]: continue
        d_ = prog[bb % 4]; keys.chord(bb * 4, 1.5, s.voice(d_, center=64, seventh=True), vel=70, strum=0.02); keys.chord(bb * 4 + 2.5, 1.0, s.voice(d_, center=64, seventh=True), vel=58, strum=0.02)
    BREAK = {Mu.KICK: 'x.........x.....', Mu.SNARE: '....x.......x...', Mu.HHC: 'x.x.x.xxx.x.x.x.', Mu.SHAKER: '.x.x.x.x.x.x.x.x'}
    GHOST = {Mu.SNARE: '.......x.x....x.'}
    dr.pattern(range(B[0], B[1]), 16, BREAK, vel=104); dr.pattern(range(B[0], B[1]), 16, GHOST, vel=52)
    dr.pattern([B[0]], 16, {Mu.CRASH: 'x...............'}, vel=100)
    Mu.bassline(bass, s, b[0], B[1] - B[0], prog, rhythm='x.....x...x.....', octave=-1, vel=98)
    # setup: drums thin out to hats and rim, bass holds
    dr.pattern(range(B[1], B[2]), 16, {Mu.HHC: 'x.x.x.x.x.x.x.x.', Mu.RIM: '....x.......x...'}, vel=80)
    Mu.bassline(bass, s, b[1], B[2] - B[1], prog[1:] + prog[:1], rhythm='x...............', octave=-1, vel=90)
    s.cue(b[2], 'riser', beats=4, amp=0.16)
    # explainer: full groove
    dr.pattern(range(B[2], B[3]), 16, BREAK, vel=106, humanize=3); dr.pattern(range(B[2], B[3]), 16, GHOST, vel=50)
    dr.pattern([B[2]], 16, {Mu.CRASH: 'x...............'}, vel=104)
    Mu.bassline(bass, s, b[2], B[3] - B[2], prog, rhythm='x.....x...x...x.', octave=-1, vel=100)
    Mu.arp(stab, s, b[2] + 8, 2, prog, rate=1.0, pattern=(0,), octave=0, vel=70)
    # touchdown: drop out, strings and a soft rhodes arp, riser into the hero
    Mu.arp(keys, s, b[3], B[4] - B[3], prog, rate=0.5, pattern=(0, 1, 2, 3), octave=1, vel=58)
    s.cue(b[4], 'riser', beats=8, amp=0.2)
    # hero: full, brass stabs and a lead hook
    dr.pattern(range(B[4], bars), 16, BREAK, vel=110, humanize=3); dr.pattern(range(B[4], bars), 16, GHOST, vel=54)
    dr.pattern([B[4]], 16, {Mu.CRASH: 'x...............'}, vel=110)
    Mu.bassline(bass, s, b[4], bars - B[4], prog, rhythm='x.....x...x...x.', octave=-1, vel=104)
    Mu.melody(lead, s, b[4], [(0, 1.5, 4), (1.5, 0.5, 3), (2, 2, 2), (4, 1, 0), (5, 1, 2), (6, 2, 4), (8, 1.5, 5), (9.5, 0.5, 4), (10, 2, 2)], octave=1, vel=92)
    s.cue(b[4], 'impact', amp=0.5)
    mus = s.render(dur, sidechain=(b[2], b[3], 0.25))

    # sound: rotor noise in real-time shots only, a pass-by whoosh, the touchdown thud and motor spin-down, tyres on the stop
    SR = C.SR; tl = np.arange(int(dur * SR)) / SR
    def at(kk, sim_t):
        sg = sh.shots[kk].segs[0]; return shot_t[kk] + (sim_t - sg[0]) / sg[2]
    t_td = at(3, TTD)
    def rpm(tt): return np.where(tt < t_td, 1.0, np.clip(1.0 - (tt - t_td) / 0.35, 0, 1))
    mot = C.motor_audio(dur, rpm) * 0.36
    g = np.zeros_like(tl); g[tl < shot_t[1]] = 0.6; g[(tl >= shot_t[3]) & (tl < shot_t[4])] = 1.0
    g = np.convolve(g, np.ones(2400) / 2400, 'same'); mot *= g
    fx = C.thud(dur, [t_td], amp=0.5, seed=6)
    sk = np.zeros_like(tl); t0, t1 = at(4, T5a + 0.4), at(4, TSTOP); m = (tl > t0) & (tl < t1)
    sk[m] = np.random.default_rng(8).normal(0, 1, m.sum()) * 0.05 * np.sin(np.pi * (tl[m] - t0) / (t1 - t0))
    fx += np.convolve(sk, np.ones(12) / 12, 'same')
    mix = mus * 0.95 + np.c_[mot, mot] + np.c_[fx, fx]
    out = sim.W / 'out'; out.mkdir(exist_ok=True)
    sh.finish(mix, out / f'{NAME}.mp4'); print('done', out / f'{NAME}.mp4')
