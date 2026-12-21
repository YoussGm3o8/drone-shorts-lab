"""Short 9: ArduPilot's plane_aerobatics.lua flies a whole airshow by itself.
The applet is by Matthew Hampsey, Andy Palmer and Andrew Tridgell, with controller help from Paul Riseborough and
testing by Henry Wurzburg (libraries/AP_Scripting/applets/Aerobatics/FixedWing). It was one of the scripted
aerobatics projects shown at ArduPilot DevCon.

The flight is a real ArduPlane 4.7.3 SITL run (aero/fly_aero.py), set up like ArduPilot's own AerobaticsScripting
autotest: plane-3d model, the unmodified plane_aerobatics.lua, the SuperAirShow schedule (Schedules/AirShow.txt)
installed as trick72.txt and started on an RC switch. Everything on screen comes from that log: the true pose
(SIM, SIM2), the target pose the script steers toward (POST), its path error (AERT), the servo outputs that move
the surfaces (RCOU) and the trick names it printed. The airframe is the ArduMorph fixed-wing (examples/plane.toml)
dressed as an aerobatic sport plane (lib/aplane.py)."""
import sys, os, math, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation as Rot, Slerp
from scipy.interpolate import CubicSpline
import render as R, kit, look, scenery as S, comp as C, sim
import swarmpanels as SW
from kit import Shot, Vec, window, fade_in
from sim import mat
import aplane

NAME = 's09_aero'
RD = sim.W / 'runs' / 'aero_airshow'
Z = np.load(RD / 'series.npz'); J = json.load(open(RD / 'tricks.json'))
N0, E0 = 660.0, -40.0                       # scene origin: middle of the aerobatic box
M_ = np.array([[0, 1, 0], [1, 0, 0], [0, 0, -1.0]]); F_ = np.diag([1, -1, -1.0])
def ned_to_world(p): p = np.asarray(p, float); return np.c_[p[:, 1] - E0, p[:, 0] - N0, -p[:, 2]]
def q_to_rot(q):  # scalar-first NED/FRD quaternion -> Rotation body FLU -> world ENU
    r = Rot.from_quat(np.c_[q[:, 1:4], q[:, 0:1]]); return Rot.from_matrix(M_ @ r.as_matrix() @ F_)
def _uniq(t): return np.r_[True, np.diff(t) > 1e-6]
S2 = Z['SIM2']; u = _uniq(S2[:, 0]); S2 = S2[u]
_pos = CubicSpline(S2[:, 0], ned_to_world(S2[:, 1:4]))
SQ = Z['SIM']; u = _uniq(SQ[:, 0]); SQ = SQ[u]; _att = Slerp(SQ[:, 0], q_to_rot(SQ[:, 1:5]))
PT = Z['POST']; u = _uniq(PT[:, 0]); PT = PT[u]; _tpos = CubicSpline(PT[:, 0], ned_to_world(PT[:, 1:4])); _tatt = Slerp(PT[:, 0], q_to_rot(PT[:, 4:8]))
AE = Z['AERT']; RC = Z['RCOU']; CT = Z['CTUN']
T0, T1 = J['start'], J['end']
def pose(T): T = np.clip(np.atleast_1d(T), SQ[0, 0], SQ[-1, 0]); return _pos(T), _att(T)
def tpose(T): T = np.clip(np.atleast_1d(T), PT[0, 0], PT[-1, 0]); return _tpos(T), _tatt(T)
def perr(T): return np.interp(T, AE[:, 0], AE[:, 1])
def servo(T, c): return np.interp(T, RC[:, 0], RC[:, c])
def defl(T):
    return dict(ail=(servo(T, 1) - 1500) / 400 * 20, elev=(servo(T, 2) - 1500) / 400 * 22, rud=-(servo(T, 4) - 1500) / 400 * 25)
def thr(T): return np.clip((servo(T, 3) - 1000) / 1000, 0, 1)
def aspd(T): return np.interp(T, CT[:, 0], CT[:, 1])
TR = {x['name']: x for x in J['tricks']}
def trick_at(T):
    for x in J['tricks']:
        if x['t0'] <= T < x['t1']: return x['name']
    return ''
NICE = dict(Loop='Loop', HalfReverseCubanEight='Half reverse Cuban eight', ScaleFigureEight='Figure eight', Immelmann='Immelmann', Roll='Slow roll',
            **{'Split-S': 'Split-S'}, RollingCircle='Rolling circle', HumptyBump='Humpty bump', HalfCubanEight='Half Cuban eight', BarrelRoll='Barrel roll',
            CrossBoxTopHat='Top hat', TriangularLoop='Triangular loop')
NTRICK = len(J['tricks'])
print('tricks', NTRICK, 'perr mean %.2f max %.2f' % (J['perr_mean'], J['perr_max']))

# ---------------- scene: an alpine lake under the aerobatic box, summer midday ----------------
R.CLIP = (0.2, 9000)                       # the alps are 2 to 8 km away
GROUND = S.ground(S.make_tex('lake.png'), size=2400, col=(1.0, 1.0, 1.0), uv=60.0)
scene, ZFN = S.alpine('alps9', seed=9)
scene += S.forest_on(91, 440, 900, 700, ZFN, h=(16, 26))
scene += S.forest_on(92, 850, 1500, 400, ZFN, h=(18, 28), zmax=380)

plane = aplane.AeroPlane('ap_red')
models = plane.models('p0') + plane.models('g0', ghost=(0.35, 0.9, 1.0))
sh = kit.Short(NAME, 'day', hfov=0.5, scene=scene, ground_xml=GROUND)

BPM = 168; BEAT = 60 / BPM
def seg(t0, beats, speed=1.0): return [(t0, t0 + beats * BEAT * speed, speed)]
GHOST = []   # per shot: show the target ghost
def add(shot, ghost=False): sh.add(shot); GHOST.append(ghost)
def tripod(at, lead=0.0, k=0.6):
    """camera fixed at `at`, aimed at the plane (slightly smoothed, `lead` s ahead along the path)."""
    def f(ts):
        n = len(ts); P = pose(np.asarray(ts) + lead)[0]
        P = kit.smooth(P, int(k * 30)) if k > 0 else P
        return np.tile(at, (n, 1)), P
    return f
def side(off=(9.0, 0.0, 1.0), k=0.6, look_k=0.1):
    """a camera flying alongside: the plane's own smoothed path plus a fixed sideways offset."""
    def f(ts):
        P = pose(np.asarray(ts))[0]
        return kit.smooth(P, int(k * 30)) + np.asarray(off), kit.smooth(P, max(1, int(look_k * 30)))
    return f
def chase(back=6.5, side=2.2, up=1.0, look=3.0, k=0.5, roll_k=0.35):
    """behind and to the side of the plane, along its velocity, banking a little with it."""
    def f(ts):
        ts = np.asarray(ts); P, Rb = pose(ts); V = (pose(ts + 0.05)[0] - pose(ts - 0.05)[0]) / 0.1
        Vs = kit.smooth(V, int(k * 30)); vh = Vs / np.linalg.norm(Vs, axis=1, keepdims=True)
        hz = np.c_[vh[:, 0], vh[:, 1], np.zeros(len(vh))]; hn = np.linalg.norm(hz, axis=1, keepdims=True)
        hz = np.where(hn > 0.2, hz / np.maximum(hn, 1e-6), np.nan);
        for c in range(3): hz[:, c] = np.interp(np.arange(len(hz)), np.flatnonzero(~np.isnan(hz[:, c])), hz[~np.isnan(hz[:, c]), c])
        sd = np.cross(np.array([0, 0, 1.0]), hz)
        cam = P - back * vh + side * sd + up * np.array([0, 0, 1.0])
        cam = kit.smooth(cam, int(k * 30)); tgt = kit.smooth(P + look * vh, int(k * 30))
        roll = np.clip(Rb.as_euler('ZYX')[:, 2], -1.2, 1.2) * roll_k
        return cam, tgt, kit.smooth(np.c_[roll, roll, roll], int(k * 30))[:, 0]
    return f

# 0 hook: the loop, from the side of the box (5 s real time)
add(Shot(seg(62.9, 16), side((9.0, 0.0, -2.5)), name='loop'))
# 1 the schedule is a text file: rolling circle from high and wide, 2x
add(Shot(seg(144.4, 20, 2.0), chase(11.0, 5.0, 3.5, roll_k=0.0), name='rcircle'))
# 2 tricks are built from pieces: triangular loop, side view, 1.4x
add(Shot(seg(233.2, 20, 1.36), side((-9.0, 0.0, 1.5)), name='tri'))
# 3 the target ghost: Immelmann, chase (real time)
add(Shot(seg(113.9, 16), chase(10.0, 3.2, 1.5), name='immel'), ghost=True)
# 4 rate commands -> surfaces: barrel roll chase
add(Shot(seg(197.0, 20), chase(8.5, 2.6, 1.1, roll_k=0.5), name='barrel'))
# 5 montage: split-S (tripod), humpty bump (chase), top hat (tripod)
add(Shot(seg(131.0, 12), side((9.0, 0.0, -2.0)), name='splits'))
add(Shot(seg(167.0, 12, 1.4), side((9.0, 0.0, 1.0)), name='humpty'))
add(Shot(seg(219.0, 12, 1.6), side((0.0, 9.0, 1.0)), name='tophat'))
# 6 the whole show: trail building over the box, plane hidden, orbiting camera
SHOW_SPEED = (T1 - T0) / (24 * BEAT)
def c_show(ts):
    n = len(ts); a = np.radians(np.linspace(-20, 25, n))
    return np.c_[640 * np.cos(a) - 15, 640 * np.sin(a), np.linspace(360, 400, n)], np.tile([-15.0, 0.0, 95.0], (n, 1))
add(Shot([(T0, T1, SHOW_SPEED)], c_show, name='show'))
# 7 credit: last pass, low chase
add(Shot(seg(242.0, 12), chase(9.0, -2.8, 0.9), name='credit'))

ts_all = sh.all_ts(); HIDE = np.array([0, 0, -300.0])
st0 = sh.starts(); shot_t = [x / 30 for x in st0]
P_all, R_all = pose(ts_all); D_all = defl(ts_all)
GP, GR = tpose(ts_all)
show_k = [k for k, s in enumerate(sh.shots) if s.name == 'show'][0]
hidep = np.zeros(sh.n, bool); hidep[st0[show_k]:st0[show_k + 1]] = True
hideg = np.ones(sh.n, bool)
for k, g in enumerate(GHOST):
    if g: hideg[st0[k]:st0[k + 1]] = False
PPp = np.where(hidep[:, None], HIDE, P_all); GPp = np.where(hideg[:, None], HIDE, GP)
prop = np.cumsum(0.9 + 1.4 * thr(ts_all))
ents = plane.entries('p0', PPp, R_all, D_all, prop)
ents.update(plane.entries('g0', GPp, GR, defl(ts_all), ghost=True))
sh.render(models, ents)
sh.render_mask(models, ents)
print('starts', st0, 'secs', round(sh.n / 30, 1))
shot_t.append(sh.n / 30)


# ---------------- overlays ----------------
WH = (255, 255, 255); YEL = SW.YEL; RED = SW.RED; GRN = SW.GRN; CYA = SW.CYA; ORA = (255, 150, 60); GRY = (170, 180, 195)
FX = (1080 / 2) / math.tan(sh.hfov / 2)
def caption(img, text, t, t0, t1, y=1430, size=70, hl=None):
    if window(t, t0, t1, 0.12) <= 0: return
    C.caption(img, text, y=y, size=size, t=t - t0, hl=hl)

def seg_class(T):
    """what the script's path is doing at T, from the target pose: a roll, a vertical arc or a straight line."""
    T = np.atleast_1d(T); _, Ra = tpose(T); _, Rb = tpose(T + 0.05)
    w = np.degrees((Ra.inv() * Rb).as_rotvec() / 0.05)
    return np.where(np.abs(w[:, 0]) > 40, 2, np.where(np.abs(w[:, 1]) > 12, 1, 0))
SEGC = {0: (235, 238, 245), 1: YEL, 2: ORA}

def smoke_alpha(T, s, j, dur=3.2, n=80):
    """white smoke from the tail, aged in sim time, drifting and widening; width from the real depth.
    Drawn as a coverage map with LIGHTEN so overlapping round caps don't stack into beads."""
    import cairo
    from scipy.ndimage import gaussian_filter
    ages = np.r_[np.linspace(0.0, 0.3, 16), np.linspace(0.33, dur, n - 16)]; Ts = T - ages
    Pp, Rp = pose(Ts); tail = Pp + Rp.apply([-0.85, 0.0, 0.05]) + ages[:, None] * np.array([0.25, 0.15, 0.18])
    uv, ok, x = look.project(s.cam[j], s.q[j], tail, sh.hfov)
    wm = 0.22 + 0.55 * ages; al = 0.8 * (1 - ages / dur) ** 1.3
    out = np.zeros((1920, 1080), np.float32)
    for wk, ak, blur in ((2.2, 0.25, 10), (1.0, 0.8, 2)):
        surf = cairo.ImageSurface(cairo.FORMAT_RGB24, 1080, 1920); c = cairo.Context(surf)
        c.set_source_rgb(0, 0, 0); c.paint(); c.set_operator(cairo.OPERATOR_LIGHTEN); c.set_line_cap(cairo.LINE_CAP_ROUND)
        for q in range(n - 1, 0, -1):
            if not (ok[q] and ok[q - 1]): continue
            fade = float(np.clip((min(x[q], x[q - 1]) - 3.0) / 4.0, 0, 1))
            if fade <= 0: continue
            w = min(FX * wm[q] / x[q] * wk, 240 * wk); g = al[q] * ak * fade
            c.set_line_width(max(w, 1.5)); c.set_source_rgb(g, g, g); c.move_to(*uv[q]); c.line_to(*uv[q - 1]); c.stroke()
        a = np.ndarray((1920, surf.get_stride() // 4, 4), np.uint8, surf.get_data())[:, :1080, 1].astype(np.float32) / 255
        a = gaussian_filter(a, blur)
        out = 1 - (1 - out) * (1 - a)
    return out

def racing_line(v, i, T, s, j, ahead=2.6, a=1.0):
    """the path the script is about to fly, coloured by piece: straight white, arc yellow, roll orange."""
    Ts = T + np.linspace(0.0, ahead, 70); P, _ = tpose(Ts); cl = seg_class(Ts)
    uv, ok, x = look.project(s.cam[j], s.q[j], P, sh.hfov)
    for q in range(1, len(Ts)):
        if not (ok[q] and ok[q - 1]): continue
        f = 1 - q / len(Ts)
        v.line([uv[q - 1], uv[q]], SEGC[int(cl[q])], w=max(3.0, min(14.0, FX * 0.12 / x[q])), a=a * (0.25 + 0.75 * f), glow=1)

def tag_at(v, i, p, text, col, a, dy=-120):
    u = sh.pz(i, np.asarray(p)[None])[0]
    if not (-200 < u[0] < 1280 and 0 < u[1] < 1920): return
    SW.pill(v, text, float(np.clip(u[0], 200, 880)), float(np.clip(u[1] + dy, 260, 1700)), col, a, size=36)

def trick_pill(v, T, a, y=190):
    nm = trick_at(T)
    if not nm: return
    k = [x['name'] for x in J['tricks']].index(nm) + 1
    SW.pill(v, f'{k}/{NTRICK}  {NICE[nm]}', 540, y, WH, a, size=44)

SCHED = ['name: SuperAirShow', 'loop 25 0 1', 'half_reverse_cuban_eight 25', 'scale_figure_eight -40 -45', 'immelmann_turn 30',
         'straight_roll 80 2', 'split_s 30', 'rolling_circle -75 1', 'humpty_bump 20 60', 'half_cuban_eight 25',
         'barrel_roll 30 100 2', 'crossbox_tophat 20 60 60', 'triangular_loop 20 60']
TRI = ['function triangular_loop(r, h)', '  path_straight      roll_angle(180)', '  path_vertical_arc  135 deg',
       '  path_straight      roll_angle(90) x2', '  path_vertical_arc  90 deg', '  path_straight      roll_angle(90) x2',
       '  path_vertical_arc  135 deg', '  path_straight      roll_angle(180)']
TRI_T = [232.7, 234.15, 236.1, 237.15, 238.5, 239.65, 241.55, 1e9]
TRI_C = [ORA, YEL, ORA, YEL, ORA, YEL, ORA]
def body_rates(T):
    _, Ra = pose(T); _, Rb = pose(T + 0.04); return np.degrees((Ra.inv() * Rb).as_rotvec() / 0.04)[0]

def surfaces_panel(v, T, a, y=1180):
    """the four outputs the rate controller drives, straight from the RCOU log."""
    v.rrect(60, y, 960, 330, 26, (10, 12, 18), 0.8 * a)
    v.text('WHAT THE SURFACES ARE DOING', 96, y + 26, 26, GRY, a, 'Bold')
    w = body_rates(T); v.text(f'roll rate {abs(w[0]):3.0f}°/s', 984, y + 26, 26, ORA, a, 'Bold', anchor='rt')
    rows = [('aileron', (float(servo(T, 1)) - 1500) / 400, ORA), ('elevator', (float(servo(T, 2)) - 1500) / 400, YEL),
            ('rudder', (float(servo(T, 4)) - 1500) / 400, CYA), ('throttle', float(thr(T)), GRN)]
    for r, (nm, val, col) in enumerate(rows):
        yy = y + 86 + r * 58; v.text(nm, 96, yy, 32, WH, a, 'Bold', anchor='lm')
        x0, x1 = 300, 980; xm = (x0 + x1) / 2
        v.rrect(x0, yy - 12, x1 - x0, 24, 12, (40, 44, 56), 0.9 * a)
        if nm == 'throttle': v.rrect(x0, yy - 12, max(24, (x1 - x0) * val), 24, 12, col, a)
        else:
            val = float(np.clip(val, -1, 1)); xa, xb = sorted([xm, xm + val * (x1 - x0) / 2])
            v.rrect(xa, yy - 12, max(xb - xa, 6), 24, 10, col, a); v.line([(xm, yy - 18), (xm, yy + 18)], WH, w=3, a=a * 0.6)

def stats_card(v, a, y=1240):
    v.rrect(60, y, 960, 300, 28, (10, 12, 18), 0.8 * a)
    cols = [(f'{NTRICK}', 'tricks'), (f'{(T1 - T0) / 60:.0f} min', 'no pilot'), (f'{J["perr_mean"]:.1f} m', 'average off the line')]
    for k, (big, small) in enumerate(cols):
        cx = 60 + 160 + k * 320
        v.text(big, cx, y + 110, 84, YEL if k == 2 else WH, a, 'Black', anchor='mm'); v.text(small, cx, y + 200, 30, GRY, a, 'Bold', anchor='mm')
    v.text(f'worst: the slow roll, {TR["Roll"]["perr_max"]:.1f} m off for a moment', 540, y + 262, 28, GRY, a, 'Bold', anchor='mm')

TCOL = [(255, 90, 90), (255, 150, 60), (255, 210, 70), (170, 230, 90), (80, 220, 140), (60, 210, 220), (90, 160, 255),
        (150, 120, 255), (220, 110, 240), (255, 120, 190), (240, 240, 240), (255, 180, 120)]
SHOW_TS = np.arange(T0, T1, 0.08); SHOW_P = pose(SHOW_TS)[0]
SHOW_K = np.array([[x['name'] for x in J['tricks']].index(trick_at(t)) if trick_at(t) else 0 for t in SHOW_TS])
def show_trail(v, i, T, s, j, a):
    m = SHOW_TS <= T; P = SHOW_P[m]; K = SHOW_K[m]
    if len(P) < 2: return
    uv, ok, x = look.project(s.cam[j], s.q[j], P, sh.hfov)
    for q in range(1, len(P)):
        if ok[q] and ok[q - 1]: v.line([uv[q - 1], uv[q]], TCOL[K[q]], w=5, a=a * 0.95, glow=0)
    v.circle(tuple(uv[-1]), 12, WH, a, fill=True)
    nm = trick_at(T)
    if nm: SW.pill(v, NICE[nm], float(np.clip(uv[-1][0], 220, 860)), float(uv[-1][1] - 70), TCOL[K[-1]], a, size=34)

def draw(i, sh):
    k, s, j, T = sh.frame_info(i); t = i / 30; tl = t - shot_t[k]; L = shot_t[k + 1] - shot_t[k]
    nm = s.name
    base = sh.base(i, haze=0.8)
    img = base.copy()
    if nm != 'show':
        sa = smoke_alpha(T, s, j)[..., None]
        img = Image.fromarray((np.asarray(img.convert('RGB'), np.float32) * (1 - sa) + np.array([244, 245, 248], np.float32) * sa).astype(np.uint8)).convert('RGBA')
    v0 = Vec()
    if nm in ('tri', 'immel'): racing_line(v0, i, T, s, j, a=fade_in(tl, 0.4, 0.4))
    img = v0.over(img)
    if nm != 'show':   # the plane stays in front of its own smoke
        m = look.mask_alpha(sh.masks[i])[..., None]
        img = Image.fromarray((np.asarray(base.convert('RGB'), np.float32) * m + np.asarray(img.convert('RGB'), np.float32) * (1 - m)).astype(np.uint8)).convert('RGBA')
    v = Vec()
    if nm != 'show' and nm != 'credit': trick_pill(v, T, fade_in(tl, 0.15, 0.25))
    if nm == 'rcircle':
        cur = SCHED.index('rolling_circle -75 1')
        kit.code_card(v, SCHED, x=60, y=290, a=fade_in(tl, 0.3, 0.3), size=30, hl={cur: YEL, 0: GRY}, title='Schedules/AirShow.txt')
    if nm == 'tri':
        q = int(np.searchsorted(TRI_T, T, side='right')) - 1
        kit.code_card(v, TRI, x=40, y=290, a=fade_in(tl, 0.3, 0.3), size=28, hl={0: GRY, **({q + 1: TRI_C[q]} if 0 <= q < 7 else {})}, title='one trick = a list of pieces')
    if nm == 'immel':
        a = fade_in(tl, 0.5, 0.3)
        tag_at(v, i, tpose(T)[0][0] + [0, 0, 0.5], 'target', CYA, a)
        SW.pill(v, f'off the target {float(perr(T)):.1f} m', 540, 1620, WH, a * fade_in(tl, 1.2, 0.3), size=40)
    if nm == 'barrel':
        a = fade_in(tl, 0.3, 0.3)
        kit.code_card(v, ['-- plane_aerobatics.lua, 40 times a second', 'vehicle:set_target_throttle_rate_rpy(', '    throttle, roll, pitch, yaw)'], x=60, y=290, a=a, size=30)
        surfaces_panel(v, T, a)
    if nm in ('splits', 'humpty', 'tophat'):
        x = TR[trick_at(T) or 'Split-S']
        SW.pill(v, f'{x["perr_mean"]:.1f} m average off the line', 540, 1620, YEL, fade_in(tl, 0.4, 0.25), size=40)
    if nm == 'show':
        a = fade_in(tl, 0.2, 0.4); show_trail(v, i, T, s, j, a)
        stats_card(v, fade_in(tl, 3.0, 0.4))
    if nm == 'credit':
        a = fade_in(tl, 0.4, 0.3)
        kit.credit_card(v, [('plane_aerobatics.lua, ArduPilot scripting applet', 38, WH),
                            ('Matthew Hampsey, Andy Palmer, Andrew Tridgell', 32, (200, 210, 230)),
                            ('controller help Paul Riseborough · testing Henry Wurzburg', 26, (170, 180, 195)),
                            ('Scripted aerobatics, shown at ArduPilot DevCon', 26, (170, 180, 195)),
                            ('Flown here: unmodified script + AirShow.txt in ArduPlane 4.7.3 SITL', 24, (150, 160, 178)),
                            ('Airframe: ArduMorph · code: github.com/YoussGm3o8/drone-shorts-lab', 24, (150, 160, 178))], y=1120, a=a, title='CREDIT', col=YEL)
    img = v.over(img)
    S0 = shot_t
    if nm == 'loop':
        caption(img, 'Nobody is flying this plane', t, 0.12, 2.5, size=76, hl={'Nobody': YEL})
        caption(img, 'A Lua script is', t, 2.6, S0[1] - 0.05, size=88, hl={'Lua': YEL, 'script': YEL})
    if nm == 'rcircle': caption(img, 'The whole airshow is a text file', t, S0[1] + 0.1, S0[2] - 0.05, size=70, hl={'text': YEL, 'file': YEL})
    if nm == 'tri':
        caption(img, 'Every trick is arcs, lines and rolls', t, S0[2] + 0.1, S0[2] + 3.3, size=66, hl={'arcs,': YEL, 'rolls': ORA})
        caption(img, 'The script turns them into one path', t, S0[2] + 3.4, S0[3] - 0.05, size=66, hl={'path': YEL})
    if nm == 'immel':
        caption(img, 'A target slides along that path', t, S0[3] + 0.1, S0[3] + 2.6, size=68, hl={'target': CYA})
        caption(img, 'The plane chases it', t, S0[3] + 2.7, S0[4] - 0.05, size=76, hl={'chases': CYA})
    if nm == 'barrel': caption(img, 'By asking ArduPlane for turn rates', t, S0[4] + 0.1, S0[5] - 0.05, y=560, size=66, hl={'turn': ORA, 'rates': ORA})
    if nm == 'splits': caption(img, 'Real ArduPlane code, simulated air', t, S0[5] + 0.1, S0[6] - 0.05, size=64, hl={'Real': YEL})
    if nm == 'humpty': caption(img, 'No stick inputs at all', t, S0[6] + 0.1, S0[7] - 0.05, size=70, hl={'No': YEL})
    if nm == 'tophat': caption(img, 'It keeps going', t, S0[7] + 0.1, S0[8] - 0.05, size=76)
    if nm == 'show':
        caption(img, 'The whole show, from the log', t, S0[8] + 0.1, S0[9] - 0.05, y=300, size=66, hl={'log': YEL})
    if nm == 'credit': caption(img, 'Write your own airshow', t, S0[9] + 0.1, S0[9] + 3.2, y=300, size=74, hl={'own': YEL})
    look.vignette(img, 0.22)
    return look.grain(img, t, 2.5)

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'check':
        kit.contact(sh, draw, [int(x) for x in sys.argv[2:]] or None); sys.exit()
    if os.environ.get('AUDIO_ONLY') != '1': sh.compose(draw, workers=int(os.environ.get('WORKERS', 4)))
    import s09_music
    thr_f = np.zeros(sh.n); spd_f = np.zeros(sh.n); near_f = np.zeros(sh.n)
    for i in range(sh.n):
        k_, s_, j_, T_ = sh.frame_info(i)
        thr_f[i] = float(thr(T_)); spd_f[i] = float(aspd(T_))
        if s_.name != 'show': near_f[i] = float(np.linalg.norm(pose(T_)[0][0] - s_.cam[j_]))
    mix = s09_music.mix(sh.n / 30, shot_t, BEAT, thr_f, spd_f, near_f)
    out = sim.W / 'out'; out.mkdir(exist_ok=True)
    sh.finish(mix, out / f'{NAME}.mp4'); print('done', out / f'{NAME}.mp4')
