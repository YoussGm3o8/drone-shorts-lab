"""2D explainers for the car-landing short, after DART (Tunney, Bass, Lussier Desbiens, Universite de Sherbrooke):
(A) how the drone knows where the car is: two-GPS beacon, RTK corrections at 1 Hz, ESP-NOW state at 20 Hz, latency
cut from 160 ms to 25 ms and projected forward; (B) why it flies tilted at 110 km/h; (C) when to level out before impact.
Beacon and timing numbers are from the team's paper as reported; drag and tilt numbers are from my own sim drone."""
import math
import numpy as np
from icepanels import panel, pill, fade, ICE, RED, WH, AMB, GRY, GRN, BLUE, STEEL

G = 9.81; V = 110 / 3.6
TILT = 40.0                       # deg, what my sim drone held at 110 km/h
MD = 0.91; DRAG = MD * G * math.tan(math.radians(TILT))
ACC = G * math.tan(math.radians(TILT))   # relative deceleration once level
VD = 3.0                          # dive speed (paper)
ORG = (255, 150, 60)

def _car(v, x, y, s, a, col=(235, 238, 245), ant=False):
    """side view hatchback, x = rear bumper, y = ground line, s = px per m (car is ~4.4 m)."""
    pts = [(2.2, 0.32), (2.25, 0.62), (2.15, 0.86), (1.25, 1.04), (0.35, 1.42), (-1.55, 1.42), (-2.05, 1.12), (-2.22, 0.96), (-2.22, 0.32)]
    P = [(x + (px + 2.22) * s, y - py * s) for px, py in pts]
    v.c.save(); v.c.move_to(*P[0])
    for p in P[1:]: v.c.line_to(*p)
    v.c.close_path(); v.rgba(col, a); v.c.fill(); v.c.restore()
    for wx in (-1.4, 1.45): v.circle((x + (wx + 2.22) * s, y - 0.32 * s), 0.32 * s, (30, 32, 40), a, fill=True)
    pad0 = x + (-0.8 + 2.22) * s
    v.rrect(pad0, y - 1.55 * s, 1.0 * s, 0.1 * s, 3, (40, 44, 54), a)
    if ant:
        for ax in (-1.35, 0.15):
            px = x + (ax + 2.22) * s; v.line([(px, y - 1.42 * s), (px, y - 1.42 * s - 24)], (60, 64, 76), 4, a)
            v.circle((px, y - 1.42 * s - 28), 8, BLUE, a, fill=True)
    return pad0

def _drone(v, x, y, pitch_deg, s, a, col=(215, 220, 230), prop=AMB):
    """side view quad centred at (x, y), nose to the right; positive pitch = nose down."""
    c = math.cos(math.radians(pitch_deg)); sn = math.sin(math.radians(pitch_deg))
    def R(px, py): return (x + px * c - py * sn, y + px * sn + py * c)
    hw = 0.22 * s
    v.c.save(); v.c.move_to(*R(-hw, -0.04 * s))
    for p in (R(hw, -0.04 * s), R(hw, 0.04 * s), R(-hw, 0.04 * s)): v.c.line_to(*p)
    v.c.close_path(); v.rgba(col, a); v.c.fill(); v.c.restore()
    for sx in (-1, 1):
        v.line([R(sx * hw, -0.05 * s), R(sx * hw, -0.11 * s)], col, 5, a)
        v.line([R(sx * hw - 0.14 * s, -0.12 * s), R(sx * hw + 0.14 * s, -0.12 * s)], prop, 6, a)
        v.line([R(sx * hw * 0.8, 0.04 * s), R(sx * hw * 0.9, 0.13 * s)], (150, 156, 170), 5, a)
    return R

# ---------------- (A) beacon and latency ----------------
def panel_beacon(v, tl, a):
    panel(v, a, title='HOW IT FINDS THE CAR', sub='The link the Sherbrooke team built. Numbers from their paper.')
    s1 = fade(tl, 0.3); s2 = fade(tl, 1.2); s3 = fade(tl, 2.1)
    # ground station, drone, car
    gs = (170, 420); dr = (800, 430); cy = 780
    v.rrect(gs[0] - 80, gs[1] - 50, 160, 100, 16, (40, 46, 60), a * s1)
    v.text('RTK base', gs[0], gs[1] - 8, 30, WH, a * s1, 'ExtraBold', anchor='mm')
    v.text('ground', gs[0], gs[1] + 26, 24, GRY, a * s1, 'Bold', anchor='mm')
    _drone(v, dr[0], dr[1], 0, 400, a * s1)
    pad0 = _car(v, 520, cy, 100, a * s1, ant=True)
    v.text('2 GPS on the car: position and heading', 540, cy + 30, 28, BLUE, a * s1, 'Bold', anchor='mt')
    # RTK link (1 Hz pulses)
    for k in range(1, 12):
        x = gs[0] + 80 + (dr[0] - 120 - gs[0] - 80) * k / 12
        v.circle((x, gs[1] - 10), 4, GRY, a * s2, fill=True)
    ph = (tl % 1.0)
    if s2 > 0: v.circle((gs[0] + 80 + (dr[0] - 200 - gs[0]) * ph, gs[1] - 10), 11, WH, a * s2, fill=True)
    v.text('RTK corrections, 1 Hz (RFD900 radio)', gs[0] + 90, gs[1] + 20, 26, WH, a * s2, 'Bold')
    # ESP-NOW 20 Hz between car and drone
    cx = 520 + (0.15 + 2.22) * 100; top = cy - 1.42 * 100 - 36
    v.line([(cx, top), (dr[0], dr[1] + 40)], (70, 90, 110), 4, a * s3)
    for k in range(6):
        f = ((tl * 20 / 6) + k / 6) % 1.0
        v.circle((cx + (dr[0] - cx) * f, top + (dr[1] + 40 - top) * f), 7, GRN, a * s3, fill=True)
    v.text('20 Hz: position, speed, heading', 90, 530, 30, GRN, a * s3, 'ExtraBold')
    v.text('car to drone (ESP-NOW, ESP32 radios)', 90, 572, 26, GRY, a * s3, 'Bold')
    # latency strip
    s4 = fade(tl, 3.2)
    y0 = 1150; ppm = 80.0
    v.text('Old news is wrong at 110 km/h', 90, y0 - 210, 38, WH, a * s4, 'Black')
    v.line([(70, y0 + 8), (1010, y0 + 8)], (90, 96, 110), 4, a * s4)
    stages = [(3.2, 0.160, False, 'radio delay 160 ms', RED), (5.6, 0.025, False, 'cut to 25 ms', AMB), (7.6, 0.025, True, '25 ms + predict ahead', GRN)]
    lat, pred, lab, col = 0.160, False, stages[0][3], RED
    for t0, l, p, lb, c in stages:
        if tl >= t0: lat, pred, lab, col = l, p, lb, c
    err = -V * stages[0][1]          # stateless: ease from one stage's error to the next (frames render out of order)
    for (t0, l, p, _, _), prev in zip(stages[1:], stages[:-1]):
        e0 = 0.0 if prev[2] else -V * prev[1]; e1 = 0.0 if p else -V * l
        if tl >= t0: k = min(1.0, (tl - t0) / 0.6); k = k * k * (3 - 2 * k); err = e0 + (e1 - e0) * k
    carx = 600
    _car(v, carx - 2.22 * ppm, y0, ppm * 0.6, a * s4)
    _car(v, carx - 2.22 * ppm + err * ppm, y0, ppm * 0.6, a * s4 * 0.45, col=col)
    v.text('real car', carx + 0.5 * ppm * 0.6 * 2.22, y0 + 40, 26, WH, a * s4, 'Bold', anchor='mt')
    if abs(err) > 0.2:
        v.text('where the drone thinks it is', max(90, carx - 2.22 * ppm * 0.6 + err * ppm), y0 - 95, 26, col, a * s4, 'Bold', anchor='lb')
    big = f'{abs(err):.1f} m off' if abs(err) > 0.05 else 'on target'
    v.text(big, 540, y0 + 110, 92, col, a * s4, 'Black', anchor='mt')
    pill(v, lab, 540, y0 + 250, 34, col, a * s4, 'mm')
    if pred:
        v.text('car position + speed × delay', 540, y0 + 310, 34, WH, a * s4 * fade(tl, 7.8), 'ExtraBold', anchor='mt')

# ---------------- (B) why it flies tilted ----------------
def panel_tilt(v, tl, a):
    panel(v, a, title='WHY IT FLIES TILTED', sub='Holding 110 km/h against the air. Numbers from my sim drone.')
    th = TILT * min(1.0, max(0.0, (tl - 0.6) / 1.4)) ** 0.8
    c = (540, 760); s = 650
    R = _drone(v, c[0], c[1], th, s, a)
    # airflow streaks
    for k in range(9):
        y = 420 + k * 70; ph = (tl * 1.6 + k * 0.37) % 1.0
        x = 1000 - ph * 900
        v.line([(x, y), (x - 120, y)], (90, 120, 150), 4, a * 0.6 * fade(tl, 0.3))
    v.text('air at 110 km/h', 760, 400, 28, (150, 180, 210), a * fade(tl, 0.3), 'Bold')
    sc = 34.0; W = MD * G
    s1 = fade(tl, 1.0); s2 = fade(tl, 1.8); s3 = fade(tl, 2.8)
    v.arrow(c, (c[0], c[1] + W * sc), WH, w=11, head=32, a=a * s1)
    pill(v, f'weight {W:.1f} N', c[0] + 30, c[1] + W * sc - 20, 28, WH, a * s1)
    v.arrow(c, (c[0] - DRAG * sc, c[1]), RED, w=11, head=32, a=a * s2)
    pill(v, f'drag {DRAG:.1f} N', c[0] - DRAG * sc - 10, c[1] - 50, 28, RED, a * s2, 'rm')
    T = math.hypot(W, DRAG); ang = math.radians(th)
    tip = (c[0] + math.sin(ang) * T * sc, c[1] - math.cos(ang) * T * sc)
    v.arrow(c, tip, AMB, w=12, head=34, a=a * s3)
    pill(v, f'thrust {T:.1f} N', tip[0] + 20, tip[1], 28, AMB, a * s3)
    s4 = fade(tl, 4.0)
    v.text('tilt = atan(drag / weight)', 540, 1220, 44, WH, a * s4, 'Black', anchor='mt')
    v.text(f'= {TILT:.0f}°', 540, 1290, 96, AMB, a * s4, 'Black', anchor='mt')
    v.text('Land like this and the front props hit first.', 540, 1440, 32, RED, a * fade(tl, 5.6), 'ExtraBold', anchor='mt')

# ---------------- (C) when to level out ----------------
def level_path(h, T=2.0, dt=0.01, h0=4.0, tl_level=0.35, x0=0.9):
    """car-frame path (x behind the pad centre, z above the pad) for a dive at VD that levels at height h.
    Leveling takes tl_level s (tilt ramps to 0); after that, drag is no longer balanced and the drone falls back at
    g*tan(tilt) relative to the car. h < 0: never levels."""
    x, z, vx = x0, h0, 0.0; t = 0.0; tlev = None; out = []
    while z > 0 and t < T:
        if tlev is None and h >= 0 and z <= h: tlev = t
        if tlev is None: pitch = TILT
        else: pitch = TILT * max(0.0, 1 - (t - tlev) / tl_level)
        acc = G * math.tan(math.radians(TILT)) - G * math.tan(math.radians(pitch))
        vx -= acc * dt; x += vx * dt; z -= VD * dt; t += dt
        out.append((t, x, max(z, 0.0), pitch))
    return np.array(out)

LEV = {'early': (3.2, RED, 'too early'), 'good': (1.8, GRN, 'just right'), 'late': (-1.0, ORG, 'too late')}
PATHS = {k: level_path(h) for k, (h, _, _) in LEV.items()}

def panel_level(v, tl, a):
    panel(v, a, title='WHEN TO LEVEL OUT', sub='Diving at 3 m/s onto a 1 m pad. Seen from the car. My model.')
    ppm = 190.0; padc = (600, 1080)
    v.rrect(padc[0] - 0.5 * ppm, padc[1], ppm, 16, 4, (60, 66, 80), a)
    v.rrect(padc[0] - 2.6 * ppm, padc[1] + 16, 3.6 * ppm, 40, 10, (200, 205, 215), a)
    v.text('pad', padc[0], padc[1] + 70, 28, GRY, a, 'Bold', anchor='mt')
    v.text('← car roof', padc[0] - 1.6 * ppm, padc[1] + 70, 28, GRY, a, 'Bold', anchor='mt')
    order = ['late', 'early', 'good']; dur = 2.2
    for j, k in enumerate(order):
        t0 = 0.6 + j * dur
        if tl < t0: continue
        h, col, name = LEV[k]; P = PATHS[k]
        tt = min((tl - t0) * 0.55, P[-1, 0]); m = P[:, 0] <= tt
        pts = [(padc[0] + x * ppm, padc[1] - z * ppm) for _, x, z, _ in P[m]]
        live = (tl < t0 + dur) or k == 'good'
        al = a * (1.0 if live else 0.35)
        if len(pts) > 1: v.line(pts, col, 6, al)
        if live and m.sum() > 0:
            _, x, z, p = P[m][-1]
            _drone(v, padc[0] + x * ppm, padc[1] - z * ppm - 0.13 * ppm, p, ppm, a, prop=col)
        end = P[-1]
        if tt >= end[0] - 1e-6:
            ex = padc[0] + end[1] * ppm
            miss = end[1] < -0.5
            if k == 'late': res = 'lands tilted: props hit'
            elif miss: res = f'falls {abs(end[1]):.1f} m behind'
            else: res = 'on the pad'
            if live: v.circle((ex, padc[1]), 14, col, al, fill=True)
            pill(v, f'{name}: {res}', 540, 1260 + j * 70, 32, col, al if live else a * 0.6, 'mm')
        if h > 0 and live:
            yl = padc[1] - h * ppm
            v.line([(130, yl), (980, yl)], col, 2, a * 0.5)
            v.text(f'level at {h:.1f} m', 980, yl - 10, 26, col, a * 0.8, 'Bold', anchor='rb')
    v.text('after leveling, drag pulls it back at g·tan(40°) ≈ 8 m/s²', 540, 1490, 28, WH, a * fade(tl, 2.0), 'Bold', anchor='mt')
