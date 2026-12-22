"""Round 9, short 8: a tiltrotor. It takes off on four motors like a quadcopter, swings its two front motors forward
to fly on as a plane (the back two stop), then swings them back up to land.
Real run: ArduPlane 4.7.3 SITL 'quadplane-tilt' (flights/fly_tiltrotor.py): VTOL takeoff to 40 m, a box at 60 m,
VTOL land at home. Tilt angles come from the logged tilt servos (SERVO12/13: SITL maps 1100 to straight up and 2000
to straight forward, SIM_Frame 'tilt'); motor outputs from RCOU C5..C8; airspeed from ARSP.
Toy-world look: three.js in headless Chromium (round9/wii)."""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'lib9')); sys.path.insert(0, os.path.join(HERE, '..', 'flights'))
import r9, numpy as np, kit, look, music as Mu
import s9, vehicles as V, toys, wii, wiiui as U
import sdfmesh as SD
from rig import Rig
from s9 import W, H, Shot, Vec, fade_in
from scipy.spatial.transform import Rotation as Rot

NAME = 'r9_08_tiltrotor'
RUN = s9.Run('tiltrotor')
T_ARM = RUN.t('Throttle armed'); T_TR = RUN.t('Transition started'); T_AS = RUN.t('Transition airspeed reached')
T_FW = RUN.t('Transition FW done'); T_BRK = RUN.t('VTOL airbrake'); T_P2 = RUN.t('VTOL position2'); T_DESC = RUN.t('Land descend')
T_FIN = RUN.t('Land final'); T_HIT = RUN.t('SIM Hit ground'); T_DIS = RUN.t('Throttle disarmed')
BPM = 128; BEAT = 60 / BPM
ZOFF = 0.165                                           # skids sit on the ground when the log says z = 0
def bp(ts): p = RUN.pos(np.atleast_1d(ts)).copy(); p[:, 2] += ZOFF; return p
def tilt(ts, ch): return np.clip((RUN.servo(np.atleast_1d(ts), ch) - 1100) * 0.1, -10, 90)   # degrees forward of straight up
def aspd(ts): return RUN.s('ARSP', 'Airspeed', np.atleast_1d(ts))
def alt(ts): return RUN.pos(np.atleast_1d(ts))[:, 2]
def pitch(ts): return RUN.s('ATT', 'Pitch', np.atleast_1d(ts))
def ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)

look.STYLES['park9c'] = dict(look.STYLES['day']); look.STYLES['park9c'].update(sun_e=38, sun_a=230)
sh = wii.WiiShort(NAME, 'park9c', hfov=0.84)
def body_cam(c_b, t_b, sm=9, ysm=31):
    """camera and target fixed to the aircraft's level heading (yaw only), so it rides along without rolling."""
    def f(ts):
        p = bp(ts); yaw = np.unwrap(RUN.rot(ts).as_euler('ZYX')[:, 0])
        yaw = kit.smooth(np.c_[yaw, yaw, yaw], ysm)[:, 0]; R = Rot.from_euler('z', yaw[:, None])
        n = len(ts); return kit.smooth(p + R.apply(np.tile(c_b, (n, 1))), sm), kit.smooth(p + R.apply(np.tile(t_b, (n, 1))), 3)
    return f
def low_follow(off, zmin, sm=21):
    """keeps a fixed world offset from the aircraft but never goes below zmin (starts on the grass)."""
    def f(ts):
        p = kit.smooth(bp(ts), 5); cam = kit.smooth(p + off, sm); cam[:, 2] = np.maximum(cam[:, 2], zmin)
        return kit.smooth(cam, 9), p + [0, 0, 0.1]
    return f
# 0 hook: the last swing forward, slow motion, beside the right nacelle
sh.add(Shot(s9.seg(T_AS - 0.3, T_FW + 0.9, 12, BEAT), body_cam([1.5, -2.5, 0.55], [0.30, -0.35, 0.10])))
# 1 VTOL takeoff: low on the grass, looking up
sh.add(Shot(s9.seg(T_ARM + 0.4, T_TR, 10, BEAT), low_follow([3.2, -4.2, -0.9], 0.6)))
# 2 transition: alongside, front left
sh.add(Shot(s9.seg(T_TR, T_AS - 0.3, 12, BEAT), body_cam([1.6, 3.4, 0.7], [0.0, 0.0, 0.1], sm=15)))
# 3 cruise: chase from behind and above
sh.add(Shot(s9.seg(T_FW + 0.9, T_BRK, 14, BEAT), body_cam([-3.6, 1.35, 1.0], [2.2, 0.0, 0.0], sm=3, ysm=7)))
# 4 airbrake: from the side, close
sh.add(Shot(s9.seg(T_BRK, T_BRK + 10.0, 12, BEAT), body_cam([0.4, -3.0, 0.4], [0.2, 0.0, 0.05], sm=15)))
# 5 hover home: chase, lower
sh.add(Shot(s9.seg(T_BRK + 10.0, T_DESC, 10, BEAT), body_cam([-2.5, -1.15, 0.6], [0.8, 0.0, -0.05], sm=5, ysm=9)))
# 6 descend and land: a ground camera by the pad, rising with it then settling
sh.add(Shot(s9.seg(T_DESC, T_HIT + 0.8, 14, BEAT), low_follow([3.0, -4.0, -0.8], 0.7, sm=31)))
# 7 on the pad: orbit
sh.add(Shot(s9.seg(T_HIT + 0.8, T_DIS + 0.5, 16, BEAT), s9.orbit(lambda ts: kit.smooth(bp(ts), 31), 3.5, 1.0, 250, 340, tz=0.1)))
TL = s9.Timeline(sh); print('starts', [round(x, 2) for x in TL.st], 'secs', round(sh.n / 30, 1))
SPDX = [s.segs[0][2] for s in sh.shots]

# ---------------- world ----------------
rng = np.random.default_rng(31); TREES = []
for k in range(420):
    x = rng.uniform(-260, 620); y = rng.uniform(-320, 720)
    if np.hypot(x, y) < 22: continue
    TREES.append([round(x, 1), round(y, 1), round(rng.uniform(1.0, 1.8), 2), 0 if k % 3 else 1])
CLOUDS = [[float(rng.uniform(-2500, 2500)), float(rng.uniform(-2500, 2500)), float(rng.uniform(260, 520)), float(rng.uniform(50, 110))] for _ in range(34)]
sh.world = wii.world('park9c', trees=TREES, clouds=CLOUDS)
sh.blobs = [dict(ent='tilt__base', r=0.75, op=0.45, fade=8)]
def pad():
    r = Rig('vtolpad', dict(pad=V.M((0.32, 0.34, 0.40), 0.55), ring=V.M((1.0, 0.82, 0.16), 0.4), h=V.M((0.98, 0.97, 0.95), 0.4)))
    def disc_(p): return SD.cyl(p, (0, 0, 0.01), 1.6, 0.012, rr=0.008)
    def ring(p): return np.maximum(SD.cyl(p, (0, 0, 0.03), 1.45, 0.012), 1.25 - np.hypot(p[..., 0], p[..., 1]))
    def hh(p):
        x, y = np.abs(p[..., 0]), np.abs(p[..., 1])
        d2 = np.minimum(np.maximum(np.abs(y - 0.36) - 0.09, x - 0.55), np.maximum(y - 0.36, x - 0.09))
        return np.maximum(d2, np.abs(p[..., 2] - 0.03) - 0.012)
    r.add('base', dict(pad=[SD.mesh(disc_, (-1.7, -1.7, -0.01), (1.7, 1.7, 0.04), 0.02)], ring=[SD.mesh(ring, (-1.55, -1.55, -0.01), (1.55, 1.55, 0.07), 0.01)],
                       h=[SD.mesh(hh, (-0.62, -0.52, -0.01), (0.62, 0.52, 0.07), 0.008)]))
    return r.save()
PAD = pad(); TR = toys.tiltrotor_wii()

ts = sh.all_ts(); n = len(ts)
SPD = np.concatenate([np.gradient(s.ts) * 30 for s in sh.shots])
P = bp(ts); Rb = RUN.rot(ts)
TILT = dict(tr=tilt(ts, 12), tl=tilt(ts, 13))
MOT = dict(tr=RUN.servo(ts, 5), bl=RUN.servo(ts, 6), tl=RUN.servo(ts, 7), br=RUN.servo(ts, 8))
ang, hide = {}, {}
spins = {}
for k, d in (('tr', -1), ('tl', 1), ('br', 1), ('bl', -1)):
    th = np.clip((MOT[k] - 1000) / 1000, 0, 1); on = th > 0.03
    rpm = np.where(on, 1500 + 7500 * th, 0.0)
    true = rpm / 60 * 2 * math.pi * SPD / 30; d_, ratio = V.apparent(true, SPD); spins[k] = d * np.cumsum(d_) + (sum(map(ord, k)) % 7) * 0.4
    hide['d' + k] = ~on | (ratio < 3.0) | (SPD < 0.6)
ang['pbr'] = spins['br']; ang['pbl'] = spins['bl']
ang['tr'] = np.radians(TILT['tr']); ang['tl'] = np.radians(TILT['tl'])
ents = TR.entries('tilt', P, Rb, ang=ang, hide=hide)
for k in ('tr', 'tl'):                                  # front props and blur discs ride the tilted nacelle
    pv = np.array(toys.TILT_PIV[k]); hb = np.array(toys.TILT_HUB[k])
    Rt = Rot.from_rotvec(np.radians(TILT[k])[:, None] * np.array([0, 1.0, 0])[None, :])
    hub = P + Rb.apply(pv + Rt.apply(np.tile(hb - pv, (n, 1))))
    for part, sp in (('p' + k, spins[k]), ('d' + k, np.zeros(n))):
        Rq = Rb * Rt * Rot.from_rotvec(np.c_[np.zeros(n), np.zeros(n), sp]); q = Rq.as_quat()
        pos = hub.copy()
        if part in hide: pos[np.asarray(hide[part], bool)] = (0, 0, -5000.0)
        ents[f'tilt__{part}'] = (pos, np.c_[q[:, 3], q[:, :3]])
ents['pad__base'] = (np.tile([0.0, 0.0, 0.0], (n, 1)), np.tile([1.0, 0, 0, 0], (n, 1)))
sh.render(TR.models('tilt') + PAD.models('pad'), ents)

# ---------------- graphics ----------------
def nac_tag(v, i, ts_, k, a, up=140, col=None):
    t = float(tilt([ts_], 12 if k == 'tr' else 13)[0])
    pv = np.array(toys.TILT_PIV[k]); w = bp([ts_])[0] + RUN.rot([ts_]).apply(pv + [0, 0, 0.12])[0]
    s9.tag3(v, sh, i, w, f'TILT {t:.0f}°', col or U.ORA, a, up=up, size=32)
def gauges(v, ts_, a, y=440, left='TILT'):
    sp = float(aspd([ts_])[0])
    if left == 'TILT':
        t = float(tilt([ts_], 12)[0]); U.gauge(v, 205, y, 110, max(t, 0), 0, 90, 'TILT', f'{t:.0f}°', U.ORA, a)
    elif left == 'PITCH':
        pt = float(pitch([ts_])[0]); U.gauge(v, 205, y, 110, max(pt, 0), 0, 30, 'NOSE UP', f'{pt:+.0f}°', U.RED, a)
    else:
        h = float(alt([ts_])[0]); U.gauge(v, 205, y, 110, h, 0, 60, 'HEIGHT', f'{h:.0f} m', U.GRN, a)
    U.gauge(v, W - 205, y, 110, sp, 0, 30, 'AIRSPEED', f'{sp:.0f} m/s', U.BLUE, a)
def spx(v, k, a, y=510): U.pill(v, f'{SPDX[k]:.1f}x speed' if SPDX[k] < 1.5 else f'{SPDX[k]:.0f}x speed', W / 2, y, U.SUB, a * 0.9, size=30)

def draw(i, sh):
    k, ts_, t, tl, L = TL.frame(i)
    img = sh.base(i); v = Vec(); st = TL.st
    a = fade_in(tl, 0.2, 0.3) * (1 - fade_in(tl, L - 0.3, 0.3))
    if k == 0:
        a0 = fade_in(tl, 0.3, 0.2) * (1 - fade_in(tl, L - 0.3, 0.3))
        U.title(v, 'DRONE TO PLANE', None, a0, col=U.BLUE, size=100)
        U.pill(v, 'its front motors swing forward. slow motion', W / 2, 525, U.BLUE, fade_in(tl, 0.7, 0.2) * (1 - fade_in(tl, L - 0.3, 0.3)), size=36)
        nac_tag(v, i, ts_, 'tr', fade_in(tl, 1.2, 0.3) * (1 - fade_in(tl, L - 0.3, 0.3)), up=170)
        U.caption(v, 'Back motors switch off', t, TL.at(0, T_FW - 0.4), st[1] - 0.1, hl={'off': U.RED})
    if k == 1:
        gauges(v, ts_, a, left='HEIGHT'); spx(v, 1, a, y=650)
        U.badge(v, 'VTOL TAKEOFF', W / 2, U.TOP_Y - 90, U.GRN, a)
        U.caption(v, 'Takes off like a quadcopter. 4 motors up', t, st[1] + 0.3, st[2] - 0.1, size=54, hl={'quadcopter.': U.GRN})
    if k == 2:
        gauges(v, ts_, a); spx(v, 2, a, y=650)
        nac_tag(v, i, ts_, 'tl', a, up=150)
        U.caption(v, 'Front motors tip to 45°. It speeds up', t, st[2] + 0.3, TL.at(2, T_TR + 6.0), hl={'45°.': U.ORA})
        U.caption(v, 'At 18 m/s the wing can carry it', t, TL.at(2, T_TR + 6.2), st[3] - 0.1, hl={'18': U.BLUE, 'wing': U.BLUE})
    if k == 3:
        gauges(v, ts_, a); spx(v, 3, a, y=650)
        U.caption(v, 'Now it flies as a plane at 27 m/s', t, st[3] + 0.3, st[3] + 3.4, hl={'plane': U.BLUE, '27': U.BLUE})
        U.caption(v, 'Front motors push. The wing lifts', t, st[3] + 3.6, st[4] - 0.1, hl={'push.': U.ORA, 'lifts': U.BLUE})
    if k == 4:
        gauges(v, ts_, a, left='PITCH'); spx(v, 4, a, y=650)
        nac_tag(v, i, ts_, 'tr', a * (1 - fade_in(tl, 2.4, 0.3)), up=150)
        U.caption(v, 'To land, the motors swing back up', t, st[4] + 0.3, st[4] + 2.9, hl={'up': U.ORA})
        U.caption(v, 'The nose pitches up 21° to brake', t, st[4] + 3.1, st[5] - 0.1, hl={'21°': U.RED})
    if k == 5:
        gauges(v, ts_, a, left='HEIGHT'); spx(v, 5, a, y=650)
        U.caption(v, 'It stops 150 m off and hovers home at 5 m/s', t, st[5] + 0.3, st[6] - 0.1, size=54, hl={'hovers': U.GRN})
    if k == 6:
        gauges(v, ts_, a, left='HEIGHT'); spx(v, 6, a, y=650)
        U.caption(v, 'Straight down onto the pad', t, st[6] + 0.3, TL.at(6, T_HIT - 4.0), hl={'pad': U.GRN})
        U.caption(v, 'Touchdown at 0.5 m/s', t, TL.at(6, T_HIT - 3.8), st[7] - 0.1, size=64, hl={'0.5': U.GRN})
    if k == 7:
        ac = fade_in(tl, 0.3, 0.3) * (1 - fade_in(tl, 4.9, 0.3))
        U.code_card(v, ['Q_ENABLE = 1', 'Q_TILT_ENABLE = 1', 'Q_TILT_MASK = 5     # motors 1 and 3 tilt', 'Q_TILT_TYPE = 2     # vectored yaw'],
                    x=60, y=330, a=ac, size=28, hl={2: U.ORA}, title='ArduPlane QuadPlane parameters')
        U.caption(v, 'One bitmask picks which motors swing', t, st[7] + 0.5, st[7] + 4.9, size=56, hl={'swing': U.ORA})
        U.credit(v, [('Tiltrotor support in ArduPlane:', 28, U.INK), ('Andrew Tridgell, 2016', 28, U.INK)], fade_in(tl, 5.1, 0.4), y=330)
        U.endcard(v, fade_in(tl, 5.5, 0.4), l2='Real ArduPlane SITL tiltrotor flight. Drawn with three.js.')
    v.over(img); return img

if os.environ.get('CONTACT'):
    fr = [int(x) for x in os.environ['CONTACT'].split(',')]
    kit.contact(sh, draw, frames=fr, path=f'/tmp/{NAME}.jpg', cols=4, wd=270); U.report(NAME); sys.exit()
sh.compose(draw); U.report(NAME)

# ---------------- music: a small toy orchestra in D, 128 bpm (original) ----------------
# strings and horns, timpani, glock. Quiet build on the takeoff, a lift on the transition, full on the cruise,
# a held breath on the brake, home on the landing.
def score(dur):
    s = Mu.Song(BPM, 'D', False)
    stg = s.part('strings', 48, vol=86, pan=50, rev=70); hn = s.part('horns', 60, vol=84, pan=70, rev=60)
    br = s.part('brass', 61, vol=82, pan=60, rev=50); gl = s.part('glock', 9, vol=78, pan=90, rev=60)
    bs = s.part('bass', 33, vol=96, pan=64, rev=20); tim = s.part('timp', 47, vol=100, pan=64, rev=50)
    dr = s.drums(Mu.KIT_STANDARD, vol=90, rev=30)
    Bb = [int(round(x / BEAT)) for x in TL.st] + [int(round(dur / BEAT))]
    prog = [(38, [62, 66, 69]), (35, [59, 62, 66]), (43, [62, 67, 71]), (45, [61, 64, 69])]
    def ch(b): return prog[(b // 4) % 4]
    def pad(b0, b1, vel=70):
        for b in range(b0, b1, 4): r, c = ch(b); stg.chord(b, min(4, b1 - b) - 0.1, c, vel); bs.n(b, min(4, b1 - b) - 0.2, r, vel + 10)
    def drive(b0, b1, vel=86):
        for b in range(b0, b1):
            r, c = ch(b); bs.n(b, 0.4, r, vel); bs.n(b + 0.5, 0.4, r + 12 if b % 2 else r, vel - 12)
            dr.n(b, 0.1, Mu.KICK if b % 2 == 0 else Mu.SNARE, vel); dr.n(b + 0.5, 0.1, Mu.HHC, vel - 26)
            if b % 4 == 0: stg.chord(b, 3.8, c, vel - 18)
    THEME = [(0, 74, 1), (1, 76, 0.5), (1.5, 78, 0.5), (2, 81, 1.5), (4, 79, 1), (5, 78, 0.5), (5.5, 76, 0.5), (6, 74, 2)]
    def theme(part, b0, vel=86, o=0):
        for x, p_, d in THEME: part.n(b0 + x, d * 0.9, p_ + o, vel)
    # 0 hook: held chord, rising glock as the motors swing, a timpani hit when the back motors stop
    stg.chord(Bb[0], Bb[1] - Bb[0] - 0.5, [62, 66, 69, 74], 66); bs.n(Bb[0], Bb[1] - Bb[0] - 0.5, 38, 70)
    for j, p_ in enumerate((74, 78, 81, 86, 90)): gl.n(Bb[0] + 4 + j * 0.75, 0.8, p_, 72 + 3 * j)
    bfw = int(round(TL.at(0, T_FW) / BEAT)); tim.n(bfw, 1.5, 38, 110); dr.n(bfw, 1, Mu.CRASH, 86); hn.chord(bfw, 2.5, [62, 66, 69], 80)
    # 1 takeoff: quiet pulse, building
    pad(Bb[1], Bb[2], 62)
    for b in range(Bb[1], Bb[2]): tim.n(b, 0.3, 38, 50 + 4 * (b - Bb[1]))
    # 2 transition: horns enter, drums half time
    pad(Bb[2], Bb[3], 72); theme(hn, Bb[2] + 2, 80)
    for b in range(Bb[2], Bb[3], 2): dr.n(b, 0.1, Mu.KICK, 80); dr.n(b + 1, 0.1, Mu.SNARE, 70)
    # 3 cruise: full band, theme on brass then up an octave on strings
    dr.n(Bb[3], 1, Mu.CRASH, 96); tim.n(Bb[3], 1, 38, 108)
    drive(Bb[3], Bb[4], 92); theme(br, Bb[3] + 1, 92); theme(stg, Bb[3] + 9, 84, 12)
    # 4 airbrake: drop out, held horns, timpani roll
    hn.chord(Bb[4], Bb[5] - Bb[4] - 0.5, [57, 61, 64, 69], 74); bs.n(Bb[4], Bb[5] - Bb[4] - 0.5, 33, 70)
    for b in np.arange(Bb[4], Bb[5], 0.25): tim.n(float(b), 0.2, 33, int(40 + 30 * (b - Bb[4]) / (Bb[5] - Bb[4])))
    # 5 hover home: light pulse, glock theme
    pad(Bb[5], Bb[6], 66); theme(gl, Bb[5] + 2, 76, 12)
    for b in range(Bb[5], Bb[6]): dr.n(b + 0.5, 0.1, Mu.HHC, 54)
    # 6 descend: strings settle, theme on horns
    pad(Bb[6], Bb[7], 70); theme(hn, Bb[6] + 4, 80)
    for b in range(Bb[6], Bb[7], 2): dr.n(b, 0.1, Mu.KICK, 70)
    bt = int(round(TL.at(6, T_HIT) / BEAT)); tim.n(bt, 1, 38, 96); gl.n(bt, 2, 86, 80)
    # 7 end: theme once more, out on D
    drive(Bb[7], Bb[8] - 6, 78); theme(br, Bb[7] + 2, 86)
    end = Bb[8] - 5
    stg.chord(end, 4, [50, 62, 66, 69, 74], 86); hn.chord(end, 4, [62, 66, 69], 84); bs.n(end, 4, 38, 100)
    tim.n(end, 1, 38, 110); dr.n(end, 1, Mu.CRASH, 90); gl.n(end, 3, 86, 80)
    return s.render(dur)

dur = sh.n / 30; mus = score(dur)
# motor hum: louder close up, pitch follows the lift motor outputs
cam, _ = sh.all_cam(); near = np.linalg.norm(cam - P, axis=1)
thr = np.clip((np.mean([MOT[k] for k in MOT], axis=0) - 1000) / 1000, 0, 1)
lvl = np.clip(2.5 / np.maximum(near, 1.5), 0, 1) * np.clip(thr * 2.0, 0, 1)
f = s9.per_sample(dur, 140 + 220 * thr); lv = s9.per_sample(dur, lvl)
hum = s9.tone_layer(len(f), f, lv, harm=4, seed=8, hiss=0.5, band=(500, 2500)) * 0.035
s9.finish(sh, mus, hum)
