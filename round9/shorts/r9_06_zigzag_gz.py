"""Round 9, short 6: fly one crop row by hand, and ArduPilot's ZigZag mode sprays the rest of the field by itself.
Real flight: ArduCopter 4.7.3 SITL 'quad' (flights/fly_zigzag.py) with AC_Sprayer on SERVO9 (pump) and SERVO10 (spinner).
Point B saved, one row flown by hand, point A saved, then ZigZag Auto: 7 lines, 5 m apart.
Everything on screen comes from the dataflash log: position, attitude, motor outputs (RCOU 1-4), pump (RCOU 9).
The ground (crop rows, the sprayed swath, the drone's shadow) is painted per pixel; the swath is 5 m (ZIGZ_SIDE_DIST)."""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib9'))
import r9, numpy as np, kit, look, render as R, scenery as S, music as Mu, comp as C
import s9, vehicles as V
from PIL import Image, ImageDraw
from s9 import W, H, Shot, Vec, window, fade_in, WH, ORA, CYA, GRN, YEL, RED, GRY

NAME = 'r9_06_zigzag'
RUN = s9.Run('zigzag')
T_B = RUN.t('point B stored'); T_A = RUN.t('point A stored'); T_AUTO = RUN.t('moving to right'); T_MAN = RUN.t('manual control')
T_LINE = [RUN.t(f'(line {k}/7)') for k in range(1, 8)]; T_HIT = RUN.t('SIM Hit ground'); T_DIS = RUN.t('Disarming')
print('events', T_B, T_A, T_AUTO, T_MAN, T_HIT, [round(x, 1) for x in T_LINE])
BPM = 120; BEAT = 60 / BPM
GEAR = 0.32                                           # legs reach 0.42 m under the c.g., SITL rests the c.g. at 0.1 m
def dp(ts): p = RUN.pos(ts).copy(); p[:, 2] += GEAR; return p
def pump(ts): return np.clip((RUN.servo(ts, 9) - 1100) / 800 * 100, 0, 100)        # % (SERVO9 1100-1900)
def spd(ts): return np.linalg.norm(RUN.vel(ts)[:, :2], axis=1)
def thr(ts): return np.clip((np.mean([RUN.servo(ts, k) for k in (1, 2, 3, 4)], axis=0) - 1000) / 1000, 0, 1)

# field frame: rows run along the line the pilot flew (B -> A), lateral axis to its right
PB = RUN.pos([T_B])[0]; PA = RUN.pos([T_A])[0]
DV = (PA - PB)[:2]; DV /= np.linalg.norm(DV); EV = np.array([DV[1], -DV[0]])
def fld(xy): r = xy - PB[:2]; return r @ EV, r @ DV                         # (lateral u, along w), metres
U0, U1, W0, W1 = -9.0, 46.0, -7.0, 47.0                                  # crop block
CEN = np.r_[PB[:2] + EV * 17.5 + DV * 20.0, 0.0]

look.STYLES['farm'] = dict(look.STYLES['day']); look.STYLES['farm'].update(sun_e=38, sun_a=215, haze_d=1600, cloud=0.4)
SD = look.sundir(38, 215)
sh = kit.Short(NAME, 'farm', hfov=0.82)
sh.add(Shot(s9.seg(163.0, 169.0, 8, BEAT), s9.chase(RUN, 4.6, 0.9, side=3.4, sm=9, ahead=1.2, pfn=dp)))                          # 0 hook
def c1(ts):
    p = kit.smooth(dp(ts), 15); s = np.linspace(0, 1, len(ts))
    side = np.r_[EV, 0]; fw = np.r_[DV, 0]
    cam = p - fw[None] * (5.5 - 2.0 * s)[:, None] - side[None] * (3.2 + 0.8 * s)[:, None] + np.c_[0 * s, 0 * s, 0.6 + 1.2 * s]
    cam[:, 2] = np.maximum(cam[:, 2], 1.0)
    return kit.smooth(cam, 25), p + fw * 1.5
sh.add(Shot(s9.seg(53.0, 79.0, 18, BEAT), c1))                                                                         # 1 the hand-flown row
def c2(ts):
    p = kit.smooth(dp(ts), 31); s = np.linspace(0, 1, len(ts)); e = s * s * (3 - 2 * s)
    fw = np.r_[DV, 0]; side = np.r_[EV, 0]
    cam = p + fw * (7 - 2 * e)[:, None] - side * (5 - 9 * e)[:, None] + np.c_[0 * s, 0 * s, 2.0 + 9.0 * e]
    return kit.smooth(cam, 21), p + side * (2.5 * e)[:, None]
sh.add(Shot(s9.seg(79.0, 99.0, 8, BEAT), c2))                                                                          # 2 A saved, switch to Auto
sh.add(Shot(s9.seg(99.0, 111.0, 12, BEAT), s9.chase(RUN, 5.5, 1.4, side=-3.6, sm=15, ahead=1.5, pfn=dp)))                 # 3 line 1
CAM4 = CEN + np.r_[-DV * 40.0, 44.0]
sh.add(Shot(s9.seg(111.0, 217.0, 20, BEAT), s9.fixed(CAM4, lambda ts: np.tile(CEN + np.r_[DV * 2.0, 0], (len(ts), 1)) * 0.75 + dp(ts) * 0.25, sm=41)))   # 4 lines 2-6, 10x
def c5(ts):
    p = kit.smooth(dp(ts), 21); s = np.linspace(0, 1, len(ts))
    fw = np.r_[DV, 0]; side = np.r_[EV, 0]
    cam = p - fw * 6.5 - side * 4.0 + np.c_[0 * s, 0 * s, 1.0 + 0 * s]; cam[:, 2] = np.maximum(cam[:, 2], 0.8)
    return kit.smooth(cam, 41), p + [0, 0, 0.3]
sh.add(Shot(s9.seg(217.0, 258.0, 12, BEAT), c5))                                                                       # 5 line 7, hand back, land
sh.add(Shot(s9.seg(258.0, 262.0, 16, BEAT), s9.orbit(lambda ts: np.tile(CEN, (len(ts), 1)), 38.0, 30.0, 250, 300, tz=0.0)))  # 6 the field, sprayed
TL = s9.Timeline(sh); print('starts', TL.st, 'secs', round(sh.n / 30, 1))
SPD = [s.segs[0][2] for s in sh.shots]

# ---------------- sprayed swath: when each 0.2 m cell got wet ----------------
CELL = 0.2; NU = int((U1 - U0) / CELL); NW = int((W1 - W0) / CELL)
NZ1, NZ2, NZ3 = look.noise(61, 2.0), look.noise(62, 1.6), look.noise(63, 2.4)
def build_wet():
    tt = np.arange(T_B, T_MAN + 2, 0.05); p = RUN.pos(tt); on = pump(tt) > 4
    u, w = fld(p[:, :2]); WT = np.full((NU, NW), np.inf)
    gu, gw = np.meshgrid(U0 + (np.arange(NU) + 0.5) * CELL, W0 + (np.arange(NW) + 0.5) * CELL, indexing='ij')
    rad = 2.5 + 0.35 * look.sample(NZ1, gu / 9.0, gw / 9.0) + 0.15 * look.sample(NZ2, gu / 2.0, gw / 2.0)
    for t_, uu, ww, o in zip(tt, u, w, on):
        if not o: continue
        i0 = int((uu - 3.5 - U0) / CELL); i1 = int((uu + 3.5 - U0) / CELL) + 1; j0 = int((ww - 3.5 - W0) / CELL); j1 = int((ww + 3.5 - W0) / CELL) + 1
        i0, j0 = max(i0, 0), max(j0, 0); i1, j1 = min(i1, NU), min(j1, NW)
        if i1 <= i0 or j1 <= j0: continue
        d = np.hypot(gu[i0:i1, j0:j1] - uu, gw[i0:i1, j0:j1] - ww) < rad[i0:i1, j0:j1]
        blk = WT[i0:i1, j0:j1]; blk[d] = np.minimum(blk[d], t_ + 0.35)              # droplets take ~0.35 s to land
    return WT
WT = build_wet()

HZ = np.array(look.STYLES['farm']['haze_col'], float)
def ground(P, D, dist, foot, t, dpos):
    x, y = P[:, 0], P[:, 1]; u, w = fld(np.c_[x, y]); n = len(P)
    n1 = look.sample(NZ1, x / 40.0, y / 40.0); n2 = look.sample(NZ2, x / 7.0, y / 7.0); n3 = look.sample(NZ3, x / 1.3, y / 1.3)
    grass = np.array([92, 128, 58.0]) * (1 + 0.10 * n1 + 0.06 * n2 + 0.05 * n3)[:, None]
    # crop rows 0.76 m apart, plants ~0.42 m wide; anti-aliased by the pixel footprint
    ph = (u / 0.76) % 1.0; d_edge = (np.abs(ph - 0.5) - 0.21 / 0.76) * 0.76          # <0 inside a plant row
    aa = np.maximum(foot * 0.7, 0.02); cov = np.clip(0.5 - d_edge / aa, 0, 1)
    far = np.clip((foot - 0.18) / 0.35, 0, 1); cov = cov * (1 - far) + (0.42 / 0.76) * far
    leaf = np.array([64, 118, 40.0]) * (1 + 0.14 * n2 + 0.10 * n3 + 0.06 * n1)[:, None]
    soil = np.array([112, 86, 62.0]) * (1 + 0.08 * n2 + 0.06 * n3)[:, None]
    crop = leaf * cov[:, None] + soil * (1 - cov[:, None])
    inf_ = (u > U0) & (u < U1) & (w > W0) & (w < W1)
    track = ((u > U0 - 3.0) & (u < U1 + 3.0) & (w > W0 - 3.0) & (w < W1 + 3.0)) & ~inf_
    col = np.where(inf_[:, None], crop, grass)
    col = np.where(track[:, None], np.array([150, 128, 98.0]) * (1 + 0.07 * n2 + 0.05 * n3)[:, None], col)
    # wet: darker, a touch bluer, fades in as the droplets land
    iu = np.clip(((u - U0) / CELL).astype(int), 0, NU - 1); iw = np.clip(((w - W0) / CELL).astype(int), 0, NW - 1)
    wt = WT[iu, iw]; wet = np.clip((t - wt) / 0.6, 0, 1) * inf_
    fresh = np.clip(1 - (t - wt) / 2.5, 0, 1) * wet
    col = col * (1 - 0.40 * wet[:, None]) + np.array([10, 38, 46.0]) * (0.30 * wet[:, None]) + np.array([60, 80, 90.0]) * (0.25 * fresh[:, None])
    # the drone's shadow, cast along the sun onto z = 0
    h = dpos[2]; sc = dpos[:2] - SD[:2] / SD[2] * h
    r = np.hypot(x - sc[0], y - sc[1]); sh_ = np.clip(1 - (r - 0.55) / 0.5, 0, 1) * 0.45 * np.clip(1 - h / 25, 0, 1)
    col = col * (1 - sh_[:, None])
    hz = (1 - np.exp(-dist / 1600.0))[:, None]
    return col * (1 - hz) + HZ * hz

# ---------------- world: farm edge, tree lines, a barn ----------------
rng = np.random.default_rng(6)
trees = ''
for k in range(170):
    a = rng.uniform(0, 6.28); rr = rng.uniform(90, 420); x = CEN[0] + rr * math.cos(a); y = CEN[1] + rr * math.sin(a)
    if k % 3: trees += R.mesh_tree(f'tr{k}', round(x, 1), round(y, 1), k=int(rng.integers(0, 6)), yaw=rng.uniform(0, 6.28), scale=round(rng.uniform(1.0, 1.6), 2))
    else: trees += S.pine(f'pn{k}', round(x, 1), round(y, 1), rng.uniform(9, 15))
for j in range(26):                                                       # windbreak along the far end of the field
    q = PB[:2] + DV * (W1 + 14 + rng.normal(0, 1.2)) + EV * (-20 + j * 3.4)
    trees += R.mesh_tree(f'wb{j}', round(q[0], 1), round(q[1], 1), k=int(rng.integers(0, 6)), yaw=rng.uniform(0, 6.28), scale=1.3)
bq = PB[:2] + EV * (U0 - 22) + DV * 12
trees += R.house('barn', round(bq[0], 1), round(bq[1], 1), w=14, d=10, h=8, yaw=math.atan2(DV[1], DV[0]), col=(0.62, 0.16, 0.12), roof=(0.32, 0.33, 0.35))
for j in range(6):
    q = PB[:2] + EV * (U0 - 9 + rng.uniform(-2, 2)) + DV * (W0 - 4 + j * 2.2); trees += S.hay_bale(f'hb{j}', round(q[0], 1), round(q[1], 1), rng.uniform(0, 3))
sh.scene = S.terrain('r9_farm', seed=31, r_flat=320, r_out=6000, hmax=110, tex='grass.png', col=(0.70, 0.82, 0.55)) + trees
sh.ground_xml = ''                                                        # keyed: the field is painted per pixel

SPR = V.sprayer()
ts = sh.all_ts(); n = len(ts)
P = dp(ts); Rb = RUN.rot(ts); th = thr(ts); on = th > 0.12
spin = np.cumsum(np.where(on, 0.55 + 0.5 * th, 0.0) * 2 * math.pi * 0.9 / 30 * 6)
ang = {f'p{k}': spin * (1 if k % 2 else -1) + k for k in range(4)}
hide = {f'd{k}': ~on for k in range(4)}
ents = SPR.entries('spr', P, Rb, ang=ang, hide=hide)
sh.render(SPR.models('spr'), ents)
sh.render_mask(SPR.models('spr'), ents)

# ---------------- graphics ----------------
NOZ = np.c_[np.full(7, 0.05), np.linspace(-0.78, 0.78, 7), np.full(7, -0.31)]
def spray(i, ts_, img):
    """droplets from the 7 nozzles: emitted over the last 0.9 s (sim), pushed down by the rotor wash, fanning out."""
    ages = np.arange(0.0, 0.9, 0.03); te = ts_ - ages
    pp = pump(te); ok = pp > 4
    if not ok.any(): return img
    pe = dp(te); Re = RUN.rot(te); ve = RUN.vel(te)
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); dr = ImageDraw.Draw(lay)
    rng_ = np.random.default_rng(7)
    for k in range(7):
        nz = Re.apply(np.tile(NOZ[k], (len(te), 1))) + pe
        lat = Re.apply(np.tile([0, NOZ[k][1], 0], (len(te), 1)))
        jit = rng_.normal(0, 1, (len(te), 3)) * np.c_[0.25, 0.25, 0.05]
        p = nz + ve * (0.25 * ages)[:, None] + lat * (0.9 * ages)[:, None] + jit * ages[:, None] - np.c_[0 * ages, 0 * ages, 2.6 * ages + 2.0 * ages ** 2]
        q = p - np.c_[0 * ages, 0 * ages, -0.22]
        good = ok & (p[:, 2] > 0.02)
        u0, k0 = s9.proj(sh, i, p); u1, k1 = s9.proj(sh, i, q)
        cam, _ = sh.cam_at(i); dd = np.linalg.norm(p - cam, axis=1)
        for j in np.where(good & k0 & k1)[0]:
            a = int(110 * (pp[j] / 50) ** 0.5 * (1 - ages[j] / 0.9)); wd = max(1, int(round(14 / max(dd[j], 2.0))))
            dr.line([tuple(u1[j][:2]), tuple(u0[j][:2])], fill=(232, 244, 255, max(0, min(a, 170))), width=wd)
    if getattr(sh, 'masks', None):
        m = look.mask_alpha(sh.masks[i]); m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)) / 255.0
        al = np.asarray(lay)[..., 3] * (1 - m * 0.85); arr = np.asarray(lay).copy(); arr[..., 3] = al.astype(np.uint8); lay = Image.fromarray(arr)
    img.alpha_composite(lay); return img

def pin(v, i, xy, label, col, a):
    if a <= 0: return
    base = np.r_[xy, 0.0]; s9.line3(v, sh, i, [base, base + [0, 0, 2.2]], col, 5, a)
    s9.tag3(v, sh, i, base + [0, 0, 2.2], label, col, a, up=70, size=36)

def gauges(v, ts_, a):
    pc = float(pump([ts_])[0]); sp = float(spd([ts_])[0])
    s9.gauge(v, 210, 330, 115, sp, 0, 6, 'SPEED', f'{sp:.1f} m/s', YEL, a)
    s9.gauge(v, W - 210, 330, 115, pc, 0, 60, 'PUMP', f'{pc:.0f}%', CYA, a)

def draw(i, sh):
    k, ts_, t, tl, L = TL.frame(i)
    img = sh.base(i, ground_fn=lambda P_, D_, d_, f_: ground(P_, D_, d_, f_, ts_, dp([ts_])[0]))
    img = spray(i, ts_, img); v = Vec()
    if k == 0:
        a = fade_in(tl, 0.3, 0.15) * (1 - fade_in(tl, L - 0.3, 0.3))
        s9.title(v, 'FLY ONE ROW', 'and ArduPilot sprays the rest', a, y=300, col=GRN)
    if k == 1:
        pin(v, i, PB[:2], 'B', ORA, fade_in(ts_, T_B, 0.3))
        s9.caption(img, 'One row, flown by hand. ArduPilot saves where it starts', t, TL.st[1] + 0.2, TL.st[1] + 4.3, size=60, hl={'hand.': YEL})
        s9.caption(img, 'The pump follows the speed: 2.3 m/s gets 23%', t, TL.st[1] + 4.5, TL.st[2] - 0.1, size=60, hl={'2.3': YEL, 'm/s': YEL, '23%': CYA})
        gauges(v, ts_, fade_in(tl, 4.3, 0.3))
    if k == 2:
        pin(v, i, PB[:2], 'B', ORA, 1.0); pin(v, i, PA[:2], 'A', ORA, fade_in(ts_, T_A, 0.3))
        s9.caption(img, 'Save the end too. Then flip one switch: AUTO', t, TL.st[2] + 0.2, TL.st[3] - 0.1, size=62, hl={'AUTO': GRN})
        a = fade_in(ts_, T_AUTO, 0.3)
        if a > 0:
            p0 = PA[:2] + EV * 0.0; p1 = PA[:2] + EV * 5.0
            u, ok = s9.proj(sh, i, [np.r_[p0, 0.3], np.r_[p1, 0.3]])
            if ok.all(): v.arrow(tuple(u[0][:2]), tuple(u[1][:2]), GRN, w=8, head=26, a=a); s9.tag(v, (u[0] + u[1]) / 2, '5 m', GRN, a, up=110)
    if k == 3:
        s9.caption(img, 'It steps 5 m over and flies the same line back, on its own', t, TL.st[3] + 0.2, TL.st[3] + 3.2, size=60, hl={'5': GRN, 'm': GRN})
        s9.caption(img, 'Twice the speed, twice the pump. Same spray per metre', t, TL.st[3] + 3.3, TL.st[4] - 0.1, size=60, hl={'twice': CYA})
        gauges(v, ts_, fade_in(tl, 0.2, 0.3))
    if k == 4:
        ln = sum(1 for x in T_LINE if ts_ >= x)
        s9.pill(v, f'LINE {ln} / 7', W / 2, 300, GRN, fade_in(tl, 0.2, 0.3), size=52)
        s9.pill(v, f'{SPD[4]:.0f}x speed', W / 2, 390, GRY, fade_in(tl, 0.2, 0.3) * 0.9, size=32)
        s9.caption(img, 'Every line parallel to the one the pilot flew, 5 m apart', t, TL.st[4] + 0.3, TL.st[4] + 4.8, size=60, hl={'parallel': GRN})
        s9.caption(img, 'The pump stops on every turn, so nothing gets sprayed twice', t, TL.st[4] + 5.0, TL.st[5] - 0.1, size=60, hl={'stops': CYA})
    if k == 5:
        s9.caption(img, 'Line 7 of 7. Then it hands control back', t, TL.st[5] + 0.2, TL.at(5, T_MAN + 4), size=62, hl={'7': GRN})
        s9.caption(img, 'One row by hand. Seven by itself', t, TL.at(5, T_MAN + 4.2), TL.st[6] - 0.1, size=64, hl={'Seven': GRN})
    if k == 6:
        a = fade_in(tl, 0.2, 0.3)
        kit.code_card(v, ['float ground_speed = velocity.xy().length() * 100.0;', '...', 'float pos = ground_speed * _pump_pct_1ms;',
                          'SRV_Channels::move_servo(k_sprayer_pump, pos, 0, 10000);'],
                      x=60, y=250, a=a, size=27, hl={2: CYA}, title='ArduPilot  AC_Sprayer.cpp')
        s9.caption(img, 'The whole trick: pump = speed x rate', t, TL.st[6] + 0.3, TL.st[6] + 3.6, size=62, hl={'speed': YEL, 'rate': CYA})
        s9.credit(v, [('ZigZag mode: CAO Muqing, 2018', 34, WH), ('ZigZag Auto: Tatsuya Yamaguchi, 2020', 32, WH), ('Sprayer: Randy Mackay, 2013', 30, GRY)],
                  fade_in(tl, 3.6, 0.4), y=1240)
        s9.endcard(v, fade_in(tl, 4.0, 0.4), l2='Real ArduPilot SITL flight. Drone drawn as an ag sprayer.')
    v.over(img); return img

if os.environ.get('CONTACT'):
    fr = [int(x) for x in os.environ['CONTACT'].split(',')]
    kit.contact(sh, draw, frames=fr, path=f'/tmp/{NAME}.jpg', cols=4, wd=270); sys.exit()
sh.compose(draw)

# ---------------- music: bluegrass in G, 120 bpm ----------------
def score(dur):
    s = Mu.Song(BPM, 'G', False)
    gtr = s.part('guitar', 25, vol=92, pan=50, rev=30); bass = s.part('bass', 32, vol=104, pan=64, rev=20)
    bjo = s.part('banjo', 105, vol=90, pan=82, rev=28); fid = s.part('fiddle', 110, vol=88, pan=40, rev=45)
    mnd = s.part('mando', 24, vol=70, pan=95, rev=25); dr = s.drums(Mu.KIT_BRUSH, vol=90, rev=30)
    Bb = [int(round(x / BEAT)) for x in TL.st]
    CH = {'G': (43, [55, 59, 62, 67]), 'C': (36, [55, 60, 64, 67]), 'D': (38, [57, 62, 66, 69])}
    prog = ['G', 'G', 'C', 'G', 'G', 'D', 'G', 'G']
    def chord_at(b): return CH[prog[(b // 4) % 8]]
    def boomchick(b0, b1, vel=84):
        for b in range(b0, b1):
            r, ch = chord_at(b)
            if b % 2 == 0: bass.n(b, 0.8, r + (7 if b % 4 == 2 else 0), vel + 8)
            else: gtr.chord(b, 0.35, ch, vel, strum=0.012)
    def chop(b0, b1, vel=70):
        for b in range(b0, b1):
            if b % 2: mnd.chord(b, 0.12, [c + 12 for c in chord_at(b)[1][1:]], vel)
    ROLL = [1, 2, 3, 1, 2, 3, 1, 3]
    def banjo(b0, b1, vel=82):
        for b in range(b0, b1):
            ch = chord_at(b)[1]
            for e in range(2):
                idx = ROLL[(b * 2 + e) % 8]; pch = 67 if idx == 3 and e % 2 else ch[idx]
                bjo.n(b + e * 0.5, 0.45, pch, vel - (8 if e else 0))
    def brush(b0, b1, vel=70):
        for b in range(b0, b1): dr.n(b, 0.2, Mu.SNARE if b % 2 else Mu.KICK, vel if b % 2 else vel + 10)
    TUNE = [(0, 67, 1), (1, 69, 0.5), (1.5, 71, 0.5), (2, 74, 1), (3, 71, 1), (4, 69, 1), (5, 67, 0.5), (5.5, 64, 0.5), (6, 62, 2),
            (8, 67, 1), (9, 71, 1), (10, 72, 1), (11, 71, 0.5), (11.5, 69, 0.5), (12, 67, 1), (13, 66, 1), (14, 67, 2)]
    def fiddle(b0, vel=86, oct_=0):
        for o, p, d in TUNE: fid.n(b0 + o, d * 0.95, p + oct_, vel)
    # 0 hook: the full band, already rolling
    boomchick(Bb[0], Bb[1], 88); banjo(Bb[0], Bb[1], 84); brush(Bb[0], Bb[1])
    # 1 by hand: just guitar and bass, the fiddle states the tune
    boomchick(Bb[1], Bb[2], 80); fiddle(Bb[1] + 2, 80)
    # 2 save A, flip to auto: a pickup run, banjo enters on the switch
    boomchick(Bb[2], Bb[3], 84); b_auto = int(round(TL.at(2, T_AUTO) / BEAT)); banjo(b_auto, Bb[3], 80)
    for o, p in enumerate([62, 64, 66]): fid.n(Bb[3] - 1.5 + o * 0.5, 0.45, p, 88)
    # 3 line 1: banjo rolls (the machine), mandolin chop
    boomchick(Bb[3], Bb[4], 90); banjo(Bb[3], Bb[4], 88); chop(Bb[3], Bb[4]); brush(Bb[3], Bb[4])
    # 4 time-lapse: the breakdown, fiddle up an octave
    boomchick(Bb[4], Bb[5], 92); banjo(Bb[4], Bb[5], 90); chop(Bb[4], Bb[5], 76); brush(Bb[4], Bb[5], 76); fiddle(Bb[4] + 2, 92, 12)
    # 5 last line and landing: back down, tune once more
    boomchick(Bb[5], Bb[6] - 2, 84); banjo(Bb[5], Bb[5] + 8, 80); fiddle(Bb[5] + 4, 84)
    # 6 the field: a classic tag ending on G
    bass.n(Bb[6], 1, 43, 96); gtr.chord(Bb[6], 2, [55, 59, 62, 67], 88, strum=0.03)
    end = Bb[7] - 4
    for o, p in [(0, 62), (0.5, 64), (1, 66), (1.5, 67), (2.5, 62)]: bjo.n(end - 4 + o, 0.4, p, 86)
    gtr.chord(end, 3.5, [55, 59, 62, 67], 92, strum=0.03); bass.n(end, 3, 43, 100); fid.n(end, 3.5, 79, 84)
    return s.render(dur)

dur = sh.n / 30; mus = score(dur)
# sound tied to the picture: the four props (pitch follows throttle, level follows camera distance) and the spray hiss
cam, _ = sh.all_cam(); dist = np.linalg.norm(cam - P, axis=1)
lvl = np.clip(6.0 / np.maximum(dist, 2.5), 0, 1.3) * on
f_hum = s9.per_sample(dur, 90 + 120 * th); lv = s9.per_sample(dur, lvl)
hum = s9.tone_layer(len(f_hum), f_hum, lv, harm=8, seed=2, hiss=0.7, band=(200, 1400)) * 0.035
from scipy.signal import butter, sosfilt
pp = pump(ts) / 50.0; hl = s9.per_sample(dur, np.clip(pp, 0, 1.2) * np.clip(5.0 / np.maximum(dist, 2.5), 0, 1.2))
hiss = sosfilt(butter(2, (2500, 9000), 'bandpass', fs=s9.SR, output='sos'), np.random.default_rng(9).standard_normal(len(hl))) * hl * 0.03
s9.finish(sh, mus, hum + hiss)
