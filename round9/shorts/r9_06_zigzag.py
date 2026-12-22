"""Round 9, short 6: fly one crop row by hand, and ArduPilot's ZigZag mode sprays the rest of the field by itself.
Real flight: ArduCopter 4.7.3 SITL 'quad' (flights/fly_zigzag.py) with AC_Sprayer on SERVO9 (pump).
Point B saved, one row flown by hand, point A saved, then ZigZag Auto: 7 lines, 5 m apart.
Everything on screen comes from the dataflash log: position, attitude, motor outputs (RCOU 1-4), pump (RCOU 9).
The crop field is a shader in the page; the sprayed swath is a texture of 'when each 20 cm cell got wet', built from
the logged track and pump, and the spray droplets are particles launched from the 7 nozzles.
Toy-world look: three.js in headless Chromium (round9/wii). The Gazebo cut of this short is r9_06_zigzag_gz.py."""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib9'))
import r9, numpy as np, kit, look, music as Mu, comp as C
import s9, vehicles as V, toys, wii, wiiui as U
from s9 import W, H, Shot, Vec, fade_in

NAME = 'r9_06_zigzag'
RUN = s9.Run('zigzag')
T_B = RUN.t('point B stored'); T_A = RUN.t('point A stored'); T_AUTO = RUN.t('moving to right'); T_MAN = RUN.t('manual control')
T_LINE = [RUN.t(f'(line {k}/7)') for k in range(1, 8)]; T_HIT = RUN.t('SIM Hit ground'); T_DIS = RUN.t('Disarming')
print('events', T_B, T_A, T_AUTO, T_MAN, T_HIT, [round(x, 1) for x in T_LINE])
BPM = 120; BEAT = 60 / BPM
GEAR = 0.32                                           # skids reach 0.42 m under the c.g., SITL rests the c.g. at 0.1 m
def dp(ts): p = RUN.pos(ts).copy(); p[:, 2] += GEAR; return p
def pump(ts): return np.clip((RUN.servo(ts, 9) - 1100) / 800 * 100, 0, 100)        # % (SERVO9 1100-1900)
def spd(ts): return np.linalg.norm(RUN.vel(ts)[:, :2], axis=1)
def thr(ts): return np.clip((np.mean([RUN.servo(ts, k) for k in (1, 2, 3, 4)], axis=0) - 1000) / 1000, 0, 1)

PB = RUN.pos([T_B])[0]; PA = RUN.pos([T_A])[0]
DV = (PA - PB)[:2]; DV /= np.linalg.norm(DV); EV = np.array([DV[1], -DV[0]])
def fld(xy): r = xy - PB[:2]; return r @ EV, r @ DV                         # (lateral u, along w), metres
U0, U1, W0, W1 = -9.0, 46.0, -7.0, 47.0                                  # crop block
CEN = np.r_[PB[:2] + EV * 17.5 + DV * 20.0, 0.0]
FW = np.r_[DV, 0]; SIDE = np.r_[EV, 0]

def plan(parts, beats):
    tot = sum((b - a) / r for a, b, r in parts); g = tot / (beats * BEAT)
    return [(a, b, g * r) for a, b, r in parts]
def ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)

look.STYLES['farm9'] = dict(look.STYLES['day']); look.STYLES['farm9'].update(sun_e=42, sun_a=215)
sh = wii.WiiShort(NAME, 'farm9', hfov=0.82)
# 0 hook: line 3, the sprayer comes at a low camera in the crop and passes it in slow motion, mist and all
L3 = T_LINE[2]
def c0(ts):
    n = len(ts); s = ease(np.linspace(0, 1, n)); p = kit.smooth(dp(ts), 9); u = s9.heading(RUN, ts, 31)
    left = np.c_[-u[:, 1], u[:, 0], np.zeros(n)]
    cam = p + u * (3.2 - 6.4 * s)[:, None] + left * (2.4 + 0.4 * s)[:, None] + np.c_[np.zeros(n), np.zeros(n), -0.15 + 0.9 * s]
    cam[:, 2] = np.maximum(cam[:, 2], 0.55)
    return kit.smooth(cam, 9), p + [0, 0, -0.15]
sh.add(Shot(plan([(L3 + 3.0, L3 + 4.2, 1), (L3 + 4.2, L3 + 5.4, 0.22), (L3 + 5.4, L3 + 6.4, 1)], 9), c0))
# 1 the hand-flown row: low and to the side, then rising
def c1(ts):
    p = kit.smooth(dp(ts), 15); s = np.linspace(0, 1, len(ts))
    cam = p - FW[None] * (5.0 - 1.6 * s)[:, None] - SIDE[None] * (3.0 + 0.6 * s)[:, None] + np.c_[0 * s, 0 * s, 0.4 + 1.0 * s]
    cam[:, 2] = np.maximum(cam[:, 2], 0.9)
    return kit.smooth(cam, 25), p + FW * 1.2
sh.add(Shot(plan([(53.0, 79.0, 1)], 16), c1))
# 2 A saved, switch to Auto: swing round in front, rising
def c2(ts):
    p = kit.smooth(dp(ts), 31); s = np.linspace(0, 1, len(ts)); e = ease(s)
    cam = p + FW * (6 - 1.5 * e)[:, None] - SIDE * (4 - 8 * e)[:, None] + np.c_[0 * s, 0 * s, 1.4 + 5.5 * e]
    return kit.smooth(cam, 21), p + SIDE * (2.5 * e)[:, None]
sh.add(Shot(plan([(79.0, 99.0, 1)], 8), c2))
# 3 line 1: chase, then slow motion close on a prop and the boom
def c3(ts):
    n = len(ts); f = np.linspace(0, 1, n); p = kit.smooth(dp(ts), 11); u = s9.heading(RUN, ts, 41)
    left = np.c_[-u[:, 1], u[:, 0], np.zeros(n)]
    d = 6.0 - 3.6 * ease((f - 0.35) / 0.3)
    cam = p - u * (0.85 * d)[:, None] - left * (0.55 * d)[:, None] + np.c_[np.zeros(n), np.zeros(n), 0.25 + 0.20 * d]
    return kit.smooth(cam, 11), p + u * 0.4 - [0, 0, 0.12]
sh.add(Shot(plan([(99.0, 104.5, 1), (104.5, 106.3, 0.25), (106.3, 110.0, 1)], 14), c3))
# 4 lines 2-6 sped up: high over the field, the wet stripes filling in
CAM4 = CEN + np.r_[-DV * 21.0 - EV * 6.0, 20.0]
sh.add(Shot(plan([(111.0, 217.0, 1)], 20), s9.fixed(CAM4, lambda ts: np.tile(CEN + np.r_[DV * 4.0, 0], (len(ts), 1)) * 0.7 + dp(ts) * 0.3, sm=41)))
# 5 line 7, control handed back, landing: low ahead of it
def c5(ts):
    p = kit.smooth(dp(ts), 21); s = np.linspace(0, 1, len(ts))
    cam = p - FW * 6.0 - SIDE * 3.6 + np.c_[0 * s, 0 * s, 0.9 + 0 * s]; cam[:, 2] = np.maximum(cam[:, 2], 0.8)
    return kit.smooth(cam, 41), p + [0, 0, 0.2]
sh.add(Shot(plan([(217.0, 258.0, 1)], 12), c5))
# 6 the sprayed field, orbit
sh.add(Shot(plan([(258.0, 262.0, 1)], 16), s9.orbit(lambda ts: np.tile(CEN, (len(ts), 1)), 30.0, 24.0, 235, 290, tz=0.0)))
TL = s9.Timeline(sh); print('starts', [round(x, 2) for x in TL.st], 'secs', round(sh.n / 30, 1))

# ---------------- sprayed swath: sim time each 0.2 m cell got wet ----------------
CELL = 0.2; NU = int((U1 - U0) / CELL); NW = int((W1 - W0) / CELL)
def build_wet():
    rng = np.random.default_rng(3)
    tt = np.arange(T_B, T_MAN + 2, 0.05); p = RUN.pos(tt); on = pump(tt) > 4
    u, w = fld(p[:, :2]); WT = np.full((NU, NW), 1e9, np.float32)
    gu, gw = np.meshgrid(U0 + (np.arange(NU) + 0.5) * CELL, W0 + (np.arange(NW) + 0.5) * CELL, indexing='ij')
    wob = 0.25 * np.sin(gw / 3.1 + 1.3) + 0.15 * np.sin(gw / 1.3) + 0.1 * rng.standard_normal(gu.shape)
    rad = 2.5 + wob
    for t_, uu, ww, o in zip(tt, u, w, on):
        if not o: continue
        i0 = max(int((uu - 3.5 - U0) / CELL), 0); i1 = min(int((uu + 3.5 - U0) / CELL) + 1, NU)
        j0 = max(int((ww - 3.5 - W0) / CELL), 0); j1 = min(int((ww + 3.5 - W0) / CELL) + 1, NW)
        if i1 <= i0 or j1 <= j0: continue
        d = np.hypot(gu[i0:i1, j0:j1] - uu, gw[i0:i1, j0:j1] - ww) < rad[i0:i1, j0:j1]
        blk = WT[i0:i1, j0:j1]; blk[d] = np.minimum(blk[d], t_ + 0.35)              # droplets take ~0.35 s to land
    return WT
WT = build_wet()
sh.files['wet.bin'] = np.ascontiguousarray(WT.T)                             # rows along the field (v), columns across (u)

# ---------------- world ----------------
rng = np.random.default_rng(6); TREES = []; BALES = []
for k in range(190):
    a = rng.uniform(0, 6.28); rr = rng.uniform(75, 420); x = CEN[0] + rr * math.cos(a); y = CEN[1] + rr * math.sin(a)
    TREES.append([round(x, 1), round(y, 1), round(rng.uniform(1.0, 1.6), 2), 0 if k % 3 else 1])
for j in range(22):                                                       # windbreak along the far end of the field
    q = PB[:2] + DV * (W1 + 12 + rng.normal(0, 1.0)) + EV * (-16 + j * 3.2); TREES.append([round(q[0], 1), round(q[1], 1), 1.25, 0])
for j in range(7):
    q = PB[:2] + EV * (U0 - 8 + rng.uniform(-2, 2)) + DV * (W0 - 2 + j * 2.6); BALES.append([round(q[0], 1), round(q[1], 1), float(rng.uniform(0, 3))])
CLOUDS = [[float(CEN[0] + rng.uniform(-2500, 2500)), float(CEN[1] + rng.uniform(-2500, 2500)), float(rng.uniform(380, 700)), float(rng.uniform(50, 110))] for _ in range(26)]
corner = lambda u, w: PB[:2] + EV * u + DV * w
TR = 3.0; c00, c10, c11, c01 = corner(U0 - TR / 2, W0 - TR / 2), corner(U1 + TR / 2, W0 - TR / 2), corner(U1 + TR / 2, W1 + TR / 2), corner(U0 - TR / 2, W1 + TR / 2)
PATHS = [dict(x0=float(a[0]), y0=float(a[1]), x1=float(b[0]), y1=float(b[1]), w=TR, col=[0.80, 0.66, 0.46]) for a, b in ((c00, c10), (c10, c11), (c11, c01), (c01, c00))]
FC = corner((U0 + U1) / 2, (W0 + W1) / 2)
FIELD = dict(cx=float(FC[0]), cy=float(FC[1]), ang=float(math.atan2(EV[1], EV[0])), u0=U0, u1=U1, v0=W0, v1=W1, spacing=0.76, row_w=0.42,
             leaf=[0.36, 0.72, 0.22], soil=[0.66, 0.50, 0.32], wet='wet.bin', nu=NU, nv=NW, wet_col=[0.18, 0.42, 0.44])
sh.world = wii.world('farm9', trees=TREES, bales=BALES, clouds=CLOUDS, fields=[FIELD], ground=dict(paths=PATHS))
sh.blobs = [dict(ent='spr__base', r=1.25, op=0.42, fade=12)]

# barn by the field
import sdfmesh as SD
from rig import Rig
BQ = corner(U0 - 22, 12)
def barn():
    r = Rig('barn_wii', dict(red=V.M((0.86, 0.22, 0.18), 0.4, 0.0, 0.4), roof=V.M((0.40, 0.42, 0.48), 0.4, 0.0, 0.5), white=V.M((0.97, 0.96, 0.93), 0.4)))
    def walls(p): return SD.round_box(p, (0, 0, 3.0), (5.0, 7.0, 3.0), 0.25)
    def roof(p):
        x, y, z = p[..., 0], p[..., 1], p[..., 2]
        d2 = SD.poly2d(x, z, [(-5.6, 5.8), (0, 9.4), (5.6, 5.8), (5.6, 5.3), (0, 8.9), (-5.6, 5.3)])
        return SD.slab(d2, y, 7.4, 0.12)
    def trim(p):
        return np.maximum(SD.round_box(p, (0, -7.0, 2.2), (1.8, 0.12, 2.2), 0.05), -SD.round_box(p, (0, -7.0, 2.2), (1.5, 0.3, 1.95), 0.03))
    r.add('base', dict(red=[SD.mesh(walls, (-5.3, -7.3, -0.1), (5.3, 7.3, 6.3), 0.08)], roof=[SD.mesh(roof, (-5.9, -7.7, 5.0), (5.9, 7.7, 9.7), 0.06)],
                       white=[SD.mesh(trim, (-2.1, -7.4, -0.1), (2.1, -6.6, 4.7), 0.03)]))
    return r.save()
BARN = barn()

SPR = toys.sprayer_wii()
ts = sh.all_ts(); n = len(ts)
SPD = np.concatenate([np.gradient(s.ts) * 30 for s in sh.shots])
P = dp(ts); Rb = RUN.rot(ts); th = thr(ts); on = th > 0.12
rpm = np.where(on, 2600 + 4200 * th, 0.0)
true = rpm / 60 * 2 * math.pi * SPD / 30; d_, ratio = V.apparent(true, SPD); spin = np.cumsum(d_)
ang = {f'p{k}': spin * (1 if k % 2 else -1) + k for k in range(4)}
hide = {f'd{k}': ~on | (ratio < 3.0) | (SPD < 0.6) for k in range(4)}
ents = SPR.entries('spr', P, Rb, ang=ang, hide=hide)
yaw = math.atan2(DV[1], DV[0]); from scipy.spatial.transform import Rotation as Rot
qb = Rot.from_euler('z', yaw).as_quat(); ents['barn__base'] = (np.tile([BQ[0], BQ[1], 0.0], (n, 1)), np.tile([qb[3], qb[0], qb[1], qb[2]], (n, 1)))

# spray droplets: from the 7 nozzles, over the last 0.9 s of sim time, pushed down by the rotor wash and fanning out
NOZ = np.c_[np.full(7, 0.05), np.linspace(-0.78, 0.78, 7), np.full(7, -0.31)]
AGES = np.arange(0.0, 0.9, 0.02); NJ = 2; K = 7 * len(AGES) * NJ
jit = np.random.default_rng(7).normal(0, 1, (7, len(AGES), NJ, 3)) * [0.22, 0.22, 0.04]
def droplets(ts_):
    te = ts_ - AGES; pp = pump(te); ok = pp > 4
    pe = dp(te); Re = RUN.rot(te); ve = RUN.vel(te); out = np.full((7, len(AGES), NJ, 3), [0, 0, -900.0])
    for k in range(7):
        nz = Re.apply(np.tile(NOZ[k], (len(te), 1))) + pe; lat = Re.apply(np.tile([0, NOZ[k][1], 0], (len(te), 1)))
        base = nz + ve * (0.25 * AGES)[:, None] + lat * (0.9 * AGES)[:, None] - np.c_[0 * AGES, 0 * AGES, 2.6 * AGES + 2.0 * AGES ** 2]
        for j in range(NJ):
            p = base + jit[k, :, j] * AGES[:, None] * 1.6
            good = ok & (p[:, 2] > 0.03); out[k, good, j] = p[good]
    return out.reshape(-1, 3)
sh.parts = [dict(name='spray', pos=np.stack([droplets(t_) for t_ in ts]), size=0.06, color=[0.88, 0.95, 1.0], opacity=0.75)]
sh.render(SPR.models('spr') + BARN.models('barn'), ents)

# ---------------- graphics ----------------
def pin(v, i, xy, label, col, a):
    if a <= 0: return
    base = np.r_[xy, 0.0]; top = base + [0, 0, 2.0]
    u, ok = s9.proj(sh, i, [base, top])
    if not ok.all(): return
    v.line([tuple(u[0][:2]), tuple(u[1][:2])], col, 8, a) if hasattr(v, 'line') else None
    U.tag(v, tuple(u[1][:2]), label, col, a, up=70, size=40)

def gauges(v, ts_, a):
    pc = float(pump([ts_])[0]); sp = float(spd([ts_])[0])
    U.gauge(v, 205, 440, 110, sp, 0, 6, 'SPEED', f'{sp:.1f}', U.ORA, a)
    U.gauge(v, W - 205, 440, 110, pc, 0, 60, 'PUMP', f'{pc:.0f}%', U.BLUE, a)

def draw(i, sh):
    k, ts_, t, tl, L = TL.frame(i)
    img = sh.base(i); v = Vec(); st = TL.st
    if k == 0:
        a = fade_in(tl, 0.3, 0.2) * (1 - fade_in(tl, L - 0.3, 0.3))
        U.title(v, 'FLY ONE ROW', None, a, col=U.GRN, size=112)
        U.pill(v, 'and ArduPilot sprays the rest', W / 2, 525, U.GRN, fade_in(tl, 0.7, 0.2) * (1 - fade_in(tl, L - 0.3, 0.3)), size=42)
        U.pill(v, 'slow motion', W / 2, 1300, U.SUB, fade_in(t, TL.at(0, L3 + 4.25), 0.2) * (1 - fade_in(t, TL.at(0, L3 + 5.35), 0.2)), size=32)
    if k == 1:
        pin(v, i, PB[:2], 'B', U.ORA, fade_in(ts_, T_B, 0.3))
        U.caption(v, 'One row, flown by hand. ArduPilot saves where it started', t, st[1] + 0.2, st[1] + 4.0, hl={'hand.': U.ORA})
        U.caption(v, 'The pump follows the speed: 2.3 m/s gets 23%', t, st[1] + 4.2, st[2] - 0.1, hl={'2.3 m/s': U.ORA, '23%': U.BLUE})
        gauges(v, ts_, fade_in(tl, 4.0, 0.3))
    if k == 2:
        pin(v, i, PB[:2], 'B', U.ORA, 1.0); pin(v, i, PA[:2], 'A', U.ORA, fade_in(ts_, T_A, 0.3))
        U.caption(v, 'Save the end too. Then flip one switch: AUTO', t, st[2] + 0.2, st[3] - 0.1, hl={'auto': U.GRN})
        a = fade_in(ts_, T_AUTO, 0.3)
        if a > 0:
            u, ok = s9.proj(sh, i, [np.r_[PA[:2], 0.3], np.r_[PA[:2] + EV * 5.0, 0.3]])
            if ok.all() and max(u[0][1], u[1][1]) < U.CAP_Y - 260 and min(u[0][1], u[1][1]) > U.SAFE_TOP + 160: v.arrow(tuple(u[0][:2]), tuple(u[1][:2]), U.GRN, w=9, head=26, a=a); U.tag(v, tuple((u[0] + u[1])[:2] / 2), '5 m', U.GRN, a, up=110)
    if k == 3:
        U.caption(v, 'It steps 5 m over and flies the same line back, on its own', t, st[3] + 0.2, TL.at(3, 104.5), hl={'5 m': U.GRN})
        U.caption(v, 'Twice the speed, twice the pump. Same spray per metre', t, TL.at(3, 104.6), st[4] - 0.1, hl={'twice': U.BLUE})
        gauges(v, ts_, fade_in(tl, 0.2, 0.3) * (1 - fade_in(tl, L - 0.3, 0.3)))
    if k == 4:
        ln = sum(1 for x in T_LINE if ts_ >= x)
        U.badge(v, f'LINE {ln} / 7', W / 2, 400, U.GRN, fade_in(tl, 0.2, 0.3), size=54)
        U.pill(v, f'{sh.shots[4].segs[0][2]:.0f}x speed', W / 2, 510, U.SUB, fade_in(tl, 0.3, 0.3), size=32)
        U.caption(v, 'Every line parallel to the one the pilot flew, 5 m apart', t, st[4] + 0.4, st[4] + 4.8, hl={'parallel': U.GRN})
        U.caption(v, 'The pump stops on every turn, so nothing gets sprayed twice', t, st[4] + 5.0, st[5] - 0.1, hl={'stops': U.BLUE})
    if k == 5:
        U.caption(v, 'Line 7 of 7. Then it hands control back', t, st[5] + 0.2, TL.at(5, T_MAN + 4), hl={'7': U.GRN})
        U.caption(v, 'One row by hand. Seven by itself', t, TL.at(5, T_MAN + 4.2), st[6] - 0.1, size=58, hl={'seven': U.GRN})
    if k == 6:
        a = fade_in(tl, 0.2, 0.3)
        U.code_card(v, ['ground_speed = velocity.xy().length() * 100.0;', '...', 'pos = ground_speed * _pump_pct_1ms;', 'move_servo(k_sprayer_pump, pos, 0, 10000);'],
                    x=60, y=300, a=a, size=25, hl={2: U.BLUE}, title='ArduPilot  AC_Sprayer.cpp')
        U.caption(v, 'The whole trick: pump = speed x rate', t, st[6] + 0.3, st[6] + 3.6, hl={'speed': U.ORA, 'rate': U.BLUE})
        U.credit(v, [('ZigZag mode: CAO Muqing, 2018', 32, U.INK), ('ZigZag Auto: Tatsuya Yamaguchi, 2020', 30, U.INK), ('Sprayer: Randy Mackay, 2013', 28, U.SUB)], fade_in(tl, 3.8, 0.4))
        U.endcard(v, fade_in(tl, 4.2, 0.4), l2='Real ArduPilot SITL flight. Drawn with three.js.')
    v.over(img); return img

if os.environ.get('CONTACT'):
    fr = [int(x) for x in os.environ['CONTACT'].split(',')]
    kit.contact(sh, draw, frames=fr, path=f'/tmp/{NAME}.jpg', cols=4, wd=270); U.report(NAME); sys.exit()
sh.compose(draw); U.report(NAME)

# ---------------- music: toy hoedown in G, 120 bpm (original): banjo and marimba rolls, whistle tune, pizz bass ----------------
def score(dur):
    s = Mu.Song(BPM, 'G', False)
    gtr = s.part('guitar', 25, vol=84, pan=50, rev=30); bass = s.part('bass', 45, vol=104, pan=64, rev=30)
    bjo = s.part('banjo', 105, vol=86, pan=82, rev=28); wh = s.part('whistle', 78, vol=92, pan=44, rev=55)
    mar = s.part('marimba', 12, vol=96, pan=30, rev=40); glk = s.part('glock', 9, vol=62, pan=70, rev=60)
    dr = s.drums(Mu.KIT_BRUSH, vol=88, rev=30)
    Bb = [int(round(x / BEAT)) for x in TL.st] + [int(round(dur / BEAT))]
    CH = {'G': (43, [55, 59, 62, 67]), 'C': (36, [55, 60, 64, 67]), 'D': (38, [57, 62, 66, 69]), 'Em': (40, [55, 59, 64, 67])}
    prog = ['G', 'G', 'C', 'G', 'Em', 'D', 'G', 'G']
    def chord_at(b): return CH[prog[(b // 4) % 8]]
    def boomchick(b0, b1, vel=84):
        for b in range(b0, b1):
            r, ch = chord_at(b)
            if b % 2 == 0: bass.n(b, 0.6, r + (7 if b % 4 == 2 else 0), vel + 8)
            else: gtr.chord(b, 0.3, ch, vel - 6, strum=0.012)
    ROLL = [1, 2, 3, 1, 2, 3, 1, 3]
    def banjo(b0, b1, vel=80):
        for b in range(b0, b1):
            ch = chord_at(b)[1]
            for e in range(2): bjo.n(b + e * 0.5, 0.45, ch[ROLL[(b * 2 + e) % 8]], vel - (8 if e else 0))
    def marimba(b0, b1, vel=80):
        for b in range(b0, b1):
            ch = chord_at(b)[1]
            for q in range(4): mar.n(b + q * 0.25, 0.22, ch[[0, 2, 1, 3][q]] + 12, vel - 10 * (q % 2))
    def brush(b0, b1, vel=70):
        for b in range(b0, b1): dr.n(b, 0.2, Mu.SNARE if b % 2 else Mu.KICK, vel if b % 2 else vel + 10); dr.n(b + 0.5, 0.1, Mu.SHAKER, 50)
    TUNE = [(0, 67, 1), (1, 69, 0.5), (1.5, 71, 0.5), (2, 74, 1), (3, 71, 1), (4, 69, 1), (5, 67, 0.5), (5.5, 64, 0.5), (6, 62, 2),
            (8, 67, 1), (9, 71, 1), (10, 72, 1), (11, 71, 0.5), (11.5, 69, 0.5), (12, 67, 1), (13, 66, 1), (14, 67, 2)]
    def tune(part, b0, vel=86, oct_=0):
        for o, p, d in TUNE: part.n(b0 + o, d * 0.95, p + oct_, vel)
    # 0 hook: the band already rolling; in the slow motion only a held glock chord and a marimba shimmer
    bs0 = int(TL.at(0, L3 + 4.2) / BEAT); be0 = int(np.ceil(TL.at(0, L3 + 5.4) / BEAT))
    boomchick(Bb[0], bs0, 88); banjo(Bb[0], bs0, 84); brush(Bb[0], bs0)
    for j in range(be0 - bs0): glk.n(bs0 + j, 0.9, [79, 83, 86, 91][j % 4], 60)
    mar.chord(bs0, be0 - bs0, [67, 71, 74], 60); dr.n(be0, 1, Mu.CRASH, 90); boomchick(be0, Bb[1], 88); banjo(be0, Bb[1], 84)
    # 1 by hand: guitar and bass, the whistle states the tune
    boomchick(Bb[1], Bb[2], 78); tune(wh, Bb[1] + 2, 80)
    # 2 save A, flip to auto: pickup run, banjo enters on the switch
    boomchick(Bb[2], Bb[3], 84); b_auto = int(round(TL.at(2, T_AUTO) / BEAT)); banjo(b_auto, Bb[3], 78)
    for o, p in enumerate([62, 64, 66]): wh.n(Bb[3] - 1.5 + o * 0.5, 0.45, p, 88)
    # 3 line 1: banjo rolls (the machine); slow motion: marimba only
    bs3 = int(TL.at(3, 104.5) / BEAT); be3 = int(np.ceil(TL.at(3, 106.3) / BEAT))
    boomchick(Bb[3], bs3, 90); banjo(Bb[3], bs3, 86); brush(Bb[3], bs3)
    marimba(bs3, be3, 76); dr.n(be3, 1, Mu.SPLASH, 80); boomchick(be3, Bb[4], 90); banjo(be3, Bb[4], 86); brush(be3, Bb[4])
    # 4 time-lapse: everyone, tune on glock + whistle an octave up
    boomchick(Bb[4], Bb[5], 92); banjo(Bb[4], Bb[5], 88); marimba(Bb[4], Bb[5], 70); brush(Bb[4], Bb[5], 76)
    tune(wh, Bb[4] + 2, 90, 12); tune(glk, Bb[4] + 2, 56, 12)
    # 5 last line and landing
    boomchick(Bb[5], Bb[6] - 2, 82); banjo(Bb[5], Bb[5] + 8, 78); tune(wh, Bb[5] + 4, 82)
    # 6 the field: tag ending on G
    bass.n(Bb[6], 1, 43, 96); gtr.chord(Bb[6], 2, [55, 59, 62, 67], 86, strum=0.03); marimba(Bb[6], Bb[6] + 8, 64)
    end = Bb[7] - 4
    for o, p in [(0, 62), (0.5, 64), (1, 66), (1.5, 67), (2.5, 62)]: bjo.n(end - 4 + o, 0.4, p, 84)
    gtr.chord(end, 3.5, [55, 59, 62, 67], 90, strum=0.03); bass.n(end, 3, 43, 100); wh.n(end, 3.5, 79, 80); glk.n(end, 3, 91, 64)
    return s.render(dur)

dur = sh.n / 30; mus = score(dur)
cam, _ = sh.all_cam(); dist = np.linalg.norm(cam - P, axis=1)
lvl = np.clip(6.0 / np.maximum(dist, 2.5), 0, 1.3) * on
f_hum = s9.per_sample(dur, (90 + 120 * th) * np.clip(SPD, 0.3, 1.0)); lv = s9.per_sample(dur, lvl)
hum = s9.tone_layer(len(f_hum), f_hum, lv, harm=8, seed=2, hiss=0.7, band=(200, 1400)) * 0.03
from scipy.signal import butter, sosfilt
pp = pump(ts) / 50.0; hl = s9.per_sample(dur, np.clip(pp, 0, 1.2) * np.clip(5.0 / np.maximum(dist, 2.5), 0, 1.2))
hiss = sosfilt(butter(2, (2500, 9000), 'bandpass', fs=s9.SR, output='sos'), np.random.default_rng(9).standard_normal(len(hl))) * hl * 0.025
s9.finish(sh, mus, hum + hiss)
