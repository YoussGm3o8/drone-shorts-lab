"""Round 9, short 10: the same rover, the same hedge maze, two of ArduPilot's path planners (Randy Mackay, 2019).
Real runs: ArduRover 4.7.3 SITL 'rover' (flights/fly_maze.py). The maze is a polygon fence (flights/maze.py).
Dijkstra (OA_TYPE 2) plans the whole route around the fence corners first; BendyRuler (OA_TYPE 1) looks 8 m ahead.
The two runs were flown separately; here they start together. Planned nodes come from the OADJ log, BendyRuler's
chosen heading from OABR."""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'lib9')); sys.path.insert(0, os.path.join(HERE, '..', 'flights'))
import r9, numpy as np, trimesh, kit, look, render as R, scenery as S, music as Mu, comp as C
import s9, vehicles as V
from sim import mat
from pymavlink import mavutil
from maze import WALLS, OUTER, GOAL
from s9 import W, H, Shot, Vec, window, fade_in, WH, ORA, CYA, GRN, YEL, RED, GRY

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
look.STYLES['maze'] = dict(look.STYLES['sunset']); look.STYLES['maze'].update(sun_e=16, sun_a=230, haze_d=900)
sh = kit.Short(NAME, 'maze', hfov=0.85)
def hdg(pf, ts, sm=31):
    p = kit.smooth(pf(np.asarray(ts)), 9); v = np.gradient(p, axis=0); v[:, 2] = 0
    sp = np.linalg.norm(v, axis=1); u = v / (sp[:, None] + 1e-9)
    good = sp > 1e-3
    if good.any(): u[~good] = u[good][np.clip(np.searchsorted(np.where(good)[0], np.where(~good)[0]), 0, good.sum() - 1)]
    else: u[:] = [0, 1, 0]
    u = kit.smooth(u, sm); return u / (np.linalg.norm(u, axis=1, keepdims=True) + 1e-9)
def chase(pf, back, up, side=0.0, ahead=2.0, sm=21):
    def f(ts):
        p = kit.smooth(pf(ts), sm); u = hdg(pf, ts, 41); s = np.c_[-u[:, 1], u[:, 0], np.zeros(len(ts))]
        return kit.smooth(p - u * back + s * side + [0, 0, up], sm), kit.smooth(p + u * ahead + [0, 0, 0.2], sm)
    return f
MC = np.array([25.0, 25.0, 0.0])
TOP = MC + np.array([0.0, -34.0, 66.0])
both = lambda ts: (ld(ts) + lb(ts)) / 2
sh.add(Shot(s9.seg(0.0, 3.0, 8, BEAT), s9.dolly(MC + [-26, -30, 6], MC + [-12, -40, 34], lambda ts: MC * 0.7 + both(ts) * 0.3)))         # 0 hook
sh.add(Shot(s9.seg(0.0, 20.0, 16, BEAT), chase(ld, 3.0, 1.2, side=1.3, ahead=2.5)))                                               # 1 Dijkstra plans
sh.add(Shot(s9.seg(0.0, 22.0, 16, BEAT), chase(lb, 3.0, 1.4, side=-1.3, ahead=2.5)))                                              # 2 BendyRuler looks 8 m
sh.add(Shot(s9.seg(20.0, 112.0, 28, BEAT), s9.fixed(TOP, lambda ts: np.tile(MC + [0, 2, 0], (len(ts), 1)), sm=3)))                # 3 the race, top view
def c4(ts):
    n = len(ts); s = np.linspace(0, 1, n); c = np.array([47.0, 38.0, 0.0]); a = np.radians(235 + 60 * s)
    return c + np.c_[9 * np.cos(a), 9 * np.sin(a), 4.5 - 1.5 * s], np.tile(c + [0, 2.5, 0.6], (n, 1))
sh.add(Shot(s9.seg(112.0, 352.0, 20, BEAT), c4))                                                                                  # 4 stuck at the hedge
sh.add(Shot(s9.seg(352.0, 412.0, 16, BEAT), s9.fixed(TOP + [0, 6, -8], lambda ts: np.tile(MC + [0, 6, 0], (len(ts), 1)), sm=3)))    # 5 the way out
sh.add(Shot(s9.seg(412.0, 420.0, 22, BEAT), s9.orbit(lambda ts: np.tile(np.array([49.0, 50.0, 0.0]), (len(ts), 1)), 7.0, 3.0, 200, 250, tz=0.4)))   # 6 scores
TL = s9.Timeline(sh); print('starts', TL.st, 'secs', round(sh.n / 30, 1))
SPD = [s.segs[0][2] for s in sh.shots]

# ---------------- world: clipped hedges on a lawn ----------------
HEDGE_H = 2.2
def hedge_mesh(polys, seed):
    rng = np.random.default_rng(seed); out = []
    for P in polys:
        P = np.array(P, float); n0, e0 = P.min(0); n1, e1 = P.max(0)
        b = trimesh.creation.box([e1 - e0, n1 - n0, HEDGE_H]); b.apply_translation([(e0 + e1) / 2, (n0 + n1) / 2, HEDGE_H / 2])
        b = b.subdivide_to_size(0.35)
        v = b.vertices; nz = (np.sin(v[:, 0] * 2.1 + seed) * np.cos(v[:, 1] * 1.7) + np.sin(v[:, 0] * 5.3 + v[:, 1] * 4.1 + v[:, 2] * 3.0)) * 0.05
        nz += rng.normal(0, 0.025, len(v)); b.vertices = v + b.vertex_normals * nz[:, None] * (v[:, 2] > 0.05)[:, None]
        out.append(b)
    m = trimesh.util.concatenate(out); f = r9.MESH9 / f'hedge_{seed}.obj'; m.export(str(f), file_type='obj', include_normals=True); return f
oe = 1.0
outer = [[(-6 - oe, -6 - oe), (-6, -6 - oe), (-6, 56 + oe), (-6 - oe, 56 + oe)], [(56, -6 - oe), (56 + oe, -6 - oe), (56 + oe, 56 + oe), (56, 56 + oe)],
         [(-6 - oe, -6 - oe), (56 + oe, -6 - oe), (56 + oe, -6), (-6 - oe, -6)], [(-6 - oe, 56), (56 + oe, 56), (56 + oe, 56 + oe), (-6 - oe, 56 + oe)]]
hf = [hedge_mesh(WALLS, 1), hedge_mesh(outer, 2)]
def static(name, f, col):
    return (f'<model name="{name}"><static>true</static><link name="l"><visual name="v"><geometry><mesh><uri>{f}</uri></mesh></geometry>'
            f'{mat(col, rough=0.95, spec=0.03)}</visual></link></model>')
rng = np.random.default_rng(10); trees = ''
for k in range(120):
    a = rng.uniform(0, 6.28); rr = rng.uniform(55, 300); x = 25 + rr * math.cos(a); y = 25 + rr * math.sin(a)
    trees += R.mesh_tree(f'tr{k}', round(x, 1), round(y, 1), k=int(rng.integers(0, 6)), yaw=rng.uniform(0, 6.28), scale=round(rng.uniform(1.0, 1.6), 2))
sh.scene = (S.terrain('r9_park', seed=41, r_flat=260, r_out=5000, hmax=90, tex='grass.png', col=(0.7, 0.8, 0.55)) + trees
            + static('hedges', hf[0], (0.16, 0.36, 0.13)) + static('hedge_out', hf[1], (0.14, 0.32, 0.12))
            + R.house('house', 25.0, 92.0, w=22, d=12, h=9, yaw=0.0, col=(0.86, 0.82, 0.74), roof=(0.30, 0.20, 0.18)))
sh.ground_xml = S.ground('grass_mow.png', size=1600, uv=16.0)

RD = V.rover('rover_dj', col=(0.08, 0.62, 0.92), led=(0.3, 1.0, 1.0)); RB = V.rover('rover_br', col=(1.0, 0.42, 0.06), led=(1.0, 0.8, 0.3))
ts = sh.all_ts(); n = len(ts)
def yawrot(pf, ts_):
    u = hdg(pf, ts_, 15); from scipy.spatial.transform import Rotation as Rot
    return Rot.from_euler('z', np.arctan2(u[:, 1], u[:, 0]))
def wheel(pf, ts_):
    p = pf(ts_); d = np.r_[0, np.linalg.norm(np.diff(p[:, :2], axis=0), axis=1)]; return np.cumsum(d) / 0.08
# the rovers' own attitude is in the log, but rover yaw from the track reads cleaner at this size; position is the log's
PD = ld(ts); PB_ = lb(ts)
RotD = DJ.rot(ts + A_DJ); RotB = BR.rot(ts + A_BR)
ents = RD.entries('rd', PD, RotD, ang={f'w{k}': wheel(ld, ts) for k in range(4)})
ents.update(RB.entries('rb', PB_, RotB, ang={f'w{k}': wheel(lb, ts) for k in range(4)}))
sh.render(RD.models('rd') + RB.models('rb'), ents)
sh.render_mask(RD.models('rd') + RB.models('rb'), ents)

# ---------------- graphics ----------------
def ground_line(v, i, pts, col, w, a, z=0.12):
    P = np.c_[np.asarray(pts, float)[:, :2], np.full(len(pts), z)]
    s9.line3(v, sh, i, P, col, w, a)
def trail(v, i, pf, t1, col, a, t0=0.0, step=0.5):
    tt = np.arange(t0, max(t0 + step, t1), step); ground_line(v, i, pf(tt), col, 7, a)
def marker(v, i, p, col, label, a):
    u, ok = s9.proj(sh, i, [p + [0, 0, 0.3]])
    if ok[0]: v.circle(tuple(u[0][:2]), 16, col, a, fill=True); s9.tag(v, u[0], label, col, a, up=90, size=30)
def plan(v, i, frac, a):
    """the planned route, drawn node to node as it is 'found'."""
    m = len(NODES) - 1; k = frac * m; pts = [NODES[0]]
    for j in range(1, m + 1):
        if k >= j: pts.append(NODES[j])
        elif k > j - 1: pts.append(NODES[j - 1] + (NODES[j] - NODES[j - 1]) * (k - j + 1)); break
    ground_line(v, i, pts, CYA, 9, a)
    for j in range(1, min(m, int(k)) + 1):
        u, ok = s9.proj(sh, i, [np.r_[NODES[j], 0.15]])
        if ok[0]: v.circle(tuple(u[0][:2]), 11, WH, a, fill=True)
def probe(v, i, rel, a):
    p = lb([rel])[0]; yw = math.radians(float(np.interp(rel, OB_T, OB_YAW))); d = np.array([math.sin(yw), math.cos(yw), 0.0])
    mar = float(np.interp(rel, OB_T, OB_MAR)); col = RED if mar < 1.6 else ORA
    q0 = p + [0, 0, 0.35]; q1 = q0 + d * 8.0
    u, ok = s9.proj(sh, i, [q0, q1])
    if ok.all(): v.arrow(tuple(u[0][:2]), tuple(u[1][:2]), col, w=7, head=24, a=a)
    for da in (-30, -15, 15, 30):
        y2 = yw + math.radians(da); d2 = np.array([math.sin(y2), math.cos(y2), 0.0]); uu, ok2 = s9.proj(sh, i, [q0, q0 + d2 * 8.0])
        if ok2.all(): v.line([tuple(uu[0][:2]), tuple(uu[1][:2])], col, w=2, a=a * 0.45)
def clocks(v, rel, a, y=300):
    dj = min(rel, F_DJ); br = min(rel, F_BR)
    s9.pill(v, f'DIJKSTRA  {clock(dj)}', W / 2 - 230, y, GRN if rel >= F_DJ else CYA, a, size=38)
    s9.pill(v, f'BENDYRULER  {clock(br)}', W / 2 + 230, y, GRN if rel >= F_BR else ORA, a, size=38)

def draw(i, sh):
    k, rel, t, tl, L = TL.frame(i)
    img = sh.base(i); v = Vec(); pd = ld([rel])[0]; pb = lb([rel])[0]
    if k == 0:
        a = fade_in(tl, 0.3, 0.15) * (1 - fade_in(tl, L - 0.3, 0.3))
        s9.title(v, 'SAME MAZE', 'two ArduPilot path planners', a, y=300, col=YEL)
        marker(v, i, pd, CYA, 'Dijkstra', a); marker(v, i, pb + [0.6, -0.4, 0], ORA, 'BendyRuler', a)
    if k == 1:
        plan(v, i, fade_in(tl, 0.2, 2.6), 0.95)
        s9.caption(img, 'Dijkstra finds every hedge corner and plans the whole route first', t, TL.st[1] + 0.2, TL.st[1] + 5.4, size=58, hl={'whole': CYA, 'route': CYA})
        s9.caption(img, 'Then it just drives it', t, TL.st[1] + 5.6, TL.st[2] - 0.1, size=64)
    if k == 2:
        probe(v, i, rel, fade_in(tl, 0.3, 0.3))
        s9.caption(img, 'BendyRuler only looks 8 m ahead', t, TL.st[2] + 0.2, TL.st[2] + 3.6, size=62, hl={'8': ORA, 'm': ORA})
        s9.caption(img, 'and bends away from whatever is too close', t, TL.st[2] + 3.8, TL.st[3] - 0.1, size=62, hl={'bends': ORA})
    if k == 3:
        a = fade_in(tl, 0.2, 0.3)
        trail(v, i, ld, rel, CYA, 0.9 * a); trail(v, i, lb, rel, ORA, 0.9 * a)
        marker(v, i, pd, CYA if rel < F_DJ else GRN, 'Dijkstra', a); marker(v, i, pb, ORA, 'BendyRuler', a)
        clocks(v, rel, a)
        s9.pill(v, f'{SPD[3]:.0f}x speed', W / 2, 390, GRY, a * 0.9, size=30)
        s9.caption(img, 'Corner to corner, no wasted metre', t, TL.st[3] + 0.3, TL.at(3, F_DJ - 1), size=62, hl={'no': CYA})
        s9.caption(img, 'Dijkstra: done in 1:46', t, TL.at(3, F_DJ), TL.st[4] - 0.1, size=66, hl={'1:46': GRN})
    if k == 4:
        a = fade_in(tl, 0.1, 0.3)
        g = np.array([GOAL[1], GOAL[0], 0.0])
        u, ok = s9.proj(sh, i, [pb + [0, 0, 0.3], g + [0, 0, 0.3]])
        if ok.all() and rel < STUCK1: v.line([tuple(u[0][:2]), tuple(u[1][:2])], RED, w=5, a=a * 0.8); s9.tag(v, u[1], 'goal', RED, a, up=80, size=30)
        probe(v, i, rel, a * 0.9)
        s9.pill(v, f'BENDYRULER  {clock(rel)}', W / 2, 300, ORA, a, size=46)
        s9.pill(v, f'{SPD[4]:.0f}x speed', W / 2, 385, GRY, a * 0.9, size=30)
        s9.caption(img, 'The goal is 10 m away. Straight through a hedge', t, TL.st[4] + 0.3, TL.st[4] + 4.4, size=60, hl={'10': RED, 'm': RED})
        s9.caption(img, 'The way round starts 35 m back. 8 m of lookahead never sees it', t, TL.st[4] + 4.6, TL.st[5] - 0.1, size=58, hl={'35': ORA, '8': ORA})
    if k == 5:
        a = fade_in(tl, 0.1, 0.3)
        trail(v, i, lb, rel, ORA, 0.9 * a, t0=330.0); marker(v, i, pb, ORA if rel < F_BR else GRN, 'BendyRuler', a)
        s9.pill(v, f'BENDYRULER  {clock(min(rel, F_BR))}', W / 2, 300, GRN if rel >= F_BR else ORA, a, size=46)
        s9.caption(img, 'Four and a half minutes later, it finally turns round', t, TL.st[5] + 0.2, TL.at(5, F_BR - 2), size=60, hl={'turns': ORA})
        s9.caption(img, 'BendyRuler: 6:48', t, TL.at(5, F_BR), TL.st[6] - 0.1, size=66, hl={'6:48': ORA})
    if k == 6:
        a = fade_in(tl, 0.1, 0.3)
        v.rrect(90, 230, W - 180, 300, 34, (12, 14, 18), 0.82 * a)
        v.text('DIJKSTRA', 150, 290, 52, CYA, a); v.text('1:46', W - 150, 290, 64, WH, a, anchor='rt')
        v.text('BENDYRULER', 150, 400, 52, ORA, a); v.text('6:48', W - 150, 400, 64, WH, a, anchor='rt')
        kit.code_card(v, ['OA_TYPE = 1    # BendyRuler: looks ahead', 'OA_TYPE = 2    # Dijkstra: plans around fences', 'OA_BR_LOOKAHEAD = 8', 'OA_MARGIN_MAX = 1.5'],
                      x=90, y=600, a=fade_in(tl, 0.8, 0.3), size=30, hl={1: CYA}, title='The only change between runs')
        s9.caption(img, 'BendyRuler handles surprises. Dijkstra needs the map', t, TL.st[6] + 1.0, TL.st[6] + 5.0, size=58, hl={'surprises.': ORA, 'map': CYA})
        s9.credit(v, [('Object avoidance planners: Randy Mackay, 2019', 32, WH), ('Two separate SITL runs, started together', 28, GRY)], fade_in(tl, 5.0, 0.4), y=1240)
        s9.endcard(v, fade_in(tl, 5.4, 0.4), l2='Real ArduRover SITL runs. Rendered in Gazebo.')
    v.over(img); return img

if os.environ.get('CONTACT'):
    fr = [int(x) for x in os.environ['CONTACT'].split(',')]
    kit.contact(sh, draw, frames=fr, path=f'/tmp/{NAME}.jpg', cols=4, wd=270); sys.exit()
sh.compose(draw)

# ---------------- music: trap, F minor, 140 bpm (half-time feel) ----------------
def score(dur):
    s = Mu.Song(BPM, 'F', True)
    bell = s.part('bell', 14, vol=84, pan=70, rev=70); lead = s.part('lead', 81, vol=70, pan=50, rev=40); pad = s.part('pad', 89, vol=72, pan=64, rev=80)
    sub = s.part('sub', 38, vol=118, pan=64, rev=5); dr = s.drums(Mu.KIT_808, vol=118, rev=20)
    Bb = [int(round(x / BEAT)) for x in TL.st]
    prog = [(41, [65, 68, 72]), (37, [65, 68, 73]), (39, [63, 67, 70]), (36, [64, 67, 72])]          # Fm Db Eb C
    def ch(b): return prog[(b // 8) % 4]
    def pads(b0, b1, vel=66):
        for b in range(b0, b1, 8): r, c = ch(b); pad.chord(b, min(8, b1 - b) - 0.05, c, vel)
    def beat(b0, b1, vel=100, hats=True, rolls=True):
        for b in range(b0, b1):
            if b % 8 in (0, 5): dr.n(b, 0.3, Mu.KICK, vel); sub.n(b, 1.6, ch(b)[0] - 12 + 24, vel)
            if b % 4 == 2: dr.n(b, 0.3, Mu.CLAP, vel - 4); dr.n(b, 0.3, Mu.SNARE, vel - 20)
            if hats:
                for e in range(2): dr.n(b + e * 0.5, 0.1, Mu.HHC, vel - 30 - 8 * e)
                if rolls and b % 8 == 7:
                    for e in range(6): dr.n(b + e / 6, 0.05, Mu.HHC, vel - 40 + 4 * e)
    BELL = [(0, 77), (1, 80), (1.5, 79), (2, 75), (4, 77), (5, 72), (6, 73), (7, 72)]
    def bells(b0, b1, vel=80):
        for b in range(b0, b1, 8):
            for o, p in BELL:
                if b + o < b1: bell.n(b + o, 0.7, p, vel)
    # 0 hook: bells and a sub hit
    bells(Bb[0], Bb[1]); sub.n(Bb[0], 3, 29 + 12, 110); dr.n(Bb[0], 1, Mu.CRASH, 90)
    # 1 Dijkstra plans: bells and pads, the beat comes in when it drives
    pads(Bb[1], Bb[2]); bells(Bb[1], Bb[2], 78); beat(Bb[1] + 8, Bb[2], 96, rolls=False)
    # 2 BendyRuler: same beat, a nervous lead
    pads(Bb[2], Bb[3]); beat(Bb[2], Bb[3], 98)
    for b in range(Bb[2], Bb[3], 2): lead.n(b, 0.4, 65 + (3 if (b // 2) % 3 == 1 else 0), 70)
    # 3 the race: full beat
    pads(Bb[3], Bb[4]); bells(Bb[3], Bb[4], 84); beat(Bb[3], Bb[4], 104)
    b_dj = int(round(TL.at(3, F_DJ) / BEAT)); dr.n(b_dj, 1.5, Mu.CRASH, 100); bell.chord(b_dj, 2, [77, 81, 84], 96)
    # 4 stuck: the loop sticks: same bar over and over, hats only, a stutter
    for b in range(Bb[4], Bb[5]):
        dr.n(b, 0.1, Mu.HHC, 70); dr.n(b + 0.5, 0.1, Mu.HHC, 58)
        if b % 4 == 0: lead.n(b, 0.2, 65, 76); lead.n(b + 0.25, 0.2, 65, 66); lead.n(b + 0.5, 0.2, 65, 58)
        if b % 8 == 0: sub.n(b, 2, 29 + 12, 96)
    pad.chord(Bb[4], Bb[5] - Bb[4] - 0.1, [65, 66, 72], 56)
    # 5 the way out: the drop
    dr.n(Bb[5], 1.5, Mu.CRASH, 110); pads(Bb[5], Bb[6]); bells(Bb[5], Bb[6], 88); beat(Bb[5], Bb[6], 110)
    b_br = int(round(TL.at(5, F_BR) / BEAT)); bell.chord(b_br, 2, [77, 80, 84], 96)
    # 6 scores: pads and bells, out on F minor
    pads(Bb[6], Bb[7] - 2, 62); bells(Bb[6], Bb[6] + 8, 70); sub.n(Bb[7] - 8, 6, 29 + 12, 100); pad.chord(Bb[7] - 8, 7.5, [65, 68, 72, 77], 70)
    return s.render(dur)

dur = sh.n / 30; mus = score(dur)
# sound tied to the picture: the rover's motor whine when the camera is close (shots 1, 2 and 4)
cam, _ = sh.all_cam()
sp = np.linalg.norm(np.gradient(np.where((np.arange(n) >= sh.starts()[2])[:, None], PB_, PD), axis=0), axis=1) * 30
near = np.minimum(np.linalg.norm(cam - PD, axis=1), np.linalg.norm(cam - PB_, axis=1))
lvl = np.clip(3.0 / np.maximum(near, 2.0), 0, 1) * np.clip(sp / 3.0, 0, 1)
for kk in (0, 3, 5, 6):
    a, b = sh.starts()[kk], sh.starts()[kk + 1]; lvl[a:b] = 0
f = s9.per_sample(dur, 300 + 500 * np.clip(sp / 3.0, 0, 1)); lv = s9.per_sample(dur, lvl)
whine = s9.tone_layer(len(f), f, lv, harm=4, seed=4, hiss=0.3, band=(800, 3000)) * 0.02
s9.finish(sh, mus, whine)
