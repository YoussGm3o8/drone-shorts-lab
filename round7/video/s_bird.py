"""Short: a sparrow, a pigeon and a Canada goose hit a hovering drone at 50 km/h (ArduCopter SITL + Gazebo physics)."""
import sys, os, json, math; ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.path.insert(0, os.path.join(ROOT, 'lib'))
import numpy as np, render as R, comp as C, fx, vid, birdvis as BV, logs as L
from PIL import Image
from pathlib import Path
stage = sys.argv[1] if len(sys.argv) > 1 else 'all'
HF = 0.62; TK = 70.0; VB = 14.0; D = 9.0; SUB = 2
BIRDS = {'sparrow': (0.03, 0.05), 'pigeon': (0.45, 0.11), 'goose': (3.5, 0.2)}
NAME = {'sparrow': 'SPARROW', 'pigeon': 'PIGEON', 'goose': 'CANADA GOOSE'}
GRAMS = {'sparrow': '30 g', 'pigeon': '450 g', 'goose': '3.5 kg'}
FEATHER = {'sparrow': (150, 112, 80), 'pigeon': (175, 180, 192), 'goose': (140, 122, 104)}
SEGS = {   # (sim t0, t1, playback speed)
    'sparrow': [(70.05, 70.5, 1.0), (70.5, 70.85, 0.15), (70.85, 72.0, 1.0)],
    'pigeon':  [(70.15, 70.5, 1.0), (70.5, 70.85, 0.15), (70.85, 73.8, 1.0)],
    'goose':   [(70.15, 70.5, 1.0), (70.5, 70.9, 0.12), (70.9, 72.4, 0.5), (72.4, 79.6, 1.0)],
}
COL = {'sparrow': C.GRN, 'pigeon': C.ORG, 'goose': C.RED}

def hit_time(tr):
    b = tr['bird__l']; tt = np.arange(TK + 0.1, TK + 2, 0.002)
    v = np.linalg.norm(np.diff(b.pos(tt), axis=0), axis=1) / 0.002          # bird speed: first big drop = contact
    return float(tt[1:][np.argmax(v < VB * 0.9)])

def plan(kind, segs, sub=SUB):
    run = f'bird_{kind}'; tr = vid.tracks(run); M = vid.mav(run); off = vid.offset(tr, M)
    m, r = BIRDS[kind]; th = hit_time(tr)
    ts, starts = vid.warp(segs, sub)
    ents = R.drone_entries_props(tr, 'd0', 'd0', ts, vid.spin(M, ts, off))
    bp = tr['bird__l'].pos(ts); bq = tr['bird__l'].quat_wxyz(ts)
    pre = ts < TK; bp[pre, 0] = -D + VB * (ts[pre] - TK)        # the bird flies in (in the sim it waits on a hidden perch until TK)
    low = bp[:, 2] < r + 0.03
    if low.any():   # once down it skids to a stop instead of rolling forever as a frictionless sphere
        g0 = int(np.argmax(low)); tg = ts[g0]; v = (tr['bird__l'].pos(tg + 0.05) - tr['bird__l'].pos(tg - 0.05)) / 0.1; v[2] = 0
        dt = np.maximum(ts - tg, 0); k = 0.35 * (1 - np.exp(-dt / 0.35)); after = ts > tg
        bp[after] = bp[g0] + np.outer(k[after], v); bp[after, 2] = r; bq[after] = bq[g0]
    ents.update(BV.entries('bird', kind, r, bp, bq, ts, th))
    b = tr['d0__base_link']; d = b.pos(ts)
    sp = np.linalg.norm(b.pos(ts + 0.1) - b.pos(ts - 0.1), axis=1) / 0.2
    sp = R.smooth_cam(np.c_[sp, sp, sp], 31 * sub + 1)[:, 0]
    cx = R.smooth_cam(d, 9 * sub + 1)
    back = 3.6 + 2.6 * np.tanh(sp / 9.0)                         # dolly out while it is thrown (capped near 6 m)
    cam = cx + np.c_[np.full(len(ts), 0.9), -back, -0.5 + 0.35 * np.tanh(sp / 9.0)]; tgt = cx + np.array([-0.7, 0, 0.12])
    q = np.array([R.look_at(c, g) for c, g in zip(cam, tgt)]); ents['cam'] = (cam, q)
    return dict(kind=kind, run=run, tr=tr, M=M, off=off, ts=ts, starts=starts, ents=ents, cam=cam, q=q, th=th, segs=segs, sub=sub, m=m, r=r, bp=bp)

def world(kind):
    models = R.drone_models_props('d0') + BV.models('bird', kind, BIRDS[kind][1])
    return R.render_world(R.scenery_default(7), models, cam_hfov=HF)

def tilt_of(rot):
    e = np.atleast_2d(rot.as_euler('xyz'))
    return np.degrees(np.arccos(np.clip(np.cos(e[:, 0]) * np.cos(e[:, 1]), -1, 1)))

def facts(X):
    b = X['tr']['d0__base_link']; th = X['th']; home = b.pos(th - 0.3)
    tt = np.arange(th, min(th + 9, b.t[-1]), 0.01); P = b.pos(tt); dh = np.linalg.norm(P[:, :2] - home[:2], axis=1)
    tilt = tilt_of(b.rot(tt))
    imax = int(dh.argmax()); back = np.where((dh < 1.0) & (tt > tt[imax]))[0]
    return dict(hit=th, push=float(dh.max()), tilt=float(tilt.max()), drop=float(home[2] - P[:, 2].min()),
                back=float(tt[back[0]] - th) if len(back) and dh.max() > 2 else None)

ORDER = ['sparrow', 'pigeon', 'goose']
if stage == 'facts':
    for k in ORDER: print(k, facts(plan(k, SEGS[k], 1)))
if stage == 'all' or stage.startswith('render'):
    kinds = ORDER if ':' not in stage else stage.split(':')[1].split(',')
    for k in kinds:
        X = plan(k, SEGS[k]); vid.do_render(f'bird_{k}', world(k), X['ents'], len(X['ts']), force=stage != 'all')

if stage in ('comp', 'all'):
    Xs = [plan(k, SEGS[k]) for k in ORDER]; F = {X['kind']: facts(X) for X in Xs}; print(json.dumps(F, indent=1))
    clips = [(X, vid.Comp(f'bird_{X["kind"]}_src', vid.do_render(f'bird_{X["kind"]}', None, None, 0), SUB)) for X in Xs]
    NE = int(2.6 * C.FPS); starts = []; n = 0
    for X, cp in clips: starts.append(n); n += cp.n
    total = n + NE; dur = total / C.FPS
    def local(i):
        for k in range(len(clips) - 1, -1, -1):
            if i >= starts[k]: return k, i - starts[k]
    def speed(X, t):
        for a, b, s in X['segs']:
            if a <= t < b: return s
        return 1.0
    def out_t(k, t):   # output time (s) of sim time t in clip k
        X = clips[k][0]; j = int(np.argmin(np.abs(X['ts'] - t))) // SUB; return (starts[k] + j) / C.FPS
    hits = []; flashes = []; parts = fx.Particles(3); imp = {}
    for k, (X, cp) in enumerate(clips):
        th = X['th']; T = out_t(k, th); j = int(np.argmin(np.abs(X['ts'] - th)))
        uv, ok = R.project(X['cam'][j], X['q'][j], X['bp'][j] + [X['r'], 0, 0], HF); u, v = uv[0]
        s = {'sparrow': 0.25, 'pigeon': 0.6, 'goose': 1.2}[X['kind']]
        hits.append((T, s)); imp[k] = (T, u, v)
        if X['kind'] != 'sparrow': flashes.append(T)
        nf = {'sparrow': 18, 'pigeon': 45, 'goose': 90}[X['kind']]
        parts.burst(T, u, v, nf, 'feather', FEATHER[X['kind']], speed=260 + 300 * s, life=2.6, vx=120)
        if X['kind'] == 'goose': parts.burst(T, u, v, 30, 'spark', (255, 240, 200), speed=1100, life=0.5)
    gF = F['goose']; pF = F['pigeon']; sF = F['sparrow']
    def draw(i):
        if i >= n:   # end card on the held last frame
            img = vid.polish(clips[-1][1].base(clips[-1][1].n - 1), i / C.FPS)
            C.endcard(img, 'Next step: a whole flock'); return img
        k, j = local(i); X, cp = clips[k]; t = X['ts'][j * SUB]; T = i / C.FPS; kind = X['kind']; th = X['th']
        img = cp.base(j)
        img = fx.zoom_punch(img, T, [imp[k][0]], k=0.07 if kind == 'goose' else 0.03)
        img = vid.polish(img, T, hits=hits, flashes=flashes)
        parts.draw(img, T)
        sp = speed(X, t)
        if kind == 'goose' and th < t < th + 1.4: img = fx.speed_lines(img, T, min(1, 1.6 * (1 - (t - th) / 1.4)))
        C.badge(img); C.tag(img, '1x' if sp == 1 else f'SLOW {sp}x' if sp < 1 else f'{sp}x')
        C.pill(img, f'{k + 1}/3  ·  {NAME[kind]}  ·  {GRAMS[kind]}', C.W / 2, 330, bg=COL[kind], fg=(15, 15, 15) if kind != 'goose' else C.WHT)
        sec = j / C.FPS; ta = t - th; since = lambda tt: T - out_t(k, tt)
        if kind == 'sparrow':
            if t < th: C.caption(img, 'Birds vs a hovering drone at 50 km/h', t=sec, hl={'50': C.YEL, 'km/h': C.YEL})
            else: C.caption(img, f'Sparrow: it moved {sF["push"] * 100:.0f} cm', t=since(th), hl={f'{sF["push"] * 100:.0f}': C.GRN, 'cm': C.GRN})
        elif kind == 'pigeon':
            if t < th: C.caption(img, '15x heavier', t=sec, hl={'15x': C.ORG})
            else: C.caption(img, f'Pigeon: shoved {pF["push"]:.1f} m, tilted {pF["tilt"]:.0f}°', t=since(th),
                            hl={f'{pF["push"]:.1f}': C.ORG, 'm,': C.ORG, f'{pF["tilt"]:.0f}°': C.ORG})
        else:
            if t < th: C.caption(img, 'Now a Canada goose', t=sec, hl={'goose': C.RED})
            elif ta < 0.6: pass
            elif ta < 4.2: C.caption(img, f'Thrown {gF["push"]:.0f} m. Tilted {gF["tilt"]:.0f}°', t=since(th + 0.6),
                                     hl={f'{gF["push"]:.0f}': C.RED, 'm.': C.RED, f'{gF["tilt"]:.0f}°': C.RED})
            elif gF['back'] and ta < gF['back']: C.caption(img, 'And it still flies home', t=since(th + 4.2), hl={'home': C.GRN})
            elif gF['back']: C.caption(img, f'Back in place {gF["back"]:.0f} s later', t=since(th + gF['back']), hl={f'{gF["back"]:.0f}': C.GRN, 's': C.GRN})
        b = X['tr']['d0__base_link']; home = b.pos(th - 0.3); p = b.pos(t)
        tilt = float(tilt_of(b.rot(t))[0]); push = float(np.linalg.norm(p[:2] - home[:2])) if t > th else 0.0
        C.panel(img, 60, 1320, 'DRONE  1.5 kg', C.WHT, [('BIRD SPEED', '50 km/h', None), ('PUSHED', f'{push:.2f} m', COL[kind] if push > 0.3 else None),
                                                        ('TILT', f'{tilt:.0f}°', COL[kind] if tilt > 10 else None)], w=470)
        return img
    comp = vid.Comp('bird', [], 1)
    for f in comp.out.glob('*.jpg'): f.unlink()
    for i in range(total): draw(i).convert('RGB').save(comp.out / f'{i:05d}.jpg', quality=93)
    # ---------- audio ----------
    tt = np.arange(total) / C.FPS; thr = []; slow = []
    for i in range(total):
        if i >= n: thr.append(0.0); slow.append(1.0); continue
        k, j = local(i); X = clips[k][0]; t = X['ts'][j * SUB]
        st, sv = L.series(X['M'], 'SERVO_OUTPUT_RAW', 'servo1_raw', 'servo2_raw', 'servo3_raw', 'servo4_raw')
        pw = np.interp(t - X['off'], st, sv.mean(1)); thr.append((pw - 1000) / 1000 * 1.5); slow.append(speed(X, t))
    thr = np.array(thr); slow = np.array(slow); pf = np.where(slow < 0.3, 0.55, np.where(slow < 1, 0.8, 1.0))
    mot = C.motor_audio(dur, lambda t: np.interp(t, tt, thr * pf), gain_fn=lambda t: np.interp(t, tt, (thr > 0) * 0.9))
    sfx = np.zeros(int(dur * C.SR)); gT = imp[2][0]
    for k, (X, cp) in enumerate(clips):
        T = imp[k][0]; kind = X['kind']
        fx.place(sfx, 'whoosh', max(0, T - 0.45), gain=0.5 if kind != 'goose' else 0.9, rate=1.0 if kind != 'goose' else 0.8)
        if kind == 'sparrow': fx.place(sfx, 'tom', T, 0.5, rate=1.6); fx.place(sfx, 'swish', T + 0.05, 0.4)
        if kind == 'pigeon': fx.place(sfx, 'thud', T, 0.8, rate=1.2); fx.place(sfx, 'swish', T + 0.05, 0.6); fx.place(sfx, 'bounce', T + 0.1, 0.3)
        if kind == 'goose':
            fx.place(sfx, 'riser', max(0, T - 1.97), 0.6); fx.place(sfx, 'crash', T, 1.0); fx.place(sfx, 'thud', T, 1.0, rate=0.8)
            fx.place(sfx, 'subdrop', T, 0.9); fx.place(sfx, 'swish', T + 0.1, 0.7); fx.place(sfx, 'wind', T + 0.3, 0.35)
    fx.place(sfx, 'ding', n / C.FPS + 0.1, 0.5)
    mus = fx.music(dur, bpm=122, key=45, drop=starts[1] / C.FPS - 0.2, stop=gT, amp=0.2)
    mus = fx.duck(mus, [imp[k][0] for k in range(3)], depth=0.5)
    mix = vid.mixdown(dur, None, [mot * 0.8, sfx * 0.85, mus])
    comp.finish(mix, f'{ROOT}/out/bird.mp4')
    json.dump(F, open(comp.out / 'facts.json', 'w'), indent=1)
    Image.open(comp.out / f'{int(gT * C.FPS) + 4:05d}.jpg').save(f'{ROOT}/out/bird_peek.jpg')
    print('ok', dur)
