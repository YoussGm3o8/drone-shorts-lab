"""Shared pieces for the round 9 shorts: a run (log + track + events), camera helpers, on-screen graphics
(tags, gauges, live charts, title, credit and end cards) and the audio mix. Built on round 8's kit/look/comp."""
import math, json
import numpy as np
import r9, kit, look, comp as C, music as Mu
import logtrack as LT
from kit import Shot, Vec, window, fade_in
FPS = 30; W, H = 1080, 1920
WH = (255, 255, 255); ORA = (255, 150, 40); CYA = (90, 210, 255); GRN = (120, 236, 150); YEL = (255, 210, 70)
RED = (255, 84, 84); GRY = (190, 196, 206); PUR = (190, 140, 255); INK = (8, 14, 24)

class Run:
    """one flight: r9/runs/<tag>/flight.BIN"""
    def __init__(self, tag, extra=()):
        self.tag = tag; self.L = LT.read(str(r9.RUNS / tag / 'flight.BIN'), extra=extra); self.tr = LT.track(self.L)
        self.texts = self.L['MSG']
    def t(self, pat, after=0.0):
        v = LT.text_time(self.L, pat, after)
        if v is None: raise KeyError(f'{self.tag}: no message "{pat}" after {after}')
        return v
    def has(self, pat, after=0.0): return LT.text_time(self.L, pat, after) is not None
    def pos(self, ts): return self.tr.pos(np.atleast_1d(ts))
    def rot(self, ts): return self.tr.rot(np.atleast_1d(ts))
    def vel(self, ts, dt=0.2):
        ts = np.atleast_1d(ts); return (self.pos(ts + dt) - self.pos(ts - dt)) / (2 * dt)
    def s(self, ty, field, ts):
        """a logged field interpolated at ts."""
        d = self.L[ty]; return np.interp(np.atleast_1d(ts), d['t'], np.asarray(d[field], float))
    def servo(self, ts, ch): return self.s('RCOU', f'C{ch}', ts)

def seg(t0, t1, beats, BEAT): return [(t0, t1, (t1 - t0) / (beats * BEAT))]
def segs(parts, beats, BEAT):
    """several sim spans sharing one shot's beats, split by their lengths' cube root (fast parts get less screen)."""
    w = np.array([(b - a) ** (1 / 3) for a, b in parts]); n = beats * w / w.sum()
    return [(a, b, (b - a) / (k * BEAT)) for (a, b), k in zip(parts, n)]

def unit(v): return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)
def heading(run, ts, sm=31):
    v = kit.smooth(run.vel(ts), sm); v[:, 2] = 0; u = unit(v)
    bad = np.linalg.norm(v, axis=1) < 0.3
    if bad.all():
        fwd = run.rot(ts).apply([1, 0, 0]); fwd[:, 2] = 0; return unit(fwd)
    if bad.any(): u[bad] = u[~bad][np.clip(np.searchsorted(np.where(~bad)[0], np.where(bad)[0]), 0, (~bad).sum() - 1)]
    return unit(kit.smooth(u, sm))

def chase(run, back, up, side=0.0, sm=21, ahead=2.0, lift=0.0, pfn=None, hsm=41):
    """behind the direction of travel; pfn(ts) overrides the followed point."""
    def f(ts):
        p = kit.smooth(pfn(ts) if pfn else run.pos(ts), sm); u = heading(run, ts, hsm); n = len(ts)
        s = np.c_[-u[:, 1], u[:, 0], np.zeros(n)]
        cam = p - u * back + s * side + [0, 0, up]; tgt = p + u * ahead + [0, 0, lift]
        return kit.smooth(cam, sm), kit.smooth(tgt, sm)
    return f
def orbit(cfn, r, h, a0, a1, tz=0.0, ease=True):
    """round a moving point cfn(ts)."""
    def f(ts):
        n = len(ts); s = np.linspace(0, 1, n); s = s * s * (3 - 2 * s) if ease else s
        a = np.radians(a0 + (a1 - a0) * s); c = cfn(ts)
        return c + np.c_[r * np.cos(a), r * np.sin(a), np.full(n, h)], c + [0, 0, tz]
    return f
def fixed(cam, tfn, sm=15):
    def f(ts): n = len(ts); return np.tile(cam, (n, 1)), kit.smooth(tfn(ts), sm)
    return f
def dolly(c0, c1, tfn, sm=15):
    def f(ts): return kit.ease_path(c0, c1, len(ts)), kit.smooth(tfn(ts), sm)
    return f

class Timeline:
    def __init__(self, sh): self.sh = sh; self.st = [s / FPS for s in sh.starts()]
    def at(self, k, sim_t):
        """screen time of a sim time inside shot k."""
        tt = self.st[k]
        for a, b, sp in self.sh.shots[k].segs:
            if sim_t <= b: return tt + max(0.0, sim_t - a) / sp
            tt += (b - a) / sp
        return tt
    def frame(self, i):
        k, s, j, ts = self.sh.frame_info(i); t = i / FPS; return k, ts, t, t - self.st[k], self.st[k + 1] - self.st[k]

# ---------- graphics ----------
def proj(sh, i, pts):
    pts = np.atleast_2d(pts); uv, ok, _ = sh.proj(i, pts); return sh.pz(i, pts), np.asarray(ok, bool)
def tag(v, u, text, col, a, up=150, size=34):
    if a <= 0: return
    w = v.text_w(text, size) + 44; x = u[0] - w / 2; y = u[1] - up
    x = min(max(x, 30), W - 30 - w)
    v.rrect(x, y, w, size + 24, (size + 24) / 2, INK, 0.82 * a, stroke=col, sw=3)
    v.text(text, x + 22, y + 10, size, col, a, 'ExtraBold')
    v.line([(u[0], y + size + 24), (u[0], u[1] - 24)], col, w=3, a=0.8 * a)
def tag3(v, sh, i, world, text, col, a, up=150, size=34):
    u, ok = proj(sh, i, [world])
    if ok[0] and -200 < u[0][0] < W + 200 and 0 < u[0][1] < H: tag(v, u[0], text, col, a, up, size)
def line3(v, sh, i, world, col, w, a):
    u, ok = proj(sh, i, world); run = []
    for p, o in list(zip(u, ok)) + [(None, False)]:
        if o and p is not None and abs(p[0]) < 6000 and abs(p[1]) < 6000: run.append(tuple(p[:2])); continue
        if len(run) > 1: v.line(run, col, w, a)
        run = []
def pill(v, text, cx, cy, col, a, size=44, fg=None):
    if a <= 0: return
    w = v.text_w(text, size) + 2 * size * 0.7; h = size * 1.6
    v.rrect(cx - w / 2, cy - h / 2, w, h, h / 2, INK, 0.84 * a, stroke=col, sw=3)
    v.text(text, cx, cy, size, fg or col, a, 'ExtraBold', anchor='mm')
def title(v, l1, l2, a, y=250, col=YEL):
    if a <= 0: return
    v.text(l1, W / 2, y, 84, WH, a, 'Black', anchor='mm', stroke=6)
    if l2: v.text(l2, W / 2, y + 92, 46, col, a, 'ExtraBold', anchor='mm', stroke=5)
def gauge(v, cx, cy, r, val, lo, hi, label, txt, col, a, warn=None):
    """half-ring gauge, needle at val."""
    if a <= 0: return
    v.circle((cx, cy), r + 26, INK, 0.7 * a, fill=True)
    a0, a1 = math.pi * 0.8, math.pi * 2.2
    v.arc((cx, cy), r, a0, a1, (70, 78, 92), 14, a)
    f = float(np.clip((val - lo) / (hi - lo), 0, 1))
    c = col if warn is None or not warn(val) else RED
    v.arc((cx, cy), r, a0, a0 + (a1 - a0) * f, c, 14, a)
    v.text(txt, cx, cy - 6, int(r * 0.42), WH, a, 'Black', anchor='mm')
    v.text(label, cx, cy + r * 0.48, int(r * 0.2), GRY, a, 'ExtraBold', anchor='mm')
def chart(v, x, y, w, h, tt, yy, t_now, col, a, lo=None, hi=None, label='', span=None, fmt='{:.0f}', unit_='', marks=()):
    """a live line chart: data up to t_now, the newest value printed at the head."""
    if a <= 0: return
    v.rrect(x - 18, y - 56, w + 36, h + 80, 22, INK, 0.72 * a)
    if label: v.text(label, x, y - 46, 30, GRY, a, 'ExtraBold')
    tt = np.asarray(tt, float); yy = np.asarray(yy, float)
    t0 = tt[0] if span is None else max(tt[0], t_now - span); t1 = tt[-1] if span is None else t0 + span
    lo = np.nanmin(yy) if lo is None else lo; hi = np.nanmax(yy) if hi is None else hi
    def P(t_, y_): return (x + (t_ - t0) / (t1 - t0 + 1e-9) * w, y + h - (y_ - lo) / (hi - lo + 1e-9) * h)
    v.line([(x, y + h), (x + w, y + h)], (90, 96, 110), 2, a)
    for mt, mc, ml in marks:
        if t0 <= mt <= min(t_now, t1):
            px = P(mt, lo)[0]; v.line([(px, y), (px, y + h)], mc, 3, 0.8 * a)
            if ml: v.text(ml, px + 8, y + 4, 24, mc, a, 'ExtraBold')
    m = (tt >= t0) & (tt <= min(t_now, t1))
    if m.sum() > 1:
        pts = [P(a_, b_) for a_, b_ in zip(tt[m], np.clip(yy[m], lo, hi))]
        v.line(pts, col, 6, a); v.circle(pts[-1], 9, col, a, fill=True)
        v.text(fmt.format(yy[m][-1]) + unit_, min(pts[-1][0] + 16, x + w - 10), pts[-1][1] - 30, 34, col, a, 'Black', anchor='rt' if pts[-1][0] > x + w - 120 else 'lt')
def caption(img, text, t, t0, t1, y=1500, size=66, hl=None):
    if window(t, t0, t1, 0.12) <= 0: return
    C.caption(img, text, y=y, size=size, t=t - t0, hl=hl)
def credit(v, lines, a, y=1260, title_='CREDIT'): kit.credit_card(v, lines, y=y, a=a, title=title_)
def endcard(v, a, l1='Code: github.com/YoussGm3o8/drone-shorts-lab', l2='Real ArduPilot SITL flight. Rendered in Gazebo.'):
    if a <= 0: return
    v.rrect(70, 1640, W - 140, 150, 30, INK, 0.85 * a)
    v.text(l1, W / 2, 1690, 32, WH, a, 'ExtraBold', anchor='mm'); v.text(l2, W / 2, 1745, 28, GRY, a, 'Bold', anchor='mm')

# ---------- audio ----------
SR = Mu.SR
def tone_layer(n, f_fn, lvl_fn, harm=6, seed=0, hiss=0.0, band=(600, 3000)):
    """an engine/motor tone whose pitch and level follow per-sample arrays."""
    from scipy.signal import butter, sosfilt
    f = np.asarray(f_fn); lv = np.asarray(lvl_fn); ph = np.cumsum(f) / SR * 2 * math.pi
    x = sum(np.sin(h * ph + 0.37 * h) / h ** 1.15 for h in range(1, harm + 1))
    if hiss:
        rng = np.random.default_rng(seed); x = x + hiss * sosfilt(butter(2, band, 'bandpass', fs=SR, output='sos'), rng.standard_normal(n))
    return x * lv
def per_sample(dur, fr_vals):
    n = int(dur * SR); return np.interp(np.arange(n) / SR, np.arange(len(fr_vals)) / FPS, fr_vals)
def finish(sh, mus, fx_mono=None, gain=0.95):
    n = len(mus); x = mus * gain
    if fx_mono is not None:
        f = np.zeros(n); m = min(n, len(fx_mono)); f[:m] = fx_mono[:m]; x = x + np.c_[f, f]
    x = Mu.master_bus(x)
    out = r9.OUT / f'{sh.name}.mp4'; sh.finish(x, out)
    loudnorm(out); print('done', out); return out
def loudnorm(path, I=-13, TP=-1.5):
    """the music bus can peak over 0 dBFS: bring the whole short to -13 LUFS with a -1.5 dBFS true-peak ceiling."""
    import subprocess, os
    tmp = str(path) + '.ln.mp4'
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(path), '-c:v', 'copy', '-af', f'loudnorm=I={I}:TP={TP}:LRA=11',
                    '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', tmp], check=True)
    os.replace(tmp, path)
