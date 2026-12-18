"""Short: fly 160 m over a 28 m ridge at "12 m". Red: 12 m above takeoff (relative altitude). Green: 12 m above the ground
(terrain frame with a downward rangefinder). Two SITL + Gazebo flights over the same hill mesh, shown side by side."""
import sys, os, json, math; ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.path.insert(0, os.path.join(ROOT, 'lib'))
import numpy as np, render as R, comp as C, fx, vid, logs as L, r7, sim
from PIL import Image, ImageDraw
stage = sys.argv[1] if len(sys.argv) > 1 else 'all'
HF = 0.9; SUB = 1; CAMB = 7.0; CAMDZ = 3.4
RUNS = [('hill_fixed', 0.0, C.RED, 'ABOVE TAKEOFF'), ('hill_terrain', 4.0, C.GRN, 'ABOVE GROUND')]

def load(run, dy):
    tr = vid.tracks(run); M = vid.mav(run); off = vid.offset(tr, M)
    go = float(open(f'{ROOT}/runs/{run}/go_t.txt').read()) + off
    return dict(run=run, dy=dy, tr=tr, M=M, off=off, go=go)

def crash_t(d):
    b = d['tr']['d0__base_link']; tt = np.arange(d['go'], b.t[-1], 0.01); P = b.pos(tt)
    agl = P[:, 2] - np.maximum(0, r7.hill_height(P[:, 0], P[:, 1]))
    hit = np.where((agl < 0.5) & (P[:, 0] > 5))[0]; return float(tt[hit[0]]) if len(hit) else None

def plan(sub=SUB):
    D = [load(r, dy) for r, dy, c, l in RUNS]; tc = crash_t(D[0])
    REL = [(-1.0, (tc - D[0]['go']) - 1.0, 1.6), ((tc - D[0]['go']) - 1.0, (tc - D[0]['go']) + 0.8, 0.35), ((tc - D[0]['go']) + 0.8, 27.0, 1.6)] if tc else [(-1.0, 27.0, 1.6)]
    rel, starts = vid.warp(REL, sub); ents = {}
    for k, (d, (run, dy, col, lab)) in enumerate(zip(D, RUNS)):
        tl = rel + d['go']
        e = R.drone_entries_props(d['tr'], 'd0', f'd{k}', tl, vid.spin(d['M'], tl, d['off']))
        for nm, (P, Q) in e.items(): P = P.copy(); P[:, 1] += dy * (P[:, 2] > -100); e[nm] = (P, Q)
        ents.update(e)
        P = d['tr']['d0__base_link'].pos(tl) + [0, dy, 0]
        st, sv = L.series(d['M'], 'SERVO_OUTPUT_RAW', 'servo1_raw', 'servo2_raw', 'servo3_raw', 'servo4_raw')
        thr = np.clip((np.interp(tl - d['off'], st, sv.mean(1)) - 1000) / 950, 0, 1)
        g = np.maximum(0, r7.hill_height(P[:, 0], P[:, 1] - dy))
        z0 = d['tr']['d0__base_link'].pos(d['tr']['d0__base_link'].t[0] + 0.01)[2]
        d.update(P=P, thr=thr, col=col, lab=lab, agl=P[:, 2] - g - 0.19, rel_alt=P[:, 2] - z0)
    # camera: low chase behind both drones, following the green one (it keeps flying)
    tcr = (tc - D[0]['go']) if tc else 1e9
    wg = np.array([C.ease((r - tcr - 0.6) / 2.0) for r in rel])[:, None]      # both drones until the crash, then the green one
    sep = np.clip(D[1]['P'][:, 2] - D[0]['P'][:, 2], 0, None) * (1 - wg[:, 0])     # green climbs away from red before the crash
    pre = (D[0]['P'] + D[1]['P']) / 2; pre[:, 2] = D[0]['P'][:, 2] + 0.12 * sep
    f = R.smooth_cam((1 - wg) * pre + wg * D[1]['P'], 31 * sub + 1)
    back = R.smooth_cam(np.c_[CAMB + 0.9 * sep, sep, sep], 61 * sub + 1)[:, 0]        # pull back so both stay in frame
    tgt = np.c_[f[:, 0] + 8, np.full(len(rel), 2.0), f[:, 2] - CAMDZ]          # close chase from behind: the ridge looms ahead
    cam = np.c_[f[:, 0] - back, np.full(len(rel), 2.0), f[:, 2] + 1.4]
    q = np.array([R.look_at(c, g) for c, g in zip(cam, tgt)]); ents['cam'] = (cam, q)
    return dict(rel=rel, starts=starts, REL=REL, ents=ents, D=D, cam=cam, q=q, tc=tc)

def world():
    mesh = r7.hill_mesh(f'{ROOT}/assets/mesh/hill_r.obj')
    sc = r7.hill_model(mesh).replace('<link name="l">', '<pose>0 0 0.03 0 0 0</pose><link name="l">', 1)   # lift off the ground plane (no z-fighting)
    pts = [(x, y) for x, y in [(70, 30), (55, 45), (85, 38), (40, 60), (100, 55), (65, 70), (120, 40), (20, 50), (150, 30), (130, 65)]]
    for i, (x, y) in enumerate(pts):    # trees on the hillside sit on the ground
        z = float(max(0, r7.hill_height(x, y)))
        sc += R.mesh_tree(f'ht{i}', x, y, k=i, yaw=i * 1.3, scale=1.2).replace(f'<pose>{x} {y} 0 0 0', f'<pose>{x} {y} {z - 0.3:.2f} 0 0')
    sc += R.treeline(33, r0=170, r1=260, n=60)
    models = R.drone_models_props('d0', body=(0.98, 0.84, 0.82)) + R.drone_models_props('d1', body=(0.86, 0.96, 0.88))
    return R.render_world(sc, models, cam_hfov=HF)

def facts(X):
    D = X['D']; rel = X['rel']; out = dict(crash=None)
    if X['tc']:
        j = int(np.argmin(np.abs(rel - (X['tc'] - D[0]['go'])))); out['crash'] = dict(x=float(D[0]['P'][j, 0]), z=float(D[0]['rel_alt'][j]), t=float(X['tc'] - D[0]['go']))
    out['green_max_alt'] = float(D[1]['rel_alt'].max()); out['green_max_agl'] = float(D[1]['agl'][rel > 2].max()); out['green_min_agl'] = float(D[1]['agl'][rel > 2].min()); out['green_mean_agl'] = float(D[1]['agl'][rel > 2].mean())
    out['ridge'] = float(r7.hill_height(60.0, 0.0))
    return out

if stage == 'facts':
    X = plan(1); print(json.dumps(facts(X), indent=1))
if stage in ('render', 'all'):
    X = plan(); vid.do_render('hill', world(), X['ents'], len(X['rel']), force=stage == 'render')

if stage in ('comp', 'all'):
    X = plan(); D = X['D']; rel = X['rel']; F = facts(X); print(F)
    cp = vid.Comp('hill_src', vid.do_render('hill', None, None, 0), SUB); n = cp.n; NE = int(2.6 * C.FPS); total = n + NE; dur = total / C.FPS
    def outT(r): return int(np.argmin(np.abs(rel - r))) // SUB / C.FPS
    def spd(r):
        for a, b, s in X['REL']:
            if a <= r < b: return s
        return 1.0
    cr = F['crash']; Tc = outT(cr['t']) if cr else None
    parts = fx.Particles(61)
    if cr:
        j = int(np.argmin(np.abs(rel - cr['t']))); uv, ok = R.project(X['cam'][j], X['q'][j], D[0]['P'][j], HF)
        parts.burst(Tc, uv[0][0], uv[0][1], 50, 'dust', (160, 150, 110), speed=600, life=1.5); parts.burst(Tc, uv[0][0], uv[0][1], 16, 'debris', (50, 50, 54), speed=800, life=1.2)
    PX0, PY0, PW, PH = 560, 225, 460, 250; XR = (-8.0, 172.0); ZR = (0.0, 46.0)
    gx = np.linspace(XR[0], XR[1], 120); gz = np.maximum(0, r7.hill_height(gx, 0 * gx))
    def side(img, j):
        """side-view inset: the ridge profile and both flight paths so far"""
        C.rrect(img, (PX0, PY0, PX0 + PW, PY0 + PH), 22, (14, 16, 22, 205)); dr = ImageDraw.Draw(img)
        dr.text((PX0 + 20, PY0 + 14), 'SIDE VIEW', font=C.font(24, 'ExtraBold'), fill=C.WHT)
        x0, y0, w, h = PX0 + 18, PY0 + 54, PW - 36, PH - 70
        def to(x, z): return (x0 + (x - XR[0]) / (XR[1] - XR[0]) * w, y0 + h - (z - ZR[0]) / (ZR[1] - ZR[0]) * h)
        ground = [to(x, z) for x, z in zip(gx, gz)]
        ov = Image.new('RGBA', img.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
        od.polygon(ground + [to(XR[1], ZR[0]), to(XR[0], ZR[0])], fill=(70, 120, 60, 235)); img.alpha_composite(ov)
        C.polyline(img, ground, (150, 200, 120), 3, alpha=255)
        for k, d in enumerate(D):
            stop = min(j, int(np.argmin(np.abs(rel - cr['t'])))) if (cr and k == 0) else j
            pts = [to(p[0], p[2]) for p in d['P'][:stop + 1:4]] + [to(d['P'][stop, 0], d['P'][stop, 2])]
            if len(pts) > 1: C.polyline(img, pts, d['col'], 5, alpha=240)
            u, v = to(d['P'][stop, 0], d['P'][stop, 2]); dr = ImageDraw.Draw(img)
            if cr and k == 0 and j > stop:
                dr.line((u - 11, v - 11, u + 11, v + 11), fill=C.RED, width=6); dr.line((u - 11, v + 11, u + 11, v - 11), fill=C.RED, width=6)
            else: dr.ellipse((u - 8, v - 8, u + 8, v + 8), fill=d['col'], outline=C.WHT, width=2)
    def draw(i):
        if i >= n:
            img = vid.polish(cp.base(n - 1), i / C.FPS); C.endcard(img, 'Next step: how slow does it need to go?'); return img
        T = i / C.FPS; j = i * SUB; r = rel[j]
        img = vid.polish(cp.base(i), T, hits=[(Tc, 0.8)] if cr else (), flashes=[Tc] if cr else []); parts.draw(img, T)
        # flight trails (last 6 s)
        for k, d in enumerate(D):
            if cr and k == 0 and r > cr['t'] + 0.05: hist = np.arange(max(0, j - 400), int(np.argmin(np.abs(rel - cr['t']))), 3)
            else: hist = np.arange(max(0, j - 400), j + 1, 3)
            if len(hist) > 2:
                uv, ok = R.project(X['cam'][j], X['q'][j], d['P'][hist], HF); C.polyline(img, [tuple(p) for p, o in zip(uv, ok) if o], d['col'], 6, alpha=200)
        s = spd(r); C.badge(img); C.tag(img, f'{s:g}x' if s >= 1 else f'SLOW {s:g}x'); side(img, j)
        for k, d in enumerate(D):
            if cr and k == 0 and r > cr['t'] + 2.5: continue
            uv, ok = R.project(X['cam'][j], X['q'][j], d['P'][j] + [0, 0, 0.6], HF); u, v = uv[0]; v -= 40
            if ok[0] and 60 < u < 1020 and 200 < v < 1060 and not (PX0 - 120 < u < PX0 + PW + 120 and v < PY0 + PH + 40): C.pill(img, f'12 m {d["lab"]}', u, v, bg=d['col'], fg=(15, 15, 15), size=26, pad=(12, 6))
        if r < 3: C.caption(img, 'Two drones, both told to fly at 12 m', y=1160, t=T, hl={'12': C.YEL, 'm': C.YEL})
        elif cr and r < cr['t'] + 0.2: C.caption(img, f'The ground rises {F["ridge"]:.0f} m. Only one of them knows', y=1160, t=T - outT(3), hl={f'{F["ridge"]:.0f}': C.YEL, 'one': C.YEL})
        elif cr and r < cr['t'] + 5: C.caption(img, '12 m above takeoff = straight into the hill', y=1160, t=T - Tc, hl={'takeoff': C.RED, 'hill': C.RED})
        elif r < (cr['t'] + 11 if cr else 14): C.caption(img, f'Green reads the ground with a rangefinder, but lags: {F["green_min_agl"]:.1f} m on the climb', y=1160, t=T - outT((cr['t'] + 5) if cr else 3),
                        hl={'Green': C.GRN, 'rangefinder,': C.GRN, f'{F["green_min_agl"]:.1f}': C.YEL})
        else: C.caption(img, f'...and {F["green_max_agl"]:.0f} m over the top. 5 m/s is too fast for this slope', y=1160, t=T - outT((cr['t'] + 11) if cr else 14),
                        hl={f'{F["green_max_agl"]:.0f}': C.YEL, 'too': C.YEL, 'fast': C.YEL})
        C.rrect(img, (60, 1290, 1020, 1290 + 60 + 2 * 78), 22, (14, 16, 22, 205)); dr = ImageDraw.Draw(img)
        dr.text((84, 1306), 'HEIGHT', font=C.font(30, 'ExtraBold'), fill=C.WHT)
        dr.text((640, 1306), 'OVER TAKEOFF', font=C.font(26, 'Bold'), fill=(190, 194, 204), anchor='ma'); dr.text((890, 1306), 'OVER GROUND', font=C.font(26, 'Bold'), fill=(190, 194, 204), anchor='ma')
        for k, d in enumerate(D):
            y = 1362 + k * 78; dead = cr and k == 0 and r > cr['t']
            dr.text((84, y + 8), 'Red' if k == 0 else 'Green', font=C.font(32, 'SemiBold'), fill=d['col'])
            a1 = float(d['rel_alt'][j]); a2 = float(max(0, d['agl'][j]))
            dr.text((640, y + 2), 'CRASHED' if dead else f'{a1:.0f} m', font=C.font(44 if not dead else 34, 'ExtraBold'), fill=C.RED if dead else C.WHT, anchor='ma')
            dr.text((890, y + 2), '' if dead else f'{a2:.0f} m', font=C.font(44, 'ExtraBold'), fill=C.RED if a2 < 4 and not dead else C.WHT, anchor='ma')
        return img
    comp = vid.Comp('hill', [], 1)
    for f in comp.out.glob('*.jpg'): f.unlink()
    for i in range(total): draw(i).convert('RGB').save(comp.out / f'{i:05d}.jpg', quality=93)
    tt = np.arange(total) / C.FPS; mot = np.zeros(int(dur * C.SR))
    for k, d in enumerate(D):
        th = np.array([d['thr'][min(i, n - 1) * SUB] * 1.4 if i < n else 0 for i in range(total)])
        mot += C.motor_audio(dur, lambda t, th=th: np.interp(t, tt, th), gain_fn=lambda t, th=th: np.interp(t, tt, (th > 0.05) * 0.8), seed=k + 19) * 0.55
    sfx = np.zeros(int(dur * C.SR)); fx.place(sfx, 'wind', 0.2, 0.3); fx.place(sfx, 'tension', outT(3), 0.4)
    if cr: fx.place(sfx, 'riser', max(0, Tc - 1.97), 0.5); fx.place(sfx, 'crash', Tc, 1.0); fx.place(sfx, 'thud', Tc, 1.0); fx.place(sfx, 'subdrop', Tc, 0.7)
    fx.place(sfx, 'ding', n / C.FPS + 0.1, 0.5)
    mus = fx.music(dur, bpm=118, key=46, drop=outT(3) - 0.3, stop=Tc, amp=0.2)
    comp.finish(vid.mixdown(dur, None, [mot, sfx * 0.85, mus]), f'{ROOT}/out/hill.mp4')
    json.dump(F, open(comp.out / 'facts.json', 'w'), indent=1)
    Image.open(comp.out / f'{int(((Tc + 0.6) if cr else 6) * C.FPS):05d}.jpg').save(f'{ROOT}/out/hill_peek.jpg'); print('ok', dur)

if stage == 'thumb':
    # thumbnail: a raw frame of the slope behind a big side view of both flights
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import thumb as T
    X = plan(); D = X['D']; rel = X['rel']; F = facts(X); jc = int(np.argmin(np.abs(rel - F['crash']['t'])))
    img = T.raw('hill', 20).convert('RGBA'); ov = Image.new('RGBA', img.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    od.rounded_rectangle((40, 900, 1040, 1700), 40, fill=(14, 16, 22, 215)); img.alpha_composite(ov)
    x0, y0, w, h = 80, 960, 920, 680; XR = (-8.0, 172.0); ZR = (0.0, 46.0)
    def to(x, z): return (x0 + (x - XR[0]) / (XR[1] - XR[0]) * w, y0 + h - (z - ZR[0]) / (ZR[1] - ZR[0]) * h)
    gx = np.linspace(XR[0], XR[1], 200); gz = np.maximum(0, r7.hill_height(gx, 0 * gx)); ground = [to(x, z) for x, z in zip(gx, gz)]
    ov = Image.new('RGBA', img.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    od.polygon(ground + [to(XR[1], 0), to(XR[0], 0)], fill=(70, 125, 60, 255)); img.alpha_composite(ov)
    C.polyline(img, ground, (160, 215, 130), 6, alpha=255)
    C.polyline(img, [to(p[0], p[2]) for p in D[1]['P'][::3]], C.GRN, 12, alpha=255)
    C.polyline(img, [to(p[0], p[2]) for p in D[0]['P'][:jc + 1:3]], C.RED, 12, alpha=255)
    u, v = to(D[0]['P'][jc, 0], D[0]['P'][jc, 2]); dr = ImageDraw.Draw(img)
    dr.line((u - 34, v - 34, u + 34, v + 34), fill=C.RED, width=16); dr.line((u - 34, v + 34, u + 34, v - 34), fill=C.RED, width=16)
    T.make(img, '12 m HIGH...', 'BUT ABOVE WHAT?', sys.argv[2] if len(sys.argv) > 2 else f'{ROOT}/out/hill_thumb.jpg', 430, 590, C.YEL)
    print('ok thumb')
