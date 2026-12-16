import sys, os, json, math; ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.path.insert(0, os.path.join(ROOT, 'lib'))
import numpy as np, render as R, logs as L, comp as C, sim
from PIL import Image, ImageDraw
from pathlib import Path
stage = sys.argv[1] if len(sys.argv) > 1 else 'all'
HF = 0.9
def load(run):
    P = R.load_poses(f'{ROOT}/runs/{run}/poses.csv'); tr = {k: R.Track(v) for k, v in P.items()}
    M = L.load_mav(f'{ROOT}/runs/{run}/mav_d0.jsonl')
    return tr, M
def chase(d, off, lag=11, aim=7):
    tgt = R.smooth_cam(d, aim); c = R.smooth_cam(d, lag) + np.asarray(off); c[:, 2] = np.maximum(c[:, 2], 0.4); return c, tgt
def plan(run, segs, off):
    tr, M = load(run); ts, starts = R.timewarp(segs)
    ents = R.drone_entries(tr, 'd0', 'd0', ts)
    cam, tgt = chase(tr['d0__base_link'].pos(ts), off)
    q = np.array([R.look_at(c, g) for c, g in zip(cam, tgt)]); ents['cam'] = (cam, q)
    return dict(ts=ts, ents=ents, tr=tr, M=M, segs=segs, cam=cam, q=q)
SEG_A = [(59.6, 64.2, 1.0), (64.2, 71.6, 4.0), (71.6, 75.7, 1.0), (75.7, 77.2, 0.4), (77.2, 81.8, 1.0)]
SEG_B = [(60.6, 62.6, 1.0), (62.6, 81.6, 5.0), (81.6, 86.5, 1.0)]
A = plan('spoofH_jump', SEG_A, [2.4, -2.6, 0.9]); B = plan('spoofH_drag', SEG_B, [2.4, -2.6, 0.9])
models = R.drone_models('d0')
keep = lambda x, y: (-40 < x < 15 and -25 < y < 25)
scene = (''.join(R.crash_tree(f'ct{i}', x, y, k, s) for i, (x, y, k, s) in enumerate(sim.SPOOF_TREES))
         + R.treeline(4, keep_out=keep) + R.scatter_trees([(12, 30), (25, 20), (-10, 38), (30, -25), (5, -35), (-55, 25), (-60, -10)], seed=9)
         + R.house('h1', 22, -30, yaw=0.2) + R.house('h2', -70, 30, w=12, d=9, h=7, col=(0.78, 0.8, 0.84), roof=(0.25, 0.27, 0.3)))
if stage in ('all', 'render'):
    for nm, X in (('spoof_a', A), ('spoof_b', B)):
        if os.path.exists(f'{ROOT}/renders/{nm}/done.json') and stage != 'render': continue
        w = R.render_world(scene, models, cam_hfov=HF)
        fr = R.render(nm, w, X['ents'], len(X['ts']))
        json.dump([str(f) for f in fr], open(f'{ROOT}/renders/{nm}/done.json', 'w'))

# ---------- minimap ----------
MX, MY, MW, MH, SC = 600, 290, 420, 300, 4.4   # px per m; centre at world (-12, 0)
CX, CY = -12.0, 0.0
def m2p(x, y): return (MX + MW / 2 + (x - CX) * SC, MY + MH / 2 - (y - CY) * SC)
def minimap(img, true_xy, ekf_xy, gps_xy, trail):
    C.rrect(img, (MX, MY, MX + MW, MY + MH), 22, (14, 18, 22, 205))
    ov = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    d.rounded_rectangle((MX, MY, MX + MW, MY + MH), 22, outline=(255, 255, 255, 60), width=2)
    for (x, y, k, s) in sim.SPOOF_TREES:
        u, v = m2p(x, y); r = 2.5 * s * SC; d.ellipse((u - r, v - r, u + r, v + r), fill=(60, 140, 70, 200))
    u, v = m2p(0, 0); d.text((u, v), 'H', font=C.font(26, 'ExtraBold'), fill=(255, 255, 255, 200), anchor='mm')
    if len(trail) > 1: d.line([m2p(*p) for p in trail], fill=(255, 255, 255, 150), width=3)
    def inside(u, v): return MX + 8 < u < MX + MW - 8 and MY + 8 < v < MY + MH - 8
    if gps_xy is not None:
        u, v = m2p(*gps_xy)
        if inside(u, v): d.ellipse((u - 9, v - 9, u + 9, v + 9), fill=C.YEL + (255,))
        else:
            u = min(max(u, MX + 18), MX + MW - 18); v = min(max(v, MY + 18), MY + MH - 18)
            d.polygon([(u + 12, v), (u - 6, v - 10), (u - 6, v + 10)], fill=C.YEL + (255,))
    u, v = m2p(*ekf_xy); d.ellipse((u - 13, v - 13, u + 13, v + 13), outline=C.BLU + (255,), width=5)
    u, v = m2p(*true_xy); d.ellipse((u - 7, v - 7, u + 7, v + 7), fill=(255, 255, 255, 255))
    img.alpha_composite(ov)
    f = C.font(26, 'Bold'); d = ImageDraw.Draw(img); y = MY + MH + 14
    items = [((255, 255, 255), 'REAL'), (C.BLU, 'IT THINKS'), (C.YEL, 'FAKE GPS')]
    lw = sum(30 + d.textlength(t, font=f) + 18 for _, t in items) - 18; x = MX + MW - lw
    C.rrect(img, (x - 14, y - 8, x + lw + 12, y + 38), 14, (14, 18, 22, 190)); d = ImageDraw.Draw(img)
    for col, t in items:
        d.ellipse((x, y + 6, x + 18, y + 24), fill=col); d.text((x + 26, y), t, font=f, fill=(235, 235, 235)); x += 30 + d.textlength(t, font=f) + 18

if stage in ('all', 'comp'):
    out = Path(f'{ROOT}/out/spoof'); out.mkdir(parents=True, exist_ok=True)
    for f in out.glob('*.jpg'): f.unlink()
    fA = json.load(open(f'{ROOT}/renders/spoof_a/done.json')); fB = json.load(open(f'{ROOT}/renders/spoof_b/done.json'))
    def evt(X):
        st, sa = L.series(X['M'], 'SPOOF', 'off'); lt, la = L.series(X['M'], 'LOCAL_POSITION_NED', 'x', 'y', 'z')
        return st, sa[:, 0], lt, la
    def speed_of(X, t):
        for a, b, sp in X['segs']:
            if a <= t < b: return sp
        return X['segs'][-1][2]
    def fmt(sp): return {1.0: '1x', 0.4: 'SLOW 0.4x', 4.0: '4x', 5.0: '5x'}[sp]
    gA = [t for t, s in L.texts(A['M']) if 'Glitch or' in s][0]
    stA, offA, ltA, laA = evt(A); stB, offB, ltB, laB = evt(B)
    jumpA = stA[np.argmax(offA > 0.1)]
    trA = A['tr']['d0__base_link']; trB = B['tr']['d0__base_link']
    # facts from the logs
    tmA = 72.0  # drone starts moving (checked in log: x leaves 0 at 72.0)
    mv = trA.pos(np.arange(70, 76, 0.01)); i0 = np.argmax(np.abs(mv[:, 0]) > 0.15); tmA = 70 + i0 * 0.01
    vv = np.linalg.norm(np.diff(trA.pos(np.arange(72, 77, 0.02))[:, :2], axis=0), axis=1) / 0.02; vmax = vv.max()
    zmin = trA.pos(np.arange(77, 81, 0.01))[:, 2].min()
    hitA = 72 + 0.02 * np.argmax(np.degrees(np.arccos(np.clip(trA.rot(np.arange(72, 79, 0.02)).apply([0, 0, 1])[:, 2], -1, 1))) > 30)
    hitB = 80 + 0.02 * np.argmax(np.degrees(np.arccos(np.clip(trB.rot(np.arange(80, 88, 0.02)).apply([0, 0, 1])[:, 2], -1, 1))) > 30)
    errB = []  # EKF horizontal error vs truth before hit
    for t in np.arange(62, hitB - 0.2, 0.2):
        i = min(np.searchsorted(ltB, t), len(ltB) - 1); p = trB.pos(t); errB.append(math.hypot(laB[i, 1] - p[0], laB[i, 0] - p[1]))
    errB = np.array(errB); offHitB = float(np.interp(hitB, stB, offB))
    ekfmaxB = max(math.hypot(laB[i, 0], laB[i, 1]) for i in range(len(ltB)) if 62 < ltB[i] < hitB)
    facts = dict(jump_t=jumpA, glitch_t=gA, detect_delay=gA - jumpA, hold=tmA - jumpA, vmax=vmax, zmin=zmin, hitA=hitA, hitB=hitB,
                 ekf_err_maxB=float(errB.max()), real_off_at_hitB=float(-trB.pos(hitB)[0]), ekf_dist_max_B=ekfmaxB, spoof_at_hitB=offHitB)
    print(json.dumps(facts, indent=1)); json.dump(facts, open(out / 'facts.json', 'w'), indent=1)
    nA, nB = len(fA), len(fB); NE = int(2.6 * C.FPS); total = nA + nB + NE
    trailA, trailB = [], []; aud = []
    for i in range(total):
        if i < nA: X, fr, j, S = A, fA, i, (stA, offA, ltA, laA)
        else: X, fr, j, S = B, fB, min(i - nA, nB - 1), (stB, offB, ltB, laB)
        t = X['ts'][j]; img = C.grade(Image.open(fr[j])); C.vignette(img, 0.3); C.badge(img)
        tr = X['tr']['d0__base_link']; p = tr.pos(t)
        k = min(np.searchsorted(S[2], t), len(S[2]) - 1); ekf = (S[3][k, 1], S[3][k, 0])
        off = float(np.interp(t, S[0], S[1])) if t >= S[0][0] else 0.0
        gps = (p[0] + off, p[1]) if off > 0.05 else None
        trail = trailA if X is A else trailB
        if not trail or math.hypot(trail[-1][0] - p[0], trail[-1][1] - p[1]) > 0.3: trail.append((p[0], p[1]))
        if i < nA + nB:
            C.tag(img, fmt(speed_of(X, t)))
            minimap(img, (p[0], p[1]), ekf, gps, trail)
        sec = j / C.FPS
        if X is A:
            if t < jumpA: C.caption(img, 'I spoofed this drone\'s GPS.', t=sec, hl={'spoofed': C.YEL, 'gps.': C.YEL})
            elif t < gA: C.caption(img, 'Fake GPS jumps 40 m east', t=(t - jumpA) / 0.3, hl={'40': C.YEL, 'm': C.YEL})
            elif t < 64.2: C.caption(img, f'Caught it in {facts["detect_delay"]:.1f} s', t=(t - gA) / 0.3, hl={f'{facts["detect_delay"]:.1f}': C.GRN, 's': C.GRN})
            elif t < tmA: C.caption(img, f'Holds still for {facts["hold"]:.0f} s...', t=(t - 64.2) / 1.2, hl={f'{facts["hold"]:.0f}': C.GRN})
            elif t < hitA - 0.3: C.caption(img, 'Then it believes the fake GPS', t=(t - tmA) / 0.5, hl={'believes': C.RED})
            elif t < 79.4: C.caption(img, f'Into a tree at {facts["vmax"] * 3.6:.0f} km/h', t=(t - hitA + 0.3) / 0.4, hl={f'{facts["vmax"] * 3.6:.0f}': C.RED, 'km/h': C.RED, 'tree': C.RED})
            else: C.caption(img, f'Drops to {facts["zmin"] * 100:.0f} cm, then recovers', t=(t - 79.4) / 0.4, hl={f'{facts["zmin"] * 100:.0f}': C.YEL, 'cm,': C.YEL})
            if gA <= t < tmA: C.pill(img, 'GPS GLITCH · IGNORING GPS', C.W / 2, 1335, bg=C.GRN, fg=(8, 20, 8))
            elif t >= tmA and t < hitA: C.pill(img, 'TRUSTING GPS AGAIN', C.W / 2, 1335, bg=C.RED)
        else:
            errnow = math.hypot(ekf[0] - p[0], ekf[1] - p[1])
            if i >= nA + nB: pass
            elif t < 62.6: C.caption(img, 'Now drag it slowly. 1 m/s.', t=sec, hl={'slowly.': C.YEL, '1': C.YEL, 'm/s.': C.YEL})
            elif t < 75: C.caption(img, 'No warning at all', t=(t - 62.6) / 1.5, hl={'no': C.RED, 'warning': C.RED})
            elif t < hitB - 0.2: C.caption(img, f'It thinks it hasn\'t moved', t=(t - 75) / 1.5, hl={'hasn\'t': C.BLU, 'moved': C.BLU})
            else: C.caption(img, f'{facts["real_off_at_hitB"]:.0f} m off. Into the tree.', t=(t - hitB + 0.2) / 0.4, hl={f'{facts["real_off_at_hitB"]:.0f}': C.RED, 'm': C.RED, 'tree.': C.RED})
            if i < nA + nB:
                C.panel(img, 60, 1300, 'DRAG 1 m/s', C.YEL, [('REAL DRIFT', f'{math.hypot(p[0], p[1]):.1f} m', C.RED), ('IT THINKS', f'{math.hypot(*ekf):.1f} m', C.BLU)], w=470)
            if i >= nA + nB: C.endcard(img, 'Next step: spoof it during landing', 'Setup in pinned comment')
        img.convert('RGB').save(out / f'{i:05d}.jpg', quality=93)
        aud.append((speed_of(X, t) if i < nA + nB else 0, tr.rot(t).apply([0, 0, 1])[2]))
    dur = total / C.FPS; a = np.array(aud); tt = np.arange(total) / C.FPS
    rs = lambda x: np.interp(x, tt, np.where(a[:, 0] > 0, 0.85, 0) * np.where(a[:, 0] < 0.5, 0.6, 1.0))
    mot = C.motor_audio(dur, rs)
    hits = [(np.argmin(np.abs(A['ts'] - facts['hitA']))) / C.FPS, (nA + np.argmin(np.abs(B['ts'] - facts['hitB']))) / C.FPS]
    mix = mot + C.thud(dur, hits, 1.0) + C.blip(dur, [np.argmin(np.abs(A['ts'] - gA)) / C.FPS], 990) + C.whoosh(dur, [np.argmin(np.abs(A['ts'] - tmA)) / C.FPS], amp=0.4) + C.bed(dur, amp=0.12)
    C.write_wav(out / 'a.wav', mix); C.encode(out, out / 'a.wav', f'{ROOT}/out/spoof.mp4')
    for nm, ii in (('a', np.argmin(np.abs(A['ts'] - gA)) + 15), ('b', np.argmin(np.abs(A['ts'] - hitA))), ('c', nA + np.argmin(np.abs(B['ts'] - 78)))):
        Image.open(out / f'{int(ii):05d}.jpg').save(f'{ROOT}/out/spoof_peek_{nm}.jpg')
    print('ok', dur)
