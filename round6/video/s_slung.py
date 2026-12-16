import sys, os, json, math; ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.path.insert(0, os.path.join(ROOT, 'lib'))
import numpy as np, render as R, comp as C, sim
from sim import mat
from PIL import Image, ImageDraw
from pathlib import Path
stage = sys.argv[1] if len(sys.argv) > 1 else 'all'
HF = 1.0; CW, CH = 1080, 650
WY = {'def': 262, 'agg': 930}
RUNS = {'def': 'slungH_def', 'agg': 'slungH_agg'}
TAU = (-1.2, 14.0); SPEED = 1.0
T0 = {}
def angle(tr, t):
    v = tr['d0__base_link'].pos(t) - tr['d0__load'].pos(t)
    return np.degrees(np.arctan2(np.linalg.norm(v[..., :2], axis=-1), v[..., 2]))
def plan(key):
    P = R.load_poses(f'{ROOT}/runs/{RUNS[key]}/poses.csv'); tr = {k: R.Track(v) for k, v in P.items()}
    tt = np.arange(50, 120, 0.01); T0[key] = float(tt[np.argmax(tr['d0__base_link'].pos(tt)[:, 0] > 0.5)])   # move start
    tau = TAU[0] + np.arange(int((TAU[1] - TAU[0]) / SPEED * C.FPS)) * SPEED / C.FPS
    ts = T0[key] + tau
    ents = R.drone_entries(tr, 'd0', 'd0', ts)
    for ln in ('line', 'load'): ents[f'd0__{ln}'] = (tr[f'd0__{ln}'].pos(ts), tr[f'd0__{ln}'].quat_wxyz(ts))
    d = tr['d0__base_link'].pos(ts); l = tr['d0__load'].pos(ts); ds = R.smooth_cam(d, 21)
    cam = ds + [0.0, -7.0, 0.5]; tgt = ds + [0.0, 0.0, -1.1]
    q = np.array([R.look_at(c, g) for c, g in zip(cam, tgt)]); ents['cam'] = (cam, q)
    return dict(tr=tr, ts=ts, tau=tau, ents=ents, ang=angle(tr, ts), x=d[:, 0])
X = {k: plan(k) for k in RUNS}
rope = R.generic_visual('d0__line', f'<visual name="v"><geometry><cylinder><radius>0.014</radius><length>3.0</length></cylinder></geometry>{mat((0.95, 0.72, 0.15), rough=0.6)}</visual>')
load = R.generic_visual('d0__load', f'<visual name="v"><geometry><box><size>0.26 0.26 0.22</size></box></geometry>{mat((0.72, 0.52, 0.32), rough=0.9)}</visual>'
                        f'<visual name="t"><pose>0 0 0.111 0 0 0</pose><geometry><box><size>0.27 0.06 0.002</size></box></geometry>{mat((0.85, 0.8, 0.7), rough=0.6)}</visual>')
models = R.drone_models('d0') + [rope, load]
H = 3.7
scene = R.scenery_default(21) + ''.join(sim.box(f'stand{i}', (0.7, 0.2, 0.06), (0, s * 0.28, H - 0.03, 0, 0, 0), (0.3, 0.32, 0.36), collide=False) + sim.box(f'pole{i}', (0.08, 0.08, H - 0.06), (0, s * 0.33, (H - 0.06) / 2, 0, 0, 0), (0.3, 0.32, 0.36), collide=False) for i, s in ((0, 1), (1, -1)))
if stage in ('all', 'render'):
    for k in RUNS:
        nm = f'slung_{k}'
        if os.path.exists(f'{ROOT}/renders/{nm}/done.json') and stage != 'render': continue
        w = R.render_world(scene, models, cam_hfov=HF, cw=CW, ch=CH)
        fr = R.render(nm, w, X[k]['ents'], len(X[k]['ts']))
        json.dump([str(f) for f in fr], open(f'{ROOT}/renders/{nm}/done.json', 'w'))
def facts():
    F = {}
    for k in RUNS:
        tr = X[k]['tr']; t0 = T0[k]
        t = np.arange(t0 - 1, t0 + 30, 0.02); x = tr['d0__base_link'].pos(t)[:, 0]; a = angle(tr, t)
        t1 = float(t[np.argmax(x > 34.5)]); mv = (t >= t0) & (t <= t1); af = t > t1
        v = np.abs(np.gradient(x, t)).max()
        late = np.where(a[af] > 10)[0]
        F[k] = dict(arrive=t1 - t0, vmax=float(v), move_max=float(a[mv].max()), move_max_tau=float(t[mv][a[mv].argmax()] - t0),
                    stop_max=float(a[af].max()), still10=float(t[af][late[-1]] - t1) if len(late) else 0.0)
    return F
if stage in ('all', 'comp', 'facts'):
    F = facts(); print(json.dumps(F, indent=1))
if stage in ('all', 'comp'):
    out = Path(f'{ROOT}/out/slung'); out.mkdir(parents=True, exist_ok=True)
    for f in out.glob('*.jpg'): f.unlink()
    json.dump(F, open(out / 'facts.json', 'w'))
    fr = {k: json.load(open(f'{ROOT}/renders/slung_{k}/done.json')) for k in RUNS}
    n = min(len(fr['def']), len(fr['agg'])); NE = int(2.6 * C.FPS); total = n + NE
    D, G = F['def'], F['agg']
    hold = {k: 0.0 for k in RUNS}
    for i in range(total):
        j = min(i, n - 1); tau = X['def']['tau'][j]
        img = Image.new('RGBA', (C.W, C.H), (12, 14, 18, 255))
        for k in RUNS:
            win = C.grade(Image.open(fr[k][j])).convert('RGBA')
            img.alpha_composite(win, (0, WY[k]))
        if i < n:
            C.badge(img)
            for k, col, lab in (('def', C.GRN, f"DEFAULT · {D['vmax']:.0f} m/s"), ('agg', C.RED, f"AGGRESSIVE · {G['vmax']:.0f} m/s")):
                a = float(X[k]['ang'][j]); hold[k] = max(hold[k], a) if tau >= 0 else 0.0
                C.panel(img, 36, WY[k] + 24, lab, col, [('SWING NOW', f'{a:.0f}°', C.RED if a > 40 else None), ('MAX', f'{hold[k]:.0f}°', None)], w=400)
            # captions sit on the divider
            if tau < 1.0: C.caption(img, 'Same drone. Same box. 3 m rope.', y=921, size=56, maxw=1040, t=tau + 1.2, hl={'3': C.YEL, 'm': C.YEL, 'rope.': C.YEL})
            elif tau < 3.4: C.caption(img, 'Top: default tune. Bottom: aggressive.', y=921, size=54, maxw=1040, t=(tau - 1.0) * 1.5, hl={'default': C.GRN, 'aggressive.': C.RED})
            elif tau < 7.5: C.caption(img, f"Aggressive: {G['move_max']:.0f}°. Over the top.", y=921, size=56, maxw=1040, t=(tau - 3.4) * 1.5, hl={f"{G['move_max']:.0f}°.": C.RED, 'Over': C.RED, 'top.': C.RED})
            elif tau < 10.0: C.caption(img, f"Default never passes {D['move_max']:.0f}°", y=921, size=56, maxw=1040, t=(tau - 7.5) * 1.5, hl={f"{D['move_max']:.0f}°": C.GRN})
            else: C.caption(img, f"Aggressive: still swinging {G['still10']:.0f} s later", y=921, size=54, maxw=1040, t=(tau - 10.0) * 1.5, hl={f"{G['still10']:.0f}": C.YEL, 's': C.YEL, 'later': C.YEL})
        else:
            C.endcard(img, 'Next step: teach it to damp the swing', 'Setup in pinned comment')
        img.convert('RGB').save(out / f'{i:05d}.jpg', quality=93)
    dur = total / C.FPS; tt = np.arange(total) / C.FPS
    mot = C.motor_audio(dur, lambda t: 0.7 + 0.15 * np.interp(t, tt[:n], np.clip(np.abs(np.gradient(X['def']['x'], 1 / C.FPS)) / 9, 0, 1)), gain_fn=lambda t: (t < n / C.FPS).astype(float))
    mix = mot + C.whoosh(dur, [(1.2 + D['move_max_tau']) - 0.2, (1.2 + D['arrive']) + 0.3], amp=0.35) + C.bed(dur, amp=0.12)
    C.write_wav(out / 'a.wav', mix)
    C.encode(out, out / 'a.wav', f'{ROOT}/out/slung.mp4')
    Image.open(out / f'{int((1.2 + D["move_max_tau"]) * C.FPS):05d}.jpg').save(f'{ROOT}/out/slung_peek.jpg')
    print('ok', dur)
