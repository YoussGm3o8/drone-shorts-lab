"""Short: the same drone with 0, 1.5 and 2.5 kg bolted under it (three real SITL flights shown side by side)."""
import sys, os, json, math; ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.path.insert(0, os.path.join(ROOT, 'lib'))
import numpy as np, render as R, comp as C, fx, vid, logs as L
from PIL import Image
from sim import mat
stage = sys.argv[1] if len(sys.argv) > 1 else 'all'
HF = 0.75; SUB = 1
RUNS = [('heavy_0', 0.0, -2.4, C.GRN), ('heavy_15', 1.5, 0.0, C.ORG), ('heavy_25', 2.5, 2.4, C.RED)]
SEGS = [(44.4, 54.0, 1.0), (54.0, 60.0, 2.0), (60.0, 72.0, 2.0), (72.0, 87.0, 3.0), (87.0, 95.5, 1.5)]
BODY = [(0.9, 0.9, 0.92), (0.95, 0.88, 0.75), (0.95, 0.8, 0.78)]

def spin_start(M):
    st, sv = L.series(M, 'SERVO_OUTPUT_RAW', 'servo1_raw', 'servo2_raw', 'servo3_raw', 'servo4_raw'); return st[np.argmax(sv.mean(1) > 1100)]

def plan(sub=SUB):
    ts, starts = vid.warp(SEGS, sub); ents = {}; D = []
    ref = None
    for k, (run, kg, dx, col) in enumerate(RUNS):
        tr = vid.tracks(run); M = vid.mav(run); off = vid.offset(tr, M) if kg < 2 else 0.0
        s0 = spin_start(M) + off
        if ref is None: ref = s0
        sh = s0 - ref                                    # align every run on its motor start
        tl = ts + sh
        e = R.drone_entries_props(tr, 'd0', f'd{k}', tl, vid.spin(M, tl, off))
        for name, (P, Q) in e.items(): P = P.copy(); P[:, 0] += dx * (P[:, 2] > -100); e[name] = (P, Q)
        ents.update(e)
        b = tr['d0__base_link']; P = b.pos(tl) + [dx, 0, 0]; rot = b.rot(tl)
        if kg > 0: ents[f'pl{k}'] = (P + rot.apply([0, 0, -0.15]), b.quat_wxyz(tl))
        st, sv = L.series(M, 'SERVO_OUTPUT_RAW', 'servo1_raw', 'servo2_raw', 'servo3_raw', 'servo4_raw')
        thr = np.clip((np.array([np.interp(tl - off, st, sv[:, i]) for i in range(4)]).T - 1000) / 950, 0, 1)
        D.append(dict(run=run, kg=kg, dx=dx, col=col, tr=tr, M=M, off=off, sh=sh, P=P, thr=thr, texts=L.texts(M)))
    # camera A: low and close on all three on the grass. camera B: side tracking shot from the west on the two that fly,
    # so the north dash runs across the frame and the lag and the sag read clearly. blend A -> B during the climb.
    tA = np.array([0.0, 0.0, -0.35]); cA = np.array([0.0, -7.6, 1.25])
    fl = R.smooth_cam(0.35 * D[0]['P'] + 0.65 * D[1]['P'], 45 * sub + 1)
    gap = np.linalg.norm((D[0]['P'] - D[1]['P'])[:, 1:], axis=1); gap = R.smooth_cam(np.c_[gap, gap, gap], 31 * sub + 1)[:, 0]
    tB = fl + [0, 0, -1.0]; cB = fl + np.c_[-(6.5 + 0.8 * gap), np.full(len(ts), -0.8), np.full(len(ts), 0.6)]
    w = np.array([C.ease((t - 53.0) / 3.0) for t in ts])[:, None]
    tgt = (1 - w) * tA + w * tB; cam = (1 - w) * cA + w * cB; cam[:, 2] = np.maximum(cam[:, 2], 0.9)
    q = np.array([R.look_at(c, g) for c, g in zip(cam, tgt)]); ents['cam'] = (cam, q)
    return dict(ts=ts, starts=starts, ents=ents, D=D, cam=cam, q=q)

def payload(name, s):
    strap = f'<visual name="s"><pose>0 0 {s*0.45} 0 0 0</pose><geometry><box><size>{s*1.02} 0.03 {s*0.95}</size></box></geometry>{mat((0.1,0.1,0.1))}</visual>'
    return R.generic_visual(name, f'<visual name="b"><geometry><box><size>{s} {s} {s*0.8}</size></box></geometry>{mat((0.95,0.55,0.1), rough=0.6)}</visual>{strap}')

def world():
    models = []
    for k, (run, kg, dx, col) in enumerate(RUNS):
        models += R.drone_models_props(f'd{k}', body=BODY[k])
        if kg > 0: models.append(payload(f'pl{k}', 0.16 if kg < 2 else 0.2))
    scene = R.scenery_default(3)
    return R.render_world(scene, models, cam_hfov=HF)

if stage in ('render', 'all'):
    X = plan(); vid.do_render('heavy', world(), X['ents'], len(X['ts']), force=stage == 'render')

if stage == 'facts':
    X = plan(1)
    for d in X['D']:
        z = d['P'][:, 2]; print(d['run'], 'max z', z.max().round(2), 'thr mean in hover', d['thr'][(X['ts'] > 56) & (X['ts'] < 60)].mean().round(2),
                               'max |x-dx| drift', np.abs(d['P'][:, 0] - d['dx'])[X['ts'] < 60].max().round(2))

if stage in ('comp', 'all'):
    X = plan(); D = X['D']; ts = X['ts']
    cp = vid.Comp('heavy_src', vid.do_render('heavy', None, None, 0), SUB); n = cp.n; NE = int(2.6 * C.FPS); total = n + NE; dur = total / C.FPS
    def sim_t(i): return ts[min(i, n - 1) * SUB]
    def outT(t): return int(np.argmin(np.abs(ts - t))) // SUB / C.FPS
    def spd(t):
        for a, b, s in SEGS:
            if a <= t < b: return s
        return 1.0
    # facts
    hov = [float(d['thr'][(ts > 56) & (ts < 60)].mean()) for d in D]
    drift = float(np.abs(D[1]['P'][:, 0] - D[1]['dx'])[(ts > 46) & (ts < 60)].max())
    sag = float(D[1]['P'][(ts > 86) & (ts < 88), 2].mean() - D[1]['P'][(ts > 88) & (ts < 95.5), 2].min())
    F = dict(hover_thr=hov, drift15=drift, sag15=sag); print(F)
    parts = fx.Particles(5)
    for i in range(0, n, 2):   # rotor wash dust under drones that sit on (or skim) the grass with motors hard on
        t = sim_t(i)
        for k, d in enumerate(D):
            j = i * SUB; p = d['P'][j]
            if d['kg'] > 2 and d['thr'][j].mean() > 0.55 and p[2] < 1.2:
                uv, ok = R.project(X['cam'][j], X['q'][j], [p[0], p[1], 0.05], HF)
                if ok[0]: parts.burst(i / C.FPS, uv[0][0], uv[0][1], 2, 'dust', (225, 215, 190), speed=380, life=1.0)
    def draw(i):
        if i >= n:
            img = vid.polish(cp.base(n - 1), i / C.FPS); C.endcard(img, 'Next step: how much can it really lift?'); return img
        j = i * SUB; t = sim_t(i); T = i / C.FPS
        img = vid.polish(cp.base(i), T); parts.draw(img, T)
        C.badge(img); s = spd(t); C.tag(img, '1x' if s == 1 else f'{s:g}x')
        # labels over each drone
        placed = []
        for k, d in sorted(enumerate(D), key=lambda kd: -np.linalg.norm(kd[1]['P'][j] - X['cam'][j])):   # far ones first, near ones win the spot
            uv, ok = R.project(X['cam'][j], X['q'][j], d['P'][j] + [0, 0, 0.45], HF); u, v = uv[0]
            if ok[0] and 60 < u < 1020 and 380 < v < 1070:
                for pu, pv in placed:
                    if abs(pu - u) < 190 and abs(pv - v) < 56: v = pv - 60       # stack instead of overlapping
                placed.append((u, v))
                C.pill(img, 'no load' if d['kg'] == 0 else f'+{d["kg"]:g} kg', u, v, bg=d['col'], fg=(15, 15, 15), size=32, pad=(18, 9))
        # throttle bars
        C.rrect(img, (60, 1290, 1020, 1290 + 60 + 3 * 64), 22, (14, 16, 22, 205))
        from PIL import ImageDraw
        dr = ImageDraw.Draw(img); dr.text((84, 1306), 'MOTOR OUTPUT', font=C.font(30, 'ExtraBold'), fill=C.WHT)
        for k, d in enumerate(D):
            y = 1360 + k * 64; th = float(d['thr'][j].mean()); mx = float(d['thr'][j].max())
            lab = 'no load' if d['kg'] == 0 else f'+{d["kg"]:g} kg'
            dr.text((84, y + 6), lab, font=C.font(28, 'SemiBold'), fill=(200, 204, 212))
            C.rrect(img, (260, y + 12, 860, y + 36), 12, (60, 64, 74, 255))
            C.rrect(img, (260, y + 12, 260 + 600 * th, y + 36), 12, (C.RED if mx > 0.97 else d['col']) + (255,))
            dr = ImageDraw.Draw(img); dr.text((990, y + 4), f'{th * 100:.0f}%', font=C.font(32, 'ExtraBold'), fill=C.RED if mx > 0.97 else C.WHT, anchor='ra')
        # story captions
        def cap(txt, t0, hl): C.caption(img, txt, y=1160, t=T - outT(t0), hl=hl)
        if t < 47.0: cap('Same drone. More weight each time.', 44.4, {'more': C.YEL, 'weight': C.YEL})
        elif t < 50.5: cap('No load: it just goes', 47.0, {'goes': C.GRN})
        elif t < 53.6: cap(f'+2.5 kg: motors maxed. It never leaves the grass', 50.5, {'maxed.': C.RED, 'never': C.RED})
        elif t < 72: cap(f'+1.5 kg flies, but wanders {drift:.0f} m and lags behind', 53.6, {f'{drift:.0f}': C.ORG, 'm': C.ORG, 'lags': C.ORG})
        elif t < 87: cap(f'Hover needs {hov[1] * 100:.0f}% vs {hov[0] * 100:.0f}%. Nothing left for a gust', 72,
                         {f'{hov[1] * 100:.0f}%': C.ORG, f'{hov[0] * 100:.0f}%.': C.GRN, 'gust': C.RED})
        else: cap(f'One slow turn and it sinks {sag:.1f} m', 87, {f'{sag:.1f}': C.RED, 'm': C.RED, 'sinks': C.RED})
        # the autopilot's own warning, shown when it fires
        for tb, txt in D[1]['texts'] + D[2]['texts']:
            if 'Thrust' in txt:
                tw = tb + D[1]['off']
                if 0 <= t - tw < 2.5: C.pill(img, 'AUTOPILOT: POTENTIAL THRUST LOSS', C.W / 2, 330, bg=C.RED, size=34)
        return img
    comp = vid.Comp('heavy', [], 1)
    for f in comp.out.glob('*.jpg'): f.unlink()
    for i in range(total): draw(i).convert('RGB').save(comp.out / f'{i:05d}.jpg', quality=93)
    tt = np.arange(total) / C.FPS
    mot = np.zeros(int(dur * C.SR))
    for k, d in enumerate(D):
        th = np.array([d['thr'][min(i, n - 1) * SUB].mean() if i < n else 0 for i in range(total)])
        mot += C.motor_audio(dur, lambda t, th=th: np.interp(t, tt, th * 1.3), gain_fn=lambda t, th=th: np.interp(t, tt, (th > 0.05) * (0.9 if k != 1 else 1.0)), seed=k) * 0.6
    sfx = np.zeros(int(dur * C.SR))
    fx.place(sfx, 'powerup', 0.1, 0.5); fx.place(sfx, 'tension', outT(52), 0.45); fx.place(sfx, 'glitch', outT(52) + 0.2, 0.4)
    for tb, txt in D[1]['texts'] + D[2]['texts']:
        if 'Thrust' in txt and SEGS[0][0] < tb + D[1]['off'] < SEGS[-1][1]: fx.place(sfx, 'ring', outT(tb + D[1]['off']), 0.45)
    fx.place(sfx, 'subdrop', outT(88.5), 0.7); fx.place(sfx, 'ding', n / C.FPS + 0.1, 0.5)
    mus = fx.music(dur, bpm=116, key=43, drop=outT(47.0), amp=0.2, mood='alt')
    comp.finish(vid.mixdown(dur, None, [mot, sfx * 0.85, mus]), f'{ROOT}/out/heavy.mp4')
    json.dump(F, open(comp.out / 'facts.json', 'w'))
    Image.open(comp.out / f'{int(outT(55) * C.FPS):05d}.jpg').save(f'{ROOT}/out/heavy_peek.jpg'); print('ok', dur)
