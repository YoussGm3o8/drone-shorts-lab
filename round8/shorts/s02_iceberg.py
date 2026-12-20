"""Short 2: landing on a 60 degree iceberg. Rigid legs slide into the sea; Ice-Dart style gear (Universite de Sherbrooke,
3IIT, ArduPilot DevCon 2026) holds. Both flights are real SITL + Gazebo runs (fly.py iceberg rigid|dart)."""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import numpy as np
from scipy.spatial.transform import Rotation as Rot
import render as R, kit, look, looks, scenery as S, music as Mu, comp as C, sim
from kit import Shot, Vec, window, fade_in

NAME = 's02_iceberg'
TAN = math.tan(math.radians(60)); NRM = np.array([-math.sin(math.radians(60)), 0, 0.5])
def load(run): return {k: R.Track(v) for k, v in R.load_poses(f'{sim.W}/runs/{run}/poses.csv').items()}
TD, TR = load('ice_dart'), load('ice_rigid')
def contact(tr):
    b = tr['d0__base_link']; clr = b.p[:, 2] - TAN * b.p[:, 0]
    return b.t[np.flatnonzero((clr < 0.53) & (b.p[:, 0] > 0.5))[0]]
TCD, TCR = contact(TD), contact(TR)
BD, BR = TD['d0__base_link'], TR['d0__base_link']
PC = BD.pos([TCD + 2.0])[0]            # where the Ice-Dart frame comes to rest
iw = np.flatnonzero((BR.p[:, 2] < 0.0) & (BR.t > TCR))[0]; TSPLASH = BR.t[iw]; PSPLASH = BR.p[iw].copy(); PSPLASH[2] = 0.0
print('contact dart', round(TCD, 2), 'rigid', round(TCR, 2), 'splash', round(TSPLASH, 2), PSPLASH.round(2), 'rest', PC.round(2))

BPM = 100; BEAT = 60 / BPM
sh = kit.Short(NAME, 'arctic', hfov=0.85)
def P(B, ts, k=1): return kit.smooth(B.pos(ts), k)
def add(shot, run): shot.run = run; sh.add(shot); return shot

# 1 hook: the Ice-Dart frame drops toward the face, seen from the water line (6 beats, real time)
def c1(ts):
    p = P(BD, ts, 9); cam = kit.smooth(P(BD, ts, 41) + kit.ease_path((-2.4, -4.4, -0.9), (-1.5, -3.1, 0.1), len(ts)), 41); return cam, p + [0.25, 0, -0.25]
add(Shot([(TCD - 6 * BEAT - 0.25, TCD - 0.25, 1.0)], c1, zoom=1.2), 'd')
# 2 normal legs: side view that follows it down into the sea (8 beats)
def c2(ts):
    p = P(BR, ts, 9); pc = p.copy(); pc[:, 2] = np.maximum(pc[:, 2], 0.35)
    cam = kit.smooth(pc + kit.ease_path((-0.5, 2.3, 0.45), (-1.1, 2.9, 0.75), len(ts)), 45); cam[:, 2] = np.maximum(cam[:, 2], 0.8)
    tg = np.where((ts > TSPLASH - 0.15)[:, None], PSPLASH + [0, 0, 0.3], pc)
    return cam, kit.smooth(tg, 25)
add(Shot([(TCR - 1.2, TCR - 1.2 + 8 * BEAT, 1.0)], c2, zoom=1.15), 'r')
# 3 name card: approach from behind (4 beats)
def c3(ts):
    p = P(BD, ts, 31); cam = kit.smooth(p + kit.ease_path((-2.6, -1.8, 0.9), (-1.9, -1.2, 0.6), len(ts)), 45); return cam, p + [0.6, 0, 0]
add(Shot([(TCD - 4.6, TCD - 4.6 + 4 * BEAT, 1.0)], c3, zoom=1.0), 'd')
# 4 explainer: touchdown at 0.15x, close side view (16 beats)
SL = 0.15; T4 = TCD - 0.22
def c4(ts):
    p = P(BD, ts, 9); cam = np.repeat([PC + [-0.35, 1.45, 0.22]], len(ts), 0); return cam, kit.smooth(p * 0.7 + PC * 0.3, 15)
add(Shot([(T4, T4 + 16 * BEAT * SL, SL)], c4, zoom=1.0), 'd')
# 5 hero: orbit the perched frame, pull out wide (8 beats)
def c5(ts):
    n = len(ts); a = np.linspace(math.radians(205), math.radians(245), n); s = np.linspace(0, 1, n); s = s * s * (3 - 2 * s)
    r = 2.0 + 6.0 * s; h = 0.25 + 2.2 * s
    cam = PC + np.c_[r * np.cos(a), r * np.sin(a), h]; return cam, PC + np.c_[np.zeros(n), np.zeros(n), -0.9 * s]
add(Shot([(TCD + 1.3, TCD + 1.3 + 8 * BEAT, 1.0)], c5, zoom=1.0), 'd')
print('frames', sh.n, 'secs', round(sh.n / 30, 1))

# ---------------- world ----------------
bergs = ''.join(S.iceberg(f'berg{i}', x, y, r, h, 40 + i, yaw) for i, (x, y, r, h, yaw) in enumerate([
    (-60, 55, 14, 9, 0.3), (-140, -40, 26, 16, 1.0), (40, 120, 30, 22, 2.1), (-220, 160, 40, 26, 0.6), (160, -110, 34, 18, 1.7),
    (-90, -150, 18, 11, 2.6), (90, 40, 10, 6, 0.9), (-30, -70, 9, 5, 1.3)]))
mount = S.terrain('arctic_mtn', seed=21, r_flat=380, r_out=2200, hmax=230, tex=S.make_tex('rock_snow.png'), uv=90)
scene = S.iceberg_main(60) + bergs + mount + S.floe('floe', -10, 0, 4, 4) + S.floe('floe2', -16, 6, 3, 5, z=0.25)
sh.scene = scene; sh.ground_xml = S.sea()

# ---------------- drones: ArduMorph 10-inch quad + recorded legs ----------------
mr = looks.Multirotor('quad10', 'arctic')
LEG_L = 0.2; LEG_A = math.radians(25)
def leg_model(name, i, spines):
    sx, sy = [(1, 1), (1, -1), (-1, 1), (-1, -1)][i]
    r = np.array([sx, sy, 0]) / math.sqrt(2); f = r * LEG_L * math.sin(LEG_A) - np.array([0, 0, 1.0]) * LEG_L * math.cos(LEG_A)
    d = f / np.linalg.norm(f); rot = Rot.align_vectors([d], [[0, 0, 1]])[0]; rpy = rot.as_euler('xyz'); c = f / 2
    rp = ' '.join(f'{v:.4f}' for v in rpy)
    vis = (f'<visual name="tube"><pose>{c[0]:.4f} {c[1]:.4f} {c[2]:.4f} {rp}</pose><geometry><cylinder><radius>0.006</radius><length>{LEG_L:.3f}</length></cylinder></geometry>'
           f'{sim.mat((0.06, 0.06, 0.07), rough=0.35, spec=0.6)}</visual>'
           f'<visual name="hub"><pose>0 0 0 {rp}</pose><geometry><cylinder><radius>0.016</radius><length>0.03</length></cylinder></geometry>{sim.mat((0.85, 0.45, 0.08), rough=0.4, metal=0.5, spec=0.6)}</visual>'
           f'<visual name="foot"><pose>{f[0]:.4f} {f[1]:.4f} {f[2]:.4f} 0 0 0</pose><geometry><sphere><radius>0.012</radius></sphere></geometry>{sim.mat((0.15, 0.15, 0.16), rough=0.4)}</visual>')
    if spines:
        for k in range(5):
            a = k * 2 * math.pi / 5; o = f + np.array([0.008 * math.cos(a), 0.008 * math.sin(a), -0.012])
            vis += (f'<visual name="sp{k}"><pose>{o[0]:.4f} {o[1]:.4f} {o[2]:.4f} {0.5 * math.sin(a):.3f} {-0.5 * math.cos(a):.3f} 0</pose><geometry><cylinder><radius>0.0016</radius><length>0.016</length></cylinder></geometry>'
                    f'{sim.mat((0.8, 0.82, 0.85), rough=0.2, metal=0.9, spec=0.9)}</visual>')
    return f'<model name="{name}"><static>false</static><link name="l"><gravity>false</gravity>{vis}</link></model>'

models = mr.models('d0') + mr.models('r0') + [leg_model(f'd0__leg_{i}', i, True) for i in range(4)] + [leg_model(f'r0__leg_{i}', i, False) for i in range(4)]
HIDE = np.array([0.0, 0.0, -300.0])
ents = {}
for dst, tr, run in (('d0', TD, 'd'), ('r0', TR, 'r')):
    ts = np.concatenate([s.ts for s in sh.shots]); on = np.concatenate([np.full(s.n, s.run == run) for s in sh.shots])
    b = tr['d0__base_link']; Pb = b.pos(ts); Rb = b.rot(ts)
    srv = Pb[:, 2] > -0.6
    spin = np.array([t_ < (TCD if run == 'd' else TCR) for t_ in ts])
    e = mr.entries(tr, 'd0', dst, ts, spinning=spin, rate=1.0)
    for i in range(4):
        L = tr[f'd0__leg_{i}']; q = L.rot(ts).as_quat(); e[f'{dst}__leg_{i}'] = (L.pos(ts), np.c_[q[:, 3], q[:, :3]])
    for k, (Pk, Qk) in e.items(): ents[k] = (np.where((on & srv)[:, None], Pk, HIDE), Qk)
sh.render(models, ents)
sh.render_mask(models, ents)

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

def slope_mark(v, i, a):
    """60 degree marker drawn on the face at the landing spot."""
    o = np.array([0.0, 0.0, 0.0]); up = o + np.array([2.2, 0, 2.2 * TAN]); fl = o + np.array([2.2, 0, 0])
    uv = sh.pz(i, [o, up, fl])
    v.line([tuple(uv[1]), tuple(uv[0]), tuple(uv[2])], WH, 6, 0.85 * a)
    v.text('60°', uv[2][0] - 10, uv[2][1] - 70, 64, WH, a, 'ExtraBold', stroke=7)

def absorber_card(v, a, comp, push, bite):
    """cutaway of one leg: friction disc at the hip, torsion spring, spine foot. comp in 0..1."""
    x0, y0, w, h = 60, 190, 520, 500
    v.rrect(x0, y0, w, h, 30, (10, 14, 22), 0.84 * a)
    v.text('INSIDE ONE LEG', x0 + 32, y0 + 34, 32, AMB, a, 'ExtraBold')
    hx, hy = x0 + 190, y0 + 200
    ang = math.radians(28 + 34 * comp)
    fx, fy = hx + 250 * math.sin(ang), hy + 250 * math.cos(ang)
    v.line([(hx, hy), (fx, fy)], (200, 206, 216), 14, a)
    v.circle((hx, hy), 52, (255, 140, 40), a, fill=True); v.circle((hx, hy), 52, (255, 210, 150), a, w=4)
    for k in range(12):
        q = k * math.pi / 6 + comp * 3.0
        v.line([(hx + 28 * math.cos(q), hy + 28 * math.sin(q)), (hx + 46 * math.cos(q), hy + 46 * math.sin(q))], (120, 60, 20), 4, a)
    pts = [(hx + (8 + 0.75 * k) * math.cos(k * 0.5 + comp * 2), hy + (8 + 0.75 * k) * math.sin(k * 0.5 + comp * 2)) for k in range(34)]
    v.line(pts, (240, 244, 250), 3, a)
    v.circle((fx, fy), 16, (40, 44, 52), a, fill=True)
    for k in range(5):
        q = math.radians(50 + 20 * k); L = 30 if bite else 16
        v.line([(fx, fy), (fx + L * math.cos(q), fy + L * math.sin(q))], ICE if bite else (190, 196, 206), 4, a)
    v.text('friction disc + spring', x0 + 32, y0 + 88, 30, WH, a, 'Bold')
    v.text('steel spines', fx - 230, fy - 14, 30, ICE if bite else WH, a, 'Bold')
    if push:
        v.arrow((x0 + 70, y0 + 470), (x0 + 70, y0 + 370), (110, 200, 255), w=10, head=26, a=a * push)
        v.text('reverse thrust', x0 + 100, y0 + 440, 28, (140, 215, 255), a * push, 'Bold')

def draw(i, sh):
    k, s, j, ts = sh.frame_info(i); t = i / 30; tl = t - shot_t[k]
    img = sh.base(i)
    v = Vec()
    if k == 0:
        pass
    if k == 1:
        splash(v, i, ts)
    if k == 3:
        d = ts - TCD
        comp = np.clip(d / 0.18, 0, 1) * np.clip(1 - (d - 0.5) / 0.6, 0.25, 1) if d > 0 else 0.0
        push = np.clip((d - 0.38) / 0.06, 0, 1) * np.clip((1.9 - d) / 0.1, 0, 1)
        bite = d > 0.62
        ph = 0 if d < 0.36 else (1 if d < 0.62 else 2)
        a = fade_in(tl, 0.35)
        absorber_card(v, a, float(comp), float(push), bite)
        kit.step_pills(v, ['Absorb', 'Push in', 'Grip'], ph if d > -0.02 else -1, y=1490, a=a)
        if push > 0:
            p = BD.pos([ts])[0]; tip = p - NRM * 0.55
            uv = sh.pz(i, [p - NRM * 0.08, tip]); v.arrow(tuple(uv[0]), tuple(uv[1]), (110, 200, 255), w=12, head=38, a=float(push))
    img = v.over(img)
    if k == 0: caption(img, 'Can a drone land on 60° ice?', t, 0.2, shot_t[1] - 0.05, y=1180, size=88, hl={'60°': ICE, 'ice': ICE})
    if k == 1:
        caption(img, 'Normal legs', t, shot_t[1] + 0.15, shot_t[1] + 1.9, y=1520, size=84, hl={'normal': RED})
        caption(img, 'Straight into the sea', t, shot_t[1] + 2.0, shot_t[2] - 0.05, y=1520, size=80, hl={'sea': RED})
    if k == 2: caption(img, 'Ice-Dart gear does this', t, shot_t[2] + 0.1, shot_t[3] + 0.3, y=1180, size=80, hl={'ice-dart': ICE})
    if k == 4:
        a = fade_in(tl, 0.3, 0.35); v2 = Vec()
        kit.credit_card(v2, [('Ice-Dart landing gear', 50, WH), ('Isaac Tunney, John Bass, Prof. Alex Debier', 32, (220, 228, 238)),
                             ('3IIT, Université de Sherbrooke, ArduPilot DevCon 2026', 30, (220, 228, 238)),
                             ('Recreated in SITL + Gazebo. Spines simulated as a lock on contact', 27, (170, 180, 195)),
                             ('Airframe: ArduMorph 10-inch quad', 27, (170, 180, 195))], y=1170, a=a, title='CREDIT', col=ICE)
        img = v2.over(img)
        caption(img, 'Held at 60°', t, shot_t[4] + 0.1, shot_t[4] + 2.0, y=560, size=86, hl={'60°': ICE})
    look.vignette(img, 0.3)
    return look.grain(img, t, 3.0)

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'check':
        kit.contact(sh, draw, [int(x) for x in sys.argv[2:]] or None); sys.exit()
    sh.compose(draw, workers=int(os.environ.get('WORKERS', 4)))

    # ---------------- audio: cold cinematic, D minor, 100 bpm ----------------
    dur = sh.n / 30
    s = Mu.Song(BPM, 'D', True)
    prog = [0, 5, 3, 4]          # i VI iv v
    strings = s.part('strings', 48, vol=86, rev=96, cho=30); celesta = s.part('celesta', 8, vol=78, pan=40, rev=100)
    pizz = s.part('pizz', 45, vol=82, pan=82, rev=60); horn = s.part('horn', 60, vol=88, rev=90)
    bass = s.part('bass', 43, vol=100, rev=40)   # contrabass
    dr = s.drums(Mu.KIT_ORCH, vol=110)
    bars = int(dur / (4 * BEAT)) + 2
    Mu.pads(strings, s, 0, bars, prog, center=60, vel=66)
    Mu.arp(celesta, s, 0, 4, prog, rate=0.5, pattern=(0, 2, 1, 2), octave=2, vel=62)        # glassy opening
    b_slide = int(round(shot_t[1] / BEAT)); b_name = int(round(shot_t[2] / BEAT)); b_ex = int(round(shot_t[3] / BEAT)); b_hero = int(round(shot_t[4] / BEAT))
    Mu.arp(pizz, s, b_slide, 3, prog[1:] + prog[:1], rate=0.25, pattern=(0, 1, 2, 1), octave=0, vel=84)     # tension under the slide
    Mu.bassline(bass, s, b_slide, 3, [5, 3, 4], rhythm='x...x...x.x.x...', octave=-1, vel=96)
    dr.pattern(range(b_slide // 4, b_name // 4 + 1), 16, {35: 'x.......x.......', 47: '......x.......x.'}, vel=96)
    s.cue(b_name - 2, 'riser', beats=2, amp=0.16)
    Mu.arp(celesta, s, b_ex, 4, prog, rate=0.5, pattern=(0, 1, 2, 3), octave=2, vel=58)     # explainer: light, ticking
    Mu.arp(pizz, s, b_ex, 4, prog, rate=0.5, pattern=(0, 2), octave=0, vel=70)
    Mu.melody(horn, s, b_hero, [(0, 2, 0), (2, 1, 2), (3, 1, 4), (4, 3, 5), (7, 1, 4)], octave=0, vel=96)        # theme on the hero shot
    Mu.bassline(bass, s, b_hero, 2, [0, 5], rhythm='x.......x.......', octave=-1, vel=100)
    dr.pattern(range(b_hero // 4, b_hero // 4 + 2), 16, {35: 'x.......x.......', 57: 'x...............', 47: '..............x.'}, vel=104)
    s.cue(b_hero, 'impact', amp=0.5)
    mus = s.render(dur)

    # sound effects, each tied to something on screen
    SR = C.SR; tl = np.arange(int(dur * SR)) / SR
    def at(kk, sim_t):   # video time of a sim time inside shot kk
        sg = sh.shots[kk].segs[0]; return shot_t[kk] + (sim_t - sg[0]) / sg[2]
    frame_ts = sh.all_ts()
    run_of = np.concatenate([np.full(s_.n, s_.run) for s_ in sh.shots])
    def rpm(tt):
        fi = np.clip((tt * 30).astype(int), 0, len(frame_ts) - 1); ts_ = frame_ts[fi]; r_ = run_of[fi]
        tc = np.where(r_ == 'd', TCD, TCR); return np.where(ts_ < tc, 0.9, 0.0)
    mot = C.motor_audio(dur, rpm) * 0.42
    slow = np.zeros_like(tl); slow[(tl >= shot_t[3]) & (tl < shot_t[4])] = 1; mot *= (1 - 0.8 * slow)
    hero = tl >= shot_t[4]; mot[hero] = 0
    fx = np.zeros_like(tl)
    fx += C.thud(dur, [at(1, TCR)], amp=0.5, seed=2)                         # rigid legs hit the ice
    sc = np.random.default_rng(3).normal(0, 1, len(tl)); scrape = np.zeros_like(tl)   # slide
    w0, w1 = at(1, TCR + 0.05), at(1, TSPLASH); m = (tl > w0) & (tl < w1)
    scrape[m] = sc[m] * np.sin(np.pi * (tl[m] - w0) / max(w1 - w0, 1e-3)) * 0.09
    fx += scrape
    sp = np.zeros_like(tl); t0 = at(1, TSPLASH); m = (tl > t0) & (tl < t0 + 1.4)          # splash: filtered noise burst
    sp[m] = np.random.default_rng(5).normal(0, 1, m.sum()) * np.exp(-(tl[m] - t0) * 3.2) * 0.32
    fx += np.convolve(sp, np.ones(8) / 8, 'same')
    fx += C.thud(dur, [at(3, TCD)], amp=0.42, seed=4)                        # slow-mo touchdown
    fx += C.blip(dur, [at(3, TCD + 0.62)], f=1760, amp=0.12)                 # spines lock
    mix = mus * 1.05 + np.c_[mot, mot] + np.c_[fx, fx]
    out = sim.W / 'out'; out.mkdir(exist_ok=True)
    sh.finish(mix, out / f'{NAME}.mp4'); print('done', out / f'{NAME}.mp4')
