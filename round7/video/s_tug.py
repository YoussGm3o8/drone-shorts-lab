"""Short: drone tug of war. Two identical quads on a 4 m line pull apart at full effort; the only difference is max tilt
(ATC_ANGLE_MAX 30 vs 45). One SITL + Gazebo flight, two ArduCopter instances, line on ball joints."""
import sys, os, json, math; ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.path.insert(0, os.path.join(ROOT, 'lib'))
import numpy as np, render as R, comp as C, fx, vid, logs as L
from PIL import Image, ImageDraw
from sim import mat
stage = sys.argv[1] if len(sys.argv) > 1 else 'all'
HF = 0.8; SUB = 1; RUN = 'tug_30v45'; ANG = [30, 45]; COLS = [C.BLU, C.ORG]; BODY = [(0.86, 0.9, 0.98), (0.98, 0.9, 0.8)]

def tilt_of(rot):
    e = np.atleast_2d(rot.as_euler('xyz')); return np.degrees(np.arccos(np.clip(np.cos(e[:, 0]) * np.cos(e[:, 1]), -1, 1)))

def load():
    tr = vid.tracks(RUN); Ms = [vid.mav(RUN, f'd{i}') for i in range(2)]; off = vid.offset(tr, Ms[0]); return tr, Ms, off

def events():
    tr, Ms, off = load(); b0, b1 = tr['d0__base_link'], tr['d1__base_link']
    tt = np.arange(b0.t[0] + 1, b0.t[-1], 0.02); P0, P1 = b0.pos(tt), b1.pos(tt)
    up = tt[np.argmax((P0[:, 2] > 5.0) & (P1[:, 2] > 5.0))]
    mv = np.linalg.norm(np.diff((P0 + P1)[:, :2] / 2, axis=0), axis=1) / 0.02
    pull = float(tt[1:][np.argmax((tt[1:] > up + 3) & (mv > 0.3))])        # the pair starts to move: pulling began
    e = min(pull + 38, tt[-1] - 0.5); w = (tt > pull) & (tt < e)
    c0 = (P0[w] + P1[w]) / 2; disp = c0[-1] - c0[0]
    winner = 1 if disp[0] > 0 else 0                                        # d1 pulls toward +x
    v = np.linalg.norm(np.diff(c0[:, :2], axis=0), axis=1) / 0.02
    return dict(pull=pull, end=float(e), winner=winner, drag=float(np.linalg.norm(disp[:2])), vmax=float(v.max()), kmh=float(np.median(v[len(v) // 3:]) * 3.6),
                tilt=[float(tilt_of(b0.rot(tt[w])).max()), float(tilt_of(b1.rot(tt[w])).max())],
                z=[float(P0[w, 2].min()), float(P1[w, 2].min())])

def segs(E):
    p = E['pull']; return [(p - 4.0, p - 0.5, 1.0), (p - 0.5, p + 1.5, 0.5), (p + 1.5, p + 9, 1.0), (p + 9, E['end'], 2.5)]

def rope(P0, P1):
    m = (P0 + P1) / 2 - [0, 0, 0.06]; d = P1 - P0; L_ = np.linalg.norm(d, axis=1)
    from scipy.spatial.transform import Rotation as Rot
    q = []
    for v in d:
        z = v / (np.linalg.norm(v) + 1e-9); a = np.cross([0, 0, 1], z); s = np.linalg.norm(a)
        r = Rot.from_rotvec(a / s * math.atan2(s, z[2])) if s > 1e-9 else Rot.identity(); x = r.as_quat(); q.append([x[3], x[0], x[1], x[2]])
    return m, np.array(q)

def plan(sub=SUB):
    tr, Ms, off = load(); E = events(); S = segs(E); ts, starts = vid.warp(S, sub); ents = {}; P = []; thr = []
    for i in range(2):
        ents.update(R.drone_entries_props(tr, f'd{i}', f'd{i}', ts, vid.spin(Ms[i], ts, off))); P.append(tr[f'd{i}__base_link'].pos(ts))
        st, sv = L.series(Ms[i], 'SERVO_OUTPUT_RAW', 'servo1_raw', 'servo2_raw', 'servo3_raw', 'servo4_raw')
        thr.append(np.clip((np.interp(ts - off, st, sv.mean(1)) - 1000) / 950, 0, 1))
    ents['rope'] = rope(P[0], P[1])
    mid = R.smooth_cam((P[0] + P[1]) / 2, 31 * sub + 1)
    cam = mid + np.array([0.0, -8.5, 1.2]); tgt = mid + np.array([0, 0, -0.2])
    q = np.array([R.look_at(c, g) for c, g in zip(cam, tgt)]); ents['cam'] = (cam, q)
    return dict(tr=tr, Ms=Ms, off=off, E=E, segs=S, ts=ts, starts=starts, ents=ents, P=P, thr=thr, cam=cam, q=q)

def world():
    rp = R.generic_visual('rope', f'<visual name="v"><geometry><cylinder><radius>0.012</radius><length>4.0</length></cylinder></geometry>{mat((0.95, 0.85, 0.2), rough=0.5)}</visual>')
    models = sum([R.drone_models_props(f'd{i}', body=BODY[i]) for i in range(2)], []) + [rp]
    # the pair drifts ~130 m east with the camera 8.5 m south of it: keep that corridor free of trees
    keep = lambda x, y: -30 < x < 175 and -26 < y < 8
    sc = (R.treeline(25, keep_out=keep) + R.scatter_trees([(-18, 30), (8, 34), (22, 26), (-30, 45), (30, 50), (-6, 55), (40, 10), (38, -22), (-40, -30), (10, -45)], seed=30)
          + R.house('h1', -35, 22, yaw=0.3) + R.house('h2', 45, 40, w=12, d=9, h=7, yaw=-0.2, col=(0.78, 0.8, 0.84), roof=(0.25, 0.27, 0.3)))
    return R.render_world(sc, models, cam_hfov=HF)

if stage == 'facts': print(json.dumps(events(), indent=1))
if stage in ('render', 'all'):
    X = plan(); vid.do_render('tug', world(), X['ents'], len(X['ts']), force=stage == 'render')

if stage in ('comp', 'all'):
    X = plan(); E = X['E']; ts = X['ts']; S = X['segs']; P = X['P']; print(E)
    cp = vid.Comp('tug_src', vid.do_render('tug', None, None, 0), SUB); n = cp.n; NE = int(2.6 * C.FPS); total = n + NE; dur = total / C.FPS
    def outT(t): return int(np.argmin(np.abs(ts - t))) // SUB / C.FPS
    def spd(t):
        for a, b, s in S:
            if a <= t < b: return s
        return 1.0
    W = E['winner']; Lz = 1 - W; Tp = outT(E['pull'])
    x0 = float(((P[0] + P[1]) / 2)[np.argmin(np.abs(ts - E['pull'])), 0])
    def draw(i):
        if i >= n:
            img = vid.polish(cp.base(n - 1), i / C.FPS); C.endcard(img, 'Next step: 2 drones vs 1'); return img
        T = i / C.FPS; j = i * SUB; t = ts[j]
        img = vid.polish(cp.base(i), T, hits=[(Tp, 0.25)])
        s = spd(t); C.badge(img); C.tag(img, '1x' if s == 1 else f'SLOW {s:g}x' if s < 1 else f'{s:g}x')
        for k in range(2):
            uv, ok = R.project(X['cam'][j], X['q'][j], P[k][j] + [0, 0, 0.5], HF); u, v = uv[0]
            if ok[0] and 60 < u < 1020 and 380 < v < 1460: C.pill(img, f'MAX TILT {ANG[k]}°', u, v, bg=COLS[k], fg=(15, 15, 15), size=30, pad=(16, 8))
        if t < E['pull'] - 0.5: C.caption(img, 'Same drones, one rope. Only the max tilt differs', y=1160, t=T, hl={'tilt': C.YEL, 'rope.': C.YEL})
        elif t < E['pull'] + 4: C.caption(img, 'Full power. Pull!', y=1160, t=T - outT(E['pull'] - 0.5), hl={'Pull!': C.RED})
        elif t < E['pull'] + 12: C.caption(img, f'{ANG[W]}° leans harder, so more thrust points sideways', y=1160, t=T - outT(E['pull'] + 4), hl={f'{ANG[W]}°': COLS[W], 'sideways': COLS[W]})
        elif t < E['pull'] + 20: C.caption(img, f'It pays in height: sinks to {E["z"][W]:.1f} m', y=1160, t=T - outT(E['pull'] + 12), hl={f'{E["z"][W]:.1f}': C.RED, 'sinks': C.RED})
        else: C.caption(img, f'{ANG[W]}° wins. Drags the other {E["drag"]:.0f} m', y=1160, t=T - outT(E['pull'] + 20), hl={f'{ANG[W]}°': COLS[W], 'wins.': COLS[W], f'{E["drag"]:.0f}': COLS[W], 'm': COLS[W]})
        # tug meter: how far the middle of the rope has moved
        mx = float(((P[0] + P[1]) / 2)[j, 0] - x0) if t > E['pull'] else 0.0
        C.rrect(img, (60, 1300, 1020, 1470), 22, (14, 16, 22, 205)); dr = ImageDraw.Draw(img)
        dr.text((540, 1316), 'ROPE MIDDLE', font=C.font(30, 'ExtraBold'), fill=C.WHT, anchor='ma')
        dr.text((90, 1316), f'{ANG[0]}°', font=C.font(32, 'ExtraBold'), fill=COLS[0]); dr.text((990, 1316), f'{ANG[1]}°', font=C.font(32, 'ExtraBold'), fill=COLS[1], anchor='ra')
        C.rrect(img, (100, 1380, 980, 1404), 12, (60, 64, 74, 255)); dr = ImageDraw.Draw(img); dr.line([(540, 1368), (540, 1416)], fill=C.WHT, width=3)
        u = 540 + max(-430, min(430, mx * 18)); dr.ellipse([u - 18, 1374, u + 18, 1410], fill=COLS[1] if mx > 0 else COLS[0], outline=C.WHT, width=3)
        dr.text((540, 1424), f'{abs(mx):.1f} m', font=C.font(32, 'ExtraBold'), fill=C.WHT, anchor='ma')
        return img
    comp = vid.Comp('tug', [], 1)
    for f in comp.out.glob('*.jpg'): f.unlink()
    for i in range(total): draw(i).convert('RGB').save(comp.out / f'{i:05d}.jpg', quality=93)
    tt = np.arange(total) / C.FPS; mot = np.zeros(int(dur * C.SR))
    for k in range(2):
        th = np.array([X['thr'][k][min(i, n - 1) * SUB] * 1.4 if i < n else 0 for i in range(total)])
        mot += C.motor_audio(dur, lambda t, th=th: np.interp(t, tt, th), gain_fn=lambda t, th=th: np.interp(t, tt, (th > 0.05) * 0.8), seed=k + 11) * 0.6
    sfx = np.zeros(int(dur * C.SR)); sfx += fx.snap(dur, Tp, amp=0.5)
    fx.place(sfx, 'riser', max(0, Tp - 1.9), 0.4); fx.place(sfx, 'tension', Tp + 0.5, 0.35); fx.place(sfx, 'tension', Tp + 4.5, 0.3)
    fx.place(sfx, 'bass2', outT(E['pull'] + 12), 0.6); fx.place(sfx, 'ding', n / C.FPS + 0.1, 0.5)
    mus = fx.music(dur, bpm=124, key=44, drop=Tp, amp=0.2, mood='alt')
    comp.finish(vid.mixdown(dur, None, [mot, sfx * 0.85, mus]), f'{ROOT}/out/tug.mp4')
    json.dump(E, open(comp.out / 'facts.json', 'w'), indent=1)
    Image.open(comp.out / f'{int(outT(E["pull"] + 6) * C.FPS):05d}.jpg').save(f'{ROOT}/out/tug_peek.jpg'); print('ok', dur)
