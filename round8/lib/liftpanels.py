"""2D explainers for the cooperative lift short, after Leonard Hall (Freespace Operations) and his Follow mode work in
ArduPilot 4.7 (AP_Follow.cpp, PRs 30101, 33038, 33109, 33652). (A) the follower only hears the leader 10 times a second and
dead-reckons in between, (B) the 4.7 jerk-limited shaping, with real follower data from two SITL runs (shaping on and off),
(C) a heading-relative offset: the follow point swings around the leader, v = w x r, a = a x r + w x (w x r).
Formulas follow the code in AP_Follow::update_estimates(); the drawings are my own."""
import math
import numpy as np
from icepanels import panel, pill, fade, WH, AMB, GRY, GRN, BLUE, RED

ORG = (255, 150, 60); TEAL = (90, 220, 210)

def _quad(v, x, y, s, col, a, yaw=0.0):
    """top view hexacopter, s = arm length px."""
    for k in range(6):
        ang = yaw + k * math.pi / 3 + math.pi / 6
        px, py = x + s * math.cos(ang), y + s * math.sin(ang)
        v.line([(x, y), (px, py)], (200, 205, 215), 5, a)
        v.circle((px, py), s * 0.34, col, a * 0.8, w=3)
    v.circle((x, y), s * 0.28, (230, 234, 242), a, fill=True)

# ---------------- (A) 10 Hz updates, dead reckoning in between ----------------
def panel_predict(v, tl, a):
    panel(v, a, title='HOW THE FOLLOWER KNOWS', sub='10 position reports a second. ArduPilot 4.7 Follow mode.')
    # leader path: a gentle S, seen from above, time compressed so the 10 Hz gaps are visible
    x0, y0, w = 120, 760, 840
    def path(u): return (x0 + w * u, y0 - 170 * math.sin(2.6 * u) * (0.4 + 0.6 * u))
    s1 = fade(tl, 0.3); s2 = fade(tl, 2.2); s3 = fade(tl, 4.4)
    u_now = min(1.0, max(0.0, (tl - 0.3) / 6.0))
    v.line([path(u) for u in np.linspace(0, u_now, 80)], (90, 96, 110), 4, a * s1)
    n_pk = 9
    for k in range(n_pk + 1):
        u = k / n_pk
        if u > u_now: break
        v.circle(path(u), 11, AMB, a * s1, fill=True)
        if k < n_pk and u + 1 / n_pk > u_now and s2 > 0:
            # dead reckoning from the last packet: straight line plus curvature from the measured accel
            p0 = np.array(path(u)); p1 = np.array(path(u + 0.5 / n_pk)); p2 = np.array(path(u + 1.0 / n_pk))
            vel = (p1 - p0) * 2; acc = (p2 - 2 * p1 + p0) * 4
            du = (u_now - u) * n_pk
            pts = [tuple(p0 + vel * t + 0.5 * acc * t * t) for t in np.linspace(0, du, 12)]
            if len(pts) > 1: v.line(pts, TEAL, 6, a * s2)
            v.circle(pts[-1], 13, TEAL, a * s2, fill=True)
    _quad(v, *path(u_now), 34, AMB, a * s1)
    v.text('leader', path(u_now)[0], path(u_now)[1] - 70, 28, AMB, a * s1, 'Bold', anchor='mb')
    v.circle((110, 1010), 11, AMB, a * s1, fill=True); v.text('a position report (10 Hz)', 140, 1010, 30, AMB, a * s1, 'Bold', anchor='lm')
    v.circle((110, 1062), 11, TEAL, a * s2, fill=True); v.text('what the follower predicts in between', 140, 1062, 30, TEAL, a * s2, 'Bold', anchor='lm')
    v.text('p + v·dt + ½·a·dt²', 540, 1150, 66, WH, a * s3, 'Black', anchor='mt')
    v.text('the leader sends position, speed and heading;', 540, 1250, 30, GRY, a * s3, 'Bold', anchor='mt')
    v.text('the follower fills the gaps until the next one', 540, 1292, 30, GRY, a * s3, 'Bold', anchor='mt')

# ---------------- (B) jerk-limited shaping, real data ----------------
DATA = {}       # set by the short: {'t': array, 'shaped': {'acc':..., 'gap':...}, 'raw': {...}, 'stats': {...}}

def panel_shape(v, tl, a):
    panel(v, a, title='SMOOTH, NOT SNAPPY', sub='New in 4.7. Two of my SITL flights, same swing.')
    s1 = fade(tl, 0.3); s2 = fade(tl, 1.4); s3 = fade(tl, 4.6)
    v.text('FOLL_ACCEL_NE  1.5 m/s²', 90, 300, 32, GRN, a * s1, 'ExtraBold', mono=True)
    v.text('FOLL_JERK_NE   2.5 m/s³', 90, 346, 32, GRN, a * s1, 'ExtraBold', mono=True)
    v.text('shaping off: both set to 0', 90, 394, 28, RED, a * s1, 'Bold')
    if not DATA: return
    t = DATA['t']; u = min(1.0, max(0.0, (tl - 1.0) / 3.4)); m = t <= t[0] + u * (t[-1] - t[0])
    def graph(y0, h, key, title, unit, vmax, scale=1.0):
        x0, w = 90, 900
        v.text(title, x0, y0 - 44, 30, WH, a * s2, 'ExtraBold')
        v.line([(x0, y0 + h), (x0 + w, y0 + h)], (90, 96, 110), 3, a * s2)
        def px(tt, val): return (x0 + w * (tt - t[0]) / (t[-1] - t[0]), y0 + h - h * np.clip(val * scale / vmax, 0, 1))
        for run, col in (('raw', RED), ('shaped', GRN)):
            d = DATA[run][key]
            if m.sum() > 1: v.line([px(tt, dd) for tt, dd in zip(t[m], d[m])], col, 5, a * s2)
        v.text(f'{vmax:g} {unit}', x0 + w, y0 - 6, 24, GRY, a * s2, 'Bold', anchor='rb')
        for lab, tt in DATA.get('marks', []):
            x = x0 + w * (tt - t[0]) / (t[-1] - t[0])
            v.line([(x, y0), (x, y0 + h)], (90, 96, 110), 2, a * s2)
            v.text(lab, x + 8, y0 + 4, 22, GRY, a * s2, 'Bold')
    graph(550, 220, 'acc', "follower's acceleration", 'm/s²', DATA.get('acc_max', 3.0))
    graph(930, 220, 'gap', 'gap error (should be 3.00 m)', 'cm', DATA.get('gap_max', 50), scale=100.0)
    v.circle((110, 1250), 11, RED, a * s2, fill=True); v.text('shaping off', 140, 1250, 30, RED, a * s2, 'Bold', anchor='lm')
    v.circle((440, 1250), 11, GRN, a * s2, fill=True); v.text('shaping on (4.7)', 470, 1250, 30, GRN, a * s2, 'Bold', anchor='lm')
    st = DATA['stats']
    v.text(f"jerk  {st['jerk'][0]:.1f} → {st['jerk'][1]:.1f} m/s³", 540, 1330, 44, WH, a * s3, 'Black', anchor='mt')
    v.text(f"gap wobble  ±{st['gap'][0]:.0f} → ±{st['gap'][1]:.0f} cm", 540, 1395, 44, WH, a * s3, 'Black', anchor='mt')
    v.text('rms, from the swing until the hooks let go', 540, 1462, 26, GRY, a * s3, 'Bold', anchor='mt')

# ---------------- (C) heading-relative offset ----------------
def panel_offset(v, tl, a):
    panel(v, a, title='TURNING TOGETHER', sub='FOLL_OFS_TYPE 1: the offset turns with the leader.')
    s1 = fade(tl, 0.3); s2 = fade(tl, 2.0); s3 = fade(tl, 4.0)
    c = (540, 820); r = 230
    yaw = math.radians(70) * min(1.0, max(0.0, (tl - 0.8) / 3.0)) ** 2 * (3 - 2 * min(1.0, max(0.0, (tl - 0.8) / 3.0)))
    v.circle(c, r, (70, 76, 90), a * s1, w=2)
    f = (c[0] + r * math.cos(yaw), c[1] + r * math.sin(yaw))
    v.line([c, f], (200, 205, 215), 10, a * s1)         # the beam between them
    _quad(v, *c, 40, AMB, a * s1, yaw); _quad(v, *f, 40, GRN, a * s1, yaw)
    v.text('leader', c[0] - 60, c[1] + 70, 28, AMB, a * s1, 'Bold', anchor='rt')
    v.text('follower', f[0], f[1] - 70, 28, GRN, a * s1, 'Bold', anchor='mb')
    v.text('r', (c[0] + f[0]) / 2 + 14, (c[1] + f[1]) / 2 + 34, 36, WH, a * s1, 'Black', anchor='lt')
    tang = (-math.sin(yaw), math.cos(yaw)); rad = (-math.cos(yaw), -math.sin(yaw))
    v.arrow(f, (f[0] + 150 * tang[0], f[1] + 150 * tang[1]), BLUE, w=10, head=30, a=a * s2)
    v.text('ω × r', f[0] + 165 * tang[0] + 10, f[1] + 165 * tang[1], 34, BLUE, a * s2, 'Black', anchor='lm')
    v.arrow(f, (f[0] + 110 * rad[0], f[1] + 110 * rad[1]), ORG, w=10, head=30, a=a * s3)
    v.text('ω × (ω × r)', f[0] + 120 * rad[0] - 10, f[1] + 120 * rad[1] - 30, 30, ORG, a * s3, 'Black', anchor='rb')
    v.text('speed  v = ω × r', 540, 1150, 46, BLUE, a * s2, 'Black', anchor='mt')
    v.text('accel  a = α × r + ω × (ω × r)', 540, 1220, 40, ORG, a * s3, 'Black', anchor='mt')
    v.text('so the follower knows to speed up and pull in', 540, 1300, 30, GRY, a * s3, 'Bold', anchor='mt')
    v.text('before the gap opens, not after', 540, 1342, 30, GRY, a * s3, 'Bold', anchor='mt')
