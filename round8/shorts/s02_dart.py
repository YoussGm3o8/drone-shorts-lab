"""Short 2 v2: Ice-Dart, with a detailed 3D leg (servo-clamped friction disks, torsion spring, opposed spines) and 2D physics explainers.
Short 2: landing on a 60 degree iceberg. Rigid legs slide into the sea; Ice-Dart style gear (Universite de Sherbrooke,
Isaac Tunney and Alexis Lussier Desbiens, ArduPilot DevCon 2026) holds. Both flights are real SITL + Gazebo runs (fly.py iceberg rigid|dart)."""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import numpy as np
from scipy.spatial.transform import Rotation as Rot
import render as R, kit, look, looks, scenery as S, music as Mu, comp as C, sim, icegear as IG, icepanels as IP
from kit import Shot, Vec, window, fade_in

NAME = 's02_dart'
TAN = math.tan(math.radians(60)); NRM = np.array([-math.sin(math.radians(60)), 0, 0.5])
def load(run): return {k: R.Track(v) for k, v in R.load_poses(f'{sim.W}/runs/{run}/poses.csv').items()}
TD, TR = load('ice_dart5'), load('ice_rigid')   # dart5: flies at the face at ~4.3 m/s, flares belly-first, legs fold flat
def contact(tr, nd=None):
    b = tr['d0__base_link']
    if nd is not None: return b.t[np.flatnonzero((b.p @ NRM < nd) & (b.p[:, 0] > 0.5))[0]]
    clr = b.p[:, 2] - TAN * b.p[:, 0]
    return b.t[np.flatnonzero((clr < 0.53) & (b.p[:, 0] > 0.5))[0]]
TCD, TCR = contact(TD, 0.25), contact(TR)
TDIS, TREV1 = TCD - 0.06, TCD + 2.0          # motors cut just before touchdown; reversed push holds ~2 s
BD, BR = TD['d0__base_link'], TR['d0__base_link']
PC = BD.pos([TCD + 2.5])[0]            # where the Ice-Dart frame comes to rest
iw = np.flatnonzero((BR.p[:, 2] < 0.0) & (BR.t > TCR))[0]; TSPLASH = BR.t[iw]; PSPLASH = BR.p[iw].copy(); PSPLASH[2] = 0.0
print('contact dart', round(TCD, 2), 'rigid', round(TCR, 2), 'splash', round(TSPLASH, 2), PSPLASH.round(2), 'rest', PC.round(2))


BPM = 100; BEAT = 60 / BPM
sh = kit.Short(NAME, 'arctic', hfov=0.85)
def P(B, ts, k=1): return kit.smooth(B.pos(ts), k)
def add(shot, run): shot.run = run; sh.add(shot); return shot
TB = TCD + 2.5                                   # perched, at rest, motors off
def freeze(beats, t=TB): return [(t, t + 0.001 * beats * BEAT, 0.001)]
QB = BD.rot([TB])[0]
def hip_w(i, t=TB):
    L = TD[f'd0__leg_{i}']; return L.pos([t])[0]
def leg_w(i, local, t=TB):
    L = TD[f'd0__leg_{i}']; return L.pos([t])[0] + L.rot([t])[0].apply(local)
def body_w(local, t=TB): return BD.pos([t])[0] + BD.rot([t])[0].apply(local)
LEG = 2                                          # downhill leg on the camera side
r_, ax_, f_ = IG._frame(LEG)

# 0 hook
def c1(ts):
    p = P(BD, ts, 9); cam = kit.smooth(P(BD, ts, 41) + kit.ease_path((-2.4, -4.4, -0.9), (-1.5, -3.1, 0.1), len(ts)), 41); return cam, p + [0.25, 0, -0.25]
add(Shot([(TCD - 6 * BEAT - 0.25, TCD - 0.25, 1.0)], c1, zoom=1.2), 'd')
# 1 normal legs slide into the sea
def c2(ts):
    p = P(BR, ts, 9); pc = p.copy(); pc[:, 2] = np.maximum(pc[:, 2], 0.35)
    cam = kit.smooth(pc + kit.ease_path((-0.5, 2.3, 0.45), (-1.1, 2.9, 0.75), len(ts)), 45); cam[:, 2] = np.maximum(cam[:, 2], 0.8)
    tg = np.where((ts > TSPLASH - 0.15)[:, None], PSPLASH + [0, 0, 0.3], pc)
    return cam, kit.smooth(tg, 25)
add(Shot([(TCR - 1.2, TCR - 1.2 + 8 * BEAT, 1.0)], c2, zoom=1.15), 'r')
# 2 name card
def c3(ts):
    p = P(BD, ts, 31); cam = kit.smooth(p + kit.ease_path((-2.6, -1.8, 0.9), (-1.9, -1.2, 0.6), len(ts)), 45); return cam, p + [0.6, 0, 0]
add(Shot([(TCD - 4.6, TCD - 4.6 + 4 * BEAT, 1.0)], c3, zoom=1.0), 'd')
# 3 macro: slow push in on one leg, looking along the leg's outward direction so the disk stack is side on
HW = hip_w(LEG); RW = QB.apply(r_); AXW = QB.apply(ax_); UPW = QB.apply([0, 0, 1.0])
MID = leg_w(LEG, f_ * 0.45)
def c4(ts):
    n = len(ts); s = np.linspace(0, 1, n); s = s * s * (3 - 2 * s)
    d0 = RW * 0.80 + UPW * 0.02 - AXW * 0.30; d1 = RW * 0.46 - UPW * 0.01 - AXW * 0.14
    cam = HW + d0 + (d1 - d0) * s[:, None]
    tg = MID * (1 - s[:, None]) + (HW + (MID - HW) * 0.3) * s[:, None]
    return cam, tg
add(Shot(freeze(10), c4, zoom=1.0), 'd')
# 4, 5: 2D explainers over a slow drift around the perched frame
def cdrift(a0, a1, r, h):
    def f(ts):
        n = len(ts); a = np.linspace(math.radians(a0), math.radians(a1), n)
        return PC + np.c_[r * np.cos(a), r * np.sin(a), np.full(n, h)], np.repeat([PC], n, 0)
    return f
add(Shot(freeze(12), cdrift(170, 190, 1.3, 0.3)), 'd')
add(Shot(freeze(12), cdrift(195, 215, 1.6, 0.5)), 'd')
# 6 slow-mo touchdown with the real legs, close side view (0.15x)
SL = 0.15; T6 = TCD - 0.42
def c6(ts):
    p = P(BD, ts, 9); cam = np.repeat([PC + [-0.35, 1.45, 0.22]], len(ts), 0); return cam, kit.smooth(p * 0.7 + PC * 0.3, 15)
add(Shot([(T6, T6 + 14 * BEAT * SL, SL)], c6, zoom=1.0), 'd')
# 7 slope forces
add(Shot(freeze(12), cdrift(220, 240, 2.0, 0.6)), 'd')
# 8 hero orbit
def c8(ts):
    n = len(ts); a = np.linspace(math.radians(205), math.radians(245), n); s = np.linspace(0, 1, n); s = s * s * (3 - 2 * s)
    r = 2.0 + 6.0 * s; h = 0.25 + 2.2 * s
    cam = PC + np.c_[r * np.cos(a), r * np.sin(a), h]; return cam, PC + np.c_[np.zeros(n), np.zeros(n), -0.9 * s]
add(Shot([(TCD + 1.3, TCD + 1.3 + 8 * BEAT, 1.0)], c8, zoom=1.0), 'd')
print('frames', sh.n, 'secs', round(sh.n / 30, 1))

# ---------------- world ----------------
bergs = ''.join(S.iceberg(f'berg{i}', x, y, r, h, 40 + i, yaw) for i, (x, y, r, h, yaw) in enumerate([
    (-60, 55, 14, 9, 0.3), (-140, -40, 26, 16, 1.0), (40, 120, 30, 22, 2.1), (-220, 160, 40, 26, 0.6), (160, -110, 34, 18, 1.7),
    (-90, -150, 18, 11, 2.6), (90, 40, 10, 6, 0.9), (-30, -70, 9, 5, 1.3)]))
mount = S.terrain('arctic_mtn', seed=21, r_flat=380, r_out=2200, hmax=230, tex=S.make_tex('rock_snow.png'), uv=90)
scene = S.iceberg_main(60) + bergs + mount + S.floe('floe', -10, 0, 4, 4) + S.floe('floe2', -16, 6, 3, 5, z=0.25)
sh.scene = scene; sh.ground_xml = S.sea()

# ---------------- drones: ArduMorph 10-inch quad; Ice-Dart legs in detail, plain tube legs on the other ----------------
mr = looks.Multirotor('quad10', 'arctic')
LEG_L = 0.2; LEG_A = math.radians(25)
def plain_leg(name, i):
    sx, sy = [(1, 1), (1, -1), (-1, 1), (-1, -1)][i]
    r = np.array([sx, sy, 0]) / math.sqrt(2); f = r * LEG_L * math.sin(LEG_A) - np.array([0, 0, 1.0]) * LEG_L * math.cos(LEG_A)
    d = f / np.linalg.norm(f); rot = Rot.align_vectors([d], [[0, 0, 1]])[0]; rpy = ' '.join(f'{v:.4f}' for v in rot.as_euler('xyz')); c = f / 2
    vis = (f'<visual name="tube"><pose>{c[0]:.4f} {c[1]:.4f} {c[2]:.4f} {rpy}</pose><geometry><cylinder><radius>0.006</radius><length>{LEG_L:.3f}</length></cylinder></geometry>'
           f'{sim.mat((0.06, 0.06, 0.07), rough=0.35, spec=0.6)}</visual>'
           f'<visual name="foot"><pose>{f[0]:.4f} {f[1]:.4f} {f[2]:.4f} 0 0 0</pose><geometry><sphere><radius>0.012</radius></sphere></geometry>{sim.mat((0.15, 0.15, 0.16), rough=0.4)}</visual>')
    return f'<model name="{name}"><static>false</static><link name="l"><gravity>false</gravity>{vis}</link></model>'

models = (mr.models('d0', extra_vis=IG.body_extra()) + mr.models('r0') + [IG.leg_model(f'd0__leg_{i}', i) for i in range(4)]
          + [plain_leg(f'r0__leg_{i}', i) for i in range(4)])
HIDE = np.array([0.0, 0.0, -300.0])
ents = {}
for dst, tr, run in (('d0', TD, 'd'), ('r0', TR, 'r')):
    ts = np.concatenate([s.ts for s in sh.shots]); on = np.concatenate([np.full(s.n, s.run == run) for s in sh.shots])
    b = tr['d0__base_link']; Pb = b.pos(ts)
    srv = Pb[:, 2] > -0.6
    if run == 'd':   # forward spin, then the props reverse at touchdown; in the slow-mo shot the sharp blades show it turning backwards
        kk = np.concatenate([np.full(s.n, ki) for ki, s in enumerate(sh.shots)]); slowmo = kk == 6
        fwd = ts < TDIS; rev = (ts >= TDIS) & (ts < TREV1)
        spin = (fwd | rev) & ~slowmo
        dirs = np.array([1, -1, 1, -1])[None, :]
        blur_sign = np.where(rev, -1.0, 1.0); prop_yaw = np.cumsum(blur_sign * 1.0)[:, None] * dirs + np.arange(4)[None, :] * 0.9
        w = np.interp(ts, [TDIS - 0.02, TDIS + 0.08], [1.0, -1.0]) * (ts < TREV1) * slowmo * 0.42   # rad per frame on screen
        blade_yaw = np.cumsum(w)[:, None] * dirs + np.arange(4)[None, :] * 0.7
        e = mr.entries(tr, 'd0', dst, ts, spinning=spin, prop_yaw=prop_yaw, blade_yaw=blade_yaw)
    else:
        spin = np.array([t_ < TCR for t_ in ts])
        e = mr.entries(tr, 'd0', dst, ts, spinning=spin, rate=1.0)
    for i in range(4):
        L = tr[f'd0__leg_{i}']; q = L.rot(ts).as_quat(); e[f'{dst}__leg_{i}'] = (L.pos(ts), np.c_[q[:, 3], q[:, :3]])
    for k, (Pk, Qk) in e.items(): ents[k] = (np.where((on & srv)[:, None], Pk, HIDE), Qk)
sh.render(models, ents)
sh.render_mask(models, ents)

# leg swing relative to the body (how far each hip has turned), for the heat glow
def swing(i, ts):
    rel = BD.rot(ts).inv() * TD[f'd0__leg_{i}'].rot(ts); r0 = (BD.rot([TCD - 0.3]).inv() * TD[f'd0__leg_{i}'].rot([TCD - 0.3]))[0]
    return np.degrees((r0.inv() * rel).magnitude())
_tt = np.linspace(TCD - 0.3, TCD + 1.5, 400)
SW = {i: swing(i, _tt) for i in range(4)}
HEATK = {i: np.cumsum(np.abs(np.diff(SW[i], prepend=SW[i][0]))) for i in range(4)}
HMAX = max(h[-1] for h in HEATK.values()) or 1.0
print('hip swing max deg', {i: round(float(SW[i].max()), 1) for i in range(4)})

# ---------------- overlays ----------------
st0 = sh.starts(); shot_t = [s / 30 for s in st0]
ICE = (120, 210, 255); RED = (255, 92, 80); WH = (255, 255, 255); AMB = (255, 196, 70)

def caption(img, text, t, t0, t1, y=1160, size=76, hl=None):
    if window(t, t0, t1, 0.12) <= 0: return
    C.caption(img, text, y=y, size=size, t=t - t0, hl=hl)
def splash(v, i, ts):
    dt = ts - TSPLASH
    if dt < 0 or dt > 1.6: return
    rng = np.random.default_rng(7)
    for k in range(130):
        a = rng.uniform(0, 2 * math.pi); sp = rng.uniform(0.6, 2.6); up = rng.uniform(1.5, 4.2)
        p = PSPLASH + [math.cos(a) * sp * dt * 0.6, math.sin(a) * sp * dt * 0.6, max(0.0, up * dt - 4.9 * dt * dt)]
        u = sh.pz(i, [p])[0]; rad = rng.uniform(8, 24) * (1 - dt / 1.6) + 3
        v.circle(tuple(u), rad, (238, 246, 255), 0.85 * (1 - dt / 1.6), fill=True)
    ring = sh.pz(i, [PSPLASH + [0.9 * dt + 0.2, 0, 0], PSPLASH])
    rr0 = abs(ring[0][0] - ring[1][0])
    v.c.save(); v.c.translate(*ring[1]); v.c.scale(1, 0.3); v.circle((0, 0), rr0 * 0.8, (245, 250, 255), 0.5 * (1 - dt / 1.6), fill=True); v.c.restore()
    rr = abs(ring[0][0] - ring[1][0])
    v.c.save(); v.c.translate(*ring[1]); v.c.scale(1, 0.28); v.circle((0, 0), rr, (230, 240, 255), 0.7 * (1 - dt / 1.6), w=5); v.c.restore()


def label(v, i, p3, text, side, a, col=WH, dy=0):
    u = sh.pz(i, [p3])[0]; y2 = min(max(u[1] + dy, 420), 1700)
    w = v.text_w(text, 36, 'ExtraBold') + 28
    x0 = 46 if side < 0 else 1080 - 46 - w; xe = x0 + w if side < 0 else x0
    v.line([tuple(u), (xe, y2)], col, 4, a); v.circle(tuple(u), 9, col, a, fill=True)
    IP.pill(v, text, x0, y2, 36, col, a, 'lm')

def draw(i, sh):
    k, s, j, ts = sh.frame_info(i); t = i / 30; tl = t - shot_t[k]
    img = sh.base(i)
    v = Vec()
    if k == 1: splash(v, i, ts)
    if k == 3:
        b = tl / BEAT
        label(v, i, HW + AXW * 0.0, '38 friction disks', -1, fade_in(b, 1.0, 0.5), AMB, dy=-120)
        label(v, i, body_w(IG.hub_point(LEG) - IG._frame(LEG)[0] * 0.03 + IG._frame(LEG)[1] * 0.03 + np.array([0, 0, 0.012])), 'servo sets the squeeze', 1, fade_in(b, 3.0, 0.5), (120, 160, 255), dy=-200)
        label(v, i, HW + AXW * 0.026, 'spring resets the leg', 1, fade_in(b, 5.0, 0.5), (220, 226, 236), dy=60)
        label(v, i, leg_w(LEG, f_), 'two steel spines', -1, fade_in(b, 7.0, 0.5), ICE, dy=0)
    if k == 4: IP.panel_squeeze(v, tl, fade_in(tl, 0.0, 0.3))
    if k == 5: IP.panel_drop(v, tl, fade_in(tl, 0.0, 0.3), slow=0.2)
    if k == 6:
        d = ts - TCD; a = fade_in(tl, 0.35)
        for li in range(4):
            hk = float(np.interp(ts, _tt, HEATK[li])) / 55.0   # absolute: ~55 deg of hip travel = full glow
            cool = float(np.clip(1 - (d - 0.6) / 1.5, 0.35, 1)) if d > 0.6 else 1.0
            g = min(1.0, hk * 1.4) * cool
            if g > 0.02:
                u = sh.pz(i, [TD[f'd0__leg_{li}'].pos([ts])[0]])[0]
                IP.heat_glow(v, u[0], u[1], 26, g, 1.0)
        push = np.clip(d / 0.05, 0, 1) * np.clip((TREV1 - TCD - d) / 0.1, 0, 1)
        ph = 0 if d < 0 else (1 if d < 0.22 else (2 if d < 0.42 else 3))
        kit.step_pills(v, ['Flare', 'Fold', 'Reverse', 'Bite'], ph, y=1490, a=a)
        if 0.02 < d < TREV1 - TCD:   # point at a prop while the sharp blades turn backwards
            ra = fade_in(d, 0.02, 0.06) * a
            rp = BD.pos([ts])[0] + BD.rot([ts])[0].apply(np.array(mr.rot[2][1][:3]))
            label(v, i, rp, 'props spin backwards', 1, ra, AMB, dy=-260)
        if push > 0:
            p = BD.pos([ts])[0]; tip = p - NRM * 0.55
            uv = sh.pz(i, [p - NRM * 0.08, tip]); v.arrow(tuple(uv[0]), tuple(uv[1]), (110, 200, 255), w=12, head=38, a=float(push))
    if k == 7: IP.panel_slope(v, tl, fade_in(tl, 0.0, 0.3))
    img = v.over(img)
    if k == 0: caption(img, 'Can a drone land on 60° ice?', t, 0.2, shot_t[1] - 0.05, y=1180, size=88, hl={'60°': ICE, 'ice': ICE})
    if k == 1:
        caption(img, 'Normal legs', t, shot_t[1] + 0.15, shot_t[1] + 1.9, y=1520, size=84, hl={'normal': RED})
        caption(img, 'Straight into the sea', t, shot_t[1] + 2.0, shot_t[2] - 0.05, y=1520, size=80, hl={'sea': RED})
    if k == 2: caption(img, 'Ice-Dart gear holds', t, shot_t[2] + 0.1, shot_t[3] - 0.05, y=1180, size=84, hl={'ice-dart': ICE})
    if k == 3: caption(img, 'Inside one leg', t, shot_t[3] + 0.1, shot_t[3] + 1.4, y=300, size=80, hl={'leg': AMB})
    if k == 6:
        caption(img, 'Hits the ice at 4.3 m/s (7x slow)', t, shot_t[6] + 0.1, shot_t[6] + 2.6, y=300, size=62, hl={'4.3 m/s': ICE})
        caption(img, 'Legs fold flat, motors reverse', t, shot_t[6] + 2.9, shot_t[6] + 5.4, y=300, size=64, hl={'reverse': AMB, 'flat': ICE})
        caption(img, 'Spines bite. It stays put', t, shot_t[6] + 5.7, shot_t[7] - 0.1, y=300, size=66, hl={'spines': ICE})
    if k == 8:
        a = fade_in(tl, 0.3, 0.35); v2 = Vec()
        kit.credit_card(v2, [('Ice-Dart landing gear', 50, WH), ('Isaac Tunney, Prof. Alexis Lussier Desbiens', 32, (220, 228, 238)),
                             ('Université de Sherbrooke, ArduPilot DevCon 2026', 30, (220, 228, 238)),
                             ('Flight: SITL + Gazebo. Gear physics and push: my model', 27, (170, 180, 195)),
                             ('Airframe: ArduMorph 10-inch quad', 27, (170, 180, 195))], y=1170, a=a, title='CREDIT', col=ICE)
        img = v2.over(img)
        caption(img, 'Held at 60°', t, shot_t[8] + 0.1, shot_t[8] + 2.0, y=560, size=86, hl={'60°': ICE})
    look.vignette(img, 0.3)
    return look.grain(img, t, 3.0)

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'check':
        kit.contact(sh, draw, [int(x) for x in sys.argv[2:]] or None); sys.exit()
    sh.compose(draw, workers=int(os.environ.get('WORKERS', 4)))
    # ---------------- audio: cold cinematic, D minor, 100 bpm ----------------
    dur = sh.n / 30
    s = Mu.Song(BPM, 'D', True)
    prog = [0, 5, 3, 4]
    strings = s.part('strings', 48, vol=86, rev=96, cho=30); celesta = s.part('celesta', 8, vol=78, pan=40, rev=100)
    pizz = s.part('pizz', 45, vol=82, pan=82, rev=60); horn = s.part('horn', 60, vol=88, rev=90)
    bass = s.part('bass', 43, vol=100, rev=40)
    dr = s.drums(Mu.KIT_ORCH, vol=110)
    bars = int(dur / (4 * BEAT)) + 2
    bt = [int(round(x / BEAT)) for x in shot_t]
    Mu.pads(strings, s, 0, bars, prog, center=60, vel=66)
    Mu.arp(celesta, s, 0, 4, prog, rate=0.5, pattern=(0, 2, 1, 2), octave=2, vel=62)
    Mu.arp(pizz, s, bt[1], 3, prog[1:] + prog[:1], rate=0.25, pattern=(0, 1, 2, 1), octave=0, vel=84)
    Mu.bassline(bass, s, bt[1], 3, [5, 3, 4], rhythm='x...x...x.x.x...', octave=-1, vel=96)
    dr.pattern(range(bt[1] // 4, bt[2] // 4 + 1), 16, {35: 'x.......x.......', 47: '......x.......x.'}, vel=96)
    s.cue(bt[2] - 2, 'riser', beats=2, amp=0.16)
    # explainer section: light, ticking, building bar by bar
    Mu.arp(celesta, s, bt[3], 4, prog, rate=0.5, pattern=(0, 1, 2, 3), octave=2, vel=56)
    Mu.arp(pizz, s, bt[4], 6, prog, rate=0.5, pattern=(0, 2), octave=0, vel=72)
    Mu.bassline(bass, s, bt[4], 6, prog, rhythm='x.......x.......', octave=-1, vel=84)
    dr.pattern(range(bt[5] // 4, bt[6] // 4), 16, {42: 'x.x.x.x.x.x.x.x.', 35: 'x.......x.......'}, vel=70)
    s.cue(bt[6] - 2, 'riser', beats=2, amp=0.12)
    Mu.arp(celesta, s, bt[6], 3, prog, rate=0.25, pattern=(0, 2, 1, 3), octave=2, vel=60)
    Mu.arp(pizz, s, bt[7], 3, prog, rate=0.5, pattern=(0, 2), octave=0, vel=74)
    dr.pattern(range(bt[7] // 4, bt[8] // 4), 16, {42: 'x.x.x.x.x.x.x.x.', 35: 'x.......x...x...', 38: '....x.......x...'}, vel=78)
    Mu.melody(horn, s, bt[8], [(0, 2, 0), (2, 1, 2), (3, 1, 4), (4, 3, 5), (7, 1, 4)], octave=0, vel=96)
    Mu.bassline(bass, s, bt[8], 2, [0, 5], rhythm='x.......x.......', octave=-1, vel=100)
    dr.pattern(range(bt[8] // 4, bt[8] // 4 + 2), 16, {35: 'x.......x.......', 57: 'x...............', 47: '..............x.'}, vel=104)
    s.cue(bt[8], 'impact', amp=0.5)
    mus = s.render(dur)

    # a few sound effects, each tied to something on screen
    SR = C.SR; tl = np.arange(int(dur * SR)) / SR
    def at(kk, sim_t):
        sg = sh.shots[kk].segs[0]; return shot_t[kk] + (sim_t - sg[0]) / sg[2]
    frame_ts = sh.all_ts()
    run_of = np.concatenate([np.full(s_.n, s_.run) for s_ in sh.shots])
    live = np.concatenate([np.full(s_.n, kk in (0, 1, 2, 6, 8)) for kk, s_ in enumerate(sh.shots)])
    def rpm(tt):
        fi = np.clip((tt * 30).astype(int), 0, len(frame_ts) - 1); ts_ = frame_ts[fi]; r_ = run_of[fi]
        tc = np.where(r_ == 'd', TDIS, TCR)
        revw = (r_ == 'd') & (ts_ > TDIS + 0.08) & (ts_ < TREV1)   # reversed push: a lower, rougher motor note
        return np.where((ts_ < tc) & live[fi], 0.9, np.where(revw & live[fi], 0.7, 0.0))
    mot = C.motor_audio(dur, rpm) * 0.42
    slow = (tl >= shot_t[6]) & (tl < shot_t[7]); mot[slow] *= 0.2
    fx = np.zeros_like(tl)
    fx += C.thud(dur, [at(1, TCR)], amp=0.5, seed=2)
    sc = np.random.default_rng(3).normal(0, 1, len(tl)); scrape = np.zeros_like(tl)
    w0, w1 = at(1, TCR + 0.05), at(1, TSPLASH); m = (tl > w0) & (tl < w1)
    scrape[m] = sc[m] * np.sin(np.pi * (tl[m] - w0) / max(w1 - w0, 1e-3)) * 0.09
    fx += scrape
    sp = np.zeros_like(tl); t0 = at(1, TSPLASH); m = (tl > t0) & (tl < t0 + 1.4)
    sp[m] = np.random.default_rng(5).normal(0, 1, m.sum()) * np.exp(-(tl[m] - t0) * 3.2) * 0.32
    fx += np.convolve(sp, np.ones(8) / 8, 'same')
    # servo whine while the horn turns in the squeeze explainer (0.6 s to 2.0 s in)
    t0 = shot_t[4] + 0.6; m = (tl > t0) & (tl < t0 + 1.4); u = (tl[m] - t0) / 1.4
    ph = 2 * np.pi * np.cumsum(520 + 260 * u) / SR
    fx[m] += (np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.15 * np.sign(np.sin(3 * ph))) * np.sin(np.pi * u) ** 0.5 * 0.035
    fx += C.thud(dur, [at(6, TCD)], amp=0.42, seed=4)
    fx += C.blip(dur, [at(6, TCD + 0.42)], f=1760, amp=0.12)
    mix = mus * 1.05 + np.c_[mot, mot] + np.c_[fx, fx]
    out = sim.W / 'out'; out.mkdir(exist_ok=True)
    sh.finish(mix, out / f'{NAME}.mp4'); print('done', out / f'{NAME}.mp4')
