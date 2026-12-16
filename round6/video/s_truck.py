import sys, os, json, math; ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.path.insert(0, os.path.join(ROOT, 'lib'))
import numpy as np, render as R, logs as L, comp as C, sim
from PIL import Image
from pathlib import Path
stage = sys.argv[1] if len(sys.argv) > 1 else 'all'
HF = 0.85
P = R.load_poses(f'{ROOT}/runs/truck_track/poses.csv'); tr = {k: R.Track(v) for k, v in P.items()}
SEG = [(74.0, 80.0, 1.5), (80.0, 83.0, 1.0), (83.0, 89.0, 1.5), (89.0, 90.6, 0.4), (90.6, 93.0, 1.0)]
ts, starts = R.timewarp(SEG)
ents = R.drone_entries(tr, 'd0', 'd0', ts)
T = tr['truck__l']; ents['truck__l'] = (T.pos(ts), T.quat_wxyz(ts))
d = tr['d0__base_link'].pos(ts); pad = T.pos(ts) + [-1.2, 0, 1.25]
k1 = np.clip((ts - 81.0) / 2.0, 0, 1)[:, None]; k2 = np.clip((ts - 88.8) / 1.6, 0, 1)[:, None]
k1 = k1 * k1 * (3 - 2 * k1); k2 = k2 * k2 * (3 - 2 * k2)
off = (1 - k1) * np.array([1.3, -1.8, 0.35]) + k1 * ((1 - k2) * np.array([1.5, -2.3, 1.2]) + k2 * np.array([2.6, -3.4, 1.3]))
ds = R.smooth_cam(d, 15)
cam = ds + off
aim = R.smooth_cam(d - (1 - k1) * np.array([0.3, 0, 0.15]) - k1 * ((1 - k2) * np.array([0.2, 0, 0.9]) + k2 * np.array([0.4, 0, 0.7])), 7)
# opening: fixed camera ahead of the waiting drone, looking back down the road at the truck coming
k0 = np.clip((ts - 80.3) / 2.6, 0, 1)[:, None]; k0 = k0 * k0 * (3 - 2 * k0)
cam0 = ds + np.array([2.9, -1.1, 0.55])
aim0 = R.smooth_cam(0.72 * d + 0.28 * (T.pos(ts) + np.array([0, 0, 1.5])), 9)
cam = (1 - k0) * cam0 + k0 * cam; aim = (1 - k0) * aim0 + k0 * aim
q = np.array([R.look_at(c, g) for c, g in zip(cam, aim)]); ents['cam'] = (cam, q)
models = R.drone_models('d0') + [sim.truck('truck__l', 0, 0)]
rng = np.random.default_rng(7)
road_trees = [(float(x), float(s * rng.uniform(13, 30))) for x in np.arange(-140, 200, 11) for s in (-1, 1) if rng.random() < 0.7]
road_trees = [(x + rng.uniform(-3, 3), y) for x, y in road_trees if not (-25 < y < -5)]  # keep camera side clear near road
scene = (sim.road(700) + R.treeline(6, r0=150, r1=230, n=90) + R.scatter_trees(road_trees, seed=8, prefix='rt')
         + R.house('h1', 60, 34, yaw=0.1) + R.house('h2', -40, 38, w=12, d=9, h=7, col=(0.78, 0.8, 0.84), roof=(0.25, 0.27, 0.3)) + R.house('h3', 140, -45, yaw=0.4))
if stage in ('all', 'render'):
    if not (os.path.exists(f'{ROOT}/renders/truck/done.json') and stage != 'render'):
        w = R.render_world(scene, models, cam_hfov=HF)
        fr = R.render('truck', w, ents, len(ts))
        json.dump([str(f) for f in fr], open(f'{ROOT}/renders/truck/done.json', 'w'))
if stage in ('all', 'comp'):
    out = Path(f'{ROOT}/out/truck'); out.mkdir(parents=True, exist_ok=True)
    for f in out.glob('*.jpg'): f.unlink()
    fr = json.load(open(f'{ROOT}/renders/truck/done.json'))
    D = tr['d0__base_link']
    def vel(tk, t): return float(np.linalg.norm((tk.pos(t + 0.05) - tk.pos(t - 0.05))[:2]) / 0.1)
    zz = D.pos(np.arange(85, 92, 0.01))[:, 2]; ttd = 85 + 0.01 * np.argmax(zz < zz.min() + 0.01)   # touchdown: z reaches bed
    gap_td = float(D.pos(ttd)[0] - (T.pos(ttd)[0] - 1.2))
    desc = -(D.pos(88.5)[2] - D.pos(84.5)[2]) / 4.0
    vt = vel(T, 86); facts = dict(touchdown=ttd, gap_td=gap_td, descent=desc, truck_kmh=vt * 3.6)
    print(json.dumps(facts)); json.dump(facts, open(out / 'facts.json', 'w'))
    n = len(fr); NE = int(2.6 * C.FPS); total = n + NE; aud = []
    for i in range(total):
        j = min(i, n - 1); t = ts[j]
        img = C.grade(Image.open(fr[j])); C.vignette(img, 0.3); C.badge(img)
        sp = [s for a, b, s in SEG if a <= t < b + 1e-9][0] if i < n else 1.0
        p = D.pos(t); padp = T.pos(t)[0] - 1.2; gap = math.hypot(p[0] - padp, p[1]); hb = p[2] - 1.45
        if i < n:
            C.tag(img, {1.0: '1x', 1.5: '1.5x', 0.4: 'SLOW 0.4x'}[sp])
            if t < 77.5: C.caption(img, f'Land on a truck at {vt * 3.6:.0f} km/h?', t=i / C.FPS, hl={f'{vt * 3.6:.0f}': C.YEL, 'km/h?': C.YEL, 'truck': C.RED})
            elif t < 81.2: C.caption(img, 'It gets the truck\'s position 50x a second', t=(t - 77.5) / 0.4, hl={'50x': C.YEL})
            elif t < 84: C.caption(img, 'Match its speed first', t=(t - 81.2) / 0.4, hl={'speed': C.GRN})
            elif t < ttd - 0.3: C.caption(img, f'Then come down at {desc:.1f} m/s', t=(t - 84) / 0.6, hl={f'{desc:.1f}': C.YEL, 'm/s': C.YEL})
            else: C.caption(img, f'Touchdown. {abs(gap_td) * 100:.0f} cm off center.', t=(t - ttd + 0.3) / 0.4, hl={f'{abs(gap_td) * 100:.0f}': C.GRN, 'cm': C.GRN, 'touchdown.': C.GRN})
            if t < 82.5: st_, col = 'MEETING THE TRUCK', C.BLU
            elif t < 84: st_, col = 'MATCHING SPEED', C.ORG
            elif t < ttd: st_, col = 'DESCENDING', C.YEL
            else: st_, col = 'LANDED · MOTORS OFF', C.GRN
            C.pill(img, st_, C.W / 2, 330, bg=col, fg=(12, 12, 16))
            C.panel(img, 60, 1300, 'ON THE TRUCK', C.YEL, [('TRUCK', f'{vel(T, t) * 3.6:.0f} km/h', None), ('DRONE', f'{vel(D, t) * 3.6:.0f} km/h', None), ('GAP', f'{gap:.1f} m', C.GRN if gap < 0.6 else C.RED)], w=470)
        else:
            C.endcard(img, 'Next step: land it at night with only a camera', 'Setup in pinned comment')
        img.convert('RGB').save(out / f'{i:05d}.jpg', quality=93)
        on = 1.0 if (t < ttd and i < n) else 0.0
        aud.append((on * (0.85 + 0.1 * min(1, vel(D, t) / 8)), sp))
    dur = total / C.FPS; a = np.array(aud); tt = np.arange(total) / C.FPS
    mot = C.motor_audio(dur, lambda x: np.interp(x, tt, a[:, 0]) * np.interp(x, tt, np.where(a[:, 1] < 0.5, 0.6, 1)))
    # truck rumble
    rng2 = np.random.default_rng(4); nz = np.convolve(rng2.normal(0, 1, int(dur * C.SR)), np.ones(400) / 400, 'same') * 6
    tvol = np.interp(np.arange(len(nz)) / C.SR, tt, [min(1, vel(T, ts[min(k, n - 1)]) / 8) * (1 if k < n else 0) for k in range(total)])
    itd = np.argmin(np.abs(ts - ttd)) / C.FPS
    mix = mot + 0.12 * nz * tvol + C.thud(dur, [itd], 0.5) + C.blip(dur, [itd + 0.15], 990) + C.bed(dur, amp=0.12)
    C.write_wav(out / 'a.wav', mix); C.encode(out, out / 'a.wav', f'{ROOT}/out/truck.mp4')
    for nm, tt_ in (('a', 80), ('b', 86), ('c', ttd + 0.2)):
        Image.open(out / f'{int(np.argmin(np.abs(ts - tt_))):05d}.jpg').save(f'{ROOT}/out/truck_peek_{nm}.jpg')
    print('ok', dur)
