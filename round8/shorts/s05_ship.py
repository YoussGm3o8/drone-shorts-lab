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
import render as R, kit, look, scenery as S, music as Mu, comp as C, sim, qplane, shipdata as D, seapaint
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
H0a, H0b = T_P1 - 1.0, T_P2 + 2.5
def c0(ts):
    """chase in over the wake: behind and above the plane, in the ship's frame, the stern and pad ahead of it."""
    loc = kit.smooth(RD.in_ship(ts), 9); loc[:, 2] = np.maximum(loc[:, 2], 0) + QP.GEAR
    cam = loc + np.array([-11.0, -3.2, 3.4]); tgt = loc * 0.7 + np.array([6.0, 0.0, 1.0]) * 0.3
    return to_world(ts, kit.smooth(cam, 15)), to_world(ts, kit.smooth(tgt, 15))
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
    tg = to_world(ts, np.array([8.0, 0, 3.0]))
    return to_world(ts, cam), kit.smooth(tg, 25)
sh.add(Shot(seg(T_TO + 14.0, T_TRD + 10.0, 14), c2))
# 3 the job and the trip home, high and wide: the plane leaves, the ship keeps going (10 beats)
T3a, T3b = T_TRD + 10.0, T_RTL + 32.0
def c3(ts):
    """chase off the left wing, the ship small on the sea below."""
    n = len(ts); p = PP(ts, 3); v = kit.smooth(RD.vel(ts), 61); v[:, 2] = 0; u = v / (np.linalg.norm(v, axis=1, keepdims=True) + 1e-6)
    u = kit.smooth(u, 31); u /= np.linalg.norm(u, axis=1, keepdims=True) + 1e-9
    side = np.c_[-u[:, 1], u[:, 0], np.zeros(n)]
    return p - u * 8 + side * 4.5 + np.array([0, 0, 2.2]), p + u * 3 - np.array([0, 0, 1.2])
sh.add(Shot(seg(T3a, T3b, 10), c3))
# 4 panel B background: high above the ship, the holdoff loops behind it (14 beats)
T4a, T4b = T3b, T_MID
def c4(ts):
    """high behind the holdoff loops, looking up the track at the ship: the plane circles at the holdoff point."""
    n = len(ts); cam = ep((-470.0, -150.0, 290.0), (-450.0, -140.0, 275.0), n)
    return to_world(ts, cam), to_world(ts, np.array([-110.0, -50.0, 0.0]))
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
    cam = p - u * 7 + np.array([0, 0, 2.4]) + np.c_[-u[:, 1], u[:, 0], np.zeros(n)] * 2.2
    tgt = p * 0.93 + to_world(ts, np.array([0.0, 0, 0])) * 0.07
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
    cam = np.c_[2 + 13 * np.cos(a), 13 * np.sin(a), 3.2 + 3.5 * s]
    return to_world(ts, cam), to_world(ts, np.array([-0.5, 0, 0.6]))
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
    m = trimesh.Trimesh(V, np.array(F), process=True)
    # transom: its own vertices (flat shaded, not smoothed into the sides) and wound to face aft (it was wound inward, so it was culled: see-through stern)
    # the fan also needs its closing triangle across the deck line (missing before: a see-through triangle at the top of the stern),
    # and it is two-sided (an inner copy 2 cm forward, wound the other way) so no camera angle can cull it
    s0 = np.array(secs[0]); cV = np.r_[s0, [s0.mean(0)]]; c0 = len(s0)
    fan = [(c0, j, (j + 1) % c0) for j in range(c0)]
    cap = trimesh.Trimesh(cV, np.array(fan), process=False)
    cap_in = trimesh.Trimesh(cV + [0.02, 0, 0], np.array([(a, c, b) for a, b, c in fan]), process=False)
    return trimesh.util.concatenate([m, cap, cap_in])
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

# The sea and the wakes are painted per pixel (lib/seapaint.py): the sea plane renders as pure magenta and is keyed.
# Wake foam lives in the water: for each sea point, how far behind the ship it is along the ship's real circular track
# (circle fitted to the logged SIM_SHIP positions) and how far off the track.
_sp = RD.ship_pos(np.linspace(RD.t0 if hasattr(RD, 't0') else T_BEACON, T_DONE, 400))
_A = np.c_[2 * _sp, np.ones(len(_sp))]; _c = np.linalg.lstsq(_A, (_sp ** 2).sum(1), rcond=None)[0]
CC = _c[:2]; PR = float(np.sqrt(_c[2] + CC @ CC))
print('ship circle centre', CC.round(1), 'radius', round(PR, 1))
_dirsign = np.sign(np.cross(np.r_[_sp[10] - CC, 0], np.r_[_sp[60] - CC, 0])[2])   # +1 ccw, -1 cw
_p0 = RD.ship_pos(np.array([T_TO]))[0]; PH_REF = math.atan2(_p0[1] - CC[1], _p0[0] - CC[0])
NZ1, NZ2, NZ3 = look.noise(43, 2.0), look.noise(44, 1.8), look.noise(45, 1.6)
def wake_foam(t):
    sp = RD.ship_pos(np.array([t]))[0]; ph_s = math.atan2(sp[1] - CC[1], sp[0] - CC[0])
    yw = float(RD.ship_yaw(np.array([t]))[0]); cy, sy = math.cos(yw), math.sin(yw)
    def f(P):
        rel = P[:, :2] - CC; r = np.hypot(rel[:, 0], rel[:, 1]); ph = np.arctan2(rel[:, 1], rel[:, 0])
        sb = (((ph_s - ph) * _dirsign + math.pi) % (2 * math.pi) - math.pi) * PR      # metres behind the ship's origin (the pad)
        lat = (r - PR) * (-_dirsign)                                                   # + is to port
        out = np.zeros(len(P)); near = (sb > -60) & (sb < 900) & (np.abs(lat) < 400)
        if not near.any(): return out, np.zeros(len(P))
        s_ = sb[near]; l_ = lat[near]
        sst = s_ - 8.0; sbw = s_ + 50.0; ps = np.maximum(sst, 0); pb = np.maximum(sbw, 0)   # behind the stern / behind the bow
        # turbulent wake: a flat-topped band about the beam wide, spreading slowly, streaky along the track (noise stretched along it)
        ax = (((ph[near] - PH_REF) * _dirsign + math.pi) % (2 * math.pi) - math.pi) * PR   # along-track metres fixed in the water: foam stays put as the ship moves on
        # lace, not parallel lines: only mildly stretched along the track
        n1 = look.sample(NZ1, ax / 20.0, l_ / 8.0); n2 = look.sample(NZ2, ax / 6.0, l_ / 3.0); n3 = look.sample(NZ3, ax / 1.8 + t * 0.02, l_ / 1.1)
        tex = 0.5 * n1 + 0.35 * n2 + 0.25 * n3
        w = (6.8 + 0.04 * ps) * (1 + 0.16 * n1 + 0.08 * n2)            # starts a full beam wide (it is fed by the two hull-side strips), ragged edges
        band = np.exp(-(np.abs(l_) / w) ** 3) * np.clip(sst / 3.0 + 1, 0, 1)
        dense = np.exp(-ps / 35.0)                                    # right behind the stern it's nearly solid foam
        thr = 0.15 + 0.9 * (1 - dense) + 0.004 * ps                   # further back only the streaks stay white
        core = band * np.clip((tex - thr + 1.0 * dense) * 1.6, 0, 0.92) * np.exp(-ps / 420)
        aer = band * np.exp(-ps / 150) * np.clip(0.42 + 0.18 * n1 + 0.1 * n2, 0, 0.7)                         # green-white churned water under it, outlasting the foam
        # Kelvin arms: thin, broken foam lines at 19.5 deg off each bow shoulder, fading with distance
        off = np.abs(l_) - pb * 0.354; wk = 0.6 + 0.012 * pb
        brk = np.clip((look.sample(NZ1, sbw / 40.0, off / 6.0 + np.sign(l_) * 0.37) + 0.3) * 0.9, 0, 1) * np.clip(0.6 + 0.4 * n3, 0, 1)
        kel = np.exp(-(off / wk) ** 2) * np.exp(-pb / 150) * (sbw > 4) * brk * 0.4
        aer = np.maximum(aer, np.exp(-(off / (2.5 * wk)) ** 2) * np.exp(-pb / 200) * (sbw > 4) * 0.15)
        # bow wave pushed out along the hull sides, strongest at the bow
        # foam strip hugging both hull sides the whole length: thrown up at the bow, carried aft along the hull, and fed into the stern wake,
        # so the white runs unbroken from bow to wake
        # in the ship's own frame (the hull is straight; the circle the wake follows bends away from it by up to 2.5 m at the bow)
        dx = P[near, 0] - sp[0]; dy = P[near, 1] - sp[1]
        xs = dx * cy + dy * sy; lb = -dx * sy + dy * cy
        hb = np.clip(np.interp(xs, [-8, 28, 40, 50.5], [6.0, 6.0, 5.0, 0.4]), 0, None)
        sw = 0.9 + 0.035 * np.clip(50 - xs, 0, 70)                                  # widens as it runs aft
        sd = np.exp(-(np.clip(np.abs(lb) - hb, 0, None) / sw) ** 2) * np.clip((51 - xs) / 1.5, 0, 1) * np.clip((xs + 22) / 14, 0, 1)
        sd = sd * (0.6 + 0.4 * np.clip((xs - 25) / 25, 0, 1))
        side = sd * np.clip(0.55 + 0.5 * n3 + 0.25 * n2, 0, 0.92)
        out[near] = np.clip(np.maximum(core, np.maximum(kel, side)), 0, 0.92)
        aout = np.zeros(len(P)); aout[near] = np.clip(np.maximum(aer, sd * 0.55), 0, 0.85)
        return out, aout
    return f
SEAP = seapaint.Sea('ocean', body=(4, 26, 52), crest=(10, 52, 86), whitecaps=0.0, haze_d=2600, aer_col=(52, 128, 132))
scene = ''
# two other boats far off, for scale and depth
for k, (x_, y_, yw) in enumerate(((-420.0, 760.0, 0.4), (980.0, 860.0, 2.6), (1250.0, -260.0, 1.2))):
    m1 = hull.copy(); m1.apply_scale(0.7); m2 = trimesh.util.concatenate([bx(16, 9, 3.0, 22, 0, 1.5), bx(9, 11, 3.0, 24.5, 0, 4.5)]); m2.apply_scale(0.7)
    scene += static(f'boat{k}', vis('h', exp(f'boat{k}_h', [m1]), mat([(0.55, 0.12, 0.1), (0.1, 0.25, 0.2), (0.15, 0.15, 0.17)][k], rough=0.5)) + vis('s', exp(f'boat{k}_s', [m2]), WHITE),
                    f'{x_} {y_} {SEA + 4.6 * 0.7} 0 0 {yw}')
sh.scene = scene
sh.ground_xml = (f'<model name="sea"><static>true</static><pose>0 0 {SEA} 0 0 0</pose><link name="l"><visual name="v"><cast_shadows>false</cast_shadows>'
                 f'<geometry><plane><normal>0 0 1</normal><size>8000 8000</size></plane></geometry><material><ambient>0 0 0 1</ambient><diffuse>0 0 0 1</diffuse>'
                 f'<specular>0 0 0 1</specular><emissive>1 0 1 1</emissive></material></visual></link></model>')
look.STYLES['ocean'] = dict(look.STYLES['day']); look.STYLES['ocean'].update(sun_e=30, sun_a=200, haze_d=900, haze_col=(196, 214, 232), hor=(212, 226, 240), cloud=0.5,
                                                                              light=((1.0, 0.95, 0.86), 1.35))
models = [moving('ship', ship_vis)] + QP.models('qp')

# ---------------- poses ----------------
ts_all = sh.all_ts()
Pp = plane_pos(ts_all); Rp = RD.rot(ts_all)
lift = np.c_[[RD.servo(ts_all, k) for k in (5, 6, 7, 8)]].T
lift_on = (lift.max(1) > 1080) & np.r_[[bool(RD.armed(t_)) for t_ in ts_all]] | (lift.max(1) > 1200)
cruise_on = RD.servo(ts_all, 3) > 1080
ents = QP.entries('qp', Pp, Rp, lift_on, cruise_on)
sq = RD.ship_rot(ts_all).as_quat(); SQ = np.c_[sq[:, 3], sq[:, :3]]
ents['ship'] = (ship_p3(ts_all), SQ)
sh.render(models, ents)
sh.render_mask(QP.models('qp'), {k: v for k, v in ents.items() if k.startswith('qp')})
st0 = sh.starts(); shot_t = [s / 30 for s in st0] + [sh.n / 30]
import shippanels as SP
DECEL = 2.0                                   # Q_TRANS_DECEL default; the applet's stop = closing^2 / (2*decel), hd = 2*stop here
CLOSING = math.sqrt(HD * DECEL)               # closing speed the applet must have used to get hd
_sv = RD.sv
def ship_vel(ts): ts = np.atleast_1d(ts); return np.c_[np.interp(ts, RD.st, _sv[:, 0]), np.interp(ts, RD.st, _sv[:, 1])]
def rel_speed(ts):
    ts = np.atleast_1d(ts); return np.linalg.norm(RD.vel(ts)[:, :2] - ship_vel(ts), axis=1)
OFF = float(np.linalg.norm(RD.in_ship(np.array([T_DONE]))[0, :2]))
print('landed offset', round(OFF, 2), 'closing', round(CLOSING, 1))
HIST_T = np.arange(T_APP - 2.0, T_DONE + 0.01, 0.25); HIST_R = rel_speed(HIST_T)
ALT_T = np.arange(T_RTL, T_LOW + 30, 0.5); ALT_Z = RD.pos(ALT_T)[:, 2]

def at(kk, sim_t):
    """screen time of a sim time inside shot kk."""
    tt = shot_t[kk]
    for a_, b_, sp in sh.shots[kk].segs:
        if sim_t <= b_: return tt + max(0.0, sim_t - a_) / sp
        tt += (b_ - a_) / sp
    return tt
WH = (255, 255, 255); ORA = (255, 150, 40); SEAC = (90, 200, 255); GRN = (120, 236, 150); GRY = (190, 196, 206); YEL = (255, 210, 70)

def caption(img, text, t, t0, t1, y=1160, size=74, hl=None):
    if window(t, t0, t1, 0.12) <= 0: return
    C.caption(img, text, y=y, size=size, t=t - t0, hl=hl)

def tag(v, u, text, col, a, up=150):
    w = v.text_w(text, 34) + 44; x = u[0] - w / 2; y = u[1] - up
    v.rrect(x, y, w, 58, 29, (8, 14, 24), 0.8 * a, stroke=col, sw=3)
    v.text(text, x + 22, y + 10, 34, col, a, 'ExtraBold')
    v.line([(u[0], y + 58), (u[0], u[1] - 30)], col, w=3, a=0.8 * a)

def P3(i, world):
    """screen points and in-front flags."""
    world = np.atleast_2d(world); uv, ok, _ = sh.proj(i, world); return sh.pz(i, world), np.asarray(ok, bool)

def line3(v, i, world, col, w, a, dash=False):
    u, ok = P3(i, world); run = []
    for p, o in list(zip(u, ok)) + [(None, False)]:
        if o and p is not None and abs(p[0]) < 5000 and abs(p[1]) < 5000: run.append(tuple(p[:2])); continue
        if len(run) > 1: (SP.dashed(v, run, col, w, a) if dash else v.line(run, col, w, a))
        run = []

def ship_pts(ts, local):
    local = np.asarray(local, float); return to_world(np.full(len(local), ts), local)

def draw(i, sh):
    k, s, j, ts = sh.frame_info(i); t = i / 30; tl = t - shot_t[k]; L = shot_t[k + 1] - shot_t[k]
    wf = wake_foam(ts); img = sh.base(i, ground_z=SEA, ground_fn=lambda P, Dd, d, f: SEAP(P, Dd, d, f, ts, foam=wf))
    v = Vec(); pl = plane_pos(np.array([ts]))[0]
    if k == 1:
        a = fade_in(tl, 2.2, 0.3) * (1 - fade_in(tl, L - 0.4, 0.3))
        u, ok = P3(i, [pl + [0, 0, 0.6]])
        if ok[0]: tag(v, u[0], 'deck moving at 5.0 m/s', SEAC, a, up=200)
    if k == 2:
        a = fade_in(tl, 0.0, 0.3); SP.panel_beacon(v, tl, a)
        mu, ok = P3(i, ship_pts(ts, [[25.0, 0, 14.5]]))
        if ok[0]:
            for r in range(4):
                ph = (tl * 1.6 + r / 4) % 1.0
                v.circle(tuple(mu[0][:2]), 14 + 150 * ph, SEAC, a * (1 - ph) * 0.9, w=5)
            tag(v, mu[0], 'BEACON  ·  sysid 17', SEAC, a * fade_in(tl, 1.0, 0.3), up=230)
    if k == 3:
        a = fade_in(tl, 2.6, 0.3)
        d_home = float(np.linalg.norm(RD.ship_pos(np.array([ts]))[0] - RD.ship_pos(np.array([T_TO]))[0]))
        SP.pill(v, f'home has moved {d_home:,.0f} m', 540, 1500, YEL, a, size=46)
    if k == 4:
        a = fade_in(tl, 0.0, 0.3); SP.panel_holdoff(v, tl, a, HD, RAD, CLOSING, DECEL)
        a3 = fade_in(tl, 1.2, 0.5)
        ang = np.linspace(0, 2 * np.pi, 120); circ = np.c_[-HD + RAD * np.cos(ang), -RAD + RAD * np.sin(ang), np.full(120, 60.0)]
        line3(v, i, ship_pts(ts, circ), YEL, 6, a3 * 0.9, dash=True)
        tang = np.c_[np.linspace(-HD, 0, 60), np.zeros(60), np.full(60, 25.0)]
        line3(v, i, ship_pts(ts, tang), GRN, 6, a3 * fade_in(tl, 3.6, 0.4), dash=True)
        line3(v, i, ship_pts(ts, [[0, 0, 25.0], [0, 0, 1.0]]), GRN, 5, a3 * fade_in(tl, 3.6, 0.4), dash=True)
        hp, ok = P3(i, ship_pts(ts, [[-HD, -RAD, 60.0]]))
        if ok[0]: v.circle(tuple(hp[0][:2]), 12, YEL, a3, fill=True); v.text('holdoff point, R 80 m', hp[0][0] + 20, hp[0][1], 30, YEL, a3, 'Black', anchor='lm')
        mid, ok = P3(i, ship_pts(ts, [[-HD / 2, 0, 25.0]]))
        if ok[0]: SP.pill(v, f'{HD:.0f} m', mid[0][0], mid[0][1] - 40, GRN, a3 * fade_in(tl, 3.8, 0.4), size=34)
        past = np.arange(max(T_RTL, ts - 40), ts, 0.5)
        if len(past) > 2:
            loc = RD.in_ship(past); tr, okt = P3(i, ship_pts(ts, loc))
            pts = [tuple(p[:2]) for p, o in zip(tr, okt) if o]
            if len(pts) > 2: v.trail(pts, WH, 2, 8, 0.0, a3 * 0.8)
    if k == 5:
        a = fade_in(tl, 0.0, 0.3); m = ALT_T <= ts
        SP.panel_buttons(v, tl, a, float(RD.thr(ts)), ts, ALT_T[m], ALT_Z[m],
                         [(T_RTL + 0.0, 'HIGH', SP.ORA), (T_MID, 'MID', SP.YEL), (T_LOW, 'LOW', SP.GRN)])
    if k == 6:
        a = fade_in(tl, 0.2, 0.3)
        sa = a * window(ts, T_APP, T_APP + 6.0, 0.4)
        SP.pill(v, 'on the tangent: starting approach', 540, 300, SP.GRN, sa, size=40)
        loc = RD.in_ship(np.array([ts]))[0]; dist = float(np.hypot(loc[0], loc[1])); cl = float(rel_speed(ts)[0])
        ra = a * fade_in(ts, T_APP - 0.5, 0.4)
        v.rrect(60, 1430, 960, 190, 30, SP.BG, 0.82 * ra)
        SP.readout(v, 110, 1460, 'distance to the pad', f'{dist:5.0f} m', WH, ra)
        SP.readout(v, 580, 1460, 'closing on the ship', f'{cl:4.1f} m/s', SP.YEL, ra)
    if k == 7:
        a = fade_in(tl, 0.0, 0.3); vel = RD.vel(np.array([ts]))[0]
        gs = float(np.hypot(vel[0], vel[1])); shs = float(np.linalg.norm(ship_vel(ts)[0])); rel = float(rel_speed(ts)[0])
        hgt = max(0.0, float(RD.pos(np.array([ts]))[0, 2]))
        SP.panel_match(v, tl, a, gs, shs, rel, hgt, HIST_T, HIST_R, ts)
    img = v.over(img)
    if k == 0:
        caption(img, 'This drone lands on a moving ship', t, 0.15, 3.0, y=260, size=84, hl={'moving': YEL, 'ship': YEL})
        caption(img, 'No one flying it', t, 3.1, shot_t[1] - 0.05, y=260, size=84, hl={'No': YEL})
    if k == 1: caption(img, 'It takes off from the deck too', t, shot_t[1] + 0.3, shot_t[1] + 2.1, y=1400, size=70, hl={'deck': SEAC})
    if k == 3: caption(img, 'Job done. Time to fly home', t, shot_t[3] + 0.2, shot_t[3] + 2.5, y=1400, size=70, hl={'home': YEL})
    if k == 5: caption(img, 'Marine Drone Tech gave the pilot 3 buttons', t, shot_t[5] + 0.2, shot_t[6] - 0.05, y=250, size=62, hl={'3': YEL, 'buttons': YEL})
    if k == 8:
        caption(img, f'Landed {OFF:.1f} m from the beacon', t, shot_t[8] + 0.3, shot_t[8] + 30, y=300, size=78, hl={f'{OFF:.1f}': GRN, 'm': GRN})
        a = fade_in(tl, 1.4, 0.35); v2 = Vec()
        kit.credit_card(v2, [('Autonomous VTOL Ship Landing', 46, WH), ('Marine Drone Tech: Phuc Nguyen, Youngjong Park', 32, (220, 228, 238)),
                             ('ArduPilot DevCon 2026 talk + MDT blog', 26, (220, 228, 238)),
                             ("ArduPilot's plane_ship_landing.lua, run as is in ArduPlane SITL", 25, (170, 180, 195)),
                             ('Airframe: ArduMorph quadplane', 25, (170, 180, 195))], y=1230, a=a, title='CREDIT', col=YEL)
        img = v2.over(img)
    look.vignette(img, 0.25)
    return look.grain(img, t, 3.0)

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'check':
        kit.contact(sh, draw, [int(x) for x in sys.argv[2:]] or None); sys.exit()
    if os.environ.get('AUDIO_ONLY') != '1': sh.compose(draw, workers=int(os.environ.get('WORKERS', 4)))

    # ---------------- audio: sea shanty, D minor, 104 bpm ----------------
    dur = sh.n / 30
    s = Mu.Song(BPM, 'D', True)
    prog = [0, 0, 6, 0, 0, 2, 6, 0]          # Dm Dm C Dm | Dm F C Dm
    acc = s.part('accordion', 21, vol=80, pan=48, rev=40); fid = s.part('fiddle', 40, vol=96, pan=74, rev=50)
    whis = s.part('whistle', 78, vol=74, pan=60, rev=60); bass = s.part('bass', 32, vol=104, rev=15)
    dr = s.drums(Mu.KIT_ROOM, vol=110, rev=30)
    b = [int(round(x / BEAT)) for x in shot_t]
    B = [x // 4 for x in b]; bars = B[-1] + 1
    STOMP = {Mu.KICK: 'x.......x.......', Mu.CLAP: '....x.......x...', Mu.TAMB: '..x...x...x...x.'}
    HALF = {Mu.KICK: 'x.......x.......', Mu.TAMB: '....x.......x...'}
    TUNE = [(0, 1, 0), (1, .5, 2), (1.5, .5, 4), (2, 1, 4), (3, .5, 3), (3.5, .5, 2),
            (4, 1.5, 1), (5.5, .5, 0), (6, 1, 1), (7, 1, 2),
            (8, 1, 6), (9, .5, 4), (9.5, .5, 6), (10, 1, 7), (11, 1, 6),
            (12, 1.5, 4), (13.5, .5, 3), (14, 2, 4),
            (16, 1, 7), (17, .5, 6), (17.5, .5, 4), (18, 1, 4), (19, .5, 2), (19.5, .5, 4),
            (20, 1, 2), (21, .5, 4), (21.5, .5, 6), (22, 2, 4),
            (24, 1, 6), (25, .5, 4), (25.5, .5, 3), (26, 1, 2), (27, 1, 1),
            (28, 3, 0)]
    def tune(part, beat0, beat1, octave=1, vel=92, start=0):
        """the shanty tune from bar start/4 of its 8 bars, looped, cut at beat1."""
        seq = [(o - start, d_, g_) for o, d_, g_ in TUNE if o >= start]; off = 0.0
        while beat0 + off < beat1:
            for o, d_, g_ in seq:
                if beat0 + off + o < beat1: part.n(beat0 + off + o, d_ * 0.95, s.deg(g_, octave), vel)
            off += 32 - (start if off == 0 else 0); seq = TUNE if off else seq
    def oompah(b0, b1, vel=74):
        for bb in range(b0, b1):
            ch = s.voice(prog[bb % 8], center=64)
            for st_ in (1, 3): acc.chord(bb * 4 + st_, 0.8, ch, vel=vel)
    def basso(b0, b1, vel=98):
        for bb in range(b0, b1):
            d_ = prog[bb % 8]; bass.n(bb * 4, 0.9, s.deg(d_, -2), vel); bass.n(bb * 4 + 2, 0.9, s.deg(d_ + 4, -2), vel - 8)
    def held(b0, b1, vel=60):
        for bb in range(b0, b1): acc.chord(bb * 4, 3.9, s.voice(prog[bb % 8], center=62), vel=vel); bass.n(bb * 4, 3.8, s.deg(prog[bb % 8], -2), vel + 20)
    # 0 hook: the whole band
    dr.pattern(range(B[0], B[1]), 16, STOMP, vel=108, humanize=3); oompah(B[0], B[1]); basso(B[0], B[1]); tune(fid, b[0], b[1])
    # 1 takeoff: band without the fiddle
    dr.pattern(range(B[1], B[2]), 16, HALF, vel=96); oompah(B[1], B[2], 70); basso(B[1], B[2], 92)
    # 2 panel A: accordion holds, tambourine
    held(B[2], B[3], 56); dr.pattern(range(B[2], B[3]), 16, {Mu.TAMB: '....x.......x...'}, vel=70); s.cue(b[3], 'riser', beats=4, amp=0.12)
    # 3 chase: stomp, fiddle tune
    dr.pattern(range(B[3], B[4]), 16, STOMP, vel=108, humanize=3); oompah(B[3], B[4]); basso(B[3], B[4]); tune(fid, b[3], b[4], vel=96)
    # 4 panel B: break, held chords, whistle alone high
    held(B[4], B[5], 54); tune(whis, b[4], b[5], octave=2, vel=62, start=16)
    # 5 panel C: stomp back, half time
    dr.pattern(range(B[5], B[6]), 16, HALF, vel=100); oompah(B[5], B[6], 72); basso(B[5], B[6], 94); s.cue(b[6], 'riser', beats=4, amp=0.14)
    # 6 approach: everything, fiddle and whistle
    dr.pattern(range(B[6], B[7]), 16, STOMP, vel=112, humanize=3); oompah(B[6], B[7], 78); basso(B[6], B[7]); tune(fid, b[6], b[7], vel=98); tune(whis, b[6], b[7], octave=2, vel=58)
    # 7 panel D: just claps and the accordion holding its breath
    held(B[7], B[8], 58); dr.pattern(range(B[7], B[8]), 16, {Mu.CLAP: '....x.......x...'}, vel=86); s.cue(b[8], 'riser', beats=4, amp=0.16)
    # 8 hero: full band, fiddle and whistle in octaves
    dr.pattern(range(B[8], bars), 16, STOMP, vel=114, humanize=3); dr.pattern([B[8]], 16, {Mu.CRASH: 'x...............'}, vel=96)
    oompah(B[8], bars, 80); basso(B[8], bars, 100); tune(fid, b[8], bars * 4, vel=100); tune(whis, b[8], bars * 4, octave=2, vel=66)
    mus = s.render(dur)

    # sound: lift motors when they spin and the camera is close, one thud at touchdown, a click on each button press
    SR = C.SR; tl_ = np.arange(int(dur * SR)) / SR
    fr_t = np.arange(sh.n) / 30; lv = (lift.max(1) - 1000) / 1000.0; lv = np.where(lift_on, lv, 0)
    cv = np.clip((RD.servo(ts_all, 3) - 1000) / 1000.0, 0, 1)
    def rpm(tt): return 0.35 + 0.65 * np.interp(tt, fr_t, lv)
    mot = C.motor_audio(dur, rpm, seed=3) * 0.32
    near = np.zeros(sh.n)
    for kk_, gv in ((0, 0.8), (1, 0.9), (6, 0.5), (7, 0.7), (8, 0.6)): near[st0[kk_]:st0[kk_ + 1]] = gv
    g = np.interp(tl_, fr_t, near * np.clip(lv * 2.5, 0, 1)); g = np.convolve(g, np.ones(2400) / 2400, 'same'); mot *= g
    prop = C.motor_audio(dur, lambda tt: 0.25 + 0.4 * np.interp(tt, fr_t, cv), seed=7) * 0.22
    gp = np.interp(tl_, fr_t, np.where((np.arange(sh.n) >= st0[3]) & (np.arange(sh.n) < st0[4]), cv, 0)); prop *= np.convolve(gp, np.ones(4800) / 4800, 'same')
    t_td = at(8, T_TD); fx = C.thud(dur, [t_td], amp=0.32, seed=5)
    fx += C.blip(dur, [at(5, T_LOW)], f=1320, amp=0.12)
    mix = mus * 0.95 + np.c_[mot + prop, mot + prop] + np.c_[fx, fx]
    out = sim.W / 'out'; out.mkdir(exist_ok=True)
    sh.finish(mix, out / f'{NAME}.mp4'); print('done', out / f'{NAME}.mp4')
