"""Round 9, short 10: a glider lifted to 18 km by a weather balloon, cut loose, tumbling, pulled level by ArduPlane's
glider pullup (PUP_*), then circling down and landing at home on its own.
Real run: ArduPlane 4.7.3 SITL 'glider' (SIM_Glider.cpp, the autotest's glider.parm), flights/fly_balloon.py 18000.
NAV_ALTITUDE_WAIT at 18000 m AMSL, lift release on SERVO10, then LOITER_TO_ALT 1500 m, a waypoint and LAND.
Glider position and attitude, altitudes, speeds, the pullup stages and their times are all from the log.
The balloon is drawn 50 m above the glider's tail (SIM_Glider's tether length and attachment); after the cut it is
drawn rising on (the sim stops tracking it). Field elevation 584 m, so heights on screen are above sea level.
Toy-world look: three.js in headless Chromium (round9/wii)."""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'lib9')); sys.path.insert(0, os.path.join(HERE, '..', 'flights'))
import r9, numpy as np, kit, look, music as Mu
import s9, vehicles as V, toys, wii, wiiui as U
from rig import Rig, box
from s9 import W, H, Shot, Vec, fade_in
from scipy.spatial.transform import Rotation as Rot

NAME = 'r9_01_balloon'
RUN = s9.Run('balloon_18000', extra=('CTUN', 'RCOU', 'MODE', 'ARSP', 'TECS'))
FIELD = 584.0                                          # home elevation (m AMSL)
T_ARM = RUN.t('Throttle armed'); T_TOP = RUN.t('Reached altitude'); T_PRE = RUN.t('pre-release')
T_REL = RUN.t('released at'); T_LVL = RUN.t('Pullup level r='); T_LOIT = RUN.t('Loiter to alt complete')
T_FLARE = RUN.t('Flare'); T_HIT = RUN.t('SIM Hit ground'); T_DIS = RUN.t('Throttle disarmed')
T_BAD = [t for t, s in RUN.texts if 'roll bad' in s]
TETHER = 50.0; BLN_UP = 5.5                            # SIM_Glider tether length, SIM_GLD_BLN_RATE
BPM = 104; BEAT = 60 / BPM
def ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)

def bp(ts):
    """glider c.g. for drawing: hanging nose down on the ground the sim keeps its c.g. at ground level, so lift it
    until it is clear; once flying, lift by the skid depth."""
    ts = np.atleast_1d(ts); p = RUN.pos(ts).copy()
    hang = ts < T_REL; p[:, 2] += np.where(hang, 0.80 * np.clip(1 - p[:, 2] / 6, 0, 1), 0.15)
    return p
def alt(ts): return RUN.pos(np.atleast_1d(ts))[:, 2]
def amsl(ts): return alt(ts) + FIELD
_tv = np.arange(T_ARM, T_DIS, 0.25); _vv = RUN.vel(_tv)
_vz = kit.smooth(np.c_[_vv[:, 2], _vv[:, 2], _vv[:, 2]], 9)[:, 0]
_gs = kit.smooth(np.c_[np.hypot(_vv[:, 0], _vv[:, 1])] * np.ones((1, 3)), 9)[:, 0]
def vz(ts): return np.interp(np.atleast_1d(ts), _tv, _vz)
def gspd(ts): return np.interp(np.atleast_1d(ts), _tv, _gs) * 3.6          # km/h over the ground
WIND = RUN.vel(np.arange(T_ARM + 60, T_TOP - 30, 5.0))[:, :2].mean(0)     # drift under the balloon = the sim's wind
def roll(ts): return RUN.s('ATT', 'Roll', np.atleast_1d(ts))
def pitch(ts): return RUN.s('ATT', 'Pitch', np.atleast_1d(ts))

# pullup stages from the log texts (pullup.cpp): start -> WAIT_AIRSPEED -> WAIT_PITCH -> WAIT_LEVEL; a roll past
# ROLL_LIMIT_DEG (30) sends it to PUSH_NOSE_DOWN until the roll is back inside 30 degrees, then WAIT_LEVEL again.
_ta = np.arange(T_TOP, T_LVL + 0.5, 0.02); _ra = np.abs(roll(_ta))
STAGES = [(T_TOP, 0), (RUN.t('Pullup airspeed'), 1), (RUN.t('Pullup pitch'), 2)]
for tb in T_BAD:
    STAGES.append((tb, 3)); k = np.argmax((_ta > tb) & (_ra < 30.0)); STAGES.append((float(_ta[k]), 2))
STAGES.append((T_LVL, 4)); STAGES.sort()
STAGE_NAMES = ['WAIT_AIRSPEED', 'WAIT_PITCH', 'WAIT_LEVEL', 'PUSH_NOSE_DOWN', 'done: carry on the mission']
def stage_at(t):
    s = -1
    for tt, k in STAGES:
        if tt <= t: s = k
    return s
print('stages', [(round(a, 2), STAGE_NAMES[b]) for a, b in STAGES])

# ---------------- shots ----------------
look.STYLES['sky10'] = dict(look.STYLES['day']); look.STYLES['sky10'].update(sun_e=38, sun_a=200)
sh = wii.WiiShort(NAME, 'sky10', hfov=0.84)
def psm(ts, sm=9): return kit.smooth(bp(ts), sm)
def orbit_cam(r, h, a0, a1, tz=0.0, sm=9, csm=15):
    def f(ts):
        n = len(ts); p = psm(ts, sm); a = np.radians(a0 + (a1 - a0) * ease(np.linspace(0, 1, n)))
        cam = kit.smooth(p + np.c_[r * np.cos(a), r * np.sin(a), np.full(n, h)], csm)
        return cam, p + [0, 0, tz]
    return f
def vel_yaw(ts, sm=31):
    v = RUN.vel(ts, 0.5); y = np.unwrap(np.arctan2(v[:, 1], v[:, 0])); return kit.smooth(np.c_[y, y, y], sm)[:, 0]
def chase_cam(c_b, t_b, sm=7, ysm=31):
    def f(ts):
        p = bp(ts); R = Rot.from_euler('z', vel_yaw(ts, ysm)[:, None]); n = len(ts)
        return kit.smooth(p + R.apply(np.tile(c_b, (n, 1))), sm), kit.smooth(p + R.apply(np.tile(t_b, (n, 1))), 3)
    return f
def rise_cam(xy, tz, sm=21):
    def f(ts):
        p = psm(ts, sm); n = len(ts); return np.c_[np.tile(xy, (n, 1)), np.maximum(1.7, 0.55 * p[:, 2])], p + [0, 0, tz]
    return f
def fixed_cam(c, tz, sm=21):
    def f(ts):
        p = psm(ts, sm); n = len(ts); return np.tile(c, (n, 1)), p + [0, 0, tz]
    return f

# 0 hook: the cut and the tumble, slow motion, orbiting at its height
sh.add(Shot(s9.seg(T_REL - 0.4, T_LVL + 0.3, 8, BEAT), orbit_cam(6.5, 1.0, 20, 80, tz=0.0, sm=7, csm=9)))
# 1 launch: from the field, the balloon pulls it up by the tail
sh.add(Shot(s9.seg(T_ARM - 1.5, T_ARM + 36.0, 8, BEAT), rise_cam([36.0, -28.0], 25.0)))
# 2 the climb, 53 minutes: alongside and a little above, the ground falling away
sh.add(Shot(s9.seg(T_ARM + 36.0, T_TOP - 14.0, 10, BEAT), orbit_cam(9.0, 2.6, -40, 110, tz=-1.6, sm=5, csm=5)))
# 3 at the top: wide enough for balloon, line and glider; ends on the cut
sh.add(Shot(s9.seg(T_TOP - 14.0, T_PRE - 0.05, 8, BEAT), orbit_cam(48.0, 6.0, 200, 228, tz=25.0, sm=15, csm=15)))
# 4 the pullup, slow motion
sh.add(Shot(s9.seg(T_PRE - 0.05, T_LVL + 1.2, 12, BEAT), orbit_cam(5.8, 0.9, 110, 200, tz=0.0, sm=5, csm=7)))
# 5 the dive: chase as it picks up speed
T_VMAX = 3345.5
sh.add(Shot(s9.seg(T_LVL + 1.2, T_VMAX + 4.0, 8, BEAT), chase_cam([-5.0, 2.2, 1.3], [3.0, 0.0, -0.6], sm=5, ysm=21)))
# 6 circling down for 15 minutes: from outside the spiral, rising with it, looking at the glider
def spiral_cam(ts):
    c = kit.smooth(kit.smooth(bp(ts), 121), 61); n = len(ts); a = np.radians(np.linspace(200, 260, n))
    cam = c + np.c_[1000 * np.cos(a), 1000 * np.sin(a), np.full(n, 480.0)]
    return kit.smooth(cam, 31), c - [0, 0, 60.0]
sh.add(Shot(s9.seg(T_VMAX + 4.0, T_LOIT, 10, BEAT), spiral_cam))
# 7 landing: low chase, slowing down for the flare and touchdown
sh.add(Shot(s9.segs([(T_FLARE - 26.0, T_FLARE - 2.0), (T_FLARE - 2.0, T_HIT + 1.2)], 10, BEAT), chase_cam([-3.2, -6.5, 0.9], [0.8, 0.0, 0.2], sm=5, ysm=41)))
# 8 end: stopped on the grass
sh.add(Shot(s9.seg(T_HIT + 1.2, T_HIT + 21.0, 10, BEAT), orbit_cam(6.5, 1.4, -80, -20, tz=0.2, sm=31, csm=15)))

TL = s9.Timeline(sh); print('starts', [round(x, 2) for x in TL.st], 'secs', round(sh.n / 30, 1))
SPDX = [max(s.segs[0][2], s.segs[-1][2]) for s in sh.shots]
print('speeds', [round(x, 1) for x in SPDX])

# ---------------- world: launch field, a cloud deck, the curved patchwork Earth, a sky that darkens with height ----------------
LAND = bp([T_HIT])[0][:2]; _a = bp([T_FLARE - 40])[0][:2]; LDIR = (LAND - _a) / np.linalg.norm(LAND - _a)
_AP = bp(np.arange(T_FLARE - 60, T_HIT + 25, 0.5))[:, :2]
rng = np.random.default_rng(10); TREES = []
for k in range(520):
    x = rng.uniform(-650, 650); y = rng.uniform(-1100, 650)
    if math.hypot(x, y) < 70 or math.hypot(x - 24, y + 20) < 12: continue
    if np.min(np.hypot(_AP[:, 0] - x, _AP[:, 1] - y)) < 45: continue          # keep the approach and the landing clear
    TREES.append([round(x, 1), round(y, 1), round(rng.uniform(1.0, 2.1), 2), 0 if k % 3 else 1])
CLOUDS = [[float(rng.uniform(-900, 900)), float(rng.uniform(-900, 900)), float(rng.uniform(700, 1000)), float(rng.uniform(50, 90))] for _ in range(14)]
for _ in range(300):                                     # the cumulus deck it climbs through
    r_ = 60000 * math.sqrt(rng.uniform(0.002, 1)); a_ = rng.uniform(0, 2 * math.pi)
    CLOUDS.append([float(r_ * math.cos(a_) - 6000), float(r_ * math.sin(a_) - 2500), float(rng.uniform(1600, 2400)), float(rng.uniform(260, 620))])
ALT_KEYS = [[0, [0.22, 0.52, 0.92], [0.82, 0.92, 1.0], 300, 4200, 0.55],
            [1500, [0.21, 0.50, 0.91], [0.80, 0.91, 1.0], 1500, 45000, 0.52],
            [6000, [0.13, 0.33, 0.80], [0.74, 0.87, 1.0], 6000, 170000, 0.42],
            [12000, [0.06, 0.15, 0.50], [0.70, 0.85, 1.0], 15000, 300000, 0.30],
            [17500, [0.02, 0.045, 0.19], [0.66, 0.83, 1.0], 25000, 420000, 0.20]]
sh.world = wii.world('sky10', trees=TREES, clouds=CLOUDS, far=900000.0, logdepth=os.environ.get('NOLOG') is None, alt_keys=None if os.environ.get('NOAK') else ALT_KEYS,
                     ground={} if os.environ.get('NOGR') else dict(size=2600, seg=120, hmax=0.01, r_flat=900, r_hill=1250, far='#bfe39c'),
                     earth=None if os.environ.get('NOEARTH') else dict(size=900000, seg=300, z=-0.6, blend=1400, tile=7000, lawn=[0.75, 0.89, 0.61]))
sh.world['ground']['paths'] = [dict(x0=-9, y0=0, x1=9, y1=0, w=18, col=[0.78, 0.66, 0.45])]       # a bare patch for the launch
sh.blobs = [dict(ent='gl__base', r=1.3, op=0.42, fade=4)]
GL = toys.stratoglider_wii(); BL = toys.balloon_wii(5.0)

ts = sh.all_ts(); n = len(ts)
SPD = np.concatenate([np.gradient(s.ts) * 30 for s in sh.shots])
P = bp(ts)
def rot_avg(ts, spd):
    """attitude for each frame; in the time-lapses, the mean over the sim time the frame covers (no strobing)."""
    out = RUN.rot(ts).as_quat()
    for i in np.where(spd > 25)[0]:
        h = spd[i] / 60.0; tt = np.linspace(ts[i] - h, ts[i] + h, 15); out[i] = RUN.rot(tt).mean().as_quat()
    return Rot.from_quat(out)
Rb = rot_avg(ts, SPD)
ents = GL.entries('gl', P, Rb)
TAIL = P + Rb.apply(np.tile(toys.STRATO_TAIL, (n, 1)))
_rel = int(np.argmax(ts >= T_REL)) if np.any(ts >= T_REL) else n
TAIL_REL = bp([T_REL])[0] + RUN.rot([T_REL]).apply(np.array([toys.STRATO_TAIL]))[0]
def neck_at(ts_, tail_):
    ts_ = np.atleast_1d(ts_); hang = ts_ < T_REL
    up = TAIL_REL + [0, 0, TETHER]
    after = up + np.c_[WIND[0] * (ts_ - T_REL), WIND[1] * (ts_ - T_REL), BLN_UP * (ts_ - T_REL)]
    return np.where(hang[:, None], tail_ + [0, 0, TETHER], after)
NECK = neck_at(ts, TAIL)
NECK[:, 2] = np.where(ts < T_ARM + 3, np.minimum(NECK[:, 2], 46.0), NECK[:, 2])      # the sim starts the balloon 45 m up
yb = 0.15 * np.sin(ts * 0.05)
qb = Rot.from_euler('z', yb[:, None]).as_quat(); QB = np.c_[qb[:, 3], qb[:, :3]]
show_b = ts < T_REL + 40
ents['bl__base'] = (np.where(show_b[:, None], NECK, [0, 0, -5000.0]), QB)
sh.render(GL.models('gl') + BL.models('bl'), ents)

# ---------------- graphics ----------------
def fmt_m(h): return f'{h:,.0f} m'
def g_alt(v, ts_, a, y=440, agl=False):
    h = float(alt([ts_])[0]) if agl else float(amsl([ts_])[0])
    U.gauge(v, 205, y, 110, h, 0, 1000 if agl else 20000, 'HEIGHT' if agl else 'ALTITUDE', fmt_m(h), U.BLUE, a)
def g_climb(v, ts_, a, y=440):
    c = float(vz([ts_])[0]); U.gauge(v, W - 205, y, 110, max(c, 0), 0, 8, 'CLIMB', f'{c:+.1f} m/s', U.GRN, a)
def g_speed(v, ts_, a, y=440):
    s_ = float(gspd([ts_])[0]); U.gauge(v, W - 205, y, 110, s_, 0, 450, 'SPEED', f'{s_:.0f} km/h', U.ORA if s_ > 300 else U.GRN, a)
def spx(v, k, a, y=560): U.pill(v, f'{SPDX[k]:.1f}x speed' if SPDX[k] < 1.5 else f'{SPDX[k]:.0f}x speed', W / 2, y, U.SUB, a * 0.9, size=30)
def tether(v, i, ts_, a):
    if ts_ < T_REL: s9.line3(v, sh, i, np.array([TAIL[i], NECK[i]]), U.INK, 3, 0.85 * a)
def stage_card(v, ts_, a):
    cur = stage_at(ts_)
    U.code_card(v, [f'{"> " if j == cur else "  "}{nm}' for j, nm in enumerate(STAGE_NAMES)], x=60, y=TOP_CARD, a=a, size=30,
                hl={cur: (U.RED if cur == 3 else (U.GRN if cur == 4 else U.ORA))} if cur >= 0 else {}, title='ArduPlane glider pullup')
def attitude(v, ts_, a, y=760):
    r_ = float(roll([ts_])[0]); p_ = float(pitch([ts_])[0])
    U.pill(v, f'ROLL {r_:+.0f}°', W / 2 - 170, y, U.RED if abs(r_) > 30 else U.SUB, a, size=34)
    U.pill(v, f'PITCH {p_:+.0f}°', W / 2 + 170, y, U.SUB, a, size=34)
TOP_CARD = U.TOP_Y - 60
TRK_T = np.arange(T_VMAX, T_LOIT + 1, 2.0)
def trail(v, i, ts_, a, back=240.0):
    tt = TRK_T[(TRK_T > ts_ - back) & (TRK_T <= ts_)]
    if len(tt) > 2: s9.line3(v, sh, i, bp(tt), U.WH, 6, 0.8 * a)
    s9.tag3(v, sh, i, bp([ts_])[0], 'GLIDER', U.WH, a, up=60, size=30)

_vt = RUN.vel([T_HIT - 0.3])[0]; V_TD = float(np.hypot(_vt[0], _vt[1]) * 3.6)     # raw, not smoothed: the sim stops it dead on contact
def draw(i, sh):
    k, ts_, t, tl, L = TL.frame(i)
    img = sh.base(i); v = Vec(); st = TL.st
    a = fade_in(tl, 0.2, 0.3) * (1 - fade_in(tl, L - 0.3, 0.3))
    if k == 0:
        tether(v, i, ts_, 1.0)
        a0 = fade_in(tl, 0.5, 0.2) * (1 - fade_in(tl, L - 0.3, 0.3))
        U.title(v, 'CUT LOOSE', 'AT 18 KM', a0, col=U.YEL, size=96)
        U.pill(v, 'no pilot. it has to save itself', W / 2, 640, U.ORA, fade_in(tl, 1.1, 0.2) * (1 - fade_in(tl, L - 0.3, 0.3)), size=36)
        if 0 < ts_ - T_REL < 0.5: s9.tag3(v, sh, i, TAIL[i], 'CUT', U.RED, 1.0, up=90, size=40)
    if k == 1:
        tether(v, i, ts_, 1.0); g_alt(v, ts_, a); g_climb(v, ts_, a); spx(v, 1, a)
        s9.tag3(v, sh, i, NECK[i] + [0, 0, 6.0], 'BALLOON', U.BLUE, a, up=70, size=30)
        s9.tag3(v, sh, i, bp([ts_])[0], 'GLIDER', U.ORA, a, up=-90, size=30)
        U.caption(v, 'A weather balloon lifts a glider', t, st[1] + 0.3, st[1] + 2.4, hl={'balloon': U.BLUE})
        U.caption(v, 'It hangs by its tail on a 50 m line', t, st[1] + 2.5, st[2] - 0.1, size=58, hl={'tail': U.ORA, '50': U.ORA})
    if k == 2:
        tether(v, i, ts_, 1.0); g_alt(v, ts_, a); g_climb(v, ts_, a); spx(v, 2, a)
        t12 = TL.at(2, T_ARM + (12000 - FIELD) / 5.4)
        U.caption(v, '53 minutes straight up', t, st[2] + 0.3, min(t12, st[3]) - 0.1, hl={'53': U.GRN})
        U.caption(v, 'Higher than airliners fly', t, t12, st[3] - 0.1, hl={'airliners': U.ORA})
    if k == 3:
        tether(v, i, ts_, 1.0); g_alt(v, ts_, a); g_climb(v, ts_, a); spx(v, 3, a)
        U.caption(v, '18,000 m above sea level', t, st[3] + 0.3, TL.at(3, T_TOP - 4.5), hl={'18,000': U.BLUE})
        U.caption(v, 'ArduPlane cuts the line', t, TL.at(3, T_TOP - 4.3), st[4] - 0.1, hl={'cuts': U.RED})
        s9.tag3(v, sh, i, NECK[i] + [0, 0, 6.0], 'BALLOON', U.BLUE, a, up=70, size=30)
        s9.tag3(v, sh, i, bp([ts_])[0], 'GLIDER', U.ORA, a, up=-90, size=30)
    if k == 4:
        tether(v, i, ts_, 1.0); stage_card(v, ts_, a); attitude(v, ts_, a); spx(v, 4, a, y=850)
        tr = TL.at(4, T_REL); tb = TL.at(4, T_BAD[1]); tl_ = TL.at(4, T_LVL)
        U.caption(v, 'The balloon slows, then the line lets go', t, st[4] + 0.2, tr - 0.1, size=52, hl={'lets go': U.RED})
        U.caption(v, 'Free. It tumbles', t, tr, tb - 0.1, hl={'tumbles': U.ORA})
        U.caption(v, 'Rolled too far: nose down', t, tb, tl_ - 0.1, hl={'too far': U.RED})
        U.caption(v, f'Level at {amsl([T_LVL])[0]:,.0f} m', t, tl_, st[5] - 0.1, hl={'Level': U.GRN})
    if k == 5:
        g_alt(v, ts_, a); g_speed(v, ts_, a); spx(v, 5, a)
        tv = TL.at(5, T_VMAX - 8)
        U.caption(v, 'Nose down to pick up speed', t, st[5] + 0.3, tv - 0.1, hl={'speed': U.ORA})
        U.caption(v, f'{gspd([T_VMAX])[0]:.0f} km/h over the ground', t, tv, st[6] - 0.1, hl={f'{gspd([T_VMAX])[0]:.0f}': U.ORA})
    if k == 6:
        g_alt(v, ts_, a); g_speed(v, ts_, a); spx(v, 6, a); trail(v, i, ts_, a)
        U.caption(v, 'Circling down to 1,500 m', t, st[6] + 0.3, st[6] + 3.0, hl={'Circling': U.BLUE})
        U.caption(v, f'{(T_LOIT - T_VMAX) / 60:.0f} minutes, all on its own', t, st[6] + 3.1, st[7] - 0.1, size=58, hl={'own': U.GRN})
    if k == 7:
        g_alt(v, ts_, a, agl=True); g_speed(v, ts_, a); spx(v, 7, a)
        tf = TL.at(7, T_FLARE); th = TL.at(7, T_HIT)
        U.caption(v, 'Home field. Lined up to land', t, st[7] + 0.3, tf - 0.1, hl={'Home': U.GRN})
        U.caption(v, f'Flare at {alt([T_FLARE])[0]:.0f} m', t, tf, th - 0.1, hl={'Flare': U.ORA})
        U.caption(v, f'Touchdown at {V_TD:.0f} km/h', t, th, st[8] - 0.1, hl={'Touchdown': U.GRN})
    if k == 8:
        ac = fade_in(tl, 0.3, 0.3) * (1 - fade_in(tl, 4.9, 0.3))
        U.code_card(v, ['PUP_ENABLE = 1', 'PUP_PITCH_START = -60  # deg', 'PUP_NG_LIM = 2.0       # g', 'PUP_PITCH = 3          # deg'],
                    x=60, y=330, a=ac, size=28, hl={0: U.GRN, 1: U.ORA}, title='ArduPlane pullup parameters (defaults)')
        U.caption(v, f'{(T_DIS - T_ARM) / 60:.0f} minutes, no pilot', t, st[8] + 0.5, st[8] + 4.9, size=62, hl={'no': U.RED})
        U.credit(v, [('Glider pullup in ArduPlane: Andrew Tridgell', 26, U.INK), ('SITL glider: Andrew Tridgell, George Zogopoulos', 26, U.INK)], fade_in(tl, 5.1, 0.4), y=330)
        U.endcard(v, fade_in(tl, 5.5, 0.4), l2='Real ArduPlane SITL balloon drop. Drawn with three.js.')
    v.over(img); return img

if os.environ.get('CONTACT'):
    fr = [int(x) for x in os.environ['CONTACT'].split(',')]
    kit.contact(sh, draw, frames=fr, path=f'/tmp/{NAME}.jpg', cols=4, wd=270); U.report(NAME); sys.exit()
sh.compose(draw); U.report(NAME)

# ---------------- music: an epic orchestral piece in D minor, 104 bpm (original) ----------------
def score(dur):
    s = Mu.Song(BPM, 'D', True)
    stg = s.part('strings', 48, vol=84, pan=50, rev=80); hn = s.part('horns', 60, vol=84, pan=60, rev=70)
    br = s.part('brass', 61, vol=82, pan=70, rev=60); ch_ = s.part('choir', 52, vol=74, pan=40, rev=90)
    hp = s.part('harp', 46, vol=74, pan=30, rev=70); cel = s.part('celesta', 8, vol=70, pan=90, rev=80)
    bs = s.part('bass', 43, vol=92, pan=64, rev=30); tp = s.part('timp', 47, vol=96, pan=64, rev=50)
    fl = s.part('flute', 73, vol=80, pan=72, rev=70)
    dr = s.drums(Mu.KIT_ORCH, vol=90, rev=50)
    Bb = [int(round(x / BEAT)) for x in TL.st] + [int(round(dur / BEAT))]
    Dm, Bf, F, C, Gm, A = (38, [62, 65, 69]), (34, [62, 65, 70]), (41, [65, 69, 72]), (36, [64, 67, 72]), (43, [62, 67, 70]), (45, [61, 64, 69])
    def pad(b0, b1, prog, vel=70, step=4, choir=False):
        b = b0; j = 0
        while b < b1:
            r, c = prog[j % len(prog)]; d = min(step, b1 - b) - 0.1
            stg.chord(b, d, c, vel); bs.n(b, d, r, vel + 6)
            if choir: ch_.chord(b, d, [x - 12 for x in c], vel - 8)
            b += step; j += 1
    def ost(b0, b1, prog, vel=72, step=4):          # driving string eighths
        for b in range(b0, b1):
            r, c = prog[((b - b0) // step) % len(prog)]
            for x in (0, 0.5): stg.n(b + x, 0.4, r + 24, vel - (0 if x == 0 else 12))
    def drive(b0, b1, vel=84):
        for b in range(b0, b1):
            if b % 2 == 0: tp.n(b, 0.4, 38, vel)
            dr.n(b, 0.1, Mu.KICK if b % 4 in (0, 3) else Mu.SNARE if b % 4 == 2 else Mu.TOML, vel - 10)
    THEME = [(0, 62, 1), (1, 69, 1.5), (2.5, 67, 0.5), (3, 65, 1), (4, 64, 1), (5, 65, 0.5), (5.5, 67, 0.5), (6, 69, 2)]
    def theme(part, b0, vel=86, o=0):
        for x, p_, d in THEME: part.n(b0 + x, d * 0.9, p_ + o, vel)
    hit = lambda b, amp=0.6: s.cue(b, 'impact', amp=amp)
    # 0 hook: low hit, tense strings, a stab on each bad roll, brass on level
    hit(Bb[0], 0.5); pad(Bb[0], Bb[1], [Dm, Bf], 72, choir=True); ost(Bb[0], Bb[1], [Dm, Bf], 70)
    for tb in T_BAD:
        b = TL.at(0, tb) / BEAT
        if Bb[0] <= b < Bb[1]: br.chord(b, 0.5, [50, 57, 62], 92); tp.n(b, 0.3, 38, 100)
    s.cue(Bb[1], 'reverse', beats=2)
    # 1 launch: light, harp and celesta, hopeful
    pad(Bb[1], Bb[2], [F, C, Dm, Bf], 60)
    for b in range(Bb[1], Bb[2]):
        r, c = [F, C, Dm, Bf][((b - Bb[1]) // 4) % 4]
        for j, x in enumerate((0, 0.5)): hp.n(b + x, 0.45, c[(b + j) % 3] + 12, 66)
    theme(fl, Bb[1] + 4, 76, 12)
    # 2 climb: building, ostinato, choir joins, riser into the top
    pad(Bb[2], Bb[3], [Dm, Bf, F, C], 70, choir=True); ost(Bb[2], Bb[3], [Dm, Bf, F, C], 70)
    for b in range(Bb[2], Bb[3], 2): tp.n(b, 0.3, 38, 70 + 2 * (b - Bb[2]))
    theme(hn, Bb[2] + 2, 82)
    s.cue(Bb[3], 'riser', beats=4)
    # 3 top: hush, thin high strings and celesta, then a hit on the cut
    stg.chord(Bb[3], Bb[4] - Bb[3] - 0.3, [74, 77, 81], 54); ch_.chord(Bb[3], Bb[4] - Bb[3] - 0.3, [62, 69], 52)
    for j, p_ in enumerate((86, 81, 77, 74)): cel.n(Bb[3] + 1 + j * 1.5, 1.2, p_, 60)
    s.cue(Bb[4], 'reverse', beats=1)
    hit(Bb[4], 0.75); dr.n(Bb[4], 1, Mu.CRASH, 100)
    # 4 pullup: tense ostinato, stabs on bad rolls, triumphant brass when level
    bl = TL.at(4, T_LVL) / BEAT
    ost(Bb[4], int(bl), [Dm, Bf, Gm, A], 76, step=2); tp.n(Bb[4], 2, 38, 100)
    for tb in T_BAD:
        b = TL.at(4, tb) / BEAT
        if Bb[4] <= b < bl: br.chord(b, 0.6, [50, 57, 62], 96); tp.n(b, 0.4, 38, 104); dr.n(b, 0.1, Mu.SNARE, 96)
    br.chord(bl, 3.5, [62, 65, 69, 74], 98); hn.chord(bl, 3.5, [50, 57, 62], 90); dr.n(bl, 1, Mu.CRASH, 96); tp.n(bl, 1, 38, 110)
    pad(int(bl) + 4, Bb[5], [Bf, F], 74, choir=True)
    # 5 dive: driving, theme on brass
    hit(Bb[5], 0.55); drive(Bb[5], Bb[6], 86); ost(Bb[5], Bb[6], [Dm, Bf, F, C], 78); pad(Bb[5], Bb[6], [Dm, Bf, F, C], 74)
    theme(br, Bb[5], 92)
    # 6 spiral: floaty, harp circles, strings soft
    pad(Bb[6], Bb[7], [Bf, F, Gm, C], 62, step=8, choir=True)
    for b in range(Bb[6], Bb[7]):
        for j, x in enumerate((0, 0.5)): hp.n(b + x, 0.5, [74, 77, 81, 77][(2 * b + j) % 4], 62)
    theme(fl, Bb[6] + 4, 72, 12)
    # 7 landing: build, then resolve on touchdown
    pad(Bb[7], Bb[8], [Gm, A, Bf, A], 72, step=2); ost(Bb[7], Bb[8], [Gm, A, Bf, A], 74, step=2)
    bh = TL.at(7, T_HIT) / BEAT; s.cue(bh, 'riser', beats=3)
    hit(bh, 0.6); br.chord(bh, 3, [62, 66, 69, 74], 96); dr.n(bh, 1, Mu.CRASH, 96)
    # 8 end: theme in D major on horns and strings, out
    pad(Bb[8], Bb[9] - 6, [(38, [62, 66, 69]), (43, [62, 67, 71]), (45, [64, 69, 73]), (38, [62, 66, 69])], 70, choir=True)
    theme(hn, Bb[8] + 1, 86); theme(stg, Bb[8] + 9, 80, 12) if Bb[9] - Bb[8] > 20 else None
    end = Bb[9] - 5
    stg.chord(end, 4, [50, 62, 66, 69, 74], 86); br.chord(end, 4, [62, 66, 69], 84); bs.n(end, 4, 38, 96)
    tp.n(end, 1, 38, 104); dr.n(end, 1, Mu.CRASH, 90); cel.n(end, 3, 90, 70)
    return s.render(dur)

dur = sh.n / 30; mus = score(dur)
# wind: grows with speed in the close shots; a snap at the cut
cam, _ = sh.all_cam(); near = np.linalg.norm(cam - P, axis=1)
sp_ = gspd(ts) / 3.6
lvl = np.clip(8.0 / np.maximum(near, 4.0), 0, 1) * np.clip(sp_ / 80, 0.05, 1) * (SPD < 30)
f = s9.per_sample(dur, 120 + 2 * sp_); lv = s9.per_sample(dur, lvl)
fx = s9.tone_layer(len(f), f, lv, harm=1, seed=10, hiss=1.0, band=(300, 2400)) * 0.03
SR = 48000; rng2 = np.random.default_rng(3)
for j in np.where((np.diff((ts >= T_REL).astype(int)) == 1))[0]:
    a0 = int((j + 1) / 30 * SR); nn = int(0.08 * SR)
    if a0 + nn < len(fx): fx[a0:a0 + nn] += rng2.normal(0, 1, nn) * np.exp(-np.arange(nn) / (0.012 * SR)) * 0.25
s9.finish(sh, mus, fx)
