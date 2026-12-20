"""Short 6: a 25-drone light show is cut short, and the drones have to get home without hitting each other.
After Tamás Nepusz (CollMot Robotics), "Collective Return Home in Skybrush", ArduPilot DevCon 2026.

Both flights are real: 25 ArduCopter SITL instances (internal quad physics), streamed GUIDED position, velocity and
acceleration targets from one show clock (swarm/fly_swarm.py). At the button the wind picks up (6 m/s, gusting).
  naive: every drone switches to ArduCopter's stock RTL.
  crth:  my own simple version of Skybrush's Collective Return Home, from its docs: the show keeps playing (preparation),
         the show clock slows to a stop along the show paths (slowdown), then a plan worked out before takeoff sends each
         drone home in a straight line with its own start delay so every pair stays at least 2 m apart, and LAND from 4 m.
Rendered in Gazebo on ArduMorph quad10 frames; LED glow, trails, maps and graphs drawn on top from the SITL logs."""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'swarm'))
import numpy as np
import trimesh
from scipy.spatial.transform import Rotation as Rot
import render as R, kit, look, looks, scenery as S, music as Mu, comp as C, sim
import swarmpanels as SW
from kit import Shot, Vec, window, fade_in
from sim import mat
import show as SH, analyse as AN

NAME = 's06_swarm'; N = SH.N
EVN, TN, PN, QN = AN.load('naive', att=True)
EVC, TC, PC, QC = AN.load('crth', att=True)
TRIG = EVN['trigger'] - EVN['show_start']; TRIGC = EVC['trigger'] - EVC['show_start']
PLAN = {int(k): v for k, v in EVC['plan'].items()}
DELAY = np.array([PLAN[i][0] for i in range(N)]); T_NAV = np.array([PLAN[i][1] for i in range(N)])
print('trigger', round(TRIG, 2), round(TRIGC, 2), 'delays', DELAY.max())

def at_run(run, ts):
    T, P, Q = (TN, PN, QN) if run == 'naive' else (TC, PC, QC)
    ts = np.atleast_1d(ts); k = np.clip(np.searchsorted(T, ts), 1, len(T) - 1); f = np.clip((ts - T[k - 1]) / (T[k] - T[k - 1]), 0, 1)
    p = P[k - 1] * (1 - f)[:, None, None] + P[k] * f[:, None, None]
    q = np.where((f < 0.5)[:, None, None], Q[k - 1], Q[k])
    return p, q

# ---------------- close calls and closest-pair series ----------------
IU = np.triu_indices(N, 1)
def pair_d(P):
    D = np.linalg.norm(P[:, :, None] - P[:, None], axis=-1)[:, IU[0], IU[1]]
    air = P[..., 2] > 0.7; B = air[:, IU[0]] & air[:, IU[1]]
    return np.where(B, D, np.inf)
DN = pair_d(PN); DC = pair_d(PC)
aN = TN >= TRIG; aC = TC >= TRIGC
CLOSE = []                                      # (x, y, d, t) at each pair's closest moment under 1 m
for j in np.flatnonzero((DN[aN] < 1.0).any(0)):
    k = np.flatnonzero(aN)[np.argmin(DN[aN][:, j])]; a_, b_ = IU[0][j], IU[1][j]
    mid = (PN[k, a_] + PN[k, b_]) / 2; CLOSE.append((mid[0], mid[1], mid[2], float(DN[k, j]), float(TN[k]), a_, b_))
CLOSE.sort(key=lambda c: c[4])
DMIN_N = float(DN[aN].min()); DMIN_C = float(DC[aC].min()); NCLOSE_C = int((DC[aC] < 1.0).any(0).sum())
print('close calls', len(CLOSE), 'min naive', round(DMIN_N, 2), 'min crth', round(DMIN_C, 2), NCLOSE_C)
GT_N = TN[aN] - TRIG; GD_N = DN[aN].min(1); GT_C = TC[aC] - TRIGC; GD_C = DC[aC].min(1)
def thin(t, d, k=4): return t[::k], np.minimum.reduceat(d, np.arange(0, len(d), k))
GT_N, GD_N = thin(GT_N, np.where(np.isfinite(GD_N), GD_N, 6.0)); GT_C, GD_C = thin(GT_C, np.where(np.isfinite(GD_C), GD_C, 6.0))
LAND_N = float(TN[np.flatnonzero((PN[:, :, 2] < 0.3).all(1) & (TN > TRIG))[0]]) if ((PN[:, :, 2] < 0.3).all(1) & (TN > TRIG)).any() else TN[-1]
LAND_C = float(TC[np.flatnonzero((PC[:, :, 2] < 0.3).all(1) & (TC > TRIGC))[0]])
print('all down', round(LAND_N - TRIG, 1), round(LAND_C - TRIGC, 1))

# ---------------- LEDs ----------------
COLS = SH.COL / SH.COL.max(1, keepdims=True); COLS = np.clip((COLS - 0.25) / 0.75, 0, 1) * 255
def leds(run, ts, P):
    c = COLS.copy()
    if run == 'naive' and ts >= TRIG:
        D = np.linalg.norm(P[:, None] - P[None], axis=-1) + np.eye(N) * 99
        hot = (D.min(1) < 1.3) & (P[:, 2] > 0.7); c[hot] = SW.RED
    if run == 'crth' and ts >= SH.T_STOP + TRIGC - SH.T_TRIG:
        tl = ts - (SH.T_STOP + TRIGC - SH.T_TRIG)
        for i in range(N):
            c[i] = SW.AMB if tl < DELAY[i] else (SW.GRN if P[i, 2] > 0.25 else (150, 160, 180))
    return c

# ---------------- scene ----------------
MD = S.MESH / 's06'; MD.mkdir(parents=True, exist_ok=True)
def exp(name, meshes):
    p = MD / f'{name}.obj'; trimesh.util.concatenate(meshes).export(str(p), include_normals=True); return str(p)
def bx(sx, sy, sz, x, y, z): m = trimesh.creation.box((sx, sy, sz)); m.apply_translation((x, y, z)); return m
def vis(name, p, material): return f'<visual name="{name}"><geometry><mesh><uri>{p}</uri></mesh></geometry>{material}</visual>'
def static(name, visuals): return f'<model name="{name}"><static>true</static><link name="l">{visuals}</link></model>'
pads = [bx(1.1, 1.1, 0.03, x, y, 0.015) for x, y, _ in SH.HOME]
marks = [bx(0.7, 0.06, 0.035, x, y, 0.02) for x, y, _ in SH.HOME] + [bx(0.06, 0.7, 0.035, x, y, 0.02) for x, y, _ in SH.HOME]
scene = static('pads', vis('p', exp('pads', pads), mat((0.16, 0.17, 0.2), rough=0.8)) + vis('m', exp('marks', marks), mat((0.85, 0.85, 0.8), rough=0.6)))
# a few cases and a control table at the edge of the launch area
gear = [bx(1.8, 0.8, 0.75, -11.0, -9.0, 0.375), bx(0.7, 0.5, 0.5, -9.6, -9.4, 0.25), bx(1.2, 0.6, 0.45, 10.5, -9.2, 0.225)]
scene += static('gear', vis('g', exp('gear', gear), mat((0.1, 0.1, 0.11), rough=0.5)))
scene += S.terrain('hills6', seed=6, r_flat=160, r_out=900, hmax=38)
scene += S.forest_ring(61, 70, 150, 140, h=(10, 18))
mr = looks.Multirotor('quad10', 'show')
models = []
for i in range(N): models += mr.models(f'd{i}', led=(1.0, 1.0, 1.0), props=False)
sh = kit.Short(NAME, 'night', hfov=0.85, scene=scene)

BPM = 122; BEAT = 60 / BPM
def seg(t0, t1, beats): return [(t0, t1, (t1 - t0) / (beats * BEAT))]
RING = SH.WALL_C
def ctr(run, ts): return at_run(run, ts)[0].mean(1)

# 0 hook: under the spinning ring, real time (8 beats)
def c0(ts):
    n = len(ts); return kit.ease_path((-3.0, -16.0, 1.5), (-1.0, -11.0, 2.6), n), np.tile(RING + [0, 0, -2.0], (n, 1))
sh.add(Shot(seg(28.0, 28.0 + 8 * BEAT, 8), c0, name='crth'))
# 1 build: grid lifts off, tilts up into a wall, wall turns into a ring, 5x time lapse (8 beats)
def c1(ts):
    n = len(ts); cam = kit.ease_path((-34.0, -22.0, 9.0), (-26.0, -30.0, 13.0), n)
    f = np.clip((ts - 4.0) / 20.0, 0, 1)[:, None]; f = f * f * (3 - 2 * f)
    return cam, (np.array([0, 2, 6.0]) * (1 - f) + (RING + [0, 0, -2]) * f)
sh.add(Shot(seg(3.0, 25.5, 8), c1, name='crth'))
# 2 plain RTL: button pressed, wind, everyone flies straight home (16 beats)
T2 = (TRIG - 1.2, TRIG + 24.0)
def c2(ts):
    n = len(ts); cam = kit.ease_path((40.0, -22.0, 9.0), (36.0, -28.0, 7.0), n)
    return cam, np.tile([0.0, 9.0, 13.5], (n, 1))
sh.add(Shot(seg(*T2, 16), c2, name='naive'))
# 3 map of what just happened, over a slow drift past the ring (8 beats)
def c3(ts):
    n = len(ts); return kit.ease_path((-14.0, -10.0, 3.0), (-8.0, -13.0, 4.0), n), np.tile(RING + [0, 0, 1.0], (n, 1))
sh.add(Shot(seg(30.0, 30.0 + 8 * BEAT * 0.6, 8), c3, name='crth'))
# 4 collective: preparation then slowdown, close to the ring (12 beats)
T4 = (TRIGC - 1.0, TRIGC + SH.T_PREP + SH.T_SLOW + 0.4)
def c4(ts):
    n = len(ts); return kit.ease_path((9.0, -2.0, 15.0), (6.0, 2.0, 17.0), n), np.tile(RING, (n, 1))
sh.add(Shot(seg(*T4, 12), c4, name='crth'))
TSTOP = TRIGC + SH.T_PREP + SH.T_SLOW
# 5 the plan, over the stopped ring (8 beats, nearly frozen)
def c5(ts):
    n = len(ts); return kit.ease_path((2.0, -14.0, 6.0), (-2.0, -15.0, 7.0), n), np.tile(RING + [0, 0, 1.0], (n, 1))
sh.add(Shot(seg(TSTOP, TSTOP + 0.8, 8), c5, name='crth'))
# 6 everyone waits their turn: return home, same side view as the plain RTL (16 beats)
T6 = (TSTOP + 0.8, LAND_C - 4.0)
def c6(ts):
    n = len(ts); cam = kit.ease_path((40.0, -22.0, 9.0), (30.0, -26.0, 8.0), n)
    f = np.clip((ts - (T6[0] + 6.0)) / (T6[1] - T6[0] - 6.0), 0, 1)[:, None]; f = f * f * (3 - 2 * f)
    return cam, np.array([0.0, 9.0, 13.5]) * (1 - f) + np.array([0.0, 2.0, 4.0]) * f
sh.add(Shot(seg(T6[0], T6[0] + 4.4, 6) + seg(T6[0] + 4.4, T6[1], 10), c6, name='crth'))
# 7 touchdown on the grid, high and close, result card (8 beats)
def c7(ts):
    n = len(ts); return kit.ease_path((7.0, -15.0, 13.0), (5.0, -12.0, 10.0), n), np.tile([0, 0.5, 0.0], (n, 1))
sh.add(Shot(seg(LAND_C - 9.0, LAND_C + 1.5, 8), c7, name='crth'))
# 8 credit: back to the ring in the show, low and wide (8 beats)
def c8(ts):
    n = len(ts); return kit.ease_path((12.0, -14.0, 2.0), (6.0, -17.0, 2.6), n), np.tile(RING + [0, 0, -1.0], (n, 1))
sh.add(Shot(seg(32.0, 32.0 + 8 * BEAT, 8), c8, name='crth'))

# ---------------- poses per frame ----------------
RUNS = []
for s in sh.shots: RUNS += [s.name] * s.n
RUNS = np.array(RUNS); ts_all = sh.all_ts()
PP = np.zeros((sh.n, N, 3)); QQ = np.zeros((sh.n, N, 4))
for run in ('naive', 'crth'):
    m = RUNS == run; p, q = at_run(run, ts_all[m]); PP[m] = p; QQ[m] = q
ents = {}
for i in range(N):
    Rb = Rot.from_quat(np.c_[QQ[:, i, 1:], QQ[:, i, :1]])
    spin = PP[:, i, 2] > 0.06
    ents.update(mr.entries(None, None, f'd{i}', ts_all, spinning=spin, base=(PP[:, i] + [0, 0, 0.06], Rb)))
sh.render(models, ents)
sh.render_mask(models, ents)
print('starts', sh.starts(), 'secs', round(sh.n / 30, 1))
st0 = sh.starts(); shot_t = [s / 30 for s in st0] + [sh.n / 30]

# map data
MAP = SW.Map(90, 330, 900, 700)
STOPN = at_run('naive', [TRIG])[0][0]
PATHS = []
for i in range(N):
    m = (TN >= TRIG) & (TN <= LAND_N); PATHS.append(PN[m, i, :2][::4])
CLOSE_MAP = [(c[0], c[1], c[3], (c[4] - TRIG) / max(1e-6, LAND_N - TRIG)) for c in CLOSE]

WH = (255, 255, 255); YEL = SW.YEL; RED = SW.RED; GRN = SW.GRN
def caption(img, text, t, t0, t1, y=1160, size=74, hl=None):
    if window(t, t0, t1, 0.12) <= 0: return
    C.caption(img, text, y=y, size=size, t=t - t0, hl=hl)

def draw(i, sh):
    k, s, j, ts = sh.frame_info(i); t = i / 30; tl = t - shot_t[k]; L = shot_t[k + 1] - shot_t[k]; run = s.name
    img = sh.base(i, haze=0.6)
    P = PP[i]; c = leds(run, ts, P)
    uv = sh.pz(i, P); _, ok, _ = sh.proj(i, P)
    cam = s.cam[j]; dist = np.linalg.norm(P - cam, axis=1)
    on = (np.asarray(ok, bool)) & (P[:, 2] > -1)
    rad = np.clip(520.0 / np.maximum(dist, 1.0), 3.0, 30.0) * s.zoom
    v0 = Vec()
    if run == 'crth' and k == 6:            # light trails: the last 4 s of each path
        pt = np.arange(max(T6[0], ts - 4.0), ts, 0.2)
        if len(pt) > 2:
            hist, _ = at_run('crth', pt)
            for d in range(N):
                u_ = sh.pz(i, hist[:, d]); _, okk, _ = sh.proj(i, hist[:, d])
                pts = [tuple(p[:2]) for p, o in zip(u_, okk) if o]
                if len(pts) > 2: v0.trail(pts, tuple(int(x) for x in c[d]), 1, 6, 0.0, 0.55, glow=False)
    if run == 'naive' and k == 2 and ts > TRIG:
        pt = np.arange(TRIG, ts, 0.25)
        if len(pt) > 2:
            hist, _ = at_run('naive', pt)
            for d in range(N):
                u_ = sh.pz(i, hist[:, d]); _, okk, _ = sh.proj(i, hist[:, d])
                pts = [tuple(p[:2]) for p, o in zip(u_, okk) if o]
                if len(pts) > 2: v0.trail(pts, (255, 150, 130), 1, 4, 0.0, 0.35, glow=False)
    img = v0.over(img)
    img = SW.glow(img, uv[on][:, :2], c[on], rad[on], k=0.9)
    v = Vec()
    if k == 1:
        pass
    if k == 2:
        a = fade_in(ts, TRIG, 0.2)
        if ts >= TRIG:
            shown = [cc for cc in CLOSE if cc[4] <= ts]
            for cc in shown:
                age = ts - cc[4]
                if age < 4.5:
                    u_ = sh.pz(i, np.array([cc[:3]]))[0]; aa = a * (1 - age / 4.5)
                    v.circle(tuple(u_[:2]), 30 + 16 * age, RED, aa, w=6)
                    if age < 3.0: SW.pill(v, f'{cc[3]:.2f} m', u_[0], u_[1] - 80, RED, aa, size=32)
            SW.pill(v, f'close calls under 1 m: {len(shown)}', 540, 1540, RED, a, size=44)
            w_ = fade_in(ts, TRIG, 0.3) * (1 - fade_in(tl, L - 0.3, 0.3))
            SW.pill(v, 'wind 6 m/s, gusting', 540, 420, (200, 220, 255), w_, size=34)
    if k == 3:
        a = fade_in(tl, 0.0, 0.3) * (1 - fade_in(tl, L - 0.3, 0.3))
        SW.panel_naive_map(v, tl, a, MAP, SH.HOME, PATHS, STOPN, COLS, CLOSE_MAP)
    if k in (4, 5, 6):
        ph = 0 if ts < TRIGC + SH.T_PREP else (1 if ts < TSTOP else 2)
        a = fade_in(t, shot_t[4], 0.3) * (1 - (fade_in(tl, L - 0.3, 0.3) if k == 6 else 0))
        kit.step_pills(v, ['Prepare', 'Slow down', 'Go home'], ph, y=1660, a=a)
        if k == 4 and ts >= TRIGC:
            g = fade_in(ts, TRIGC, 0.3); SW.gauge_clock(v, 60, 1460, float(SH.clock_rate(ts - TRIGC + SH.T_TRIG)), g)
            if ts < TRIGC + SH.T_PREP: SW.pill(v, 'the show keeps playing', 540, 300, YEL, g, size=40)
            else: SW.pill(v, 'every drone slows down along its show path', 540, 300, YEL, fade_in(ts, TRIGC + SH.T_PREP, 0.3), size=34)
    if k == 5:
        a = fade_in(tl, 0.0, 0.3) * (1 - fade_in(tl, L - 0.3, 0.3))
        stop = at_run('crth', [TSTOP])[0][0]
        SW.panel_plan(v, tl, a, MAP, SH.HOME, stop, COLS, DELAY, SH.MIN_DIST)
    if k == 6:
        a = fade_in(tl, 0.2, 0.3)
        tl6 = ts - TSTOP; waiting = int((tl6 < DELAY).sum())
        landed = int((P[:, 2] < 0.3).sum())
        SW.pill(v, f'{waiting} waiting their turn' if waiting else (f'{landed} of 25 landed' if landed else 'all on their way'), 540, 300, SW.AMB if waiting else GRN, a, size=42)
        SW.graph_min(v, 60, 1170, 960, 450, a * fade_in(tl, 1.0, 0.4), ts - TRIGC, GT_N, GD_N, GT_C, GD_C, tmax=34.0)
    if k == 7:
        a = fade_in(tl, 0.6, 0.3); SW.panel_result(v, tl - 0.6, a, len(CLOSE), DMIN_N, DMIN_C, NCLOSE_C)
    if k == 8:
        a = fade_in(tl, 0.3, 0.3)
        kit.credit_card(v, [('Collective Return Home in Skybrush', 46, WH),
                            ('Tamás Nepusz · CollMot Robotics', 34, (200, 210, 230)),
                            ('ArduPilot DevCon 2026 talk + Skybrush docs', 28, (170, 180, 195)),
                            ('Planner here: my own simple version from the docs,', 25, (170, 180, 195)),
                            ('flown in 25 ArduCopter SITL copters', 25, (170, 180, 195)),
                            ('Airframes: ArduMorph quad10', 25, (170, 180, 195))], y=1180, a=a, title='CREDIT', col=YEL)
    img = v.over(img)
    if k == 0:
        caption(img, '25 drones, mid show', t, 0.15, shot_t[1] - 0.05, y=260, size=84, hl={'25': YEL})
    if k == 1: caption(img, 'A Skybrush light show, flown by ArduCopter', t, shot_t[1] + 0.2, shot_t[2] - 0.05, y=260, size=66, hl={'Skybrush': YEL, 'ArduCopter': YEL})
    if k == 2:
        caption(img, 'Wind picks up. Everyone, come home!', t, shot_t[2] + 0.1, shot_t[2] + 2.6, y=250, size=66, hl={'home!': YEL})
        caption(img, 'Plain RTL: each one flies straight home', t, shot_t[2] + 2.8, shot_t[3] - 0.05, y=250, size=62, hl={'straight': RED})
    if k == 4: caption(img, "Skybrush's fix: Collective Return Home", t, shot_t[4] + 0.1, shot_t[4] + 2.6, y=420, size=60, hl={'Collective': GRN, 'Return': GRN, 'Home': GRN})
    if k == 6: caption(img, 'Same button, same wind', t, shot_t[6] + 0.1, shot_t[6] + 2.2, y=420, size=64, hl={'same': YEL, 'Same': YEL})
    if k == 8: caption(img, f'All 25 home. Closest pass {DMIN_C:.1f} m', t, shot_t[8] + 0.1, shot_t[8] + 3.0, y=260, size=70, hl={'25': GRN, f'{DMIN_C:.1f}': GRN})
    look.vignette(img, 0.3)
    return look.grain(img, t, 3.0)

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'check':
        kit.contact(sh, draw, [int(x) for x in sys.argv[2:]] or None); sys.exit()
    if os.environ.get('AUDIO_ONLY') != '1': sh.compose(draw, workers=int(os.environ.get('WORKERS', 4)))

    # ---------------- audio: deep house, A minor, 122 bpm, i-VI-III-VII ----------------
    dur = sh.n / 30
    s = Mu.Song(BPM, 'A', True)
    prog = [0, 5, 2, 6]
    ep = s.part('ep', 4, vol=84, pan=56, rev=55, cho=40); pad = s.part('pad', 89, vol=70, pan=64, rev=80)
    bass = s.part('bass', 38, vol=104, rev=10); arpp = s.part('pluck', 45, vol=62, pan=80, rev=60)
    lead = s.part('lead', 81, vol=58, pan=46, rev=60, cho=30)
    dr = s.drums(Mu.KIT_808, vol=112, rev=18)
    b = [int(round(x / BEAT)) for x in shot_t]; B = [x // 4 for x in b]; bars = B[-1]
    print('shot bars', B)
    HOUSE = {Mu.KICK: 'x...x...x...x...', Mu.CLAP: '....x.......x...', Mu.HHC: 'x.x.x.x.x.x.x.x.', Mu.HHO: '..x...x...x...x.'}
    KICKS = {Mu.KICK: 'x...x...x...x...', Mu.HHO: '..x...x...x...x.'}
    HATS = {Mu.HHC: '..x...x...x...x.'}
    def deg(bb): return prog[bb % 4]
    def stabs(b0, b1, vel=70):             # off-beat EP chord stabs, the deep-house hook
        for bb in range(b0, b1):
            ch = s.voice(deg(bb), center=62, seventh=True)
            for st_ in (0.5, 1.5, 2.75, 3.5): ep.chord(bb * 4 + st_, 0.4, ch, vel=vel)
    def padz(b0, b1, vel=60): Mu.pads(pad, s, b0 * 4, b1 - b0, [deg(x) for x in range(b0, b1)], center=60, vel=vel, seventh=True)
    def bassz(b0, b1, vel=96): Mu.bassline(bass, s, b0 * 4, b1 - b0, [deg(x) for x in range(b0, b1)], rhythm='..x...x...x..xx.', octave=-2, vel=vel)
    def arpz(b0, b1, vel=60): Mu.arp(arpp, s, b0 * 4, b1 - b0, [deg(x) for x in range(b0, b1)], rate=0.25, pattern=(0, 2, 1, 3, 2, 1), octave=1, vel=vel)
    HOOK = [(0, 0.5, 4), (0.75, 0.5, 2), (1.5, 1.0, 0), (3, 0.5, 2), (4, 0.5, 4), (4.75, 0.5, 5), (5.5, 1.5, 4),
            (8, 0.5, 2), (8.75, 0.5, 4), (9.5, 1.0, 2), (11, 0.5, 1), (12, 0.5, 0), (12.75, 0.5, 1), (13.5, 2.0, -1)]
    def hook(b0, b1, vel=80):
        for x in range(b0, b1, 4): Mu.melody(lead, s, x * 4, [n for n in HOOK if x * 4 + n[0] < b1 * 4], octave=1, vel=vel)
    # 0 hook (show, under the ring): pads, stabs, soft kick
    padz(B[0], B[1], 58); stabs(B[0], B[1], 64); dr.pattern(range(B[0], B[1]), 16, KICKS, vel=96)
    # 1 build: the groove arrives
    padz(B[1], B[2], 58); stabs(B[1], B[2], 70); bassz(B[1], B[2], 90); dr.pattern(range(B[1], B[2]), 16, HOUSE, vel=104); s.cue(b[2], 'riser', beats=4, amp=0.12)
    # 2 plain RTL: full groove, arp nervous on top
    dr.pattern([B[2]], 16, {Mu.CRASH: 'x...............'}, vel=92)
    dr.pattern(range(B[2], B[3]), 16, HOUSE, vel=110, humanize=2); bassz(B[2], B[3]); stabs(B[2], B[3], 72); arpz(B[2], B[3], 58)
    # 3 map: filtered break, pads and hats
    padz(B[3], B[4], 66); dr.pattern(range(B[3], B[4]), 16, HATS, vel=70)
    # 4 collective: groove comes back, then drops out bar by bar as the show clock slows
    padz(B[4], B[5], 60); stabs(B[4], B[4] + 2, 72); bassz(B[4], B[4] + 2, 92)
    dr.pattern(range(B[4], B[4] + 1), 16, HOUSE, vel=106); dr.pattern(range(B[4] + 1, B[4] + 2), 16, KICKS, vel=96)
    dr.pattern(range(B[4] + 2, B[5]), 16, {Mu.KICK: 'x.......x.......'}, vel=84)
    # 5 the plan: pads and a slow pluck, riser into the drop
    padz(B[5], B[6], 64); Mu.arp(arpp, s, B[5] * 4, B[6] - B[5], [deg(x) for x in range(B[5], B[6])], rate=0.5, pattern=(0, 1, 2, 1), octave=1, vel=52)
    s.cue(b[6], 'riser', beats=8, amp=0.16)
    # 6 everyone goes home: the drop, hook on top
    dr.pattern([B[6]], 16, {Mu.CRASH: 'x...............'}, vel=100)
    dr.pattern(range(B[6], B[7]), 16, HOUSE, vel=114, humanize=2); bassz(B[6], B[7], 100); stabs(B[6], B[7], 76); padz(B[6], B[7], 54); hook(B[6], B[7], 84)
    # 7 touchdown: groove without the lead
    dr.pattern(range(B[7], B[8]), 16, HOUSE, vel=104); bassz(B[7], B[8], 94); stabs(B[7], B[8], 70); arpz(B[7], B[8], 54)
    # 8 credit: back to the show, pads, stabs, last hook phrase
    padz(B[8], bars + 1, 60); stabs(B[8], bars + 1, 64); dr.pattern(range(B[8], bars + 1), 16, KICKS, vel=92); hook(B[8], bars, 66)
    mus = s.render(dur, sidechain=(b[1], b[3], 0.45))

    # sound: a click on the button press in each run, a soft ping when each plain-RTL close call shows up, nothing else
    def at(k, run_t):
        sh_ = sh.shots[k]; j = int(np.argmin(np.abs(sh_.ts - run_t))); return shot_t[k] + j / 30
    fx = C.blip(dur, [at(2, TRIG), at(4, TRIGC)], f=1180, amp=0.14)
    fx += C.blip(dur, [at(2, cc[4]) for cc in CLOSE if T2[0] <= cc[4] <= T2[1]], f=520, amp=0.07)
    mix = mus * 0.95 + np.c_[fx, fx]
    out = sim.W / 'out'; out.mkdir(exist_ok=True)
    sh.finish(mix, out / f'{NAME}.mp4'); print('done', out / f'{NAME}.mp4')
