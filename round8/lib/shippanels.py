"""2D cards for the ship landing short, after Marine Drone Tech (Phuc Nguyen, Youngjong Park), "Autonomous VTOL Ship
Landing", ArduPilot DevCon 2026, and ArduPilot's plane_ship_landing.lua applet. Every number on these cards comes from
the applet's own code (holdoff formula, throttle stages) or from my SITL log (ship_c run); the drawings are my own."""
import math
import numpy as np

WH = (255, 255, 255); GRY = (170, 180, 196); SEA = (90, 200, 255); ORA = (255, 150, 50); YEL = (255, 210, 70)
GRN = (120, 236, 150); RED = (255, 96, 84); DIM = (70, 78, 92); BG = (8, 14, 24)

def fade(t, t0, d=0.3): return float(np.clip((t - t0) / d, 0, 1))

def card(v, x, y, w, h, a, title=None, col=YEL):
    v.rrect(x, y, w, h, 30, BG, 0.86 * a, stroke=(40, 60, 84), sw=2)
    if title: v.text(title, x + 40, y + 30, 40, col, a, 'Black')

def dashed(v, pts, col, w=5, a=1.0, dash=26, gap=18):
    """dashed polyline in screen space."""
    pts = [np.asarray(p, float) for p in pts]
    acc = 0.0; on = True; cur = [pts[0]] if len(pts) else []
    for p0, p1 in zip(pts[:-1], pts[1:]):
        L = float(np.linalg.norm(p1 - p0)); s = 0.0
        while s < L - 1e-6:
            step = min(L - s, (dash if on else gap) - acc)
            q = p0 + (p1 - p0) * ((s + step) / max(L, 1e-9))
            if on: cur.append(q)
            s += step; acc += step
            if acc >= (dash if on else gap) - 1e-6:
                if on and len(cur) > 1: v.line([tuple(c) for c in cur], col, w, a)
                on = not on; acc = 0.0; cur = [q]
    if on and len(cur) > 1: v.line([tuple(c) for c in cur], col, w, a)

def pill(v, text, cx, cy, col, a, size=36, fill=BG):
    w = v.text_w(text, size, 'Black') + 56; h = size + 30
    v.rrect(cx - w / 2, cy - h / 2, w, h, h / 2, fill, 0.88 * a, stroke=col, sw=4)
    v.text(text, cx, cy, size, col, a, 'Black', anchor='mm')

def readout(v, x, y, label, value, col, a, size=62):
    v.text(label, x, y, 28, GRY, a, 'Bold')
    v.text(value, x, y + 36, size, col, a, 'Black', mono=True)

# ---------------- (A) the ship is a beacon ----------------
def panel_beacon(v, tl, a):
    s1, s2, s3 = fade(tl, 0.2), fade(tl, 1.6), fade(tl, 3.4)
    card(v, 50, 150, 980, 470, a * s1, 'THE SHIP IS A BEACON')
    v.text('It broadcasts where it is, over MAVLink', 90, 226, 34, WH, a * s1, 'Bold')
    v.rrect(90, 286, 900, 70, 18, (20, 34, 52), a * s2)
    v.text('sysid 17  ·  GLOBAL_POSITION_INT  ·  5 Hz', 116, 304, 32, SEA, a * s2, 'ExtraBold', mono=True)
    v.text('The plane listens to it:', 90, 392, 34, WH, a * s3, 'Bold')
    v.text('FOLL_SYSID 17', 476, 390, 34, GRN, a * s3, 'ExtraBold', mono=True)
    v.text('so its home point rides along with the ship.', 90, 446, 34, WH, a * s3, 'Bold')
    v.text('Lose the beacon and the landing stops.', 90, 520, 30, GRY, a * s3, 'Bold')

# ---------------- (B) holdoff: wait behind the ship ----------------
def panel_holdoff(v, tl, a, hd, rad, closing, decel):
    s1, s2, s3 = fade(tl, 0.2), fade(tl, 1.8), fade(tl, 3.6)
    stop = closing ** 2 / (2 * decel)
    card(v, 50, 150, 980, 500, a * s1, 'HOLDOFF: WAIT BEHIND THE SHIP')
    v.text('Circle at RTL_RADIUS, then line up on the stern', 90, 226, 32, WH, a * s1, 'Bold')
    v.text('hd = max(1.5·R, min(3.75·R, 2·stop))', 90, 290, 34, YEL, a * s2, 'ExtraBold', mono=True)
    v.text(f'R = {rad:.0f} m   →  1.5·R = {1.5 * rad:.0f} m', 90, 350, 30, GRY, a * s2, 'Bold', mono=True)
    v.text(f'stop = {closing:.1f}² / (2 × {decel:.1f}) = {stop:.0f} m', 90, 400, 30, GRY, a * s3, 'Bold', mono=True)
    v.text(f'hd = {hd:.0f} m', 90, 456, 52, WH, a * s3, 'Black', mono=True)
    v.text('room to brake from cruise to the deck,', 90, 536, 30, GRY, a * s3, 'Bold')
    v.text('closing at the ship from behind', 90, 576, 30, GRY, a * s3, 'Bold')

# ---------------- (C) three throttle buttons ----------------
STAGES = (('HIGH', 'hold, 60 m', ORA), ('MID', 'drop to 25 m', YEL), ('LOW', 'land', GRN))
def stage_of(thr):
    return 0 if thr >= 1600 else (1 if thr >= 1150 else 2)

def panel_buttons(v, tl, a, thr, t_now, alt_t, alt_z, marks):
    """thr: RC3 now; alt_t/alt_z: plane altitude history (already cut at now); marks: [(t, label)]."""
    s1, s2 = fade(tl, 0.2), fade(tl, 1.2)
    y0 = 1140
    card(v, 50, y0, 980, 600, a * s1)
    v.text('THE PILOT PRESSES ONE OF THREE BUTTONS', 90, y0 + 30, 32, YEL, a * s1, 'Black')
    st = stage_of(thr)
    for k, (lab, sub, col) in enumerate(STAGES):
        x = 90 + k * 310; on = (k == st)
        v.rrect(x, y0 + 86, 280, 118, 22, col if on else (26, 36, 52), a * s1 * (1.0 if on else 0.9), stroke=col, sw=4)
        v.text(lab, x + 140, y0 + 126, 50, BG if on else col, a * s1, 'Black', anchor='mm')
        v.text(sub, x + 140, y0 + 180, 26, BG if on else GRY, a * s1, 'Bold', anchor='mm')
    # altitude graph
    gx, gy, gw, gh = 110, y0 + 270, 860, 230
    v.line([(gx, gy + gh), (gx + gw, gy + gh)], DIM, 3, a * s2)
    t0, t1 = marks[0][0] - 8, marks[-1][0] + 18
    def px(tt, z): return (gx + gw * (tt - t0) / (t1 - t0), gy + gh - gh * np.clip(z / 70.0, 0, 1))
    for z, lab in ((60, '60 m'), (25, '25 m')):
        dashed(v, [px(t0, z), px(t1, z)], DIM, 2, a * s2, 14, 12)
        v.text(lab, gx - 8, px(t0, z)[1], 22, GRY, a * s2, 'Bold', anchor='rm')
    m = (alt_t >= t0) & (alt_t <= t1)
    if m.sum() > 1: v.line([px(tt, z) for tt, z in zip(alt_t[m], alt_z[m])], SEA, 6, a * s2)
    if m.sum() > 0: v.circle(px(alt_t[m][-1], alt_z[m][-1]), 10, WH, a * s2, fill=True)
    for tt, lab, col in marks:
        if tt > t_now: continue
        x = px(tt, 0)[0]; v.line([(x, gy), (x, gy + gh)], col, 3, a * s2)
        v.text(lab, x + 8, gy + 4, 24, col, a * s2, 'ExtraBold')
    v.text('plane altitude, from my SITL log', gx, gy + gh + 20, 24, GRY, a * s2, 'Bold')

# ---------------- (D) match the deck ----------------
def panel_match(v, tl, a, gs, ship_sp, rel, hgt, hist_t, hist_rel, t_now):
    s1, s2 = fade(tl, 0.2), fade(tl, 1.0)
    card(v, 50, 150, 980, 560, a * s1, 'MATCH THE DECK, THEN COME DOWN')
    readout(v, 90, 226, 'plane ground speed', f'{gs:4.1f} m/s', WH, a * s1)
    readout(v, 560, 226, 'ship', f'{ship_sp:4.1f} m/s', SEA, a * s1)
    readout(v, 90, 360, 'speed relative to the pad', f'{rel:4.1f} m/s', GRN if rel < 1.0 else YEL, a * s2)
    readout(v, 560, 360, 'height above deck', f'{hgt:4.1f} m', WH, a * s2)
    gx, gy, gw, gh = 100, 520, 860, 140
    v.line([(gx, gy + gh), (gx + gw, gy + gh)], DIM, 3, a * s2)
    t0, t1 = hist_t[0], t_now + 0.01
    m = hist_t <= t_now
    def px(tt, r): return (gx + gw * (tt - t0) / max(1e-6, t1 - t0), gy + gh - gh * np.clip(r / 22.0, 0, 1))
    if m.sum() > 1: v.line([px(tt, r) for tt, r in zip(hist_t[m], hist_rel[m])], GRN, 5, a * s2)
    v.text('relative speed since the approach began', gx, gy - 34, 24, GRY, a * s2, 'Bold')
