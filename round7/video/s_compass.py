"""Short: compass mounted backwards. Both drones carry a compass turned 180 degrees while ArduPilot thinks it points forward.
Green has EKF3's backup yaw estimator (GSF) on, red has it off. Two SITL + Gazebo flights, shown in one world 4 m apart."""
import sys, os, json, math; ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.path.insert(0, os.path.join(ROOT, 'lib'))
import numpy as np, render as R, comp as C, fx, vid, logs as L
from PIL import Image, ImageDraw
stage = sys.argv[1] if len(sys.argv) > 1 else 'all'
HF = 0.85; SUB = 1
RUNS = [('compass_nogsf', -2.0, C.RED, 'BACKUP OFF'), ('compass_wrong', 2.0, C.GRN, 'BACKUP ON')]

def load(run, dx):
    tr = vid.tracks(run); M = vid.mav(run); off = vid.offset(tr, M); b = tr['d0__base_link']
    go = float(b.t[np.argmax(b.p[:, 2] > b.p[0, 2] + 0.4)])
    return dict(run=run, dx=dx, tr=tr, M=M, off=off, go=go, b=b)

def events(D):
    red, grn = D
    tr = next(t for t, s in L.texts(grn['M']) if 'emergency yaw reset' in s) + grn['off'] - grn['go']
    b = red['b']; tt = np.arange(red['go'] + 5, b.t[-1], 0.01); P = b.pos(tt)
    th = float(tt[np.argmax(P[:, 2] < 0.6)]) - red['go']                     # first time it hits the grass
    v = np.linalg.norm(np.gradient(P[:, :2], 0.01, axis=0), axis=1)
    k = np.where((tt - red['go'] > th + 1) & (v < 0.3))[0]; rest = float(tt[k[0]] - red['go']) if len(k) else th + 10
    return tr, th, rest

def plan(sub=SUB):
    D = [load(r, dx) for r, dx, c, l in RUNS]; tr, th, rest = events(D)
    REL = [(-0.6, 4.0, 1.0), (4.0, tr - 0.8, 1.0), (tr - 0.8, tr + 1.4, 0.4), (tr + 1.4, th - 0.9, 2.0), (th - 0.9, th + 0.7, 0.4), (th + 0.7, rest + 2.0, 2.0)]
    rel, starts = vid.warp(REL, sub); ents = {}
    for k, (d, (run, dx, col, lab)) in enumerate(zip(D, RUNS)):
        tl = rel + d['go']
        e = R.drone_entries_props(d['tr'], 'd0', f'd{k}', tl, vid.spin(d['M'], tl, d['off']))
        for nm, (P, Q) in e.items(): P = P.copy(); P[:, 0] += dx; e[nm] = (P, Q)
        ents.update(e)
        P = d['b'].pos(tl) + [dx, 0, 0]; P0 = d['b'].pos(d['go']) + [dx, 0, 0]
        st, sv = L.series(d['M'], 'SERVO_OUTPUT_RAW', 'servo1_raw', 'servo2_raw', 'servo3_raw', 'servo4_raw')
        thr = np.clip((np.interp(tl - d['off'], st, sv.mean(1)) - 1000) / 950, 0, 1)
        fine = np.arange(d['go'] - 1, d['go'] + rel[-1] + 1, 0.05); Pf = d['b'].pos(fine)
        spd = np.interp(tl, fine, np.linalg.norm(np.gradient(Pf, 0.05, axis=0), axis=1))
        d.update(P=P, P0=P0, thr=thr, col=col, lab=lab, dist=np.linalg.norm(P[:, :2] - P0[:2], axis=1), spd=spd)
    red, grn = D
    # camera 1: both drones from the south. camera 2: side chase on the red drone. blend 1 -> 2 after the reset.
    mid = R.smooth_cam((red['P'] + grn['P']) / 2, 31 * sub)
    t1 = mid + [0, 0, -0.3]; c1 = mid + [-1.2, -7.6, 1.4]
    Pr = R.smooth_cam(red['P'], 21 * sub)
    vel = np.gradient(R.smooth_cam(red['P'], 61 * sub)[:, :2], axis=0); h = np.zeros(len(rel)); last = math.radians(45)
    for i, (vx, vy) in enumerate(vel):
        if math.hypot(vx, vy) * C.FPS * sub > 2.5: last = math.atan2(vy, vx)
        h[i] = last
    h = np.convolve(np.r_[np.full(45, h[0]), h, np.full(45, h[-1])], np.ones(91) / 91, 'valid')
    dirv = np.c_[np.cos(h), np.sin(h), np.zeros(len(h))]; perp = np.c_[np.sin(h), -np.cos(h), np.zeros(len(h))]
    c2 = Pr - 4.0 * dirv + 4.4 * perp + [0, 0, 1.8]; c2[:, 2] = np.maximum(c2[:, 2], 1.1); t2 = Pr + 0.8 * dirv + [0, 0, -0.3]
    a = np.array([C.ease((r - (tr + 0.9)) / 2.2) for r in rel])[:, None]
    cam = c1 * (1 - a) + c2 * a; tgt = t1 * (1 - a) + t2 * a
    q = np.array([R.look_at(c, g) for c, g in zip(cam, tgt)]); ents['cam'] = (cam, q)
    return dict(rel=rel, REL=REL, ents=ents, D=D, cam=cam, q=q, tr=tr, th=th, rest=rest)

def world(X):
    red = X['D'][0]['P']; path = red[::10, :2]
    def near(x, y, m=14): return np.min(np.hypot(path[:, 0] - x, path[:, 1] - y)) < m
    rng = np.random.default_rng(5); pts = []
    while len(pts) < 70:
        x, y = rng.uniform(-60, 260), rng.uniform(-40, 360)
        if not near(x, y) and math.hypot(x, y) > 25: pts.append((round(x, 1), round(y, 1)))
    sc = R.scatter_trees(pts, seed=6) + R.treeline(41, r0=380, r1=395, n=50)
    end = red[-1]
    for i, (dx, dy, yaw) in enumerate([(-24, 18, 0.3), (22, 30, -0.2), (-30, -16, 1.4)]):
        sc += R.house(f'hs{i}', round(end[0] + dx, 1), round(end[1] + dy, 1), yaw=yaw)
    models = R.drone_models_props('d0', body=(0.98, 0.84, 0.82)) + R.drone_models_props('d1', body=(0.86, 0.96, 0.88))
    return R.render_world(sc, models, cam_hfov=HF)

def facts(X):
    red, grn = X['D']; rel = X['rel']; pre = rel < X['tr'] + 0.2; post = rel > X['th'] + 1.5
    return dict(reset_t=X['tr'], hit_t=X['th'], rest_t=X['rest'], green_max_drift=float(grn['dist'][pre].max()),
                red_drift_at_reset=float(red['dist'][np.argmin(np.abs(rel - X['tr']))]), red_vmax_kmh=float(red['spd'][rel < X['th']].max() * 3.6),
                red_hit_kmh=float(red['spd'][np.argmin(np.abs(rel - X['th'] + 0.1))] * 3.6), red_final=float(red['dist'][-1]),
                green_final_from_mission=float(np.linalg.norm(grn['P'][-1, :2] - grn['P0'][:2] - [0, 20])))

if stage == 'facts':
    X = plan(1); print(json.dumps(facts(X), indent=1))
if stage in ('render', 'all'):
    X = plan(); vid.do_render('compass', world(X), X['ents'], len(X['rel']), force=stage == 'render')

if stage in ('comp', 'all'):
    X = plan(); red, grn = X['D']; D = X['D']; rel = X['rel']; F = facts(X); print(F)
    cp = vid.Comp('compass_src', vid.do_render('compass', None, None, 0), SUB); n = cp.n; NE = int(2.6 * C.FPS); total = n + NE; dur = total / C.FPS
    def outT(r): return int(np.argmin(np.abs(rel - r))) // SUB / C.FPS
    def spd(r):
        for a, b, s in X['REL']:
            if a <= r < b: return s
        return 1.0
    Tr, Th, Tend = outT(X['tr']), outT(X['th']), outT(X['rest'])
    parts = fx.Particles(17); j = int(np.argmin(np.abs(rel - X['th'])))
    uv, ok = R.project(X['cam'][j], X['q'][j], red['P'][j], HF)
    parts.burst(Th, uv[0][0], uv[0][1], 60, 'dust', (150, 140, 100), speed=650, life=1.6); parts.burst(Th, uv[0][0], uv[0][1], 18, 'debris', (60, 50, 50), speed=850, life=1.3)
    MX, MY, MS = 690, 236, 330    # minimap box
    def minimap(img, j):
        r = rel[j]; ext = max(25.0, float(max(red['dist'][:j + 1].max(), grn['dist'][:j + 1].max())) * 1.2)
        C.rrect(img, (MX, MY, MX + MS, MY + MS + 50), 22, (14, 16, 22, 210)); dr = ImageDraw.Draw(img)
        dr.text((MX + 20, MY + 14), 'FLIGHT PATH', font=C.font(26, 'ExtraBold'), fill=C.WHT)
        cx, cy, half = MX + MS / 2, MY + 50 + MS / 2 - 10, MS / 2 - 24
        def to(p, d): return (cx + (p[0] - d['P0'][0]) / ext * half, cy - (p[1] - d['P0'][1]) / ext * half)
        ring = 10 ** math.floor(math.log10(ext)); ring = ring * (5 if ext / ring > 5 else 2 if ext / ring > 2 else 1)
        rp = ring / ext * half; dr.ellipse((cx - rp, cy - rp, cx + rp, cy + rp), outline=(90, 96, 110), width=2)
        dr.text((cx + rp * 0.72 + 6, cy - rp * 0.72 - 30), f'{ring:g} m', font=C.font(22, 'Bold'), fill=(150, 156, 170))
        dr.line((cx - 9, cy, cx + 9, cy), fill=C.WHT, width=3); dr.line((cx, cy - 9, cx, cy + 9), fill=C.WHT, width=3)
        dr.text((MX + MS - 22, MY + 16), 'N', font=C.font(24, 'ExtraBold'), fill=(170, 176, 190), anchor='ra')
        for d in D:
            pts = [to(p, d) for p in d['P'][:j + 1:3]] + [to(d['P'][j], d)]
            if len(pts) > 1: C.polyline(img, pts, d['col'], 5, alpha=230)
            u, v = to(d['P'][j], d); ImageDraw.Draw(img).ellipse((u - 9, v - 9, u + 9, v + 9), fill=d['col'], outline=C.WHT, width=2)
    def draw(i):
        if i >= n:
            img = vid.polish(cp.base(n - 1), i / C.FPS); C.endcard(img, 'Next step: two compasses, one backwards'); return img
        T = i / C.FPS; j = i * SUB; r = rel[j]; crashed = r > X['th']
        img = vid.polish(cp.base(i), T, hits=[(Th, 1.0)], flashes=[Tr, Th])
        if Tr <= T < Tr + 0.35: img = fx.zoom_punch(img, T, Tr)
        parts.draw(img, T)
        hist = np.arange(max(0, j - 240), j + 1, 3)
        for d in D:
            uv, ok = R.project(X['cam'][j], X['q'][j], d['P'][hist], HF); C.polyline(img, [tuple(p) for p, o in zip(uv, ok) if o], d['col'], 6, alpha=190)
        s = spd(r); C.badge(img); C.tag(img, f'{s:g}x' if s >= 1 else f'SLOW {s:g}x', y=204)
        for d in D:
            uv, ok = R.project(X['cam'][j], X['q'][j], d['P'][j] + [0, 0, 1.0], HF); u, v = uv[0]
            if ok[0] and 70 < u < 1010 and 600 < v < 1440 and not (d is red and crashed and r > X['th'] + 3):
                C.pill(img, d['lab'], u, v - 30, bg=d['col'], fg=(15, 15, 15), size=26, pad=(12, 6))
            if d is grn and X['tr'] - 0.05 < r < X['tr'] + 1.6 and ok[0]: C.pill(img, 'YAW RESET', u, v - 90, bg=C.YEL, fg=(15, 15, 15), size=40)
        minimap(img, j)
        if r < 3.6: C.caption(img, 'Both drones have the compass mounted backwards', y=1160, t=T, hl={'backwards': C.RED})
        elif r < X['tr'] - 0.2: C.caption(img, 'North looks like south, so every correction pushes it further out', y=1160, t=T - outT(3.6), hl={'further': C.RED, 'out': C.RED})
        elif r < X['tr'] + 2.2: C.caption(img, 'Green has a backup yaw estimator. It spots the lie and flips the heading', y=1160, t=T - Tr, hl={'Green': C.GRN, 'backup': C.GRN})
        elif r < X['th'] - 0.6: C.caption(img, f'Red has the backup turned off. It hits {F["red_vmax_kmh"]:.0f} km/h', y=1160, t=T - outT(X['tr'] + 2.2), hl={'Red': C.RED, 'off.': C.RED, f'{F["red_vmax_kmh"]:.0f}': C.YEL})
        elif r < X['th'] + 3.0: C.caption(img, f'Into the grass at {F["red_hit_kmh"]:.0f} km/h', y=1160, t=T - outT(X['th'] - 0.6), hl={f'{F["red_hit_kmh"]:.0f}': C.YEL})
        else: C.caption(img, f'{F["red_final"]:.0f} m from home. Green flew its mission like nothing happened', y=1160, t=T - outT(X['th'] + 3.0), hl={f'{F["red_final"]:.0f}': C.RED, 'Green': C.GRN})
        C.rrect(img, (60, 1290, 1020, 1290 + 60 + 2 * 66), 22, (14, 16, 22, 205)); dr = ImageDraw.Draw(img)
        dr.text((84, 1304), 'FROM HOME', font=C.font(28, 'ExtraBold'), fill=C.WHT); dr.text((840, 1304), 'SPEED', font=C.font(26, 'Bold'), fill=(190, 194, 204), anchor='ma')
        for k, d in enumerate(D):
            y = 1352 + k * 66; dead = d is red and crashed and d['spd'][j] < 0.5
            dr.text((84, y + 6), 'Red' if d is red else 'Green', font=C.font(30, 'SemiBold'), fill=d['col'])
            dr.text((520, y), f'{d["dist"][j]:.0f} m', font=C.font(40, 'ExtraBold'), fill=C.RED if d['dist'][j] > 30 else C.WHT, anchor='ma')
            dr.text((840, y), 'CRASHED' if dead else f'{d["spd"][j] * 3.6:.0f} km/h', font=C.font(40 if not dead else 32, 'ExtraBold'), fill=C.RED if dead else C.WHT, anchor='ma')
        return img
    comp = vid.Comp('compass', [], 1)
    for f in comp.out.glob('*.jpg'): f.unlink()
    for i in range(total): draw(i).convert('RGB').save(comp.out / f'{i:05d}.jpg', quality=93)
    tt = np.arange(total) / C.FPS; mot = np.zeros(int(dur * C.SR))
    for k, d in enumerate(D):
        th_ = np.array([d['thr'][min(i, n - 1) * SUB] * 1.4 if i < n else 0 for i in range(total)])
        mot += C.motor_audio(dur, lambda t, th_=th_: np.interp(t, tt, th_), gain_fn=lambda t, th_=th_: np.interp(t, tt, (th_ > 0.05) * 0.8), seed=k + 31) * 0.5
    sfx = np.zeros(int(dur * C.SR)); fx.place(sfx, 'wind', 0.2, 0.3); fx.place(sfx, 'glitch', outT(3.6), 0.5); fx.place(sfx, 'tension', outT(3.6), 0.35)
    fx.place(sfx, 'chime', Tr, 0.7); fx.place(sfx, 'powerup', Tr + 0.1, 0.4); fx.place(sfx, 'riser', max(0, Th - 1.97), 0.5)
    fx.place(sfx, 'crash', Th, 1.0); fx.place(sfx, 'thud', Th, 1.0); fx.place(sfx, 'subdrop', Th, 0.7); fx.place(sfx, 'whoosh', outT(X['tr'] + 1.6), 0.5)
    fx.place(sfx, 'ding', n / C.FPS + 0.1, 0.5)
    mus = fx.music(dur, bpm=124, key=44, drop=Tr - 0.2, stop=Th, amp=0.2)
    comp.finish(vid.mixdown(dur, None, [mot, sfx * 0.85, mus]), f'{ROOT}/out/compass.mp4')
    json.dump(F, open(comp.out / 'facts.json', 'w'), indent=1)
    Image.open(comp.out / f'{int((Tr + 0.5) * C.FPS):05d}.jpg').save(f'{ROOT}/out/compass_peek.jpg'); print('ok', dur)
