"""Short: the barometer starts drifting (SIM_BARO_DRIFT 0.6 m/s) while two drones hover at 10 m.
Left: EKF height from the barometer (default). Right: EKF height from GPS (EK3_SRC1_POSZ 3). Two SITL + Gazebo flights side by side."""
import sys, os, json, math; ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.path.insert(0, os.path.join(ROOT, 'lib'))
import numpy as np, render as R, comp as C, fx, vid, logs as L
from PIL import Image, ImageDraw
from sim import mat
stage = sys.argv[1] if len(sys.argv) > 1 else 'all'
HF = 0.8; SUB = 1
RUNS = [('baro_baro', -2.6, C.RED, 'BAROMETER'), ('baro_gps', 2.6, C.GRN, 'GPS')]
REL = [(-2.5, 1.0, 1.0), (1.0, 12.0, 2.0), (12.0, 30.0, 1.5)]

def load(run, dx):
    tr = vid.tracks(run); M = vid.mav(run); off = vid.offset(tr, M)
    td = float(open(f'{ROOT}/runs/{run}/drift_t.txt').read()) + off
    gt, ga = L.series(M, 'GLOBAL_POSITION_INT', 'relative_alt')
    return dict(run=run, dx=dx, tr=tr, M=M, off=off, td=td, gt=gt, ga=ga[:, 0] / 1000.0)

def plan(sub=SUB):
    rel, starts = vid.warp(REL, sub); ents = {}; D = []
    for k, (run, dx, col, lab) in enumerate(RUNS):
        d = load(run, dx); tl = rel + d['td']
        e = R.drone_entries_props(d['tr'], 'd0', f'd{k}', tl, vid.spin(d['M'], tl, d['off']))
        for nm, (P, Q) in e.items(): P = P.copy(); P[:, 0] += dx * (P[:, 2] > -100); e[nm] = (P, Q)
        ents.update(e)
        P = d['tr']['d0__base_link'].pos(tl) + [dx, 0, 0]; z0 = d['tr']['d0__base_link'].pos(d['tr']['d0__base_link'].t[0] + 0.01)[2]
        think = np.interp(tl - d['off'], d['gt'], d['ga'])
        st, sv = L.series(d['M'], 'SERVO_OUTPUT_RAW', 'servo1_raw', 'servo2_raw', 'servo3_raw', 'servo4_raw')
        thr = np.clip((np.interp(tl - d['off'], st, sv.mean(1)) - 1000) / 950, 0, 1)
        d.update(P=P, real=P[:, 2] - z0, think=think, thr=thr, col=col, lab=lab); D.append(d)
    # two-shot while both hover, then ride down with the barometer drone (the GPS one leaves the top of the frame)
    w = np.array([C.ease((r - 3.0) / 5.0) for r in rel])[:, None]
    f = R.smooth_cam((1 - w) * (D[0]['P'] + D[1]['P']) / 2 + w * D[0]['P'], 31 * sub + 1)
    tgt = f + [0, 0, -1.1]
    cam = tgt + np.c_[np.zeros(len(rel)), -(4.4 + 3.8 * (1 - w[:, 0])), np.full(len(rel), 1.2 + 0.5 * w[:, 0])]; cam[:, 2] = np.maximum(cam[:, 2], 1.1)
    q = np.array([R.look_at(c, g) for c, g in zip(cam, tgt)]); ents['cam'] = (cam, q)
    return dict(rel=rel, starts=starts, ents=ents, D=D, cam=cam, q=q)

def world():
    car = ('<model name="car"><static>true</static><pose>6 3 0 0 0 0.3</pose><link name="l">'
           f'<visual name="b"><pose>0 0 0.55 0 0 0</pose><geometry><box><size>4.2 1.8 0.8</size></box></geometry>{mat((0.75, 0.12, 0.1), rough=0.3, metal=0.4, spec=0.5)}</visual>'
           f'<visual name="t"><pose>-0.2 0 1.15 0 0 0</pose><geometry><box><size>2.2 1.6 0.55</size></box></geometry>{mat((0.15, 0.17, 0.2), rough=0.15, spec=0.6)}</visual>'
           + ''.join(f'<visual name="w{i}"><pose>{x} {y} 0.33 1.5708 0 0</pose><geometry><cylinder><radius>0.33</radius><length>0.25</length></cylinder></geometry>{mat((0.05, 0.05, 0.05))}</visual>'
                     for i, (x, y) in enumerate([(1.3, 0.85), (1.3, -0.85), (-1.3, 0.85), (-1.3, -0.85)])) + '</link></model>')
    models = R.drone_models_props('d0', body=(0.98, 0.84, 0.82)) + R.drone_models_props('d1', body=(0.86, 0.96, 0.88))
    return R.render_world(R.scenery_default(31) + car, models, cam_hfov=HF)

def facts(D, rel):
    out = {}
    for d in D:
        w = rel > 0; hit = np.where(w & (d['real'] < 0.15))[0]
        out[d['run']] = dict(t_ground=float(rel[hit[0]]) if len(hit) else None, real_min=float(d['real'][w].min()),
                             think_at_ground=float(d['think'][hit[0]]) if len(hit) else None, real_end=float(d['real'][-1]))
    return out

if stage == 'facts':
    X = plan(1); print(json.dumps(facts(X['D'], X['rel']), indent=1))
if stage in ('render', 'all'):
    X = plan(); vid.do_render('baro', world(), X['ents'], len(X['rel']), force=stage == 'render')

if stage in ('comp', 'all'):
    X = plan(); D = X['D']; rel = X['rel']; F = facts(D, rel); print(F)
    cp = vid.Comp('baro_src', vid.do_render('baro', None, None, 0), SUB); n = cp.n; NE = int(2.6 * C.FPS); total = n + NE; dur = total / C.FPS
    def outT(r): return int(np.argmin(np.abs(rel - r))) // SUB / C.FPS
    def spd(r):
        for a, b, s in REL:
            if a <= r < b: return s
        return 1.0
    b = F['baro_baro']; Tg = outT(b['t_ground']) if b['t_ground'] else None; T0 = outT(0.0)
    parts = fx.Particles(51)
    if Tg:
        j = int(np.argmin(np.abs(rel - b['t_ground']))); uv, ok = R.project(X['cam'][j], X['q'][j], D[0]['P'][j] - [0, 0, 0.15], HF)
        parts.burst(Tg, uv[0][0], uv[0][1], 40, 'dust', (186, 172, 140), speed=500, life=1.4)
    def draw(i):
        if i >= n:
            img = vid.polish(cp.base(n - 1), i / C.FPS); C.endcard(img, 'Next step: what a real storm front does'); return img
        T = i / C.FPS; r = rel[i * SUB]; j = i * SUB
        img = vid.polish(cp.base(i), T, hits=[(Tg, 0.6)] if Tg else ()); parts.draw(img, T)
        s = spd(r); C.badge(img); C.tag(img, '1x' if s == 1 else f'{s:g}x')
        for d in D:
            uv, ok = R.project(X['cam'][j], X['q'][j], d['P'][j] + [0, 0, 0.55], HF); u, v = uv[0]
            if ok[0] and -200 < u < 1280 and 380 < v < 1070:
                txt = f'HEIGHT FROM {d["lab"]}'
                tw = ImageDraw.Draw(img).textlength(txt, font=C.font(28, 'ExtraBold')); hw = tw / 2 + 14
                C.pill(img, txt, min(max(u, 44 + hw), 1036 - hw), v, bg=d['col'], fg=(15, 15, 15), size=28, pad=(14, 7))
        if r < 0: C.caption(img, 'Both hover at 10 m. Now the pressure sensor drifts', y=1160, t=T, hl={'pressure': C.YEL, 'drifts': C.YEL})
        elif r < 6: C.caption(img, 'Baro drone thinks it is climbing...', y=1160, t=T - T0, hl={'climbing...': C.RED, 'thinks': C.RED})
        elif Tg and T < Tg: C.caption(img, '...so it flies itself down', y=1160, t=T - outT(6), hl={'down': C.RED})
        elif Tg: C.caption(img, f'Hits the grass while it "knows" it is at {b["think_at_ground"]:.0f} m', y=1160, t=T - Tg, hl={f'{b["think_at_ground"]:.0f}': C.RED, 'm': C.RED, 'grass': C.RED})
        else: C.caption(img, 'GPS height ignores the drift', y=1160, t=T - outT(6), hl={'GPS': C.GRN})
        # thinks vs real
        C.rrect(img, (60, 1290, 1020, 1290 + 60 + 2 * 78), 22, (14, 16, 22, 205)); dr = ImageDraw.Draw(img)
        dr.text((84, 1306), 'HEIGHT', font=C.font(30, 'ExtraBold'), fill=C.WHT)
        dr.text((640, 1306), 'IT THINKS', font=C.font(26, 'Bold'), fill=(190, 194, 204), anchor='ma'); dr.text((880, 1306), 'REAL', font=C.font(26, 'Bold'), fill=(190, 194, 204), anchor='ma')
        for k, d in enumerate(D):
            y = 1362 + k * 78; th, re = float(d['think'][j]), float(max(0, d['real'][j]))
            dr.text((84, y + 8), {'GPS': 'GPS'}.get(d['lab'], d['lab'].title()), font=C.font(32, 'SemiBold'), fill=d['col'])
            bad = abs(th - re) > 1.5
            dr.text((640, y + 2), f'{th:.1f} m', font=C.font(44, 'ExtraBold'), fill=C.RED if bad else C.WHT, anchor='ma')
            dr.text((880, y + 2), f'{re:.1f} m', font=C.font(44, 'ExtraBold'), fill=C.WHT, anchor='ma')
        return img
    comp = vid.Comp('baro', [], 1)
    for f in comp.out.glob('*.jpg'): f.unlink()
    for i in range(total): draw(i).convert('RGB').save(comp.out / f'{i:05d}.jpg', quality=93)
    tt = np.arange(total) / C.FPS; mot = np.zeros(int(dur * C.SR))
    for k, d in enumerate(D):
        th = np.array([d['thr'][min(i, n - 1) * SUB] * 1.4 if i < n else 0 for i in range(total)])
        mot += C.motor_audio(dur, lambda t, th=th: np.interp(t, tt, th), gain_fn=lambda t, th=th: np.interp(t, tt, (th > 0.05) * 0.8), seed=k + 15) * 0.6
    sfx = np.zeros(int(dur * C.SR))
    fx.place(sfx, 'glitch', T0, 0.6); fx.place(sfx, 'tension', T0 + 0.3, 0.4); fx.place(sfx, 'tension', T0 + 4.3, 0.35)
    if Tg: fx.place(sfx, 'thud', Tg, 1.0); fx.place(sfx, 'crash', Tg, 0.6); fx.place(sfx, 'subdrop', Tg, 0.6)
    fx.place(sfx, 'ding', n / C.FPS + 0.1, 0.5)
    mus = fx.music(dur, bpm=112, key=41, drop=T0, stop=Tg, amp=0.2, mood='alt')
    comp.finish(vid.mixdown(dur, None, [mot, sfx * 0.85, mus]), f'{ROOT}/out/baro.mp4')
    json.dump(F, open(comp.out / 'facts.json', 'w'), indent=1)
    Image.open(comp.out / f'{int(((Tg - 0.5) if Tg else 8) * C.FPS):05d}.jpg').save(f'{ROOT}/out/baro_peek.jpg'); print('ok', dur)
