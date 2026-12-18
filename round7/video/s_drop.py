"""Short: drop 1 kg from a hovering drone. Left: autopilot holds height (GUIDED). Right: throttle frozen at hover (STABILIZE).
Two separate SITL + Gazebo flights, aligned on the release and shown side by side."""
import sys, os, json, math; ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.path.insert(0, os.path.join(ROOT, 'lib'))
import numpy as np, render as R, comp as C, fx, vid, logs as L
from PIL import Image, ImageDraw
from sim import mat
stage = sys.argv[1] if len(sys.argv) > 1 else 'all'
HF = 0.8; SUB = 1
RUNS = [('drop_auto', -1.3, C.GRN, 'AUTOPILOT'), ('drop_manual', 1.3, C.RED, 'FIXED THROTTLE')]
REL = [(-2.2, -0.15, 1.0), (-0.15, 0.9, 0.25), (0.9, 9.0, 1.0)]   # relative to the release

def load(run, dx):
    tr = vid.tracks(run); M = vid.mav(run); off = vid.offset(tr, M)
    td = float(open(f'{ROOT}/runs/{run}/drop_t.txt').read()) + off
    return dict(run=run, dx=dx, tr=tr, M=M, off=off, td=td)

def plan(sub=SUB):
    rel, starts = vid.warp(REL, sub); ents = {}; D = []
    for k, (run, dx, col, lab) in enumerate(RUNS):
        d = load(run, dx); tl = rel + d['td']
        e = R.drone_entries_props(d['tr'], 'd0', f'd{k}', tl, vid.spin(d['M'], tl, d['off']))
        for nm, (P, Q) in e.items(): P = P.copy(); P[:, 0] += dx * (P[:, 2] > -100); e[nm] = (P, Q)
        ents.update(e)
        bx = d['tr']['d0_box__l'] if 'd0_box__l' in d['tr'] else d['tr'][[n for n in d['tr'] if n.startswith('d0_box')][0]]
        ents[f'box{k}'] = (bx.pos(tl) + [dx, 0, 0], bx.quat_wxyz(tl))
        P = d['tr']['d0__base_link'].pos(tl) + [dx, 0, 0]
        st, sv = L.series(d['M'], 'SERVO_OUTPUT_RAW', 'servo1_raw', 'servo2_raw', 'servo3_raw', 'servo4_raw')
        thr = np.clip((np.interp(tl - d['off'], st, sv.mean(1)) - 1000) / 950, 0, 1)
        d.update(P=P, B=bx.pos(tl) + [dx, 0, 0], thr=thr, col=col, lab=lab, tl=tl); D.append(d)
    # close two-shot at the release, then ride up with the fixed-throttle drone, then whip back down to the autopilot one
    A = R.smooth_cam(D[0]['P'], 15 * sub + 1); Mn = R.smooth_cam(D[1]['P'], 15 * sub + 1); mid = 0.5 * (A + Mn)
    ss = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
    w_up = ss((rel - 0.7) / 1.2)[:, None]; w_back = ss((rel - 6.3) / 0.9)[:, None]
    tgt = (1 - w_up) * mid + w_up * ((1 - w_back) * Mn + w_back * A)
    dist = 6.2 + 1.0 * w_up[:, 0] * (1 - w_back[:, 0])
    cam = tgt + np.c_[np.zeros(len(tgt)), -dist, 0.9 - 0.4 * w_up[:, 0] * (1 - w_back[:, 0])]
    tgt = tgt - np.c_[np.zeros(len(tgt)), np.zeros(len(tgt)), 0.9 * np.ones(len(tgt))]   # drones sit above the caption
    q = np.array([R.look_at(c, g) for c, g in zip(cam, tgt)]); ents['cam'] = (cam, q)
    return dict(rel=rel, starts=starts, ents=ents, D=D, cam=cam, q=q)

def box_model(name, s=0.13):
    strap = f'<visual name="s"><pose>0 0 0 0 0 0</pose><geometry><box><size>{s*1.02} 0.025 {s*1.02}</size></box></geometry>{mat((0.1,0.1,0.1))}</visual>'
    return R.generic_visual(name, f'<visual name="b"><geometry><box><size>{s} {s} {s}</size></box></geometry>{mat((0.95,0.55,0.1), rough=0.6)}</visual>{strap}')

def world():
    models = R.drone_models_props('d0') + R.drone_models_props('d1', body=(0.95, 0.8, 0.78)) + [box_model('box0'), box_model('box1')]
    return R.render_world(R.scenery_default(15), models, cam_hfov=HF)

def facts(D, rel):
    out = {}
    for d in D:
        z0 = d['P'][np.argmin(np.abs(rel + 0.2)), 2]; z = d['P'][:, 2]; win = (rel > 0) & (rel < 5)
        out[d['run']] = dict(z0=float(z0), up=float(z[win].max() - z0), down=float(z0 - z[win].min()), t_up=float(rel[win][np.argmax(z[win])]))
    bz = D[0]['B'][:, 2]; tl = rel[np.argmax((rel > 0) & (bz < 0.12))] if ((rel > 0) & (bz < 0.12)).any() else None
    out['box_fall_s'] = float(tl) if tl is not None else None
    return out

if stage == 'facts':
    X = plan(1); print(json.dumps(facts(X['D'], X['rel']), indent=1))
if stage in ('render', 'all'):
    X = plan(); vid.do_render('drop', world(), X['ents'], len(X['rel']), force=stage == 'render')

if stage in ('comp', 'all'):
    X = plan(); D = X['D']; rel = X['rel']; F = facts(D, rel); print(F)
    cp = vid.Comp('drop_src', vid.do_render('drop', None, None, 0), SUB); n = cp.n; NE = int(2.6 * C.FPS); total = n + NE; dur = total / C.FPS
    def outT(r): return int(np.argmin(np.abs(rel - r))) // SUB / C.FPS
    def spd(r):
        for a, b, s in REL:
            if a <= r < b: return s
        return 1.0
    Tr = outT(0.0); a = F['drop_auto']; m = F['drop_manual']
    Tland = outT(F['box_fall_s']) if F['box_fall_s'] else None
    parts = fx.Particles(31)
    if Tland:
        j = int(np.argmin(np.abs(rel - F['box_fall_s'])))
        for d in D:
            uv, ok = R.project(X['cam'][j], X['q'][j], d['B'][j] - [0, 0, 0.06], HF)
            if ok[0]: parts.burst(Tland, uv[0][0], uv[0][1], 26, 'dust', (186, 172, 140), speed=420, life=1.3)
    def draw(i):
        if i >= n:
            img = vid.polish(cp.base(n - 1), i / C.FPS); C.endcard(img, 'Next step: drop it while flying fast'); return img
        T = i / C.FPS; r = rel[i * SUB]; j = i * SUB
        img = vid.polish(cp.base(i), T, hits=[(Tland, 0.35)] if Tland else (), flashes=[])
        parts.draw(img, T)
        s = spd(r); C.badge(img); C.tag(img, '1x' if s == 1 else f'SLOW {s:g}x')
        for d in D:
            uv, ok = R.project(X['cam'][j], X['q'][j], d['P'][j] + [0, 0, 0.5], HF); u, v = uv[0]
            if ok[0] and 60 < u < 1020 and 380 < v < 1460: C.pill(img, d['lab'], u, v, bg=d['col'], fg=(15, 15, 15), size=30, pad=(16, 8))
        if r < -0.15: C.caption(img, 'Two drones drop 1 kg at the same moment', y=1180, t=T, hl={'1': C.YEL, 'kg': C.YEL})
        elif r < 1.2: C.caption(img, 'Release', y=1180, t=T - Tr, hl={'Release': C.YEL})
        elif r < 3.6: C.caption(img, f'Fixed throttle rockets up {m["up"]:.1f} m', y=1180, t=T - outT(1.2), hl={'rockets': C.RED, f'{m["up"]:.1f}': C.RED, 'm': C.RED})
        elif r < 6.4: C.caption(img, 'Same throttle, 1 kg lighter. Nothing tells it to stop', y=1180, t=T - outT(3.6), hl={'1': C.YEL, 'kg': C.YEL, 'stop': C.RED})
        else: C.caption(img, f'Autopilot moved {a["up"] * 100:.0f} cm and took it back', y=1180, t=T - outT(6.4), hl={'Autopilot': C.GRN, f'{a["up"] * 100:.0f}': C.GRN, 'cm': C.GRN})
        # height readout per drone
        C.rrect(img, (60, 1300, 1020, 1300 + 60 + 2 * 70), 22, (14, 16, 22, 205)); dr = ImageDraw.Draw(img)
        dr.text((84, 1316), 'HEIGHT CHANGE SINCE RELEASE', font=C.font(30, 'ExtraBold'), fill=C.WHT)
        for k, d in enumerate(D):
            y = 1372 + k * 70; z0 = F[d['run']]['z0']; dz = float(d['P'][j, 2] - z0) if r > 0 else 0.0
            dr.text((84, y + 8), d['lab'].title(), font=C.font(30, 'SemiBold'), fill=(205, 208, 216))
            cx0 = 660; C.rrect(img, (420, y + 16, 900, y + 40), 12, (60, 64, 74, 255))
            wv = max(-240, min(240, dz * 60)); C.rrect(img, (min(cx0, cx0 + wv), y + 16, max(cx0, cx0 + wv) + 2, y + 40), 12, d['col'] + (255,))
            dr = ImageDraw.Draw(img); dr.text((1000, y + 4), f'{dz:+.1f} m', font=C.font(34, 'ExtraBold'), fill=d['col'] if abs(dz) > 0.5 else C.WHT, anchor='ra')
        return img
    comp = vid.Comp('drop', [], 1)
    for f in comp.out.glob('*.jpg'): f.unlink()
    for i in range(total): draw(i).convert('RGB').save(comp.out / f'{i:05d}.jpg', quality=93)
    tt = np.arange(total) / C.FPS; mot = np.zeros(int(dur * C.SR))
    for k, d in enumerate(D):
        th = np.array([d['thr'][min(i, n - 1) * SUB] * 1.4 if i < n else 0 for i in range(total)])
        sl = np.array([0.7 if i < n and spd(rel[i * SUB]) < 1 else 1.0 for i in range(total)])
        mot += C.motor_audio(dur, lambda t, th=th, sl=sl: np.interp(t, tt, th * sl), gain_fn=lambda t, th=th: np.interp(t, tt, (th > 0.05) * 0.8), seed=k + 3) * 0.6
    sfx = np.zeros(int(dur * C.SR))
    fx.place(sfx, 'tension', 0.2, 0.35); fx.place(sfx, 'shutter', Tr, 0.6); fx.place(sfx, 'swish', Tr + 0.05, 0.5)
    fx.place(sfx, 'whoosh', outT(0.6), 0.7, rate=0.8); fx.place(sfx, 'riser', max(0, outT(m['t_up']) - 1.6), 0.3)
    if Tland: fx.place(sfx, 'thud', Tland, 0.9, rate=1.1); fx.place(sfx, 'bass2', Tland, 0.6)
    fx.place(sfx, 'ding', n / C.FPS + 0.1, 0.5)
    mus = fx.music(dur, bpm=120, key=47, drop=Tr, amp=0.2)
    comp.finish(vid.mixdown(dur, None, [mot, sfx * 0.85, mus]), f'{ROOT}/out/drop.mp4')
    json.dump(F, open(comp.out / 'facts.json', 'w'), indent=1)
    Image.open(comp.out / f'{int(outT(min(3.0, m["t_up"])) * C.FPS):05d}.jpg').save(f'{ROOT}/out/drop_peek.jpg'); print('ok', dur)
