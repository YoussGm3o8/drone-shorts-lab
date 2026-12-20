"""Short 1: a Lua script flips the ArduMorph 5-inch racer (after Andy Piper's Copter Scripted Acrobatics, DevCon 2026)."""
import sys, os, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'lib'))
import numpy as np
from scipy.spatial.transform import Rotation as Rot
import render as R, kit, look, looks, scenery as S, music as Mu, comp as C, logs as L, sim
from kit import Shot, Vec, window, fade_in

NAME = 's01_tricks'
RUN = 'tricks'
tr = {k: R.Track(v) for k, v in R.load_poses(f'{sim.W}/runs/{RUN}/poses.csv').items()}
B = tr['d0__base_link']
M = L.load_mav(f'{sim.W}/runs/{RUN}/mav_d0.jsonl')
OFF = L.offset_by_rise(B.t, B.p[:, 2], M)
st, sv = L.series(M, 'SERVO_OUTPUT_RAW', 'servo1_raw', 'servo2_raw', 'servo3_raw', 'servo4_raw')
def thr(ts): return np.clip((np.interp(np.asarray(ts) - OFF, st, sv.mean(1)) - 1000) / 1000, 0, 1)

# flip windows from the recorded attitude
up = B.r.apply([0, 0, 1])[:, 2]; inv = up < 0.0
ed = np.flatnonzero(np.diff(inv.astype(int)))
FL = [(B.t[a], B.t[b]) for a, b in zip(ed[::2], ed[1::2])]
print('inverted windows', [(round(a, 2), round(b, 2)) for a, b in FL])
T1, T2, T3a, T3b, T5, TL = FL[0][0], FL[1][0], FL[2][0], FL[3][0], FL[4][0], FL[5][0]

def P(ts, k=1): return kit.smooth(B.pos(ts), k)

sh = kit.Short(NAME, 'sunset', hfov=0.85)
BEAT = 0.5   # 120 bpm, 15 frames a beat

# 1 hook: double roll in slow motion, close orbit (4 beats)
def c1(ts):
    p = P(ts, 15); a = np.linspace(1.25, 1.75, len(ts))
    cam = p + np.c_[0.82 * np.cos(a), 0.82 * np.sin(a), np.full(len(ts), 0.14)]
    return cam, p + [0, 0, 0.02]
sh.add(Shot([(T3a - 0.32, T3a - 0.32 + 4 * BEAT * 0.25, 0.25)], c1, zoom=1.15))
# 2 roll flip, real time, low and backlit (8 beats)
def c2(ts):
    p = P(ts, 31); cam = kit.smooth(P(ts, 61) + kit.ease_path((2.6, 1.6, -0.35), (2.0, 0.7, 0.15), len(ts)), 31); return cam, p
sh.add(Shot([(T1 - 1.55, T1 - 1.55 + 8 * BEAT, 1.0)], c2, zoom=1.25))
# 3 explainer: front flip at 0.2x (16 beats)
def c3(ts):
    p = P(ts, 45); return p + [0.3, 1.1, 0.16], p
T2s = T2 - 0.62
sh.add(Shot([(T2s, T2s + 16 * BEAT * 0.2, 0.2)], c3, zoom=1.2))
# 4 back flip against the sun (8 beats): real time, a slow-motion beat on the flip
SUN = look.sundir(look.STYLES['sunset']['sun_e'], look.STYLES['sunset']['sun_a'])
def c4(ts):
    p = P(ts, 41); d = 2.6
    cam = p - SUN * d + [0.3, 0, -0.18]; cam = kit.smooth(cam, 61); return cam, p
sh.add(Shot([(T5 - 1.25, T5 - 0.15, 1.0), (T5 - 0.15, T5 + 0.35, 0.25), (T5 + 0.35, T5 + 0.35 + (8 * BEAT - 1.1 - 2.0), 1.0)], c4, zoom=1.15))
# 5 the loop, side view with a light trail (12 beats at 0.7x)
lp = B.pos(np.linspace(TL - 0.3, TL + 1.9, 50)); LC = lp.mean(0)
def c5(ts):
    p = P(ts, 21); cam = np.repeat([[LC[0] + 12.5, LC[1] - 2.0, LC[2] + 0.5]], len(ts), 0)
    tg = kit.smooth(p * 0.8 + LC * 0.2, 25); return cam, tg
sh.add(Shot([(TL - 1.9, TL - 1.9 + 12 * BEAT * 0.7, 0.7)], c5, zoom=1.0))
# 6 landing, wide, credits (8 beats)
TE = B.t[-1] - 0.3; T6 = TE - 8 * BEAT - 1.0
def c6(ts):
    p = P(ts, 31); cam = kit.ease_path(p[0] + [3.4, -2.8, 1.0], p[0] + [2.1, -1.6, 0.35], len(ts)); return cam, p
sh.add(Shot([(T6, T6 + 8 * BEAT, 1.0)], c6, zoom=1.0))
print('frames', sh.n, 'secs', sh.n / 30)

# ---------------- world ----------------
def keep(x, y): return abs(x) < 40 and abs(y) < 60
scene = (S.terrain('hills_s01', seed=4, r_flat=150, hmax=38) + S.forest_ring(11, 70, 150, 110, kind='tree', keep_out=keep)
         + S.forest_ring(12, 150, 260, 120, kind='pine', h=(10, 18))
         + ''.join(S.hay_bale(f'hb{i}', x, y, yaw) for i, (x, y, yaw) in enumerate([(-12, 8, 0.3), (-14.5, 9.5, 1.2), (-9, 22, 0.1), (14, -16, 0.9), (22, 14, 2.0), (-26, -10, 0.5)]))
         + S.fence('fence1', (-40, -25), (40, -25)) + S.fence('fence2', (40, -25), (40, 45)))
ground = S.ground('grass.png', 800, col=(0.82, 0.86, 0.7))
sh.scene = scene; sh.ground_xml = ground

mr = looks.Multirotor('quad5', 'racer')
ts_all = sh.all_ts()
ents = mr.entries(tr, 'd0', 'd0', ts_all, spinning=thr(ts_all) > 0.05, rate=1.1)
sh.render(mr.models('d0'), ents)
sh.render_mask(mr.models('d0'), ents)

# ---------------- overlays ----------------
st0 = sh.starts(); shot_t = [s / 30 for s in st0]
ORG = (255, 170, 60); CY = (90, 210, 255)

def caption(img, text, t, t0, t1, y=1160, size=76, hl=None):
    a = window(t, t0, t1, 0.12)
    if a <= 0: return
    C.caption(img, text, y=y, size=size, t=t - t0, hl=hl)

def draw(i, sh):
    k, s, j, ts = sh.frame_info(i); t = i / 30
    cam, q = s.cam[j], s.q[j]
    p = B.pos(ts); uv, ok, x = look.project(cam, q, [p], sh.hfov)
    zoom = s.zoom; u = sh.pz(i, [p])[0]; prot = []
    img = sh.base(i, protect=prot)
    v = Vec()
    if k == 0:
        pass
    elif k == 2:
        # thrust arrow along body z, length by throttle; rotation counter; steps
        rb = B.rot(ts); zb = rb.apply([0, 0, 1]); th = float(thr(ts))
        tip = p + zb * (0.12 + 0.55 * th)
        uvs = sh.pz(i, [p, tip])
        tl = t - shot_t[2]
        if tl > 0.6: v.arrow(uvs[0], uvs[1], ORG, w=11, head=36, a=fade_in(tl, 0.6))
        sp = 'PUNCH UP' ; ph = 0
        tt = ts - T2s
        if ts > T2 - 0.33: ph = 1
        if ts > FL[1][1] + 0.08: ph = 2
        kit.step_pills(v, ['Punch up', 'Spin, cut thrust', 'Catch level'], ph, y=1470, a=fade_in(tl, 0.4))
        kit.code_card(v, ['-- tricks.lua, 200 times a second', 'vehicle:set_target_rate_and_throttle(',
                          '    0, -850, 0,  -- pitch at 850 deg/s', '    0.22)        -- low thrust'], x=60, y=260, a=fade_in(tl, 0.3), size=29,
                      hl={2: (255, 200, 110)} if ph == 1 else None)
        if tl > 0.6:
            v.text('THRUST', uvs[1][0] + 24, uvs[1][1] - 8, 30, ORG, fade_in(tl, 0.6), 'ExtraBold', stroke=5)
        # attitude dial
        pitch_tot = 0.0
        a = fade_in(tl, 0.4)
        cx, cy = 900, 1260
        v.circle((cx, cy), 92, (12, 14, 20), 0.7 * a, fill=True)
        tt0 = T2 - 0.3; frac = np.clip((ts - tt0) / (FL[1][1] + 0.12 - tt0), 0, 1)
        ang = frac * 2 * math.pi
        v.arc((cx, cy), 70, -math.pi / 2, -math.pi / 2 + max(ang, 0.001), ORG, 12, a)
        v.text(f'{int(round(frac * 360))}°', cx, cy, 40, (255, 255, 255), a, 'ExtraBold', anchor='mm')
    elif k == 4:
        tl = t - shot_t[4]; n = 40
        hist = np.linspace(max(TL - 1.6, ts - 1.4), ts, n)
        pts = B.pos(hist); uvs = sh.pz(i, pts)
        if tl > 0.2: v.trail([tuple(z) for z in uvs], ORG, 2, 13, 0.0, 0.95)
    img = v.over(img)
    # captions
    if k == 0: caption(img, 'This drone flips itself', t, 0.15, shot_t[1] + 0.05, y=1120, size=92, hl={'itself': ORG})
    if k == 1: caption(img, 'No pilot. A Lua script flies it.', t, shot_t[1] + 0.1, shot_t[2] - 0.05, hl={'lua': CY, 'script': CY})
    if k == 2 and t - shot_t[2] < 1.6: caption(img, 'How it throws a flip', t, shot_t[2] + 0.05, shot_t[2] + 1.6, y=1120)
    if k == 3: caption(img, 'Back flip in a quarter second', t, shot_t[3] + 0.1, shot_t[4] - 0.05, hl={'quarter': ORG, 'second': ORG})
    if k == 4: caption(img, 'Then a full loop at 40 km/h', t, shot_t[4] + 0.3, shot_t[5] - 0.05, y=1300, hl={'40': ORG, 'km/h': ORG})
    if k == 5:
        tl = t - shot_t[5]; a = fade_in(tl, 0.2, 0.35)
        v2 = Vec()
        kit.credit_card(v2, [('Idea: Andy Piper', 52, (255, 255, 255)), ('Copter Scripted Acrobatics', 36, (220, 224, 235)),
                             ('ArduPilot DevCon 2026', 36, (220, 224, 235)), ('Recreated in SITL + Gazebo with my own Lua', 30, (170, 176, 190)),
                             ('Airframe: ArduMorph 5-inch quad', 30, (170, 176, 190))], y=1180, a=a, title='CREDIT')
        img = v2.over(img)
    look.vignette(img, 0.34)
    img = look.grain(img, t, 3.5)
    if k > 0 and i - st0[k] < 2:   # tiny flash on cuts
        pass
    return img

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'check':
        kit.contact(sh, draw, [int(x) for x in sys.argv[2:]] or None); sys.exit()
    sh.compose(draw, workers=int(os.environ.get('WORKERS', 8)))

    # ---------------- audio ----------------
    dur = sh.n / 30
    s = Mu.Song(120, 'A', True)
    prog = [0, 5, 2, 6]   # i VI III VII
    pad = s.part('pad', 89, vol=88, rev=90, cho=40); arpp = s.part('arp', 81, vol=70, pan=50, rev=60)
    bass = s.part('bass', 38, vol=105, rev=10); lead = s.part('lead', 87, vol=84, pan=74, rev=70, cho=30)
    dr = s.drums(Mu.KIT_ELECTRONIC, vol=112)
    bars = int(dur / 2) + 1
    Mu.pads(pad, s, 0, bars, prog, center=62)
    Mu.arp(arpp, s, 0, bars, prog, rate=0.25, pattern=(0, 1, 2, 3, 2, 1), octave=1, vel=70)
    # drop at bar 1 (2.0 s)
    Mu.bassline(bass, s, 4, 5, prog[1:] + prog[:1] if False else [5, 2, 6, 0, 5], rhythm='x.xxx.xxx.xxx.xx', octave=-1, vel=96)
    dr.pattern(range(1, 6), 16, {Mu.KICK: 'x...x...x...x...', Mu.CLAP: '....x.......x...', Mu.HHC: '..x...x...x...x.', Mu.HHO: '......x.......x.'}, vel=100)
    # explainer bars 6..13: half-time, softer
    Mu.bassline(bass, s, 24, 8, [0, 5, 2, 6], rhythm='x.......x.......', octave=-1, vel=84)
    dr.pattern(range(6, 14), 16, {Mu.KICK: 'x.........x.....', Mu.RIM: '........x.......', Mu.HHC: 'x.x.x.x.x.x.x.x.'}, vel=78)
    s.cue(56, 'riser', beats=4, amp=0.2)
    # back flip + loop bars 14..23: full
    Mu.bassline(bass, s, 56, 10, [5, 2, 6, 0], rhythm='x.xxx.xxx.xxx.xx', octave=-1, vel=100)
    dr.pattern(range(14, 24), 16, {Mu.KICK: 'x...x...x...x...', Mu.CLAP: '....x.......x...', Mu.HHC: 'xxxxxxxxxxxxxxxx', Mu.HHO: '..x...x...x...x.'}, vel=104, humanize=4)
    dr.pattern([14, 18], 16, {Mu.CRASH: 'x...............'}, vel=100)
    Mu.melody(lead, s, 72, [(0, 1, 4), (1, 0.5, 3), (1.5, 1.5, 2), (3, 1, 0), (4, 1, 5), (5, 0.5, 4), (5.5, 2.5, 2),
                             (8, 1, 4), (9, 0.5, 3), (9.5, 1.5, 2), (11, 1, 4), (12, 1.5, 7), (13.5, 2.5, 6)], octave=1, vel=96)
    s.cue(4, 'impact', amp=0.5); s.cue(56, 'impact', amp=0.45)
    mus = s.render(dur, sidechain=(4, 24, 0.35))

    # motor sound only where it is real time, whooshes on the flips
    tl = np.arange(int(dur * C.SR)) / C.SR
    frame_ts = sh.all_ts(); simt = np.interp(tl * 30, np.arange(len(frame_ts)), frame_ts)
    speed = np.ones_like(tl)
    for kk, s_ in enumerate(sh.shots):
        a, b = st0[kk] / 30, st0[kk + 1] / 30
        for (s0, s1, sp) in s_.segs: pass
    mot = C.motor_audio(dur, lambda tt: 0.55 + 1.2 * thr(np.interp(tt * 30, np.arange(len(frame_ts)), frame_ts)))
    slow = np.zeros_like(tl)
    for kk in (0, 2): slow[(tl >= st0[kk] / 30) & (tl < st0[kk + 1] / 30)] = 1
    mot *= (1 - 0.75 * slow) * 0.55
    wh = np.zeros_like(tl)
    wh += C.whoosh(dur, [0.55], length=1.1, amp=0.3, seed=3)
    wh += C.whoosh(dur, [shot_t[1] + (T1 - (T1 - 1.55)) - 0.1], length=0.4, amp=0.32, seed=4)
    wh += C.whoosh(dur, [shot_t[2] + (T2 - 0.3 - T2s) / 0.2], length=1.6, amp=0.22, seed=5)
    wh += C.whoosh(dur, [shot_t[3] + 1.1], length=1.5, amp=0.3, seed=6)
    wh += C.whoosh(dur, [shot_t[4] + 1.9 / 0.7 - 0.2], length=2.2, amp=0.25, seed=7)
    mix = mus * 0.85 + np.c_[mot, mot] + np.c_[wh, wh]
    out = sim.W / 'out'; out.mkdir(exist_ok=True)
    sh.finish(mix, out / f'{NAME}.mp4'); print('done', out / f'{NAME}.mp4')
