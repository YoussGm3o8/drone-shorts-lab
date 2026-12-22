"""Round 9, short 9: an ROV that holds 15 m above a seabed it can only feel with one downward sonar beam.
Real run: ArduSub 4.7.3 SITL 'vectored' (flights/fly_sub.py) in SURFTRAK mode (21), driving south at about 0.8 m/s
over the synthetic sea floor from ArduPilot's own test script (sub_test_synthetic_seafloor.lua, bundle 2): flat at
50 m, a 10 m ridge, flat again, then a slope down to 60 m, with 0.1 m sonar noise and bad echoes about 5 m too long
that the script marks with signal quality 50. ArduSub ignores readings below RNGFND_SQ_MIN (default 90).
From the log: position, attitude, thruster outputs (RCOU C1..C6), and the script's RNFN rows (sub_z, bottom_z,
true_range, range, quality). The sea floor drawn here is the logged bottom depth along the track, extruded sideways
the way the script builds it. Toy-world look: three.js in headless Chromium (round9/wii)."""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'lib9')); sys.path.insert(0, os.path.join(HERE, '..', 'flights'))
import r9, numpy as np, kit, look, music as Mu
import s9, vehicles as V, toys, wii, wiiui as U
from s9 import W, H, Shot, Vec, fade_in
from scipy.spatial.transform import Rotation as Rot

NAME = 'r9_09_sub'
RUN = s9.Run('sub', extra=('RNFN',))
T_ST = RUN.t('rangefinder target is 15'); T_DIS = RUN.t('Disarming motors')
BPM = 100; BEAT = 60 / BPM
D = RUN.L['RNFN']; RT = np.asarray(D['TimeUS'], float) / 1e6 if 'TimeUS' in D else np.asarray(D['t'], float)
R_TRUE = np.asarray(D['true_range'], float); R_MEAS = np.asarray(D['range'], float); R_Q = np.asarray(D['quality'], float)
R_BOT = np.asarray(D['bottom_z'], float)
BADT = RT[(np.abs(R_MEAS - R_TRUE) > 1.0) & (RT > T_ST)]          # bad echoes while it was holding range
print('T_ST', round(T_ST, 2), 'T_DIS', round(T_DIS, 2), 'bad echoes', len(BADT), 'q', sorted(set(R_Q[np.abs(R_MEAS - R_TRUE) > 1.0].tolist())))
def at(arr, ts): return np.interp(np.atleast_1d(ts), RT, arr)
def bp(ts): return RUN.pos(np.atleast_1d(ts)).copy()
def ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
HOLD = (RT > T_ST + 3) & (RT < T_DIS - 1)
ERR = float(np.max(np.abs(R_TRUE[HOLD] - 15.0))); print('max range error while holding', round(ERR, 2))

# ---------------- the sea floor: logged bottom depth vs distance along the track, extruded across it ----------------
P0 = bp([T_ST])[0]; P1 = bp([T_DIS])[0]; UDIR = (P1 - P0)[:2] / np.linalg.norm((P1 - P0)[:2])
dd = (np.c_[RUN.pos(RT)[:, :2]] - P0[:2]) @ UDIR
o = np.argsort(dd); DS, BZ = dd[o], R_BOT[o]
DG = np.arange(-60, 160, 0.5); BG = np.interp(DG, DS, BZ)
BG = np.convolve(np.pad(BG, 4, mode='edge'), np.ones(9) / 9, 'valid')        # the logged depth, 2 m smoothing
def floor_z(x, y):
    d = (np.stack([x - P0[0], y - P0[1]], -1)) @ UDIR
    return -np.interp(d, DG, BG)
NX, NY, DX = 150, 260, 1.0; X0, Y0 = P0[0] - 75, P0[1] - 200
gx, gy = np.meshgrid(X0 + np.arange(NX) * DX, Y0 + np.arange(NY) * DX)
rng = np.random.default_rng(9)
bump = sum(0.10 * np.sin(gx * f1 + gy * f2 + ph) for f1, f2, ph in rng.uniform(-0.6, 0.6, (6, 3)))
GZ = floor_z(gx, gy) + bump
SEA = (0.10, 0.42, 0.62)
look.STYLES['sea9'] = dict(look.STYLES['day']); look.STYLES['sea9'].update(sun_e=70, sun_a=200)
sh = wii.WiiShort(NAME, 'sea9', hfov=0.86)
sh.world = wii.world('sea9', ground=None, sky_top=[0.05, 0.22, 0.42], sky_hor=[0.12, 0.52, 0.70], sky_low=[0.04, 0.20, 0.34],
                     fog_col=[0.10, 0.44, 0.62], fog_near=8, fog_far=75, far=900, hemi_sky=[0.70, 0.90, 1.0], hemi_gnd=[0.30, 0.42, 0.45],
                     hemi=1.7, sun_i=1.6, sun_col=[0.85, 0.97, 1.0],
                     seabed=dict(nx=NX, ny=NY, dx=DX, dy=DX, x0=float(X0), y0=float(Y0), z=[round(float(z), 3) for z in GZ.ravel()],
                                 col_a=[0.96, 0.86, 0.62], col_b=[0.70, 0.80, 0.55]))

# ---------------- shots ----------------
OUT1 = float(BADT[np.argmax([abs(at(R_MEAS, t)[0] - at(R_TRUE, t)[0]) for t in BADT])]) if len(BADT) else 108.7
def body_cam(c_b, t_b, sm=9, ysm=31):
    """camera and target in the ROV's level heading frame. c_b, t_b: fixed offsets, or functions of shot progress 0..1."""
    def f(ts):
        p = bp(ts); yaw = np.unwrap(RUN.rot(ts).as_euler('ZYX')[:, 0])
        yaw = kit.smooth(np.c_[yaw, yaw, yaw], ysm)[:, 0]; R = Rot.from_euler('z', yaw[:, None]); n = len(ts); s_ = np.linspace(0, 1, n)
        cb = c_b(s_) if callable(c_b) else np.tile(c_b, (n, 1)); tb = t_b(s_) if callable(t_b) else np.tile(t_b, (n, 1))
        return kit.smooth(p + R.apply(cb), sm), kit.smooth(p + R.apply(tb), 3)
    return f
def lerp3(a, b, e0=0.0, e1=1.0):
    a = np.asarray(a, float); b = np.asarray(b, float)
    return lambda s_: a + (b - a) * ease((s_ - e0) / (e1 - e0))[:, None]
# 0 hook: the biggest bad echo, slow motion, front three quarter, close
sh.add(Shot(s9.seg(OUT1 - 0.9, OUT1 + 0.55, 8, BEAT), body_cam([0.85, -0.75, 0.12], [0.0, 0.0, -0.10], sm=5)))
# 1 the job: from the side and above, the beam reaching down to the floor
sh.add(Shot(s9.seg(T_ST - 0.2, 94.0, 10, BEAT), body_cam(lerp3([0.9, -1.7, 0.15], [0.0, -21.0, -7.5], 0.08, 0.75), lerp3([0.0, 0.0, -0.05], [0.0, 0.0, -7.5], 0.08, 0.75), sm=9)))
# 2 the ridge: further out to the side, a little below, so the rising floor shows
sh.add(Shot(s9.seg(94.0, 128.0, 14, BEAT), body_cam([-1.0, -5.2, 0.35], [1.2, 0.0, 0.0], sm=15)))
# 3 bad echoes and the way down off the ridge: behind and above
sh.add(Shot(s9.seg(128.0, 152.0, 10, BEAT), body_cam([-2.7, 1.4, 0.45], [1.5, 0.0, 0.05], sm=9)))
# 4 the slope to 60 m: high side view
sh.add(Shot(s9.seg(152.0, 184.0, 12, BEAT), body_cam([0.4, 4.4, 0.35], [0.0, 0.0, 0.0], sm=15)))
# 5 the vertical thrusters at real speed, close
sh.add(Shot(s9.seg(186.0, 190.8, 8, BEAT), body_cam([0.10, -0.62, 0.30], [0.0, -0.10, 0.02], sm=5)))
# 6 the end: orbit as it stops
sh.add(Shot(s9.seg(205.0, T_DIS - 0.3, 16, BEAT), s9.orbit(lambda ts: kit.smooth(bp(ts), 21), 1.35, 0.35, 200, 300, tz=0.0)))
TL = s9.Timeline(sh); print('starts', [round(x, 2) for x in TL.st], 'secs', round(sh.n / 30, 1))
SPDX = [s.segs[0][2] for s in sh.shots]

# ---------------- models and poses ----------------
SUB = toys.sub_wii(); RK, KP = toys.reef_wii()
ts = sh.all_ts(); n = len(ts)
SPD = np.concatenate([np.gradient(s.ts) * 30 for s in sh.shots])
P = bp(ts); Rb = RUN.rot(ts)
MOT = {k: RUN.servo(ts, k) for k in range(1, 7)}
ang, hide = {}, {}
for k in range(1, 7):
    u = np.clip((MOT[k] - 1500) / 400, -1, 1); on = np.abs(u) > 0.03
    rps = np.where(on, np.sign(u) * (8 + 32 * np.abs(u)), 0.0)                 # turns per second, signed
    true = np.abs(rps) * 2 * math.pi * SPD / 30; d_, ratio = V.apparent(true, SPD)
    ang[f't{k}'] = np.cumsum(np.sign(rps) * d_) + k * 0.7
    hide[f'b{k}'] = ~on | (ratio < 3.0) | (SPD < 0.6)
ents = SUB.entries('rov', P, Rb, ang=ang, hide=hide)
models = SUB.models('rov')
# rocks and kelp along the route, on the floor
rocks, kelps = [], []
for j in range(70):
    d = rng.uniform(-20, 135); s_ = rng.uniform(-24, 24); xy = P0[:2] + UDIR * d + np.array([-UDIR[1], UDIR[0]]) * s_
    if abs(s_) < 2.5: continue
    (rocks if j % 2 else kelps).append((xy, rng.uniform(0, 6.28), rng.uniform(0.5, 1.4)))
q1 = lambda yaw: np.array([math.cos(yaw / 2), 0, 0, math.sin(yaw / 2)])
for j, (xy, yaw, sc) in enumerate(rocks):
    z = float(floor_z(np.array([xy[0]]), np.array([xy[1]]))[0]) - 0.15
    models += RK.models(f'rock{j}'); ents[f'rock{j}__base'] = (np.tile([xy[0], xy[1], z], (n, 1)), np.tile(q1(yaw), (n, 1)))
for j, (xy, yaw, sc) in enumerate(kelps):
    z = float(floor_z(np.array([xy[0]]), np.array([xy[1]]))[0]) - 0.05
    models += KP.models(f'kelp{j}'); ents[f'kelp{j}__base'] = (np.tile([xy[0], xy[1], z], (n, 1)), np.tile(q1(yaw), (n, 1)))
# marine snow: little specks fixed in the water, kept in a box that travels with the ROV
SN = rng.uniform(-1, 1, (500, 3)) * [7, 7, 5]; DRIFT = rng.normal(0, 0.03, (500, 3)) + [0, 0, -0.02]
def snow(i):
    c = P[i]; p = SN + DRIFT * ts[i]
    rel = (p - c + [7, 7, 5]) % [14, 14, 10] - [7, 7, 5]
    return c + rel
sh.parts = [dict(name='snow', pos=np.stack([snow(i) for i in range(n)]), size=0.05, color=[0.85, 0.95, 1.0], opacity=0.55)]
sh.blobs = []
sh.render(models, ents)

# ---------------- graphics ----------------
CUR = {'k': 0}
def BADWIN(ts_): return max(0.12, min(0.35, 0.30 * SPDX[CUR['k']]))   # a bad echo flashes briefly
def sonar_w(ts_): return bp([ts_])[0] + RUN.rot([ts_]).apply(toys.SUB_SONAR)[0]
def beam(v, i, ts_, a, label=True, up=120):
    """the sonar beam: blue to the floor; a bad echo shows red, running on to where it claims the floor is."""
    if a <= 0: return
    s = sonar_w(ts_); tr = float(at(R_TRUE, ts_)[0]); m = float(at(R_MEAS, ts_)[0])
    BI = np.where(np.abs(R_MEAS - R_TRUE) > 1.0)[0]; j = BI[np.argmin(np.abs(RT[BI] - ts_))] if len(BI) else 0
    near = abs(RT[j] - ts_) if len(BI) else 9
    if near < BADWIN(ts_): m = float(R_MEAS[j])
    bad = near < BADWIN(ts_)
    pts = [s + [0, 0, -tr * f] for f in np.linspace(0, 1, 24)]
    s9.line3(v, sh, i, pts, (120, 220, 255), 7, 0.75 * a)
    if bad:
        pts2 = [s + [0, 0, -tr - (m - tr) * f] for f in np.linspace(0, 1, 12)]
        s9.line3(v, sh, i, pts, U.RED, 9, 0.9 * a); s9.line3(v, sh, i, pts2, U.RED, 9, 0.9 * a)
    hit = s + [0, 0, -tr]
    u, ok = s9.proj(sh, i, [hit])
    if ok[0] and 0 < u[0][1] < H:
        ph = (ts_ * 3.0) % 1.0
        v.circle(u[0][:2], 14 + 40 * ph, (120, 220, 255), a * 0.8 * (1 - ph))
    if label:
        if bad: s9.tag3(v, sh, i, s + [0, 0, -min(3.0, tr * 0.25)], f'{m:.1f} m?  quality 50', U.RED, a, up=up, size=32)
def gauges(v, ts_, a, y=440):
    dep = -float(bp([ts_])[0][2]); m = float(at(R_MEAS, ts_)[0]); tr = float(at(R_TRUE, ts_)[0])
    bad = bool(len(BADT)) and np.min(np.abs(BADT - ts_)) < BADWIN(ts_)
    if bad: m = float(R_MEAS[np.argmin(np.abs(np.where(np.abs(R_MEAS - R_TRUE) > 1.0, RT, -99) - ts_))])
    U.gauge(v, 205, y, 110, dep, 0, 60, 'DEPTH', f'{dep:.0f} m', U.BLUE, a)
    U.gauge(v, W - 205, y, 110, m, 0, 30, 'SONAR', f'{m:.1f} m', U.RED if bad else U.GRN, a)
def profile(v, ts_, a, y=600, h=150, x=120, w=840, count=False):
    """side view of the whole run: the floor, the path, where it is now."""
    if a <= 0: return
    U.panel(v, x - 24, y - 24, w + 48, h + 48, r=30, a=a)
    d0, d1 = -4, 106; z0, z1 = -62, -28
    def Pp(d, z): return (x + (d - d0) / (d1 - d0) * w, y + (z1 - z) / (z1 - z0) * h)
    c = v.c; dg = np.linspace(d0, d1, 120); fz = -np.interp(dg, DG, BG)
    c.move_to(*Pp(dg[0], z0)); [c.line_to(*Pp(d_, z_)) for d_, z_ in zip(dg, fz)]; c.line_to(*Pp(dg[-1], z0)); c.close_path()
    c.set_source_rgba(0.93, 0.80, 0.52, a); c.fill()
    tt = np.linspace(T_ST, ts_, 80); pp = bp(tt); dd_ = (pp[:, :2] - P0[:2]) @ UDIR
    if len(tt) > 1:
        c.move_to(*Pp(dd_[0], pp[0, 2])); [c.line_to(*Pp(d_, z_)) for d_, z_ in zip(dd_, pp[:, 2])]
        c.set_source_rgba(*[x_ / 255 for x_ in U.BLUE], a); c.set_line_width(5); c.stroke()
    pn = bp([ts_])[0]; dn = float((pn[:2] - P0[:2]) @ UDIR); fn = -float(np.interp(dn, DG, BG))
    a1, b1 = Pp(dn, pn[2]), Pp(dn, fn)
    c.move_to(*a1); c.line_to(*b1); c.set_source_rgba(0.35, 0.75, 0.95, 0.9 * a); c.set_line_width(4); c.set_dash([8, 6]); c.stroke(); c.set_dash([])
    if count: U.text(v, f'bad echoes ignored: {bad_count(ts_)}', x + w, y - 12, 30, U.RED, a, anchor='rt')
    c.new_sub_path(); c.arc(*a1, 11, 0, 2 * math.pi); c.set_source_rgba(1, 0.82, 0.15, a); c.fill_preserve(); c.set_source_rgba(0.2, 0.22, 0.27, a); c.set_line_width(3); c.stroke()
def spx(v, k, a, y=650):
    s = SPDX[k]; txt = 'slow motion' if s < 0.6 else ('real speed' if s < 1.5 else f'{s:.0f}x speed')
    U.pill(v, txt, W / 2, y, U.SUB, a * 0.9, size=30)
def bad_count(ts_): return int(np.sum(BADT <= ts_))

def draw(i, sh):
    k, ts_, t, tl, L = TL.frame(i); CUR['k'] = k
    img = sh.base(i); v = Vec(); st = TL.st
    a = fade_in(tl, 0.2, 0.3) * (1 - fade_in(tl, L - 0.3, 0.3))
    if k == 0:
        a0 = fade_in(tl, 0.3, 0.2) * (1 - fade_in(tl, L - 0.3, 0.3))
        U.title(v, 'BLIND AT 35 M', None, a0, col=U.SKY, size=104)
        U.pill(v, 'it feels the sea floor with one sonar beam', W / 2, 525, U.BLUE, fade_in(tl, 0.7, 0.2) * (1 - fade_in(tl, L - 0.3, 0.3)), size=36)
        beam(v, i, ts_, fade_in(tl, 0.5, 0.3) * (1 - fade_in(tl, L - 0.3, 0.3)), up=40)
        U.caption(v, 'Then an echo lies', t, TL.at(0, OUT1 - 0.25), st[1] - 0.1, hl={'lies': U.RED})
    if k == 1:
        gauges(v, ts_, a); spx(v, 1, a)
        beam(v, i, ts_, a, label=False)
        s9.tag3(v, sh, i, sonar_w(ts_) + [0, 0, -7.5], f'{float(at(R_MEAS, ts_)[0]):.1f} m', U.GRN, a * fade_in(tl, 3.2, 0.4), up=70, size=40)
        U.badge(v, 'SURFTRAK', W / 2, U.TOP_Y - 90, U.GRN, a)
        U.caption(v, 'ArduSub SURFTRAK: stay 15 m above the bottom', t, st[1] + 0.2, st[1] + 3.2, size=52, hl={'15': U.GRN, 'm': U.GRN})
        U.caption(v, 'It can\'t see that far. One sonar beam, pointing down', t, st[1] + 3.4, st[2] - 0.1, size=52, hl={'sonar': U.BLUE})
    if k == 2:
        gauges(v, ts_, a); profile(v, ts_, a, y=620); beam(v, i, ts_, a)
        U.caption(v, 'A 10 m ridge comes up under it', t, st[2] + 0.3, st[2] + 4.0, hl={'10': U.ORA, 'ridge': U.ORA})
        U.caption(v, 'So it climbs 10 m, keeping the same 15', t, st[2] + 4.2, st[3] - 0.1, hl={'climbs': U.GRN, '15': U.GRN})
    if k == 3:
        gauges(v, ts_, a); profile(v, ts_, a, y=620, count=True); beam(v, i, ts_, a, up=40)
        U.caption(v, 'Some echoes come back about 5 m too long', t, st[3] + 0.3, st[3] + 3.0, size=52, hl={'5': U.RED, 'too': U.RED, 'long': U.RED})
        U.caption(v, 'Marked low quality, so it ignores them', t, st[3] + 3.2, st[4] - 0.1, size=52, hl={'ignores': U.GRN})
    if k == 4:
        gauges(v, ts_, a); profile(v, ts_, a, y=620); beam(v, i, ts_, a); spx(v, 4, a, y=900)
        U.caption(v, 'The floor slopes down to 60 m', t, st[4] + 0.3, st[4] + 3.4, hl={'60': U.BLUE})
        U.caption(v, 'It sinks with it, never more than ' + f'{ERR:.1f}' + ' m off', t, st[4] + 3.6, st[5] - 0.1, size=52, hl={f'{ERR:.1f}': U.GRN})
    if k == 5:
        spx(v, 5, a, y=500)
        for kk, nm in ((5, 'UP/DOWN'),):
            hub = bp([ts_])[0] + RUN.rot([ts_]).apply(toys.SUB_THR[kk][0])[0]
            s9.tag3(v, sh, i, hub, nm, U.ORA, a, up=170, size=32)
        U.caption(v, 'Two thrusters do all the up and down', t, st[5] + 0.3, st[6] - 0.1, hl={'up': U.ORA, 'down': U.ORA})
    if k == 6:
        ac = fade_in(tl, 0.3, 0.3) * (1 - fade_in(tl, 5.2, 0.3))
        U.code_card(v, ['rangefinder_state.alt_healthy =', '    status == Good &&', '    signal_quality_pct >=', '        g.rangefinder_signal_min;   // 90'],
                    x=60, y=330, a=ac, size=28, hl={2: U.ORA, 3: U.ORA}, title='ArduSub sensors.cpp (shortened)')
        U.caption(v, 'One parameter decides which echoes to trust: RNGFND_SQ_MIN', t, st[6] + 0.5, st[6] + 5.2, size=50, hl={'RNGFND_SQ_MIN': U.ORA})
        U.credit(v, [('ArduSub: Rustom Jehangir, 2015', 28, U.INK), ('SURFTRAK mode: Clyde McQueen, 2024', 28, U.INK),
                     ('Sea floor test script: Peter Mullen, 2024', 28, U.INK)], fade_in(tl, 5.4, 0.4), y=330)
        U.endcard(v, fade_in(tl, 5.8, 0.4), l2='Real ArduSub SITL run. Drawn with three.js.')
    v.over(img); return img

if os.environ.get('CONTACT'):
    fr = [int(x) for x in os.environ['CONTACT'].split(',')]
    kit.contact(sh, draw, frames=fr, path=f'/tmp/{NAME}.jpg', cols=4, wd=270); U.report(NAME); sys.exit()
sh.compose(draw); U.report(NAME)

# ---------------- music: a slow underwater groove in D minor, 100 bpm (original) ----------------
# vibes and a warm pad, a round bass, brushes. A held breath on the hook, the groove settles in for the ridge,
# a darker turn for the bad echoes, a lift on the long slope, a soft ending.
def score(dur):
    s = Mu.Song(BPM, 'D', True)
    pad = s.part('pad', 89, vol=84, pan=50, rev=90); vib = s.part('vibes', 11, vol=88, pan=74, rev=75)
    mar = s.part('marimba', 12, vol=80, pan=40, rev=50); fl = s.part('flute', 73, vol=78, pan=60, rev=80)
    bs = s.part('bass', 32, vol=98, pan=64, rev=25); dr = s.drums(Mu.KIT_BRUSH, vol=86, rev=40)
    Bb = [int(round(x / BEAT)) for x in TL.st] + [int(round(dur / BEAT))]
    prog = [(38, [62, 65, 69, 72]), (34, [58, 62, 65, 69]), (36, [60, 64, 67, 70]), (33, [57, 61, 64, 67])]
    def ch(b): return prog[(b // 4) % 4]
    def warm(b0, b1, vel=66):
        for b in range(b0, b1, 4): r, c = ch(b); pad.chord(b, min(4, b1 - b) - 0.1, c, vel); bs.n(b, min(4, b1 - b) - 0.3, r, vel + 12)
    def groove(b0, b1, vel=80):
        for b in range(b0, b1):
            r, c = ch(b); bs.n(b, 0.7, r, vel); bs.n(b + 0.75, 0.2, r + 7, vel - 20)
            dr.n(b, 0.1, Mu.KICK if b % 2 == 0 else Mu.SNARE, vel - 6); dr.n(b + 0.5, 0.1, Mu.HHC, vel - 30); dr.n(b + 0.75, 0.1, Mu.HHC, vel - 40)
            if b % 4 == 0: pad.chord(b, 3.8, c, vel - 22)
            vib.n(b + 0.5, 0.4, c[(b % 3) + 1] + 12, vel - 18)
    THEME = [(0, 74, 1), (1, 77, 1), (2, 76, 0.5), (2.5, 74, 0.5), (3, 72, 1), (4, 69, 2), (6, 72, 1), (7, 74, 1)]
    def theme(part, b0, vel=82, o=0):
        for x, p_, d in THEME: part.n(b0 + x, d * 0.9, p_ + o, vel)
    # 0 hook: held pad, a ping on each beat, a low hit on the lie
    pad.chord(Bb[0], Bb[1] - Bb[0] - 0.5, [50, 62, 65, 69], 60)
    for b in range(Bb[0], Bb[1]): vib.n(b, 0.8, 86, 60)
    bl = int(round(TL.at(0, OUT1) / BEAT)); bs.n(bl, 2, 26, 110); mar.chord(bl, 1, [61, 68], 88)
    # 1 the job: warm, theme on vibes
    warm(Bb[1], Bb[2], 64); theme(vib, Bb[1] + 2, 78)
    # 2 the ridge: the groove comes in
    groove(Bb[2], Bb[3], 84); theme(fl, Bb[2] + 4, 80)
    # 3 bad echoes: darker, marimba stabs on each one
    warm(Bb[3], Bb[4], 62)
    for b in range(Bb[3], Bb[4]): dr.n(b + 0.5, 0.1, Mu.HHC, 50)
    for tb in BADT:
        if 128.0 <= tb <= 152.0: bb = TL.at(3, tb) / BEAT; mar.chord(float(bb), 0.5, [61, 67], 84)
    # 4 the slope: groove again, theme up an octave
    groove(Bb[4], Bb[5], 86); theme(vib, Bb[4] + 2, 86, 12)
    # 5 thrusters: pulse
    for b in range(Bb[5], Bb[6]): bs.n(b, 0.4, 38, 84); dr.n(b, 0.1, Mu.KICK, 72); mar.n(b + 0.5, 0.3, 74, 70)
    pad.chord(Bb[5], Bb[6] - Bb[5] - 0.2, [62, 65, 69, 74], 60)
    # 6 end: theme on flute, out on D minor add 9
    groove(Bb[6], Bb[7] - 6, 74); theme(fl, Bb[6] + 2, 84)
    end = Bb[7] - 5
    pad.chord(end, 4.5, [50, 62, 64, 65, 69], 80); vib.chord(end, 3, [74, 76, 81], 78); bs.n(end, 4, 38, 96); dr.n(end, 1, Mu.RIDE, 70)
    return s.render(dur)

dur = sh.n / 30; mus = score(dur)
# sound: a soft sonar ping each second of screen time when the beam is on screen, a low thump on a bad echo,
# thruster hum when the camera is close
N = int(dur * Mu.SR); fx = np.zeros(N); tt_ = np.arange(int(0.6 * Mu.SR)) / Mu.SR
ping = np.sin(2 * math.pi * 1760 * tt_) * np.exp(-tt_ * 9) * 0.10 + np.sin(2 * math.pi * 2640 * tt_) * np.exp(-tt_ * 14) * 0.03
thud = np.sin(2 * math.pi * 90 * tt_ * (1 - 0.3 * tt_)) * np.exp(-tt_ * 7) * 0.22
for kk in (1, 2, 3, 4):
    for x in np.arange(TL.st[kk] + 0.4, TL.st[kk + 1] - 0.4, 1.2):
        j = int(x * Mu.SR); fx[j:j + len(ping)] += ping[:max(0, min(len(ping), N - j))]
for tb in BADT:
    for kk in (0, 3):
        lo_, hi_ = sh.shots[kk].segs[0][0], sh.shots[kk].segs[0][1]
        if lo_ <= tb <= hi_:
            j = int(TL.at(kk, tb) * Mu.SR); fx[j:j + len(thud)] += thud[:max(0, min(len(thud), N - j))]
cam, _ = sh.all_cam(); near = np.linalg.norm(cam - P, axis=1)
thr = np.mean([np.abs(MOT[k] - 1500) / 400 for k in MOT], axis=0)
lvl = np.clip(1.2 / np.maximum(near, 0.6), 0, 1) * np.clip(thr * 3.0, 0, 1)
f = s9.per_sample(dur, 90 + 260 * thr); lv = s9.per_sample(dur, lvl)
hum = s9.tone_layer(len(f), f, lv, harm=3, seed=9, hiss=0.3, band=(300, 1500)) * 0.03
s9.finish(sh, mus, fx[:len(hum)] + hum[:N])
