"""Round 9, short 5: a blimp with no propellers. ArduPilot's Blimp firmware swims it with four flapping fins.
Real run: Blimp 4.7 SITL 'Blimp' (flights/fly_blimp.py), LOITER with SIMPLE_MODE: climb to 1.6 m, a 3.4 m square
on the sticks, a turn on the spot, down.
From the log: position and attitude, and each fin's beat (FINO: amplitude and offset). The fins are drawn the way
Fins.cpp drives them: angle = (amp * cos(2 pi * FINS_FREQ_HZ * t) + offset) * 45 deg + 13.5 deg, at 3 beats a second.
In sped-up shots the fins keep beating at 3 a second of screen time (amplitude and offset still from the log).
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

NAME = 'r9_05_blimp'
RUN = s9.Run('blimp', extra=('FINO', 'FINI'))
T0 = RUN.t('Arming motors')
BPM = 96; BEAT = 60 / BPM
ZOFF = 0.32                                              # log height is the c.g. over home; the pod rests on the mat
FREQ = 3.0
def bp(ts): p = RUN.pos(np.atleast_1d(ts)).copy(); p[:, 2] += ZOFF; return p
def amp(ts, f): return RUN.s('FINO', f'F{f + 1}A', ts)
def off(ts, f): return RUN.s('FINO', f'F{f + 1}O', ts)
def ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
FIN_NAME = ['TAIL FIN', 'CHIN FIN', 'RIGHT FIN', 'LEFT FIN']
FIN_PT = [(-0.58, 0, 0.0), (0.34, 0, -0.29), (0.02, -0.33, -0.04), (0.02, 0.33, -0.04)]
CORNERS = np.array([[0.0, 0.0], [0.0, 3.40], [3.36, 3.37], [3.31, 0.0]])
LEGS = [(79.0, 102.0), (108.0, 132.0), (140.0, 163.0), (170.0, 194.0)]

look.STYLES['park9'] = dict(look.STYLES['day']); look.STYLES['park9'].update(sun_e=42, sun_a=215)
sh = wii.WiiShort(NAME, 'park9', hfov=0.84)
# 0 hook: first side of the square in slow motion, close on the face; the tail beats
def c0(ts):
    n = len(ts); s = ease(np.linspace(0, 1, n)); p = kit.smooth(bp(ts), 9)
    return kit.smooth(p + np.c_[1.15 - 0.25 * s, 1.05 - 0.75 * s, 0.12 + 0.06 * s], 9), p + [0, -0.12, -0.02]
sh.add(Shot(s9.seg(84.0, 86.4, 12, BEAT), c0))
# 1 take-off: low, from the grass, rising with it
def c1(ts):
    n = len(ts); s = ease(np.linspace(0, 1, n)); p = kit.smooth(bp(ts), 21)
    cam = np.c_[1.7 - 0.3 * s, -1.9 + 0.2 * s, 0.25 + p[:, 2] * 0.75]
    return kit.smooth(cam, 21), p + [0, 0, -0.05]
sh.add(Shot(s9.seg(50.0, 72.0, 10, BEAT), c1))
# 2 forward (north): alongside to the east, the tail doing the work
def c2(ts):
    n = len(ts); s = np.linspace(0, 1, n); p = kit.smooth(bp(ts), 21)
    return kit.smooth(p + np.c_[2.1 - 0.3 * s, -0.9 + 0.5 * s, 0.35 + 0 * s], 21), p + [0, 0.15, -0.05]
sh.add(Shot(s9.seg(79.0, 102.0, 12, BEAT), c2))
# 3 right (east) with the nose still north: from the south-west, so the left fin and the tail both show
def c3(ts):
    n = len(ts); s = np.linspace(0, 1, n); p = kit.smooth(bp(ts), 21)
    return kit.smooth(p + np.c_[-1.6 + 0.4 * s, -1.9 + 0 * s, 0.6 + 0 * s], 21), p + [0.35, 0, -0.05]
sh.add(Shot(s9.seg(108.0, 132.0, 10, BEAT), c3))
# 4 back and left: high over the square
CAM4 = np.array([1.7, -2.2, 7.2])
sh.add(Shot(s9.seg(140.0, 194.0, 12, BEAT), s9.fixed(CAM4, lambda ts: np.tile([1.7, 0.95, 0.6], (len(ts), 1)) * 0.75 + bp(ts) * 0.25, sm=31)))
# 5 the turn on the spot: close, a little above
def c5(ts):
    n = len(ts); s = ease(np.linspace(0, 1, n)); p = kit.smooth(bp(ts), 31)
    a = np.radians(60 - 40 * s)
    return np.c_[p[:, 0] + 2.0 * np.cos(a), p[:, 1] + 2.0 * np.sin(a), p[:, 2] + 0.75], p + [0, 0, -0.08]
sh.add(Shot(s9.seg(199.0, 229.0, 10, BEAT), c5))
# 6 down and landed: orbit
sh.add(Shot(s9.seg(232.0, 256.0, 16, BEAT), s9.orbit(lambda ts: kit.smooth(bp(ts), 31), 2.1, 0.55, 300, 400, tz=-0.05)))
TL = s9.Timeline(sh); print('starts', [round(x, 2) for x in TL.st], 'secs', round(sh.n / 30, 1))
SPDX = [s.segs[0][2] for s in sh.shots]

# ---------------- world: a park lawn, a ring of trees, cones on the corners of the square ----------------
rng = np.random.default_rng(11); TREES = []
for k in range(140):
    a = rng.uniform(0, 2 * math.pi); r_ = rng.uniform(16, 140)
    TREES.append([round(1.7 + r_ * math.cos(a), 1), round(1.7 + r_ * math.sin(a), 1), round(rng.uniform(0.9, 1.5), 2), 0 if k % 4 else 1])
CLOUDS = [[float(rng.uniform(-2500, 2500)), float(rng.uniform(-2500, 2500)), float(rng.uniform(380, 700)), float(rng.uniform(50, 110))] for _ in range(26)]
sh.world = wii.world('park9', trees=TREES, clouds=CLOUDS)
sh.blobs = [dict(ent='fish__base', r=0.32, op=0.42, fade=6)]
def cone():
    r = Rig('cone_wii', dict(ora=V.M((1.0, 0.45, 0.12), 0.3, 0.0, 0.8), white=V.M((0.98, 0.97, 0.95), 0.3), base=V.M((0.25, 0.26, 0.30), 0.5)))
    def body(p): return SD.round_cone(p, (0, 0, 0.03), (0, 0, 0.30), 0.085, 0.018)
    r.add('base', dict(ora=[SD.mesh(body, (-0.11, -0.11, 0.0), (0.11, 0.11, 0.33), 0.005)],
                       white=[SD.mesh(lambda p: np.maximum(body(p) - 0.003, np.abs(p[..., 2] - 0.17) - 0.03), (-0.11, -0.11, 0.1), (0.11, 0.11, 0.24), 0.005)],
                       base=[SD.mesh(lambda p: SD.round_box(p, (0, 0, 0.015), (0.12, 0.12, 0.015), 0.01), (-0.14, -0.14, -0.01), (0.14, 0.14, 0.04), 0.005)]))
    return r.save()
def mat():
    r = Rig('mat_wii', dict(blue=V.M((0.30, 0.62, 0.95), 0.6), white=V.M((0.98, 0.97, 0.95), 0.5)))
    def disc_(p): return SD.cyl(p, (0, 0, 0.01), 0.42, 0.01, rr=0.006)
    r.add('base', dict(blue=[SD.mesh(disc_, (-0.45, -0.45, -0.01), (0.45, 0.45, 0.03), 0.01)],
                       white=[SD.mesh(lambda p: np.maximum(disc_(p) - 0.002, np.abs(np.hypot(p[..., 0], p[..., 1]) - 0.30) - 0.025), (-0.45, -0.45, -0.01), (0.45, 0.45, 0.03), 0.008)]))
    return r.save()
CONE = cone(); MAT = mat(); FISH = toys.blimp_wii()

ts = sh.all_ts(); n = len(ts)
SPD = np.concatenate([np.gradient(s.ts) * 30 for s in sh.shots])
P = bp(ts); Rb = RUN.rot(ts)
armed = ts >= T0 + 1.0
ph = np.where(SPD <= 1.5, 2 * math.pi * FREQ * ts, 2 * math.pi * FREQ * np.arange(n) / 30)
ANG = []
for f in range(4):
    a_ = (amp(ts, f) * np.cos(ph) + off(ts, f)) * math.radians(45) + math.radians(13.5)
    ANG.append(np.where(armed, a_, 0.0))
ang = dict(fin0=ANG[0], fin1=ANG[1], fin2=-ANG[2], fin3=ANG[3])   # tail and chin fin turn the same way, as in the sim
ents = FISH.entries('fish', P, Rb, ang=ang)
def static(tag, xy, z=0.0, yaw_=0.0):
    q = Rot.from_euler('z', yaw_).as_quat()
    ents[f'{tag}__base'] = (np.c_[np.full(n, xy[0]), np.full(n, xy[1]), np.full(n, z)], np.tile([q[3], q[0], q[1], q[2]], (n, 1)))
for j, c in enumerate(CORNERS): static(f'cone{j}', c + np.sign(c - 1.68) * 0.55, 0.0, 0.3 * j)
static('mat', [0.0, 0.0], 0.0)
models = FISH.models('fish') + MAT.models('mat')
for j in range(4): models += CONE.models(f'cone{j}')
sh.render(models, ents)

# ---------------- graphics ----------------
def active(ts_):
    a = [float(amp([ts_], f)[0]) for f in range(4)]; k = int(np.argmax(a)); return k if a[k] > 0.1 else None
def fin_world(ts_, f): return bp([ts_])[0] + RUN.rot([ts_]).apply(np.array(FIN_PT[f]))[0]
def fin_tag(v, i, ts_, f, a, up=150):
    u, ok = s9.proj(sh, i, [fin_world(ts_, f)])
    if ok[0]: U.tag(v, tuple(u[0][:2]), FIN_NAME[f], U.ORA, a, up=up, size=34)
def gline(v, i, pts, col, w, a, z=0.02): s9.line3(v, sh, i, np.c_[np.asarray(pts, float)[:, :2], np.full(len(pts), z)], col, w, a)
def square(v, i, a):
    for j in range(4):
        p0, p1 = CORNERS[j], CORNERS[(j + 1) % 4]
        for s in np.arange(0, 1, 0.1): gline(v, i, [p0 + (p1 - p0) * s, p0 + (p1 - p0) * (s + 0.06)], U.WH, 5, a * 0.7)
def trail(v, i, t1, a, t0=79.0):
    tt = np.arange(t0, max(t0 + 0.5, t1), 0.5); gline(v, i, RUN.pos(tt), U.ORA, 8, a, z=0.04)
def nose_arrow(v, i, ts_, a):
    p = bp([ts_])[0]; fw = RUN.rot([ts_]).apply([1.0, 0, 0])[0]; fw[2] = 0; fw /= np.linalg.norm(fw) + 1e-9
    u, ok = s9.proj(sh, i, [p + fw * 0.5, p + fw * 1.25])
    if ok.all(): v.arrow(tuple(u[0][:2]), tuple(u[1][:2]), U.BLUE, w=9, head=26, a=a)
def heading_deg(ts_):
    fw = RUN.rot([ts_]).apply([1.0, 0, 0])[0]; return (90 - math.degrees(math.atan2(fw[1], fw[0]))) % 360
def speed_pill(v, k, a): U.pill(v, f'{SPDX[k]:.0f}x speed  fins at real beat', W / 2, 510, U.SUB, a * 0.9, size=30)

def draw(i, sh):
    k, ts_, t, tl, L = TL.frame(i)
    img = sh.base(i); v = Vec(); st = TL.st; p = bp([ts_])[0]
    if k == 0:
        a = fade_in(tl, 0.3, 0.2) * (1 - fade_in(tl, L - 0.3, 0.3))
        U.title(v, 'IT SWIMS', None, a, col=U.BLUE, size=120)
        U.pill(v, 'no propellers. 4 flapping fins', W / 2, 525, U.BLUE, fade_in(tl, 0.8, 0.2) * (1 - fade_in(tl, L - 0.3, 0.3)), size=40)
        U.pill(v, 'slow motion', W / 2, 1300, U.SUB, fade_in(tl, 0.4, 0.2) * (1 - fade_in(tl, L - 0.4, 0.2)), size=32)
    if k == 1:
        a = fade_in(tl, 0.2, 0.3) * (1 - fade_in(tl, L - 0.3, 0.3))
        h = float(RUN.pos([ts_])[0][2])
        U.gauge(v, W / 2, 470, 110, h, 0, 2.0, 'HEIGHT', f'{h:.1f} m', U.BLUE, a)
        U.caption(v, 'A 70 g floating fish. ArduPilot flies it', t, st[1] + 0.2, st[1] + 3.0, hl={'70': U.ORA, 'g': U.ORA})
        U.caption(v, 'Up: tail and chin fins beat, both tilted', t, st[1] + 3.2, st[2] - 0.1, hl={'up': U.BLUE, 'tilted': U.BLUE})
    if k in (2, 3):
        a = fade_in(tl, 0.2, 0.3) * (1 - fade_in(tl, L - 0.3, 0.3))
        f = active(ts_)
        if f is not None: fin_tag(v, i, ts_, f, a, up=170)
        speed_pill(v, k, a)
        nose_arrow(v, i, ts_, a * 0.9)
        if k == 2:
            U.badge(v, 'FORWARD', W / 2, U.TOP_Y, U.ORA, a)
            U.caption(v, 'Forward: only the tail beats', t, st[2] + 0.2, st[2] + 3.4, hl={'tail': U.ORA})
            U.caption(v, 'Beat twice as fast, get 4x the push', t, st[2] + 3.6, st[3] - 0.1, hl={'twice': U.ORA, '4x': U.ORA})
        else:
            U.badge(v, 'RIGHT', W / 2, U.TOP_Y, U.ORA, a)
            U.caption(v, 'Right: the left fin pushes', t, st[3] + 0.2, st[3] + 3.0, hl={'left': U.ORA})
            U.caption(v, 'The nose still points north', t, st[3] + 3.2, st[4] - 0.1, hl={'north': U.BLUE})
    if k == 4:
        a = fade_in(tl, 0.2, 0.3)
        square(v, i, a); trail(v, i, ts_, a); nose_arrow(v, i, ts_, a)
        f = active(ts_)
        lab = {1: 'BACK', 2: 'LEFT'}.get(f)
        if lab: U.badge(v, lab, W / 2, U.TOP_Y, U.ORA, a)
        if f is not None: U.pill(v, FIN_NAME[f], W / 2, U.TOP_Y + 120, U.ORA, a, size=34)
        U.pill(v, f'{SPDX[4]:.0f}x speed', W / 2, 640, U.SUB, a * 0.9, size=30)
        U.caption(v, 'Back: chin fin. Left: right fin', t, st[4] + 0.3, TL.at(4, 192.0), hl={'chin': U.ORA, 'right': U.ORA})
        U.caption(v, 'A full square and it never turned', t, TL.at(4, 192.5), st[5] - 0.1, size=58, hl={'never': U.GRN, 'turned': U.GRN})
    if k == 5:
        a = fade_in(tl, 0.2, 0.3) * (1 - fade_in(tl, L - 0.3, 0.3))
        hd = heading_deg(ts_)
        U.gauge(v, W / 2, 470, 110, (hd - 355.0) % 360, 0, 360, 'NOSE', f'{hd:.0f}°', U.BLUE, a)
        U.pill(v, f'{SPDX[5]:.0f}x speed  fins at real beat', W / 2, 650, U.SUB, a * 0.9, size=30)
        U.caption(v, 'To turn: both side fins beat, tilted opposite ways', t, st[5] + 0.3, st[6] - 0.1, size=52, hl={'opposite': U.ORA})
    if k == 6:
        a = fade_in(tl, 0.3, 0.3)
        U.caption(v, 'Down: tail and chin fins, tilted the other way', t, st[6] + 0.2, st[6] + 3.6, size=52, hl={'down': U.BLUE})
        U.code_card(v, ['add_fin(0,  0,  1, 0.5,   0, ...); //Back', 'add_fin(1,  0, -1, 0.5,   0, ...); //Front',
                        'add_fin(2, -1,  0,   0, 0.5, ...); //Right', 'add_fin(3,  1,  0,   0, 0.5, ...); //Left'],
                    x=50, y=300, a=fade_in(tl, 3.8, 0.3) * (1 - fade_in(tl, 7.2, 0.3)), size=26, hl={0: U.ORA}, title='ArduPilot  Blimp/Fins.cpp')
        U.caption(v, 'One table: which fin answers which stick', t, st[6] + 3.8, st[6] + 7.2, size=54, hl={'table': U.ORA})
        U.credit(v, [('Blimp firmware and simulator: Michelle Rossouw, 2021', 28, U.INK)], fade_in(tl, 7.4, 0.4), y=330)
        U.endcard(v, fade_in(tl, 7.8, 0.4), l2='Real ArduPilot Blimp SITL flight. Drawn with three.js.')
    v.over(img); return img

if os.environ.get('CONTACT'):
    fr = [int(x) for x in os.environ['CONTACT'].split(',')]
    kit.contact(sh, draw, frames=fr, path=f'/tmp/{NAME}.jpg', cols=4, wd=270); U.report(NAME); sys.exit()
sh.compose(draw); U.report(NAME)

# ---------------- music: a floaty aquarium waltz-pop in F major, 96 bpm (original) ----------------
# harp arpeggios and vibraphone, a music-box tune, fretless bass, brushes; a soft chime on each new side of the square.
TRI = 81
def score(dur):
    s = Mu.Song(BPM, 'F', False)
    hp = s.part('harp', 46, vol=96, pan=40, rev=70); vb = s.part('vibes', 11, vol=80, pan=84, rev=70)
    mb = s.part('musicbox', 10, vol=88, pan=70, rev=75); fl = s.part('flute', 73, vol=78, pan=52, rev=60)
    bs = s.part('bass', 35, vol=96, pan=60, rev=20); dr = s.drums(Mu.KIT_BRUSH, vol=84, rev=30)
    Bb = [int(round(x / BEAT)) for x in TL.st] + [int(round(dur / BEAT))]
    prog = [(41, [65, 69, 72]), (38, [62, 65, 69]), (34, [58, 62, 65]), (36, [60, 64, 67]),
            (41, [65, 69, 72]), (45, [64, 69, 72]), (34, [58, 62, 65, 69]), (36, [60, 64, 67, 70])]
    def ch(b): return prog[(b // 4) % 8]
    def arps(b0, b1, vel=78):
        for b in range(b0, b1):
            r, c = ch(b)
            for j, x in enumerate((0, 0.5)): hp.n(b + x, 0.6, c[(b * 2 + j) % len(c)] + (12 if j else 0), vel - 6 * j)
            if b % 4 == 0: vb.chord(b, 3.6, c, vel - 18)
    def bass(b0, b1, vel=88):
        for b in range(b0, b1):
            r, _ = ch(b)
            if b % 4 == 0: bs.n(b, 1.6, r, vel)
            elif b % 4 == 2: bs.n(b, 0.8, r + 7, vel - 12)
            elif b % 4 == 3: bs.n(b + 0.5, 0.4, r + 12, vel - 20)
    def brush(b0, b1, vel=70):
        for b in range(b0, b1):
            if b % 4 == 0: dr.n(b, 0.2, Mu.KICK, vel)
            if b % 2 == 1: dr.n(b, 0.2, Mu.SNARE, vel - 14)
            dr.n(b + 0.5, 0.1, Mu.SHAKER, vel - 26)
    TUNE = [(0, 77, 1), (1, 76, 0.5), (1.5, 74, 0.5), (2, 72, 1.5), (4, 74, 0.5), (4.5, 72, 0.5), (5, 70, 1), (6, 69, 2),
            (8, 70, 1), (9, 72, 0.5), (9.5, 74, 0.5), (10, 76, 1.5), (12, 77, 0.5), (12.5, 79, 0.5), (13, 81, 1), (14, 77, 2)]
    def tune(part, b0, vel=86, o=0):
        for x, p_, d in TUNE: part.n(b0 + x, d * 0.9, p_ + o, vel)
    # 0 hook: harp and music box alone, slow and close
    arps(Bb[0], Bb[1], 70); tune(mb, Bb[0], 84, 12)
    # 1 take-off: bass in, flute holds long notes rising
    arps(Bb[1], Bb[2], 74); bass(Bb[1], Bb[2], 80)
    for j, p_ in enumerate((65, 69, 72, 77)): fl.n(Bb[1] + 2 * j + 2, 1.9, p_ + 12, 70 + 4 * j)
    # 2..4 the square: brushes in, the tune moves round the band
    for kk, part, o in ((2, mb, 12), (3, fl, 12), (4, vb, 12)):
        arps(Bb[kk], Bb[kk + 1], 80); bass(Bb[kk], Bb[kk + 1], 88); brush(Bb[kk], Bb[kk + 1], 72 + 2 * kk); tune(part, Bb[kk], 86, o)
    for a_, b_ in LEGS:
        for kk in (2, 3, 4):
            seg = sh.shots[kk].segs[0]
            if seg[0] <= a_ + 0.5 <= seg[1]:
                b = TL.at(kk, a_ + 0.5) / BEAT; mb.n(b, 1.2, 96, 80); mb.n(b + 0.25, 1.2, 93, 72); dr.n(b, 1, TRI, 76)
    bsq = int(round(TL.at(4, 192.5) / BEAT)); vb.chord(bsq, 3, [77, 81, 84], 88); dr.n(bsq, 1, Mu.CRASH, 70)
    # 5 the turn: a swirl of harp up and down, bass pedal
    arps(Bb[5], Bb[6], 82); bass(Bb[5], Bb[6], 86); brush(Bb[5], Bb[6], 74)
    for j in range(8): hp.n(Bb[5] + 2 + j * 0.25, 0.4, [65, 69, 72, 77, 81, 77, 72, 69][j] + 12, 76)
    # 6 down and out: tune on flute, thinning, end on F
    arps(Bb[6], Bb[7] - 6, 72); bass(Bb[6], Bb[7] - 6, 80); brush(Bb[6], Bb[6] + 8, 64); tune(fl, Bb[6], 80, 12)
    end = Bb[7] - 5
    hp.chord(end, 4, [53, 60, 65, 69, 72, 77], 86, strum=0.06); mb.n(end, 4, 89, 82); bs.n(end, 3, 41, 92); vb.chord(end, 4, [65, 69, 72, 76], 70); dr.n(end, 1, TRI, 80)
    return s.render(dur)

dur = sh.n / 30; mus = score(dur)
s9.finish(sh, mus)
