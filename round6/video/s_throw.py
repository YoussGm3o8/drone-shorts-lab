import sys, os, json, math; ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.path.insert(0, os.path.join(ROOT, 'lib'))
import numpy as np, render as R, logs as L, comp as C
from PIL import Image
from pathlib import Path
stage = sys.argv[1] if len(sys.argv) > 1 else 'all'
HF = 0.85
def plan(run, segs, cam_fn):
    P = R.load_poses(f'{ROOT}/runs/{run}/poses.csv'); tr = {k: R.Track(v) for k, v in P.items()}
    M = L.load_mav(f'{ROOT}/runs/{run}/mav_d0.jsonl')
    st, sv = L.series(M, 'SERVO_OUTPUT_RAW', 'servo1_raw', 'servo2_raw', 'servo3_raw', 'servo4_raw')
    ts, starts = R.timewarp(segs)
    pwm = np.array([np.interp(ts, st, sv[:, i]) for i in range(4)]).T
    spinning = pwm.mean(1) > 1060
    ents = R.drone_entries_props(tr, 'd0', 'd0', ts, spinning)
    d = tr['d0__base_link'].pos(ts)
    cam, tgt = cam_fn(ts, d)
    q = np.array([R.look_at(c, g) for c, g in zip(cam, tgt)])
    ents['cam'] = (cam, q)
    return dict(ts=ts, starts=starts, ents=ents, pwm=pwm, M=M, tr=tr, cam=cam, q=q)

def chase(d, off, lag=25, aim=7, z_min=0.35):
    tgt = R.smooth_cam(d + [0, 0, 0.05], aim)
    c = R.smooth_cam(d, lag) + np.asarray(off)
    c[:, 2] = np.maximum(c[:, 2], z_min)
    return c, tgt
def cam_easy(ts, d): return chase(d, [-1.0, -2.1, 0.75], lag=11)
def cam_spin(ts, d): return chase(d, [0.9, -2.2, 0.7], lag=11)

SEG_E = [(61.2, 62.15, 1.0), (62.15, 63.3, 0.35), (63.3, 67.0, 1.0)]
SEG_S = [(61.6, 62.15, 1.0), (62.15, 63.6, 0.3), (63.6, 71.5, 1.6)]
models = R.drone_models_props('d0')
scene = R.scenery_default(3)
A = plan('throw_easy', SEG_E, cam_easy); B = plan('throw_spin', SEG_S, cam_spin)
if stage in ('all', 'render'):
    for nm, X in (('throw_e', A), ('throw_s', B)):
        if os.path.exists(f'{ROOT}/renders/{nm}/done.json') and stage != 'render': continue
        w = R.render_world(scene, models, cam_hfov=HF)
        fr = R.render(nm, w, X['ents'], len(X['ts']))
        json.dump([str(f) for f in fr], open(f'{ROOT}/renders/{nm}/done.json', 'w'))
if stage in ('all', 'comp'):
    out = Path(f'{ROOT}/out/throw'); out.mkdir(parents=True, exist_ok=True)
    for f in out.glob('*.jpg'): f.unlink()
    fA = json.load(open(f'{ROOT}/renders/throw_e/done.json')); fB = json.load(open(f'{ROOT}/renders/throw_s/done.json'))
    k = 0; events = []
    def tl(X, simt):  # output frame index for sim time
        return int(np.argmin(np.abs(X['ts'] - simt)))
    def speedtag(X, i):
        t = X['ts'][i]
        for a, b, sp in (SEG_E if X is A else SEG_S):
            if a <= t < b: return sp
        return 1.0
    def fmt(sp): return {1.0: '1x', 0.35: 'SLOW 0.35x', 0.3: 'SLOW 0.3x', 1.6: '1.6x'}.get(sp, f'{sp}x')
    def det(X, key):
        return [t for t, s in L.texts(X['M']) if key in s][0]
    eA = dict(det=det(A, 'throw detected'), up=det(A, 'uprighted'), pos=det(A, 'height achieved'))
    eB = dict(det=det(B, 'throw detected'), upr=det(B, 'uprighting'), up=det(B, 'uprighted'), pos=det(B, 'height achieved'))
    REL = 62.25
    def drift(X, t0, t1):
        p0 = X['tr']['d0__base_link'].pos(t0); p1 = X['tr']['d0__base_link'].pos(t1); return float(np.linalg.norm((p1 - p0)[:2]))
    dB = drift(B, eB['up'], 75.0)
    print('events A', eA, 'B', eB, 'drift B', dB)
    nA, nB = len(fA), len(fB); NE = int(2.6 * C.FPS)
    total = nA + nB + NE
    aud_t = []  # (output time, mean pwm)
    for i in range(total):
        if i < nA: X, fr, j = A, fA, i
        elif i < nA + nB: X, fr, j = B, fB, i - nA
        else: X, fr, j = B, fB, nB - 1
        img = C.grade(Image.open(fr[j]))
        C.vignette(img, 0.3)
        t = X['ts'][j]; sec = j / C.FPS
        C.badge(img)
        if i < nA + nB: C.tag(img, fmt(speedtag(X, j)))
        pw = X['pwm'][j].mean()
        if X is A:
            if t < eA['det']: C.caption(img, 'Motors off. I throw it.', y=1190, t=sec, hl={'off.': C.RED, 'off': C.RED, 'throw': C.YEL})
            if t < eA['det']: C.pill(img, 'THROW MODE · MOTORS OFF', C.W / 2, 330, bg=(30, 32, 40))
            else: C.pill(img, 'THROW DETECTED', C.W / 2, 330, bg=C.GRN, fg=(10, 20, 10))
            if eA['det'] <= t and sec < 9: C.caption(img, f'It caught itself {eA["det"] - REL:.1f} s after release', y=1190, t=(t - eA['det']) / 0.35, hl={f'{eA["det"] - REL:.1f}': C.YEL, 's': C.YEL})
            rows = [('MOTORS', f'{int((pw - 1000) / 10)}%', C.GRN if pw > 1060 else C.RED), ('HEIGHT', f'{X["tr"]["d0__base_link"].pos(t)[2]:.1f} m', None)]
            C.panel(img, 60, 1300, 'EASY THROW', C.YEL, rows, w=460)
        elif i < nA + nB:
            if t < eB['det']: C.caption(img, 'Now throw it tumbling.', y=1190, t=sec, hl={'tumbling.': C.RED})
            if t < eB['det']: C.pill(img, 'THROW MODE · MOTORS OFF', C.W / 2, 330, bg=(30, 32, 40))
            elif t < eB['up']: C.pill(img, 'UPRIGHTING', C.W / 2, 330, bg=C.ORG, fg=(25, 15, 0))
            elif t < eB['pos']: C.pill(img, 'LEVEL · HOLDING HEIGHT', C.W / 2, 330, bg=C.GRN, fg=(10, 20, 10))
            else: C.pill(img, 'BRAKING · HOLDING POSITION', C.W / 2, 330, bg=C.BLU, fg=(5, 15, 30))
            if eB['det'] <= t < eB['up']: C.caption(img, 'Upside down. It starts anyway.', y=1190, t=(t - eB['det']) / 0.3, hl={'upside': C.RED, 'down.': C.RED})
            if eB['up'] <= t < eB['up'] + 1.2: C.caption(img, f'Upright {eB["up"] - REL:.1f} s after release', y=1190, t=(t - eB['up']) / 0.3, hl={f'{eB["up"] - REL:.1f}': C.YEL})
            if t >= eB['up'] + 1.2: C.caption(img, f'But it drifts {dB:.0f} m before it brakes', y=1190, t=(t - eB['up'] - 1.2) / 1.6, hl={f'{dB:.0f}': C.RED, 'm': C.RED, 'brakes': C.BLU})
            tilt = math.degrees(math.acos(np.clip(1 - 2 * (X['ents']['d0__base_link'][1][j][1] ** 2 + X['ents']['d0__base_link'][1][j][2] ** 2), -1, 1)))
            rows = [('MOTORS', f'{int((pw - 1000) / 10)}%', C.GRN if pw > 1060 else C.RED), ('TILT', f'{tilt:.0f}°', C.RED if tilt > 60 else None), ('HEIGHT', f'{X["tr"]["d0__base_link"].pos(t)[2]:.1f} m', None)]
            C.panel(img, 60, 1300, 'TUMBLE THROW', C.RED, rows, w=460)
        else:
            C.endcard(img, 'Next step: throw it into the wind', 'Setup in pinned comment')
        img.convert('RGB').save(out / f'{i:05d}.jpg', quality=93)
        # audio: real time per output frame
        sp = speedtag(X, j) if i < nA + nB else 1.0
        aud_t.append(((pw - 1000) / 1000 if i < nA + nB else 0.0, sp))
    dur = total / C.FPS
    a = np.array(aud_t); tt = np.arange(total) / C.FPS
    rs = lambda t: np.interp(t, tt, a[:, 0]) * 1.25
    pitch = lambda t: np.interp(t, tt, np.where(a[:, 1] < 0.5, 0.55, 1.0))
    mot = C.motor_audio(dur, lambda t: rs(t) * pitch(t), gain_fn=lambda t: np.where(t < (nA + nB) / C.FPS, 1, 0))
    wh = C.whoosh(dur, [tl(A, 62.0) / C.FPS, (nA + tl(B, 62.0)) / C.FPS], amp=0.5)
    bl = C.blip(dur, [tl(A, eA['det']) / C.FPS, (nA + tl(B, eB['det'])) / C.FPS, (nA + tl(B, eB['up'])) / C.FPS], f=990)
    land = C.thud(dur, [], 0)
    mix = mot + wh + bl + C.bed(dur, amp=0.12)
    C.write_wav(out / 'a.wav', mix)
    C.encode(out, out / 'a.wav', f'{ROOT}/out/throw.mp4')
    Image.open(out / f'{int(nA + tl(B, 62.6)):05d}.jpg').save(f'{ROOT}/out/throw_peek.jpg')
    print('ok', dur)
