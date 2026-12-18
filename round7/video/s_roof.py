"""Short: auto-LAND on a 10, 25 and 35 degree roof (ArduCopter SITL LAND mode + Gazebo contact and friction, mu 0.6)."""
import sys, os, json, math; ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.path.insert(0, os.path.join(ROOT, 'lib'))
import numpy as np, render as R, comp as C, fx, vid, logs as L, r7
from PIL import Image, ImageDraw
stage = sys.argv[1] if len(sys.argv) > 1 else 'all'
HF = 0.32; SUB = 1
ORDER = [10, 25, 35]
COL = {10: C.GRN, 25: C.ORG, 35: C.RED}

def tilt_of(rot):
    e = np.atleast_2d(rot.as_euler('xyz')); return np.degrees(np.arccos(np.clip(np.cos(e[:, 0]) * np.cos(e[:, 1]), -1, 1)))

def events(p):
    run = f'roof_{p}'; tr = vid.tracks(run); b = tr['d0__base_link']
    M = vid.mav(run); off = vid.offset(tr, M)
    lt = float(open(f'{ROOT}/runs/{run}/land_t.txt').read()) + off
    tt = np.arange(lt, b.t[-1], 0.01); P = b.pos(tt); tilt = tilt_of(b.rot(tt))
    tc = float(tt[np.argmax(tilt > 4)]) if (tilt > 4).any() else float(tt[np.argmax(P[:, 2] < r7.roof_point(0, 12, p)[2] + 0.3)])
    after = tt > tc; Pa = P[after]; ta = tt[after]
    fell = bool(Pa[:, 2].min() < 1.0)
    tg = float(ta[np.argmax(Pa[:, 2] < 1.0)]) if fell else None
    sp = np.linalg.norm(np.diff(Pa, axis=0), axis=1) / 0.01
    still = np.where(sp < 0.05)[0]; ts_ = float(ta[still[still > 10][0]]) if len(still[still > 10]) else float(ta[-1])
    slide = float(np.linalg.norm(Pa[min(len(Pa) - 1, int((ts_ - tc) / 0.01)), :2] - Pa[0, :2])) if not fell else float(abs(Pa[np.argmax(Pa[:, 2] < 1.0), 1] - Pa[0, 1]))
    return dict(p=p, lt=lt, tc=tc, fell=fell, tg=tg, tstill=ts_, slide=slide, maxtilt=float(tilt[after].max()))

def segs_for(E):
    tc = E['tc']; end = (E['tg'] + 2.2) if E['fell'] else (tc + 3.5)
    s = [(tc - 2.6, tc - 0.4, 1.5), (tc - 0.4, tc + 0.8, 0.35)]
    if E['fell']: s += [(tc + 0.8, E['tg'] - 1.0, 2.0), (E['tg'] - 1.0, E['tg'] + 0.5, 0.5), (E['tg'] + 0.5, end, 1.0)]
    else: s += [(tc + 0.8, end, 1.0)]
    return s

def plan(p, sub=SUB):
    E = events(p); run = f'roof_{p}'; tr = vid.tracks(run); M = vid.mav(run); off = vid.offset(tr, M)
    segs = segs_for(E); ts, starts = vid.warp(segs, sub)
    ents = R.drone_entries_props(tr, 'd0', 'd0', ts, vid.spin(M, ts, off))
    d = tr['d0__base_link'].pos(ts); cx = R.smooth_cam(d, 15 * sub + 1)
    # side-on to the slope, close: follows the drone down the roof and off the edge
    tgt = np.c_[np.zeros(len(ts)), cx[:, 1] - 0.4, np.maximum(cx[:, 2] - 0.5, 0.8)]
    cam = np.c_[np.full(len(ts), 13.0), tgt[:, 1] - 2.5, tgt[:, 2] + 1.8]
    q = np.array([R.look_at(c, g) for c, g in zip(cam, tgt)]); ents['cam'] = (cam, q)
    st, sv = L.series(M, 'SERVO_OUTPUT_RAW', 'servo1_raw', 'servo2_raw', 'servo3_raw', 'servo4_raw')
    thr = np.clip((np.interp(ts - off, st, sv.mean(1)) - 1000) / 950, 0, 1)
    return dict(p=p, E=E, tr=tr, M=M, off=off, ts=ts, starts=starts, ents=ents, cam=cam, q=q, segs=segs, d=d, thr=thr)

def house_mesh(p, w=10.0, d=8.0, h=4.0):
    """wedge body under a single-slope roof: low wall at y=-d/2 (height h), high wall at +d/2. Writes an OBJ, returns its path."""
    t = math.tan(math.radians(p)); hy = lambda y: h + (y + d / 2) * t - 0.02
    V = [(-w/2, -d/2, 0), (w/2, -d/2, 0), (w/2, d/2, 0), (-w/2, d/2, 0), (-w/2, -d/2, hy(-d/2)), (w/2, -d/2, hy(-d/2)), (w/2, d/2, hy(d/2)), (-w/2, d/2, hy(d/2))]
    F = [((0, 1, 5, 4), (0, -1, 0)), ((1, 2, 6, 5), (1, 0, 0)), ((2, 3, 7, 6), (0, 1, 0)), ((3, 0, 4, 7), (-1, 0, 0))]
    path = f'{ROOT}/assets/mesh/house_wedge_{p}.obj'
    with open(path, 'w') as f:
        for v in V: f.write('v %.3f %.3f %.3f\n' % v)
        for k, (idx, nrm) in enumerate(F): f.write('vn %d %d %d\n' % nrm)
        for k, (idx, nrm) in enumerate(F):
            a, b, c, e = [i + 1 for i in idx]; f.write(f'f {a}//{k+1} {b}//{k+1} {c}//{k+1}\nf {a}//{k+1} {c}//{k+1} {e}//{k+1}\n')
    return path

def roof_house(p, x=0.0, y=12.0, w=10.0, d=8.0, h=4.0):
    from sim import mat
    a = math.radians(p); rl = d / math.cos(a); rz = h + d / 2 * math.tan(a)
    wall = mat((0.9, 0.87, 0.8), rough=0.9); dark = mat((0.12, 0.14, 0.17), rough=0.2, spec=0.6); trim = mat((0.96, 0.96, 0.95), rough=0.6)
    v = f'<visual name="body"><geometry><mesh><uri>{house_mesh(p, w, d, h)}</uri></mesh></geometry>{wall}</visual>'
    v += f'<visual name="roof"><pose>0 0 {rz} {a} 0 0</pose><geometry><box><size>{w + 0.6} {rl + 0.5} 0.2</size></box></geometry>{mat((0.62, 0.24, 0.17), rough=0.7)}</visual>'
    for k, yy in enumerate((-2.2, 1.8)):   # windows on the camera side (+x)
        v += f'<visual name="win{k}"><pose>{w/2 + 0.02} {yy} 2.2 0 0 0</pose><geometry><box><size>0.05 1.3 1.2</size></box></geometry>{dark}</visual>'
        v += f'<visual name="wf{k}"><pose>{w/2 + 0.01} {yy} 2.2 0 0 0</pose><geometry><box><size>0.05 1.5 1.4</size></box></geometry>{trim}</visual>'
    v += f'<visual name="door"><pose>{w/2 + 0.02} -0.2 1.05 0 0 0</pose><geometry><box><size>0.05 1.0 2.1</size></box></geometry>{mat((0.35, 0.22, 0.14), rough=0.6)}</visual>'
    v += f'<visual name="gutter"><pose>0 {-d/2 - 0.2} {h + 0.02 - 0.25 * math.tan(a)} 0 1.5708 0</pose><geometry><cylinder><radius>0.07</radius><length>{w + 0.6}</length></cylinder></geometry>{mat((0.55, 0.57, 0.6), metal=0.6, rough=0.4)}</visual>'
    return f'<model name="house"><static>true</static><pose>{x} {y} 0 0 0 0</pose><link name="l">{v}</link></model>'

def world(p):
    sc = roof_house(p) + R.house('h1', -26, 30, yaw=0.2) + R.treeline(4, keep_out=lambda x, y: x > 0 and abs(y - 12) < 40)
    sc += R.scatter_trees([(-12, 2), (-14, 24), (-22, 10), (16, -6), (-9, -8)], seed=9)
    return R.render_world(sc, R.drone_models_props('d0'), cam_hfov=HF)

if stage == 'facts':
    for p in ORDER: print(p, events(p))
if stage == 'all' or stage.startswith('render'):
    ps = ORDER if ':' not in stage else [int(a) for a in stage.split(':')[1].split(',')]
    for p in ps:
        X = plan(p); vid.do_render(f'roof_{p}', world(p), X['ents'], len(X['ts']), force=stage != 'all')

if stage in ('comp', 'all'):
    Xs = [plan(p) for p in ORDER]; F = {X['p']: X['E'] for X in Xs}; print(F)
    clips = [(X, vid.Comp(f'roof_{X["p"]}_src', vid.do_render(f'roof_{X["p"]}', None, None, 0), SUB)) for X in Xs]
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
    def out_t(k, t): X = clips[k][0]; return (starts[k] + int(np.argmin(np.abs(X['ts'] - t))) // SUB) / C.FPS
    hits = []; flashes = []; parts = fx.Particles(11); evs = []
    for k, (X, cp) in enumerate(clips):
        E = X['E']; hits.append((out_t(k, E['tc']), 0.15)); evs.append(('touch', out_t(k, E['tc'])))
        if E['fell']:
            T = out_t(k, E['tg']); hits.append((T, 0.8)); flashes.append(T); evs.append(('ground', T))
            j = int(np.argmin(np.abs(X['ts'] - E['tg']))); uv, ok = R.project(X['cam'][j], X['q'][j], X['d'][j] - [0, 0, 0.15], HF)
            parts.burst(T, uv[0][0], uv[0][1], 40, 'dust', (186, 172, 140), speed=500, life=1.4)
            parts.burst(T, uv[0][0], uv[0][1], 14, 'debris', (60, 60, 64), speed=700, life=1.2)
    def draw(i):
        if i >= n:
            img = vid.polish(clips[-1][1].base(clips[-1][1].n - 1), i / C.FPS); C.endcard(img, 'Next step: legs that grip a slope'); return img
        k, j = local(i); X, cp = clips[k]; E = X['E']; p = X['p']; t = X['ts'][j * SUB]; T = i / C.FPS
        img = vid.polish(cp.base(j), T, hits=hits, flashes=flashes); parts.draw(img, T)
        sp = speed(X, t); C.badge(img); C.tag(img, '1x' if sp == 1 else f'SLOW {sp}x' if sp < 1 else f'{sp:g}x')
        C.pill(img, f'{k + 1}/3  ·  ROOF {p}°', C.W / 2, 330, bg=COL[p], fg=(15, 15, 15) if p != 35 else C.WHT)
        since = lambda tt: T - out_t(k, tt); sec = j / C.FPS
        def cap(txt, t0, hl): C.caption(img, txt, y=1160, t=t0, hl=hl)
        if t < E['tc']:
            cap('Auto-land on a sloped roof' if k == 0 else 'Steeper' if k == 1 else 'Steeper again', sec, {'sloped': C.YEL, 'roof': C.YEL, 'Steeper': COL[p], 'again': COL[p]})
        elif not E['fell']:
            cap(f'{p}°: it grips. Motors off, stays put', since(E['tc']), {'grips.': C.GRN, 'stays': C.GRN, 'put': C.GRN})
        elif t < E['tc'] + 1.6:
            cap(f'{p}°: it touches down...', since(E['tc']), {'touches': COL[p]})
        elif t < E['tg'] - 1.0:
            cap('but it never feels "landed". Motors stay on and it slides', since(E['tc'] + 1.6), {'never': COL[p], 'slides': COL[p], 'on': COL[p]})
        elif t < E['tg']:
            cap(f'{E["slide"]:.0f} m down the roof...', since(E['tg'] - 1.0), {f'{E["slide"]:.0f}': C.RED, 'm': C.RED})
        else:
            cap(f'Off the edge. {E["tg"] - E["tc"]:.1f} s from touchdown to grass', since(E['tg']), {'edge.': C.RED, f'{E["tg"] - E["tc"]:.1f}': C.RED, 's': C.RED})
        # slope gauge: little triangle with the angle
        b = X['tr']['d0__base_link']; tilt = float(tilt_of(b.rot(t))[0]); pz = float(b.pos(t)[2])
        C.panel(img, 60, 1320, 'LAND MODE', C.WHT, [('HEIGHT', f'{max(0, pz - 0.19):.1f} m', None), ('DRONE TILT', f'{tilt:.0f}°', COL[p] if tilt > 8 else None),
                                                   ('MOTORS', 'ON' if X['thr'][j * SUB] > 0.08 else 'OFF', COL[p] if E['fell'] and X['thr'][j * SUB] > 0.08 and t > E['tc'] + 1 else None)], w=470)
        for tb, txt in L.texts(X['M']):
            if 'Crash' in txt and 0 <= t - (tb + X['off']) < 2.5: C.pill(img, 'AUTOPILOT: CRASH DETECTED, DISARM', C.W / 2, 420, bg=C.RED, size=32)
        dr = ImageDraw.Draw(img); x0, y0, Lw = 640, 1560, 300; a = math.radians(p)
        dr.polygon([(x0, y0), (x0 + Lw, y0), (x0 + Lw, y0 - Lw * math.tan(a))], fill=(14, 16, 22, 200), outline=COL[p] + (255,))
        dr.text((x0 + 70, y0 - 44), f'{p}°', font=C.font(40, 'ExtraBold'), fill=COL[p])
        return img
    comp = vid.Comp('roof', [], 1)
    for f in comp.out.glob('*.jpg'): f.unlink()
    for i in range(total): draw(i).convert('RGB').save(comp.out / f'{i:05d}.jpg', quality=93)
    tt = np.arange(total) / C.FPS; thr = []; slow = []
    for i in range(total):
        if i >= n: thr.append(0.0); slow.append(1.0); continue
        k, j = local(i); X = clips[k][0]; thr.append(X['thr'][j * SUB] * 1.4); slow.append(speed(X, X['ts'][j * SUB]))
    thr = np.array(thr); pf = np.where(np.array(slow) < 1, 0.75, 1.0)
    mot = C.motor_audio(dur, lambda t: np.interp(t, tt, thr * pf), gain_fn=lambda t: np.interp(t, tt, (thr > 0.05) * 0.9))
    sfx = np.zeros(int(dur * C.SR))
    for kind, T in evs:
        if kind == 'touch': fx.place(sfx, 'tom', T, 0.6, rate=0.9); fx.place(sfx, 'shutter', T, 0.3)
        else: fx.place(sfx, 'crash', T, 0.9); fx.place(sfx, 'thud', T, 0.9); fx.place(sfx, 'subdrop', T, 0.6)
    for k, (X, cp) in enumerate(clips):
        if X['E']['fell']: fx.place(sfx, 'tension', out_t(k, X['E']['tc']) + 0.3, 0.35); fx.place(sfx, 'swish', out_t(k, X['E']['tg']) - 0.4, 0.6)
    fx.place(sfx, 'ding', n / C.FPS + 0.1, 0.5)
    mus = fx.music(dur, bpm=110, key=48, drop=starts[1] / C.FPS - 0.2, amp=0.2)
    mus = fx.duck(mus, [T for kd, T in evs if kd == 'ground'], depth=0.5)
    comp.finish(vid.mixdown(dur, None, [mot * 0.8, sfx * 0.85, mus]), f'{ROOT}/out/roof.mp4')
    json.dump(F, open(comp.out / 'facts.json', 'w'), indent=1)
    Image.open(comp.out / f'{int(starts[1] + clips[1][1].n * 0.6):05d}.jpg').save(f'{ROOT}/out/roof_peek.jpg'); print('ok', dur)
