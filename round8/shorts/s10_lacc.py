"""Short 10: ArduPlane is told to fly a 70 m circle and flies an 83 m one. PR #32070 by Rubén Pérez Alonso
(rubenp02), "AP_L1_Control: add lateral acceleration feedback", fixes it by learning how much turn the plane
really gets for a given bank.

Both flights are real SITL runs (lacc/fly_lacc.py) of ArduPlane 4.7.3 with the PR's four commits cherry-picked
on top, the default SITL plane and default parameters except NAVL1_LIM_BANK 65, which is the PR's own test.
Orange flies with NAVL1_LACC_K_TC 0 (the feedback off, so the stock formula), teal with the default 4 s.
Every pose, bank angle, surface and number on screen comes from those two logs: POS, ATT, RCOU, NTUN and the
PR's own RLAG message (K, demanded, modelled and measured lateral acceleration). The airframe is the ArduMorph
fixed-wing (examples/plane.toml) in two liveries (lib/aplane.py)."""
import sys, os, math, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation as Rot, Slerp
from scipy.interpolate import CubicSpline
import render as R, kit, look, scenery as S, comp as C, sim
import swarmpanels as SW
from kit import Shot, Vec, window, fade_in
import aplane

NAME = 's10_lacc'
N0, E0 = 350.0, -250.0                      # scene origin: the loiter centre
M_ = np.array([[0, 1, 0], [1, 0, 0], [0, 0, -1.0]]); F_ = np.diag([1, -1, -1.0])

class Run:
    def __init__(self, tag):
        d = sim.W / 'runs' / f'lacc_{tag}'; Z = np.load(d / 'series.npz'); self.st = json.load(open(d / 'stats.json'))
        t = Z['pos_t']; u = np.r_[True, np.diff(t) > 1e-6]
        P = np.c_[Z['E'] - E0, Z['N'] - N0, Z['alt']][u]; self.t = t[u]
        self._p = CubicSpline(self.t, P)
        A = Z['att']; u = np.r_[True, np.diff(A[:, 0]) > 1e-6]; A = A[u]
        r = Rot.from_euler('ZYX', np.c_[A[:, 3], A[:, 2], A[:, 1]], degrees=True)
        self._a = Slerp(A[:, 0], Rot.from_matrix(M_ @ r.as_matrix() @ F_)); self.A = A
        self.rc = Z['rc']; self.rl = Z['rl']; self.nt = Z['nt']
    def pose(self, T):
        T = np.clip(np.atleast_1d(T), max(self.t[0], self.A[0, 0]), min(self.t[-1], self.A[-1, 0])); return self._p(T), self._a(T)
    def roll(self, T): return np.interp(T, self.A[:, 0], self.A[:, 1])
    def servo(self, T, c): return np.interp(T, self.rc[:, 0], self.rc[:, c])
    def defl(self, T):
        return dict(ail=(self.servo(T, 1) - 1500) / 400 * 20, elev=(self.servo(T, 2) - 1500) / 400 * 22, rud=-(self.servo(T, 4) - 1500) / 400 * 25)
    def thr(self, T): return np.clip((self.servo(T, 3) - 1000) / 1000, 0, 1)
    def rlag(self, T, c, w=1.0):
        """RLAG column c (1 K, 3 demanded, 4 modelled, 5 measured accel) averaged over the last w seconds."""
        m = (self.rl[:, 0] > T - w) & (self.rl[:, 0] <= T) & np.isfinite(self.rl[:, c])
        return float(np.mean(self.rl[m, c])) if m.any() else float(np.interp(T, self.rl[:, 0], np.nan_to_num(self.rl[:, c], nan=1.0)))
    def radius(self, T): p = self.pose(T)[0][0]; return float(np.hypot(p[0], p[1]))
    def ang(self, T): p = self.pose(T)[0][0]; return math.atan2(p[1], p[0])

OFF = Run('off'); ON = Run('on')
def steady(r): return float(np.mean([x['mean_r'] for x in r.st['laps'][1:5]]))
R_OFF, R_ON = steady(OFF), steady(ON)
print('steady %.2f %.2f' % (R_OFF, R_ON))
print('off r %.1f  on r %.1f  K %.3f' % (OFF.st['mean_r'], ON.st['mean_r'], ON.st['K_loiter']))
def phase_match(T_off, T_on0, T_on1, dphi=math.pi):
    """the time on the teal run (inside [T_on0, T_on1]) where teal is dphi around the circle from orange at T_off."""
    a = OFF.ang(T_off) + dphi; ts = np.arange(T_on0, T_on1, 0.02)
    P = ON.pose(ts)[0]; d = np.angle(np.exp(1j * (np.arctan2(P[:, 1], P[:, 0]) - a)))
    return float(ts[np.argmin(np.abs(d))])

# ---------------- scene: desert mesas at golden hour ----------------
R.CLIP = (0.2, 12000)
GROUND = S.ground(S.make_tex('sand.png'), size=1100, col=(1.0, 1.0, 1.0), uv=30.0)
scene = S.desert('mesa10', seed=10)
scene += S.shrubs(101, 30, 520, 260, keep_out=lambda x, y: abs(x - 250) < 30 and -400 < y < 900)
po = aplane.AeroPlane('ap_ora', body=(0.98, 0.56, 0.16), red=(0.12, 0.10, 0.10), blue=(0.97, 0.97, 0.95))
pt = aplane.AeroPlane('ap_teal', body=(0.08, 0.70, 0.70), red=(0.08, 0.10, 0.18), blue=(0.97, 0.97, 0.95))
models = po.models('p0') + pt.models('p1')
sh = kit.Short(NAME, 'desert', hfov=0.5, scene=scene, ground_xml=GROUND)

BPM = 126; BEAT = 60 / BPM
def seg(t0, beats, speed=1.0): return [(t0, t0 + beats * BEAT * speed, speed)]
WHO = []    # per shot: (primary run, teal time offset or None)
def add(shot, who, dt=None): sh.add(shot); WHO.append((who, dt))

def chase(run, back=7.0, side=2.0, up=1.0, look=3.0, k=0.5, roll_k=0.0):
    def f(ts):
        ts = np.asarray(ts); P, Rb = run.pose(ts); V = (run.pose(ts + 0.05)[0] - run.pose(ts - 0.05)[0]) / 0.1
        Vs = kit.smooth(V, int(k * 30)); hz = np.c_[Vs[:, 0], Vs[:, 1], np.zeros(len(Vs))]
        hz /= np.maximum(np.linalg.norm(hz, axis=1, keepdims=True), 1e-6)
        sd = np.cross(np.array([0, 0, 1.0]), hz)
        cam = kit.smooth(P - back * hz + side * sd + [0, 0, up], int(k * 30)); tgt = kit.smooth(P + look * hz, int(k * 30))
        roll = np.clip(Rb.as_euler('ZYX')[:, 2], -1.2, 1.2) * roll_k
        return cam, tgt, kit.smooth(np.c_[roll, roll, roll], int(k * 30))[:, 0]
    return f
def fixed(cam, tgt):
    def f(ts): n = len(ts); return np.tile(cam, (n, 1)), np.tile(tgt, (n, 1))
    return f
def orbit(r, z, a0, a1, tgt):
    def f(ts):
        n = len(ts); a = np.radians(np.linspace(a0, a1, n))
        return np.c_[r * np.cos(a), r * np.sin(a), np.full(n, z)], np.tile(tgt, (n, 1))
    return f
def tripod(run, at, down=5.0, k=0.4):
    def f(ts):
        n = len(ts); P = kit.smooth(run.pose(np.asarray(ts))[0], int(k * 30))
        return np.tile(at, (n, 1)), P - [0, 0, down]
    return f

# 0 hook: both planes on their circles, high and wide, 3x
T_H = 161.6; DT_H = phase_match(T_H, 154.1, 172.9) - T_H
add(Shot(seg(T_H, 12, 3.0), orbit(370, 220, -118, -100, [0, 0, 112.0]), name='hook'), 'both', DT_H)
# 1 stock plane, chase from behind with a level horizon: the bank
add(Shot(seg(185.0, 12), chase(OFF, 7.5, 1.2, 0.5), name='bank_off'), 'off')
# 2 stock plane from behind and outside: expected vs real turn
add(Shot(seg(192.5, 12), chase(OFF, 10.0, 0.0, 5.0, look=5.0), name='accel_off'), 'off')
# 3 one whole stock lap from above
add(Shot(seg(139.45, 12, 22.16 / (12 * BEAT)), fixed([0, -70, 560.0], [0, 0, 95.0]), name='top_off'), 'off')
# 4 teal's first turn after takeoff: it learns K
add(Shot(seg(82.6, 16, 1.4), chase(ON, 10.0, -3.0, 2.2, look=4.0, roll_k=0.25), name='learn'), 'on')
# 5 teal in the loiter
add(Shot(seg(180.0, 12), chase(ON, 7.5, 1.2, 0.5), name='bank_on'), 'on')
# 6 both from above, lap after lap
T_B = 183.8; DT_B = phase_match(T_B, 172.9, 191.7) - T_B
add(Shot(seg(T_B, 16, 2.6), fixed([0, -70, 560.0], [0, 0, 95.0]), name='top_both'), 'both', DT_B)
# 7 credit: teal passes a camera standing just outside its circle
_pc = ON.pose(199.0)[0][0]; _out = np.r_[_pc[:2] / np.linalg.norm(_pc[:2]), 0.0]
add(Shot(seg(195.4, 16), tripod(ON, _pc + 16 * _out + [0, 0, -3.0]), name='credit'), 'on')

st0 = sh.starts(); shot_t = [x / 30 for x in st0]
ts_all = sh.all_ts(); HIDE = np.array([0, 0, -300.0])
TOFF = np.zeros(sh.n); TON = np.zeros(sh.n); VOFF = np.zeros(sh.n, bool); VON = np.zeros(sh.n, bool)
for k, (who, dt) in enumerate(WHO):
    a, b = st0[k], st0[k + 1] if k + 1 < len(st0) else sh.n
    if who in ('off', 'both'): TOFF[a:b] = ts_all[a:b]; VOFF[a:b] = True
    if who == 'both': TON[a:b] = ts_all[a:b] + dt; VON[a:b] = True
    if who == 'on': TON[a:b] = ts_all[a:b]; VON[a:b] = True
TOFF[~VOFF] = 150.0; TON[~VON] = 150.0
P0, R0 = OFF.pose(TOFF); P1, R1 = ON.pose(TON)
P0 = np.where(VOFF[:, None], P0, HIDE); P1 = np.where(VON[:, None], P1, HIDE + [5, 0, 0])
ents = po.entries('p0', P0, R0, OFF.defl(TOFF), np.cumsum(0.9 + 1.4 * OFF.thr(TOFF)))
ents.update(pt.entries('p1', P1, R1, ON.defl(TON), np.cumsum(0.9 + 1.4 * ON.thr(TON))))
sh.render(models, ents)
sh.render_mask(models, ents)
print('starts', st0, 'secs', round(sh.n / 30, 1))

# ---------------- overlays ----------------
WH = (255, 255, 255); YEL = SW.YEL; GRY = (175, 182, 196); ORA = (255, 150, 50); TEA = (60, 225, 215); DIM = (10, 12, 18)
FX = (1080 / 2) / math.tan(sh.hfov / 2)
def caption(img, text, t, t0, t1, y=1430, size=70, hl=None):
    if window(t, t0, t1, 0.12) <= 0: return
    C.caption(img, text, y=y, size=size, t=t - t0, hl=hl)
def proj(s, j, P): return look.project(s.cam[j], s.q[j], np.asarray(P, float), sh.hfov)

def ring(v, s, j, r, col, a, z=100.0, dash=True, w=5):
    th = np.linspace(0, 2 * math.pi, 241); P = np.c_[r * np.cos(th), r * np.sin(th), np.full(len(th), z)]
    uv, ok, x = proj(s, j, P)
    for q in range(1, len(th)):
        if dash and (q // 3) % 2: continue
        if ok[q] and ok[q - 1]: v.line([uv[q - 1], uv[q]], col, w=w, a=a, glow=0)

def path(v, s, j, run, T0, T1, col, a, w=6, fade=False):
    if T1 - T0 < 0.1: return
    ts = np.arange(T0, T1, 0.1); P = run.pose(ts)[0]; uv, ok, _ = proj(s, j, P)
    for q in range(1, len(ts)):
        if ok[q] and ok[q - 1]: v.line([uv[q - 1], uv[q]], col, w=w, a=a * ((q / len(ts)) if fade else 1.0), glow=1)

def dot(v, s, j, run, T, col, a, r=11):
    uv, ok, _ = proj(s, j, run.pose(T)[0])
    if ok[0]: v.circle(tuple(uv[0]), r, col, a, fill=True); v.circle(tuple(uv[0]), r + 5, WH, a * 0.9, w=3)
    return uv[0] if ok[0] else None

def tag(v, u, text, col, a, dy=-70, size=34):
    if u is None: return
    SW.pill(v, text, float(np.clip(u[0], 210, 870)), float(np.clip(u[1] + dy, 240, 1720)), col, a, size=size)

def bank_hud(v, s, j, run, T, col, a):
    """the real bank from the log, drawn on the plane: a level line, the wing line and the angle between them."""
    P, Rb = run.pose(T); c = P[0]
    uv, ok, _ = proj(s, j, np.r_[[c], [c + Rb.apply([0, 1.0, 0])[0]], [c + Rb.apply([0, -1.0, 0])[0]]])
    if not ok.all(): return
    d = uv[1] - uv[2]; ang = math.atan2(d[1], d[0]); ang = ang if abs(ang) < math.pi / 2 else ang - math.copysign(math.pi, ang)
    o = uv[0]; L = 300; e = np.array([math.cos(ang), math.sin(ang)])
    v.line([o - [L, 0], o + [L, 0]], WH, w=3, a=a * 0.55)
    v.line([o - e * L, o + e * L], col, w=6, a=a, glow=1)
    a0, a1 = sorted([0.0, math.degrees(ang)])
    v.arc(tuple(o), 200, a0, a1, col, w=8, a=a)
    roll = float(run.roll(T))
    SW.pill(v, f'bank {abs(roll):.0f}°', float(np.clip(o[0] + 250 * math.cos(ang / 2), 200, 880)), float(o[1] + 250 * math.sin(ang / 2) + 70), col, a, size=40)

def accel_arrows(v, s, j, run, T, a, col):
    """horizontal arrows toward the circle centre: what the bank should give (model) and what the log measured."""
    P = run.pose(T)[0][0]; inw = -np.r_[P[:2], 0] / np.linalg.norm(P[:2])
    uv, ok, _ = proj(s, j, [P, P + inw * 4])
    if not ok.all(): return
    d = uv[1] - uv[0]; d /= np.linalg.norm(d); o = uv[0] + d * 70
    mod = run.rlag(T, 4); mea = run.rlag(T, 5); k = 52
    nrm = np.array([-d[1], d[0]])
    p0 = o - nrm * 40; p1 = o + nrm * 40
    v.arrow(tuple(p0), tuple(p0 + d * mod * k), WH, w=12, head=36, a=a * 0.85)
    v.arrow(tuple(p1), tuple(p1 + d * mea * k), col, w=12, head=36, a=a)
    v.rrect(60, 1560, 960, 200, 26, DIM, 0.8 * a)
    v.text('this bank should turn it at', 100, 1600, 32, GRY, a, 'Bold'); v.text(f'{mod:.1f} m/s²', 980, 1595, 44, WH, a, 'Black', anchor='rt')
    v.text('the log says it really turns at', 100, 1680, 32, GRY, a, 'Bold'); v.text(f'{mea:.1f} m/s²', 980, 1675, 44, col, a, 'Black', anchor='rt')

def k_graph(v, T, a, x0=80, y0=1250, w=920, h=330):
    v.rrect(x0 - 20, y0 - 70, w + 40, h + 110, 26, DIM, 0.82 * a)
    v.text('K, LEARNED IN FLIGHT', x0 + 10, y0 - 50, 28, GRY, a, 'Bold')
    K = ON.rlag(T, 1, 0.3); v.text(f'K = {K:.2f}', x0 + w - 10, y0 - 58, 50, TEA, a, 'Black', anchor='rt')
    ta, tb, ka, kb = 82.6, 97.6, 0.6, 1.08
    def xy(t, k): return (x0 + (t - ta) / (tb - ta) * w, y0 + 20 + (kb - k) / (kb - ka) * (h - 30))
    for kk in (1.0, 0.75):
        p, q = xy(ta, kk), xy(tb, kk); v.line([p, q], WH, w=2, a=a * 0.3)
        v.text(f'{kk:.2f}', p[0] + 4, p[1] - 34, 24, GRY, a * 0.8, 'Bold')
    m = (ON.rl[:, 0] >= ta) & (ON.rl[:, 0] <= T)
    pts = [xy(t, k) for t, k in ON.rl[m][:, :2]]
    if len(pts) > 1: v.line(pts, TEA, w=7, a=a, glow=1)
    if pts: v.circle(pts[-1], 10, WH, a, fill=True)

def needs_panel(v, run, T, a, col, y=1500):
    v.rrect(60, y, 960, 270, 26, DIM, 0.82 * a)
    rows = [('a 70 m circle needs', f'{run.rlag(T, 3):.1f}', WH), ('the old formula would predict', f'{run.rlag(T, 4):.1f}', GRY),
            ('the log measures', f'{run.rlag(T, 5):.1f}', col)]
    for r, (l, val, c) in enumerate(rows):
        yy = y + 40 + r * 74; v.text(l, 100, yy, 34, GRY, a, 'Bold'); v.text(val + ' m/s²', 980, yy - 6, 46, c, a, 'Black', anchor='rt')

def stats_card(v, a, y=1270):
    v.rrect(60, y, 960, 420, 28, DIM, 0.82 * a)
    v.text('ASKED FOR A 70 m CIRCLE', 540, y + 40, 30, GRY, a, 'Bold', anchor='mt')
    v.text(f'{R_OFF:.0f} m', 300, y + 150, 96, ORA, a, 'Black', anchor='mm')
    v.text('→', 540, y + 150, 80, WH, a, 'Black', anchor='mm')
    v.text(f'{R_ON:.1f} m', 780, y + 150, 96, TEA, a, 'Black', anchor='mm')
    v.text('stock', 300, y + 225, 30, GRY, a, 'Bold', anchor='mm'); v.text('with the PR', 780, y + 225, 30, GRY, a, 'Bold', anchor='mm')
    v.text(f'every lap: {R_OFF - 70:.0f} m too wide → {R_ON - 70:.1f} m', 540, y + 300, 36, WH, a, 'Bold', anchor='mm')
    v.text('zig-zag course: 24.7 m → 16.7 m off the line on average', 540, y + 360, 28, GRY, a, 'Bold', anchor='mm')

CODE_OLD = ['// AP_L1_Control::nav_roll_cd(), stock', 'bank = atan(accel_demand /', '           (g * cos(pitch)))']
CODE_NEW = ['// PR #32070', 'bank = atan(accel_demand /', '           (g * cos(pitch) * K))', '// K = measured / modelled accel,', '//     filtered over 4 s (LACC_K_TC)']

def draw(i, sh):
    k, s, j, T = sh.frame_info(i); t = i / 30; tl = t - shot_t[k]; nm = s.name
    To, Tn = TOFF[i], TON[i]
    img = sh.base(i, haze=0.8)
    v = Vec(); a = fade_in(tl, 0.25, 0.35)
    if nm in ('hook', 'top_off', 'top_both'):
        ring(v, s, j, 70, WH, 0.9 * a)
        if nm == 'hook':
            path(v, s, j, OFF, To - 9, To, ORA, a, fade=True); path(v, s, j, ON, Tn - 9, Tn, TEA, a, fade=True)
        if nm == 'top_off': path(v, s, j, OFF, shot0(k), To, ORA, a)
        if nm == 'top_both':
            path(v, s, j, OFF, max(shot0(k) - 22, To - 22.2), To, ORA, a, fade=True); path(v, s, j, ON, max(shot0(k) + DT_B - 19, Tn - 18.8), Tn, TEA, a, fade=True)
        uo = dot(v, s, j, OFF, To, ORA, a)
        un = dot(v, s, j, ON, Tn, TEA, a) if VON[i] else None
        tag(v, uo, f'stock  {OFF.radius(To):.0f} m', ORA, a)
        if un is not None: tag(v, un, f'with the PR  {ON.radius(Tn):.0f} m', TEA, a)
        u70, ok, _ = proj(s, j, [[0, -70, 100.0]])
        if ok[0] and nm != 'hook': tag(v, u70[0], 'target 70 m', WH, a, dy=60, size=30)
        if nm == 'top_off' and tl > 3.0:
            ao = fade_in(tl, 3.0, 0.3); ang = OFF.ang(To) - 0.35
            p = np.array([math.cos(ang), math.sin(ang), 0.0]); uv, ok, _ = proj(s, j, [p * 70 + [0, 0, 100], p * 83 + [0, 0, 100]])
            if ok.all():
                v.line([uv[0], uv[1]], YEL, w=8, a=ao, glow=1)
                SW.pill(v, '+13 m too wide', float(np.clip(uv[1][0], 230, 850)), float(uv[1][1] + 70), YEL, ao, size=40)
    if nm in ('bank_off', 'bank_on'):
        run, col, Tp = (OFF, ORA, To) if nm == 'bank_off' else (ON, TEA, Tn)
        bank_hud(v, s, j, run, Tp, col, a)
        kit.code_card(v, CODE_OLD if nm == 'bank_off' else CODE_NEW, x=50, y=250, a=fade_in(tl, 0.5, 0.3), size=32,
                      hl={1: WH, 2: (col if nm == 'bank_on' else WH)}, title='ArduPlane source')
        if nm == 'bank_on': needs_panel(v, ON, Tn, fade_in(tl, 2.0, 0.3), TEA)
    if nm == 'accel_off': accel_arrows(v, s, j, OFF, To, a, ORA)
    if nm == 'learn':
        kit.code_card(v, CODE_NEW, x=50, y=250, a=fade_in(tl, 0.4, 0.3), size=32, hl={2: TEA, 3: TEA, 4: TEA}, title='the change')
        k_graph(v, Tn, fade_in(tl, 0.8, 0.3))
    if nm == 'top_both': stats_card(v, fade_in(tl, 3.0, 0.4))
    if nm == 'credit':
        kit.credit_card(v, [('AP_L1_Control: add lateral acceleration feedback', 34, WH),
                            ('PR #32070 by Rubén Pérez Alonso (rubenp02), open', 32, (200, 210, 230)),
                            ('Flown: ArduPlane 4.7.3 + the PR, default SITL plane,', 24, (170, 180, 195)),
                            ('NAVL1_LIM_BANK 65, LACC_K_TC 0 (orange) vs 4 s (teal)', 24, (170, 180, 195)),
                            ('Airframe: ArduMorph · code: github.com/YoussGm3o8/drone-shorts-lab', 24, (150, 160, 178))],
                        y=1180, a=fade_in(tl, 0.5, 0.3), title='CREDIT', col=TEA)
    img = v.over(img)
    S0 = shot_t
    if nm == 'hook':
        caption(img, 'Both planes were told: fly a 70 m circle', t, 0.12, 3.0, size=62, hl={'70': YEL, 'm': YEL})
        caption(img, 'One misses. Every lap.', t, 3.1, S0[1] - 0.05, size=80, hl={'misses.': ORA})
    if nm == 'bank_off': caption(img, 'It picks its bank from a textbook formula', t, S0[1] + 0.1, S0[2] - 0.05, y=1560, size=60, hl={'textbook': YEL})
    if nm == 'accel_off':
        caption(img, 'The formula assumes a perfect turn', t, S0[2] + 0.1, S0[2] + 2.8, y=560, size=62, hl={'perfect': YEL})
        caption(img, 'This plane gets less, so it drifts wide', t, S0[2] + 2.9, S0[3] - 0.05, y=560, size=60, hl={'less,': ORA})
    if nm == 'top_off': caption(img, '83 m instead of 70', t, S0[3] + 0.1, S0[4] - 0.05, y=1560, size=80, hl={'83': ORA, 'm': ORA})
    if nm == 'learn':
        caption(img, 'The PR measures the turn it really gets', t, S0[4] + 0.1, S0[4] + 3.6, y=1720, size=58, hl={'measures': TEA})
        caption(img, 'and learns K in one turn', t, S0[4] + 3.7, S0[5] - 0.05, y=1720, size=64, hl={'K': TEA})
    if nm == 'bank_on': caption(img, 'So it banks harder on purpose', t, S0[5] + 0.1, S0[6] - 0.05, y=1400, size=66, hl={'harder': TEA})
    if nm == 'top_both': caption(img, 'And the circle comes out right', t, S0[6] + 0.1, S0[7] - 0.05, y=300, size=64, hl={'right': TEA})
    if nm == 'credit': caption(img, 'Still an open PR. Go test it.', t, S0[7] + 0.1, S0[7] + 3.6, y=300, size=66, hl={'open': TEA})
    look.vignette(img, 0.22)
    return look.grain(img, t, 2.5)

def shot0(k): return sh.shots[k].ts[0]

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'check':
        kit.contact(sh, draw, [int(x) for x in sys.argv[2:]] or None); sys.exit()
    if os.environ.get('AUDIO_ONLY') != '1': sh.compose(draw, workers=int(os.environ.get('WORKERS', 4)))
    import s10_music
    thr_f = np.zeros(sh.n); spd_f = np.zeros(sh.n); near_f = np.zeros(sh.n)
    for i in range(sh.n):
        k_, s_, j_, T_ = sh.frame_info(i); who = WHO[k_][0]
        run, Tp = (OFF, TOFF[i]) if who == 'off' else (ON, TON[i])
        thr_f[i] = float(run.thr(Tp)); spd_f[i] = 23.5
        if who != 'both': near_f[i] = float(np.linalg.norm(run.pose(Tp)[0][0] - s_.cam[j_]))
    mix = s10_music.mix(sh.n / 30, shot_t, BEAT, thr_f, spd_f, near_f)
    out = sim.W / 'out'; out.mkdir(exist_ok=True)
    sh.finish(mix, out / f'{NAME}.mp4'); print('done', out / f'{NAME}.mp4')
