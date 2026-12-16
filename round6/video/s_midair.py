import sys, os, json, math; ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.path.insert(0, os.path.join(ROOT, 'lib'))
import numpy as np, render as R, logs as L, comp as C
from PIL import Image
from pathlib import Path
stage = sys.argv[1] if len(sys.argv) > 1 else 'all'
HF = 0.7
B_BODY, B_ACC = (0.2, 0.45, 0.95), (1.0, 0.8, 0.1)
def plan(run, segs, off):
    P = R.load_poses(f'{ROOT}/runs/{run}/poses.csv'); tr = {k: R.Track(v) for k, v in P.items()}
    M0 = L.load_mav(f'{ROOT}/runs/{run}/mav_d0.jsonl'); M1 = L.load_mav(f'{ROOT}/runs/{run}/mav_d1.jsonl')
    ts, starts = R.timewarp(segs)
    ents = {}
    for v, M in (('d0', M0), ('d1', M1)):
        st, sv = L.series(M, 'SERVO_OUTPUT_RAW', 'servo1_raw', 'servo2_raw', 'servo3_raw', 'servo4_raw')
        spin = np.array([np.interp(ts, st, sv[:, i]) for i in range(4)]).T.mean(1) > 1060
        ents.update(R.drone_entries_props(tr, v, v, ts, spin))
    a = tr['d0__base_link'].pos(ts); b = tr['d1__base_link'].pos(ts)
    cam = R.smooth_cam(a, 13) + np.asarray(off); cam[:, 2] = np.maximum(cam[:, 2], 0.4)
    tgt = R.smooth_cam(a + [10.0, 0.0, -3.0], 9)
    q = np.array([R.look_at(c, g) for c, g in zip(cam, tgt)]); ents['cam'] = (cam, q)
    return dict(ts=ts, ents=ents, tr=tr, M0=M0, M1=M1, a=a, b=b, cam=cam, q=q, segs=segs)
SEG0 = [(56.4, 59.7, 1.0), (59.7, 61.3, 0.35), (61.3, 63.5, 1.0)]
SEG1 = [(56.4, 57.6, 1.0), (57.6, 62.9, 1.5), (62.9, 64.5, 0.5), (64.5, 66.0, 1.0)]
OFF = [-3.2, -0.35, 0.6]
A = plan('midair_0', SEG0, OFF); B = plan('midair_1', SEG1, OFF)
models = R.drone_models_props('d0') + R.drone_models_props('d1', body=B_BODY, accent=B_ACC)
scene = R.scenery_default(11)
if stage in ('all', 'render'):
    for nm, X in (('midair_a', A), ('midair_b', B)):
        if os.path.exists(f'{ROOT}/renders/{nm}/done.json') and stage != 'render': continue
        w = R.render_world(scene, models, cam_hfov=HF)
        fr = R.render(nm, w, X['ents'], len(X['ts']))
        json.dump([str(f) for f in fr], open(f'{ROOT}/renders/{nm}/done.json', 'w'))
def gap(X, t): return float(np.linalg.norm(X['tr']['d0__base_link'].pos(t) - X['tr']['d1__base_link'].pos(t)))
def closing(X, t):
    a, b = X['tr']['d0__base_link'], X['tr']['d1__base_link']
    va = (a.pos(t + .05) - a.pos(t - .05)) / .1; vb = (b.pos(t + .05) - b.pos(t - .05)) / .1
    pa, pb = a.pos(t), b.pos(t); u = (pb - pa) / max(1e-6, np.linalg.norm(pb - pa))
    return float(np.dot(va - vb, u)) * 3.6
def facts():
    tt = np.arange(57, 63, 0.01); g = np.array([gap(A, t) for t in tt]); hit = float(tt[np.argmax(g < 0.6)])
    m = [m['_bt'] for m in B['M0']['HEARTBEAT'] if m['custom_mode'] == 19][0]
    tb = np.arange(58, 66, 0.01); gb = np.array([gap(B, t) for t in tb]); tmin = float(tb[gb.argmin()])
    ga = A['tr']['d0__base_link'].pos(np.arange(hit, 66, 0.01))[:, 2]; tg = hit + 0.01 * int(np.argmax(ga < 0.3))
    return dict(hit=hit, close_kmh=closing(A, hit - 0.3), avoid_t=float(m), avoid_gap=gap(B, m), pass_t=tmin, pass_gap=float(gb.min()),
                vert=float(abs(B['tr']['d0__base_link'].pos(tmin)[2] - B['tr']['d1__base_link'].pos(tmin)[2])), ground_a=tg)
if stage in ('all', 'comp', 'facts'):
    F = facts(); print(json.dumps(F))
if stage in ('all', 'comp'):
    out = Path(f'{ROOT}/out/midair'); out.mkdir(parents=True, exist_ok=True)
    for f in out.glob('*.jpg'): f.unlink()
    json.dump(F, open(out / 'facts.json', 'w'))
    fA = json.load(open(f'{ROOT}/renders/midair_a/done.json')); fB = json.load(open(f'{ROOT}/renders/midair_b/done.json'))
    nA, nB = len(fA), len(fB); NE = int(2.6 * C.FPS); total = nA + nB + NE
    def tl(X, t): return int(np.argmin(np.abs(X['ts'] - t)))
    def sp(X, t):
        for a, b, s in X['segs']:
            if a <= t < b: return s
        return 1.0
    def fmt(s): return '1x' if s == 1 else (f'SLOW {s}x' if s < 1 else f'{s}x')
    K = f"{F['close_kmh']:.0f}"; AG = f"{F['avoid_gap']:.0f}"; PG = f"{F['pass_gap']:.1f}"
    aud = []
    for i in range(total):
        if i < nA: X, fr, j = A, fA, i
        elif i < nA + nB: X, fr, j = B, fB, i - nA
        else: X, fr, j = B, fB, nB - 1
        img = C.grade(Image.open(fr[j])); C.vignette(img, 0.3)
        t = X['ts'][j]; sec = j / C.FPS
        C.badge(img)
        g = gap(X, t)
        if i < nA + nB:
            C.tag(img, fmt(sp(X, t)))
            # tag the other drone while it is far away
            uv, ok = R.project(X['cam'][j], X['q'][j], X['tr']['d1__base_link'].pos(t), HF)
            u, v = uv[0]
            if ok[0] and g > 9 and 80 < u < 1000 and 420 < v < 1200:
                C.marker(img, u, v, col=C.BLU, r=30, label='DRONE B', alpha=int(255 * min(1, (g - 9) / 4)))
        if X is A:
            if t < F['hit']: C.pill(img, 'AVOIDANCE OFF', C.W / 2, 330, bg=C.RED)
            else: C.pill(img, 'MIDAIR COLLISION', C.W / 2, 330, bg=C.RED)
            if sec < 2.6: C.caption(img, 'Two drones. Same height. Head on.', y=1190, t=sec, hl={'Head': C.RED, 'on.': C.RED})
            elif t < F['hit']: C.caption(img, f'No avoidance. Closing at {K} km/h', y=1190, t=sec - 2.6, hl={'No': C.RED, 'avoidance.': C.RED, K: C.YEL, 'km/h': C.YEL})
            elif t < F['hit'] + 1.0: pass
            else: C.caption(img, 'Both of them. Straight down.', y=1190, t=(t - F['hit'] - 1.0) * 1.5, hl={'Straight': C.RED, 'down.': C.RED})
            C.panel(img, 60, 1300, 'NO AVOIDANCE', C.RED, [('GAP', f'{g:.1f} m', C.RED if g < 10 else None), ('CLOSING', f'{max(0, closing(X, t)):.0f} km/h', None)], w=460)
        elif i < nA + nB:
            if t < F['avoid_t']: C.pill(img, 'AVOIDANCE ON · ADS-B', C.W / 2, 330, bg=C.GRN, fg=(10, 20, 10))
            elif t < F['pass_t'] + 0.6: C.pill(img, 'THREAT · CLIMB / DESCEND', C.W / 2, 330, bg=C.ORG, fg=(25, 15, 0))
            else: C.pill(img, 'CLEAR · BACK ON COURSE', C.W / 2, 330, bg=C.GRN, fg=(10, 20, 10))
            if sec < 2.0: C.caption(img, 'Same flight. Avoidance on.', y=1190, t=sec, hl={'Avoidance': C.GRN, 'on.': C.GRN})
            elif t < F['avoid_t'] + 1.5: C.caption(img, f'It reacts with {AG} m between them', y=1190, t=(t - F['avoid_t']) / 1.5 + 0.2, hl={AG: C.YEL, 'm': C.YEL})
            elif t < F['pass_t'] - 0.4: C.caption(img, 'One climbs. One drops.', y=1190, t=(t - F['avoid_t'] - 1.5) / 1.5, hl={'climbs.': C.GRN, 'drops.': C.BLU})
            else: C.caption(img, f'Missed by {PG} m', y=1190, t=(t - F['pass_t'] + 0.4) / 0.5, hl={PG: C.GRN, 'm': C.GRN})
            C.panel(img, 60, 1300, 'ADS-B AVOIDANCE', C.GRN, [('GAP', f'{g:.1f} m', C.GRN if g < 10 else None), ('CLOSING', f'{max(0, closing(X, t)):.0f} km/h', None)], w=460)
        else:
            C.endcard(img, 'Next step: three drones, one crossing', 'Setup in pinned comment')
        img.convert('RGB').save(out / f'{i:05d}.jpg', quality=93)
        aud.append((1.0 if i < nA + nB else 0.0, sp(X, t) if i < nA + nB else 1.0, 1.0 if (X is A and i < nA and t > F['hit'] + 0.4) else 0.0))
    dur = total / C.FPS; a = np.array(aud); tt = np.arange(total) / C.FPS
    pitch = lambda t: np.interp(t, tt, np.where(a[:, 1] < 0.5, 0.6, 1.0))
    mot = C.motor_audio(dur, lambda t: 0.62 * pitch(t) * (1 + 0.25 * np.interp(t, tt, a[:, 2])), gain_fn=lambda t: np.interp(t, tt, a[:, 0]))
    hitT = tl(A, F['hit']) / C.FPS
    mix = (mot + C.thud(dur, [hitT, tl(A, F['ground_a']) / C.FPS], amp=0.9) + C.whoosh(dur, [hitT - 0.5, (nA + tl(B, F['pass_t'])) / C.FPS - 0.3], amp=0.5)
           + C.blip(dur, [(nA + tl(B, F['avoid_t'])) / C.FPS], f=990) + C.bed(dur, amp=0.12))
    C.write_wav(out / 'a.wav', mix)
    C.encode(out, out / 'a.wav', f'{ROOT}/out/midair.mp4')
    Image.open(out / f'{tl(A, F["hit"] - 0.25):05d}.jpg').save(f'{ROOT}/out/midair_peek.jpg')
    print('ok', dur)
