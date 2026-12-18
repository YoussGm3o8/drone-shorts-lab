"""Short: three identical drones, full forward stick in ALT_HOLD, max lean 30 / 45 / 60 degrees (ATC_ANGLE_MAX).
One SITL + Gazebo flight with three ArduCopter instances, quadratic body drag on each airframe."""
import sys, os, json, math; ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.path.insert(0, os.path.join(ROOT, 'lib'))
import numpy as np, render as R, comp as C, fx, vid, logs as L
from PIL import Image, ImageDraw
stage = sys.argv[1] if len(sys.argv) > 1 else 'all'
HF = 0.85; YSPAWN = (-6.0, 0.0, 6.0); YDRAW = (-2.4, 0.0, 2.4); SUB = 1; RUN = 'race_3'
ANG = [30, 45, 60]; COLS = [C.GRN, C.BLU, C.RED]; BODY = [(0.9, 0.95, 0.9), (0.86, 0.9, 0.98), (0.98, 0.84, 0.82)]

def tilt_of(rot):
    e = np.atleast_2d(rot.as_euler('xyz')); return np.degrees(np.arccos(np.clip(np.cos(e[:, 0]) * np.cos(e[:, 1]), -1, 1)))

def load():
    tr = vid.tracks(RUN); Ms = [vid.mav(RUN, f'd{i}') for i in range(3)]; off = vid.offset(tr, Ms[0])
    go = float(open(f'{ROOT}/runs/{RUN}/go_t.txt').read()) + off
    return tr, Ms, off, go

def events():
    tr, Ms, off, go = load(); tt = np.arange(go, go + 15, 0.01); E = dict(go=go)
    for i in range(3):
        b = tr[f'd{i}__base_link']; P = b.pos(tt); v = np.linalg.norm(np.diff(P[:, :2], axis=0), axis=1) / 0.01
        down = np.where(P[:, 2] < 0.5)[0]
        E[i] = dict(vmax=float(v.max()), kmh=float(v.max() * 3.6), dist=float(P[-1, 0] - P[0, 0]), crash=float(tt[down[0]]) if len(down) else None,
                    sag=float(P[0, 2] - P[:, 2].min()), tilt=float(tilt_of(b.rot(tt)).max()),
                    zmin=float(P[:600, 2].min()), tdip=float(tt[np.argmin(P[:600, 2])]))
    return E

def segs(E):
    go = E['go']; c = E[2]['crash']; d = E[2]['tdip']
    if not c: return [(go - 1.2, d - 0.9, 1.0), (d - 0.9, d + 0.6, 0.35), (d + 0.6, go + 13.5, 1.0)]
    if c: return [(go - 1.2, c - 0.6, 1.0), (c - 0.6, c + 0.9, 0.3), (c + 0.9, go + 13.5, 1.0)]
    return [(go - 1.2, go + 13.5, 1.0)]

def plan(sub=SUB):
    tr, Ms, off, go = load(); E = events(); S = segs(E); ts, starts = vid.warp(S, sub); ents = {}; P = []; thr = []
    for i in range(3):
        # the three flights spawned 6 m apart sideways; draw them 2.2 m apart so the camera can sit close (render only)
        dy = YDRAW[i] - YSPAWN[i]; e = R.drone_entries_props(tr, f'd{i}', f'd{i}', ts, vid.spin(Ms[i], ts, off))
        for nm, (Pe, Qe) in e.items(): Pe = Pe.copy(); Pe[:, 1] += dy; e[nm] = (Pe, Qe)
        ents.update(e); P.append(tr[f'd{i}__base_link'].pos(ts) + [0, dy, 0])
        st, sv = L.series(Ms[i], 'SERVO_OUTPUT_RAW', 'servo1_raw', 'servo2_raw', 'servo3_raw', 'servo4_raw')
        thr.append(np.clip((np.interp(ts - off, st, sv.mean(1)) - 1000) / 950, 0, 1))
    # camera: close chase on the 60° drone from the start until its lean is cut, then pull back to see all three finish
    ease = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1)); go = E['go']
    w = ease((ts - (go + 0.2)) / 1.0) * (1 - ease((ts - (go + 5.0)) / 2.5))
    mean3 = (P[0] + P[1] + P[2]) / 3; f = (1 - w[:, None]) * mean3 + w[:, None] * np.c_[P[2][:, 0], 0.5 * mean3[:, 1] + 0.5 * P[2][:, 1], P[2][:, 2]]
    f = R.smooth_cam(f, 31 * sub + 1)
    back = 12.5 - 4.5 * w
    cam = f + np.c_[-back, np.zeros(len(ts)), 1.0 + 0.6 * w]; cam[:, 2] = np.maximum(cam[:, 2], 1.3)
    tgt = f + np.c_[np.zeros(len(ts)), np.zeros(len(ts)), -1.6 + 0.2 * w]
    q = np.array([R.look_at(cc, g) for cc, g in zip(cam, tgt)]); ents['cam'] = (cam, q)
    return dict(tr=tr, Ms=Ms, off=off, E=E, segs=S, ts=ts, starts=starts, ents=ents, P=P, thr=thr, cam=cam, q=q)

def world():
    keep = lambda x, y: abs(y) < 35 and -20 < x < 330
    sc = R.treeline(21, r0=60, r1=170, n=110, keep_out=keep) + R.scatter_trees([(60, 30), (110, -32), (170, 34), (230, -30), (290, 33), (20, -28)], seed=22)
    sc += R.house('h1', 140, 48, yaw=0.1) + R.house('h2', 250, -50, w=12, d=9, h=7, yaw=-0.2, col=(0.78, 0.8, 0.84), roof=(0.25, 0.27, 0.3))
    models = sum([R.drone_models_props(f'd{i}', body=BODY[i]) for i in range(3)], [])
    return R.render_world(sc, models, cam_hfov=HF)

if stage == 'facts': print(json.dumps(events(), indent=1))
if stage in ('render', 'all'):
    X = plan(); vid.do_render('race', world(), X['ents'], len(X['ts']), force=stage == 'render')

if stage in ('comp', 'all'):
    X = plan(); E = X['E']; ts = X['ts']; S = X['segs']; P = X['P']; print(E)
    cp = vid.Comp('race_src', vid.do_render('race', None, None, 0), SUB); n = cp.n; NE = int(2.6 * C.FPS); total = n + NE; dur = total / C.FPS
    def outT(t): return int(np.argmin(np.abs(ts - t))) // SUB / C.FPS
    def spd(t):
        for a, b, s in S:
            if a <= t < b: return s
        return 1.0
    c = E[2]['crash']; Tc = outT(c) if c else None; Tgo = outT(E['go'])
    win = 0 if E[0]['dist'] > E[1]['dist'] else 1; lose = 1 - win
    parts = fx.Particles(41)
    if c:
        j = int(np.argmin(np.abs(ts - c))); uv, ok = R.project(X['cam'][j], X['q'][j], P[2][j] - [0, 0, 0.15], HF)
        parts.burst(Tc, uv[0][0], uv[0][1], 60, 'dust', (186, 172, 140), speed=650, life=1.6); parts.burst(Tc, uv[0][0], uv[0][1], 20, 'debris', (50, 50, 54), speed=900, life=1.3)
    def kmh(i, t):
        b = X['tr'][f'd{i}__base_link']; return float(np.linalg.norm((b.pos(t + 0.1) - b.pos(t - 0.1))[:2]) / 0.2 * 3.6)
    def lead(img, j):
        """race strip: where each drone is relative to the leader"""
        x0, y0, x1, y1 = 60, 252, 1020, 384
        C.rrect(img, (x0, y0, x1, y1), 22, (14, 16, 22, 200)); dr = ImageDraw.Draw(img)
        dr.text((x0 + 22, y0 + 14), 'GAP TO LEADER', font=C.font(24, 'ExtraBold'), fill=C.WHT)
        xs = [float(P[k][j, 0]) for k in range(3)]; lead_x = max(xs); L0, L1 = x0 + 40, x1 - 60; Ly = y0 + 78; RNG = 15.0
        dr.line((L0, Ly, L1, Ly), fill=(80, 86, 100), width=4)
        for m in (5, 10):
            u = L1 - m / RNG * (L1 - L0); dr.line((u, Ly - 10, u, Ly + 10), fill=(110, 116, 130), width=3)
            dr.text((u, Ly + 24), f'-{m} m', font=C.font(20, 'Bold'), fill=(150, 156, 170), anchor='ma')
        dr.text((L1, Ly + 24), 'LEAD', font=C.font(20, 'Bold'), fill=(150, 156, 170), anchor='ma')
        for k in sorted(range(3), key=lambda k: xs[k]):
            u = L1 - min(RNG, lead_x - xs[k]) / RNG * (L1 - L0)
            C.pill(img, f'{ANG[k]}°', u, Ly + 2, bg=COLS[k], fg=(15, 15, 15), size=24, pad=(10, 5))
    def draw(i):
        if i >= n:
            img = vid.polish(cp.base(n - 1), i / C.FPS); C.endcard(img, 'Next step: same race in LOITER mode'); return img
        T = i / C.FPS; j = i * SUB; t = ts[j]
        img = vid.polish(cp.base(i), T, hits=[(Tc, 0.9)] if c else (), flashes=[Tc] if c else []); parts.draw(img, T)
        if c and Tc < T < Tc + 0.8: img = fx.zoom_punch(img, T, [Tc], k=0.05)
        s = spd(t); C.badge(img); C.tag(img, '1x' if s == 1 else f'SLOW {s:g}x')
        if t > E['go'] + 0.5: lead(img, j)
        for k in range(3):
            if c and k == 2 and t > c + 2.5: continue
            uv, ok = R.project(X['cam'][j], X['q'][j], P[k][j] + [0, 0, 0.5], HF); u, v = uv[0]
            if ok[0] and 60 < u < 1020 and 400 < v < 1080: C.pill(img, f'{ANG[k]}°', u, v, bg=COLS[k], fg=(15, 15, 15), size=32, pad=(16, 8))
        dip = E[2]['tdip']; order = sorted(range(3), key=lambda k: -E[k]['dist']); w1, w2 = order[0], order[1]
        if t < E['go'] + 1.0: C.caption(img, 'Same drone. Full stick. Max tilt 30°, 45°, 60°', y=1160, t=T, hl={'30°,': C.GRN, '45°,': C.BLU, '60°': C.RED})
        elif t < dip - 0.9: C.caption(img, '60° leans hardest and jumps ahead', y=1160, t=T - outT(E['go'] + 1.0), hl={'60°': C.RED, 'ahead': C.RED})
        elif t < dip + 1.6: C.caption(img, f'...then drops to {E[2]["zmin"]:.1f} m off the grass', y=1160, t=T - outT(dip - 0.9), hl={f'{E[2]["zmin"]:.1f}': C.RED, 'm': C.RED, 'grass': C.RED})
        elif t < E['go'] + 8.5: C.caption(img, 'ArduPilot cuts the lean to keep its height', y=1160, t=T - outT(dip + 1.6), hl={'cuts': C.YEL, 'lean': C.YEL})
        else: C.caption(img, f'All three top out near {E[0]["kmh"]:.0f} km/h. {ANG[w1]}° wins by {E[w1]["dist"] - E[w2]["dist"]:.0f} m', y=1160, t=T - outT(E['go'] + 8.5),
                        hl={f'{E[0]["kmh"]:.0f}': C.YEL, f'{ANG[w1]}°': COLS[w1]})
        # speed bars
        C.rrect(img, (60, 1290, 1020, 1290 + 60 + 3 * 64), 22, (14, 16, 22, 205)); dr = ImageDraw.Draw(img)
        dr.text((84, 1306), 'GROUND SPEED', font=C.font(30, 'ExtraBold'), fill=C.WHT)
        for k in range(3):
            y = 1360 + k * 64; dead = c and k == 2 and t > c; v = 0.0 if dead else kmh(k, t)
            dr.text((84, y + 6), f'{ANG[k]}° max', font=C.font(28, 'SemiBold'), fill=(200, 204, 212))
            C.rrect(img, (260, y + 12, 820, y + 36), 12, (60, 64, 74, 255))
            if v > 1: C.rrect(img, (260, y + 12, 260 + 560 * min(1, v / 90), y + 36), 12, COLS[k] + (255,))
            dr = ImageDraw.Draw(img); dr.text((1000, y + 2), 'CRASHED' if dead else f'{v:.0f} km/h', font=C.font(30, 'ExtraBold'), fill=C.RED if dead else C.WHT, anchor='ra')
        return img
    comp = vid.Comp('race', [], 1)
    for f in comp.out.glob('*.jpg'): f.unlink()
    for i in range(total): draw(i).convert('RGB').save(comp.out / f'{i:05d}.jpg', quality=93)
    tt = np.arange(total) / C.FPS; mot = np.zeros(int(dur * C.SR))
    for k in range(3):
        th = np.array([X['thr'][k][min(i, n - 1) * SUB] * 1.4 if i < n else 0 for i in range(total)])
        mot += C.motor_audio(dur, lambda t, th=th: np.interp(t, tt, th), gain_fn=lambda t, th=th: np.interp(t, tt, (th > 0.05) * 0.8), seed=k + 7) * 0.55
    sfx = np.zeros(int(dur * C.SR))
    fx.place(sfx, 'riser', max(0, Tgo - 1.9), 0.4); fx.place(sfx, 'whoosh', Tgo, 0.8); fx.place(sfx, 'wind', Tgo + 0.3, 0.3)
    if c: fx.place(sfx, 'crash', Tc, 1.0); fx.place(sfx, 'thud', Tc, 1.0); fx.place(sfx, 'subdrop', Tc, 0.7); fx.place(sfx, 'glitch', Tc + 0.1, 0.35)
    fx.place(sfx, 'ding', n / C.FPS + 0.1, 0.5)
    if not c: Td = outT(E[2]['tdip']); fx.place(sfx, 'riser', max(0, Td - 1.6), 0.45); fx.place(sfx, 'whoosh', Td, 0.7)
    mus = fx.music(dur, bpm=132, key=42, drop=Tgo, stop=Tc, amp=0.2)
    comp.finish(vid.mixdown(dur, None, [mot, sfx * 0.85, mus]), f'{ROOT}/out/race.mp4')
    json.dump({str(k): v for k, v in E.items()}, open(comp.out / 'facts.json', 'w'), indent=1)
    Image.open(comp.out / f'{int(((Tc + 0.4) if c else outT(E[2]['tdip'])) * C.FPS):05d}.jpg').save(f'{ROOT}/out/race_peek.jpg'); print('ok', dur)
