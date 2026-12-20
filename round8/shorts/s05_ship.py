"""Short 5: VTOL ship landing, after Marine Drone Tech's DevCon 2026 talk "Autonomous VTOL Ship Landing" (Phuc Nguyen, Youngjong Park).
Real flight: ArduPlane SITL (quadplane physics) with SIM_SHIP (a 5 m/s ship on a 1 km circle, beacon as MAVLink sysid 17) and
ArduPilot's own plane_ship_landing.lua applet, set up like ArduPilot's ShipLanding autotest (ship/fly_ship.py). The applet runs the
whole landing: holdoff circle behind the ship, descent, approach on the tangent, QRTL with velocity matching. The throttle stages
(HIGH hold, MID descend, LOW approach) are driven over MAVLink the way MDT's GCS buttons do it. Airframe: ArduMorph quadplane."""
import sys, os, math, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import numpy as np
import trimesh
from trimesh import creation as TC
from scipy.spatial.transform import Rotation as Rot
import render as R, kit, look, scenery as S, music as Mu, comp as C, sim, qplane, shipdata as D
from kit import Shot, Vec, window, fade_in
from sim import mat

NAME = 's05_ship'; RUN = os.environ.get('RUN', 'ship_c')
RD = D.Run(RUN)
def tx(s, after=0.0): return RD.text_t(s, after)
T_BEACON = tx('Have beacon'); T_TO = tx('Mission: 1 VTOLTakeoff'); T_TR = tx('Transition started'); T_TRD = tx('Transition done')
T_RTL = tx('Mission: 4 RTL'); T_MID = RD.ev['t_thr_mid']; T_LOW = RD.ev['t_thr_low']
T_APP = tx('Starting approach'); T_P1 = tx('VTOL position1'); T_P2 = tx('VTOL position2'); T_DESC = tx('Land descend started')
T_FINAL = tx('Land final started'); T_TD = tx('SIM Hit ground', T_APP); T_DONE = tx('Land complete')
print('events', dict(beacon=T_BEACON, to=T_TO, tr=T_TR, trd=T_TRD, rtl=T_RTL, mid=T_MID, low=T_LOW, app=T_APP, p1=T_P1, p2=T_P2, desc=T_DESC, final=T_FINAL, td=T_TD, done=T_DONE))
QP = qplane.QuadPlane()
SEA = -4.6            # sea level below the deck (the SITL deck is at height 0)
def plane_pos(ts):
    p = RD.pos(ts).copy(); p[:, 2] = np.maximum(p[:, 2], 0.0) + QP.GEAR; return p
def ship_p3(ts):
    s = RD.ship_pos(ts); return np.c_[s, np.zeros(len(s))]
def to_world(ts, local):
    """ship-frame (x fwd, y left, z up) points to world, per time (local Nx3 or 3)."""
    local = np.broadcast_to(np.asarray(local, float), (len(ts), 3))
    return ship_p3(ts) + RD.ship_rot(ts).apply(local)
HD = 206.0; RAD = 80.0                       # holdoff distance from the applet's own report ("hd=206.0m"), RTL_RADIUS
for t_, x_ in RD.texts:
    if 'hd=' in x_:
        try: HD = float(x_.split('hd=')[1].split('m')[0])
        except ValueError: pass
print('holdoff dist', HD)

BPM = 104; BEAT = 60 / BPM
look.STYLES['ocean'] = dict(look.STYLES['day']); look.STYLES['ocean'].update(sun_e=30, sun_a=200, haze_d=900, haze_col=(196, 214, 232), hor=(212, 226, 240), cloud=0.5,
                                                                              light=((1.0, 0.95, 0.86), 1.35))
sh = kit.Short(NAME, 'ocean', hfov=0.8)
def seg(t0, t1, beats): return [(t0, t1, (t1 - t0) / (beats * BEAT))]
def PP(ts, k=1): return kit.smooth(plane_pos(ts), k)
def shipcam(ts, cam_l, tgt_l):
    return to_world(ts, cam_l), to_world(ts, tgt_l)
def ep(a, b, n): return kit.ease_path(a, b, n)
# 0 hook: on the pad's edge looking aft. The plane comes in behind the ship, brakes and hangs over the deck (10 beats)
H0a, H0b = T_P1 - 3.5, T_DESC + 2.5
def c0(ts):
    n = len(ts); cam = ep((4.4, 3.2, 2.0), (4.0, 2.6, 2.4), n)
    cw = to_world(ts, cam); p = PP(ts, 9)
    tgt = to_world(ts, np.array([-12.0, 0, 6.0])) * 0.55 + p * 0.45
    return cw, kit.smooth(tgt, 15)
sh.add(Shot(seg(H0a, H0b, 10), c0))
# 1 takeoff from the moving deck, low at the stern quarter (10 beats)
def c1(ts):
    n = len(ts); cam = ep((-13.0, -9.0, 1.4), (-14.0, -11.0, 3.6), n)
    p = PP(ts, 9); tg = to_world(ts, np.array([0, 0, 1.0])) * 0.5 + p * 0.5
    return to_world(ts, cam), kit.smooth(tg + [0, 0, 0.6], 15)
sh.add(Shot(seg(T_TO - 1.0, T_TO + 14.0, 10), c1))
# 2 panel A background: wide, the climb and the transition to forward flight above the ship (14 beats)
def c2(ts):
    n = len(ts); cam = ep((-60.0, -70.0, 22.0), (-40.0, -95.0, 40.0), n)
    tg = to_world(ts, np.array([10.0, 0, 0])) * 0.55 + PP(ts, 15) * 0.45
    return to_world(ts, cam), kit.smooth(tg, 25)
sh.add(Shot(seg(T_TO + 14.0, T_TRD + 10.0, 14), c2))
# 3 the job and the trip home, high and wide: the plane leaves, the ship keeps going (10 beats)
T3a, T3b = T_TRD + 10.0, T_RTL + 32.0
def c3(ts):
    n = len(ts); s = np.linspace(0, 1, n)[:, None]
    cam = np.array([180.0, -380.0, 330.0]) + s * np.array([60.0, 40.0, 10.0])
    tgt = np.array([160.0, 220.0, 0.0]) + s * np.array([60.0, 40.0, 0])
    return cam, tgt
sh.add(Shot(seg(T3a, T3b, 10), c3))
# 4 panel B background: high above the ship, the holdoff loops behind it (14 beats)
T4a, T4b = T3b, T_MID
def c4(ts):
    n = len(ts); cam = ep((-150.0, -260.0, 320.0), (-130.0, -250.0, 300.0), n)
    return to_world(ts, cam), to_world(ts, np.array([-150.0, -40.0, 0.0]))
sh.add(Shot(seg(T4a, T4b, 14), c4))
# 5 panel C background: chase the descending holdoff loop, ship in view (12 beats)
def c5(ts):
    n = len(ts); p = PP(ts, 31)
    sp = to_world(ts, np.array([0.0, 0, 0])); d = sp - p; d[:, 2] = 0; d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
    cam = p - d * 70 + np.array([0, 0, 26.0]) + np.c_[-d[:, 1], d[:, 0], np.zeros(n)] * 25
    return kit.smooth(cam, 41), kit.smooth(p * 0.6 + sp * 0.4, 31)
sh.add(Shot(seg(T_MID, T_LOW + 16.0, 12), c5))
# 6 the approach: chase from behind and above along the tangent toward the stern (12 beats)
T6a, T6b = T_APP - 3.0, T_P1 - 1.0
def c6(ts):
    n = len(ts); p = PP(ts, 21); v = kit.smooth(RD.vel(ts), 31); v[:, 2] = 0; u = v / (np.linalg.norm(v, axis=1, keepdims=True) + 1e-6)
    cam = p - u * 22 + np.array([0, 0, 7.0]) + np.c_[-u[:, 1], u[:, 0], np.zeros(n)] * 6
    tgt = p * 0.7 + to_world(ts, np.array([0.0, 0, 0])) * 0.3
    return kit.smooth(cam, 31), kit.smooth(tgt, 21)
sh.add(Shot(seg(T6a, T6b, 12), c6))
# 7 panel D background: side view from the ship's rail, it hovers over the pad and comes down with the deck (10 beats)
def c7(ts):
    n = len(ts); cam = ep((6.0, -17.0, 6.5), (4.0, -16.0, 5.0), n)
    return to_world(ts, cam), kit.smooth(PP(ts, 15) * 0.5 + to_world(ts, np.array([0, 0, 1.5])) * 0.5, 15)
sh.add(Shot(seg(T_DESC, T_FINAL + 2.0, 10), c7))
# 8 hero: touchdown and ride along, slow orbit around the stern, the wake behind (10 beats)
T8a, T8b = T_TD - 2.0, T_TD + 14.0
def c8(ts):
    n = len(ts); s = np.linspace(0, 1, n); a = np.radians(200 + 70 * (s * s * (3 - 2 * s)))
    cam = np.c_[6 + 26 * np.cos(a), 26 * np.sin(a), 5.0 + 6 * s]
    return to_world(ts, cam), to_world(ts, np.array([1.0, 0, 1.0]))
sh.add(Shot(seg(T8a, T8b, 10), c8))
print('starts', sh.starts()); print('frames', sh.n, 'secs', round(sh.n / 30, 1))

# ---------------- world: open ocean, a tuna boat with a 10 m pad on its aft deck ----------------
MD = S.MESH
def bx(sx, sy, sz, x, y, z):
    m = TC.box([sx, sy, sz]); m.apply_translation([x, y, z]); return m
def cyl(p0, p1, r, sec=12):
    p0 = np.asarray(p0, float); p1 = np.asarray(p1, float); d = p1 - p0; L = np.linalg.norm(d)
    m = TC.cylinder(radius=r, height=L, sections=sec); z = np.array([0, 0, 1.0]); u = d / L; ax = np.cross(z, u)
    if np.linalg.norm(ax) > 1e-9: m.apply_transform(trimesh.transformations.rotation_matrix(math.acos(np.clip(u @ z, -1, 1)), ax))
    elif u[2] < 0: m.apply_transform(trimesh.transformations.rotation_matrix(math.pi, [1, 0, 0]))
    m.apply_translation((p0 + p1) / 2); return m
def exp(name, meshes):
    p = MD / f'{name}.obj'; trimesh.util.concatenate(meshes).export(str(p), file_type='obj', include_normals=True); return p
def vis(name, p, material, cast=True): return f'<visual name="{name}"><cast_shadows>{"true" if cast else "false"}</cast_shadows><geometry><mesh><uri>{p}</uri></mesh></geometry>{material}</visual>'
def moving(name, visuals): return f'<model name="{name}"><static>false</static><link name="l"><gravity>false</gravity>{visuals}</link></model>'
def static(name, visuals, pose='0 0 0 0 0 0'): return f'<model name="{name}"><static>true</static><pose>{pose}</pose><link name="l">{visuals}</link></model>'

def make_ocean_tex():
    p = sim.TEX / 'ocean.png'
    if p.exists(): return 'ocean.png'
    from PIL import Image, ImageFilter
    n = 1024; y, x = np.mgrid[0:n, 0:n] / n
    sw = S.vnoise(x * 3, y * 9, 101, 5); ch = S.vnoise(x * 14, y * 34, 102, 4); fine = S.vnoise(x * 60, y * 120, 103, 2)
    cap = S.vnoise(x * 10, y * 26, 104, 4)
    base = np.array([18, 52, 78.]); crest = np.array([46, 98, 128.]); trough = np.array([10, 32, 54.])
    k = np.clip((sw - 0.35) * 1.5, 0, 1)[..., None]
    img = trough * (1 - k) + crest * k + (ch[..., None] - 0.5) * np.array([18, 30, 36]) + (fine[..., None] - 0.5) * 12
    wc = np.clip((cap - 0.74) * 14, 0, 1) * np.clip((ch - 0.55) * 6, 0, 1)
    img = img * (1 - wc[..., None]) + np.array([225, 236, 240.]) * wc[..., None]
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7)).save(p)
    return 'ocean.png'
def make_foam_tex():
    p = sim.TEX / 'foam.png'
    if p.exists(): return 'foam.png'
    from PIL import Image, ImageFilter
    n = 512; y, x = np.mgrid[0:n, 0:n] / n
    a = S.vnoise(x * 6, y * 30, 111, 5); b = S.vnoise(x * 24, y * 90, 112, 3)
    v = np.clip((a - 0.3) * 1.6 + (b - 0.5) * 0.6, 0, 1)
    img = np.array([120, 160, 180.]) * (1 - v[..., None]) + np.array([242, 248, 250.]) * v[..., None]
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8)).save(p)
    return 'foam.png'
def make_deck_tex():
    p = sim.TEX / 'deck.png'
    if p.exists(): return 'deck.png'
    from PIL import Image, ImageFilter
    n = 512; y, x = np.mgrid[0:n, 0:n] / n
    a = S.vnoise(x * 5, y * 5, 121, 5); b = S.vnoise(x * 80, y * 80, 122, 2); rust = S.vnoise(x * 9, y * 9, 123, 4) > 0.7
    img = np.array([96, 104, 104.]) + (a[..., None] - 0.5) * 22 + (b[..., None] - 0.5) * 14 + rust[..., None] * np.array([18, 2, -10.])
    plate = ((x * 4) % 1 < 0.006) | ((y * 2) % 1 < 0.006); img -= plate[..., None] * 26
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6)).save(p)
    return 'deck.png'

def tmat(tex, col, rough=0.9, tr=None):
    m = S.tex_mat(tex, col, rough=rough)
    return m + (f'<transparency>{tr}</transparency>' if tr is not None else '')

# hull: lofted sections along x, ship frame (x fwd, y left), deck at 0 aft rising to a forecastle
XS = np.r_[np.linspace(-8, 24, 9), np.linspace(26, 50, 13), [51.2, 52.0]]
def half_b(x): return np.where(x < 28, 6.0 - np.clip((-4 - x) / 4, 0, 1) * 0.4, 6.0 * np.sqrt(np.clip(1 - ((x - 28) / 24.2) ** 2, 0.0004, 1)))
def deck_z(x): return np.where(x < 24, 0.0, np.clip((x - 24) / 7, 0, 1) * 2.6 + np.clip((x - 31) / 21, 0, 1) * 0.9)
def hull_mesh():
    secs = []
    for x in XS:
        b = float(half_b(x)); zd = float(deck_z(x)); kl = -7.0 + max(0, x - 40) * 0.35
        prof = [(b, zd), (b * 0.99, -2.5), (b * 0.93, -4.6), (b * 0.70, kl + 1.5), (b * 0.25, kl + 0.2), (0.0, kl)]
        side = prof + [(-yy, zz) for yy, zz in prof[::-1][1:]]
        secs.append([(x, yy, zz) for yy, zz in side])
    n = len(secs[0]); V = np.array([p for s in secs for p in s]); F = []
    for i in range(len(secs) - 1):
        for j in range(n - 1):
            a = i * n + j; b = i * n + j + 1; c = (i + 1) * n + j + 1; d = (i + 1) * n + j; F += [(a, d, c), (a, c, b)]
    c0 = len(V); V = np.r_[V, [np.mean(secs[0], 0)]]
    for j in range(n - 1): F.append((c0, j + 1, j))
    m = trimesh.Trimesh(V, np.array(F), process=True)
    return m
def deck_mesh():
    V = []; F = []
    for i, x in enumerate(XS[:-1]):
        b = float(half_b(x)) * 0.995; zd = float(deck_z(x)) + 0.01
        V += [(x, b, zd), (x, -b, zd)]
    for i in range(len(XS) - 2):
        a = 2 * i; F += [(a, a + 1, a + 3), (a, a + 3, a + 2)]
    return trimesh.Trimesh(np.array(V), np.array(F), process=False)
def bulwark(x0, x1, h=1.1, th=0.12):
    ms = []
    for s in (1, -1):
        xx = np.linspace(x0, x1, 12)
        for a, b in zip(xx[:-1], xx[1:]):
            y0 = float(half_b(a)) - th / 2; y1 = float(half_b(b)) - th / 2; z0 = float(deck_z(a)); z1 = float(deck_z(b))
            V = np.array([(a, s * y0, z0), (b, s * y1, z1), (b, s * y1, z1 + h), (a, s * y0, z0 + h)])
            ms.append(trimesh.Trimesh(np.r_[V, V + [0, -s * th, 0]], [(0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6), (3, 2, 6), (3, 6, 7)], process=False))
    return ms
hull = hull_mesh(); hull.fix_normals() if hasattr(hull, 'fix_normals') and False else None
if hull.volume < 0: hull.invert()
deckp = exp('ship_deck', [deck_mesh()])
for v_ in (deckp,):
    # planar UVs for the deck texture (2 m per tile)
    m_ = trimesh.load(str(v_)); uv = m_.vertices[:, :2] / 8.0
    m_.visual = trimesh.visual.TextureVisuals(uv=uv); m_.export(str(v_), file_type='obj', include_normals=True)
WHITE = mat((0.93, 0.94, 0.95), rough=0.45, spec=0.35); NAVY = mat((0.07, 0.13, 0.25), rough=0.35, metal=0.2, spec=0.5)
ORANGE = mat((1.0, 0.42, 0.06), rough=0.45, spec=0.35); GLASS = mat((0.04, 0.07, 0.1), rough=0.05, metal=0.2, spec=0.95)
GREY = mat((0.45, 0.47, 0.48), rough=0.5, metal=0.5, spec=0.35); DARK = mat((0.12, 0.12, 0.13), rough=0.5, metal=0.4)
YELLOW = mat((1.0, 0.8, 0.06), rough=0.5); PADC = mat((0.2, 0.3, 0.28), rough=0.85); RED = mat((0.75, 0.1, 0.08), rough=0.5)
sup = [bx(16, 9, 3.0, 22, 0, 1.5), bx(9, 11, 3.0, 24.5, 0, 4.5), bx(7, 8, 2.6, 24.5, 0, 7.3)]
sup += [bx(0.3, 11.2, 0.25, 29.1, 0, 6.05), bx(2, 2, 0.6, 18.5, 2.6, 3.3), bx(2, 2, 0.6, 18.5, -2.6, 3.3)]
glass = [bx(0.1, 7.6, 1.3, 28.06, 0, 7.4), bx(6.4, 0.1, 1.3, 24.6, 4.02, 7.4), bx(6.4, 0.1, 1.3, 24.6, -4.02, 7.4),
         bx(0.1, 10.6, 0.9, 29.02, 0, 4.9), bx(14, 0.1, 0.7, 21.5, 4.52, 1.9), bx(14, 0.1, 0.7, 21.5, -4.52, 1.9)]
funnel = [bx(2.6, 2.4, 5.0, 16.3, 0, 5.5)]; funtop = [bx(2.7, 2.5, 0.9, 16.3, 0, 7.6)]
mast = [cyl((25, 0, 8.6), (25, 0, 14.5), 0.18), bx(0.2, 3.8, 0.12, 25, 0, 12.6), cyl((26.2, 0, 8.6), (26.2, 0, 11.4), 0.06), cyl((23.8, 1.5, 8.6), (23.8, 1.5, 12.5), 0.04),
        cyl((34, 0, 3.0), (34, 0, 23), 0.28), cyl((34, 0, 14), (30.5, 0, 9.0), 0.12), bx(2.4, 2.4, 1.6, 34, 0, 20.2), cyl((34, 0, 21), (34, 0, 24), 0.05)]
radar = [bx(0.5, 3.4, 0.18, 25, 0, 14.6)]
skiff = [bx(6.0, 2.6, 1.6, 39.0, 0, deck_z(39.0) + 0.8), bx(1.6, 1.8, 1.2, 37.5, 0, deck_z(39.0) + 2.2)]
bits = [cyl((x, y, 0), (x, y, 0.7), 0.22) for x, y in ((-6.5, 4.6), (-6.5, -4.6), (8.0, 5.0), (8.0, -5.0))]
crates = [bx(2.0, 1.4, 1.2, 10.5, 3.6, 0.6), bx(2.0, 1.4, 1.2, 10.5, -3.6, 0.6), bx(1.4, 1.4, 1.0, 12.6, 3.6, 0.5)]
rafts = [cyl((19.5 + k * 1.4, 4.0, 3.2), (19.5 + k * 1.4, 4.0, 3.9), 0.35) for k in range(3)] + [cyl((19.5 + k * 1.4, -4.0, 3.2), (19.5 + k * 1.4, -4.0, 3.9), 0.35) for k in range(3)]
rail = []
for s_ in (1, -1):     # stern rail: low posts and a rope rail, open across the pad's approach side
    for x_ in np.linspace(-7.6, 8, 9): rail.append(cyl((x_, s_ * (float(half_b(x_)) - 0.1), 0), (x_, s_ * (float(half_b(x_)) - 0.1), 1.0), 0.04))
    rail.append(cyl((-7.6, s_ * 5.5, 1.0), (8, s_ * 5.9, 1.0), 0.035))
# landing pad: 10 x 10, yellow border, white aiming circle and H
pad = [bx(10, 10, 0.02, 0, 0, 0.02)]
padl = [bx(10, 0.3, 0.022, 0, s_ * 4.85, 0.022) for s_ in (1, -1)] + [bx(0.3, 10, 0.022, s_ * 4.85, 0, 0.022) for s_ in (1, -1)]
ring = trimesh.creation.annulus(3.2, 3.6, 0.024, sections=64); ring.apply_translation([0, 0, 0.024])
hh = [bx(0.45, 2.6, 0.026, 0, s_ * 1.0, 0.026) for s_ in (1, -1)] + [bx(1.8, 0.45, 0.026, 0, 0, 0.026)]   # H, reads from the stern
hh = [m_.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [0, 0, 1])) or m_ for m_ in hh]
ship_vis = (vis('hull', exp('ship_hull', [hull]), NAVY) + vis('deck', deckp, tmat(make_deck_tex(), (1, 1, 1), 0.8)) + vis('bulw', exp('ship_bulw', bulwark(8.5, 50.5)), WHITE)
            + vis('sup', exp('ship_sup', sup + rafts), WHITE) + vis('glass', exp('ship_glass', glass), GLASS) + vis('fun', exp('ship_fun', funnel), WHITE)
            + vis('funtop', exp('ship_funtop', funtop + skiff[:1]), ORANGE) + vis('mast', exp('ship_mast', mast + radar + bits + rail), GREY)
            + vis('crates', exp('ship_crates', crates + skiff[1:]), mat((0.16, 0.42, 0.62), rough=0.6)) + vis('pad', exp('ship_pad', pad), PADC)
            + vis('padl', exp('ship_padl', padl), YELLOW) + vis('padw', exp('ship_padw', [ring] + hh), mat((0.96, 0.96, 0.96), rough=0.6)))
# boot-top stripe right at the waterline, so the hull meets the sea with a clean white line
bt = []
for s_ in (1, -1):
    xx = np.linspace(-8, 49.5, 40)
    for a, b in zip(xx[:-1], xx[1:]):
        ya, yb = float(half_b(a)) * 0.935 + 0.02, float(half_b(b)) * 0.935 + 0.02
        V = np.array([(a, s_ * ya, -4.45), (b, s_ * yb, -4.45), (b, s_ * yb, -4.05), (a, s_ * ya, -4.05)])
        bt.append(trimesh.Trimesh(V, [(0, 1, 2), (0, 2, 3)] if s_ > 0 else [(0, 2, 1), (0, 3, 2)], process=False))
ship_vis += vis('boot', exp('ship_boot', bt), mat((0.75, 0.12, 0.1), rough=0.5))

# wake in the ship frame: the ship turns right on a 500 m radius, so its past track curves to starboard (-y)
PR = 500.0
def arc_ribbon(L, w0, w1, z, x0=-7.5, n=60):
    V = []; F = []; UV = []
    for k, s_ in enumerate(np.linspace(0, L, n)):
        th = (s_) / PR; cx = x0 - PR * math.sin(th); cy = -PR * (1 - math.cos(th)); nx, ny = math.sin(th) * 0 - (-math.sin(th)) * 0, 0
        tdir = np.array([-math.cos(th), -math.sin(th)]); nrm = np.array([-tdir[1], tdir[0]])
        w = w0 + (w1 - w0) * (s_ / L) ** 0.6
        for sgn in (1, -1): V.append((cx + nrm[0] * w / 2 * sgn, cy + nrm[1] * w / 2 * sgn, z)); UV.append(((sgn + 1) / 2, s_ / 30.0))
    for k in range(n - 1):
        a = 2 * k; F += [(a, a + 2, a + 3), (a, a + 3, a + 1)]
    m = trimesh.Trimesh(np.array(V), np.array(F), process=False); m.visual = trimesh.visual.TextureVisuals(uv=np.array(UV)); return m
def kelvin(sign, L=220, z=SEA + 0.06):
    """one arm of the bow wave V (19.5 deg), as a thin foam strip."""
    a = math.radians(19.5); V = []; F = []; UV = []
    for k, s_ in enumerate(np.linspace(0, L, 30)):
        x = 49 - s_ * math.cos(a); y = sign * (1.0 + s_ * math.sin(a)); w = 1.0 + s_ * 0.05
        V += [(x, y, z), (x - w * math.sin(a) * 0.3, y + sign * w, z)]; UV += [(0, s_ / 20), (1, s_ / 20)]
    for k in range(29):
        q = 2 * k; F += [(q, q + 2, q + 3), (q, q + 3, q + 1)] if sign < 0 else [(q, q + 3, q + 2), (q, q + 1, q + 3)]
    m = trimesh.Trimesh(np.array(V), np.array(F), process=False); m.visual = trimesh.visual.TextureVisuals(uv=np.array(UV)); return m
foam = make_foam_tex()
wake_vis = (vis('w0', exp('wake_core', [arc_ribbon(170, 9, 26, SEA + 0.05)]), tmat(foam, (1, 1, 1), 0.6, 0.25), cast=False)
            + vis('w1', exp('wake_wide', [arc_ribbon(420, 16, 70, SEA + 0.03)]), tmat(foam, (1, 1, 1), 0.7, 0.72), cast=False)
            + vis('k', exp('wake_kelvin', [kelvin(1), kelvin(-1)]), tmat(foam, (1, 1, 1), 0.7, 0.55), cast=False))
bow = []
for s_ in (1, -1):
    xx = np.linspace(30, 50.5, 16)
    V = [];  F = []; UV = []
    for k, x in enumerate(xx):
        y = s_ * (float(half_b(x)) * 0.93 + 0.05); w = 0.4 + (50.5 - x) * 0.12
        V += [(x, y, SEA + 0.07), (x, y + s_ * w, SEA + 0.07)]; UV += [(0, x / 6), (1, x / 6)]
    for k in range(len(xx) - 1):
        q = 2 * k; F += [(q, q + 3, q + 2), (q, q + 1, q + 3)] if s_ > 0 else [(q, q + 2, q + 3), (q, q + 3, q + 1)]
    m = trimesh.Trimesh(np.array(V), np.array(F), process=False); m.visual = trimesh.visual.TextureVisuals(uv=np.array(UV)); bow.append(m)
wake_vis += vis('bow', exp('wake_bow', bow), tmat(foam, (1, 1, 1), 0.6, 0.15), cast=False)
scene = ''
# two other boats far off, for scale and depth
for k, (x_, y_, yw) in enumerate(((-420.0, 760.0, 0.4), (980.0, 860.0, 2.6), (1250.0, -260.0, 1.2))):
    m1 = hull.copy(); m1.apply_scale(0.7); m2 = trimesh.util.concatenate([bx(16, 9, 3.0, 22, 0, 1.5), bx(9, 11, 3.0, 24.5, 0, 4.5)]); m2.apply_scale(0.7)
    scene += static(f'boat{k}', vis('h', exp(f'boat{k}_h', [m1]), mat([(0.55, 0.12, 0.1), (0.1, 0.25, 0.2), (0.15, 0.15, 0.17)][k], rough=0.5)) + vis('s', exp(f'boat{k}_s', [m2]), WHITE),
                    f'{x_} {y_} {SEA + 4.6 * 0.7} 0 0 {yw}')
sh.scene = scene
sh.ground_xml = S.ground(make_ocean_tex(), 6000, (0.93, 0.98, 1.0), name='sea', z=SEA, uv=24.0).replace('<roughness>0.95</roughness>', '<roughness>0.25</roughness>')
look.STYLES['ocean'] = dict(look.STYLES['day']); look.STYLES['ocean'].update(sun_e=30, sun_a=200, haze_d=900, haze_col=(196, 214, 232), hor=(212, 226, 240), cloud=0.5,
                                                                              light=((1.0, 0.95, 0.86), 1.35))
models = [moving('ship', ship_vis), moving('wake', wake_vis)] + QP.models('qp')

# ---------------- poses ----------------
ts_all = sh.all_ts()
Pp = plane_pos(ts_all); Rp = RD.rot(ts_all)
lift = np.c_[[RD.servo(ts_all, k) for k in (5, 6, 7, 8)]].T
lift_on = (lift.max(1) > 1080) & np.r_[[bool(RD.armed(t_)) for t_ in ts_all]] | (lift.max(1) > 1200)
cruise_on = RD.servo(ts_all, 3) > 1080
ents = QP.entries('qp', Pp, Rp, lift_on, cruise_on)
sq = RD.ship_rot(ts_all).as_quat(); SQ = np.c_[sq[:, 3], sq[:, :3]]
ents['ship'] = (ship_p3(ts_all), SQ); ents['wake'] = (ship_p3(ts_all), SQ)
sh.render(models, ents)
sh.render_mask(QP.models('qp'), {k: v for k, v in ents.items() if k.startswith('qp')})
st0 = sh.starts(); shot_t = [s / 30 for s in st0] + [sh.n / 30]
def draw(i, sh):
    k, s, j, ts = sh.frame_info(i); t = i / 30
    img = sh.base(i, ground_z=SEA)
    look.vignette(img, 0.25); return look.grain(img, t, 3.0)
if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'check':
        kit.contact(sh, draw, [int(x) for x in sys.argv[2:]] or None); sys.exit()
