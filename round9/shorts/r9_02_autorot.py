"""Round 9, short 2: a helicopter loses its engine at 150 m and ArduPilot autorotates it down. Toy-world look.
Real flight: ArduCopter 4.7.3 SITL 'heli' (flights/fly_autorot.py). Engine cut by dropping the motor interlock (RC8) in
AUTOROTATE mode; ArduPilot's AC_Autorotation (Matt Kear, 2019; reworked by Leonard Hall) runs the entry and glide.
Everything on screen comes from the dataflash log: position, attitude, rotor rpm (RPM) and the swash servos
(RCOU 1-3), turned into blade pitch the way SIM_Helicopter does (50 * mean - 25 degrees).
Frames: three.js in headless Chromium (round9/wii). The Gazebo cut of this short is r9_02_autorot_gz.py."""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib9'))
import r9, numpy as np, kit, look, music as Mu, comp as C
import s9, vehicles as V, wii, wiiui as U
from s9 import W, H, Shot, Vec, fade_in
from scipy.spatial.transform import Rotation as Rot

NAME = 'r9_02_autorot_wii'
RUN = s9.Run('autorot')
T_RUN = RUN.t('Runup Complete'); T_CUT = RUN.t('AROT: Entry'); T_GLIDE = RUN.t('AROT: Glide'); T_HIT = RUN.t('SIM Hit ground')
HIT_V = float(RUN.texts[[x for x, _ in RUN.texts].index(T_HIT)][1].split('at ')[1].split(' ')[0])
BPM = 116; BEAT = 60 / BPM
GEAR = 0.14                                          # skids sit 0.24 m under the c.g., SITL rests the c.g. at 0.1 m
def hp(ts): p = RUN.pos(ts).copy(); p[:, 2] += GEAR; return p
def rpm(ts): return RUN.s('RPM', 'RPM', ts)
def pitch(ts):                                       # SIM_Helicopter: coll = 50 * mean(swash 0..1) - 25 (deg)
    return (np.mean([RUN.servo(ts, k) for k in (1, 2, 3)], axis=0) - 1500.0) / 20.0
LAND = hp([T_HIT + 3])[0]
print('events', T_RUN, T_CUT, T_GLIDE, T_HIT, HIT_V)

def plan(parts, beats):
    """[(t0, t1, rel)] -> segs filling `beats`; rel keeps the slow-motion ratio between the parts."""
    tot = sum((b - a) / r for a, b, r in parts); g = tot / (beats * BEAT)
    return [(a, b, g * r) for a, b, r in parts]
def ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)

look.STYLES['toy'] = dict(look.STYLES['day']); look.STYLES['toy'].update(sun_e=48, sun_a=225)
sh = wii.WiiShort(NAME, 'toy', hfov=0.82)

# 0 hook: the heli drops past the camera in the glide, slow motion as it passes
def c0(ts):
    n = len(ts); s = ease(np.linspace(0, 1, n)); p = kit.smooth(hp(ts), 9)
    a = np.radians(100 - 95 * s); r = 3.5 - 0.7 * s; h = -2.2 + 2.8 * s
    return kit.smooth(p + np.c_[r * np.cos(a), r * np.sin(a), h], 9), p + [0, 0, 0.12]
sh.add(Shot(plan([(167.4, 169.7, 1), (169.7, 170.7, 0.22), (170.7, 172.2, 1)], 9), c0))
# 1 spool up on the ground, low hero angle, then liftoff
P0 = hp([50.0])[0]
def c1(ts):
    n = len(ts); p = kit.smooth(hp(ts), 21); lift = np.clip(p[:, 2] - P0[2], 0, None)
    k_ = 1 + 0.55 * np.minimum(lift, 7); cam = np.c_[P0[0] - 1.35 * k_, P0[1] + 2.0 * k_, 0.30 + 0.55 * np.minimum(lift, 7)]
    return kit.smooth(cam, 21), p + [0, 0, 0.22]
sh.add(Shot(plan([(44.0, 54.5, 3), (74.6, 78.6, 1)], 14), c1))
# 2 climb to 150 m, sped up, the camera circling up with it
sh.add(Shot(plan([(78.6, 136.5, 1)], 7), s9.orbit(lambda ts: kit.smooth(hp(ts), 15), 4.8, 1.2, 210, 40, tz=0.1)))
# 3 cruise north at 12 m/s, low chase
sh.add(Shot(plan([(146.5, 161.9, 1)], 7), s9.chase(RUN, 3.0, 0.4, side=-1.7, sm=15, ahead=0.8, pfn=hp)))
# 4 the cut: real time, then slow motion close on the rotor head
def c4(ts):
    n = len(ts); f = np.linspace(0, 1, n); p = kit.smooth(hp(ts), 9); u = s9.heading(RUN, ts, 41)
    left = np.c_[-u[:, 1], u[:, 0], np.zeros(n)]; Rb = RUN.rot(ts); hub = p + Rb.apply(np.broadcast_to([0, 0, 0.25], (n, 3)))
    d = 5.0 - 3.1 * ease(f / 0.22) + 0.9 * ease((f - 0.82) / 0.18)
    cam = hub - u * (0.35 * d)[:, None] + left * (0.95 * d)[:, None] + np.c_[np.zeros(n), np.zeros(n), 0.18 + 0.10 * d]
    return kit.smooth(cam, 9), hub * 0.65 + p * 0.35
sh.add(Shot(plan([(161.9, 162.75, 1), (162.75, 165.1, 0.28)], 13), c4))
# 5 glide: orbit around the falling heli
def c5(ts):
    s = ease(np.linspace(0, 1, len(ts))); p = kit.smooth(hp(ts), 9); a = np.radians(170 + 170 * s)
    return kit.smooth(p + np.c_[4.6 * np.cos(a), 4.6 * np.sin(a), 2.2 - 3.4 * s], 9), p + [0, 0, 0.15]
sh.add(Shot(plan([(165.1, 178.2, 1)], 13), c5))
# 6 touchdown: camera on the ground near where it lands, slow motion on impact
CAM6 = LAND + [3.1, 1.2, 0.42 - LAND[2]]
def cam6(ts):
    """ride down beside it: the camera drops with the heli, a few metres off its side, and lands just before it does,
    so the ground comes up in frame for the last seconds."""
    p = kit.smooth(hp(ts), 9); g = LAND[2]; up = np.maximum(p[:, 2] - g, 0)
    k = np.clip(up / 14.0, 0, 1)[:, None]
    off = np.array([3.1, 1.2, 0.0]) * (0.9 + 0.1 * k)
    cam = p + off; cam[:, 2] = g + 0.42 + up + 1.2 * k[:, 0]   # a little above it while high: the ground fills the frame behind it
    return kit.smooth(cam, 7), kit.smooth(hp(ts) + [0, 0, 0.12], 5)
sh.add(Shot(plan([(180.4, 183.55, 1), (183.55, 184.6, 0.28), (184.6, 186.0, 1)], 14), cam6))
# 7 rotor winds down
HUB_L = LAND + [0, 0, 0.25]
sh.add(Shot(plan([(186.0, 199.5, 1)], 18), s9.orbit(lambda ts: np.tile(HUB_L, (len(ts), 1)), 2.5, 0.55, 20, 150, tz=-0.12)))
TL = s9.Timeline(sh); print('starts', [round(x, 2) for x in TL.st], 'secs', round(sh.n / 30, 1))

# ---------------- world ----------------
rng = np.random.default_rng(4); TREES = []; BALES = []
def keep(x, y): return (np.hypot(x - P0[0], y - P0[1]) < 24) or (np.hypot(x - LAND[0], y - LAND[1]) < 30)
for k in range(170):
    x = rng.uniform(-260, 260); y = rng.uniform(-120, 650)
    if keep(x, y) or abs(x) < 8: continue
    TREES.append([round(x, 1), round(y, 1), round(rng.uniform(1.0, 1.6), 2), 0 if k % 3 else 1])
for j in range(40): TREES.append([round(-45 + rng.normal(0, 1.5), 1), round(-40 + j * 14.0, 1), 1.15, 0])
for j in range(10): BALES.append([round(LAND[0] + 18 + rng.uniform(-4, 30), 1), round(LAND[1] - 40 + j * 9.0, 1), float(rng.uniform(0, 3))])
for j in range(6): BALES.append([round(P0[0] + 14 + rng.uniform(-3, 8), 1), round(P0[1] - 10 + j * 6.0, 1), float(rng.uniform(0, 3))])
CLOUDS = [[float(rng.uniform(-2500, 2500)), float(rng.uniform(-1500, 3500)), float(rng.uniform(380, 700)), float(rng.uniform(50, 110))] for _ in range(26)]
CLOUDS += [[30.0, 300.0, 240.0, 60.0], [-120.0, 520.0, 260.0, 70.0], [90.0, 120.0, 300.0, 55.0]]          # a few near the flight, for depth up high
sh.world = wii.world('toy', trees=TREES, bales=BALES, clouds=CLOUDS)
sh.blobs = [dict(ent='heli__base', r=1.05, op=0.45, fade=10)]

HELI = V.heli_wii()
ts = sh.all_ts(); n = len(ts)
SPD = np.concatenate([np.gradient(s.ts) * 30 for s in sh.shots])
P = hp(ts); Rb = RUN.rot(ts); r_ = rpm(ts); pd = pitch(ts)
ents, SPIN, RATIO = V.heli_toy_entries(HELI, 'heli', P, Rb, ts, SPD, r_, pd)
sh.render(HELI.models('heli'), ents)

# ---------------- graphics ----------------
BODY = np.array([[0.6, 0, 0], [-1.15, 0, 0.3], [0, 0, -0.25], [0, 0.78, 0.25], [0, -0.78, 0.25], [0.78, 0, 0.25], [-0.78, 0, 0.25]])
def heli_box(i, ts_):
    p = hp([ts_])[0]; R1 = RUN.rot([ts_])[0]; u, ok = s9.proj(sh, i, p + R1.apply(BODY))
    if not ok.any(): return None
    u = u[ok]; return u[:, 0].min(), u[:, 1].min(), u[:, 0].max(), u[:, 1].max()
def cap_y(i, ts_, pref=U.CAP_Y, alt=1060, alt2=720):
    """a caption height that keeps the bubble off the helicopter."""
    b = heli_box(i, ts_)
    if b is None: return pref
    for y in (pref, alt, alt2):
        if b[3] < y - 150 or b[1] > y + 150: return y
    return pref
DIP = RUN.s('RPM', 'RPM', np.arange(T_CUT, T_GLIDE + 2, 0.05)).min() / 15
def arrows_up(v, i, ts_, a):
    """air coming up through the disc in the glide."""
    if a <= 0: return
    p = hp([ts_])[0]; R1 = RUN.rot([ts_])[0]; up = R1.apply([0, 0, 1.0])
    for k in range(5):
        ph = ((i / 30) * 0.9 + k / 5) % 1.0
        for off in (-0.5, 0.0, 0.5):
            b = p + R1.apply([off, 0.5 * (k - 2) * 0.6, 0.0]) + up * (-1.3 + 2.4 * ph)
            u, ok = s9.proj(sh, i, [b, b + up * 0.6])
            if ok.all(): v.arrow(tuple(u[0][:2]), tuple(u[1][:2]), U.SKY, w=9, head=22, a=a * math.sin(math.pi * ph) * 0.95)

def draw(i, sh):
    k, ts_, t, tl, L = TL.frame(i)
    img = sh.base(i); v = Vec(); st = TL.st
    rp = float(rpm([ts_])[0]); pt = float(pitch([ts_])[0]); alt = float(RUN.pos([ts_])[0][2]); cy = cap_y(i, ts_)
    if k == 0:
        U.title(v, 'ENGINE OUT!', None, fade_in(tl, 0.25, 0.2) * (1 - fade_in(tl, L - 0.25, 0.25)), col=U.RED, size=120)
        U.pill(v, f'{alt:.0f} m up and falling', W / 2, 530, U.RED, fade_in(tl, 0.6, 0.2) * (1 - fade_in(tl, L - 0.25, 0.25)), size=40)
        U.caption(v, f'ArduPilot has {T_HIT - T_CUT:.0f} seconds to get it down', t, st[0] + 1.6, st[1] - 0.15, y=cy, hl={str(round(T_HIT - T_CUT)): U.ORA, 'seconds': U.ORA})
    if k == 1:
        U.caption(v, 'A real ArduPilot helicopter, flying in simulation', t, st[1] + 0.2, st[1] + 3.2, y=cy, hl={'ardupilot': U.BLUE})
        U.caption(v, 'Rotor up to 1500 rpm, and off it goes', t, st[1] + 3.4, st[2] - 0.15, y=cy, hl={'1500': U.ORA, 'rpm': U.ORA})
        U.gauge(v, 200, 430, 110, rp, 0, 1600, 'ROTOR RPM', f'{rp:.0f}', U.ORA, fade_in(tl, 0.4, 0.25))
    if k == 2:
        U.badge(v, f'{alt:.0f} m', W / 2, 400, U.BLUE, fade_in(tl, 0.2, 0.2), size=64)
        U.caption(v, 'Climbing to 150 m', t, st[2] + 0.3, st[3] - 0.15, y=cy, hl={'150': U.BLUE, 'm': U.BLUE})
    if k == 3:
        U.caption(v, 'Cruising at 12 m/s. Then the engine stops.', t, st[3] + 0.2, st[4] + 0.6, y=cy, hl={'12': U.BLUE, 'stops.': U.RED})
    if k in (4, 5):
        a = fade_in(t, TL.at(4, T_CUT - 0.3), 0.25) if k == 4 else 1.0 - fade_in(tl, L - 0.6, 0.4)
        U.gauge(v, 200, 430, 110, pt, -4, 10, 'BLADE PITCH', f'{int(round(pt)) + 0:+d}\u00b0', U.BLUE, a)
        U.gauge(v, W - 200, 430, 110, rp / 15.0, 0, 110, 'ROTOR SPEED', f'{rp / 15.0:.0f}%', U.GRN, a, warn=lambda x: x < 92)
    if k == 4:
        U.badge(v, 'ENGINE CUT', W / 2, 680, U.RED, fade_in(t, TL.at(4, T_CUT), 0.12) * (1 - fade_in(t, TL.at(4, T_CUT + 0.9), 0.3)), size=52)
        U.caption(v, 'ArduPilot drops blade pitch from 7\u00b0 to 0\u00b0 in half a second', t, TL.at(4, T_CUT + 0.5), TL.at(4, T_CUT + 1.4), y=cy, hl={'7\u00b0': U.BLUE, '0\u00b0': U.BLUE})
        U.caption(v, 'Flat blades barely push air down, so the rotor keeps its speed', t, TL.at(4, T_CUT + 1.5), st[5] - 0.1, y=cy, hl={'keeps': U.GRN, 'speed': U.GRN})
        U.pill(v, f'rotor dipped to {DIP:.0f}%, then held', W / 2, 680, U.ORA, fade_in(t, TL.at(4, 164.6), 0.2) * (1 - fade_in(tl, L - 0.25, 0.2)), size=38)
    if k == 5:
        arrows_up(v, i, ts_, fade_in(tl, 0.5, 0.4) * (1 - fade_in(tl, 4.2, 0.5)))
        U.caption(v, 'Now air flows UP through the rotor, like a windmill', t, st[5] + 0.3, st[5] + 3.6, y=cy, hl={'up': U.BLUE, 'windmill': U.BLUE})
        U.caption(v, 'Falling 7.6 m/s keeps it at 100%. Height is the fuel.', t, st[5] + 3.8, st[6] - 0.1, y=cy, hl={'7.6': U.ORA, 'm/s': U.ORA, '100%.': U.GRN, 'fuel.': U.ORA})
    if k == 6:
        a = fade_in(tl, 0.1, 0.3) * (1 - fade_in(t, TL.at(6, T_HIT - 0.3), 0.25))
        U.bar(v, 120, 400, 840, 44, alt / 150.0, U.ORA, a, label='HEIGHT', txt=f'{alt:.0f} m')
        a = fade_in(t, TL.at(6, T_HIT), 0.15)
        U.title(v, f'{HIT_V:.1f} m/s', None, a, col=U.RED, size=120)
        U.pill(v, 'at touchdown. No flare.', W / 2, 530, U.RED, fade_in(t, TL.at(6, T_HIT) + 0.4, 0.2), size=40)
    if k == 7:
        a = fade_in(tl, 0.2, 0.3)
        U.code_card(v, ['case Phase::GLIDE:', '    g2.arot.run_glide(...);', '    break;', 'case Phase::FLARE_INIT:', 'case Phase::FLARE:', 'case Phase::TOUCH_DOWN_INIT:', 'case Phase::TOUCH_DOWN:', '    break;'],
                    x=80, y=290, a=a, size=30, hl={3: U.RED, 4: U.RED, 5: U.RED, 6: U.RED, 7: U.RED}, title='ArduCopter 4.7.3  mode_autorotate.cpp')
        U.caption(v, 'The flare, where a pilot trades speed for a soft landing, is still empty in 4.7.3', t, st[7] + 0.5, st[7] + 5.4, size=50, hl={'flare,': U.RED, 'empty': U.RED})
        U.credit(v, [('Autorotation library: Matt Kear (Gone4Dirt), 2019', 32, U.INK), ('Later rework: Leonard Hall', 28, U.SUB)], fade_in(tl, 5.6, 0.4))
        U.endcard(v, fade_in(tl, 6.0, 0.4), l2='Real ArduPilot SITL flight. Drawn with three.js.')
    v.over(img); return img

if os.environ.get('CONTACT'):
    fr = [int(x) for x in os.environ['CONTACT'].split(',')]
    kit.contact(sh, draw, frames=fr, path=f'/tmp/{NAME}.jpg', cols=4, wd=270); U.report(NAME); sys.exit()
sh.compose(draw); U.report(NAME)

# ---------------- music: bright toy-orchestra, F major, 116 bpm (original) ----------------
def score(dur):
    s = Mu.Song(BPM, 'F', False)
    mar = s.part('marimba', 12, vol=100, pan=44, rev=40); vib = s.part('vibes', 11, vol=82, pan=84, rev=70); glk = s.part('glock', 9, vol=70, pan=70, rev=60)
    pz = s.part('pizz', 45, vol=96, pan=58, rev=40); bs = s.part('bass', 32, vol=100, pan=64, rev=20); fl = s.part('flute', 73, vol=96, pan=60, rev=55)
    xy = s.part('xylo', 13, vol=86, pan=30, rev=40); br = s.part('brass', 61, vol=86, pan=64, rev=50); ti = s.part('timp', 47, vol=104, pan=64, rev=60)
    cel = s.part('celesta', 8, vol=88, pan=50, rev=70)
    dr = s.drums(Mu.KIT_STANDARD, vol=96, rev=30)
    Bb = [int(round(x / BEAT)) for x in TL.st] + [int(round(dur / BEAT))]
    F, Bf, C_, Dm = 0, 3, 4, 5                                         # chord degrees in F major (0-based)
    prog = [F, Dm, Bf, C_]
    theme = [(0, 0.5, 7), (0.5, 0.5, 9), (1, 1, 11), (2, 0.5, 9), (2.5, 0.5, 7), (3, 1, 8), (4, 0.5, 6), (4.5, 0.5, 7), (5, 1, 9), (6, 1.5, 4), (7.5, 0.5, 5)]
    theme2 = [(0, 0.5, 7), (0.5, 0.5, 9), (1, 1, 11), (2, 0.5, 12), (2.5, 0.5, 11), (3, 1, 9), (4, 0.5, 8), (4.5, 0.5, 9), (5, 0.5, 11), (5.5, 0.5, 9), (6, 2, 7)]
    def groove(b0, b1, drums=True, full=True):
        for b in range(b0, b1):
            d = prog[(b - b0) // 4 % 4]; ch = s.triad(d, 1)
            mar.n(b, 0.4, ch[(b % 4) % 3] + 12, 84); mar.n(b + 0.5, 0.4, ch[(b % 4 + 1) % 3] + 12, 70)
            if b % 2 == 0: pz.n(b, 0.5, s.deg(d, -1), 90); bs.n(b, 0.9, s.deg(d, -1), 96)
            else: pz.n(b + 0.5, 0.4, s.deg(d + 4, -1), 80)
            if (b - b0) % 4 == 0 and full: vib.chord(b, 3.9, s.voice(d, 70, seventh=True), 62)
            if drums:
                dr.n(b, 0.2, Mu.SHAKER, 60); dr.n(b + 0.5, 0.2, Mu.SHAKER, 46)
                if b % 2 == 0: dr.n(b, 0.3, Mu.KICK, 86)
                else: dr.n(b, 0.3, Mu.CLAP, 82)
    def tune(part, b0, notes, vel=92, oct_=1):
        for o, d_, dg in notes: part.n(b0 + o, d_ * 0.95, s.deg(dg, oct_ - 1), vel)
    def run_up(b, part=None, n_=8, d0=7, vel=86):
        part = part or xy
        for j in range(n_): part.n(b - n_ * 0.125 + j * 0.125, 0.12, s.deg(d0 + j, 0), vel)
    def hit(b, vel=112):
        dr.n(b, 1.0, Mu.CRASH, vel); dr.n(b, 0.5, Mu.KICK, vel); ti.n(b, 1.5, 41, vel); br.chord(b, 1.0, [53, 60, 65, 69], vel - 8)
    # 0 hook: "uh-oh" brass, timpani roll, a suspended shimmer under the slow motion, run-up into the theme
    b0 = Bb[0]; br.chord(b0, 0.6, [53, 59, 62, 65], 104); dr.n(b0, 1, Mu.CRASH, 100); ti.n(b0, 0.6, 41, 110)
    for j in range(8): ti.n(b0 + 1 + j * 0.25, 0.25, 41, 60 + j * 5)
    vib.chord(b0 + 3, Bb[1] - b0 - 3.5, [65, 70, 72, 77], 70)
    for j in range(10): glk.n(b0 + 3 + j * 0.5, 0.4, [84, 89, 91, 96][j % 4], 52)
    run_up(Bb[1])
    # 1 spool up and liftoff: groove starts, theme on the flute
    groove(Bb[1], Bb[2], drums=False); dr.n(Bb[1] + 8, 0.3, Mu.CLAP, 70)
    for b in range(Bb[1] + 8, Bb[2]): dr.n(b, 0.2, Mu.SHAKER, 54)
    tune(fl, Bb[1] + 4, theme, 88)
    # 2 climb + 3 cruise: full groove, theme answered, xylophone fill and riser into the cut
    groove(Bb[2], Bb[4]); tune(fl, Bb[2], theme2, 96); tune(glk, Bb[2], theme2, 54, 2)
    bc = TL.at(4, T_CUT) / BEAT
    run_up(Bb[4], xy, 12, 4, 90); s.cue(bc, 'riser', beats=3, amp=0.12)
    # 4 the cut: a hit on the engine cut, then only a held vibraphone chord, a ticking clock and falling pizzicato
    hit(bc)
    vib.chord(bc + 1, Bb[5] - bc - 1.2, [62, 65, 69, 72], 66)
    for j, b in enumerate(np.arange(bc + 1, Bb[5], 0.5)): dr.n(b, 0.1, Mu.RIM if j % 2 else 76, 50)
    for j, p_ in enumerate([77, 74, 72, 69, 65, 62]): pz.n(bc + 1.5 + j * 1.0, 0.6, p_, 80 - j * 4)
    # 5 glide: the theme comes back over D minor first, then brightens; windmill arpeggios on marimba
    for b in range(Bb[5], Bb[6]):
        d = [Dm, Bf, C_, F][(b - Bb[5]) // 4 % 4]; ch = s.triad(d, 1)
        for q in range(4): mar.n(b + q * 0.25, 0.22, ch[q % 3] + 12 * (q // 3), 80 - 10 * (q % 2))
        if b % 2 == 0: bs.n(b, 0.9, s.deg(d, -1), 92); pz.n(b, 0.5, s.deg(d, -1), 84)
        if b >= Bb[5] + 4:
            dr.n(b, 0.2, Mu.SHAKER, 56)
            if b % 2 == 0: dr.n(b, 0.3, Mu.KICK, 76)
            else: dr.n(b, 0.3, Mu.CLAP, 70)
    for j, d in enumerate([Dm, Bf, C_]): vib.chord(Bb[5] + 4 * j, 3.9, s.voice(d, 70, True), 64)
    tune(fl, Bb[5] + 4, theme, 90)
    # 6 touchdown: build with toms, impact on the ground hit, then a pizzicato step down
    bh = TL.at(6, T_HIT) / BEAT
    groove(Bb[6], int(bh) - 1, drums=True, full=False)
    for j in range(8): dr.n(bh - 2 + j * 0.25, 0.2, [Mu.TOMH, Mu.TOMM, Mu.TOML][j % 3], 70 + j * 5)
    hit(bh, 120); s.cue(bh, 'impact', amp=0.35)
    for j, p_ in enumerate([65, 60, 57, 53]): pz.n(bh + 2 + j, 0.7, p_, 78)
    # 7 wind-down: music-box theme on celesta, slowing pulse, a cheerful F major ending
    b7 = Bb[7]; tune(cel, b7 + 1, theme, 80, 1); tune(vib, b7 + 9, theme2[:8], 60, 1)
    for k_, d in enumerate([F, Dm, Bf, C_]): vib.chord(b7 + 1 + 4 * k_, 3.9, s.voice(d, 66, True), 50)
    for b in range(b7 + 1, Bb[8] - 4, 2): pz.n(b, 0.5, s.deg(prog[(b - b7) // 4 % 4], -1), 70)
    e = Bb[8] - 3; run_up(e, xy, 8, 7, 84); mar.chord(e, 2.5, [65, 69, 72, 77], 96); glk.n(e, 2, 89, 70); bs.n(e, 2.5, 41, 96); dr.n(e, 1, Mu.SPLASH, 70)
    return s.render(dur)

dur = sh.n / 30; mus = score(dur)
# sound tied to the picture: blade slap at blade-pass rate (slowed with the slow motion), level by camera distance;
# engine whine until the cut; a thud on touchdown
cam, _ = sh.all_cam(); dist = np.linalg.norm(cam - P, axis=1)
lvl = np.clip(6.0 / np.maximum(dist, 2.5), 0, 1.3) * np.clip(r_ / 1500, 0, 1)
eng = (RUN.servo(ts, 8) > 1500).astype(float); eng = np.convolve(eng, np.ones(9) / 9, 'same')
f_bp = s9.per_sample(dur, r_ / 60 * 2 * np.clip(SPD, 0.25, 1.0)); lv = s9.per_sample(dur, lvl)
slap = s9.tone_layer(len(f_bp), f_bp, lv, harm=10, seed=2, hiss=0.5, band=(150, 900)) * 0.035
whine = s9.tone_layer(len(f_bp), s9.per_sample(dur, (900 + 600 * eng) * np.clip(SPD, 0.3, 1.0)), s9.per_sample(dur, lvl * eng), harm=3, seed=3) * 0.008
thud = C.thud(dur, [TL.at(6, T_HIT)], amp=0.45, seed=5)
s9.finish(sh, mus, slap + whine + thud[:len(slap)])
