"""Round 9, short 10: the same rover, the same hedge maze, two of ArduPilot's path planners (Randy Mackay, 2019).
Real runs: ArduRover 4.7.3 SITL 'rover' (flights/fly_maze.py). The maze is a polygon fence (flights/maze.py).
Dijkstra (OA_TYPE 2) plans the whole route around the fence corners first; BendyRuler (OA_TYPE 1) looks 8 m ahead.
The two runs were flown separately; here they start together. Planned nodes come from the OADJ log, BendyRuler's
chosen heading from OABR. Toy-world look: three.js in headless Chromium (round9/wii). Gazebo cut: r9_10_maze_gz.py."""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'lib9')); sys.path.insert(0, os.path.join(HERE, '..', 'flights'))
import r9, numpy as np, trimesh, kit, look, music as Mu, comp as C
import s9, vehicles as V, toys, wii, wiiui as U
from rig import Rig
from pymavlink import mavutil
from maze import WALLS, OUTER, GOAL
from s9 import W, H, Shot, Vec, fade_in
from scipy.spatial.transform import Rotation as Rot

NAME = 'r9_10_maze'
DJ = s9.Run('maze_dijkstra'); BR = s9.Run('maze_bendy')
A_DJ = DJ.t('Throttle armed'); A_BR = BR.t('Throttle armed'); F_DJ = DJ.t('Mission Complete') - A_DJ; F_BR = BR.t('Mission Complete') - A_BR
print('finish', F_DJ, F_BR)
BPM = 140; BEAT = 60 / BPM
lat0, lon0 = -35.363261, 149.165230; ml = 1 / 111320.0; me = ml / math.cos(math.radians(lat0))
def rd(ts): return DJ.pos(np.asarray(ts) + A_DJ)             # rel time since arming -> ENU
def rb(ts): return BR.pos(np.asarray(ts) + A_BR)
def ld(ts): p = rd(ts).copy(); p[:, 2] = 0.0; return p
def lb(ts): p = rb(ts).copy(); p[:, 2] = 0.0; return p

def log_rows(tag, ty):
    m = mavutil.mavlink_connection(str(r9.RUNS / tag / 'flight.BIN')); out = []
    while True:
        x = m.recv_match(type=ty)
        if x is None: return out
        out.append(x.to_dict())
nodes = [(0.0, 0.0)]
for r in log_rows('maze_dijkstra', 'OADJ'):
    p = (round((r['OALng'] - lon0) / me, 2), round((r['OALat'] - lat0) / ml, 2))
    if r['State'] == 2 and p != nodes[-1]: nodes.append(p)
nodes.append((GOAL[1], GOAL[0])); NODES = np.array(nodes)
OB = log_rows('maze_bendy', 'OABR'); OB_T = np.array([r['TimeUS'] / 1e6 - A_BR for r in OB]); OB_YAW = np.array([r['DYaw'] for r in OB], float)
OB_MAR = np.array([r['Mar'] for r in OB])
print('nodes', NODES.round(1).tolist())
STUCK0, STUCK1 = 84.0, 360.0                                   # BendyRuler pinned at the east end of the 4th corridor (from the log)

def clock(s): return f'{int(s // 60)}:{int(s % 60):02d}'
look.STYLES['maze9'] = dict(look.STYLES['day']); look.STYLES['maze9'].update(sun_e=30, sun_a=235)
sh = wii.WiiShort(NAME, 'maze9', hfov=0.82)
def hdg(pf, ts, sm=31):
    p = kit.smooth(pf(np.asarray(ts)), 9); v = np.gradient(p, axis=0); v[:, 2] = 0
    sp = np.linalg.norm(v, axis=1); u = v / (sp[:, None] + 1e-9)
    good = sp > 1e-3
    if good.any(): u[~good] = u[good][np.clip(np.searchsorted(np.where(good)[0], np.where(~good)[0]), 0, good.sum() - 1)]
    else: u[:] = [0, 1, 0]
    u = kit.smooth(u, sm); return u / (np.linalg.norm(u, axis=1, keepdims=True) + 1e-9)
def chase(pf, back, up, side=0.0, ahead=0.6, sm=21):
    def f(ts):
        p = kit.smooth(pf(ts), sm); u = hdg(pf, ts, 41); s = np.c_[-u[:, 1], u[:, 0], np.zeros(len(ts))]
        return kit.smooth(p - u * back + s * side + [0, 0, up], sm), kit.smooth(p + u * ahead + [0, 0, 0.05], sm)
    return f
MC = np.array([25.0, 25.0, 0.0])
TOP = MC + np.array([0.0, -30.0, 60.0])
both = lambda ts: (ld(ts) + lb(ts)) / 2
def c0(ts):
    d = kit.smooth(ld(ts), 31); b = kit.smooth(both(ts), 31); s_ = np.linspace(0, 1, len(ts))
    cam = d + np.c_[3.6 - 1.4 * s_, -1.3 + 0 * s_, 0.45 + 0.5 * s_]
    return kit.smooth(cam, 21), b * 0.6 + d * 0.4 + [0, 0, 0.1]
sh.add(Shot(s9.seg(7.0, 12.0, 8, BEAT), c0))   # 0 hook: both race at a low camera
sh.add(Shot(s9.seg(0.0, 20.0, 16, BEAT), chase(ld, 2.3, 1.0, side=0.9)))                                                          # 1 Dijkstra plans
sh.add(Shot(s9.seg(0.0, 22.0, 16, BEAT), chase(lb, 2.3, 1.05, side=-0.9)))                                                         # 2 BendyRuler looks 8 m
sh.add(Shot(s9.seg(20.0, 112.0, 28, BEAT), s9.fixed(TOP, lambda ts: np.tile(MC + [0, 3, 0], (len(ts), 1)), sm=3)))                  # 3 the race, from above
def c4(ts):
    n = len(ts); s = np.linspace(0, 1, n); pm = lb(np.linspace(112.0, 352.0, 400)).mean(0)
    p = kit.smooth(lb(ts), 11)
    return kit.smooth(p + np.c_[-2.2 + 0 * s, -8.0 + 0 * s, 7.2 - 0.6 * s], 15), p + [0, 1.0, 0.0]
sh.add(Shot(s9.seg(112.0, 352.0, 20, BEAT), c4))                                                                                   # 4 stuck at the hedge
sh.add(Shot(s9.seg(352.0, 412.0, 16, BEAT), s9.fixed(TOP + [0, 8, -10], lambda ts: np.tile(MC + [0, 8, 0], (len(ts), 1)), sm=3)))   # 5 the way out
GP = np.array([GOAL[1], GOAL[0], 0.0])
sh.add(Shot(s9.seg(412.0, 420.0, 22, BEAT), s9.orbit(lambda ts: np.tile(GP, (len(ts), 1)), 4.0, 1.6, 200, 280, tz=0.25)))           # 6 both at the goal
TL = s9.Timeline(sh); print('starts', [round(x, 2) for x in TL.st], 'secs', round(sh.n / 30, 1))
SPD = [s.segs[0][2] for s in sh.shots]

# ---------------- world: puffy clipped hedges on a lawn ----------------
HEDGE_H = 2.0
def hedges(polys, seed):
    rng = np.random.default_rng(seed); out = []
    for P in polys:
        P = np.array(P, float); n0, e0 = P.min(0); n1, e1 = P.max(0)
        b = trimesh.creation.box([e1 - e0, n1 - n0, HEDGE_H]); b.apply_translation([(e0 + e1) / 2, (n0 + n1) / 2, HEDGE_H / 2])
        b = b.subdivide_to_size(0.3); v = b.vertices.copy()
        # round the top edges, then soft lumps: clipped box hedge, toy-sized bumps
        c = np.array([(e0 + e1) / 2, (n0 + n1) / 2]); hx = (e1 - e0) / 2; hy = (n1 - n0) / 2
        top = np.clip((v[:, 2] - (HEDGE_H - 0.35)) / 0.35, 0, 1)
        dx = np.abs(v[:, 0] - c[0]) - (hx - 0.3); dy = np.abs(v[:, 1] - c[1]) - (hy - 0.3)
        v[:, 2] -= 0.22 * top * (np.clip(dx / 0.3, 0, 1) ** 2 + np.clip(dy / 0.3, 0, 1) ** 2).clip(0, 1)
        b.vertices = v
        nz = 0.07 * np.sin(v[:, 0] * 1.3 + seed) * np.cos(v[:, 1] * 1.1) + 0.04 * np.sin(v[:, 0] * 3.1 + v[:, 1] * 2.7 + v[:, 2] * 2.0)
        b.vertices = v + b.vertex_normals * nz[:, None] * (v[:, 2] > 0.05)[:, None]
        out.append(b)
    return out
oe = 1.0
outer = [[(-6 - oe, -6 - oe), (-6, -6 - oe), (-6, 56 + oe), (-6 - oe, 56 + oe)], [(56, -6 - oe), (56 + oe, -6 - oe), (56 + oe, 56 + oe), (56, 56 + oe)],
         [(-6 - oe, -6 - oe), (56 + oe, -6 - oe), (56 + oe, -6), (-6 - oe, -6)], [(-6 - oe, 56), (56 + oe, 56), (56 + oe, 56 + oe), (-6 - oe, 56 + oe)]]
HG = Rig('maze_hedges', dict(leaf=V.M((0.10, 0.40, 0.14), 0.6, 0.0, 0.3), leaf2=V.M((0.08, 0.34, 0.12), 0.6, 0.0, 0.3),
                             flag=V.M((1.0, 0.85, 0.15), 0.3, 0.0, 0.8), pole=V.M((0.95, 0.95, 0.97), 0.3, 0.0, 0.6)))
import sdfmesh as SD
flag = SD.mesh(lambda p: SD.round_box(p, (GP[0] + 0.32, GP[1], 2.35), (0.30, 0.03, 0.2), 0.03), GP + [-0.1, -0.2, 2.0], GP + [0.8, 0.2, 2.7], 0.02)
pole = SD.mesh(lambda p: SD.capsule(p, GP + [0, 0, 0.0], GP + [0, 0, 2.6], 0.035), GP + [-0.1, -0.1, -0.1], GP + [0.1, 0.1, 2.7], 0.015)
HG.add('base', dict(leaf=hedges(WALLS, 1), leaf2=hedges(outer, 2), flag=[flag], pole=[pole])); HG.save()
rng = np.random.default_rng(10); TREES = []
for k in range(160):
    a = rng.uniform(0, 6.28); rr = rng.uniform(50, 320); TREES.append([round(25 + rr * math.cos(a), 1), round(25 + rr * math.sin(a), 1), round(rng.uniform(1.0, 1.6), 2), int(k % 3 == 0)])
CLOUDS = [[float(25 + rng.uniform(-2500, 2500)), float(25 + rng.uniform(-2500, 2500)), float(rng.uniform(380, 700)), float(rng.uniform(50, 110))] for _ in range(26)]
sh.world = wii.world('maze9', trees=TREES, clouds=CLOUDS)
sh.blobs = [dict(ent='rd__base', r=0.42, op=0.45, fade=8), dict(ent='rb__base', r=0.42, op=0.45, fade=8)]

RD = toys.rover_wii('rover_dj', col=(0.10, 0.66, 0.95), led=(0.3, 1.0, 1.0)); RB = toys.rover_wii('rover_br', col=(1.0, 0.50, 0.10), led=(1.0, 0.85, 0.3))
ts = sh.all_ts(); n = len(ts)
def wheel(pf, ts_):
    p = pf(ts_); d = np.r_[0, np.linalg.norm(np.diff(p[:, :2], axis=0), axis=1)]; return np.cumsum(d) / 0.085
PD = ld(ts); PB_ = lb(ts)
RotD = DJ.rot(ts + A_DJ); RotB = BR.rot(ts + A_BR)
SHOT = np.concatenate([np.full(len(s_.ts), k_) for k_, s_ in enumerate(sh.shots)])
HD = SHOT == 2; HB = SHOT == 1            # each chase shows one run on its own: the runs were separate and start on the same spot
ents = RD.entries('rd', PD, RotD, ang={f'w{k}': wheel(ld, ts) for k in range(4)}, hide={p_: HD for p_ in RD.parts})
ents.update(RB.entries('rb', PB_, RotB, ang={f'w{k}': wheel(lb, ts) for k in range(4)}, hide={p_: HB for p_ in RB.parts}))
ents['maze__base'] = (np.zeros((n, 3)), np.tile([1.0, 0, 0, 0], (n, 1)))
sh.render(RD.models('rd') + RB.models('rb') + HG.models('maze'), ents)

# ---------------- graphics ----------------
def ground_line(v, i, pts, col, w, a, z=0.06):
    P = np.c_[np.asarray(pts, float)[:, :2], np.full(len(pts), z)]
    s9.line3(v, sh, i, P, col, w, a)
def trail(v, i, pf, t1, col, a, t0=0.0, step=0.5):
    tt = np.arange(t0, max(t0 + step, t1), step); ground_line(v, i, pf(tt), col, 9, a)
def marker(v, i, p, col, label, a, up=80):
    u, ok = s9.proj(sh, i, [p + [0, 0, 0.35]])
    if ok[0]: v.circle(tuple(u[0][:2]), 15, col, a, fill=True); v.circle(tuple(u[0][:2]), 15, U.WH, a, w=4); U.tag(v, tuple(u[0][:2]), label, col, a, up=up, size=32)
def plan(v, i, frac, a):
    """the planned route, drawn node to node as it is 'found'."""
    m = len(NODES) - 1; k = frac * m; pts = [NODES[0]]
    for j in range(1, m + 1):
        if k >= j: pts.append(NODES[j])
        elif k > j - 1: pts.append(NODES[j - 1] + (NODES[j] - NODES[j - 1]) * (k - j + 1)); break
    ground_line(v, i, pts, U.BLUE, 11, a)
    for j in range(1, min(m, int(k)) + 1):
        u, ok = s9.proj(sh, i, [np.r_[NODES[j], 0.08]])
        if ok[0]: v.circle(tuple(u[0][:2]), 12, U.WH, a, fill=True); v.circle(tuple(u[0][:2]), 12, U.BLUE, a, w=4)
def probe(v, i, rel, a):
    p = lb([rel])[0]; yw = math.radians(float(np.interp(rel, OB_T, OB_YAW))); d = np.array([math.sin(yw), math.cos(yw), 0.0])
    mar = float(np.interp(rel, OB_T, OB_MAR)); col = U.RED if mar < 1.6 else U.ORA
    q0 = p + [0, 0, 0.3]; q1 = q0 + d * 8.0
    u, ok = s9.proj(sh, i, [q0, q1])
    if ok.all(): v.arrow(tuple(u[0][:2]), tuple(u[1][:2]), col, w=9, head=28, a=a)
    for da in (-30, -15, 15, 30):
        y2 = yw + math.radians(da); d2 = np.array([math.sin(y2), math.cos(y2), 0.0]); uu, ok2 = s9.proj(sh, i, [q0, q0 + d2 * 8.0])
        if ok2.all(): v.line([tuple(uu[0][:2]), tuple(uu[1][:2])], col, w=3, a=a * 0.5)
def clocks(v, rel, a, y=U.TOP_Y):
    dj = min(rel, F_DJ); br = min(rel, F_BR)
    U.pill(v, f'DIJKSTRA  {clock(dj)}', W / 2 - 240, y, U.GRN if rel >= F_DJ else U.BLUE, a, size=38)
    U.pill(v, f'BENDYRULER  {clock(br)}', W / 2 + 240, y, U.GRN if rel >= F_BR else U.ORA, a, size=38)

def draw(i, sh):
    k, rel, t, tl, L = TL.frame(i)
    img = sh.base(i); v = Vec(); pd = ld([rel])[0]; pb = lb([rel])[0]; st = TL.st
    if k == 0:
        a = fade_in(tl, 0.3, 0.15) * (1 - fade_in(tl, L - 0.3, 0.3))
        U.title(v, 'SAME MAZE', None, a, col=U.GRN, size=116)
        U.pill(v, 'two ArduPilot path planners', W / 2, 530, U.GRN, fade_in(tl, 0.6, 0.2) * (1 - fade_in(tl, L - 0.3, 0.3)), size=42)
        marker(v, i, pd, U.BLUE, 'Dijkstra', a); marker(v, i, pb, U.ORA, 'BendyRuler', a, up=120)
    if k == 1:
        plan(v, i, fade_in(tl, 0.2, 2.6), 0.95)
        U.caption(v, 'Dijkstra finds every hedge corner and plans the whole route first', t, st[1] + 0.2, st[1] + 5.4, hl={'whole': U.BLUE, 'route': U.BLUE})
        U.caption(v, 'Then it just drives it', t, st[1] + 5.6, st[2] - 0.1, size=60)
    if k == 2:
        probe(v, i, rel, fade_in(tl, 0.3, 0.3))
        U.caption(v, 'BendyRuler only looks 8 m ahead', t, st[2] + 0.2, st[2] + 3.6, size=60, hl={'8': U.ORA, 'm': U.ORA})
        U.caption(v, 'and bends away from whatever is too close', t, st[2] + 3.8, st[3] - 0.1, size=60, hl={'bends': U.ORA})
    if k == 3:
        a = fade_in(tl, 0.2, 0.3)
        trail(v, i, ld, rel, U.BLUE, 0.9 * a); trail(v, i, lb, rel, U.ORA, 0.9 * a)
        marker(v, i, pd, U.BLUE if rel < F_DJ else U.GRN, 'Dijkstra', a); marker(v, i, pb, U.ORA, 'BendyRuler', a)
        clocks(v, rel, a)
        U.pill(v, f'{SPD[3]:.0f}x speed', W / 2, 500, U.SUB, a * 0.9, size=30)
        U.caption(v, 'Corner to corner, no wasted metre', t, st[3] + 0.3, TL.at(3, F_DJ - 1), size=60, hl={'no': U.BLUE})
        U.caption(v, f'Dijkstra: done in {clock(F_DJ)}', t, TL.at(3, F_DJ), st[4] - 0.1, size=64, hl={clock(F_DJ): U.GRN})
    if k == 4:
        a = fade_in(tl, 0.1, 0.3)
        u, ok = s9.proj(sh, i, [pb + [0, 0, 0.3], GP + [0, 0, 0.3]])
        if ok.all() and rel < STUCK1: v.line([tuple(u[0][:2]), tuple(u[1][:2])], U.RED, w=6, a=a * 0.8); U.tag(v, tuple(u[1][:2]), 'goal', U.RED, a, up=80, size=32)
        probe(v, i, rel, a * 0.9)
        U.pill(v, f'BENDYRULER  {clock(rel)}', W / 2, U.TOP_Y, U.ORA, a, size=46)
        U.pill(v, f'{SPD[4]:.0f}x speed', W / 2, 500, U.SUB, a * 0.9, size=30)
        U.caption(v, 'The goal is 10 m away. Straight through a hedge', t, st[4] + 0.3, st[4] + 4.4, hl={'10': U.RED, 'm': U.RED})
        U.caption(v, 'The way round starts 35 m back. 8 m of lookahead never sees it', t, st[4] + 4.6, st[5] - 0.1, size=52, hl={'35': U.ORA, '8': U.ORA})
    if k == 5:
        a = fade_in(tl, 0.1, 0.3)
        trail(v, i, lb, rel, U.ORA, 0.9 * a, t0=330.0); marker(v, i, pb, U.ORA if rel < F_BR else U.GRN, 'BendyRuler', a)
        U.pill(v, f'BENDYRULER  {clock(min(rel, F_BR))}', W / 2, U.TOP_Y, U.GRN if rel >= F_BR else U.ORA, a, size=46)
        U.caption(v, 'Four and a half minutes later, it finally turns round', t, st[5] + 0.2, TL.at(5, F_BR - 2), hl={'turns': U.ORA})
        U.caption(v, f'BendyRuler: {clock(F_BR)}', t, TL.at(5, F_BR), st[6] - 0.1, size=64, hl={clock(F_BR): U.ORA})
    if k == 6:
        a = fade_in(tl, 0.1, 0.3)
        U.panel(v, 120, 290, W - 240, 230, a=a)
        U.text(v, 'DIJKSTRA', 180, 330, 54, U.BLUE, a); U.text(v, clock(F_DJ), W - 180, 330, 62, U.INK, a, anchor='rt')
        U.text(v, 'BENDYRULER', 180, 425, 54, U.ORA, a); U.text(v, clock(F_BR), W - 180, 425, 62, U.INK, a, anchor='rt')
        U.code_card(v, ['OA_TYPE = 1    # BendyRuler: looks ahead', 'OA_TYPE = 2    # Dijkstra: plans around fences', 'OA_BR_LOOKAHEAD = 8', 'OA_MARGIN_MAX = 1.5'],
                    x=60, y=560, a=fade_in(tl, 0.8, 0.3) * (1 - fade_in(tl, 4.6, 0.3)), size=28, hl={1: U.BLUE}, title='The only change between runs')
        U.caption(v, 'BendyRuler handles surprises. Dijkstra needs the map', t, st[6] + 1.0, st[6] + 5.0, size=54, hl={'surprises.': U.ORA, 'map': U.BLUE})
        U.credit(v, [('Object avoidance planners: Randy Mackay, 2019', 30, U.INK), ('Two separate SITL runs, started together', 28, U.SUB)], fade_in(tl, 5.0, 0.4), y=580)
        U.endcard(v, fade_in(tl, 5.4, 0.4), l2='Real ArduRover SITL runs. Drawn with three.js.')
    v.over(img); return img

if os.environ.get('CONTACT'):
    fr = [int(x) for x in os.environ['CONTACT'].split(',')]
    kit.contact(sh, draw, frames=fr, path=f'/tmp/{NAME}.jpg', cols=4, wd=270); U.report(NAME); sys.exit()
sh.compose(draw); U.report(NAME)

# ---------------- music: puzzle-game toy band, F major, 140 bpm (original) ----------------
# pizzicato bass and clarinet tune, marimba and music box on top, woodblock and shaker for drums.
# Dijkstra gets the tune; BendyRuler's stuck section loops one bar like a puzzle you can't solve.
WB_HI, WB_LO, TRI = 76, 77, 81
def score(dur):
    s = Mu.Song(BPM, 'F', False)
    pz = s.part('pizz', 45, vol=104, pan=60, rev=30); cl = s.part('clarinet', 71, vol=92, pan=50, rev=45)
    mar = s.part('marimba', 12, vol=92, pan=34, rev=40); box = s.part('musicbox', 10, vol=80, pan=84, rev=65)
    bsn = s.part('bassoon', 70, vol=86, pan=70, rev=35); dr = s.drums(Mu.KIT_STANDARD, vol=96, rev=25)
    Bb = [int(round(x / BEAT)) for x in TL.st] + [int(round(dur / BEAT))]
    prog = [(41, [65, 69, 72]), (46, [65, 70, 74]), (48, [64, 67, 72]), (41, [65, 69, 72]), (38, [62, 65, 69]), (46, [65, 70, 74]), (48, [64, 67, 70]), (41, [65, 69, 72])]
    def ch(b): return prog[(b // 4) % 8]
    def bounce(b0, b1, vel=86):
        for b in range(b0, b1):
            r, c = ch(b)
            pz.n(b, 0.4, r + (7 if b % 2 else 0), vel)
            if b % 2: mar.chord(b + 0.5, 0.3, c, vel - 18)
    def perc(b0, b1, vel=80, busy=True):
        for b in range(b0, b1):
            dr.n(b, 0.1, WB_LO if b % 2 == 0 else WB_HI, vel - (0 if b % 2 == 0 else 8))
            if busy: dr.n(b + 0.5, 0.1, Mu.SHAKER, vel - 28)
            if b % 4 == 3 and busy: dr.n(b + 0.75, 0.1, WB_HI, vel - 20)
    TUNE = [(0, 72, 0.5), (0.5, 74, 0.5), (1, 76, 1), (2, 77, 0.5), (2.5, 76, 0.5), (3, 72, 1), (4, 74, 1.5), (5.5, 70, 0.5), (6, 69, 2),
            (8, 72, 0.5), (8.5, 74, 0.5), (9, 76, 1), (10, 79, 1), (11, 77, 1), (12, 76, 0.5), (12.5, 74, 0.5), (13, 72, 1), (14, 77, 2)]
    def tune(part, b0, vel=88, o=0):
        for x, p, d in TUNE: part.n(b0 + x, d * 0.92, p + o, vel)
    # 0 hook: music box tune over a held chord, a triangle on the cut
    box.chord(Bb[0], 7.5, [65, 69, 72], 60); tune(box, Bb[0], 76, 12); dr.n(Bb[1] - 0.5, 0.3, TRI, 90)
    # 1 Dijkstra plans: the plan draws to rising music box, then the band starts when it drives
    for j in range(8): box.n(Bb[1] + j * 0.5, 0.4, [72, 76, 79, 84][j % 4], 70)
    bounce(Bb[1] + 4, Bb[2], 84); perc(Bb[1] + 4, Bb[2], 78); tune(cl, Bb[1] + 4, 86)
    # 2 BendyRuler: bassoon takes a wandering line, same bounce
    bounce(Bb[2], Bb[3], 82); perc(Bb[2], Bb[3], 76)
    for j, p in enumerate([53, 55, 57, 55, 53, 52, 50, 52, 53, 57, 60, 58, 57, 55, 53, 53]): bsn.n(Bb[2] + j, 0.8, p, 80)
    # 3 the race: everyone, tune on clarinet + marimba
    bounce(Bb[3], Bb[4], 90); perc(Bb[3], Bb[4], 84); tune(cl, Bb[3], 90); tune(mar, Bb[3] + 16, 82, 12)
    b_dj = int(round(TL.at(3, F_DJ) / BEAT)); dr.n(b_dj, 1, TRI, 100); box.chord(b_dj, 2, [77, 81, 84], 90); dr.n(b_dj, 1, Mu.CRASH, 70)
    # 4 stuck: one bar on loop, the music box ticking, the bassoon asks the same question
    for b in range(Bb[4], Bb[5]):
        dr.n(b, 0.1, WB_HI if b % 2 else WB_LO, 66)
        if b % 4 == 0: pz.n(b, 0.4, 41, 80); bsn.n(b + 1, 0.4, 53, 74); bsn.n(b + 1.5, 0.4, 55, 70); bsn.n(b + 2, 0.9, 57, 76)
        if b % 8 == 4: box.n(b, 0.3, 84, 56); box.n(b + 0.5, 0.3, 83, 52)
    # 5 the way out: crash, the band back, tune up an octave
    dr.n(Bb[5], 1.2, Mu.CRASH, 96); bounce(Bb[5], Bb[6], 92); perc(Bb[5], Bb[6], 86); tune(cl, Bb[5], 92, 0); tune(box, Bb[5], 70, 12)
    b_br = int(round(TL.at(5, F_BR) / BEAT)); dr.n(b_br, 1, TRI, 100); box.chord(b_br, 2, [77, 81, 84], 90)
    # 6 scores: soft bounce, then out on F
    bounce(Bb[6], Bb[7] - 8, 74); perc(Bb[6], Bb[7] - 8, 66, busy=False)
    end = Bb[7] - 6
    for o, p in [(0, 72), (0.5, 74), (1, 76), (1.5, 77)]: cl.n(end - 2 + o, 0.45, p, 86)
    cl.n(end, 4, 77, 90); pz.n(end, 1, 41, 100); mar.chord(end, 3, [65, 69, 72, 77], 86); box.n(end, 4, 89, 70); dr.n(end, 1, TRI, 90)
    return s.render(dur)

dur = sh.n / 30; mus = score(dur)
# the rovers' motor whine when the camera is close (shots 1, 2 and 4)
cam, _ = sh.all_cam()
st0 = [int(round(x * 30)) for x in TL.st]
sp = np.linalg.norm(np.gradient(np.where((np.arange(n) >= st0[2])[:, None], PB_, PD), axis=0), axis=1) * 30
near = np.minimum(np.linalg.norm(cam - PD, axis=1), np.linalg.norm(cam - PB_, axis=1))
lvl = np.clip(3.0 / np.maximum(near, 2.0), 0, 1) * np.clip(sp / 3.0, 0, 1)
for kk in (0, 3, 5, 6): lvl[st0[kk]:st0[kk + 1]] = 0
f = s9.per_sample(dur, 300 + 500 * np.clip(sp / 3.0, 0, 1)); lv = s9.per_sample(dur, lvl)
whine = s9.tone_layer(len(f), f, lv, harm=4, seed=4, hiss=0.3, band=(800, 3000)) * 0.018
s9.finish(sh, mus, whine)
