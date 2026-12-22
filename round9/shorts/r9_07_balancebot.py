"""Round 9, short 7: a balance bot. On two wheels the speed controller can't just drive the wheels: ArduRover turns
its throttle into a lean (Rover/balance_bot.cpp: demanded pitch = -throttle * BAL_PITCH_MAX), and the pitch loop then
drives the wheels to hold that lean. So to go it tips forward, and to stop it tips back.
Real run: ArduRover 4.7.3 SITL 'balancebot' (flights/fly_balancebot.py): a 6-gate slalom at 0.8 m/s, a sprint at
1.4, a tight turn at 0.6, home at 1.2.
From the log: position, attitude (ATT pitch, the real lean, drawn on the model as is), wheel outputs (RCOU C1, C3).
The on-screen lean guide is drawn 5x so a 2 degree lean shows; the model itself leans the true amount.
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

NAME = 'r9_07_balancebot'
RUN = s9.Run('balancebot')
T_ARM = RUN.t('Throttle armed'); T_END = RUN.t('Mission Complete')
BPM = 120; BEAT = 60 / BPM
RW = 0.05                                               # wheel radius (SIM_BalanceBot r_w)
def bp(ts): p = RUN.pos(np.atleast_1d(ts)).copy(); p[:, 2] = RW + 0.03; return p   # path strips sit 3 cm up
def gp(ts): p = RUN.pos(np.atleast_1d(ts)).copy(); p[:, 2] = 0.0; return p
def spd(ts): return np.linalg.norm(RUN.vel(np.atleast_1d(ts), dt=0.08)[:, :2], axis=1)
def lean(ts): return -RUN.s('ATT', 'Pitch', ts)              # + = tipped forward
def ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
GATES = [(0.0, y) for y in (12.0, 16.0, 20.0, 24.0, 28.0)]
FAR = (3.3, 48.6); HOME = (3.0, 4.0)

look.STYLES['park9b'] = dict(look.STYLES['day']); look.STYLES['park9b'].update(sun_e=40, sun_a=240)
sh = wii.WiiShort(NAME, 'park9b', hfov=0.84)
def side(dx, dy, dz, tz=0.12, sm=9):
    def f(ts):
        p = kit.smooth(bp(ts), sm); return kit.smooth(p + [dx, dy, dz], sm), p + [0, 0.03, tz]
    return f
# 0 hook: the start in slow motion, from its right side: it tips forward, then rolls
sh.add(Shot(s9.seg(40.3, 42.6, 12, BEAT), side(0.78, 0.18, 0.10)))
# 1 slalom, sped up: behind and above
def c1(ts):
    n = len(ts); s = np.linspace(0, 1, n); p = kit.smooth(bp(ts), 21)
    cam = np.c_[p[:, 0] * 0.5 + 0.5 - 1.0 * s, p[:, 1] - 1.55, np.full(n, 0.55 - 0.15 * s)]
    return kit.smooth(cam, 31), np.c_[p[:, 0] * 0.7, p[:, 1] + 0.9, np.full(n, 0.12)]
sh.add(Shot(s9.seg(46.0, 89.4, 14, BEAT), c1))
# 2 speeding up, slow motion, from its left
sh.add(Shot(s9.seg(89.6, 91.8, 12, BEAT), side(-0.80, 0.30, 0.10)))
# 3 the sprint: just ahead of it, low, looking back
def c3(ts):
    n = len(ts); s = ease(np.linspace(0, 1, n)); p = kit.smooth(bp(ts), 21)
    return kit.smooth(p + np.c_[0.38 - 0.1 * s, 0.95 - 0.15 * s, 0.15 + 0 * s], 21), p + [0, 0, 0.11]
sh.add(Shot(s9.seg(92.0, 102.0, 10, BEAT), c3))
# 4 braking, slow motion, from its right
sh.add(Shot(s9.seg(102.2, 104.2, 12, BEAT), side(0.82, -0.05, 0.10)))
# 5 round the far cone, from above the turn
sh.add(Shot(s9.seg(104.2, 121.0, 10, BEAT), s9.orbit(lambda ts: kit.smooth(bp(ts), 31), 1.35, 0.42, 200, 20, tz=0.08)))
# 6 home: a chase
sh.add(Shot(s9.seg(121.0, 158.6, 12, BEAT), s9.chase(RUN, 1.25, 0.45, side=0.4, sm=21, ahead=0.6, lift=0.0, pfn=bp)))
# 7 stopped: orbit
sh.add(Shot(s9.seg(158.6, 172.0, 16, BEAT), s9.orbit(lambda ts: kit.smooth(bp(ts), 31), 0.95, 0.22, 230, 330, tz=0.09)))
TL = s9.Timeline(sh); print('starts', [round(x, 2) for x in TL.st], 'secs', round(sh.n / 30, 1))
SPDX = [s.segs[0][2] for s in sh.shots]

# ---------------- world: a park path, cones, a home flag ----------------
rng = np.random.default_rng(21); TREES = []
for k in range(170):
    x = rng.uniform(-90, 90); y = rng.uniform(-60, 140)
    if abs(x - 2.2) < 10 or (abs(x - 2.2) < 18 and -8 < y < 62): continue
    TREES.append([round(x, 1), round(y, 1), round(rng.uniform(0.9, 1.5), 2), 0 if k % 3 else 1])
CLOUDS = [[float(rng.uniform(-2500, 2500)), float(rng.uniform(-2500, 2500)), float(rng.uniform(380, 700)), float(rng.uniform(50, 110))] for _ in range(26)]
# a dirt track along the route it really drove, plus a pad at the start
_tq = np.r_[np.arange(40.0, 158.0, 1.2), 158.0]; _pq = RUN.pos(_tq)[:, :2]
def _strip(a, b, w=1.5, ext=0.6):                     # stretched a little past each end so bends leave no notch
    d = b - a; L = np.linalg.norm(d)
    if L < 0.05: return None
    u = d / L; a = a - u * ext; b = b + u * ext
    return dict(x0=float(a[0]), y0=float(a[1]), x1=float(b[0]), y1=float(b[1]), w=w, col=[0.80, 0.66, 0.46])
PATHS = [x for x in (_strip(a, b) for a, b in zip(_pq[:-1], _pq[1:])) if x]
PATHS += [dict(x0=1.5, y0=-1.5, x1=1.5, y1=5.5, w=6.0, col=[0.84, 0.72, 0.52])]
sh.world = wii.world('park9b', trees=TREES, clouds=CLOUDS, ground=dict(paths=PATHS))
sh.blobs = [dict(ent='bot__base', r=0.10, op=0.5, fade=3)]
def cone(tag, col):
    r = Rig(tag, dict(ora=V.M(col, 0.3, 0.0, 0.8), white=V.M((0.98, 0.97, 0.95), 0.3), base=V.M((0.25, 0.26, 0.30), 0.5)))
    def body(p): return SD.round_cone(p, (0, 0, 0.02), (0, 0, 0.22), 0.06, 0.012)
    r.add('base', dict(ora=[SD.mesh(body, (-0.08, -0.08, 0.0), (0.08, 0.08, 0.24), 0.004)],
                       white=[SD.mesh(lambda p: np.maximum(body(p) - 0.0025, np.abs(p[..., 2] - 0.12) - 0.022), (-0.08, -0.08, 0.06), (0.08, 0.08, 0.18), 0.004)],
                       base=[SD.mesh(lambda p: SD.round_box(p, (0, 0, 0.01), (0.085, 0.085, 0.01), 0.006), (-0.1, -0.1, -0.01), (0.1, 0.1, 0.03), 0.004)]))
    return r.save()
def flag():
    r = Rig('homeflag', dict(pole=V.M((0.92, 0.93, 0.95), 0.3, 0.3), flag=V.M((0.30, 0.80, 0.36), 0.5), base=V.M((0.25, 0.26, 0.30), 0.5)))
    r.add('base', dict(pole=[SD.mesh(lambda p: SD.capsule(p, (0, 0, 0.02), (0, 0, 0.55), 0.008), (-0.02, -0.02, 0.0), (0.02, 0.02, 0.57), 0.003)],
                       flag=[SD.mesh(lambda p: SD.slab(SD.poly2d(p[..., 0], p[..., 2], [(0.0, 0.40), (0.0, 0.54), (0.18, 0.47)]), p[..., 1], 0.004, 0.003), (-0.01, -0.01, 0.38), (0.2, 0.01, 0.56), 0.003)],
                       base=[SD.mesh(lambda p: SD.cyl(p, (0, 0, 0.01), 0.05, 0.01, rr=0.005), (-0.06, -0.06, -0.01), (0.06, 0.06, 0.03), 0.003)]))
    return r.save()
CONE = cone('cone_s', (1.0, 0.45, 0.12)); CONE_B = cone('cone_b', (0.25, 0.55, 1.0)); FLAG = flag(); BOT = toys.balancebot_wii()

ts = sh.all_ts(); n = len(ts)
SPD = np.concatenate([np.gradient(s.ts) * 30 for s in sh.shots])
P = bp(ts); Rb = RUN.rot(ts)
# wheels: each turns by its own ground distance; the skid turn rate splits them (wheel base 0.15 m in SIM_BalanceBot)
fw = Rb.apply(np.tile([1.0, 0, 0], (n, 1))); fw[:, 2] = 0
d = np.zeros(n); d[1:] = (np.diff(gp(ts), axis=0)[:, :2] * fw[1:, :2]).sum(1)
yaw = np.unwrap(Rb.as_euler('ZYX')[:, 0]); dyaw = np.r_[0, np.diff(yaw)]
dl = d - dyaw * 0.075; dr = d + dyaw * 0.075
wl = np.cumsum(dl) / RW; wr = np.cumsum(dr) / RW
ents = BOT.entries('bot', P, Rb, ang=dict(wl=wl, wr=wr))
def static(tag, xy, z=0.0, yaw_=0.0):
    q = Rot.from_euler('z', yaw_).as_quat()
    ents[f'{tag}__base'] = (np.c_[np.full(n, xy[0]), np.full(n, xy[1]), np.full(n, z)], np.tile([q[3], q[0], q[1], q[2]], (n, 1)))
models = BOT.models('bot') + FLAG.models('flag') + CONE_B.models('cfar')
for j, g in enumerate(GATES): static(f'c{j}', g, 0.03, 0.4 * j); models += CONE.models(f'c{j}')
static('cfar', FAR, 0.03); static('flag', (HOME[0] + 0.35, HOME[1] + 0.2), 0.03, 1.2)
sh.render(models, ents)

# ---------------- graphics ----------------
def lean_guide(v, i, ts_, a, k=5.0):
    """the true vertical (dashed) and the lean drawn k times bigger, from the axle."""
    A = bp([ts_])[0]; R = RUN.rot([ts_]); f = R.apply([1.0, 0, 0])[0]; f[2] = 0; f /= np.linalg.norm(f) + 1e-9
    th = math.radians(float(lean([ts_])[0])) * k
    top = A + 0.34 * (np.array([0, 0, 1.0]) * math.cos(th) + f * math.sin(th))
    u, ok = s9.proj(sh, i, [A, A + [0, 0, 0.36], top])
    if not ok.all(): return
    for s in np.arange(0, 1, 0.16):
        v.line([tuple(u[0][:2] + (u[1][:2] - u[0][:2]) * s), tuple(u[0][:2] + (u[1][:2] - u[0][:2]) * (s + 0.09))], U.WH, w=6, a=a * 0.9)
    v.line([tuple(u[0][:2]), tuple(u[2][:2])], U.ORA, w=10, a=a)
    v.circle(tuple(u[2][:2]), 12, U.ORA, a, fill=True)
def gauges(v, ts_, a, y=440):
    sp = float(spd([ts_])[0]); ln = float(lean([ts_])[0])
    U.gauge(v, 205, y, 110, sp, 0, 1.6, 'SPEED', f'{sp:.1f}', U.BLUE, a)
    U.gauge(v, W - 205, y, 110, abs(ln), 0, 5.0, 'LEAN FWD' if ln >= 0 else 'LEAN BACK', f'{ln:+.1f}°', U.ORA if ln >= 0 else U.RED, a)
def guide_pill(v, a, y=650): U.pill(v, 'lean guide drawn 5x', W / 2, y, U.SUB, a * 0.9, size=30)

def draw(i, sh):
    k, ts_, t, tl, L = TL.frame(i)
    img = sh.base(i); v = Vec(); st = TL.st
    if k == 0:
        a = fade_in(tl, 0.3, 0.2) * (1 - fade_in(tl, L - 0.3, 0.3))
        U.title(v, 'TO GO, IT FALLS', None, a, col=U.ORA, size=104)
        U.pill(v, 'a robot on 2 wheels, slow motion', W / 2, 525, U.ORA, fade_in(tl, 0.7, 0.2) * (1 - fade_in(tl, L - 0.3, 0.3)), size=38)
        lean_guide(v, i, ts_, fade_in(tl, 1.4, 0.3) * (1 - fade_in(tl, L - 0.3, 0.3)))
        guide_pill(v, fade_in(tl, 1.4, 0.3) * (1 - fade_in(tl, L - 0.3, 0.3)), y=1300)
    if k == 1:
        a = fade_in(tl, 0.2, 0.3) * (1 - fade_in(tl, L - 0.3, 0.3))
        U.pill(v, f'{SPDX[1]:.0f}x speed', W / 2, 510, U.SUB, a * 0.9, size=30)
        U.badge(v, 'SLALOM  0.8 m/s', W / 2, U.TOP_Y, U.BLUE, a)
        U.caption(v, 'ArduRover, but the rover is an upside-down pendulum', t, st[1] + 0.2, st[1] + 3.4, size=52, hl={'upside-down': U.ORA})
        U.caption(v, 'Stop balancing and it face-plants', t, st[1] + 3.6, st[2] - 0.1, hl={'face-plants': U.RED})
    if k in (2, 4):
        a = fade_in(tl, 0.2, 0.3) * (1 - fade_in(tl, L - 0.3, 0.3))
        gauges(v, ts_, a); lean_guide(v, i, ts_, a); guide_pill(v, a)
        U.pill(v, 'slow motion', W / 2, 1180, U.SUB, a * 0.9, size=30)
        if k == 2:
            U.caption(v, 'Faster? First it tips forward', t, st[2] + 0.3, st[2] + 3.0, hl={'forward': U.ORA})
            U.caption(v, 'Then the wheels race to catch it', t, st[2] + 3.2, st[3] - 0.1, hl={'catch': U.BLUE})
        else:
            U.caption(v, 'To stop, it has to tip back', t, st[4] + 0.3, st[4] + 3.0, hl={'back': U.RED})
            U.caption(v, 'The wheels push ahead to get under it', t, st[4] + 3.2, st[5] - 0.1, hl={'ahead': U.BLUE})
    if k == 3:
        a = fade_in(tl, 0.2, 0.3) * (1 - fade_in(tl, L - 0.3, 0.3))
        gauges(v, ts_, a)
        U.caption(v, '1.4 m/s, leaning about 0°', t, st[3] + 0.3, st[4] - 0.1, hl={'1.4': U.BLUE, '0°': U.ORA})
    if k == 5:
        a = fade_in(tl, 0.2, 0.3) * (1 - fade_in(tl, L - 0.3, 0.3))
        U.pill(v, f'{SPDX[5]:.0f}x speed', W / 2, 510, U.SUB, a * 0.9, size=30)
        U.caption(v, 'Steady speed needs no lean. Only changes do', t, st[5] + 0.3, st[6] - 0.1, size=54, hl={'changes': U.ORA})
    if k == 6:
        a = fade_in(tl, 0.2, 0.3) * (1 - fade_in(tl, L - 0.3, 0.3))
        U.pill(v, f'{SPDX[6]:.0f}x speed', W / 2, 510, U.SUB, a * 0.9, size=30)
        U.caption(v, 'Home at 1.2 m/s, one last lean back to park', t, st[6] + 0.3, st[7] - 0.1, size=54, hl={'back': U.RED})
    if k == 7:
        a = fade_in(tl, 0.3, 0.3) * (1 - fade_in(tl, 5.0, 0.3))
        U.code_card(v, ['demanded_pitch =', '    radians(-throttle * 0.01f * bal_pitch_max)', '    + radians(bal_pitch_trim);'],
                    x=50, y=300, a=a, size=27, hl={1: U.ORA}, title='ArduPilot  Rover/balance_bot.cpp')
        U.caption(v, 'The throttle never drives the wheels. It asks for a lean', t, st[7] + 0.5, st[7] + 4.9, size=52, hl={'lean': U.ORA})
        U.credit(v, [('Balance bot support and simulator:', 28, U.INK), ('Ebin Philip, Google Summer of Code 2018', 28, U.INK)], fade_in(tl, 5.2, 0.4), y=330)
        U.endcard(v, fade_in(tl, 5.6, 0.4), l2='Real ArduRover SITL balance bot run. Drawn with three.js.')
    v.over(img); return img

if os.environ.get('CONTACT'):
    fr = [int(x) for x in os.environ['CONTACT'].split(',')]
    kit.contact(sh, draw, frames=fr, path=f'/tmp/{NAME}.jpg', cols=4, wd=270); U.report(NAME); sys.exit()
sh.compose(draw); U.report(NAME)

# ---------------- music: bouncy toy robot funk in G, 120 bpm (original) ----------------
# clavinet and slap bass, a square-wave lead, glock blips on each gate; the band drops out in the slow-motion shots.
def score(dur):
    s = Mu.Song(BPM, 'G', False)
    cl = s.part('clav', 7, vol=84, pan=40, rev=25); sb = s.part('slap', 36, vol=100, pan=60, rev=15)
    ld = s.part('square', 80, vol=70, pan=80, rev=40); gl = s.part('glock', 9, vol=80, pan=90, rev=55)
    pd = s.part('pad', 89, vol=70, pan=64, rev=70); dr = s.drums(Mu.KIT_STANDARD, vol=96, rev=20)
    Bb = [int(round(x / BEAT)) for x in TL.st] + [int(round(dur / BEAT))]
    prog = [(43, [67, 71, 74]), (40, [64, 67, 71]), (36, [64, 67, 72]), (38, [66, 69, 74])]
    def ch(b): return prog[(b // 4) % 4]
    def groove(b0, b1, vel=88):
        for b in range(b0, b1):
            r, c = ch(b)
            sb.n(b, 0.3, r, vel); sb.n(b + 0.75, 0.2, r + 12, vel - 14)
            if b % 2 == 1: sb.n(b + 0.5, 0.2, r + 10, vel - 20)
            cl.chord(b + 0.5, 0.2, c, vel - 18)
            dr.n(b, 0.1, Mu.KICK if b % 2 == 0 else Mu.SNARE, vel); dr.n(b + 0.5, 0.1, Mu.HHC, vel - 24)
    LEAD = [(0, 74, 0.5), (0.5, 76, 0.5), (1, 79, 1), (2.5, 76, 0.5), (3, 74, 1), (4, 71, 0.5), (4.5, 74, 0.5), (5, 76, 1.5), (7, 74, 1)]
    def lead(b0, vel=80, o=0):
        for x, p_, d in LEAD: ld.n(b0 + x, d * 0.85, p_ + o, vel)
    def hush(b0, b1):                                   # slow motion: pad and a held bass, a tick per beat
        pd.chord(b0, b1 - b0 - 0.5, [55, 62, 67, 71], 64); sb.n(b0, b1 - b0 - 0.5, 31, 70)
        for b in range(b0, b1): dr.n(b, 0.1, Mu.RIM if b % 2 else Mu.HHC, 56)
    # 0 hook: hush, a rising blip as it tips
    hush(Bb[0], Bb[1])
    for j, p_ in enumerate((67, 71, 74, 79)): gl.n(Bb[0] + 5 + j * 0.5, 0.6, p_ + 12, 74 + 4 * j)
    # 1 slalom: groove in, lead, a glock blip per gate
    groove(Bb[1], Bb[2]); lead(Bb[1] + 4); lead(Bb[1] + 10, 78, 12)
    tq = np.arange(46.0, 89.4, 0.05); pq = RUN.pos(tq)
    for gx, gy in GATES:
        tt = tq[np.argmin(np.abs(pq[:, 1] - gy))]; gl.n(TL.at(1, tt) / BEAT, 0.8, 86, 84)
    # 2 slow motion: hush
    hush(Bb[2], Bb[3])
    # 3 sprint: groove harder
    groove(Bb[3], Bb[4], 96); lead(Bb[3] + 1, 86, 12); dr.n(Bb[3], 1, Mu.CRASH, 90)
    # 4 slow motion brake
    hush(Bb[4], Bb[5])
    # 5, 6: groove, lead
    groove(Bb[5], Bb[7], 90); lead(Bb[5] + 2); lead(Bb[6] + 2, 82, 12)
    # 7 end: groove thins, out on G
    groove(Bb[7], Bb[8] - 8, 78)
    end = Bb[8] - 6
    for o, p_ in [(0, 74), (0.5, 76), (1, 78), (1.5, 79)]: ld.n(end - 2 + o, 0.4, p_, 82)
    sb.n(end, 1, 31, 104); cl.chord(end, 1.5, [67, 71, 74, 78], 86); gl.n(end, 3, 91, 80); pd.chord(end, 4, [55, 62, 67, 71], 70); dr.n(end, 1, Mu.CRASH, 84)
    return s.render(dur)

dur = sh.n / 30; mus = score(dur)
# wheel whirr when the camera is close
cam, _ = sh.all_cam(); near = np.linalg.norm(cam - P, axis=1)
lvl = np.clip(0.9 / np.maximum(near, 0.8), 0, 1) * np.clip(spd(ts) / 1.4, 0, 1)
f = s9.per_sample(dur, 180 + 260 * np.clip(spd(ts) / 1.4, 0, 1)); lv = s9.per_sample(dur, lvl)
whirr = s9.tone_layer(len(f), f, lv, harm=3, seed=4, hiss=0.3, band=(800, 3000)) * 0.02
s9.finish(sh, mus, whirr)
