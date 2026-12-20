"""Short 7: twelve drones hold a ring around a leader that only they can hear, over a drone-to-drone mesh.
After Kwaku Richter (uOttawa MEng), "ArduSwarm" and AP_SwarmMesh, Google Summer of Code 2026 with ArduPilot
(mentors Nate Mailhot and Asif Khan), ArduPilot PR #33881.

All three flights are real, flown with his branch (kwakurichter/ardupilot_gsoc, feature/AP_SwarmMesh) built for SITL:
13 ArduCopter SITL instances on his SITL mesh transport (P2P_TYPE 10), each follower running his
libraries/AP_Scripting/applets/swarm_follower.lua with its own slot on a 9 m ring (swarmnet/fly_mesh.py).
  flood: his first test's stream rates, every drone broadcasting position and status. The mesh carries about 195
         packets/s, each drone drains about one per 100 Hz tick, the backlog grows and the followers steer to an old
         leader position.
  noff:  his scale-test rates (only the leader streams position), velocity feed-forward branch switched off.
  ff:    his scale-test rates, his script as written (slot position + leader velocity).
Mesh packets are the real ones, sniffed off the SITL multicast group during each run (swarmnet/sniff_mesh.py).
Rendered in Gazebo on ArduMorph quad10 frames; rings, panels and graphs drawn on top from the logs."""
import sys, os, math, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'swarmnet'))
import numpy as np
import trimesh
from scipy.spatial.transform import Rotation as Rot
import render as R, kit, look, looks, scenery as S, music as Mu, comp as C, sim
import swarmpanels as SW
from kit import Shot, Vec, window, fade_in
from sim import mat
import analyze as AN

NAME = 's07_mesh'
RUNS_ = {}
for v in ('ff', 'noff', 'flood'):
    ev, T, X, Q, txt = AN.grid(v); RUNS_[v] = dict(ev=ev, T=T, X=X, Q=Q, pk=AN.packets(v))
EV = RUNS_['ff']['ev']; NF = EV['NF']; N = NF + 1
OFF = np.array([[e, n] for n, e in EV['offsets']])          # ENU (x=E, y=N) slot offsets
LEG0 = EV['legs'][0][0]; STOP = EV['stop']

def at(run, ts):
    r = RUNS_[run]; ts = np.atleast_1d(ts); T = r['T']
    k = np.clip(np.searchsorted(T, ts), 1, len(T) - 1); f = np.clip((ts - T[k - 1]) / (T[k] - T[k - 1]), 0, 1)
    p = r['X'][k - 1] * (1 - f)[:, None, None] + r['X'][k] * f[:, None, None]
    q = np.where((f < 0.5)[:, None, None], r['Q'][k - 1], r['Q'][k])
    return p, q

def slot_err(run, ts):
    p, _ = at(run, ts); return np.linalg.norm(p[:, 1:, :2] - (p[:, :1, :2] + OFF[None]), axis=-1)   # (len, NF)

# ---------------- numbers for the captions ----------------
tm = np.arange(LEG0, STOP, 0.1)
MED = {v: float(np.median(slot_err(v, tm))) for v in RUNS_}
# steady part of a leg (not the corners): middle 6 s of the east leg
tl_ = np.arange(EV['legs'][1][0] + 4, EV['legs'][1][0] + 10, 0.1)
LAG = {v: float(np.median(slot_err(v, tl_))) for v in RUNS_}
def rate(v, t0, t1):
    t = np.array([p['t'] for p in RUNS_[v]['pk']]); return float(((t > t0) & (t < t1)).sum() / (t1 - t0))
RATE = {v: rate(v, LEG0, STOP) for v in ('ff', 'flood')}
print('median slot error', {k: round(x, 2) for k, x in MED.items()}, 'steady lag', {k: round(x, 2) for k, x in LAG.items()}, 'pkt/s', RATE)

# leader position packets (the rings): run times
def lead_gpi(v): return np.array([p['t'] for p in RUNS_[v]['pk'] if p['org'] == 1 and p.get('msg') == 'GLOBAL_POSITION_INT'])
LG = {v: lead_gpi(v) for v in RUNS_}
ALLG_FLOOD = [(p['t'], p['org']) for p in RUNS_['flood']['pk'] if p.get('msg') == 'GLOBAL_POSITION_INT']
AFT = np.array([a for a, _ in ALLG_FLOOD]); AFO = np.array([b for _, b in ALLG_FLOOD])

# a real leader packet while hovering at 15 m, for the anatomy panel (flood run, before anyone moved: same format as ff)
PKT = [p for p in RUNS_['flood']['pk'] if p.get('hex') and p.get('msg') == 'GLOBAL_POSITION_INT' and 70 < p['t'] < 80][0]
RAW = bytes.fromhex(PKT['hex'])
from pymavlink.dialects.v20 import ardupilotmega as mavd
GP = mavd.MAVLink(None).parse_buffer(RAW[23:])[0]
print('packet', len(RAW), 'bytes, seq', PKT['seq'], GP.lat, GP.lon, GP.relative_alt)

# flood: how old is the leader position each follower steers to (follower spot minus its offset, matched to the leader's real track)
def flood_age(ts):
    p, _ = at('flood', ts); seen = p[:, 1:, :2] - OFF[None]                   # (len, NF, 2)
    T = RUNS_['flood']['T']; L = RUNS_['flood']['X'][:, 0, :2]
    out = []
    for k, t in enumerate(np.atleast_1d(ts)):
        m = T <= t; d = np.linalg.norm(L[m][:, None] - seen[k][None], axis=-1)   # (n_t, NF)
        last = [T[m][np.flatnonzero(d[:, j] < 0.6)[-1]] if (d[:, j] < 0.6).any() else T[0] for j in range(NF)]
        out.append(t - float(np.median(last)))
    return np.array(out)

# ---------------- scene: an autumn valley at sunrise ----------------
def autumn_tex():
    p = sim.TEX / 'autumn.png'
    if p.exists(): return 'autumn.png'
    from PIL import Image, ImageFilter
    n0 = 512; y, x = np.mgrid[0:n0, 0:n0] / n0
    n = S.vnoise(x * 5, y * 5, 81, 6); m = S.vnoise(x * 26, y * 26, 82, 3); g = S.vnoise(x * 9, y * 9, 83, 4)
    k = np.clip((n - 0.4) * 1.7, 0, 1)[..., None]; gk = np.clip((g - 0.55) * 3, 0, 1)[..., None]
    img = np.array([178, 148, 74.]) * (1 - k) + np.array([150, 98, 50.]) * k
    img = img * (1 - 0.45 * gk) + np.array([104, 116, 58.]) * 0.45 * gk + (m[..., None] - 0.5) * 26
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6)).save(p)
    return 'autumn.png'
MD = S.MESH / 's07'; MD.mkdir(parents=True, exist_ok=True)
def exp(name, meshes):
    p = MD / f'{name}.obj'; trimesh.util.concatenate(meshes).export(str(p), include_normals=True); return str(p)
def bx(sx, sy, sz, x, y, z): m = trimesh.creation.box((sx, sy, sz)); m.apply_translation((x, y, z)); return m
def vis(name, p, material): return f'<visual name="{name}"><geometry><mesh><uri>{p}</uri></mesh></geometry>{material}</visual>'
def static(name, visuals): return f'<model name="{name}"><static>true</static><link name="l">{visuals}</link></model>'
HOMES = np.r_[[[0.0, 0.0]], OFF]
pads = [bx(1.2, 1.2, 0.03, x, y, 0.015) for x, y in HOMES]
scene = static('pads', vis('p', exp('pads', pads), mat((0.17, 0.17, 0.19), rough=0.8)))
# the laptop flying the leader, on a folding table south-west of the ring
tab = [bx(1.4, 0.7, 0.04, -14, -12, 0.74)] + [bx(0.04, 0.04, 0.72, -14 + dx, -12 + dy, 0.36) for dx in (-0.65, 0.65) for dy in (-0.3, 0.3)]
scene += static('table', vis('t', exp('table', tab), mat((0.75, 0.74, 0.7), rough=0.6)) +
                vis('l', exp('laptop', [bx(0.36, 0.25, 0.02, -14, -12.05, 0.77), bx(0.36, 0.02, 0.24, -14, -11.93, 0.89)]), mat((0.2, 0.2, 0.22), rough=0.4, spec=0.2)))
GROUND = S.ground(autumn_tex(), size=900, uv=14.0)
scene += S.terrain('hills7', seed=7, r_flat=150, r_out=900, hmax=55, tex='autumn.png', col=(0.85, 0.82, 0.8))
scene += S.forest_ring(71, 62, 140, 110, h=(10, 17), col=(0.80, 0.56, 0.12))       # golden larches
scene += S.forest_ring(72, 66, 140, 60, h=(9, 15), col=(0.66, 0.26, 0.08))         # rust
scene += S.forest_ring(73, 70, 140, 70, h=(11, 18))                                # evergreens
lead_mr = looks.Multirotor('quad10', 'heavy'); fol_mr = looks.Multirotor('quad10', 'lab')
models = lead_mr.models('d0', led=(1.0, 0.85, 0.3), props=False)
for i in range(1, N): models += fol_mr.models(f'd{i}', led=(0.5, 0.85, 1.0), props=False)
sh = kit.Short(NAME, 'morning', hfov=0.85, scene=scene, ground_xml=GROUND)

BPM = 140; BEAT = 60 / BPM
def seg(t0, t1, beats): return [(t0, t1, (t1 - t0) / (beats * BEAT))]
def lead_s(run, ts, k=1.2):
    """leader position smoothed (for camera targets)"""
    T = RUNS_[run]['T']; L = RUNS_[run]['X'][:, 0]; dt = T[1] - T[0]; w = int(k / dt)
    ker = np.ones(2 * w + 1) / (2 * w + 1); Ls = np.stack([np.convolve(np.pad(L[:, c], w, mode='edge'), ker, 'valid') for c in range(3)], 1)
    return np.stack([np.interp(ts, T, Ls[:, c]) for c in range(3)], 1)

L1 = EV['legs'][1][0]
# 0 hook: the ring flies north and turns east, 3.5x (8 beats)
def c0(ts):
    n = len(ts); Ls = lead_s('ff', ts, 2.0); cam = Ls + kit.ease_path((-3.0, -11.0, -4.5), (-2.0, -9.0, -3.8), n)
    return cam, Ls + [1.0, 4.0, 0.8]
sh.add(Shot(seg(L1 - 9.0, L1 + 3.0, 8), c0, name='ff'))
# 1 the leader broadcasts: hovering, real time (8 beats)
def c1(ts):
    n = len(ts); return kit.ease_path((-3.0, -8.0, 11.8), (-2.2, -6.8, 12.2), n), np.tile([0.3, 1.5, 15.6], (n, 1))
sh.add(Shot(seg(76.0, 76.0 + 8 * BEAT, 8), c1, name='ff'))
# 2 one packet, opened up (12 beats, slow)
def c2(ts):
    n = len(ts); return kit.ease_path((-2.2, -6.8, 12.2), (-1.7, -6.0, 12.4), n), np.tile([0.2, 0.5, 13.2], (n, 1))
sh.add(Shot(seg(76.0 + 8 * BEAT, 76.0 + 8 * BEAT + 2.0, 12), c2, name='ff'))
# 3 inside a follower: the Lua script (12 beats), riding along on the east leg
def c3(ts):
    n = len(ts); Ls = lead_s('ff', ts); cam = Ls + kit.ease_path((-5.0, -8.0, -3.0), (-2.5, -7.0, -3.4), n)
    return cam, Ls + [1.5, 6.0, 1.8]
sh.add(Shot(seg(L1 + 1.0, L1 + 11.0, 12), c3, name='ff'))
# 4 first try: everyone talks (16 beats, 4x) - same take-off, same leader path
def c4(ts):
    n = len(ts); return kit.ease_path((-1.0, -17.0, 9.5), (-3.0, -15.0, 10.5), n), kit.ease_path((3.0, 8.0, 16.5), (8.0, 14.0, 17.0), n)
sh.add(Shot(seg(LEG0 - 2.0, L1 + 8.0, 16), c4, name='flood'))
# 5 his fix: only the leader talks; the whole box, 7x (16 beats), slow orbit
def c5(ts):
    n = len(ts); Ls = lead_s('ff', ts, 2.5); a = np.radians(np.linspace(-125, -35, n))   # orbit the moving ring
    cam = Ls + np.c_[17 * np.cos(a), 17 * np.sin(a), np.full(n, 8.0)]
    return cam, Ls + [0.0, 0.0, -2.0]
sh.add(Shot(seg(LEG0 - 1.0, STOP + 2.0, 16), c5, name='ff'))
# 6 feed-forward: same moment of the east leg, without then with (6 + 6 beats)
T6 = (L1 + 3.0, L1 + 9.5)
def c6(ts):
    n = len(ts); Ls = lead_s('ff', ts, 2.0); return Ls + kit.ease_path((-4.0, -26.0, 10.0), (0.0, -24.0, 9.0), n), Ls + [0.0, 1.0, -2.0]
sh.add(Shot(seg(*T6, 6), c6, name='noff'))
sh.add(Shot(seg(*T6, 6), c6, name='ff'))
# 7 credit: back home, low and wide in the morning light (12 beats)
def c7(ts):
    n = len(ts); return kit.ease_path((-9.0, -15.0, 9.0), (-7.0, -14.0, 10.0), n), np.tile([0.0, 1.0, 14.0], (n, 1))
sh.add(Shot(seg(STOP + 1.0, STOP + 9.0, 12), c7, name='ff'))

# ---------------- poses per frame ----------------
RUNF = []
for s in sh.shots: RUNF += [s.name] * s.n
RUNF = np.array(RUNF); ts_all = sh.all_ts()
PP = np.zeros((sh.n, N, 3)); QQ = np.zeros((sh.n, N, 4))
for run in RUNS_:
    m = RUNF == run
    if m.any(): p, q = at(run, ts_all[m]); PP[m] = p; QQ[m] = q
ents = {}
for i in range(N):
    Rb = Rot.from_quat(np.c_[QQ[:, i, 1:], QQ[:, i, :1]])
    spin = PP[:, i, 2] > 0.08
    mr = lead_mr if i == 0 else fol_mr
    ents.update(mr.entries(None, None, f'd{i}', ts_all, spinning=spin, base=(PP[:, i] + [0, 0, 0.06], Rb)))
sh.render(models, ents)
sh.render_mask(models, ents)
print('starts', sh.starts(), 'secs', round(sh.n / 30, 1))
st0 = sh.starts(); shot_t = [s / 30 for s in st0] + [sh.n / 30]

WH = (255, 255, 255); YEL = SW.YEL; RED = SW.RED; GRN = SW.GRN; CYA = SW.CYA; GRY = SW.GRY; BG = SW.BG
LEADC = (255, 200, 70); FOLC = (120, 215, 255)
def caption(img, text, t, t0, t1, y=1160, size=74, hl=None):
    if window(t, t0, t1, 0.12) <= 0: return
    C.caption(img, text, y=y, size=size, t=t - t0, hl=hl)

RING_V = 28.0; RING_R = 13.5          # drawn ring: grows at 28 m/s out to 13.5 m (just past the 9 m ring)
def ring_pts(c, r, n=72):
    a = np.linspace(0, 2 * math.pi, n); return np.c_[c[0] + r * np.cos(a), c[1] + r * np.sin(a), np.full(n, c[2])]
def draw_ring(v, i, c, r, col, a, w=5):
    pts = ring_pts(c, r); u = sh.pz(i, pts); _, ok, _ = sh.proj(i, pts); ok = np.asarray(ok, bool)
    run = []
    for p, o in zip(u, ok):
        if o: run.append(tuple(p[:2]))
        elif len(run) > 1: v.line(run, col, w, a, glow=1); run = []
        else: run = []
    if len(run) > 1: v.line(run, col, w, a, glow=1)

# packet anatomy panel
FIELDS = [('sync', 2, (120, 130, 150)), ('version', 1, (120, 130, 150)), ('type', 1, (120, 130, 150)), ('flags', 1, (120, 130, 150)),
          ('from', 1, LEADC), ('to', 1, (255, 140, 90)), ('last hop', 1, (220, 120, 255)), ('TTL', 1, (255, 110, 160)),
          ('number', 2, (110, 240, 160)), ('GPS time', 8, (130, 170, 255)), ('deadline', 2, (100, 200, 200)), ('length', 1, (200, 200, 120)),
          ('check', 1, (255, 90, 90))]
BYTE_COL = []
for nm, nb, col in FIELDS: BYTE_COL += [col] * nb
BYTE_COL += [(90, 98, 116)] * (len(RAW) - 23)
def panel_packet(v, tl, a):
    x0, y0 = 44, 1010; cw, gap, per = 56, 6, 16
    v.rrect(24, y0 - 120, 1032, 820, 30, BG, 0.88 * a, stroke=(46, 52, 90), sw=2)
    v.text(f'one mesh packet: {len(RAW)} bytes', 64, y0 - 96, 40, WH, a, 'Black')
    nshow = int(np.clip(tl / 1.4, 0, 1) * len(RAW))
    for k in range(len(RAW)):
        r_, c_ = divmod(k, per); x = x0 + c_ * (cw + gap); y = y0 + r_ * (cw + 14)
        on = k < nshow; col = BYTE_COL[k]
        v.rrect(x, y, cw, cw, 9, col, (0.92 if on else 0.15) * a)
        if on: v.text(f'{RAW[k]:02x}', x + cw / 2, y + cw / 2, 24, (14, 16, 26), a, mono=True, anchor='mm')
    # legend: what the important fields say
    al = a * fade_in(tl, 1.5, 0.4); yy = y0 + 4 * (cw + 14) + 26
    v.text('header, 23 bytes', 64, yy, 30, GRY, al, 'Bold'); v.text('then a normal MAVLink message', 600, yy, 30, GRY, al, 'Bold')
    rows = [('from', f'drone {RAW[5]}, leader', LEADC), ('to', 'everyone' if RAW[6] == 0 else f'drone {RAW[6]}', (255, 140, 90)),
            ('TTL', f'{RAW[8]} hop', (255, 110, 160)), ('number', f'{PKT["seq"]}', (110, 240, 160))]
    for k, (nm, val, col) in enumerate(rows):
        v.rrect(64, yy + 50 + k * 58, 22, 22, 5, col, al); v.text(nm, 100, yy + 44 + k * 58, 30, WH, al, 'Bold'); v.text(val, 230, yy + 44 + k * 58, 30, col, al, 'Black')
    am = a * fade_in(tl, 2.2, 0.4)
    v.text('GLOBAL_POSITION_INT', 600, yy + 44, 30, WH, am, 'Black')
    v.text(f'lat {GP.lat * 1e-7:.7f}', 600, yy + 102, 28, GRY, am, mono=True)
    v.text(f'lon {GP.lon * 1e-7:.7f}', 600, yy + 144, 28, GRY, am, mono=True)
    v.text(f'alt {GP.relative_alt / 1000:.1f} m, velocity', 600, yy + 186, 28, GRY, am, mono=True)

# follower script panel (follower 1: slot 9 m north of the leader)
FK = 1
CODE = ['-- swarm_follower.lua, every 200 ms', 'local live = swarm:get_peer_location(1)', 'local vel  = swarm:get_peer_velocity_NED(1)',
        'target:offset(9.0, 0.0)  -- my slot', 'vehicle:set_target_posvel_NED(slot, vel)']
def panel_code(v, tl, a, ts, run='ff'):
    y0 = 1180; v.rrect(24, y0, 1032, 560, 30, BG, 0.88 * a, stroke=(46, 52, 90), sw=2)
    tick = ((ts - 0.0) % 0.2) < 0.06
    for k, line in enumerate(CODE):
        col = (120, 140, 120) if k == 0 else ((200, 230, 255) if not (k == 4 and tick) else GRN)
        v.text(line, 56, y0 + 34 + k * 52, 29 if k else 27, col, a * fade_in(tl, 0.15 * k, 0.3), mono=True)
    lt = LG[run]; last = lt[lt <= ts]; age = (ts - last[-1]) * 1000 if len(last) else 0
    p, _ = at(run, [ts]); vel = np.linalg.norm(np.diff(at(run, [ts - 0.2, ts])[0][:, 0, :2], axis=0)) / 0.2
    er = float(np.linalg.norm(p[0, FK, :2] - (p[0, 0, :2] + OFF[FK - 1])))
    al = a * fade_in(tl, 0.9, 0.4); yr = y0 + 330
    SW.readout(v, 60, yr, 'leader heard', f'{age:3.0f} ms ago', YEL, al, size=50)
    SW.readout(v, 410, yr, 'leader speed', f'{vel:.1f} m/s', CYA, al, size=50)
    SW.readout(v, 760, yr, 'off my slot', f'{er:.1f} m', GRN, al, size=50)

def err_graph(v, x, y, w, h, a, tnow):
    """median distance of the 12 followers from their slots, both runs, over the 48 s box"""
    v.rrect(x, y, w, h, 26, BG, 0.86 * a, stroke=(46, 52, 90), sw=2)
    v.text('median distance from slot, m', x + 30, y + 22, 28, GRY, a, 'Bold')
    gx0, gx1, gy0, gy1 = x + 70, x + w - 30, y + h - 50, y + 80; ymax = 6.0
    for yv in (0, 2, 4, 6):
        yy = gy0 + (gy1 - gy0) * yv / ymax; v.line([(gx0, yy), (gx1, yy)], (60, 66, 84), 2, a); v.text(f'{yv}', x + 30, yy, 24, GRY, a, 'Bold', anchor='lm')
    tt = np.arange(LEG0, STOP, 0.25)
    for run, col in (('noff', RED), ('ff', GRN)):
        e = np.median(slot_err(run, tt), axis=1); m = tt <= tnow
        pts = [(gx0 + (gx1 - gx0) * (t_ - LEG0) / (STOP - LEG0), gy0 + (gy1 - gy0) * min(e_, ymax) / ymax) for t_, e_ in zip(tt[m], e[m])]
        if len(pts) > 1: v.line(pts, col, 6, a, glow=1)

def draw(i, sh):
    k, s, j, ts = sh.frame_info(i); t = i / 30; tl = t - shot_t[k]; L = shot_t[k + 1] - shot_t[k]; run = s.name
    img = sh.base(i, haze=0.5)
    P = PP[i]; cam = s.cam[j]
    uv = sh.pz(i, P); _, ok, _ = sh.proj(i, P); on = np.asarray(ok, bool)
    dist = np.linalg.norm(P - cam, axis=1); rad = np.clip(260.0 / np.maximum(dist, 1.0), 2.5, 16.0) * s.zoom
    cols = np.array([LEADC] + [FOLC] * NF, float)
    v0 = Vec()
    # mesh rings
    if k in (0, 1, 2, 3, 5, 6, 7):
        lt = LG[run]; life = RING_R / RING_V
        for tp in lt[(lt > ts - life) & (lt <= ts)]:
            r_ = (ts - tp) * RING_V; c_ = at(run, [tp])[0][0, 0]
            draw_ring(v0, i, c_, max(r_, 0.3), LEADC, 0.55 * (1 - r_ / RING_R) * (0.5 if k in (5,) else 1.0), w=4)
            hit = np.abs(np.linalg.norm(P[1:, :2] - c_[:2], axis=1) - r_) < 1.6     # followers flash as the ring reaches them
            cols[1:][hit] = (255, 255, 255)
    if k == 4:
        life = 0.35
        m = (AFT > ts - life) & (AFT <= ts)
        for tp, o in zip(AFT[m], AFO[m]):
            r_ = (ts - tp) * 20.0; c_ = at('flood', [tp])[0][0, o - 1]
            draw_ring(v0, i, c_, max(r_, 0.3), LEADC if o == 1 else (255, 120, 120), 0.35 * (1 - (ts - tp) / life), w=3)
    if k == 3:                                   # follower 1: line to its leader, its slot marked
        p0 = sh.pz(i, P[:1])[0]; pf = sh.pz(i, P[FK:FK + 1])[0]; sl = np.r_[P[0, :2] + OFF[FK - 1], P[0, 2]]
        ps = sh.pz(i, sl[None])[0]
        a3 = fade_in(tl, 0.5, 0.4)
        v0.line([tuple(p0[:2]), tuple(ps[:2])], YEL, 4, 0.7 * a3)
        v0.circle(tuple(ps[:2]), 26, GRN, 0.9 * a3, w=4); v0.circle(tuple(pf[:2]), 40, WH, 0.8 * a3, w=4)
    if k == 6:                                   # every follower: a line to where it should be
        a6 = fade_in(tl, 0.2, 0.3)
        for d in range(1, N):
            sl = np.r_[P[0, :2] + OFF[d - 1], P[d, 2]]; ps = sh.pz(i, sl[None])[0]; pf = sh.pz(i, P[d:d + 1])[0]
            e_ = np.linalg.norm(P[d, :2] - sl[:2]); col = RED if e_ > 1.5 else GRN
            v0.circle(tuple(ps[:2]), 14, col, 0.9 * a6, w=4); v0.line([tuple(pf[:2]), tuple(ps[:2])], col, 4, 0.8 * a6)
    if k == 5:                                   # trails, last 6 s
        pt = np.arange(max(LEG0 - 1, ts - 6.0), ts, 0.25)
        if len(pt) > 2:
            hist, _ = at('ff', pt)
            for d in range(N):
                u_ = sh.pz(i, hist[:, d]); _, okk, _ = sh.proj(i, hist[:, d])
                pts = [tuple(p[:2]) for p, o in zip(u_, okk) if o]
                if len(pts) > 2: v0.trail(pts, LEADC if d == 0 else FOLC, 1, 6, 0.0, 0.6, glow=False)
    img = v0.over(img)
    img = SW.glow(img, uv[on][:, :2], cols[on], rad[on], k=0.8)
    v = Vec()
    if k == 1:
        a = fade_in(tl, 0.4, 0.3)
        SW.pill(v, '5 position packets a second', 540, 1560, LEADC, a, size=40)
    if k == 2:
        panel_packet(v, tl - 0.2, fade_in(tl, 0.1, 0.3) * (1 - fade_in(tl, L - 0.25, 0.25)))
    if k == 3:
        panel_code(v, tl, fade_in(tl, 0.1, 0.3) * (1 - fade_in(tl, L - 0.25, 0.25)), ts)
    if k == 4:
        a = fade_in(tl, 0.3, 0.3)
        SW.pill(v, f'mesh traffic: {RATE["flood"]:.0f} packets/s', 540, 1440, RED, a, size=40)
        SW.pill(v, 'each drone reads about 100/s', 540, 1540, (255, 170, 120), a * fade_in(tl, 1.2, 0.3), size=36)
        if ts > LEG0 + 2:
            ag = float(flood_age([ts])[0])
            SW.pill(v, f'leader position they see: {ag:.0f} s old', 540, 1660, YEL, fade_in(ts, LEG0 + 2, 0.4), size=40)
    if k == 5:
        a = fade_in(tl, 0.8, 0.3)
        SW.pill(v, f'mesh traffic: {RATE["ff"]:.0f} packets/s', 540, 1440, GRN, a, size=40)
        e = float(np.median(slot_err('ff', [ts]))) if ts >= LEG0 else 0.0
        SW.pill(v, f'median distance from slot: {e:.1f} m', 540, 1550, WH, a * fade_in(tl, 1.4, 0.3), size=38)
    if k == 6:
        a = fade_in(tl, 0.2, 0.3)
        lab, col = ('position only', RED)
        SW.pill(v, f'{lab}: {LAG["noff"]:.1f} m behind', 540, 1520, col, a, size=42)
        err_graph(v, 60, 1610, 960, 270, a, ts)
    if k == 7:
        a = fade_in(tl, 0.0, 0.2)
        SW.pill(v, f'+ leader velocity: {LAG["ff"]:.1f} m behind', 540, 1520, GRN, a, size=42)
        err_graph(v, 60, 1610, 960, 270, a * (1 - fade_in(tl, L - 0.25, 0.25)), ts)
    if k == 8:
        a = fade_in(tl, 0.3, 0.3)
        kit.credit_card(v, [('ArduSwarm + AP_SwarmMesh', 46, WH),
                            ('Kwaku Richter · uOttawa MEng', 34, (200, 210, 230)),
                            ('Google Summer of Code 2026 with ArduPilot', 28, (170, 180, 195)),
                            ('mentors Nate Mailhot, Asif Khan · PR #33881', 26, (170, 180, 195)),
                            ('His branch + follower script, flown here in 13 SITL copters', 25, (170, 180, 195)),
                            ('ArduSwarm runs ArduPilot on Crazyflies · frames: ArduMorph', 25, (170, 180, 195))], y=1180, a=a, title='CREDIT', col=YEL)
    img = v.over(img)
    if k == 0:
        caption(img, '12 drones follow one', t, 0.12, 1.75, y=260, size=84, hl={'12': CYA, 'one': YEL})
        caption(img, 'Nobody tells them where to go', t, 1.8, shot_t[1] - 0.05, y=260, size=70, hl={'Nobody': YEL})
    if k == 1: caption(img, 'The leader broadcasts where it is', t, shot_t[1] + 0.1, shot_t[2] - 0.05, y=260, size=70, hl={'broadcasts': YEL})
    if k == 2: caption(img, 'Straight to the other drones. No ground station', t, shot_t[2] + 0.1, shot_t[3] - 0.05, y=260, size=60, hl={'drones.': YEL})
    if k == 3: caption(img, 'Each follower: leader + my offset', t, shot_t[3] + 0.1, shot_t[4] - 0.05, y=260, size=66, hl={'offset': GRN})
    if k == 4:
        caption(img, 'First try: everyone talks at once', t, shot_t[4] + 0.1, shot_t[4] + 2.8, y=260, size=64, hl={'everyone': RED})
        caption(img, 'The mesh floods. They chase old news', t, shot_t[4] + 3.0, shot_t[5] - 0.05, y=260, size=62, hl={'floods.': RED, 'old': RED})
    if k == 5:
        caption(img, "Kwaku's fix: followers stay quiet", t, shot_t[5] + 0.1, shot_t[5] + 3.2, y=260, size=64, hl={'quiet': GRN})
        caption(img, 'Only the leader talks', t, shot_t[5] + 3.4, shot_t[6] - 0.05, y=260, size=70, hl={'leader': YEL})
    if k == 6: caption(img, 'Chasing a position lags behind', t, shot_t[6] + 0.1, shot_t[7] - 0.05, y=260, size=64, hl={'lags': RED})
    if k == 7: caption(img, "So the script adds the leader's velocity", t, shot_t[7] + 0.05, shot_t[8] - 0.05, y=260, size=58, hl={'velocity': GRN})
    if k == 8: caption(img, 'A swarm with no ground station', t, shot_t[8] + 0.1, shot_t[8] + 3.2, y=260, size=66, hl={'no': YEL})
    look.vignette(img, 0.28)
    return look.grain(img, t, 3.0)

# ---------------- chip voices (numpy) ----------------
SR = Mu.SR
def env(n, a=0.004, d=0.08, s=0.6, r=0.05):
    t = np.arange(n) / SR; e = np.minimum(1, t / a) * (s + (1 - s) * np.exp(-np.maximum(t - a, 0) / d))
    nr = int(r * SR); e[-nr:] *= np.linspace(1, 0, nr) if nr < n else 1; return e
def voice(buf, t0, dur, midi, wave='p25', vol=0.2, vib=0.0, slide=0.0):
    n = int(dur * SR); i0 = int(t0 * SR)
    if i0 >= len(buf) or n < 8: return
    n = min(n, len(buf) - i0); tt = np.arange(n) / SR
    f = 440 * 2 ** ((midi - 69) / 12) * (1 + vib * np.sin(2 * math.pi * 5.5 * tt) * np.clip(tt / 0.15 - 1, 0, 1)) * 2 ** (slide * np.exp(-tt / 0.03) / 12)
    ph = np.cumsum(f) / SR % 1.0
    if wave == 'tri': x = 4 * np.abs(ph - 0.5) - 1
    elif wave == 'noise': x = np.random.default_rng(int(t0 * 1000)).uniform(-1, 1, n)
    else: x = np.where(ph < {'p12': 0.125, 'p25': 0.25, 'p50': 0.5}[wave], 1.0, -1.0)
    buf[i0:i0 + n] += x * env(n, s=0.55 if wave != 'tri' else 0.9) * vol

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'check':
        kit.contact(sh, draw, [int(x) for x in sys.argv[2:]] or None); sys.exit()
    if os.environ.get('AUDIO_ONLY') != '1': sh.compose(draw, workers=int(os.environ.get('WORKERS', 4)))

    # ---------------- audio: chiptune electro, C minor, 140 bpm, i-VI-III-VII ----------------
    dur = sh.n / 30
    s = Mu.Song(BPM, 'C', True)
    prog = [0, 5, 2, 6]
    pad = s.part('pad', 89, vol=58, pan=64, rev=80); sub = s.part('sub', 38, vol=96, rev=8)
    dr = s.drums(Mu.KIT_ELECTRONIC, vol=112, rev=16)
    b = [int(round(x / BEAT)) for x in shot_t]; B = [x // 4 for x in b]; bars = B[-1]
    print('shot beats', b, 'bars', B)
    FOUR = {Mu.KICK: 'x...x...x...x...', Mu.SNARE: '....x.......x...', Mu.HHC: 'x.x.x.x.x.x.x.x.'}
    HALF = {Mu.KICK: 'x.......x.......', Mu.HHC: '..x...x...x...x.'}
    BUSY = {Mu.KICK: 'x...x...x...x.x.', Mu.SNARE: '....x.......x..x', Mu.HHC: 'xxxxxxxxxxxxxxxx'}
    def deg(bb): return prog[bb % 4]
    def padz(b0, b1, vel=56): Mu.pads(pad, s, b0 * 4, b1 - b0, [deg(x) for x in range(b0, b1)], center=58, vel=vel)
    def subz(b0, b1, vel=92): Mu.bassline(sub, s, b0 * 4, b1 - b0, [deg(x) for x in range(b0, b1)], rhythm='x..x..x.x..x..x.', octave=-2, vel=vel)
    # 0 hook: arp + four on the floor; 1 broadcast: arp, hats; 2 packet: break, pads; 3 script: groove + sub
    dr.pattern(range(B[0], B[1]), 16, FOUR, vel=104); padz(B[0], B[1], 50)
    dr.pattern(range(B[1], B[2]), 16, {Mu.HHC: 'x.x.x.x.x.x.x.x.', Mu.KICK: 'x.......x.......'}, vel=92); padz(B[1], B[2], 54)
    padz(B[2], B[3], 62); dr.pattern(range(B[2], B[3]), 16, {Mu.HHC: '..x...x...x...x.'}, vel=70)
    dr.pattern(range(B[3], B[4]), 16, FOUR, vel=106); subz(B[3], B[4]); padz(B[3], B[4], 50)
    # 4 flood: busy, then riser into 5
    dr.pattern(range(B[4], B[5]), 16, BUSY, vel=108, humanize=3); subz(B[4], B[5], 96); s.cue(b[5], 'riser', beats=8, amp=0.18)
    # 5 fix: the drop
    dr.pattern([B[5]], 16, {Mu.CRASH: 'x...............'}, vel=100)
    dr.pattern(range(B[5], B[6]), 16, FOUR, vel=112, humanize=2); subz(B[5], B[6], 100); padz(B[5], B[6], 48)
    # 6/7 compare: half time under the first half, full under the second
    dr.pattern(range(B[6], B[7]), 16, HALF, vel=96); padz(B[6], B[7], 54); subz(B[6], B[7], 84)
    dr.pattern(range(B[7], B[8]), 16, FOUR, vel=108); subz(B[7], B[8], 96); padz(B[7], B[8], 50)
    # 8 credit
    padz(B[8], bars + 1, 58); dr.pattern(range(B[8], bars + 1), 16, HALF, vel=90)
    mus = s.render(dur, sidechain=(b[3], b[8], 0.4))

    # chip layer: pulse arps, a 25% pulse lead, triangle bass
    ch = np.zeros(int(dur * SR) + SR)
    sc = [0, 2, 3, 5, 7, 8, 10]
    def note(dg, octv=0): q, r = divmod(dg, 7); return 60 + sc[r] + 12 * (q + octv)
    def tri_ch(d): return [note(d), note(d + 2), note(d + 4)]
    def arp_bars(b0, b1, vol=0.07, wave='p12', step=0.25, oct_=1, pat=(0, 1, 2, 1, 2, 3, 2, 1)):
        for bb in range(b0, b1):
            cn = tri_ch(deg(bb)) + [tri_ch(deg(bb))[0] + 12]
            for kq in range(int(4 / step)):
                tb = (bb * 4 + kq * step) * BEAT; voice(ch, tb, step * BEAT * 0.9, cn[pat[kq % len(pat)]] + 12 * (oct_ - 1), wave, vol)
    def bass_bars(b0, b1, vol=0.22):
        for bb in range(b0, b1):
            r_ = note(deg(bb), -2)
            for kq, sp in enumerate('x.x.x.xxx.x.x.x.'):
                if sp == 'x': voice(ch, (bb * 4 + kq * 0.25) * BEAT, 0.22 * BEAT, r_ + (12 if kq in (6, 7) else 0), 'tri', vol)
    HOOK = [(0, 0.5, 4), (0.5, 0.5, 2), (1, 0.75, 4), (2, 0.5, 7), (2.5, 1.0, 6), (4, 0.5, 4), (4.5, 0.5, 2), (5, 0.75, 1), (6, 1.5, 2),
            (8, 0.5, 4), (8.5, 0.5, 2), (9, 0.75, 4), (10, 0.5, 7), (10.5, 0.5, 9), (11, 0.75, 8), (12, 0.5, 7), (12.5, 0.5, 6), (13, 2.5, 4)]
    def hook(b0, b1, vol=0.09, wave='p25'):
        for x in range(b0, b1, 4):
            for (bt, du, dg) in HOOK:
                if x * 4 + bt < b1 * 4: voice(ch, (x * 4 + bt) * BEAT, du * BEAT * 0.95, note(dg, 1), wave, vol, vib=0.012, slide=-0.6)
    arp_bars(B[0], B[2], 0.07); hook(B[0], B[1], 0.075)
    arp_bars(B[2], B[3], 0.045, 'p50', step=0.5)
    arp_bars(B[3], B[4], 0.07); bass_bars(B[3], B[4], 0.16)
    # flood: arps pile up, a second pulse a semitone off
    arp_bars(B[4], B[5], 0.07, step=0.125)
    for bb in range(B[4], B[5]):
        for kq in range(8): voice(ch, (bb * 4 + kq * 0.5 + 0.25) * BEAT, 0.2 * BEAT, note(deg(bb), 1) + 1, 'p12', 0.035)
    arp_bars(B[5], B[6], 0.07); bass_bars(B[5], B[6], 0.2); hook(B[5], B[6], 0.095)
    arp_bars(B[6], B[7], 0.05, step=0.5); bass_bars(B[7], B[8], 0.18); arp_bars(B[7], B[8], 0.065); hook(B[7], B[8], 0.08)
    arp_bars(B[8], bars + 1, 0.05, 'p50', step=0.5); hook(B[8], bars, 0.06, 'p50')
    # a quiet tick for each real leader position packet in shot 1 (you see each ring leave the leader)
    sh1 = sh.shots[1]
    for tp in LG['ff'][(LG['ff'] >= sh1.ts[0]) & (LG['ff'] <= sh1.ts[-1])]:
        j = int(np.argmin(np.abs(sh1.ts - tp))); voice(ch, shot_t[1] + j / 30, 0.03, 96, 'p50', 0.03)
    ch = ch[:len(mus)]
    dl = int(0.18 * SR); chL = ch.copy(); chR = ch.copy(); chR[dl:] += 0.25 * ch[:-dl]; chL[2 * dl:] += 0.15 * ch[:-2 * dl]
    mix = Mu.master_bus(mus * 0.85 + np.c_[chL, chR][:len(mus)] * 0.75)
    out = sim.W / 'out'; out.mkdir(exist_ok=True)
    sh.finish(mix, out / f'{NAME}.mp4'); print('done', out / f'{NAME}.mp4')
