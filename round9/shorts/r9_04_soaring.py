"""Round 9, short 9: a motor glider that finds rising air on its own. It climbs on its motor to 150 m, the motor
stops, it glides, feels a thermal on its vario, circles in it with the motor off up to 350 m, glides on, and finds
the same thermal again lower down.
Real run: ArduPlane 4.7.3 SITL 'plane-soaring' (flights/fly_soaring.py), SIM_THML_SCENARI 1: one thermal, 2 m/s at
the core, Gaussian radius 80 m, 180 m south and 260 m west of home. The thermal estimate (strength, radius, position)
is the soaring EKF's own state from the SOAR log. Mode changes, altitudes and motor output all from the log.
The rising sparkles show where the simulated thermal is; real air is invisible.
Toy-world look: three.js in headless Chromium (round9/wii)."""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'lib9')); sys.path.insert(0, os.path.join(HERE, '..', 'flights'))
import r9, numpy as np, kit, look, music as Mu
import s9, vehicles as V, toys, wii, wiiui as U
from rig import Rig, box
from s9 import W, H, Shot, Vec, fade_in
from scipy.spatial.transform import Rotation as Rot

NAME = 'r9_04_soaring'
RUN = s9.Run('soaring', extra=('CTUN', 'SOAR', 'RCOU', 'MODE', 'ARSP'))
T_ARM = RUN.t('Throttle armed'); T_TH1 = RUN.t('entering Thermal'); T_MAX1 = RUN.t('Reached SOAR_ALT_MAX')
_th = [t for t, s in RUN.texts if 'entering Thermal' in s]; _mx = [t for t, s in RUN.texts if 'Reached SOAR_ALT_MAX' in s]
T_TH2, T_MAX2 = _th[1], _mx[1]
TH_C = np.array([-260.0, -180.0]); TH_W = 2.0; TH_R = 80.0          # SITL thermal scenario 1 (NED -180, -260) -> ENU
BPM = 110; BEAT = 60 / BPM
ZOFF = 0.12
def bp(ts): p = RUN.pos(np.atleast_1d(ts)).copy(); p[:, 2] += ZOFF; return p
def alt(ts): return RUN.pos(np.atleast_1d(ts))[:, 2]
def aspd(ts): return RUN.s('ARSP', 'Airspeed', np.atleast_1d(ts))
def motor(ts): return np.clip((RUN.servo(np.atleast_1d(ts), 3) - 1000) / 1000, 0, 1)
_tz = np.arange(T_ARM, RUN.L['POS']['t'][-1], 0.5); _cz = np.gradient(kit.smooth(np.c_[alt(_tz), alt(_tz), alt(_tz)], 9)[:, 0], _tz)
def climb(ts): return np.interp(np.atleast_1d(ts), _tz, _cz)
_ct = np.asarray(RUN.L['CTUN']['t']); _on = (np.asarray(RUN.L['CTUN']['ThO']) > 3) & (_ct < T_TH1)
T_MOFF = float(_ct[_on][-1])                          # the motor stops at SOAR_ALT_CUTOFF
def est(ts):
    """the soaring EKF's thermal: strength (m/s), radius (m), centre ENU."""
    ts = np.atleast_1d(ts); S_ = RUN.L['SOAR']; t_ = np.asarray(S_['t'])
    g = lambda f: np.interp(ts, t_, np.asarray(S_[f], float))
    return g('x0'), g('x1'), np.c_[g('x3'), g('x2')]
def mode_at(t):
    m = 10
    for tt, mm in RUN.L['MODE']:
        if tt <= t: m = mm
    return {10: 'AUTO', 24: 'THERMAL', 11: 'RTL'}.get(m, 'AUTO')
def ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)

look.STYLES['sky9'] = dict(look.STYLES['day']); look.STYLES['sky9'].update(sun_e=42, sun_a=210)
sh = wii.WiiShort(NAME, 'sky9', hfov=0.84)
def body_cam(c_b, t_b, sm=9, ysm=31):
    def f(ts):
        p = bp(ts); yaw = np.unwrap(RUN.rot(ts).as_euler('ZYX')[:, 0])
        yaw = kit.smooth(np.c_[yaw, yaw, yaw], ysm)[:, 0]; R = Rot.from_euler('z', yaw[:, None])
        n = len(ts); return kit.smooth(p + R.apply(np.tile(c_b, (n, 1))), sm), kit.smooth(p + R.apply(np.tile(t_b, (n, 1))), 3)
    return f
def therm_cam(off, a0, a1, tz=0.0, zsm=61):
    """round the thermal centre at the glider's (smoothed) height, looking at the circle it flies."""
    def f(ts):
        n = len(ts); z = kit.smooth(np.c_[alt(ts), alt(ts), alt(ts)], zsm)[:, 0]
        s = ease(np.linspace(0, 1, n)); a = np.radians(a0 + (a1 - a0) * s)
        c = np.c_[np.tile(TH_C, (n, 1)), z]
        cam = c + np.c_[off[0] * np.cos(a), off[0] * np.sin(a), np.full(n, off[1])]
        return cam, c + [0, 0, tz]
    return f
# 0 hook: in the first thermal, motor off, banked round from outside the turn
sh.add(Shot(s9.seg(220.0, 227.5, 8, BEAT), body_cam([-2.3, 2.5, 0.85], [0.7, -0.5, 0.0], sm=5, ysm=7)))
# 1 takeoff and motor climb, alongside the nose
sh.add(Shot(s9.seg(T_ARM + 0.3, T_MOFF + 1.5, 12, BEAT), body_cam([1.9, -2.6, 0.35], [0.3, 0.0, 0.0], sm=5, ysm=9)))
# 2 glide, then the vario feels the thermal
sh.add(Shot(s9.seg(T_MOFF + 1.5, T_TH1 + 2.5, 10, BEAT), body_cam([-3.4, -1.0, 0.75], [2.0, 0.0, 0.0], sm=5, ysm=9)))
# 3 the estimate settles on the thermal, from high and to the side
sh.add(Shot(s9.seg(T_TH1 + 2.5, 186.0, 12, BEAT), therm_cam((40, 105), 230, 250, tz=0)))
# 4 climb to SOAR_ALT_MAX
sh.add(Shot(s9.seg(186.0, T_MAX1 + 4.0, 12, BEAT), therm_cam((75, -4), 250, 300, tz=2, zsm=61)))
# 5 back on the route, gliding down
sh.add(Shot(s9.seg(T_MAX1 + 4.0, T_TH2 + 3.0, 8, BEAT), body_cam([-6.0, -2.0, 2.2], [4.0, 0.0, -0.5], sm=9, ysm=21)))
# 6 the same thermal again
sh.add(Shot(s9.seg(T_TH2 + 3.0, T_MAX2 + 1.0, 8, BEAT), therm_cam((75, -4), 40, 90, tz=2, zsm=61)))
# 7 end: close orbit as it heads off
sh.add(Shot(s9.seg(T_MAX2 + 1.0, T_MAX2 + 40.0, 16, BEAT), body_cam([0.9, -3.9, 0.55], [0.1, 0.0, 0.0], sm=5, ysm=15)))
TL = s9.Timeline(sh); print('starts', [round(x, 2) for x in TL.st], 'secs', round(sh.n / 30, 1))
SPDX = [s.segs[0][2] for s in sh.shots]

# ---------------- world ----------------
rng = np.random.default_rng(44); TREES = []
for k in range(520):
    x = rng.uniform(-700, 500); y = rng.uniform(-650, 600)
    if abs(x * math.cos(math.radians(7)) + y * math.sin(math.radians(7))) < 30 and abs(y) < 170: continue
    TREES.append([round(x, 1), round(y, 1), round(rng.uniform(1.0, 2.0), 2), 0 if k % 3 else 1])
CLOUDS = [[float(rng.uniform(-2500, 2500)), float(rng.uniform(-2500, 2500)), float(rng.uniform(520, 800)), float(rng.uniform(60, 120))] for _ in range(30)]
CLOUDS.append([float(TH_C[0]), float(TH_C[1]), 560.0, 120.0])         # a cumulus over the thermal, as in real life
sh.world = wii.world('sky9', trees=TREES, clouds=CLOUDS)
sh.blobs = [dict(ent='gl__base', r=1.0, op=0.40, fade=10)]
def runway():
    r = Rig('runway9', dict(tar=V.M((0.36, 0.38, 0.44), 0.6), paint=V.M((0.98, 0.97, 0.95), 0.4)))
    dashes = [box(0.5, 8.0, 0.02, 0, y, 0.025) for y in np.arange(-100, 101, 16)]
    r.add('base', dict(tar=[box(16.0, 240.0, 0.04, 0, 0, 0.0)], paint=dashes))
    return r.save()
RW = runway(); GL = toys.glider_wii()

ts = sh.all_ts(); n = len(ts)
SPD = np.concatenate([np.gradient(s.ts) * 30 for s in sh.shots])
P = bp(ts); Rb = RUN.rot(ts)
th = motor(ts); on = th > 0.03
rpm = np.where(on, 2000 + 6500 * th, 0.0)
true = rpm / 60 * 2 * math.pi * SPD / 30; d_, ratio = V.apparent(true, SPD)
ang = {'p': np.cumsum(d_) + 0.9}
hide = {'d': ~on | (ratio < 3.0) | (SPD < 0.6)}
ents = GL.entries('gl', P, Rb, ang=ang, hide=hide)
q = Rot.from_euler('z', math.radians(7)).as_quat()
ents['rw__base'] = (np.tile([0.0, 30.0, 0.0], (n, 1)), np.tile([q[3], q[0], q[1], q[2]], (n, 1)))
# the simulated thermal as rising sparkles: Gaussian spread round the core, rising at w(r), in a band round the glider
K = 900; r0 = TH_R * np.sqrt(-np.log(rng.uniform(0.10, 1.0, K))); a0_ = rng.uniform(0, 2 * math.pi, K)
xy = TH_C + np.c_[r0 * np.cos(a0_), r0 * np.sin(a0_)]; w_ = TH_W * np.exp(-(r0 / TH_R) ** 2); z0 = rng.uniform(0, 120, K)
tv = np.arange(n) / 30.0; zc = kit.smooth(np.c_[P[:, 2], P[:, 2], P[:, 2]], 31)[:, 0]
band = (z0[None, :] + 7.0 * w_[None, :] * tv[:, None] - (zc[:, None] - 60)) % 120 + (zc[:, None] - 60)
sh.parts = [dict(name='therm', pos=np.concatenate([np.broadcast_to(xy, (n, K, 2)), band[..., None]], -1).astype(np.float32),
                 size=1.0, color=[1.0, 0.86, 0.55], opacity=0.5)]
sh.render(GL.models('gl') + RW.models('rw'), ents)

# ---------------- graphics ----------------
FLT_T = np.arange(T_ARM, T_MAX2 + 40, 2.0); FLT_H = alt(FLT_T)
def gauges(v, ts_, a, y=440):
    h = float(alt([ts_])[0]); c = float(climb([ts_])[0])
    U.gauge(v, 205, y, 110, h, 0, 400, 'HEIGHT', f'{h:.0f} m', U.GRN, a)
    col = U.GRN if c > 0.3 else (U.BLUE if c > -0.3 else U.ORA)
    U.gauge(v, W - 205, y, 110, max(c + 2, 0), 0, 4, 'CLIMB', f'{c:+.1f} m/s', col, a)
def mode_badge(v, ts_, a, y=U.TOP_Y - 70):
    m = mode_at(ts_); U.badge(v, m, W / 2, y, U.ORA if m == 'THERMAL' else U.BLUE, a, size=36)
def spx(v, k, a, y=560): U.pill(v, f'{SPDX[k]:.1f}x speed' if SPDX[k] < 1.5 else f'{SPDX[k]:.0f}x speed', W / 2, y, U.SUB, a * 0.9, size=30)
def height_chart(v, ts_, a):
    U.chart(v, 110, 470, W - 220, 190, FLT_T, FLT_H, ts_, U.GRN, a, lo=0, hi=400, label='HEIGHT, MOTOR OFF AFTER 150 M', fmt='{:.0f}', unit_=' m',
            marks=[(T_TH1, U.ORA, 'thermal'), (T_TH2, U.ORA, 'thermal')])
def est_ring(v, i, ts_, a):
    s_, r_, c_ = est([ts_]); z = float(alt([ts_])[0]) - 2.0
    ang_ = np.linspace(0, 2 * math.pi, 73)
    pts = np.c_[c_[0, 0] + r_[0] * np.cos(ang_), c_[0, 1] + r_[0] * np.sin(ang_), np.full(73, z)]
    s9.line3(v, sh, i, pts, U.ORA, 6, 0.9 * a)
    s9.line3(v, sh, i, np.array([[c_[0, 0], c_[0, 1], z - 12], [c_[0, 0], c_[0, 1], z + 12]]), U.ORA, 5, 0.8 * a)
    s9.tag3(v, sh, i, [c_[0, 0], c_[0, 1], z + 12], f'GUESS  {s_[0]:.1f} m/s up', U.ORA, a, up=60, size=30)
    for d in ((6, 0), (0, 6)):
        s9.line3(v, sh, i, np.array([[TH_C[0] - d[0], TH_C[1] - d[1], z], [TH_C[0] + d[0], TH_C[1] + d[1], z]]), U.WH, 6, a)
    s9.tag3(v, sh, i, [TH_C[0], TH_C[1], z], 'REAL CENTRE  2.0 m/s', U.GRN, a * fade_in(TL.frame(i)[3], 2.6, 0.3), up=-120, size=30)

def trail(v, i, ts_, a, back=70.0, lab=None, col=None, w=5, up=90):
    tt = np.arange(max(ts_ - back, T_TH1 - 5), ts_, 0.4)
    if len(tt) > 2: s9.line3(v, sh, i, bp(tt), col or U.GRN, w, 0.75 * a)
    s9.tag3(v, sh, i, bp([ts_])[0] + [0, 0, 1.0], lab or f'{float(alt([ts_])[0]):.0f} m', U.GRN, a, up=up, size=30)

def draw(i, sh):
    k, ts_, t, tl, L = TL.frame(i)
    img = sh.base(i); v = Vec(); st = TL.st
    a = fade_in(tl, 0.2, 0.3) * (1 - fade_in(tl, L - 0.3, 0.3))
    if k == 0:
        a0 = fade_in(tl, 0.3, 0.2) * (1 - fade_in(tl, L - 0.3, 0.3))
        U.title(v, 'NO MOTOR', 'STILL CLIMBING', a0, col=U.GRN, size=96)
        U.pill(v, 'it finds rising air by itself', W / 2, 640, U.GRN, fade_in(tl, 0.7, 0.2) * (1 - fade_in(tl, L - 0.3, 0.3)), size=36)
        c = float(climb([ts_])[0]); s9.tag3(v, sh, i, bp([ts_])[0] + [0, 0, 0.3], f'+{c:.1f} m/s', U.GRN, fade_in(tl, 1.4, 0.3) * (1 - fade_in(tl, L - 0.3, 0.3)), up=150, size=34)
    if k == 1:
        gauges(v, ts_, a); spx(v, 1, a); mode_badge(v, ts_, a)
        U.caption(v, 'It climbs on its motor to 150 m', t, st[1] + 0.3, TL.at(1, T_MOFF - 0.5), hl={'motor': U.ORA, '150': U.GRN})
        U.caption(v, 'Then the motor stops', t, TL.at(1, T_MOFF - 0.3), st[2] - 0.1, size=64, hl={'stops': U.RED})
    if k == 2:
        gauges(v, ts_, a); spx(v, 2, a); mode_badge(v, ts_, a)
        U.caption(v, 'It glides and feels the air', t, st[2] + 0.3, TL.at(2, T_TH1 - 0.3), hl={'feels': U.BLUE})
        U.caption(v, 'The air is going up. It starts to circle', t, TL.at(2, T_TH1 - 0.1), st[3] - 0.1, size=54, hl={'up.': U.GRN, 'circle': U.ORA})
    if k == 3:
        gauges(v, ts_, a); spx(v, 3, a); mode_badge(v, ts_, a)
        est_ring(v, i, ts_, a); trail(v, i, ts_, a, back=40.0, lab='GLIDER', col=U.WH, w=7, up=55)
        U.caption(v, "It can't see the thermal. It guesses from its climb", t, st[3] + 0.3, st[3] + 3.3, size=52, hl={'guesses': U.ORA})
        U.caption(v, 'The guess slides onto the real centre', t, st[3] + 3.5, st[4] - 0.1, hl={'real': U.GRN})
    if k == 4:
        height_chart(v, ts_, a); spx(v, 4, a, y=760); mode_badge(v, ts_, a)
        trail(v, i, ts_, a)
        U.caption(v, 'Motor off, it circles from 142 m to 350 m', t, st[4] + 0.3, TL.at(4, T_MAX1 - 25), size=54, hl={'142': U.GRN, '350': U.GRN})
        U.caption(v, '350 m is its ceiling. It leaves', t, TL.at(4, T_MAX1 - 20), st[5] - 0.1, hl={'ceiling.': U.BLUE})
    if k == 5:
        height_chart(v, ts_, a); spx(v, 5, a, y=760); mode_badge(v, ts_, a)
        U.caption(v, 'Back on its route, gliding down', t, st[5] + 0.3, TL.at(5, T_TH2 - 25), hl={'down': U.ORA})
        U.caption(v, 'At 197 m it finds the same thermal', t, TL.at(5, T_TH2 - 20), st[6] - 0.1, hl={'197': U.ORA, 'thermal': U.GRN})
    if k == 6:
        height_chart(v, ts_, a); spx(v, 6, a, y=760); mode_badge(v, ts_, a); trail(v, i, ts_, a)
        U.caption(v, 'Back up to 357 m. Still no motor', t, st[6] + 0.3, st[7] - 0.1, hl={'357': U.GRN, 'no': U.RED})
    if k == 7:
        ac = fade_in(tl, 0.3, 0.3) * (1 - fade_in(tl, 4.9, 0.3))
        U.code_card(v, ['SOAR_ENABLE = 1', 'SOAR_ALT_CUTOFF = 150  # motor off', 'SOAR_ALT_MAX = 350     # leave', 'SOAR_ALT_MIN = 50      # give up'],
                    x=60, y=330, a=ac, size=28, hl={1: U.ORA, 2: U.GRN}, title='ArduPlane soaring parameters')
        U.caption(v, 'Motor off for almost 14 minutes', t, st[7] + 0.5, st[7] + 4.9, size=60, hl={'14': U.GRN})
        U.credit(v, [('Soaring and thermal estimator in ArduPlane:', 28, U.INK), ('Samuel Tabor', 28, U.INK)], fade_in(tl, 5.1, 0.4), y=330)
        U.endcard(v, fade_in(tl, 5.5, 0.4), l2='Real ArduPlane SITL soaring flight. Drawn with three.js.')
    v.over(img); return img

if os.environ.get('CONTACT'):
    fr = [int(x) for x in os.environ['CONTACT'].split(',')]
    kit.contact(sh, draw, frames=fr, path=f'/tmp/{NAME}.jpg', cols=4, wd=270); U.report(NAME); sys.exit()
sh.compose(draw); U.report(NAME)

# ---------------- music: an airy waltz-feel groove in F, 110 bpm (original) ----------------
# flute and strings over harp arpeggios; the arpeggios climb while the glider climbs.
def score(dur):
    s = Mu.Song(BPM, 'F', False)
    stg = s.part('strings', 48, vol=80, pan=50, rev=80); fl = s.part('flute', 73, vol=84, pan=70, rev=70)
    hp = s.part('harp', 46, vol=78, pan=40, rev=70); cel = s.part('celesta', 8, vol=70, pan=90, rev=70)
    bs = s.part('bass', 32, vol=92, pan=64, rev=20); hn = s.part('horns', 60, vol=78, pan=60, rev=60)
    dr = s.drums(Mu.KIT_STANDARD, vol=80, rev=40)
    Bb = [int(round(x / BEAT)) for x in TL.st] + [int(round(dur / BEAT))]
    prog = [(41, [65, 69, 72]), (38, [62, 65, 69]), (34, [62, 65, 70]), (36, [64, 67, 72])]
    def ch(b): return prog[(b // 4) % 4]
    def pad(b0, b1, vel=66):
        for b in range(b0, b1, 4): r, c = ch(b); stg.chord(b, min(4, b1 - b) - 0.1, c, vel); bs.n(b, min(4, b1 - b) - 0.2, r, vel + 8)
    def arps(b0, b1, vel=70, rise=False):
        for b in range(b0, b1):
            r, c = ch(b); up = (b - b0) // 4 * 12 // 3 if rise else 0
            for j, x in enumerate((0, 0.5)): hp.n(b + x, 0.45, c[(2 * (b % 2) + j) % 3] + 12 + min(up, 12), vel)
    def groove(b0, b1, vel=78):
        for b in range(b0, b1):
            dr.n(b, 0.1, Mu.KICK if b % 4 == 0 else (Mu.SNARE if b % 4 == 2 else Mu.HHC), vel - (0 if b % 2 == 0 else 20))
            dr.n(b + 0.5, 0.1, Mu.HHC, vel - 30)
    THEME = [(0, 72, 1), (1, 77, 1), (2, 76, 0.5), (2.5, 74, 0.5), (3, 72, 1), (4, 69, 1.5), (5.5, 70, 0.5), (6, 72, 2)]
    def theme(part, b0, vel=84, o=0):
        for x, p_, d in THEME: part.n(b0 + x, d * 0.9, p_ + o, vel)
    # 0 hook: floating, celesta sparkle, theme on flute
    pad(Bb[0], Bb[1], 62); arps(Bb[0], Bb[1], 64); theme(fl, Bb[0], 80)
    # 1 motor climb: busier, drums in
    pad(Bb[1], Bb[2], 66); arps(Bb[1], Bb[2], 70); groove(Bb[1], Bb[2] - 1, 74)
    bm = int(round(TL.at(1, T_MOFF) / BEAT)); dr.n(bm, 1, Mu.CRASH, 70); hn.chord(bm, 2, [65, 69, 72], 70)
    # 2 glide: drums out, held chord, then a lift when the thermal is found
    stg.chord(Bb[2], Bb[3] - Bb[2] - 0.5, [62, 65, 69], 58); bs.n(Bb[2], Bb[3] - Bb[2] - 0.5, 38, 62)
    bt = int(round(TL.at(2, T_TH1) / BEAT))
    for j, p_ in enumerate((72, 77, 81, 84)): cel.n(bt + j * 0.5, 0.6, p_, 70 + 4 * j)
    # 3 the guess: soft pulse, arps
    pad(Bb[3], Bb[4], 64); arps(Bb[3], Bb[4], 68)
    for b in range(Bb[3], Bb[4]): dr.n(b + 0.5, 0.1, Mu.HHC, 46)
    # 4 climb: full, rising arps, theme on horns then flute up an octave
    dr.n(Bb[4], 1, Mu.CRASH, 84); pad(Bb[4], Bb[5], 74); arps(Bb[4], Bb[5], 76, rise=True); groove(Bb[4], Bb[5], 80)
    theme(hn, Bb[4] + 1, 82); theme(fl, Bb[4] + 9, 80, 12) if Bb[5] - Bb[4] > 16 else None
    # 5 glide down: strings only, descending celesta
    stg.chord(Bb[5], Bb[6] - Bb[5] - 0.5, [57, 62, 65], 60); bs.n(Bb[5], Bb[6] - Bb[5] - 0.5, 34, 62)
    for j, p_ in enumerate((84, 81, 77, 74, 72, 69)): cel.n(Bb[5] + j * 1.0, 0.8, p_, 62)
    # 6 second climb: back in, theme on flute
    dr.n(Bb[6], 1, Mu.CRASH, 80); pad(Bb[6], Bb[7], 74); arps(Bb[6], Bb[7], 76, rise=True); groove(Bb[6], Bb[7], 80); theme(fl, Bb[6], 86)
    # 7 end: theme on strings, out on F
    pad(Bb[7], Bb[8] - 6, 66); arps(Bb[7], Bb[8] - 6, 66); theme(stg, Bb[7] + 2, 80, 12)
    end = Bb[8] - 5
    stg.chord(end, 4, [53, 65, 69, 72, 77], 82); hn.chord(end, 4, [65, 69, 72], 78); bs.n(end, 4, 41, 96)
    dr.n(end, 1, Mu.CRASH, 80); cel.n(end, 3, 89, 72); hp.n(end, 3, 77, 70)
    return s.render(dur)

dur = sh.n / 30; mus = score(dur)
# motor hum when the motor runs (close shots only) and a soft rush of air
cam, _ = sh.all_cam(); near = np.linalg.norm(cam - P, axis=1)
lvl = np.clip(3.0 / np.maximum(near, 1.5), 0, 1) * np.clip(th * 2.0, 0, 1)
f = s9.per_sample(dur, 160 + 260 * th); lv = s9.per_sample(dur, lvl)
hum = s9.tone_layer(len(f), f, lv, harm=4, seed=9, hiss=0.4, band=(600, 2600)) * 0.03
s9.finish(sh, mus, hum)
