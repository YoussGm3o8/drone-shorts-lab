"""Short 1 v2: a Lua script flies a whole freestyle routine on the ArduMorph 5-inch racer.
Method after Andy Piper's 'Learning to Fly Freestyle' (ArduPilot DevCon 2026); flips flown by ArduPilot's own Flip_Mode.lua."""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import numpy as np
import render as R, kit, look, looks, scenery as S, music as Mu, comp as C, logs as L, sim
from kit import Shot, Vec, window, fade_in

NAME = 's01_show'
RUN = 'show'
STYLE = 'morning'
tr = {k: R.Track(v) for k, v in R.load_poses(f'{sim.W}/runs/{RUN}/poses.csv').items()}
B = tr['d0__base_link']
M = L.load_mav(f'{sim.W}/runs/{RUN}/mav_d0.jsonl')
OFF = L.offset_by_rise(B.t, B.p[:, 2], M)
st, sv = L.series(M, 'SERVO_OUTPUT_RAW', 'servo1_raw', 'servo2_raw', 'servo3_raw', 'servo4_raw')
def thr(ts): return np.clip((np.interp(np.asarray(ts) - OFF, st, sv.mean(1)) - 1000) / 1000, 0, 1)

up = B.r.apply([0, 0, 1])[:, 2]; inv = up < 0.0
ed = np.flatnonzero(np.diff(inv.astype(int)))
FL = [(B.t[a], B.t[b]) for a, b in zip(ed[::2], ed[1::2])]
print('inverted windows', [(round(a, 2), round(b, 2)) for a, b in FL])
TOSS, RF, LOOPW, FF, AR, BF = FL[:6]
# loop phases from the script's own log lines
LP0, LF, LO, LD = 75.01, 75.71, 77.71, 79.11

# specific force (what an accelerometer feels), in g
_vel = np.gradient(kit.smooth(B.p, 9), B.t, axis=0); _acc = np.gradient(kit.smooth(_vel, 9), B.t, axis=0)
GF = np.linalg.norm(_acc + [0, 0, 9.81], axis=1) / 9.81
SPD = np.linalg.norm(_vel, axis=1)
def gload(ts): return float(np.interp(ts, B.t, GF))
def speed(ts): return float(np.interp(ts, B.t, SPD))
lm = (B.t > LP0) & (B.t < LD)
print('loop peak g %.1f, top speed %.1f m/s, climb %.1f m' % (GF[lm].max(), SPD[(B.t > LF) & (B.t < LO)].min(),
      B.p[lm, 2].max() - np.interp(LP0, B.t, B.p[:, 2])))

def P(ts, k=1): return kit.smooth(B.pos(ts), k)

sh = kit.Short(NAME, STYLE, hfov=0.85)
SUN = look.sundir(look.STYLES[STYLE]['sun_e'], look.STYLES[STYLE]['sun_a'])

# 0 hook: the loop's float, slow orbit
def c0(ts):
    p = P(ts, 21); a = np.linspace(-0.4, 0.35, len(ts))
    cam = p + np.c_[2.1 * np.cos(a), 2.1 * np.sin(a) * 0.6, np.full(len(ts), -0.45)]
    return kit.smooth(cam, 31), p
sh.add(Shot([(75.75, 77.45, 0.36)], c0, zoom=1.1))
# 1 toss flip: punch up, cut, spin, catch
def c1(ts):
    p = P(ts, 31); c = kit.smooth(P(ts, 91), 61) + kit.ease_path((3.4, -2.2, -0.8), (2.4, -1.4, 0.4), len(ts)); return c, p
T1s = TOSS[0] - 0.75
sh.add(Shot([(T1s, T1s + 0.6, 1.0), (T1s + 0.6, T1s + 1.3, 0.25), (T1s + 1.3, T1s + 2.2, 1.0)], c1, zoom=1.2))
# 2 Flip_Mode roll flip at 0.3x, seen from behind
def c2(ts):
    p = P(ts, 45); return p + [0.6, -2.4, 0.5], p
T2s = RF[0] - 0.55
sh.add(Shot([(T2s, T2s + 1.4, 0.3)], c2, zoom=1.25))
# 3 the run-in: lines on position, figures on rate and thrust (low, wide, fast)
def c3(ts):
    p = P(ts, 31); cam = P(ts, 7) + kit.ease_path((2.2, -3.0, 0.5), (1.5, -2.1, 0.3), len(ts)); return cam, p
sh.add(Shot([(70.2, 74.9, 1.25)], c3, zoom=1.0))
# 4 the float loop, side on, phase coloured trail
lp = B.pos(np.linspace(LP0, LD, 80)); LC = lp.mean(0)
LCAM = np.array([LC[0] + 30.0, LC[1] + 1.0, LC[2] - 1.0])
def c4(ts):
    p = P(ts, 21); cam = np.repeat([LCAM], len(ts), 0)
    tg = kit.smooth(p * 0.12 + LC * 0.88, 25); return cam, tg
sh.add(Shot([(74.7, 75.7, 0.8), (75.7, 77.7, 0.55), (77.7, 79.6, 0.8)], c4, zoom=1.0))
# 5 the maths of the float loop, over a chase of the exit
def c5(ts):
    p = P(ts, 41); cam = kit.smooth(p + [1.4, -4.5, 1.6], 61); return cam, p
sh.add(Shot([(79.2, 81.6, 0.42)], c5, zoom=1.0))
# 6 Flip_Mode front flip, close side
def c6(ts):
    p = P(ts, 31); return p + [-2.3, 0.4, 0.25], p
sh.add(Shot([(FF[0] - 0.6, FF[0] + 0.9, 0.5)], c6, zoom=1.2))
# 7 axial roll, chase
def c7(ts):
    p = P(ts, 41); cam = P(ts, 5) + [0.4, -2.3, 0.4]; return cam, p
sh.add(Shot([(AR[0] - 0.7, AR[0] + 1.0, 0.45)], c7, zoom=1.15))
# 8 Flip_Mode back flip against the sun
def c8(ts):
    p = P(ts, 41); cam = kit.smooth(p - SUN * 2.8 + [0.0, 0.0, -0.25], 61); return cam, p
sh.add(Shot([(BF[0] - 0.9, BF[0] - 0.1, 1.0), (BF[0] - 0.1, BF[0] + 0.55, 0.25), (BF[0] + 0.55, BF[0] + 1.5, 1.0)], c8, zoom=1.15))
# 9 hands back, wide, credits
def c9(ts):
    p = P(ts, 31); cam = kit.ease_path(p[0] + [3.6, -3.0, 0.9], p[0] + [2.4, -2.0, 0.4], len(ts)); return cam, p
sh.add(Shot([(95.6, 100.0, 1.0)], c9, zoom=1.0))
print('frames', sh.n, 'secs', sh.n / 30)

# ---------------- world ----------------
def keep(x, y): return abs(x) < 34 and -70 < y < 170
side = []
rng = np.random.default_rng(8)
for yy in np.arange(-40, 160, 14):
    for sgn in (-1, 1):
        if rng.random() < 0.7: side.append((sgn * rng.uniform(22, 32), yy + rng.uniform(-4, 4)))
scene = (S.terrain('hills_s01b', seed=7, r_flat=190, hmax=42)
         + S.forest_ring(21, 60, 190, 170, kind='tree', keep_out=keep)
         + S.forest_ring(22, 190, 300, 140, kind='pine', h=(10, 18))
         + ''.join(R.mesh_tree(f'st{i}', round(x, 1), round(y, 1), k=i % 6, yaw=i * 1.3, scale=1.2 + 0.05 * (i % 6)) for i, (x, y) in enumerate(side))
         + ''.join(S.hay_bale(f'hb{i}', x, y, yaw) for i, (x, y, yaw) in enumerate([(-9, 4, 0.3), (-11, 6, 1.2), (12, 30, 0.1), (-14, 60, 0.9), (10, 95, 2.0), (-8, 132, 0.5), (14, 140, 1.4)]))
         + S.fence('fence1', (-18, -45), (-18, 160)) + S.fence('fence2', (18, -45), (18, 160)))
sh.scene = scene; sh.ground_xml = S.ground('grass.png', 900, col=(0.84, 0.88, 0.7))

mr = looks.Multirotor('quad5', 'racer')
ts_all = sh.all_ts()
ents = mr.entries(tr, 'd0', 'd0', ts_all, spinning=thr(ts_all) > 0.04, rate=1.1)
sh.render(mr.models('d0'), ents)
sh.render_mask(mr.models('d0'), ents)

# ---------------- overlays ----------------
st0 = sh.starts(); shot_t = [s / 30 for s in st0]
ORG = (255, 170, 60); CY = (90, 210, 255); PK = (255, 105, 180); WH = (255, 255, 255); GR = (170, 176, 190)

def caption(img, text, t, t0, t1, y=1160, size=76, hl=None):
    if window(t, t0, t1, 0.12) <= 0: return
    C.caption(img, text, y=y, size=size, t=t - t0, hl=hl)

def fig_tag(v, n, name, a):
    v.rrect(60, 200, 150, 64, 18, (255, 170, 60), 0.92 * a)
    v.text(f'FIG {n}', 135, 232, 34, (20, 16, 12), a, 'ExtraBold', anchor='mm')
    v.text(name, 228, 232, 36, WH, a, 'ExtraBold', anchor='lm', stroke=5)

def phase_col(t):
    return ORG if t < LF else (CY if t < LO else ORG)

def g_meter(v, ts, a, x=880, y=420):
    g = gload(ts)
    v.circle((x, y), 112, (12, 14, 20), 0.72 * a, fill=True)
    frac = min(g / 7.0, 1.0)
    v.arc((x, y), 88, math.radians(135), math.radians(135 + 270), (60, 64, 76), 14, a)
    col = CY if g < 1.0 else (ORG if g < 4.5 else (255, 80, 80))
    v.arc((x, y), 88, math.radians(135), math.radians(135 + 270 * max(frac, 0.002)), col, 14, a)
    v.text(f'{g:.1f} g', x, y - 6, 44, WH, a, 'ExtraBold', anchor='mm')
    v.text(f'{speed(ts) * 3.6:.0f} km/h', x, y + 44, 26, GR, a, 'Bold', anchor='mm')

def draw(i, sh):
    k, s, j, ts = sh.frame_info(i); t = i / 30; tl = t - shot_t[k]
    p = B.pos(ts)
    img = sh.base(i)
    v = Vec()
    if k == 0:
        pass
    elif k == 1:
        fig_tag(v, 1, 'Toss and float', fade_in(tl, 0.15))
        ph = 0 if ts < T1s + 0.62 else (1 if ts < TOSS[1] + 0.06 else 2)
        kit.step_pills(v, ['Punch up', 'Cut thrust, spin', 'Catch'], ph, y=1480, a=fade_in(tl, 0.3))
        kit.code_card(v, ['-- show.lua, 50 times a second', 'set_target_rate_and_throttle(',
                          '    0, -720, 0,   -- pitch deg/s', '    0.0)          -- zero thrust'], x=60, y=300, a=fade_in(tl, 0.35), size=28,
                      hl={2: (255, 200, 110), 3: (255, 200, 110)} if ph == 1 else None)
        hist = np.linspace(max(T1s + 0.55, ts - 1.2), ts, 30)
        if ts > T1s + 0.6: v.trail([tuple(z) for z in sh.pz(i, B.pos(hist))], ORG, 2, 10, 0.0, 0.85)
    elif k == 2:
        fig_tag(v, 2, "ArduPilot's Flip_Mode.lua", fade_in(tl, 0.15))
        ph = 0 if ts < RF[0] - 0.12 else (1 if ts < RF[1] + 0.12 else 2)
        kit.step_pills(v, ['START', 'ROLL 400°/s', 'RECOVER'], ph, y=1480, a=fade_in(tl, 0.3))
        kit.code_card(v, ['local FLIP_ROTATION_RATE = 400', 'vehicle:set_target_rate_and_throttle(',
                          '    roll_rate, pitch_rate, 0.0,', '    throttle_out)'], x=60, y=300, a=fade_in(tl, 0.35), size=28,
                      hl={0: (255, 200, 110)} if ph == 1 else None)
    elif k == 3:
        a = fade_in(tl, 0.2)
        v.rrect(60, 250, 960, 300, 28, (12, 14, 22), 0.78 * a)
        v.text('HOW THE SCRIPT FLIES', 100, 290, 30, ORG, a, 'ExtraBold')
        v.circle((118, 380), 14, CY, a, fill=True)
        v.text('Between figures: position targets', 150, 360, 40, WH, a, 'ExtraBold')
        v.circle((118, 470), 14, ORG, a, fill=True)
        v.text('In a figure: body rate + thrust', 150, 450, 40, WH, fade_in(tl, 0.9), 'ExtraBold')
        v.text('Andy Piper, DevCon 2026', 150, 505, 28, GR, fade_in(tl, 0.9), 'Bold')
    elif k == 4:
        fig_tag(v, 3, 'Float loop', fade_in(tl, 0.15))
        hist = np.linspace(LP0 - 0.3, ts, 120); hist = hist[hist <= ts]
        if len(hist) > 2:
            for a0, a1, col in ((LP0 - 0.3, LF, ORG), (LF, LO, CY), (LO, ts, ORG)):
                hh = hist[(hist >= a0) & (hist <= a1)]
                if len(hh) > 1: v.trail([tuple(z) for z in sh.pz(i, B.pos(hh))], col, 7, 7, 0.95, 0.95)
        lab = 'Powered pull' if ts < LF else ('Float: zero thrust' if ts < LO else 'Mirror pull out')
        col = phase_col(ts)
        v.rrect(60, 1380, 560, 80, 24, (12, 14, 22), 0.75); v.circle((104, 1420), 16, col, 1.0, fill=True)
        v.text(lab, 136, 1420, 40, WH, 1.0, 'ExtraBold', anchor='lm')
        u0 = sh.pz(i, [p])[0]; v.circle(tuple(u0), 30, WH, 0.85, w=4)
        g_meter(v, ts, fade_in(tl, 0.3))
    elif k == 5:
        a = fade_in(tl, 0.2)
        x0, y0, w, h = 60, 230, 960, 760
        v.rrect(x0, y0, w, h, 30, (10, 12, 20), 0.82 * a)
        v.text('WHY FLOAT THE TOP?', x0 + 40, y0 + 36, 32, ORG, a, 'ExtraBold')
        # flown path (north, up) scaled into the panel
        pts = B.pos(np.linspace(LP0 - 0.2, LD + 0.2, 160)); yz = pts[:, 1:3]
        ymin, ymax = yz[:, 0].min(), yz[:, 0].max(); zmin, zmax = yz[:, 1].min(), yz[:, 1].max()
        sc = min(520 / (ymax - ymin), 440 / (zmax - zmin))
        cx, cy = x0 + w / 2 - 40, y0 + 590
        def mp(yy, zz): return (cx + (yy - (ymin + ymax) / 2) * sc, cy - (zz - zmin) * sc)
        rev = min(1.0, max(0.0, (tl - 0.3) / 2.2))
        # perfect circle reference, same height
        r = (zmax - zmin) / 2; cc = ((ymin + ymax) / 2, zmin + r)
        ang = np.linspace(-math.pi / 2, -math.pi / 2 + 2 * math.pi * rev, 90)
        circ = [mp(cc[0] + r * math.cos(q), cc[1] + r * math.sin(q)) for q in ang]
        if rev > 0: v.line(circ, (120, 126, 140), 5, a * 0.8)
        ts_p = np.linspace(LP0 - 0.2, LD + 0.2, 160); n = int(rev * 160)
        for a0, a1, col in ((LP0 - 0.3, LF, ORG), (LF, LO, CY), (LO, LD + 0.3, ORG)):
            sel = [mp(*yz[q]) for q in range(n) if a0 <= ts_p[q] <= a1]
            if len(sel) > 1: v.line(sel, col, 9, a)
        tA = fade_in(tl, 1.4)
        v.text("Andy's maths: a perfect circle needs 6 g", x0 + 40, y0 + 650, 34, (200, 204, 214), tA, 'Bold')
        v.text('Here: thrust off, 0.2 g over the top', x0 + 40, y0 + 700, 34, CY, fade_in(tl, 2.0), 'ExtraBold')
        v.rrect(x0, y0 + h + 30, w, 150, 26, (40, 14, 18), 0.8 * fade_in(tl, 3.0))
        v.text('Angle boost OFF', x0 + 40, y0 + h + 62, 36, (255, 120, 110), fade_in(tl, 3.0), 'ExtraBold')
        v.text("Left on, Andy's first loop climbed 32 m", x0 + 40, y0 + h + 112, 30, WH, fade_in(tl, 3.2), 'Bold')
    elif k == 6:
        fig_tag(v, 4, 'Flip_Mode front flip', fade_in(tl, 0.15))
    elif k == 7:
        fig_tag(v, 5, 'Axial roll, 600°/s', fade_in(tl, 0.15))
    elif k == 8:
        fig_tag(v, 6, 'Flip_Mode back flip', fade_in(tl, 0.15))
    img = v.over(img)
    # captions
    if k == 0: caption(img, 'A Lua script is flying this', t, 0.15, shot_t[1] - 0.05, y=1140, size=90, hl={'lua': CY, 'script': CY})
    if k == 1: caption(img, 'Thrown like a ball, then caught', t, shot_t[1] + 0.9, shot_t[2] - 0.05, y=1180)
    if k == 2 and tl > 1.4: caption(img, "It didn't flip on 4.7 in sim. I patched the bug.", t, shot_t[2] + 1.4, shot_t[3] - 0.05, y=1180, size=62, hl={'patched': ORG})
    if k == 4: caption(img, 'Thrust off over the top', t, shot_t[4] + 1.8, shot_t[4] + 5.2, y=1240, hl={'off': CY})
    if k == 6: caption(img, 'Six figures, one script', t, shot_t[6] + 0.2, shot_t[7] - 0.05, y=1180, hl={'one': ORG})
    if k == 8: caption(img, 'Then it hands control back', t, shot_t[8] + 2.2, shot_t[9] - 0.05, y=1180)
    if k == 9:
        a = fade_in(tl, 0.2, 0.35); v2 = Vec()
        kit.credit_card(v2, [('Method: Andy Piper, FOSS UAV', 46, WH), ('Learning to Fly Freestyle', 34, (220, 224, 235)),
                             ('ArduPilot DevCon 2026', 34, (220, 224, 235)), ("Flips: ArduPilot's Flip_Mode.lua", 30, GR),
                             ('Routine: my Lua, in SITL + Gazebo', 30, GR), ('Airframe: ArduMorph 5-inch quad', 30, GR)], y=1120, a=a, title='CREDIT')
        img = v2.over(img)
    look.vignette(img, 0.32)
    return look.grain(img, t, 3.0)

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'check':
        kit.contact(sh, draw, [int(x) for x in sys.argv[2:]] or None); sys.exit()
    sh.compose(draw, workers=int(os.environ.get('WORKERS', 4)))

    # ---------------- audio: synthwave, 110 bpm ----------------
    dur = sh.n / 30
    s = Mu.Song(110, 'E', True)
    prog = [0, 5, 2, 6]
    bar = 4 * 60 / 110
    pad = s.part('pad', 89, vol=90, rev=95, cho=50); arpp = s.part('arp', 81, vol=68, pan=46, rev=60)
    bass = s.part('bass', 38, vol=108, rev=10); lead = s.part('lead', 87, vol=86, pan=74, rev=75, cho=40)
    dr = s.drums(Mu.KIT_ELECTRONIC, vol=112)
    bars = int(dur / bar) + 2
    Mu.pads(pad, s, 0, bars, prog, center=64)
    Mu.arp(arpp, s, 0, bars, prog, rate=0.25, pattern=(0, 2, 1, 3, 2, 1), octave=1, vel=72)
    b1 = int(round(shot_t[1] / bar))            # drop as the routine starts
    b3 = int(round(shot_t[3] / bar)); b4 = int(round(shot_t[4] / bar)); b6 = int(round(shot_t[6] / bar)); b9 = int(round(shot_t[9] / bar))
    Mu.bassline(bass, s, b1 * 4, b3 - b1, prog, rhythm='x.xxx.xxx.xxx.xx', octave=-1, vel=96)
    dr.pattern(range(b1, b3), 16, {Mu.KICK: 'x...x...x...x...', Mu.CLAP: '....x.......x...', Mu.HHC: '..x...x...x...x.'}, vel=100)
    s.cue(b4 * 4 - 4, 'riser', beats=4, amp=0.2)
    # loop and explainer: half time, airy
    Mu.bassline(bass, s, b4 * 4, b6 - b4, prog, rhythm='x.......x.......', octave=-1, vel=84)
    dr.pattern(range(b4, b6), 16, {Mu.KICK: 'x.........x.....', Mu.RIM: '........x.......', Mu.HHC: 'x.x.x.x.x.x.x.x.'}, vel=76)
    # last three figures: full, with the lead
    Mu.bassline(bass, s, b6 * 4, b9 - b6 + 1, prog, rhythm='x.xxx.xxx.xxx.xx', octave=-1, vel=102)
    dr.pattern(range(b6, b9 + 1), 16, {Mu.KICK: 'x...x...x...x...', Mu.CLAP: '....x.......x...', Mu.HHC: 'xxxxxxxxxxxxxxxx', Mu.HHO: '..x...x...x...x.'}, vel=104, humanize=4)
    dr.pattern([b6], 16, {Mu.CRASH: 'x...............'}, vel=100)
    Mu.melody(lead, s, b6 * 4, [(0, 1, 4), (1, 0.5, 3), (1.5, 1.5, 2), (3, 1, 0), (4, 1, 5), (5, 0.5, 4), (5.5, 2.5, 2),
                                 (8, 1, 4), (9, 0.5, 3), (9.5, 1.5, 2), (11, 1, 4), (12, 1.5, 7), (13.5, 2.5, 6)], octave=1, vel=96)
    s.cue(b1 * 4, 'impact', amp=0.45); s.cue(b6 * 4, 'impact', amp=0.45)
    mus = s.render(dur, sidechain=(b1 * 4, b9 * 4, 0.35))

    # motors follow the logged throttle, quieter in slow motion; one whoosh per figure, on the rotation
    tl = np.arange(int(dur * C.SR)) / C.SR
    frame_ts = sh.all_ts()
    mot = C.motor_audio(dur, lambda tt: 0.55 + 1.2 * thr(np.interp(tt * 30, np.arange(len(frame_ts)), frame_ts)))
    slow = np.zeros_like(tl)
    for kk, s_ in enumerate(sh.shots):
        if all(sp < 0.7 for (_, _, sp) in s_.segs): slow[(tl >= st0[kk] / 30) & (tl < st0[kk + 1] / 30)] = 1
    mot *= (1 - 0.7 * slow) * 0.5
    def at(simt):   # first video time showing sim time simt
        idx = np.flatnonzero(np.abs(frame_ts - simt) < 0.04)
        return idx[0] / 30 if len(idx) else None
    wh = np.zeros_like(tl)
    for k_, simt, ln in ((1, TOSS[0], 0.9), (2, RF[0], 1.2), (4, LF, 1.6), (6, FF[0], 0.8), (7, AR[0], 0.9), (8, BF[0], 1.2)):
        a_ = [x for x in np.flatnonzero(np.abs(frame_ts - simt) < 0.04) if st0[k_] <= x < st0[k_ + 1]]
        if a_: wh += C.whoosh(dur, [a_[0] / 30 - 0.1], length=ln, amp=0.26, seed=10 + k_)
    mix = mus * 0.85 + np.c_[mot, mot] + np.c_[wh, wh]
    out = sim.W / 'out'; out.mkdir(exist_ok=True)
    sh.finish(mix, out / f'{NAME}.mp4'); print('done', out / f'{NAME}.mp4')
