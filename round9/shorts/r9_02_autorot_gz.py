"""Round 9, short 2: a helicopter loses its engine at 150 m and ArduPilot autorotates it down.
Real flight: ArduCopter 4.7.3 SITL 'heli' (flights/fly_autorot.py). Engine cut by dropping the motor interlock (RC8) in
AUTOROTATE mode; ArduPilot's AC_Autorotation (Matt Kear, 2019; reworked by Leonard Hall) runs the entry and glide.
Everything on screen comes from the dataflash log: position, attitude, rotor rpm (RPM), collective (RCOU 1-3)."""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib9'))
import r9, numpy as np, kit, look, render as R, scenery as S, music as Mu, comp as C
import s9, vehicles as V
from s9 import W, H, Shot, Vec, window, fade_in, WH, ORA, CYA, GRN, YEL, RED, GRY
from scipy.spatial.transform import Rotation as Rot

WII = os.environ.get('RENDER', 'wii') == 'wii'
NAME = 'r9_02_autorot' + ('_wii' if WII else '')
RUN = s9.Run('autorot')
T_RUN = RUN.t('Runup Complete'); T_CUT = RUN.t('AROT: Entry'); T_GLIDE = RUN.t('AROT: Glide'); T_HIT = RUN.t('SIM Hit ground')
HIT_V = float(RUN.texts[[x for x, _ in RUN.texts].index(T_HIT)][1].split('at ')[1].split(' ')[0])
print('events', T_RUN, T_CUT, T_GLIDE, T_HIT, HIT_V)
BPM = 92; BEAT = 60 / BPM
GEAR = 0.14                                          # skids sit 0.24 m under the c.g., SITL rests the c.g. at 0.1 m
def hp(ts): p = RUN.pos(ts).copy(); p[:, 2] += GEAR; return p
def rpm(ts): return RUN.s('RPM', 'RPM', ts)
def coll(ts): return np.mean([RUN.servo(ts, k) for k in (1, 2, 3)], axis=0)
COL_LO, COL_HI = 1459.0, 1660.0                       # flat pitch / climb pitch in this log
LAND = hp([T_HIT + 3])[0]

look.STYLES['gold'] = dict(look.STYLES['morning']); look.STYLES['gold'].update(sun_e=16, sun_a=250, haze_d=1400, cloud=0.35)
if WII:
    import wii
    look.STYLES['toy'] = dict(look.STYLES['day']); look.STYLES['toy'].update(sun_e=52, sun_a=235)
    sh = wii.WiiShort(NAME, 'toy', hfov=0.82)
else: sh = kit.Short(NAME, 'gold', hfov=0.82)
sh.add(Shot(s9.seg(T_CUT - 1.2, T_CUT + 2.6, 6, BEAT), s9.chase(RUN, 5.0, 0.7, side=-2.6, sm=9, pfn=hp)))                           # 0 hook
def c1(ts):
    n = len(ts); p = kit.smooth(hp(ts), 15); up = np.clip((p[:, 2] - 1) / 30, 0, 1)
    cam = np.c_[p[:, 0] + 7.0 - 1.5 * up, p[:, 1] - 6.5 - 2.0 * up, np.maximum(1.3, p[:, 2] - 3.0 * up)]
    return kit.smooth(cam, 31), p + [0, 0, 0.3]
sh.add(Shot(s9.segs([(T_RUN - 9, T_RUN + 8), (T_RUN + 8, 140.0)], 10, BEAT), c1))                                          # 1 spool up, climb
sh.add(Shot(s9.seg(146.0, T_CUT - 1.2, 6, BEAT), s9.chase(RUN, 6.5, 1.6, side=2.2, sm=21, pfn=hp)))                             # 2 cruise
sh.add(Shot(s9.seg(T_CUT - 0.4, T_GLIDE + 2.6, 10, BEAT), s9.chase(RUN, 5.5, -0.6, side=4.6, sm=7, ahead=0.5, pfn=hp)))           # 3 the cut, slow
def c4(ts):
    n = len(ts); s = np.linspace(0, 1, n); p = kit.smooth(hp(ts), 21)
    a = np.radians(200 + 110 * (s * s * (3 - 2 * s))); r = 9.0
    return p + np.c_[r * np.cos(a), r * np.sin(a), -3.5 + 4.5 * s], p + [0, 0, 0.4]
sh.add(Shot(s9.seg(T_GLIDE + 2.6, 177.5, 12, BEAT), c4))                                                                    # 4 glide
def c5(ts):
    n = len(ts); p = kit.smooth(hp(ts), 9); u = s9.heading(RUN, np.minimum(ts, T_HIT - 0.5), 41); sd = np.c_[-u[:, 1], u[:, 0], np.zeros(n)]
    cam = p - u * 6.5 + sd * 4.5 + [0, 0, 0.8]; cam[:, 2] = np.maximum(cam[:, 2], 0.9)
    return kit.smooth(cam, 15), p + u * 1.0
sh.add(Shot(s9.seg(177.5, T_HIT + 2.0, 10, BEAT), c5))                                                                      # 5 touchdown
sh.add(Shot(s9.seg(T_HIT + 2.0, T_HIT + 14.0, 12, BEAT), s9.orbit(lambda ts: np.tile(LAND, (len(ts), 1)), 7.5, 2.4, 40, 130, tz=0.3)))     # 6 rotor winds down
TL = s9.Timeline(sh); print('starts', TL.st, 'secs', round(sh.n / 30, 1))

# ---------------- world: harvested fields with tree lines, low gold sun ----------------
rng = np.random.default_rng(4); TREES = []; BALES = []
def keep(x, y): return (np.hypot(x, y) < 22) or (np.hypot(x - LAND[0], y - LAND[1]) < 30)
trees = ''
for k in range(150):
    x = rng.uniform(-260, 260); y = rng.uniform(-120, 650)
    if keep(x, y) or abs(x) < 6: continue
    TREES.append([round(x, 1), round(y, 1), round(rng.uniform(1.0, 1.6), 2), 0 if k % 3 else 1])
    if WII: continue
    if k % 3: trees += R.mesh_tree(f'tr{k}', round(x, 1), round(y, 1), k=int(rng.integers(0, 6)), yaw=rng.uniform(0, 6.28), scale=round(rng.uniform(1.0, 1.7), 2))
    else: trees += S.pine(f'pn{k}', round(x, 1), round(y, 1), rng.uniform(9, 16))
for j in range(40):                                                          # hedgerow along the field edge
    TREES.append([round(-45 + rng.normal(0, 1.5), 1), round(-40 + j * 14.0, 1), 1.15, 0])
    if not WII: trees += R.mesh_tree(f'hr{j}', round(-45 + rng.normal(0, 1.5), 1), round(-40 + j * 14.0, 1), k=int(rng.integers(0, 6)), yaw=rng.uniform(0, 6.28), scale=1.2)
for j in range(10):
    BALES.append([round(LAND[0] + 18 + rng.uniform(-4, 30), 1), round(LAND[1] - 40 + j * 9.0, 1), rng.uniform(0, 3)])
    if not WII: trees += S.hay_bale(f'hb{j}', round(LAND[0] + 18 + rng.uniform(-4, 30), 1), round(LAND[1] - 40 + j * 9.0, 1), rng.uniform(0, 3))
if WII:
    sh.world = wii.world('toy', trees=TREES, bales=BALES, clouds=[[float(rng.uniform(-2500, 2500)), float(rng.uniform(-1500, 3500)), float(rng.uniform(380, 700)), float(rng.uniform(50, 110))] for _ in range(26)])
    sh.blobs = [dict(ent='heli__base', r=1.9, op=0.55, fade=14)]
else: sh.scene = S.terrain('r9_fields', seed=21, r_flat=700, r_out=6000, hmax=140, tex='grass.png', col=(0.78, 0.84, 0.66)) + trees
if not WII: sh.ground_xml = S.ground('grass_mow.png', size=1600, uv=16.0)

HELI = V.heli()
ts = sh.all_ts(); n = len(ts)
P = hp(ts); Rb = RUN.rot(ts); r_ = rpm(ts)
spin = np.cumsum(r_ / 1500 * 2 * math.pi * 1.9 / 30)                         # apparent (strobed) blade rate, follows rpm
ents = HELI.entries('heli', P, Rb, ang={'rotor': spin, 'rdisc': spin * 0, 'trotor': spin * 3.1}, hide={'rdisc': r_ < 400})
sh.render(HELI.models('heli'), ents)
sh.render_mask(HELI.models('heli'), ents)

# ---------------- graphics ----------------
T_ALT = np.arange(T_CUT - 3, T_HIT + 1, 0.25); ALT = RUN.pos(T_ALT)[:, 2]
def arrows_up(v, i, ts_, a):
    """air coming up through the disc in the glide: short arrows rising through the rotor, drifting back."""
    p = hp([ts_])[0]; R1 = RUN.rot([ts_])[0]; up = R1.apply([0, 0, 1.0])
    for k in range(5):
        ph = ((i / 30) * 0.9 + k / 5) % 1.0
        for off in (-0.5, 0.0, 0.5):
            b = p + R1.apply([off, 0.5 * (k - 2) * 0.6, 0.0]) + up * (-1.3 + 2.4 * ph)
            u, ok = s9.proj(sh, i, [b, b + up * 0.6])
            if ok.all(): v.arrow(tuple(u[0][:2]), tuple(u[1][:2]), CYA, w=6, head=18, a=a * math.sin(math.pi * ph) * 0.9)

def draw(i, sh):
    k, ts_, t, tl, L = TL.frame(i)
    img = sh.base(i); v = Vec(); hv = hp([ts_])[0]
    rp = float(rpm([ts_])[0]); cl = float(coll([ts_])[0]); vz = float(RUN.vel([ts_])[0][2]); alt = float(RUN.pos([ts_])[0][2])
    if k == 0:
        a = fade_in(tl, 0.5, 0.15) * (1 - fade_in(tl, L - 0.3, 0.3))
        s9.title(v, 'ENGINE OFF', '150 m up, rotor still spinning', a, y=330, col=ORA)
    if k == 1:
        s9.caption(img, 'ArduPilot flying a real helicopter model in simulation', t, TL.st[1] + 0.2, TL.st[1] + 3.4)
        s9.caption(img, 'Rotor at 1500 rpm', t, TL.st[1] + 3.6, TL.st[2] - 0.2, hl={'1500': YEL, 'rpm': YEL})
        s9.gauge(v, 190, 330, 110, rp, 0, 1600, 'ROTOR RPM', f'{rp:.0f}', YEL, fade_in(tl, 3.4, 0.3))
    if k == 2:
        s9.caption(img, 'Cruising at 150 m, 12 m/s. Then the engine stops.', t, TL.st[2] + 0.2, TL.st[3] - 0.1, hl={'150': YEL, 'stops.': ORA})
    if k in (3, 4):
        a = fade_in(tl, 0.1, 0.25) if k == 3 else 1.0
        s9.gauge(v, 190, 330, 110, rp / 15.0, 0, 110, 'ROTOR SPEED', f'{rp / 15.0:.0f}%', YEL, a, warn=lambda x: x < 95)
        s9.gauge(v, W - 190, 330, 110, (cl - COL_LO) / (COL_HI - COL_LO) * 100, 0, 100, 'COLLECTIVE', f'{(cl - COL_LO) / (COL_HI - COL_LO) * 100:.0f}%', CYA, a)
    if k == 3:
        s9.caption(img, 'Engine gone. The rotor speed is all it has left.', t, TL.st[3] + 0.3, TL.at(3, T_CUT + 1.6), hl={'rotor': YEL, 'speed': YEL})
        s9.caption(img, 'So ArduPilot drops the collective: blades go flat, they stop pushing air down', t, TL.at(3, T_CUT + 1.7), TL.st[4] - 0.1, size=60, hl={'collective:': CYA, 'flat,': CYA})
        a = fade_in(t, TL.at(3, T_CUT + 0.6), 0.2) * (1 - fade_in(t, TL.at(3, T_CUT + 3.0), 0.3))
        s9.pill(v, f'rotor dipped to {RUN.s("RPM", "RPM", np.arange(T_CUT, T_GLIDE + 2, 0.05)).min() / 15:.0f}%', W / 2, 620, RED, a, size=40)
    if k == 4:
        arrows_up(v, i, ts_, fade_in(tl, 0.6, 0.4) * (1 - fade_in(tl, 5.6, 0.5)))
        s9.caption(img, 'Now air comes UP through the rotor, like a windmill, and keeps it spinning', t, TL.st[4] + 0.3, TL.st[4] + 5.8, size=60, hl={'up': CYA, 'windmill,': CYA})
        s9.caption(img, 'Height is the fuel: 7.6 m/s down to hold 100% rotor speed', t, TL.st[4] + 6.0, TL.st[5] - 0.1, size=60, hl={'height': YEL, '7.6': YEL, 'm/s': YEL})
        s9.chart(v, 120, 1050, 840, 220, T_ALT, ALT, ts_, YEL, fade_in(tl, 5.8, 0.4), lo=0, hi=155, label='HEIGHT', unit_=' m', marks=[(T_CUT, ORA, 'engine off')])
    if k == 5:
        s9.chart(v, 120, 330, 840, 220, T_ALT, ALT, ts_, YEL, 1 - fade_in(t, TL.at(5, T_HIT + 0.3), 0.3), lo=0, hi=155, label='HEIGHT', unit_=' m', marks=[(T_CUT, ORA, 'engine off')])
        a = fade_in(t, TL.at(5, T_HIT), 0.12)
        s9.title(v, f'{HIT_V:.1f} m/s', 'at touchdown. No flare.', a, y=360, col=RED)
    if k == 6:
        a = fade_in(tl, 0.2, 0.3)
        kit.code_card(v, ['case Phase::GLIDE:', '    g2.arot.run_glide(...);', '    break;', 'case Phase::FLARE:', 'case Phase::TOUCH_DOWN:', '    break;   // empty'],
                      x=90, y=250, a=a, size=32, hl={3: ORA, 4: ORA, 5: ORA}, title='ArduCopter 4.7.3  mode_autorotate.cpp')
        s9.caption(img, 'The flare, where a pilot trades speed for a soft landing, is still empty in 4.7.3', t, TL.st[6] + 0.4, TL.st[6] + 5.6, size=58, hl={'flare,': ORA, 'empty': ORA})
        s9.credit(v, [('Autorotation library: Matt Kear (Gone4Dirt), 2019', 34, WH), ('Later rework: Leonard Hall', 30, GRY)], fade_in(tl, 5.8, 0.4), y=1300)
        s9.endcard(v, fade_in(tl, 6.2, 0.4))
    v.over(img); return img

if os.environ.get('CONTACT'):
    fr = [int(x) for x in os.environ['CONTACT'].split(',')]
    kit.contact(sh, draw, frames=fr, path=f'/tmp/{NAME}.jpg', cols=4, wd=270); sys.exit()
sh.compose(draw)

# ---------------- music: tense cinematic, D minor, 92 bpm ----------------
def score(dur):
    s = Mu.Song(BPM, 'D', True)
    lo = s.part('cellos', 42, vol=104, pan=50, rev=50); hi = s.part('violins', 48, vol=86, pan=78, rev=60); trem = s.part('trem', 44, vol=72, pan=30, rev=64)
    brs = s.part('brass', 61, vol=92, pan=60, rev=55); pno = s.part('piano', 0, vol=96, pan=70, rev=70); dr = s.drums(Mu.KIT_STANDARD, vol=112, rev=45)
    Bb = [int(round(x / BEAT)) for x in TL.st]; bar = lambda b: b / 4
    D = [38, 45, 50]; prog = [(38, [50, 53, 57]), (34, [50, 53, 58]), (36, [48, 52, 55]), (33, [49, 52, 57])]   # Dm Bb C A
    def ostinato(b0, b1, vel=88):
        for b in range(b0, b1):
            r, ch = prog[(b // 4) % 4]
            for q in range(2): lo.n(b + q * 0.5, 0.45, r + (12 if q else 0), vel - 6 * q)
    def pads(b0, b1, vel=70, part=None):
        for b in range(b0, b1, 4): r, ch = prog[(b // 4) % 4]; (part or hi).chord(b, min(4, b1 - b) - 0.05, [c + 12 for c in ch], vel)
    def toms(b0, b1, vel=96):
        for b in range(b0, b1):
            if b % 4 in (0, 3): dr.n(b, 0.3, Mu.TOML, vel); dr.n(b + 0.5 if b % 4 == 3 else b + 0.75, 0.2, Mu.TOMM, vel - 20)
    def hit(b, vel=110): dr.n(b, 1.0, Mu.CRASH, vel); dr.n(b, 1.0, Mu.KICK, vel); lo.n(b, 3.5, 26, vel)
    motif = [(0, 74), (1.5, 72), (2, 69), (3, 70), (4, 69), (6, 65), (7, 67)]
    def piano(b0, vel=84):
        for o, p in motif: pno.n(b0 + o, 0.9, p, vel)
    # 0 hook: hit on the cut, tremolo
    hit(Bb[0] + 2); trem.chord(Bb[0], Bb[1] - Bb[0], [62, 65, 69], 70)
    # 1 spool up and climb: ostinato builds with a piano motif
    ostinato(Bb[1], Bb[2], 80); pads(Bb[1] + 4, Bb[2], 60); piano(Bb[1] + 2)
    # 2 cruise: full pulse, brass swell into the cut
    ostinato(Bb[2], Bb[3], 92); toms(Bb[2], Bb[3]); brs.chord(Bb[3] - 3, 3, [50, 57, 62], 96); s.cue(Bb[3] - 4, 'riser')
    # 3 the cut: everything stops on the engine, a single low heartbeat
    hit(Bb[3]); bcut = int(round(TL.at(3, T_CUT) / BEAT))
    for b in range(bcut + 1, Bb[4], 2): dr.n(b, 0.4, Mu.KICK, 84); dr.n(b + 0.4, 0.4, Mu.KICK, 70)
    trem.chord(bcut, Bb[4] - bcut, [50, 51], 66)
    # 4 glide: rebuilds, violins carry the line
    ostinato(Bb[4], Bb[5], 86); pads(Bb[4], Bb[5], 72); piano(Bb[4] + 4, 88); toms(Bb[4] + 4, Bb[5], 90)
    # 5 touchdown: hit on impact, then air
    ostinato(Bb[5], Bb[5] + 6, 94); brs.chord(Bb[5] + 2, 4, [50, 53, 57, 62], 100)
    hit(int(round(TL.at(5, T_HIT) / BEAT)), 118)
    # 6 the empty flare: quiet piano and pads, ends on D minor
    pads(Bb[6], Bb[7] - 1, 60, trem); piano(Bb[6] + 2, 70); lo.n(Bb[7] - 4, 4, 38, 90); hi.chord(Bb[7] - 4, 4, [62, 65, 69, 74], 80)
    return s.render(dur)

dur = sh.n / 30; mus = score(dur)
# sound tied to the picture: the rotor (blade slap at blade-pass rate, level by camera distance) and the engine whine (on until the cut)
cam, _ = sh.all_cam(); dist = np.linalg.norm(cam - P, axis=1)
lvl = np.clip(8.0 / np.maximum(dist, 3.0), 0, 1.3) * np.clip(r_ / 1500, 0, 1)
eng = (RUN.servo(ts, 8) > 1500).astype(float); eng = np.convolve(eng, np.ones(9) / 9, 'same')
f_bp = s9.per_sample(dur, r_ / 60 * 2); lv = s9.per_sample(dur, lvl)
slap = s9.tone_layer(len(f_bp), f_bp, lv, harm=10, seed=2, hiss=0.5, band=(150, 900)) * 0.05
whine = s9.tone_layer(len(f_bp), s9.per_sample(dur, 900 + 600 * eng), s9.per_sample(dur, lvl * eng), harm=3, seed=3) * 0.012
thud = C.thud(dur, [TL.at(5, T_HIT)], amp=0.5, seed=5)
s9.finish(sh, mus, slap + whine + thud[:len(slap)])
