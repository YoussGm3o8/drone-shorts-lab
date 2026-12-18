"""Short: a drone at 30 km/h vs a 2.4 cm power line (ArduCopter SITL GUIDED flight + Gazebo collision with three thin static wires)."""
import sys, os, json, math; ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.path.insert(0, os.path.join(ROOT, 'lib'))
import numpy as np, render as R, comp as C, fx, vid, logs as L, r7
from PIL import Image, ImageDraw
from scipy.spatial.transform import Rotation as Rot
stage = sys.argv[1] if len(sys.argv) > 1 else 'all'
HF = 0.95; SUB = 1; WX = 30.0; WZ = 8.0

def tilt_of(rot):
    e = np.atleast_2d(rot.as_euler('xyz')); return np.degrees(np.arccos(np.clip(np.cos(e[:, 0]) * np.cos(e[:, 1]), -1, 1)))

def events(run='wire_hit'):
    tr = vid.tracks(run); b = tr['d0__base_link']; M = vid.mav(run); off = vid.offset(tr, M)
    g = float(open(f'{ROOT}/runs/{run}/go_t.txt').read()) + off
    tt = np.arange(g + 1.0, b.t[-1], 0.005); P = b.pos(tt); tl = tilt_of(b.rot(tt))
    th = float(tt[np.argmax(P[:, 0] > WX - 0.45)])                   # front of the frame reaches the wire
    v = float(np.linalg.norm(b.pos(th - 0.3) - b.pos(th - 0.5)) / 0.2)
    tg = float(tt[np.argmax((tt > th) & (P[:, 2] < 0.45))])           # first ground contact
    rest = P[-1]
    return dict(go=g, th=th, tg=tg, v=v, kmh=v * 3.6, rest=rest.tolist(), fall=float(P[tt > th, 2].max() - 0.1), maxtilt=float(tl.max()))

def SEGS(E):
    th, tg = E['th'], E['tg']
    return [(th - 3.3, th - 0.45, 1.0, 'fpv'),          # drone cam: try to spot it
            (th - 1.5, th - 0.12, 1.0, 'side'),         # replay from the side
            (th - 0.12, th + 0.7, 0.12, 'side'),        # impact, slow
            (th + 0.7, tg + 0.3, 0.6, 'side'),
            (tg + 0.3, tg + 2.2, 1.0, 'side')]

def plan(sub=SUB):
    E = events(); run = 'wire_hit'; tr = vid.tracks(run); M = vid.mav(run); off = vid.offset(tr, M); b = tr['d0__base_link']
    S = SEGS(E); ts, starts = vid.warp([s[:3] for s in S], sub)
    mode = np.concatenate([[s[3]] * (int(round((s[1] - s[0]) / s[2] * vid.FPS * sub))) for s in S])[:len(ts)]
    ents = R.drone_entries_props(tr, 'd0', 'd0', ts, vid.spin(M, ts, off))
    P = b.pos(ts); rot = b.rot(ts)
    # fpv: camera on the nose, looking where the drone points (3 deg uptilt)
    fp = P + rot.apply([0.24, 0, 0.03]); fq = (rot * Rot.from_euler('y', -3, degrees=True)).as_quat()[:, [3, 0, 1, 2]]
    # side chase: behind and left, follows the smoothed body, never below 1 m
    side = np.where(mode == 'side')[0]; cx = P.copy(); cx[side] = R.smooth_cam(P[side], 13 * sub + 1)   # smooth only inside the continuous side replay
    cam = cx + np.array([-2.1, -2.9, 0.5]); cam[:, 2] = np.maximum(cam[:, 2], 1.0)
    tgt = cx + np.array([0.6, 0, -0.1]); sq = np.array([R.look_at(c, g) for c, g in zip(cam, tgt)])
    f = mode == 'fpv'; cam[f] = fp[f]; sq[f] = fq[f]
    ents['cam'] = (cam, sq)
    st, sv = L.series(M, 'SERVO_OUTPUT_RAW', 'servo1_raw', 'servo2_raw', 'servo3_raw', 'servo4_raw')
    thr = np.clip((np.interp(ts - off, st, sv.mean(1)) - 1000) / 950, 0, 1)
    return dict(E=E, tr=tr, M=M, off=off, ts=ts, starts=starts, ents=ents, cam=cam, q=sq, segs=S, mode=mode, P=P, thr=thr)

def world():
    # render: same wires as the flight, but with poles every 36 m so the line reads as a real power line in frame
    sc = ''.join(r7.power_line(f'line{k}', WX, a, a + 36.0, z=WZ) for k, a in enumerate((-90.0, -54.0, -18.0, 18.0, 54.0))) + R.scenery_default(12)
    return R.render_world(sc, R.drone_models_props('d0'), cam_hfov=HF)

if stage == 'facts': print(events())
if stage in ('render', 'all'):
    X = plan(); vid.do_render('wire', world(), X['ents'], len(X['ts']), force=stage == 'render')

if stage in ('comp', 'all'):
    X = plan(); E = X['E']; ts = X['ts']; print(E)
    cp = vid.Comp('wire_src', vid.do_render('wire', None, None, 0), SUB); n = cp.n; NE = int(2.6 * C.FPS); total = n + NE; dur = total / C.FPS
    seg_out = []; acc = 0
    for a, b, s, m in X['segs']: seg_out.append(acc); acc += int(round((b - a) / s * C.FPS))
    def seg_of(i):
        for k in range(len(seg_out) - 1, -1, -1):
            if i >= seg_out[k]: return k
    def out_t(t, k):   # output time of sim time t inside segment k
        a, b, s, m = X['segs'][k]; return (seg_out[k] + (t - a) / s * C.FPS) / C.FPS
    Th = out_t(E['th'], 2); Tg = out_t(E['tg'], 3); Tcut = seg_out[1] / C.FPS
    hits = [(Th, 0.7), (Tg, 1.0)]; flashes = [Th, Tg]; parts = fx.Particles(21)
    jh = seg_out[2] * SUB + int((E['th'] - X['segs'][2][0]) / X['segs'][2][2] * C.FPS * SUB)
    uv, ok = R.project(X['cam'][jh], X['q'][jh], [WX, X['P'][jh][1], WZ], HF)
    parts.burst(Th, uv[0][0], uv[0][1], 16, 'spark', (255, 230, 150), speed=1000, life=0.4)
    parts.burst(Th, uv[0][0], uv[0][1], 10, 'debris', (40, 40, 44), speed=600, life=1.0)
    jg = seg_out[3] * SUB + int((E['tg'] - X['segs'][3][0]) / X['segs'][3][2] * C.FPS * SUB)
    uv, ok = R.project(X['cam'][jg], X['q'][jg], X['P'][jg] - [0, 0, 0.15], HF)
    parts.burst(Tg, uv[0][0], uv[0][1], 50, 'dust', (186, 172, 140), speed=550, life=1.5)
    parts.burst(Tg, uv[0][0], uv[0][1], 16, 'debris', (50, 50, 54), speed=800, life=1.2)
    def wire_pts(jj, y0=-40, y1=40, k=60):
        pts = [[WX + dx, y, WZ] for dx in (-0.6, 0, 0.6) for y in np.linspace(y0, y1, k)]
        uv, ok = R.project(X['cam'][jj], X['q'][jj], pts, HF); return uv.reshape(3, k, 2), ok.reshape(3, k)
    def draw(i):
        if i >= n:
            img = vid.polish(cp.base(n - 1), i / C.FPS); C.endcard(img, 'Next step: can obstacle avoidance see it?'); return img
        T = i / C.FPS; k = seg_of(i); a, b, s, m = X['segs'][k]; jj = i * SUB; t = ts[jj]
        img = cp.base(i)
        if m == 'fpv':
            img = fx.grain(C.grade(img), T); C.vignette(img, 0.45)
            dr = ImageDraw.Draw(img)   # FPV OSD
            sp = float(np.linalg.norm(X['tr']['d0__base_link'].pos(t + 0.05) - X['tr']['d0__base_link'].pos(t - 0.05)) / 0.1)
            for txt, xy, anc in ((f'{sp * 3.6:3.0f} km/h', (90, 1520), 'la'), (f'ALT {X["P"][jj][2] - 0.19:4.1f} m', (990, 1520), 'ra'), ('GUIDED', (540, 1520), 'ma')):
                dr.text(xy, txt, font=C.mono(40), fill=(235, 255, 235), anchor=anc, stroke_width=3, stroke_fill=(0, 0, 0))
            dr.line([(500, 960), (580, 960)], fill=(235, 255, 235), width=3); dr.line([(540, 920), (540, 1000)], fill=(235, 255, 235), width=3)
            C.tag(img, 'DRONE CAM')
            if T < 1.7: C.caption(img, f'Drone cam, {E["kmh"]:.0f} km/h. Spot the danger?', y=1180, t=T, hl={'danger?': C.YEL})
            else:
                w = min(1, (T - 1.7) / 0.4); uv, ok = wire_pts(jj, -12, 12)
                for r_ in range(3):
                    pts = [tuple(p) for p, o in zip(uv[r_], ok[r_]) if o]
                    if len(pts) > 1: C.polyline(img, pts, C.RED, 7, alpha=int(230 * w))
                C.caption(img, 'A power line. 2.4 cm thick', y=1180, t=T - 1.7, hl={'power': C.RED, 'line.': C.RED, '2.4': C.RED, 'cm': C.RED})
            return img
        img = fx.zoom_punch(img, T, [Th], k=0.06)
        img = vid.polish(img, T, hits=hits, flashes=flashes); parts.draw(img, T)
        if Th < T < Th + 1.2: img = fx.speed_lines(img, T, min(1, 1.5 * (1 - (T - Th) / 1.2)))
        C.badge(img); C.tag(img, '1x' if s == 1 else f'SLOW {s:g}x')
        if T < Th - 0.05:
            C.caption(img, 'Same flight, from the side', y=1160, t=T - Tcut, hl={'side': C.YEL})
        elif T < Tg - 0.2:
            C.caption(img, f'Wire catches the frame at {E["kmh"]:.0f} km/h. It flips', y=1160, t=T - Th - 0.3, hl={'flips': C.RED, f'{E["kmh"]:.0f}': C.YEL, 'km/h.': C.YEL})
        else:
            C.caption(img, f'{E["fall"]:.0f} m straight down. Upside down in the grass', y=1160, t=T - Tg, hl={f'{E["fall"]:.0f}': C.RED, 'm': C.RED, 'Upside': C.RED, 'down': C.RED})
        tl = float(tilt_of(X['tr']['d0__base_link'].rot(t))[0]); pz = float(X['P'][jj][2] - 0.19)
        C.panel(img, 60, 1320, 'DRONE', C.WHT, [('HEIGHT', f'{max(0, pz):.1f} m', C.RED if t > E['th'] else None), ('TILT', f'{tl:.0f}°', C.RED if tl > 30 else None),
                                               ('MOTORS', 'ON' if X['thr'][jj] > 0.08 else 'OFF', C.RED if X['thr'][jj] <= 0.08 and t > E['th'] else None)], w=470)
        for tb, txt in L.texts(X['M']):
            if 'Crash' in txt and 0 <= t - (tb + X['off']) < 2.0: C.pill(img, 'AUTOPILOT: CRASH, DISARMING', C.W / 2, 420, bg=C.RED, size=32)
        return img
    comp = vid.Comp('wire', [], 1)
    for f in comp.out.glob('*.jpg'): f.unlink()
    for i in range(total): draw(i).convert('RGB').save(comp.out / f'{i:05d}.jpg', quality=93)
    tt = np.arange(total) / C.FPS
    thr = np.array([X['thr'][min(i, n - 1) * SUB] * 1.4 if i < n else 0 for i in range(total)])
    slow = np.array([X['segs'][seg_of(min(i, n - 1))][2] for i in range(total)])
    mot = C.motor_audio(dur, lambda t: np.interp(t, tt, thr * np.where(slow < 0.5, 0.6, 1.0)), gain_fn=lambda t: np.interp(t, tt, (thr > 0.05) * 0.9))
    sfx = np.zeros(int(dur * C.SR))
    fx.place(sfx, 'wind', 0.0, 0.25); fx.place(sfx, 'tension', 0.4, 0.4); fx.place(sfx, 'riser', max(0, 1.7 - 0.2), 0.3)
    fx.place(sfx, 'glitch', Tcut - 0.05, 0.5); fx.place(sfx, 'swish', Tcut, 0.5)
    fx.place(sfx, 'riser', max(0, Th - 1.97), 0.5); fx.place(sfx, 'crash', Th, 0.9); fx.place(sfx, 'ring', Th, 0.4, rate=1.6)
    fx.place(sfx, 'subdrop', Th, 0.8); fx.place(sfx, 'thud', Tg, 1.0); fx.place(sfx, 'crash', Tg, 0.7, rate=0.8); fx.place(sfx, 'ding', n / C.FPS + 0.1, 0.5)
    mus = fx.music(dur, bpm=128, key=40, drop=Tcut, stop=Th, amp=0.2, mood='alt')
    comp.finish(vid.mixdown(dur, None, [mot * 0.8, sfx * 0.85, mus]), f'{ROOT}/out/wire.mp4')
    json.dump(E, open(comp.out / 'facts.json', 'w'), indent=1)
    Image.open(comp.out / f'{int((Th + 0.3) * C.FPS):05d}.jpg').save(f'{ROOT}/out/wire_peek.jpg'); print('ok', dur)
