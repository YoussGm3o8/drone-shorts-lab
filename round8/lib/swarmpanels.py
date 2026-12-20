"""2D cards and overlays for the collective return home short, after Tamás Nepusz (CollMot Robotics), "Collective Return
Home in Skybrush", ArduPilot DevCon 2026, and the Skybrush docs. Every number here comes from my two SITL runs
(runs/swarm_naive, runs/swarm_crth) or from the plan in swarm/show.py; the drawings are my own."""
import math
import numpy as np
from PIL import Image

WH = (255, 255, 255); GRY = (170, 180, 196); DIM = (70, 78, 92); BG = (8, 10, 22)
RED = (255, 84, 84); GRN = (110, 240, 160); YEL = (255, 206, 80); AMB = (255, 170, 60); CYA = (110, 210, 255); PNK = (255, 110, 200)

def fade(t, t0, d=0.3): return float(np.clip((t - t0) / d, 0, 1))

def card(v, x, y, w, h, a, title=None, col=YEL):
    v.rrect(x, y, w, h, 30, BG, 0.86 * a, stroke=(46, 52, 90), sw=2)
    if title: v.text(title, x + 40, y + 30, 40, col, a, 'Black')

def pill(v, text, cx, cy, col, a, size=36, fill=BG):
    w = v.text_w(text, size, 'Black') + 56; h = size + 30
    v.rrect(cx - w / 2, cy - h / 2, w, h, h / 2, fill, 0.88 * a, stroke=col, sw=4)
    v.text(text, cx, cy, size, col, a, 'Black', anchor='mm')

def readout(v, x, y, label, value, col, a, size=62):
    v.text(label, x, y, 28, GRY, a, 'Bold')
    v.text(value, x, y + 36, size, col, a, 'Black', mono=True)

# ---------------- LED glow (additive, in numpy) ----------------
def glow(img, pts, cols, rad, core=0.35, k=1.0):
    """additive glow sprites. pts: (M,2) px, cols: (M,3) 0..255, rad: (M,) px (gaussian sigma)."""
    A = np.asarray(img.convert('RGB')).astype(np.float32); Hh, Ww = A.shape[:2]
    for (u, w_), c, r in zip(pts, cols, rad):
        if not (np.isfinite(u) and np.isfinite(w_)): continue
        R_ = int(3.2 * r) + 2; x0, x1 = int(u) - R_, int(u) + R_ + 1; y0, y1 = int(w_) - R_, int(w_) + R_ + 1
        if x1 < 0 or y1 < 0 or x0 >= Ww or y0 >= Hh: continue
        xs = np.arange(max(0, x0), min(Ww, x1)); ys = np.arange(max(0, y0), min(Hh, y1))
        if len(xs) == 0 or len(ys) == 0: continue
        dx = xs[None, :] - u; dy = ys[:, None] - w_; d2 = dx * dx + dy * dy
        g = 0.55 * np.exp(-d2 / (2 * r * r)) + core * np.exp(-d2 / (2 * (0.22 * r) ** 2)) * 2.2
        c_ = np.asarray(c, np.float32)
        add = g[..., None] * c_[None, None] * k + (np.exp(-d2 / (2 * (0.14 * r) ** 2)) * 140 * k)[..., None]
        A[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1] += add
    out = Image.fromarray(np.clip(A, 0, 255).astype(np.uint8))
    return out.convert('RGBA')

# ---------------- top-down maps ----------------
class Map:
    """world x,y -> card pixels. y up the card is world +y (north, towards the show wall)."""
    def __init__(self, x, y, w, h, wx=(-16, 16), wy=(-9, 29)):
        self.x, self.y, self.w, self.h = x, y, w, h; self.wx, self.wy = wx, wy
        s = min(w / (wx[1] - wx[0]), h / (wy[1] - wy[0])); self.s = s
        self.cx = x + w / 2 - s * (wx[0] + wx[1]) / 2; self.cy = y + h / 2 + s * (wy[0] + wy[1]) / 2
    def __call__(self, P):
        P = np.atleast_2d(P); return np.c_[self.cx + self.s * P[:, 0], self.cy - self.s * P[:, 1]]

def map_base(v, M, home, a, stop=None, stop_cols=None):
    for p in M(home):
        v.rrect(p[0] - 12, p[1] - 12, 24, 24, 5, (40, 46, 70), 0.9 * a, stroke=(90, 100, 140), sw=2)
    v.text('home grid', M([[0, -7.6]])[0][0], M([[0, -7.6]])[0][1], 26, GRY, a, 'Bold', anchor='mm')
    if stop is not None:
        for p, c in zip(M(stop), stop_cols): v.circle(tuple(p), 9, tuple(int(x) for x in c), a, fill=True)
        q = M([[0, 28.2]])[0]; v.text('where they were in the show', q[0], q[1], 26, GRY, a, 'Bold', anchor='mm')

def panel_naive_map(v, tl, a, M, home, paths, stop, stop_cols, close):
    """paths: list of (k,2) xy tracks from trigger to landing; close: list of (x, y, d, t_frac) close calls."""
    s1, s2, s3 = fade(tl, 0.1), fade(tl, 0.6), fade(tl, 2.6)
    card(v, 50, 140, 980, 1010, a * s1, 'PLAIN RTL')
    v.text('Every drone flies its own straight line home.', 90, 214, 32, WH, a * s1, 'Bold')
    v.text('Show drones don\'t talk to each other, so no one', 90, 258, 30, GRY, a * s1, 'Bold')
    v.text('checks the other 24 lines.', 90, 296, 30, GRY, a * s1, 'Bold')
    map_base(v, M, home, a * s2, stop, stop_cols)
    prog = np.clip((tl - 0.6) / 2.0, 0, 1)
    for pth in paths:
        k = max(2, int(len(pth) * prog)); v.line([tuple(p) for p in M(pth[:k])], (255, 140, 120), 3, a * s2 * 0.75)
    for x_, y_, d_, f_ in close:
        if f_ <= prog:
            p = M([[x_, y_]])[0]; v.circle(tuple(p), 20, RED, a * s3, w=5); v.circle(tuple(p), 6, RED, a * s3, fill=True)
    v.text(f'{len(close)} close calls under 1 m', 540, 1100, 40, RED, a * s3, 'Black', anchor='mm')

def panel_plan(v, tl, a, M, home, stop, stop_cols, delays, dmin):
    s1, s2, s3, s4 = fade(tl, 0.1), fade(tl, 0.6), fade(tl, 1.6), fade(tl, 2.8)
    card(v, 50, 140, 980, 1060, a * s1, 'THE PLAN, WORKED OUT BEFORE TAKEOFF')
    v.text('From the show file: where each drone stops,', 90, 214, 30, WH, a * s1, 'Bold')
    v.text('then a straight line home and a start time.', 90, 252, 30, WH, a * s1, 'Bold')
    map_base(v, M, home, a * s2, stop, stop_cols)
    order = np.argsort(delays); dmax = max(1e-6, float(np.max(delays)))
    for r, i in enumerate(order):
        f = np.clip((tl - 1.6) * 5 - r * 0.6, 0, 1)
        if f <= 0: continue
        p0 = M(stop[i])[0]; p1 = M(home[i])[0]; q = p0 + (p1 - p0) * f
        c = tuple(int(x) for x in (np.array(GRN) * (1 - delays[i] / dmax) + np.array(AMB) * (delays[i] / dmax)))
        v.line([tuple(p0), tuple(q)], c, 4, a * s3)
    # legend
    y = 1060; x = 110
    v.rrect(x, y, 300, 22, 11, (0, 0, 0), 0)
    for k in range(30):
        f = k / 29; c = tuple(int(c_) for c_ in np.array(GRN) * (1 - f) + np.array(AMB) * f)
        v.rrect(x + k * 10, y, 11, 22, 3, c, a * s4)
    v.text('leaves now', x, y + 34, 24, GRN, a * s4, 'Bold')
    v.text(f'waits {dmax:.1f} s', x + 300, y + 34, 24, AMB, a * s4, 'Bold', anchor='rt')
    v.text(f'every pair stays ≥ {dmin:.0f} m apart', 980, y + 4, 30, WH, a * s4, 'Black', anchor='rt')
    v.text('4 m/s across · 2 m/s up and down', 980, y + 44, 26, GRY, a * s4, 'Bold', anchor='rt')

def gauge_clock(v, x, y, rate, a):
    v.rrect(x, y, 960, 150, 28, BG, 0.84 * a, stroke=(46, 52, 90), sw=2)
    v.text('show clock', x + 36, y + 26, 30, GRY, a, 'Bold')
    v.text(f'{rate:4.2f}×', x + 924, y + 18, 54, YEL if rate > 0.01 else GRN, a, 'Black', anchor='rt', mono=True)
    v.rrect(x + 36, y + 92, 888, 26, 13, (30, 34, 56), a)
    if rate > 0.005: v.rrect(x + 36, y + 92, 888 * rate, 26, 13, YEL, a)

def graph_min(v, x, y, w, h, a, tnow, tn, dn, tc, dc, tmax=32.0, dmax=6.0, planned=2.0):
    """closest-pair distance after the trigger, both runs."""
    v.rrect(x, y, w, h, 28, BG, 0.86 * a, stroke=(46, 52, 90), sw=2)
    v.text('closest pair, after the button', x + 34, y + 24, 30, WH, a, 'ExtraBold')
    gx, gy, gw, gh = x + 90, y + 84, w - 130, h - 140
    def P(t, d): return np.c_[gx + gw * np.clip(t, 0, tmax) / tmax, gy + gh - gh * np.clip(d, 0, dmax) / dmax]
    for d in (0, 2, 4, 6):
        q = P([0], [d])[0]; v.line([tuple(q), (gx + gw, q[1])], DIM, 2, a * 0.6); v.text(f'{d} m', gx - 14, q[1], 24, GRY, a, 'Bold', anchor='rm')
    q = P([0], [1.0])[0]; v.line([tuple(q), (gx + gw, q[1])], RED, 2, a * 0.5)
    for tt, dd, col, lab in ((tn, dn, RED, 'plain RTL'), (tc, dc, GRN, 'collective')):
        m = tt <= tnow
        if m.sum() > 1: v.line([tuple(p) for p in P(tt[m], dd[m])], col, 5, a)
        if m.any():
            e = P(tt[m][-1:], dd[m][-1:])[0]; v.circle(tuple(e), 8, col, a, fill=True)
    v.text('plain RTL', gx + gw, y + 26, 26, RED, a, 'Black', anchor='rt')
    v.text('collective', gx + gw - 170, y + 26, 26, GRN, a, 'Black', anchor='rt')
    v.text(f'{tmax:.0f} s', gx + gw, gy + gh + 14, 22, GRY, a, 'Bold', anchor='rt')

def panel_result(v, tl, a, n_close, dmin_n, dmin_c, n_close_c):
    s1, s2, s3 = fade(tl, 0.1), fade(tl, 0.5), fade(tl, 1.1)
    card(v, 50, 150, 980, 470, a * s1, 'SAME SHOW, SAME WIND, SAME BUTTON')
    for k, (lab, n_, d_, col, s_) in enumerate((('plain RTL', n_close, dmin_n, RED, s2), ('collective', n_close_c, dmin_c, GRN, s3))):
        x = 90 + k * 470
        v.text(lab, x, 236, 36, col, a * s_, 'Black')
        v.text(f'{d_:.2f} m', x, 296, 84, col, a * s_, 'Black', mono=True)
        v.text('closest pass', x, 398, 28, GRY, a * s_, 'Bold')
        v.text(f'{n_} pairs under 1 m', x, 450, 32, WH, a * s_, 'ExtraBold')
    v.text('25 ArduCopter SITL copters, 6 m/s gusting wind', 540, 560, 26, GRY, a * s3, 'Bold', anchor='mm')
