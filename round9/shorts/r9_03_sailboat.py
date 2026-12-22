"""Round 9, short 3: a sailboat told to go 350 m straight into the wind. It can't, so ArduPilot tacks it up a 50 m lane
(SAIL_XTRACK_MAX 25) at the no-go angle (SAIL_NO_GO_ANGLE 45), then runs home downwind with the sail eased out.
Real run: ArduRover 4.7.3 SITL 'sailboat' (flights/fly_sailboat.py), wind 5 m/s from the north.
From the log: position and heading, mainsail sheet (SAIL.MainOut, 0 tight .. 100 eased), rudder (RCOU C1), true wind
(WIND). The boom follows the apparent wind on the leeward side, held in by the logged sheet. The sim has no heel, so
the boat stays level; it only rides the drawn waves. Toy-world look: three.js in headless Chromium (round9/wii)."""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'lib9')); sys.path.insert(0, os.path.join(HERE, '..', 'flights'))
import r9, numpy as np, kit, look, music as Mu
import s9, vehicles as V, toys, wii, wiiui as U
import sdfmesh as SD
from rig import Rig
from s9 import W, H, Shot, Vec, fade_in
from scipy.spatial.transform import Rotation as Rot

NAME = 'r9_03_sailboat'
RUN = s9.Run('sailboat', extra=('SAIL', 'WIND'))
T0 = RUN.t('Throttle armed'); T_W1 = RUN.t('Reached waypoint #1'); T_W2 = RUN.t('Reached waypoint #2'); T_END = RUN.t('Mission Complete')
TACKS = [t for t, m in RUN.texts if 'Tacking' in m and t < T_W1]
print('tacks', [round(x, 1) for x in TACKS], 'wp', T_W1, T_W2, T_END)
BPM = 112; BEAT = 60 / BPM
WZ = 0.30                                               # water level (the lawn sits under it at 0)
AMP = 0.035
def wave(x, y, t):                                      # the same swell wii.js draws on the water
    return AMP * (np.sin(x * 0.55 + t * 1.3) + 0.6 * np.sin((x + y) * 0.63 + t * 1.9) + np.sin(y * 0.33 + t * 0.9))
def bp(ts):
    ts = np.atleast_1d(ts); p = RUN.pos(ts).copy(); p[:, 2] = WZ + 0.5 * wave(p[:, 0], p[:, 1], ts); return p
def lp(ts): p = RUN.pos(np.atleast_1d(ts)).copy(); p[:, 2] = WZ; return p
def spd(ts): return np.linalg.norm(RUN.vel(np.atleast_1d(ts))[:, :2], axis=1)
def vmg(ts): return RUN.s('SAIL', 'VMG', ts)
def sheet(ts): return RUN.s('SAIL', 'MainOut', ts)
START = RUN.pos([T0])[0]; WP1 = np.array([0.0, 350.0 - 0 * 1.0, 0.0]); P_W1 = RUN.pos([T_W1])[0]
lat0 = -35.363261; WP2 = np.array([0.0012 * 111320.0 * math.cos(math.radians(lat0)), 0.3 * 350.0, 0.0])
HOME = np.zeros(3)
UP_SAILED, UP_GAIN, UP_TIME = 515, 366, T_W1 - T0      # metres sailed vs gained on the beat (checked from the log)
def ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def clock(s): return f'{int(s // 60)}:{int(s % 60):02d}'

look.STYLES['lake9'] = dict(look.STYLES['day']); look.STYLES['lake9'].update(sun_e=36, sun_a=230)
sh = wii.WiiShort(NAME, 'lake9', hfov=0.84)
# 0 hook: tack 1 in slow motion, camera just ahead of the boat as the bow swings through the wind
T1 = TACKS[0]
def c0(ts):
    n = len(ts); s = ease(np.linspace(0, 1, n)); p = kit.smooth(lp(ts), 15)
    cam = p + np.c_[1.6 - 2.4 * s, 4.6 - 1.0 * s, 0.55 + 0.35 * s]
    return kit.smooth(cam, 9), p + [0, 0, 0.95]
sh.add(Shot(s9.seg(T1 - 1.6, T1 + 3.4, 14, BEAT), c0))
# 1 the course: high behind the start, looking up the lake to the buoy 350 m upwind
def c1(ts):
    n = len(ts); s = ease(np.linspace(0, 1, n)); p = kit.smooth(lp(ts), 31)
    cam = p + np.c_[-3.0 + 1.0 * s, -9.0 - 5.0 * s, 3.0 + 5.0 * s]
    return kit.smooth(cam, 21), p * (1 - 0.6 * s[:, None]) + (p + [0, 40, 0]) * (0.6 * s[:, None]) + [0, 0, 0.6]
sh.add(Shot(s9.seg(T0 + 0.5, T0 + 16.0, 14, BEAT), c1))
# 2 beating: alongside on the leeward side, low
def c2(ts):
    n = len(ts); s = np.linspace(0, 1, n); p = kit.smooth(lp(ts), 21); u = s9.heading(RUN, ts, 41)
    left = np.c_[-u[:, 1], u[:, 0], np.zeros(n)]
    cam = p + u * (2.2 - 1.2 * s)[:, None] - left * 3.6 + [0, 0, 1.25]
    return kit.smooth(cam, 21), p + u * 0.2 + [0, 0, 0.85]
sh.add(Shot(s9.seg(70.0, 92.0, 12, BEAT), c2))
# 3 the lane: high and behind (downwind), two tacks
def c3(ts):
    p = kit.smooth(lp(ts), 61); n = len(ts)
    cam = np.c_[p[:, 0] * 0.55 - 4.0, p[:, 1] - 30.0, np.full(n, 17.0)]
    return kit.smooth(cam, 41), np.c_[p[:, 0] * 0.7, p[:, 1] + 6.0, np.full(n, WZ)]
sh.add(Shot(s9.seg(94.0, 142.0, 14, BEAT), c3))
# 4 the rest of the beat sped up: from up the lake's west shore, the whole zigzag
CAM4 = np.array([-80.0, 120.0, 95.0])
sh.add(Shot(s9.seg(142.0, T_W1 + 2.0, 14, BEAT), s9.fixed(CAM4, lambda ts: np.tile([0.0, 215.0, WZ], (len(ts), 1)) * 0.6 + lp(ts) * 0.4, sm=41)))
# 5 round the buoy, bear away: behind it, low, the sail goes all the way out
def c5(ts):
    n = len(ts); s = ease(np.linspace(0, 1, n)); p = kit.smooth(lp(ts), 21); u = s9.heading(RUN, ts, 61)
    left = np.c_[-u[:, 1], u[:, 0], np.zeros(n)]
    cam = p - u * (4.6 + 0.6 * s)[:, None] + left * (1.8 - 3.2 * s)[:, None] + np.c_[0 * s, 0 * s, 1.5 + 0.4 * s]
    return kit.smooth(cam, 25), p + u * 1.0 + [0, 0, 0.9]
sh.add(Shot(s9.seg(T_W1 - 4.0, T_W1 + 22.0, 12, BEAT), c5))
# 6 home downwind: high, following
def c6(ts):
    p = kit.smooth(lp(ts), 61); n = len(ts); s = np.linspace(0, 1, n)
    cam = p + np.c_[-11.0 + 3 * s, 13.0 - 2 * s, 8.0 - 2 * s]
    return kit.smooth(cam, 61), p + [0, 0, 0.5]
sh.add(Shot(s9.seg(T_W1 + 22.0, T_END - 6.0, 12, BEAT), c6))
# 7 back at the start: orbit
sh.add(Shot(s9.seg(T_END - 6.0, T_END + 1.5, 16, BEAT), s9.orbit(lambda ts: kit.smooth(lp(ts), 31), 6.0, 1.7, 200, 280, tz=0.55)))
TL = s9.Timeline(sh); print('starts', [round(x, 2) for x in TL.st], 'secs', round(sh.n / 30, 1))
SPDX = [s.segs[0][2] for s in sh.shots]

# ---------------- world: a round lake, green hills, an island with a lighthouse, buoys ----------------
rng = np.random.default_rng(3)
LC = np.array([20.0, 165.0])
CLOUDS = [[float(LC[0] + rng.uniform(-2500, 2500)), float(LC[1] + rng.uniform(-2500, 2500)), float(rng.uniform(380, 700)), float(rng.uniform(50, 110))] for _ in range(26)]
sh.world = wii.world('lake9', clouds=CLOUDS, water=dict(size=4000, seg=260, cx=float(LC[0]), cy=float(LC[1]), z=WZ, amp=AMP, col=[0.16, 0.60, 0.90]),
                     ground=dict(cx=float(LC[0]), cy=float(LC[1]), r_flat=430, r_hill=1300, hmax=150))
ISL = np.array([-120.0, 230.0])
def island():
    r = Rig('island_wii', dict(sand=V.M((0.96, 0.86, 0.62), 0.6), grass=V.M((0.40, 0.78, 0.30), 0.7), leaf=V.M((0.30, 0.70, 0.26), 0.7),
                               trunk=V.M((0.55, 0.38, 0.24), 0.7), white=V.M((0.98, 0.97, 0.95), 0.3), red=V.M((0.92, 0.22, 0.20), 0.3),
                               lamp=V.E((1.0, 0.92, 0.6), (1.0, 0.85, 0.4)), roof=V.M((0.25, 0.30, 0.42), 0.4)))
    def sand(p): return SD.ellipsoid(p, (0, 0, -2.0), (26.0, 18.0, 3.4))
    def grass(p): return SD.ellipsoid(p, (-2, 1, -1.4), (20.0, 13.0, 3.4))
    def leaf(p): return np.minimum.reduce([SD.sphere(p, c, rr) for c, rr in (((-9, 3, 5.4), 2.6), ((-5, 6, 4.8), 2.2), ((4, 5, 5.0), 2.4), ((-12, -2, 4.4), 2.0))])
    def trunk(p): return np.minimum.reduce([SD.capsule(p, (c[0], c[1], 1.0), c, 0.35) for c in ((-9, 3, 4.0), (-5, 6, 3.6), (4, 5, 3.8), (-12, -2, 3.4))])
    TX = np.array([6.0, -4.0])
    def tower(p): return SD.round_cone(p, (TX[0], TX[1], 1.6), (TX[0], TX[1], 9.4), 1.5, 1.0)
    def red(p): return np.maximum(tower(p) - 0.03, np.minimum(np.abs(p[..., 2] - 3.6) - 0.9, np.abs(p[..., 2] - 7.0) - 0.9))
    def lamp(p): return SD.cyl(p, (TX[0], TX[1], 10.2), 0.75, 0.6, rr=0.2)
    def roof(p): return np.minimum(SD.round_cone(p, (TX[0], TX[1], 10.9), (TX[0], TX[1], 12.0), 1.05, 0.12, ), SD.cyl(p, (TX[0], TX[1], 9.55), 1.25, 0.18, rr=0.08))
    lo, hi = (-27, -19, -0.6), (27, 19, 13)
    r.add('base', dict(sand=[SD.mesh(sand, (-27, -19, -0.6), (27, 19, 1.6), 0.25)], grass=[SD.mesh(grass, (-23, -14, -0.6), (19, 16, 2.2), 0.22)],
                       leaf=[SD.mesh(leaf, (-15, -5, 1.5), (7, 9, 8.2), 0.12)], trunk=[SD.mesh(trunk, (-13, -3, 0.5), (5, 7, 4.5), 0.06)],
                       white=[SD.mesh(tower, (TX[0] - 1.7, TX[1] - 1.7, 1.4), (TX[0] + 1.7, TX[1] + 1.7, 9.6), 0.06)],
                       red=[SD.mesh(red, (TX[0] - 1.7, TX[1] - 1.7, 2.5), (TX[0] + 1.7, TX[1] + 1.7, 8.0), 0.06)],
                       lamp=[SD.mesh(lamp, (TX[0] - 0.9, TX[1] - 0.9, 9.4), (TX[0] + 0.9, TX[1] + 0.9, 11.0), 0.04)],
                       roof=[SD.mesh(roof, (TX[0] - 1.4, TX[1] - 1.4, 9.3), (TX[0] + 1.4, TX[1] + 1.4, 12.2), 0.04)]))
    return r.save()
def buoy(tag, col):
    r = Rig(tag, dict(ball=V.M(col, 0.25, 0.0, 0.8), white=V.M((0.98, 0.97, 0.95), 0.3), pole=V.M((0.30, 0.31, 0.35), 0.4, 0.3), flag=V.M(col, 0.5)))
    def ball(p): return SD.ellipsoid(p, (0, 0, 0.15), (0.75, 0.75, 0.62))
    r.add('base', dict(ball=[SD.mesh(ball, (-0.8, -0.8, -0.5), (0.8, 0.8, 0.8), 0.03)],
                       white=[SD.mesh(lambda p: np.maximum(ball(p) - 0.01, np.abs(p[..., 2] - 0.35) - 0.12), (-0.8, -0.8, 0.1), (0.8, 0.8, 0.6), 0.03)],
                       pole=[SD.mesh(lambda p: SD.capsule(p, (0, 0, 0.6), (0, 0, 2.6), 0.05), (-0.1, -0.1, 0.5), (0.1, 0.1, 2.7), 0.02)],
                       flag=[SD.mesh(lambda p: SD.slab(SD.poly2d(p[..., 0], p[..., 2], [(0.0, 2.0), (0.0, 2.6), (0.75, 2.3)]), p[..., 1], 0.02, 0.015), (-0.05, -0.06, 1.9), (0.8, 0.06, 2.7), 0.02)]))
    return r.save()
ISLAND = island(); B1 = buoy('buoy_y', (1.0, 0.78, 0.12)); B2 = buoy('buoy_o', (1.0, 0.50, 0.12)); BH = buoy('buoy_g', (0.30, 0.80, 0.36))
BOAT = toys.sailboat_wii()

ts = sh.all_ts(); n = len(ts)
SPD = np.concatenate([np.gradient(s.ts) * 30 for s in sh.shots])
P = bp(ts)
yaw = RUN.rot(ts).as_euler('ZYX')[:, 0]
dx = 0.5 * 0.55 * AMP * np.cos(P[:, 0] * 0.55 + ts * 1.3); dy = 0.5 * 0.33 * AMP * np.cos(P[:, 1] * 0.33 + ts * 0.9)    # ride the swell, gently
Rb = Rot.from_euler('ZYX', np.c_[yaw, np.arctan(dx * np.cos(yaw) + dy * np.sin(yaw)) * -1, np.arctan(-dx * np.sin(yaw) + dy * np.cos(yaw))])
# the boom: along the apparent wind, on the leeward side, no further out than the logged sheet lets it
WD = np.radians(RUN.s('WIND', 'DrTru', ts)); WS = RUN.s('WIND', 'SpdTru', ts)
wv = -np.c_[np.sin(WD), np.cos(WD)] * WS[:, None]                                   # air moving toward the south
flow = wv - RUN.vel(ts)[:, :2]
fb = np.c_[flow[:, 0] * np.cos(yaw) + flow[:, 1] * np.sin(yaw), -flow[:, 0] * np.sin(yaw) + flow[:, 1] * np.cos(yaw)]
th_flow = np.arctan2(-fb[:, 1], -fb[:, 0])
lim = np.radians(np.clip(sheet(ts), 6, 100) * 0.85)
boom = np.convolve(np.pad(np.clip(th_flow, -lim, lim), 2, mode='edge'), np.ones(5) / 5, 'valid')
side_s = boom > 0
rud = np.radians((RUN.servo(ts, 1) - 1500) / 400 * 35)
ang = dict(main_p=boom, main_s=boom, jib_p=boom * 0.75, jib_s=boom * 0.75, rudder=rud)
hide = dict(main_p=side_s, main_s=~side_s, jib_p=side_s, jib_s=~side_s)
ents = BOAT.entries('boat', P, Rb, ang=ang, hide=hide)
def static(tag, xy, z=0.0, yaw_=0.0, bob=0.0):
    q = Rot.from_euler('z', yaw_).as_quat(); pz = np.full(n, z) + (bob * wave(xy[0], xy[1], ts) if bob else 0)
    ents[f'{tag}__base'] = (np.c_[np.full(n, xy[0]), np.full(n, xy[1]), pz], np.tile([q[3], q[0], q[1], q[2]], (n, 1)))
static('isl', ISL, 0.0, 0.4); static('b1', WP1[:2], WZ - 0.1, 0.0, 1.0); static('b2', WP2[:2], WZ - 0.1, 0.0, 1.0); static('bh', HOME[:2] + [6.0, -3.0], WZ - 0.1, 0.0, 1.0)

# foam wake off the stern: the stern's track over the last 2.4 s of sim time, spreading
AG = np.arange(0.0, 2.4, 0.06); NJ = 3; jit = np.random.default_rng(5).normal(0, 1, (len(AG), NJ))
def wake(t_):
    te = t_ - AG; pe = lp(te); Re = RUN.rot(te); sp_ = spd(te)
    st = pe + Re.apply(np.tile([-0.70, 0, 0], (len(te), 1))); lat = Re.apply(np.tile([0, 1.0, 0], (len(te), 1)))
    out = []
    for j in range(NJ):
        q = st + lat * ((j - 1) * (0.05 + 0.22 * AG) + 0.05 * jit[:, j] * AG)[:, None]
        q[:, 2] = WZ + 0.16 + wave(q[:, 0], q[:, 1], t_)
        q[sp_ < 0.4] = [0, 0, -900]; out.append(q)
    return np.concatenate(out)
sh.parts = [dict(name='wake', pos=np.stack([wake(t_) for t_ in ts]), size=0.07, color=[0.97, 0.99, 1.0], opacity=0.8)]
sh.render(BOAT.models('boat') + ISLAND.models('isl') + B1.models('b1') + B2.models('b2') + BH.models('bh'), ents)

# ---------------- graphics ----------------
def wline(v, i, pts, col, w, a, z=WZ + 0.12):
    Pp = np.c_[np.asarray(pts, float)[:, :2], np.full(len(pts), z)]; s9.line3(v, sh, i, Pp, col, w, a)
def lane(v, i, a, y0=-30.0, y1=355.0):
    for x in (-25.0, 25.0):
        for y in np.arange(y0, y1, 12.0): wline(v, i, [[x, y], [x, min(y + 7.0, y1)]], U.ORA, 7, a)
def trail(v, i, t1, a, t0=None, col=U.WH):
    tt = np.arange(t0 or T0, max((t0 or T0) + 0.6, t1), 0.6); wline(v, i, lp(tt), col, 8, a)
def wind_arrows(v, i, t_, ctr, a, span=16.0, nx=4, ny=4):
    """little white arrows drifting south with the 5 m/s wind (sim time)."""
    for jx in range(nx):
        for jy in range(ny):
            x = ctr[0] + (jx - (nx - 1) / 2) * span / nx * 1.3 + 0.7 * jy
            y = ctr[1] + span / 2 - ((jy * span / ny + 5.0 * t_) % span)
            fadey = min(1, (ctr[1] + span / 2 - y) / 3, (y - ctr[1] + span / 2) / 3)
            u, ok = s9.proj(sh, i, [[x, y + 1.4, WZ + 0.6], [x, y - 1.4, WZ + 0.6]])
            if ok.all(): v.arrow(tuple(u[0][:2]), tuple(u[1][:2]), U.WH, w=6, head=18, a=a * max(0, fadey) * 0.9)
def nogo(v, i, p, a, r=14.0):
    q = p + [0, 0, 0.15]
    for s in (-1, 1):
        d = np.array([s * math.sin(math.radians(45)), math.cos(math.radians(45)), 0.0])
        u, ok = s9.proj(sh, i, [q, q + d * r])
        if ok.all(): v.line([tuple(u[0][:2]), tuple(u[1][:2])], U.RED, w=7, a=a)
    arc = [q + np.array([math.sin(math.radians(x)), math.cos(math.radians(x)), 0]) * r * 0.75 for x in np.linspace(-45, 45, 13)]
    u, ok = s9.proj(sh, i, arc)
    if ok.all(): v.line([tuple(x[:2]) for x in u], U.RED, w=5, a=a * 0.8)
    u, ok = s9.proj(sh, i, [q + [0, r * 0.85, 0]])
    if ok[0]: U.tag(v, tuple(u[0][:2]), 'no-go', U.RED, a, up=60, size=34)
def marker(v, i, p, col, label, a, up=90):
    u, ok = s9.proj(sh, i, [np.r_[p[:2], WZ + 2.8]])
    if ok[0]: U.tag(v, tuple(u[0][:2]), label, col, a, up=up, size=34)
def dot(v, i, p, a):
    u, ok = s9.proj(sh, i, [np.r_[p[:2], WZ + 1.0]])
    if ok[0]: v.circle(tuple(u[0][:2]), 13, U.ORA, a, fill=True); v.circle(tuple(u[0][:2]), 13, U.WH, a, w=4)
def tacks_done(ts_): return int(sum(1 for x in TACKS if x <= ts_))
def gauges(v, ts_, a, y=440):
    sp = float(spd([ts_])[0]); vm = float(vmg([ts_])[0])
    U.gauge(v, 205, y, 110, sp, 0, 3.5, 'SPEED', f'{sp:.1f}', U.ORA, a)
    U.gauge(v, W - 205, y, 110, max(vm, 0), 0, 3.5, 'TO GOAL', f'{vm:.1f}', U.BLUE, a)
def sheet_pill(v, ts_, a, y=600):
    sh_ = float(sheet([ts_])[0]); U.pill(v, f'SAIL OUT  {sh_:.0f}%', W / 2, y, U.GRN, a, size=38)

def draw(i, sh):
    k, ts_, t, tl, L = TL.frame(i)
    img = sh.base(i); v = Vec(); st = TL.st; p = RUN.pos([ts_])[0]
    if k == 0:
        a = fade_in(tl, 0.3, 0.2) * (1 - fade_in(tl, L - 0.3, 0.3))
        U.title(v, 'INTO THE WIND?', None, a, col=U.BLUE, size=110)
        U.pill(v, 'a sailboat can\'t. ArduPilot zigzags', W / 2, 525, U.BLUE, fade_in(tl, 0.7, 0.2) * (1 - fade_in(tl, L - 0.3, 0.3)), size=40)
        U.pill(v, 'slow motion', W / 2, 1300, U.SUB, fade_in(tl, 0.4, 0.2) * (1 - fade_in(tl, L - 0.4, 0.2)), size=32)
    if k == 1:
        a = fade_in(tl, 0.2, 0.3)
        wind_arrows(v, i, ts_, p + [0, 6.0, 0], a * (1 - fade_in(tl, L - 0.5, 0.4)))
        marker(v, i, WP1, U.YEL, '350 m upwind', fade_in(tl, 0.8, 0.3))
        nogo(v, i, p, fade_in(tl, 3.6, 0.3))
        U.pill(v, 'WIND 5 m/s', W / 2, U.TOP_Y, U.SUB, a, size=40)
        U.caption(v, 'The goal: a buoy 350 m straight into the wind', t, st[1] + 0.2, st[1] + 3.4, hl={'into': U.BLUE, 'wind': U.BLUE})
        U.caption(v, 'Closer than 45° to the wind, a sail just flaps', t, st[1] + 3.6, st[2] - 0.1, hl={'45°': U.RED})
    if k == 2:
        a = fade_in(tl, 0.2, 0.3) * (1 - fade_in(tl, L - 0.3, 0.3))
        gauges(v, ts_, a); sheet_pill(v, ts_, a)
        U.caption(v, 'So it sails 45° off the wind, sail pulled in tight', t, st[2] + 0.2, st[2] + 3.4, hl={'45°': U.ORA, 'tight': U.GRN})
        U.caption(v, '2 m/s through the water. 1.4 of it toward the buoy', t, st[2] + 3.6, st[3] - 0.1, hl={'2': U.ORA, '1.4': U.BLUE})
    if k == 3:
        a = fade_in(tl, 0.2, 0.3)
        lane(v, i, a); trail(v, i, ts_, a * 0.9, t0=80.0); dot(v, i, p, a)
        U.badge(v, f'TACK {max(tacks_done(ts_), 1)}', W / 2, U.TOP_Y, U.ORA, a)
        U.pill(v, f'{SPDX[3]:.0f}x speed', W / 2, 510, U.SUB, a * 0.9, size=30)
        U.caption(v, 'It stays inside a 50 m wide lane', t, st[3] + 0.2, st[3] + 3.2, hl={'50': U.ORA, 'm': U.ORA})
        U.caption(v, 'Touch the edge: tack. Bow through the wind, sail swaps sides', t, st[3] + 3.4, st[4] - 0.1, size=52, hl={'tack.': U.ORA})
    if k == 4:
        a = fade_in(tl, 0.2, 0.3)
        lane(v, i, a * 0.8); trail(v, i, ts_, a); dot(v, i, p, a)
        marker(v, i, WP1, U.YEL, 'buoy', a, up=70)
        U.badge(v, f'TACK {tacks_done(ts_)}', W / 2, U.TOP_Y, U.ORA, a)
        U.pill(v, f'{SPDX[4]:.0f}x speed', W / 2, 510, U.SUB, a * 0.9, size=30)
        U.caption(v, f'{len(TACKS)} tacks. {UP_SAILED} m sailed to get {UP_GAIN} m upwind', t, st[4] + 0.3, TL.at(4, T_W1 - 1), size=52, hl={str(UP_SAILED): U.ORA, str(UP_GAIN): U.BLUE})
        U.caption(v, f'Buoy reached in {clock(UP_TIME)}', t, TL.at(4, T_W1), st[5] - 0.1, size=60, hl={clock(UP_TIME): U.GRN})
    if k == 5:
        a = fade_in(tl, 0.2, 0.3) * (1 - fade_in(tl, L - 0.3, 0.3))
        gauges(v, ts_, a); sheet_pill(v, ts_, a)
        U.caption(v, 'Turn away from the wind and the sail goes all the way out', t, st[5] + 0.3, st[6] - 0.1, size=52, hl={'all': U.GRN, 'out': U.GRN})
    if k == 6:
        a = fade_in(tl, 0.2, 0.3)
        U.pill(v, f'{SPDX[6]:.0f}x speed', W / 2, 510, U.SUB, a * 0.9, size=30); trail(v, i, ts_, a * 0.8, t0=T_W1 + 10)
        U.caption(v, f'Home the easy way: {clock(T_END - T_W1)}, no tacking', t, st[6] + 0.3, st[7] - 0.1, size=56, hl={clock(T_END - T_W1): U.GRN})
    if k == 7:
        a = fade_in(tl, 0.3, 0.3)
        U.code_card(v, ['if (fabsf(cross_track_error) >= xtrack_max)', '    should_tack = true;', 'left_no_go_heading_rad =', '    wrap_2PI(true_wind_rad + radians(sail_no_go));'],
                    x=50, y=300, a=a * (1 - fade_in(tl, 4.6, 0.3)), size=27, hl={0: U.ORA}, title='ArduPilot  Rover/sailboat.cpp')
        U.caption(v, 'Two numbers: how wide the lane, how close to the wind', t, st[7] + 0.6, st[7] + 4.6, size=52, hl={'wide': U.ORA, 'close': U.RED})
        U.credit(v, [('Sailboat support: Peter Hall, 2018', 30, U.INK), ('Sailboat simulator: Randy Mackay, 2018', 30, U.INK)], fade_in(tl, 4.8, 0.4), y=330)
        U.endcard(v, fade_in(tl, 5.2, 0.4), l2='Real ArduRover SITL sailboat run. Drawn with three.js.')
    v.over(img); return img

if os.environ.get('CONTACT'):
    fr = [int(x) for x in os.environ['CONTACT'].split(',')]
    kit.contact(sh, draw, frames=fr, path=f'/tmp/{NAME}.jpg', cols=4, wd=270); U.report(NAME); sys.exit()
sh.compose(draw); U.report(NAME)

# ---------------- music: a toy sea shanty in D minor, 112 bpm (original) ----------------
# accordion and tin-whistle tune over pizzicato bass and a stompy kick/tambourine; glockenspiel on each tack.
WB_HI, WB_LO, TRI = 76, 77, 81
def score(dur):
    s = Mu.Song(BPM, 'D', True)
    acc = s.part('accordion', 21, vol=92, pan=44, rev=35); wh = s.part('whistle', 78, vol=86, pan=78, rev=50)
    pz = s.part('pizz', 45, vol=104, pan=60, rev=25); tuba = s.part('tuba', 58, vol=84, pan=56, rev=20)
    gl = s.part('glock', 9, vol=82, pan=86, rev=60); dr = s.drums(Mu.KIT_STANDARD, vol=96, rev=22)
    Bb = [int(round(x / BEAT)) for x in TL.st] + [int(round(dur / BEAT))]
    prog = [(38, [62, 65, 69]), (36, [60, 64, 67]), (38, [62, 65, 69]), (33, [61, 64, 69]),
            (38, [62, 65, 69]), (41, [60, 65, 69]), (36, [60, 64, 67]), (33, [61, 64, 69])]
    def ch(b): return prog[(b // 4) % 8]
    def oompah(b0, b1, vel=86, bass=pz):
        for b in range(b0, b1):
            r, c = ch(b)
            if b % 2 == 0: bass.n(b, 0.45, r + (0 if b % 4 == 0 else 7), vel)
            else: acc.chord(b, 0.35, c, vel - 22)
            acc.chord(b + 0.5, 0.2, c, vel - 34)
    def stomp(b0, b1, vel=84, busy=True):
        for b in range(b0, b1):
            if b % 2 == 0: dr.n(b, 0.1, Mu.KICK, vel)
            else: dr.n(b, 0.1, Mu.CLAP, vel - 16)
            if busy: dr.n(b + 0.5, 0.1, Mu.TAMB, vel - 30)
    TUNE = [(0, 69, 0.5), (0.5, 69, 0.5), (1, 74, 1), (2, 72, 0.5), (2.5, 69, 0.5), (3, 67, 1), (4, 65, 0.5), (4.5, 67, 0.5), (5, 69, 1), (6, 64, 2),
            (8, 69, 0.5), (8.5, 69, 0.5), (9, 74, 1), (10, 76, 0.5), (10.5, 77, 0.5), (11, 76, 1), (12, 74, 0.5), (12.5, 72, 0.5), (13, 69, 1), (14, 74, 2)]
    def tune(part, b0, vel=88, o=0):
        for x, p_, d in TUNE: part.n(b0 + x, d * 0.9, p_ + o, vel)
    # 0 hook: a held accordion chord swelling, the whistle's first phrase slow, glock on the tack
    acc.chord(Bb[0], Bb[1] - Bb[0] - 0.5, [62, 65, 69], 62)
    for x, p_, d in TUNE[:10]: wh.n(Bb[0] + 0.6 * x + 2, d * 0.55, p_ + 12, 74)
    bt = int(round(TL.at(0, T1) / BEAT)); gl.n(bt, 1.5, 86, 92); gl.n(bt + 0.5, 1.5, 81, 84); dr.n(bt, 1, TRI, 86)
    # 1 the course: tuba and accordion oompah, no drums yet
    oompah(Bb[1], Bb[2], 78, bass=tuba)
    # 2 beating: band in, tune on the accordion
    oompah(Bb[2], Bb[3], 86); stomp(Bb[2], Bb[3], 82); tune(acc, Bb[2], 84)
    # 3 + 4: the whistle takes the tune, a glock ping on every tack
    oompah(Bb[3], Bb[5], 90); stomp(Bb[3], Bb[5], 86); tune(wh, Bb[3], 88, 12); tune(acc, Bb[4], 86)
    for x in TACKS[1:]:
        for kk in (3, 4):
            if TL.st[kk] - 0.01 <= 0 or True:
                tv = TL.at(kk, x) if sh.shots[kk].segs[0][0] <= x <= sh.shots[kk].segs[0][1] else None
                if tv is not None: b = tv / BEAT; gl.n(b, 1.0, 86, 88); gl.n(b + 0.25, 1.0, 81, 80)
    bw = int(round(TL.at(4, T_W1) / BEAT)); dr.n(bw, 1.2, Mu.CRASH, 92); gl.chord(bw, 2, [74, 78, 81], 90)
    # 5 bear away: a lift to F major, whistle up high
    oompah(Bb[5], Bb[6], 92); stomp(Bb[5], Bb[6], 88); tune(wh, Bb[5], 90, 12)
    # 6 home: double time tambourine, tune on accordion and whistle together
    oompah(Bb[6], Bb[7], 94); stomp(Bb[6], Bb[7], 90); tune(acc, Bb[6], 88); tune(wh, Bb[6], 80, 12)
    # 7 end: soft, then out on D
    oompah(Bb[7], Bb[8] - 8, 72); stomp(Bb[7], Bb[8] - 8, 64, busy=False)
    end = Bb[8] - 6
    for o, p_ in [(0, 69), (0.5, 72), (1, 74), (1.5, 76)]: wh.n(end - 2 + o, 0.45, p_ + 12, 84)
    wh.n(end, 4, 86, 86); pz.n(end, 1, 38, 100); acc.chord(end, 3.5, [62, 66, 69, 74], 84); gl.n(end, 4, 90, 76); dr.n(end, 1, TRI, 90)
    return s.render(dur)

dur = sh.n / 30; mus = score(dur)
# wind in the sail and water along the hull when the camera is close
cam, _ = sh.all_cam(); near = np.linalg.norm(cam - P, axis=1)
lvl = np.clip(4.0 / np.maximum(near, 3.0), 0, 1) * np.clip(spd(ts) / 2.5, 0, 1)
f = s9.per_sample(dur, 140 + 60 * np.clip(spd(ts) / 2.5, 0, 1)); lv = s9.per_sample(dur, lvl)
swish = s9.tone_layer(len(f), f, lv, harm=2, seed=8, hiss=0.9, band=(400, 2400)) * 0.03
s9.finish(sh, mus, swish)
