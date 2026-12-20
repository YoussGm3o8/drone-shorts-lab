"""Short 4 (v2): two drones carry a steel beam together, after Leonard Hall's (Freespace Operations) Follow mode work in ArduPilot 4.7.
Real SITL + Gazebo flights (fly.py lift turn, lift turn_raw): two ArduMorph hexacopters hang a beam on ropes. Only the leader is
flown (GUIDED). The other one is in FOLLOW mode, fed the leader's GLOBAL_POSITION_INT (as sysid 1, 10 Hz), holding a 3 m offset
that turns with the leader (FOLL_OFS_TYPE 1). The leader yaws 90 deg so the beam goes lengthwise through a 3 m gap between
container stacks, then yaws back over the columns. Panel B compares the same flight with 4.7's jerk-limited shaping on and off."""
import sys, os, math, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import numpy as np
import trimesh
from trimesh import creation as TC
from scipy.spatial.transform import Rotation as Rot
import render as R, kit, look, looks, scenery as S, music as Mu, comp as C, sim, liftpanels as LP
from kit import Shot, Vec, window, fade_in
from sim import mat

NAME = 's04_lift'; RUN = os.environ.get('RUN', 'lift_turn')
def byaw(tr, ts):
    ax = tr['beam__l'].rot(ts).apply(np.tile([1, 0, 0.], (len(ts), 1))); return np.degrees(np.arctan2(ax[:, 1], ax[:, 0]))
def load(run):
    """events read off the poses themselves (the wall-clock events.json is a second or two off sim time)."""
    tr = {k: R.Track(v) for k, v in R.load_poses(f'{sim.W}/runs/{run}/poses.csv').items()}
    b0, bm = tr['d0__base_link'], tr['beam__l']; t = np.arange(b0.t[0], b0.t[-1], 0.02)
    p0 = b0.pos(t); pb = bm.pos(t); yw = byaw(tr, t)
    def f(cond, after=0.0): return float(t[np.flatnonzero((t > after) & cond)[0]])
    e = {'takeoff': f(p0[:, 2] > p0[0, 2] + 0.1)}
    e['turn1'] = f(yw < -4, e['takeoff'] + 8); e['go'] = f(p0[:, 1] > 0.3, e['turn1'])
    e['turn2'] = f(yw > -86, e['go'] + 8); e['set'] = f(pb[:, 2] < 4.2, e['turn2']); e['lower'] = f(p0[:, 2] < p0[np.argmin(abs(t - e['set'])) - 150, 2] - 0.06, e['turn2'])
    zr = p0[np.argmin(abs(t - e['set'] - 3.0)), 2]; e['climb'] = f(p0[:, 2] > zr + 0.25, e['set'] + 3.0); e['release'] = e['climb'] - 2.9
    return tr, e
TR, E = load(RUN)
B0, B1, BM = TR['d0__base_link'], TR['d1__base_link'], TR['beam__l']
L_ROPE = 1.05; SLING = 0.25; BEAM = (3.4, 0.14, 0.14); HX = 1.5; SITE_Y = 26.0; PIL_X = 1.3; PIL_H = 4.0

def first(tr, cond, after=0.0):
    i = np.flatnonzero((tr.t > after) & cond(tr.p)); return float(tr.t[i[0]])
TLIFT = first(BM, lambda p: p[:, 2] > 0.10)
TTO, TT1, TGO, TT2, TLOW, TSET, TREL, TCLIMB = (E[k] for k in ('takeoff', 'turn1', 'go', 'turn2', 'lower', 'set', 'release', 'climb'))
TGAP = first(B0, lambda p: p[:, 1] > 13.5, TGO)
print('lift', TLIFT, 'takeoff', TTO, 'turn1', TT1, 'go', TGO, 'gap', TGAP, 'turn2', TT2, 'lower', TLOW, 'set', TSET, 'release', TREL, 'climb', TCLIMB)

# ---------------- panel B data: same swing and set-down, shaping on vs off ----------------
def follow_data(run):
    tr, ev = load(run); b0, b1 = tr['d0__base_link'], tr['d1__base_link']
    t = np.arange(ev['turn2'] - 1.5, ev['release'], 0.02); kk = np.ones(15) / 15
    def sm(x): return np.c_[[np.convolve(np.pad(x[:, i], 7, 'edge'), kk, 'valid') for i in range(x.shape[1])]].T
    ps = sm(b1.pos(t)); v = np.gradient(ps, 0.02, axis=0); a = sm(np.gradient(v, 0.02, axis=0)); j = sm(np.gradient(a, 0.02, axis=0))
    gap = np.abs(np.linalg.norm((b1.pos(t) - b0.pos(t))[:, :2], axis=1) - 3.0)
    s = slice(50, -5)
    return dict(t=t[s] - ev['turn2'], acc=np.hypot(a[s, 0], a[s, 1]), gap=gap[s], jerk=float(np.sqrt((np.hypot(j[s, 0], j[s, 1]) ** 2).mean())),
                gap_rms=float(np.sqrt((gap[s] ** 2).mean())) * 100, low=ev['lower'] - ev['turn2'])
DS, DR = follow_data('lift_turn'), follow_data('lift_turn_raw')
n_ = min(len(DS['t']), len(DR['t']))
LP.DATA.update(t=DS['t'][:n_], shaped={k: DS[k][:n_] for k in ('acc', 'gap')}, raw={k: DR[k][:n_] for k in ('acc', 'gap')},
               acc_max=3.0, gap_max=50, stats={'jerk': (DR['jerk'], DS['jerk']), 'gap': (DR['gap_rms'], DS['gap_rms'])},
               marks=[('swing', 0.0), ('lower', DS['low'])])
print('panel B', LP.DATA['stats'], 'peak acc', DR['acc'].max(), DS['acc'].max())

BPM = 104; BEAT = 60 / BPM
sh = kit.Short(NAME, 'day', hfov=0.85)
def P(B, ts, k=1): return kit.smooth(B.pos(ts), k)
def mid(ts, k=9): return kit.smooth((B0.pos(ts) + B1.pos(ts)) / 2, k)
def seg(t0, t1, beats): return [(t0, t1, (t1 - t0) / (beats * BEAT))]

# 0 hook: in front of the container gap, the pair threads it lengthwise, real time (8 beats)
L0 = 8 * BEAT; T0 = TGAP - 2.6
def c0(ts):
    n = len(ts); m = mid(ts, 31)
    cam = kit.ease_path((-0.1, 22.5, 9.4), (-0.5, 21.6, 8.9), n)
    return cam, kit.smooth(m + [0, -0.5, -1.2], 15)
sh.add(Shot([(T0, T0 + L0, 1.0)], c0))
# 1 setup: low and wide on the stands, they take off and the beam leaves the ground (6 beats)
def c1(ts):
    n = len(ts); cam = kit.ease_path((5.2, -7.4, 1.0), (4.6, -6.6, 2.4), n)
    return cam, kit.smooth(P(BM, ts) * 0.5 + mid(ts) * 0.5, 21) + [0, 0, 0.2]
sh.add(Shot(seg(TTO - 1.0, TTO + 5.0, 6), c1))
# 2 panel A background: wide, they climb and hover (14 beats)
def cbg_a(ts):
    n = len(ts); cam = kit.ease_path((7.5, -9.0, 4.0), (6.0, -10.0, 6.5), n)
    return cam, kit.smooth(mid(ts, 31) + [0, 0, -0.6], 21)
sh.add(Shot(seg(TTO + 5.0, TT1 - 0.5, 14), cbg_a))
# 3 the first swing: high, looking down on the leader, the follower swings a quarter circle around it (12 beats)
def c3(ts):
    n = len(ts); cam = kit.ease_path((3.8, -6.8, 13.0), (4.4, -5.6, 13.6), n)
    return cam, np.array([-1.0, -1.2, 5.3]) + np.zeros((n, 3))
sh.add(Shot(seg(TT1 - 0.6, TT1 + 9.4, 12), c3))
# 4 panel C background: the same high view, slow (12 beats)
def c4(ts):
    n = len(ts); cam = kit.ease_path((4.4, -5.6, 13.6), (4.0, -4.8, 14.2), n)
    return cam, np.array([-1.0, -1.2, 5.3]) + np.zeros((n, 3))
sh.add(Shot(seg(TT1 + 9.4, TGO + 0.4, 12), c4))
# 5 the carry: high rear chase over the containers, through the gap lengthwise (14 beats)
T5a, T5b = TGO + 0.4, TGAP + 7.5
def c5(ts):
    n = len(ts); m = mid(ts, 31)
    cam = m + kit.ease_path((3.2, -8.5, 4.2), (2.6, -7.0, 3.4), n)
    return kit.smooth(cam, 21), kit.smooth(m + [0, 2.0, -1.4], 21)
sh.add(Shot(seg(T5a, T5b, 14), c5))
# 6 swing back over the columns, lower, hooks off (12 beats, three pieces)
T6 = [(TT2 - 0.4, TT2 + 9.0), (TLOW - 0.2, TSET + 0.8), (TREL - 0.4, TCLIMB + 0.4)]
SP6 = (sum(b - a for a, b in T6[:2]) + (T6[2][1] - T6[2][0]) / 2) / (12 * BEAT)
def c6(ts):
    n = len(ts); cam = kit.ease_path((4.9, 19.6, 5.6), (4.1, 20.6, 5.0), n)
    return cam, np.array([-0.3, 24.9, 5.0]) + np.zeros((n, 3))
sh.add(Shot([(T6[0][0], T6[0][1], SP6), (T6[1][0], T6[1][1], SP6), (T6[2][0], T6[2][1], SP6 * 2)], c6))
# 7 panel B background: wide side view of the hold over the columns, slow (14 beats)
def c7(ts):
    n = len(ts); cam = kit.ease_path((10.5, 17.5, 6.0), (9.5, 16.0, 7.0), n)
    return cam, np.array([0.0, 25.5, 5.0]) + np.zeros((n, 3))
sh.add(Shot(seg(TT2 + 9.0, TLOW, 14), c7))
# 8 hero: low, the pair climbs away and the beam stays on the structure (10 beats)
T8a, T8b = TCLIMB - 0.2, TCLIMB + 9.5
def c8(ts):
    n = len(ts); s = np.linspace(0, 1, n); s = s * s * (3 - 2 * s)
    cam = np.array([-5.2, 18.6, 1.5]) + np.c_[-0.4 * s, -1.6 * s, 0.9 * s]
    beam = np.array([0, SITE_Y, PIL_H + 0.3]); w = (0.35 + 0.3 * s)[:, None]
    return cam, kit.smooth(beam * (1 - w) + mid(ts, 31) * w, 15)
sh.add(Shot(seg(T8a, T8b, 10), c8))
print('starts', sh.starts()); print('frames', sh.n, 'secs', round(sh.n / 30, 1), 'sp6', round(SP6, 2))

# ---------------- world: a city construction site at midday ----------------
MD = S.MESH
def mesh_model(name, meshes, material, cast=True):
    p = MD / f'{name}.obj'
    trimesh.util.concatenate(meshes).export(str(p), file_type='obj', include_normals=True)
    return (f'<model name="{name}"><static>true</static><link name="l"><visual name="v"><cast_shadows>{"true" if cast else "false"}</cast_shadows>'
            f'<geometry><mesh><uri>{p}</uri></mesh></geometry>{material}</visual></link></model>')
def bx(sx, sy, sz, x, y, z):
    m = TC.box([sx, sy, sz]); m.apply_translation([x, y, z]); return m
def cyl(p0, p1, r, sec=10):
    p0 = np.asarray(p0, float); p1 = np.asarray(p1, float); d = p1 - p0; L = np.linalg.norm(d)
    m = TC.cylinder(radius=r, height=L, sections=sec)
    z = np.array([0, 0, 1.0]); u = d / L; ax = np.cross(z, u)
    if np.linalg.norm(ax) > 1e-9: m.apply_transform(trimesh.transformations.rotation_matrix(math.acos(np.clip(u @ z, -1, 1)), ax))
    elif u[2] < 0: m.apply_transform(trimesh.transformations.rotation_matrix(math.pi, [1, 0, 0]))
    m.apply_translation((p0 + p1) / 2); return m
def tex_model(name, path, tex, col, rough=0.9):
    return (f'<model name="{name}"><static>true</static><link name="l"><visual name="v"><cast_shadows>false</cast_shadows>'
            f'<geometry><mesh><uri>{path}</uri></mesh></geometry>{S.tex_mat(tex, col, rough=rough)}</visual></link></model>')
def flat_obj(name, x0, x1, y0, y1, z, uv):
    X, Y = np.meshgrid(np.linspace(x0, x1, 4), np.linspace(y0, y1, 4), indexing='ij')
    return S.grid_obj(MD / f'{name}.obj', X, Y, np.full_like(X, z), uv_scale=uv)
def tower_obj(name, boxes, tile=(24.0, 24.0)):
    """boxes (cx, cy, w, d, h) with UVs in metres / tile, so the facade window grid keeps its size."""
    V, T, F, N = [], [], [], []
    for cx, cy, w, d, h in boxes:
        x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2
        for (a, b, L), nrm in zip((((x0, y0), (x1, y0), w), ((x1, y0), (x1, y1), d), ((x1, y1), (x0, y1), w), ((x0, y1), (x0, y0), d)),
                                  ((0, -1, 0), (1, 0, 0), (0, 1, 0), (-1, 0, 0))):
            k = len(V); N += [nrm] * 4
            V += [(a[0], a[1], 0), (b[0], b[1], 0), (b[0], b[1], h), (a[0], a[1], h)]
            T += [(0, 0), (L / tile[0], 0), (L / tile[0], h / tile[1]), (0, h / tile[1])]
            F.append((k, k + 1, k + 2, k + 3))
        k = len(V); V += [(x0, y0, h), (x1, y0, h), (x1, y1, h), (x0, y1, h)]; T += [(0.02, 0.02)] * 4; N += [(0, 0, 1)] * 4; F.append((k, k + 1, k + 2, k + 3))
    p = MD / f'{name}.obj'
    with open(p, 'w') as f:
        for v in V: f.write('v %.3f %.3f %.3f\n' % v)
        for t in T: f.write('vt %.4f %.4f\n' % t)
        for n_ in N: f.write('vn %d %d %d\n' % n_)
        for q in F: f.write('f ' + ' '.join(f'{i + 1}/{i + 1}/{i + 1}' for i in q) + '\n')
    return p

conc = S.make_tex('concrete.png'); grav = S.make_tex('gravel.png'); asph = S.make_tex('asphalt.png')
scene = tex_model('site', flat_obj('site', -22, 22, -16, 46, 0.012, 7.0), grav, (0.95, 0.93, 0.9))
scene += tex_model('slab', flat_obj('slab', -6.5, 6.5, 23.5, 34.5, 0.18, 4.0), conc, (1.0, 1.0, 1.0))
scene += mesh_model('slab_edge', [bx(13, 11, 0.17, 0, 29, 0.085)], mat((0.66, 0.65, 0.62), rough=0.9))
scene += tex_model('street', flat_obj('street', -400, 400, -34, -22, 0.01, 10.0), asph, (0.9, 0.9, 0.92))
scene += tex_model('street2', flat_obj('street2', 30, 42, -400, 400, 0.011, 10.0), asph, (0.9, 0.9, 0.92))
# columns (the two targets match the sim boxes exactly), already placed beams, rebar on the unfinished tops
cols = [(x, y) for y in (SITE_Y, 32.0) for x in (-PIL_X, PIL_X)] + [(x, y) for y in (SITE_Y, 32.0) for x in (-4.3, 4.3)]
scene += mesh_model('columns', [bx(0.4, 0.4, PIL_H, x, y, PIL_H / 2) for x, y in cols], mat((0.74, 0.73, 0.7), rough=0.85, spec=0.08))
def ibeam(x0, x1, y0, y1, z):
    L = math.hypot(x1 - x0, y1 - y0); ang = math.atan2(y1 - y0, x1 - x0); ms = [bx(L, 0.14, 0.02, 0, 0, 0.01), bx(L, 0.14, 0.02, 0, 0, 0.13), bx(L, 0.014, 0.1, 0, 0, 0.07)]
    m = trimesh.util.concatenate(ms); m.apply_transform(trimesh.transformations.rotation_matrix(ang, [0, 0, 1])); m.apply_translation([(x0 + x1) / 2, (y0 + y1) / 2, z]); return m
placed = [ibeam(-1.7, 1.7, 32, 32, PIL_H), ibeam(-4.3, -4.3, SITE_Y - 0.2, 32.2, PIL_H), ibeam(4.3, 4.3, SITE_Y - 0.2, 32.2, PIL_H), ibeam(-4.5, -1.1, 32, 32, PIL_H + 0.14), ibeam(1.1, 4.5, 32, 32, PIL_H + 0.14)]
pile = [ibeam(-9.0, -5.6, y, y, z) for z, ys in ((0.1, (-3.6, -3.35, -3.1, -2.85)), (0.24, (-3.48, -3.23, -2.98))) for y in ys]
red = mat((0.6, 0.18, 0.1), rough=0.55, metal=0.4, spec=0.3)
scene += mesh_model('placed', placed, red) + mesh_model('pile', pile + [bx(0.14, 1.2, 0.1, x, -3.25, 0.05) for x in (-8.6, -6.0)], red)
reb = [cyl((x + dx, y + dy, PIL_H), (x + dx, y + dy, PIL_H + 0.7), 0.012, 6) for x, y in cols if abs(x) > 2 for dx in (-0.12, 0.12) for dy in (-0.12, 0.12)]
scene += mesh_model('rebar', reb, mat((0.35, 0.22, 0.15), rough=0.6, metal=0.6))
# scaffold stands under the drones: four posts and a top frame, yellow and black
st = []
for x in (-HX, HX):
    st += [bx(0.04, 0.04, 1.46, x + sx * 0.13, sy * 0.13, 0.73) for sx in (-1, 1) for sy in (-1, 1)]
    st += [bx(0.3, 0.04, 0.04, x, s * 0.13, 1.44) for s in (-1, 1)] + [bx(0.04, 0.3, 0.04, x + s * 0.13, 0, 1.44) for s in (-1, 1)]
    st += [bx(0.3, 0.03, 0.03, x, s * 0.13, 0.5) for s in (-1, 1)] + [bx(0.6, 0.6, 0.04, x, 0, 0.02)]
scene += mesh_model('stands', st, mat((1.0, 0.76, 0.05), rough=0.45, spec=0.3))
# site furniture: cones, site cabin, barriers, fence
cones = []
for x, y in ((-3.5, 3.5), (3.5, 3.5), (-3.5, 8), (3.5, 8), (-3.5, 20), (3.5, 20), (6.5, -2), (-11, 6)):
    c = TC.cone(radius=0.16, height=0.55, sections=16); c.apply_translation([x, y, 0.03]); cones.append(c); cones.append(bx(0.34, 0.34, 0.03, x, y, 0.015))
scene += mesh_model('cones', cones, mat((1.0, 0.35, 0.05), rough=0.5, spec=0.3))
scene += mesh_model('cabin', [bx(6.0, 2.4, 2.6, 12.5, 4.0, 1.4), bx(0.1, 2.45, 0.1, 12.5, 4.0, 2.72)], mat((0.93, 0.94, 0.95), rough=0.6, spec=0.3))
scene += mesh_model('cabin_win', [bx(1.2, 0.02, 0.8, 11.0 + 1.5 * k, 2.79, 1.7) for k in range(3)], mat((0.08, 0.12, 0.16), rough=0.05, spec=0.9))
fence = []
for (x0, y0, x1, y1) in ((-22, -16, 22, -16), (22, -16, 22, 46), (22, 46, -22, 46), (-22, 46, -22, -16)):
    L = math.hypot(x1 - x0, y1 - y0); n = int(L / 3.5)
    for k in range(n + 1):
        x = x0 + (x1 - x0) * k / n; y = y0 + (y1 - y0) * k / n; fence.append(bx(0.06, 0.06, 2.0, x, y, 1.0))
fence_mesh = [bx(abs(x1 - x0) + 0.05, abs(y1 - y0) + 0.05, 1.7, (x0 + x1) / 2, (y0 + y1) / 2, 1.05) for (x0, y0, x1, y1) in
              ((-22, -16.02, 22, -15.98), (21.98, -16, 22.02, 46), (-22, 45.98, 22, 46.02), (-22.02, -16, -21.98, 46))]
scene += mesh_model('fence_posts', fence, mat((0.5, 0.52, 0.55), rough=0.4, metal=0.7))
scene += mesh_model('fence_mesh', fence_mesh, mat((0.1, 0.32, 0.24), rough=0.85), cast=False)
# tower crane behind the structure (yellow lattice mast, jib, counter jib, cab)
CX, CY = -16.0, 40.0; MH = 34.0; cr = []
for sx in (-1, 1):
    for sy in (-1, 1): cr.append(cyl((CX + sx * 0.8, CY + sy * 0.8, 0), (CX + sx * 0.8, CY + sy * 0.8, MH), 0.07, 6))
for z in np.arange(0, MH, 1.6):
    for a, b in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
        cr.append(cyl((CX + a[0] * 0.8, CY + a[1] * 0.8, z), (CX + b[0] * 0.8, CY + b[1] * 0.8, z + 1.6), 0.035, 5))
JL, CJ = 44.0, 14.0
for y in (-0.6, 0.6): cr.append(cyl((CX - CJ, CY + y, MH + 0.2), (CX + JL, CY + y, MH + 0.2), 0.07, 6))
cr.append(cyl((CX - CJ, CY, MH + 1.6), (CX + JL, CY, MH + 1.6), 0.07, 6))
for x in np.arange(CX - CJ, CX + JL, 1.8):
    for y in (-0.6, 0.6): cr.append(cyl((x, CY + y, MH + 0.2), (x + 0.9, CY, MH + 1.6), 0.03, 5))
cr.append(cyl((CX, CY, MH + 1.6), (CX, CY, MH + 6.5), 0.1, 6)); cr.append(cyl((CX, CY, MH + 6.5), (CX + JL * 0.7, CY, MH + 1.6), 0.025, 5)); cr.append(cyl((CX, CY, MH + 6.5), (CX - CJ, CY, MH + 1.6), 0.025, 5))
scene += mesh_model('crane', cr, mat((1.0, 0.74, 0.06), rough=0.45, metal=0.3, spec=0.4))
scene += mesh_model('crane_dark', [bx(4.0, 2.6, 2.2, CX - CJ + 2.5, CY, MH - 0.9), bx(2.0, 1.6, 1.8, CX + 1.6, CY - 1.4, MH - 0.6),
                                   bx(1.6, 1.6, 0.6, CX + 30, CY, MH), cyl((CX + 30, CY, MH), (CX + 30, CY, 14), 0.02, 4), bx(0.5, 0.5, 0.4, CX + 30, CY, 13.8)],
                    mat((0.2, 0.21, 0.23), rough=0.6, metal=0.4))
# city: office blocks around the site, four facade looks
rng = np.random.default_rng(14); blocks = {k: [] for k in range(4)}
for ang in np.linspace(0, 2 * math.pi, 64, endpoint=False):
    for r0 in (70.0, 130.0, 210.0):
        r = r0 + rng.uniform(-12, 12); x = r * math.cos(ang) + rng.uniform(-6, 6); y = 15 + r * math.sin(ang) + rng.uniform(-6, 6)
        if -36 < y < -20 or 26 < x < 46: continue
        h = rng.uniform(14, 40) + (r0 > 100) * rng.uniform(0, 55) + (r0 > 180) * rng.uniform(0, 50)
        w = rng.uniform(14, 26); d = rng.uniform(14, 26); blocks[rng.integers(0, 4)].append((x, y, w, d, h))
for k, bl in blocks.items():
    scene += tex_model(f'city{k}', tower_obj(f'city{k}', bl), S.make_tex(f'facade{k}.png'), (1, 1, 1), rough=0.6)

# the gap: two stacks of shipping containers 3 m apart on the leader's path. Lengthwise the pair fits, sideways it can't.
GAP_X0, GAP_X1, GAP_Y = -3.0, 0.0, 13.5
CW, CL, CH = 2.44, 6.06, 2.59
ccols = [(0.14, 0.32, 0.6), (0.85, 0.36, 0.1), (0.16, 0.45, 0.3), (0.62, 0.12, 0.1), (0.75, 0.75, 0.72), (0.12, 0.2, 0.36)]
cbox = {k: [] for k in range(len(ccols))}; crib = []; ci = 0
for side, xs in ((-1, (GAP_X0 - CW / 2, GAP_X0 - 1.5 * CW)), (1, (GAP_X1 + CW / 2, GAP_X1 + 1.5 * CW))):
    for col_i, cx in enumerate(xs):
        for lv in range(3 if col_i == 0 else 2):
            z0 = lv * CH; cbox[ci % len(ccols)].append(bx(CW - 0.02, CL, CH - 0.02, cx, GAP_Y, z0 + CH / 2)); ci += 1
            if col_i == 0:     # ribs on the face that looks into the gap, and on the ends
                fx = cx - side * CW / 2
                for yy in np.arange(GAP_Y - CL / 2 + 0.2, GAP_Y + CL / 2 - 0.1, 0.28):
                    crib.append(bx(0.05, 0.07, CH - 0.16, fx - side * 0.02, yy, z0 + CH / 2))
                for yy in (GAP_Y - CL / 2, GAP_Y + CL / 2):
                    crib.append(bx(CW, 0.08, 0.1, cx, yy, z0 + 0.06)); crib.append(bx(CW, 0.08, 0.1, cx, yy, z0 + CH - 0.06))
                    for dx in (-1, 1): crib.append(bx(0.1, 0.1, CH, cx + dx * (CW / 2 - 0.05), yy, z0 + CH / 2))
for k, ms in cbox.items():
    if ms: scene += mesh_model(f'cont{k}', ms, mat(ccols[k], rough=0.6, metal=0.3, spec=0.25))
scene += mesh_model('cont_ribs', crib, mat((0.3, 0.31, 0.33), rough=0.6, metal=0.5))
scene += mesh_model('gap_stripe', [bx(0.02, CL, 0.3, x, GAP_Y, 3 * CH - 0.3) for x in (GAP_X0 + 0.011, GAP_X1 - 0.011)], mat((1.0, 0.8, 0.05), rough=0.5))
sh.scene = scene; sh.ground_xml = S.ground(conc, 2400, (0.82, 0.82, 0.8), uv=18.0)

# ---------------- moving parts: the beam, ropes, hooks, sling legs ----------------
def vis_model(name, meshes, material):
    p = MD / f'{name}.obj'; trimesh.util.concatenate(meshes).export(str(p), file_type='obj', include_normals=True)
    return f'<model name="{name}"><static>false</static><link name="l"><gravity>false</gravity><visual name="v"><geometry><mesh><uri>{p}</uri></mesh></geometry>{material}</visual></link></model>'
bmesh = [bx(BEAM[0], 0.14, 0.02, 0, 0, -0.06), bx(BEAM[0], 0.14, 0.02, 0, 0, 0.06), bx(BEAM[0], 0.014, 0.1, 0, 0, 0)]
models = [vis_model('beam', bmesh, mat((0.66, 0.2, 0.1), rough=0.5, metal=0.4, spec=0.35)),
          vis_model('beam_tag', [bx(0.5, 0.004, 0.06, 0, 0.009, 0)], mat((1.0, 0.85, 0.1), rough=0.5))]
for k in range(2):
    models.append(vis_model(f'rope{k}', [TC.cylinder(radius=0.011, height=L_ROPE, sections=8)], mat((0.12, 0.12, 0.13), rough=0.7)))
    models.append(vis_model(f'hook{k}', [bx(0.07, 0.05, 0.09, 0, 0, 0.02), TC.torus(0.03, 0.009)], mat((1.0, 0.72, 0.05), rough=0.4, metal=0.5)))
    for j in range(2): models.append(vis_model(f'sling{k}{j}', [TC.box([0.04, 0.006, 0.39])], mat((1.0, 0.45, 0.06), rough=0.75)))
mr = looks.Multirotor('hexa15', 'heavy')
models += mr.models('d0') + mr.models('d1')
ts_all = sh.all_ts()
ents = mr.entries(TR, 'd0', 'd0', ts_all, spinning=ts_all > TTO - 1.6, rate=0.9)
ents.update(mr.entries(TR, 'd1', 'd1', ts_all, spinning=ts_all > TTO - 1.4, rate=0.9))
def wxyz(r): q = r.as_quat(); return np.c_[q[:, 3], q[:, :3]]
Rb = BM.rot(ts_all); Pb = BM.pos(ts_all)
ents['beam'] = (Pb, wxyz(Rb)); ents['beam_tag'] = (Pb, wxyz(Rb))
released = ts_all > TREL + 0.5
for k in range(2):
    rp = TR[f'd{k}__rope']; ents[f'rope{k}'] = (rp.pos(ts_all), wxyz(rp.rot(ts_all)))
    clip = TR[f'd{k}__clip'].pos(ts_all); ents[f'hook{k}'] = (clip + [0, 0, -0.02], wxyz(rp.rot(ts_all)))
    sx = -HX if k == 0 else HX
    for j, dx in enumerate((-0.3, 0.3)):
        foot = Pb + Rb.apply(np.tile([sx + dx, 0, BEAM[2] / 2], (len(ts_all), 1)))
        dang = clip + np.c_[np.full(len(ts_all), dx * 0.25), np.zeros(len(ts_all)), np.full(len(ts_all), -0.38)]
        end = np.where(released[:, None], dang, foot)
        d = end - clip; u = d / np.linalg.norm(d, axis=1, keepdims=True)
        ax = np.cross(np.tile([0, 0, -1.0], (len(u), 1)), u); sn = np.linalg.norm(ax, axis=1, keepdims=True)
        ang = np.arccos(np.clip(-u[:, 2], -1, 1)); rv = np.where(sn > 1e-9, ax / np.maximum(sn, 1e-9), 0) * ang[:, None]
        cen = clip + u * 0.195
        ents[f'sling{k}{j}'] = (cen, wxyz(Rot.from_rotvec(rv)))
sh.render(models, ents)
sh.render_mask(models, ents)
# ---------------- overlays ----------------
st0 = sh.starts(); shot_t = [s / 30 for s in st0] + [sh.n / 30]
def at(kk, sim_t):
    """screen time of a sim time inside shot kk (handles shots with several segments)."""
    tt = shot_t[kk]
    for a_, b_, sp in sh.shots[kk].segs:
        if sim_t <= b_: return tt + max(0.0, sim_t - a_) / sp
        tt += (b_ - a_) / sp
    return tt
WH = (255, 255, 255); ORA = (255, 150, 40); TEAL = (60, 220, 230); GRN = (120, 240, 140); GRY = (190, 196, 206); YEL = (255, 206, 60); BLU = (90, 170, 255)

def caption(img, text, t, t0, t1, y=1160, size=74, hl=None):
    if window(t, t0, t1, 0.12) <= 0: return
    C.caption(img, text, y=y, size=size, t=t - t0, hl=hl)

def tag(v, u, text, col, a, up=150):
    w = v.text_w(text, 34) + 44; x = u[0] - w / 2; y = u[1] - up
    v.rrect(x, y, w, 58, 29, (12, 14, 20), 0.78 * a, stroke=col, sw=3)
    v.text(text, x + 22, y + 10, 34, col, a, 'ExtraBold')
    v.line([(u[0], y + 58), (u[0], u[1] - 40)], col, w=3, a=0.8 * a)

def dim(v, u0, u1, lab, col, a, dy=0):
    y = (u0[1] + u1[1]) / 2 + dy
    v.line([(u0[0], y), (u1[0], y)], col, w=4, a=a)
    for x in (u0[0], u1[0]): v.line([(x, y - 16), (x, y + 16)], col, w=4, a=a)
    tw = v.text_w(lab, 36, mono=True)
    v.rrect((u0[0] + u1[0]) / 2 - tw / 2 - 14, y + 14, tw + 28, 50, 14, (12, 14, 20), 0.75 * a)
    v.text(lab, (u0[0] + u1[0]) / 2 - tw / 2, y + 20, 36, col, a, 'ExtraBold', mono=True)

def packets(v, u0, u1, tl, a):
    for k in range(4):
        ph = (tl * 1.4 + k / 4) % 1.0; p = u0 + (u1 - u0) * ph + np.array([0, -70 * math.sin(math.pi * ph)])
        v.circle(tuple(p), 9, YEL, a * math.sin(math.pi * ph), fill=True)

def swing(v, i, ts, a):
    """the first swing seen from above: the follower's real path so far, and its v = w x r arrow."""
    u0 = sh.pz(i, [B0.pos([ts])[0]])[0]; u1 = sh.pz(i, [B1.pos([ts])[0]])[0]
    past = np.linspace(TT1 - 0.6, ts, 40); trail = sh.pz(i, B1.pos(past))
    if len(trail) > 1: v.trail([tuple(p[:2]) for p in trail], TEAL, 2, 10, 0.0, a)
    vel = (B1.pos([ts + 0.15])[0] - B1.pos([ts - 0.15])[0]) / 0.3; sp = math.hypot(vel[0], vel[1])
    if sp > 0.08:
        tip = sh.pz(i, [B1.pos([ts])[0] + vel / sp * min(2.2, 0.5 + sp * 3.0)])[0]
        v.arrow(tuple(u1[:2]), tuple(tip[:2]), BLU, w=10, head=30, a=a)
        v.text(f'{sp:.1f} m/s', tip[0] + 16, tip[1] - 6, 34, BLU, a, 'Black', anchor='lm')
    tag(v, u0, 'LEADER  ·  turns', ORA, a, up=130); tag(v, u1, 'FOLLOWER', TEAL, a, up=130)

def draw(i, sh):
    k, s, j, ts = sh.frame_info(i); t = i / 30; tl = t - shot_t[k]; L = shot_t[k + 1] - shot_t[k]
    img = sh.base(i)
    v = Vec()
    if k == 1:
        a = fade_in(tl, 0.8, 0.3); u0 = sh.pz(i, [B0.pos([ts])[0]])[0]; u1 = sh.pz(i, [B1.pos([ts])[0]])[0]
        tag(v, u0, 'LEADER  ·  flown', ORA, a); tag(v, u1, 'FOLLOW MODE', TEAL, a)
    if k == 2: LP.panel_predict(v, tl, fade_in(tl, 0.0, 0.3))
    if k == 3: swing(v, i, ts, fade_in(tl, 0.3, 0.3))
    if k == 4: LP.panel_offset(v, tl, fade_in(tl, 0.0, 0.3))
    if k == 5:
        a = fade_in(tl, 0.3, 0.3); u0 = sh.pz(i, [B0.pos([ts])[0]])[0]; u1 = sh.pz(i, [B1.pos([ts])[0]])[0]
        packets(v, u0, u1, tl, a); tag(v, u0, 'LEADER', ORA, a, up=120); tag(v, u1, 'FOLLOW MODE', TEAL, a, up=120)
        gp = [[GAP_X0, GAP_Y - CL / 2, 3 * CH + 0.05], [GAP_X1, GAP_Y - CL / 2, 3 * CH + 0.05]]
        g0, g1 = sh.pz(i, gp); ok = sh.proj(i, gp)[1]
        ga = a * window(ts, T5a, TGAP + 0.5, 0.6)
        if bool(np.all(ok)) and ga > 0: dim(v, g0, g1, '3.0 m gap', YEL, ga, dy=-60)
    if k == 6:
        a = fade_in(tl, 0.3, 0.3) * (1 - fade_in(t, at(6, TLOW) - 0.3, 0.3))
        if a > 0: swing_a = a; u0 = sh.pz(i, [B0.pos([ts])[0]])[0]; u1 = sh.pz(i, [B1.pos([ts])[0]])[0]; tag(v, u0, 'LEADER', ORA, a, up=120); tag(v, u1, 'FOLLOW MODE', TEAL, a, up=120)
    if k == 7: LP.panel_shape(v, tl, fade_in(tl, 0.0, 0.3))
    img = v.over(img)
    if k == 0:
        caption(img, 'Two drones. One steel beam.', t, 0.15, 2.4, y=250, size=88, hl={'One': YEL, 'beam.': YEL})
        caption(img, 'And a gap too narrow for it', t, 2.5, shot_t[1] - 0.05, y=250, size=80, hl={'narrow': YEL})
    if k == 1: caption(img, 'Only one of them is being flown', t, shot_t[1] + 0.4, shot_t[2] - 0.05, y=1350, size=74, hl={'one': ORA})
    if k == 3:
        caption(img, 'The leader turns on the spot', t, shot_t[3] + 0.3, shot_t[3] + L / 2, y=1450, size=70, hl={'turns': ORA})
        caption(img, 'The follower swings around it', t, shot_t[3] + L / 2 + 0.1, shot_t[4] - 0.05, y=1450, size=70, hl={'swings': TEAL})
    if k == 5:
        caption(img, 'Beam lengthwise, through the gap', t, shot_t[5] + 0.3, shot_t[5] + L * 0.55, y=1450, size=66, hl={'lengthwise,': YEL})
        caption(img, 'Still 3 m apart, nobody flying the second one', t, shot_t[5] + L * 0.55 + 0.1, shot_t[6] - 0.05, y=1450, size=58, hl={'nobody': TEAL})
    if k == 6:
        tl2, tr_ = at(6, TLOW), at(6, TREL + 0.1)
        caption(img, 'Swing back over the columns', t, shot_t[6] + 0.2, tl2 - 0.1, y=1450, size=70, hl={'columns': YEL})
        caption(img, 'Down', t, tl2, tr_ - 0.1, y=1450, size=84, hl={'Down': YEL})
        caption(img, 'Hooks off', t, tr_, shot_t[7] - 0.05, y=1450, size=84, hl={'off': ORA})
    if k == 8:
        a = fade_in(tl, 1.2, 0.35); v2 = Vec()
        kit.credit_card(v2, [('Cooperative lift with Follow mode', 46, WH), ('Leonard Hall, Freespace Operations', 32, (220, 228, 238)),
                             ('Follow mode rework in ArduPilot 4.7, DevCon 2026', 26, (220, 228, 238)),
                             ('Recreated in SITL + Gazebo: leader in GUIDED, follower in FOLLOW', 25, (170, 180, 195)),
                             ('Airframe: ArduMorph hexacopter', 25, (170, 180, 195))], y=1230, a=a, title='CREDIT', col=YEL)
        img = v2.over(img)
        caption(img, 'No crane needed.', t, shot_t[8] + 0.2, shot_t[8] + 30, y=330, size=90, hl={'crane': YEL})
    look.vignette(img, 0.28)
    return look.grain(img, t, 3.0)

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'check':
        kit.contact(sh, draw, [int(x) for x in sys.argv[2:]] or None); sys.exit()
    sh.compose(draw, workers=int(os.environ.get('WORKERS', 4)))

    # ---------------- audio: funk, E dorian, 104 bpm ----------------
    dur = sh.n / 30
    s = Mu.Song(BPM, 'E', True)
    prog = [0, 3, 0, 3]          # Em7 to A (dorian vamp)
    clav = s.part('clav', 7, vol=86, pan=40, rev=30); bass = s.part('slap', 36, vol=108, rev=10)
    gtr = s.part('mutegtr', 28, vol=70, pan=90, rev=40); organ = s.part('organ', 17, vol=64, rev=70)
    tpt = s.part('trumpet', 56, vol=92, pan=56, rev=60); tbn = s.part('trombone', 57, vol=86, pan=70, rev=60)
    dr = s.drums(Mu.KIT_STANDARD, vol=112, rev=20)
    b = [int(round(x / BEAT)) for x in shot_t]
    B = [x // 4 for x in b]; bars = B[-1] + 1
    GROOVE = {Mu.KICK: 'x..x...x..x.....', Mu.SNARE: '....x.......x...', Mu.HHC: 'xxxxxxx.xxxxxxx.', Mu.HHO: '.......x.......x'}
    GHOST = {Mu.SNARE: '.......x.x....x.'}
    LIGHT = {Mu.HHC: 'x.x.x.x.x.x.x.x.', Mu.RIM: '....x.......x...'}
    CLAV = 'x..x..x...x.x...'
    def clav_bars(b0, b1, vel=78):
        for bb in range(b0, b1):
            ch = s.voice(prog[bb % 4], center=62, seventh=True)
            for st_, c_ in enumerate(CLAV):
                if c_ == 'x': clav.chord(bb * 4 + st_ / 4, 0.18, ch, vel=vel - (st_ % 4) * 4)
    def horns(beat, degs, dur_=0.5, vel=96):
        for d_ in degs: tpt.n(beat, dur_, s.deg(d_, 1), vel); tbn.n(beat, dur_, s.deg(d_, 0), vel - 6)
    def groove(k0, k1, vel=106, crash=True):
        dr.pattern(range(B[k0], B[k1]), 16, GROOVE, vel=vel, humanize=3); dr.pattern(range(B[k0], B[k1]), 16, GHOST, vel=46)
        if crash: dr.pattern([B[k0]], 16, {Mu.CRASH: 'x...............'}, vel=100)
    def bassl(k0, k1, rh='x..x..x.x.x..x.x', vel=102): Mu.bassline(bass, s, b[k0], B[k1] - B[k0], prog, rhythm=rh, octave=-1, vel=vel)
    # 0 hook: full groove, horn stabs
    groove(0, 1, 104); bassl(0, 1, 'x..x..x.x.x..x..', 100); clav_bars(B[0], B[1]); horns(b[0], [4]); horns(b[0] + 1.5, [3]); horns(b[0] + 2, [2], 1.0)
    # 1 setup: hats and rim, bass and clav keep the pocket
    dr.pattern(range(B[1], B[2]), 16, LIGHT, vel=82); bassl(1, 2, 'x.......x.......', 92); clav_bars(B[1], B[2], 70)
    # 2 panel A: light drums, organ pad, clav
    dr.pattern(range(B[2], B[3]), 16, LIGHT, vel=78); bassl(2, 3, 'x.......x..x....', 90); clav_bars(B[2], B[3], 66)
    Mu.pads(organ, s, b[2], B[3] - B[2], prog, center=64, vel=50, seventh=True); s.cue(b[3], 'riser', beats=4, amp=0.12)
    # 3 the swing: full groove, horn swell that follows the turn
    groove(3, 4); bassl(3, 4); clav_bars(B[3], B[4]); horns(b[3] + 4, [2], 3.0, 84); horns(b[3] + 8, [4], 3.0, 90)
    # 4 panel C: break, organ and muted guitar
    dr.pattern(range(B[4], B[5]), 16, {Mu.HHC: 'x.x.x.x.x.x.x.x.'}, vel=70); bassl(4, 5, 'x...............', 86)
    Mu.pads(organ, s, b[4], B[5] - B[4], prog, center=64, vel=52, seventh=True)
    Mu.arp(gtr, s, b[4], B[5] - B[4], prog, rate=0.25, pattern=(0, 2, 1, 2), octave=0, vel=56, length=0.1); s.cue(b[5], 'riser', beats=4, amp=0.14)
    # 5 the carry: everything in
    groove(5, 6, 108); bassl(5, 6); clav_bars(B[5], B[6]); Mu.pads(organ, s, b[5], B[6] - B[5], prog, center=64, vel=54, seventh=True)
    Mu.arp(gtr, s, b[5], B[6] - B[5], prog, rate=0.25, pattern=(0, 2, 1, 2), octave=0, vel=62, length=0.1)
    # 6 set down: hats and bass only, horn swell into the release
    dr.pattern(range(B[6], B[7]), 16, {Mu.HHC: 'x.x.x.x.x.x.x.x.'}, vel=74); bassl(6, 7, 'x...............', 88)
    Mu.pads(organ, s, b[6], B[7] - B[6], prog, center=64, vel=48, seventh=True)
    # 7 panel B: light groove under the graphs
    dr.pattern(range(B[7], B[8]), 16, LIGHT, vel=80); bassl(7, 8, 'x.......x..x....', 92); clav_bars(B[7], B[8], 64)
    s.cue(b[8], 'riser', beats=4, amp=0.16)
    # 8 hero: full groove and the horn line
    groove(8, 9, 110); bassl(8, 9); clav_bars(B[8], bars)
    for (bt, dd, deg) in [(0, 0.5, 4), (0.75, 0.5, 4), (1.5, 0.5, 3), (2, 1.0, 2), (3.5, 0.5, 0), (4, 0.5, 2), (4.75, 0.5, 3), (5.5, 1.5, 4), (8, 0.5, 6), (8.75, 0.5, 4), (9.5, 2.0, 2)]:
        horns(b[8] + bt, [deg], dd, 98)
    s.cue(b[8], 'impact', amp=0.4)
    mus = s.render(dur)

    # sound: rotor hum in the close shots, a scrape as the beam leaves the ground, a clank on the columns. Nothing else.
    SR = C.SR; tl = np.arange(int(dur * SR)) / SR
    t_to = at(1, TTO); t_set = at(6, TSET); t_lift = at(1, TLIFT)
    def rpm(tt): return np.where(tt < shot_t[1], 0.8, np.where(tt < shot_t[2], np.clip((tt - (t_to - 1.0)) / 1.0, 0, 1) * 0.8, 0.8))
    mot = C.motor_audio(dur, rpm, seed=3) * 0.3 + C.motor_audio(dur, lambda tt: rpm(tt) * 0.96, seed=4) * 0.3
    g = np.zeros_like(tl)
    for kk_, gv in ((0, 0.7), (1, 0.9), (3, 0.35), (5, 0.45), (6, 0.55)): g[(tl >= shot_t[kk_]) & (tl < shot_t[kk_ + 1])] = gv
    m8 = tl >= shot_t[8]; g[m8] = 0.55 * np.clip(1 - (tl[m8] - shot_t[8]) / 3.0, 0, 1)
    g = np.convolve(g, np.ones(2400) / 2400, 'same'); mot *= g
    def clank(t0, amp=0.32):
        out = np.zeros_like(tl); i = int(t0 * SR); n = int(0.9 * SR); tt = np.arange(n) / SR
        x = sum(a_ * np.sin(2 * np.pi * f_ * tt) * np.exp(-tt * d_) for f_, a_, d_ in ((412, 1.0, 7), (1013, 0.6, 9), (1730, 0.35, 12), (2655, 0.2, 16)))
        x += np.random.default_rng(9).normal(0, 1, n) * np.exp(-tt * 60) * 0.4
        out[i:i + n] += (x * amp)[:max(0, min(n, len(out) - i))]; return out
    fx = clank(t_set) + C.thud(dur, [t_set], amp=0.25, seed=5)
    sc = np.zeros_like(tl); a0, a1 = t_lift - 0.05, t_lift + 0.35; m = (tl > a0) & (tl < a1)
    sc[m] = np.random.default_rng(10).normal(0, 1, m.sum()) * 0.04 * np.sin(np.pi * (tl[m] - a0) / (a1 - a0)); fx += np.convolve(sc, np.ones(6) / 6, 'same')
    mix = mus * 0.95 + np.c_[mot, mot] + np.c_[fx, fx]
    out = sim.W / 'out'; out.mkdir(exist_ok=True)
    sh.finish(mix, out / f'{NAME}.mp4'); print('done', out / f'{NAME}.mp4')
